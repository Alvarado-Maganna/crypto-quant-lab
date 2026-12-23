"""Kill switch (lab rule 8; phase 5 plan D9; decision B15 of ``experiments/code-b-decisions-f5.md``).

Protocol v1.2 (KS1) makes it mandatory before paper or live trading; here it is a **sensitivity**, with no verdict, no
DSR and no phase label. See ``docs/kill-switch.md``.

Rule: run the strategy's target position with the same engine (``backtest.run_positions``). The
trigger is the first row whose equity (USDT, after costs, valued at the next open) is ≤ (1 − drawdown)
× the running peak; the peak starts at the initial balance. From the next bar on the target is set to
0, so the sale happens at the open two days after the trigger row: the engine decides at the close of
t and executes at the open of t+1; row k is valued at the open of k+1, so the first decision that can
use that value is the close of k+1, and the sale happens at the open of k+2. The position is never
re-entered. A trigger on the last active row has no exit.

The switch is valued once a day at the open: it does not see intraday falls.

Intraday bars (Phase 6, decision C16; protocol v1.2 KS1): the switch is evaluated on the **daily rows** of
the run (equity at 00:00 UTC, decision C1), with the same calendar-day timing: a trigger on the row of day D
(valued at 00:00 of D + 1) sets the target to 0 from the bar whose decision is executed at 00:00 of D + 2
(``target[open >= D + 2 days - bar length] = 0``; on 1d this is ``target[open > D]``, unchanged). Still only a
sensitivity: the owner has not chosen the rule for paper trading.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src import backtest, intraday
from src.validation import DEV_END

# Plan D9: owner's assumption, tied to "1x, 100% of the capital" (the Phase 4-5 sizing). The real
# position size, and so the real threshold, is decided in Phase 6.
KILL_SWITCH_DRAWDOWN = 0.30
SENSITIVITY_LABEL = "sensitivity (plan D9): no verdict, DSR or label"

# Why there is (or is not) an exit after the trigger (R3 finding 7)
EXIT_SALE = "kill switch sale"
EXIT_ALREADY_FLAT = "already flat at the trigger"
EXIT_LAST_ROW = "triggered on the last row"


def _run(bars, target, start, end, *, initial, cost_scale, cost, bar_size):
    legs = {backtest.SPOT_LEG: target}
    if cost is None:
        return backtest.run_positions(bars, legs, start, end, initial=initial, cost_scale=cost_scale,
                                      bar_size=bar_size)
    return backtest._run_positions(bars, legs, start, end, initial=initial, cost=cost, cost_scale=cost_scale,
                                   bar_size=bar_size)


def kill_switch_curve(bars, target, start, end=DEV_END, *, drawdown=KILL_SWITCH_DRAWDOWN, initial=1_000.0,
                      cost_scale=1.0, cost=None, bar_size="1d") -> dict:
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
    ``label``. ``bar_size``: as in ``backtest.run_positions``; on intraday bars every row above is a daily row
    (C16) and the exit is the first sale at or after the trigger row's 00:00 UTC mark.
    """
    intra = intraday.is_intraday(bar_size)

    def run_with(trigger):
        """The account with the target set to 0 after ``trigger`` (None = the strategy's own target)."""
        legs = target
        if trigger is not None:
            legs = target.copy().astype(float)
            if intra:                                      # executed at 00:00 of D + 2 (calendar timing, C16)
                legs[legs.index >= trigger + 2 * intraday.DAY - intraday.bar_length(bar_size)] = 0.0
            else:
                legs[legs.index > trigger] = 0.0
        return _run(bars, legs, start, end, initial=initial, cost_scale=cost_scale, cost=cost, bar_size=bar_size)
    return curve_from_runs(run_with, drawdown=drawdown, initial=initial, intra=intra)


def curve_from_runs(run_with, *, drawdown=KILL_SWITCH_DRAWDOWN, initial=1_000.0, intra=False) -> dict:
    """The rule of ``kill_switch_curve`` (same output) on any account. ``run_with(None)`` runs the account and
    ``run_with(t)`` runs it with every target set to 0 from the first bar that can use the equity of the row
    ``t``. Used by ``kill_switch_curve`` and, on the sum of two sleeves, by ``pooled.kill_switch``."""
    if not 0 < drawdown < 1:
        raise ValueError("drawdown must be in (0, 1)")
    without = run_with(None)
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

    killed = run_with(t_trig)
    keq = killed.daily["equity_usdt"].astype(float)
    same = min(k + 2, len(eq))                             # rows up to the day after the trigger row
    if not np.array_equal(keq.to_numpy()[:same], eq.to_numpy()[:same]):   # survives python -O (R3 finding 9)
        raise AssertionError("the kill switch changed the equity before it could act")
    after = (killed.trades["time"] >= without.daily["mark_time"].iloc[k]) if intra else (killed.trades["time"] > t_trig)
    sells = killed.trades[(killed.trades["side"] == "sell") & after]
    if len(sells):
        t_exit = pd.Timestamp(sells["time"].iloc[0])
        own_sells = set(without.trades.loc[without.trades["side"] == "sell", "time"].map(pd.Timestamp))
        out.update(exit_time=t_exit, exit_price=float(sells["price"].iloc[0]), exit_reason=EXIT_SALE,
                   exit_caused_by_switch=t_exit not in own_sells)
    else:
        out.update(exit_reason=EXIT_ALREADY_FLAT)
    out.update(final_usdt=float(keq.iloc[-1]), result=killed)
    return out
