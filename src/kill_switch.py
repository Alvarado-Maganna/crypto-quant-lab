"""Kill switch (lab rule 8; phase 5 plan D9; decision B15 of ``experiments/code-b-decisions-f5.md``).

Protocol v1.1 has no kill-switch section: this is a **sensitivity** of the report, with no verdict, no
DSR and no phase label. See ``docs/kill-switch.md``.

Rule: run the strategy's target position with the same engine (``backtest.run_positions``). The
trigger is the first row whose equity (USDT, after costs, valued at the next open) is ≤ (1 − drawdown)
× the running peak; the peak starts at the initial balance. From the next bar on the target is set to
0, so the sale happens at the open two days after the trigger row: the engine decides at the close of
t and executes at the open of t+1; row k is valued at the open of k+1, so the first decision that can
use that value is the close of k+1, and the sale happens at the open of k+2. The position is never
re-entered. A trigger on the last active row has no exit.

The switch is valued once a day at the open: it does not see intraday falls.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src import backtest
from src.validation import DEV_END

# Plan D9: owner's assumption, tied to "1x, 100% of the capital" (the Phase 4-5 sizing). The real
# position size, and so the real threshold, is decided in Phase 6.
KILL_SWITCH_DRAWDOWN = 0.30
SENSITIVITY_LABEL = "sensitivity (plan D9): no verdict, DSR or label"

# Why there is (or is not) an exit after the trigger (R3 finding 7)
EXIT_SALE = "kill switch sale"
EXIT_ALREADY_FLAT = "already flat at the trigger"
EXIT_LAST_ROW = "triggered on the last row"


def _run(bars, target, start, end, *, initial, cost_scale, cost):
    legs = {backtest.SPOT_LEG: target}
    if cost is None:
        return backtest.run_positions(bars, legs, start, end, initial=initial, cost_scale=cost_scale)
    return backtest._run_positions(bars, legs, start, end, initial=initial, cost=cost, cost_scale=cost_scale)


def kill_switch_curve(bars, target, start, end=DEV_END, *, drawdown=KILL_SWITCH_DRAWDOWN, initial=1_000.0,
                      cost_scale=1.0, cost=None) -> dict:
    """The equity curve with the kill switch (B15), next to the curve without it.

    ``target``: the spot leg's target position on ``bars.loc[:end]`` (as ``backtest.run_positions``).
    ``cost``: tests only, a hand-checkable cost function passed to ``backtest._run_positions``.

    Returns ``triggered``, ``drawdown``, ``trigger_time`` (the trigger row), ``trigger_equity_usdt``,
    ``peak_usdt`` and ``peak_time`` (None = the initial balance), ``exit_time`` and ``exit_price`` (the
    first sale after the trigger row in the run with the switch; None if it triggers on the last active
    row, or if the position was already flat after the trigger and nothing is sold *[post-inspection]*),
    ``exit_reason`` (None if not triggered; else "kill switch sale", "already flat at the trigger" or
    "triggered on the last row"), ``exit_caused_by_switch`` (True only if that sale is not among the
    sales of ``result_without``, i.e. the strategy would not have sold then anyway; False otherwise),
    ``final_usdt``, ``final_usdt_without``, ``result``, ``result_without`` (``BacktestResult``) and
    ``label``.
    """
    if not 0 < drawdown < 1:
        raise ValueError("drawdown must be in (0, 1)")
    without = _run(bars, target, start, end, initial=initial, cost_scale=cost_scale, cost=cost)
    eq = without.daily["equity_usdt"].astype(float)
    values = np.r_[float(initial), eq.to_numpy()]
    peak = np.maximum.accumulate(values)[1:]
    hit = np.flatnonzero(eq.to_numpy() <= (1 - drawdown) * peak)
    out = {"triggered": False, "drawdown": float(drawdown), "trigger_time": None, "trigger_equity_usdt": None,
           "peak_usdt": None, "peak_time": None, "exit_time": None, "exit_price": None,
           "exit_reason": None, "exit_caused_by_switch": False,
           "final_usdt": float(eq.iloc[-1]), "final_usdt_without": float(eq.iloc[-1]),
           "result": without, "result_without": without, "label": SENSITIVITY_LABEL}
    if hit.size == 0:
        return out

    k = int(hit[0])
    t_trig = eq.index[k]
    upto = values[:k + 2]                                  # the initial balance and the rows up to the trigger
    p = int(np.argmax(upto))                               # first time the running peak was reached
    out.update(triggered=True, trigger_time=t_trig, trigger_equity_usdt=float(eq.iloc[k]),
               peak_usdt=float(upto[p]), peak_time=None if p == 0 else eq.index[p - 1])
    if k == len(eq) - 1:
        out.update(exit_reason=EXIT_LAST_ROW)
        return out

    killed_target = target.copy().astype(float)
    killed_target[killed_target.index > t_trig] = 0.0
    killed = _run(bars, killed_target, start, end, initial=initial, cost_scale=cost_scale, cost=cost)
    keq = killed.daily["equity_usdt"].astype(float)
    same = min(k + 2, len(eq))                             # rows up to the day after the trigger row
    if not np.array_equal(keq.to_numpy()[:same], eq.to_numpy()[:same]):   # survives python -O (R3 finding 9)
        raise AssertionError("the kill switch changed the equity before it could act")
    sells = killed.trades[(killed.trades["side"] == "sell") & (killed.trades["time"] > t_trig)]
    if len(sells):
        t_exit = pd.Timestamp(sells["time"].iloc[0])
        own_sells = set(without.trades.loc[without.trades["side"] == "sell", "time"].map(pd.Timestamp))
        out.update(exit_time=t_exit, exit_price=float(sells["price"].iloc[0]), exit_reason=EXIT_SALE,
                   exit_caused_by_switch=t_exit not in own_sells)
    else:
        out.update(exit_reason=EXIT_ALREADY_FLAT)
    out.update(final_usdt=float(keq.iloc[-1]), result=killed)
    return out
