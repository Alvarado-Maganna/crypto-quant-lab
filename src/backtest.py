"""Backtester core (Phase 4): a thin, guarded layer over ``src/long_flat.py``.

This module does **not** re-implement the accounting. It validates the inputs, enforces the data
blocks of ``src/validation.py``, builds the holding segments and runs the account with
``long_flat.run_long_flat`` + ``long_flat.close_at_end``, then returns the result in a fixed format.

Execution convention (read from the code that notebooks 17-19 use; not a parameter)

=========================  ======================================================  ===============================
Point                      Convention                                              Source
=========================  ======================================================  ===============================
Signal                     Computed with data up to the close of day t             src/long_flat.py:88-89
Shift                      Exposure of segment t = signal of t-1                   src/long_flat.py:97-98, :120
                           (``timing="next_open"``)
Execution and valuation    Segment t: entry at open[t], exit / valuation at        src/long_flat.py:115-116,
                           open[t+1]; trades happen at open[t]                     :228, :281
Account                    Cash + quantity is simulated; qty = notional / price    src/long_flat.py:239, :256, :281
Costs                      ``costs.per_side_parts(notional, SPOT, TAKER)`` per     src/long_flat.py:225-247;
                           side, only when the exposure changes; notional =        src/costs.py:150
                           min(f*E, E/(1+c_guess)), c_guess taken at the notional
                           f*E and the cost recomputed at the final notional
End                        ``close_at_end`` sells the open position at the last    src/long_flat.py:338-343
                           exit price and pays that sale
Capital and size           1,000 USDT; f = 1 (100% of equity)                      notebook 17, cell 2, line 35
Daily return               Simple, of the equity: equity_t / equity_{t-1} - 1      notebook 17, cell 12;
                           (same as notebook 19: equity / equity_start - 1)        notebook 19, cell 6, line 9
Window                     ``build_segments`` drops the first and the last candle  src/long_flat.py:122
=========================  ======================================================  ===============================

Additional assumed slippage = 0 (the only execution cost beyond the fee is the measured spread +
impact of ``src/costs.py``; execution at the exact open is assumed).

Phase 4: spot 1d long/flat only; perp legs, funding and fractional size are an open door for Phase 5.
The target position is a dict of legs (``{"spot": series}``) so that a perp leg can be added later
without changing the API; today any other leg raises ``NotImplementedError``.

Data blocks: every entry point first calls ``validation.assert_no_holdout(bars, require_dev=True)``
on the bars exactly as they arrive. Any row on or after ``SEEN_START`` (2025-12-01) raises
``HoldoutViolation``; the engine never trims the data silently. An ``end`` after ``DEV_END`` also
raises ``HoldoutViolation``.

No metrics here (Sharpe, drawdown, percentiles): see ``src/metrics.py``.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial

import numpy as np
import pandas as pd

from src.costs import SPOT, TAKER, per_side_parts
from src.long_flat import COST_PARTS, build_segments, close_at_end, run_long_flat
from src.validation import DEV_END, HoldoutViolation, assert_no_holdout

SPOT_LEG = "spot"
EXECUTION_TIMING = "next_open"   # constant, not a parameter
VENUE = SPOT
ORDER_TYPE = TAKER
REQUIRED_COLUMNS = ("open", "high", "low", "close")

DAILY_COLUMNS = ("target_position", "executed_position", "price", "exit_price", "cost_usdt",
                 "equity_usdt")
TRADE_COLUMNS = ("time", "side", "price", "qty", "notional_usdt", "cost_usdt",
                 *(f"{p}_usdt" for p in COST_PARTS))


@dataclass(frozen=True)
class BacktestResult:
    """Output of ``run`` / ``run_positions``. Money in USDT, times in UTC.

    - ``daily``: one row per active day, indexed by the segment start (the 00:00 UTC open of the day);
      columns ``DAILY_COLUMNS``: target position (decided at the previous close), executed position,
      price (the open the segment starts at), exit price (the next open, where the day is valued),
      costs paid that day (the last row includes the final sale of ``close_at_end``), and equity
      valued at the exit price after costs (the last row is net of the final sale).
    - ``trades``: one row per side traded; columns ``TRADE_COLUMNS`` (one ``<part>_usdt`` column per
      cost part returned by ``costs.per_side_parts``).
    - ``meta``: start, end, initial, cost_scale, timing, venue, order_type, n_days.
    """
    daily: pd.DataFrame
    trades: pd.DataFrame
    meta: dict


# --- input checks ------------------------------------------------------------------------------

def _utc(ts):
    t = pd.Timestamp(ts)
    return t.tz_localize("UTC") if t.tz is None else t.tz_convert("UTC")


def _check_bars(bars):
    """Index and columns first (ValueError), then the data blocks (HoldoutViolation)."""
    if not isinstance(bars, pd.DataFrame):
        raise ValueError("bars must be a pd.DataFrame")
    idx = bars.index
    if not isinstance(idx, pd.DatetimeIndex) or idx.tz is None or str(idx.tz) != "UTC":
        raise ValueError("bars must have a tz-aware UTC pd.DatetimeIndex")
    missing = [c for c in REQUIRED_COLUMNS if c not in bars.columns]
    if missing:
        raise ValueError(f"bars is missing the columns {missing}")
    assert_no_holdout(bars, require_dev=True)
    if not (idx.is_unique and idx.is_monotonic_increasing):
        raise ValueError("bars index must be sorted and without duplicates")


def _check_end(end):
    end = _utc(end)
    if end > DEV_END:
        raise HoldoutViolation(f"end {end} is after the development block (DEV_END = {DEV_END:%Y-%m-%d})")
    return end


def _check_target(target, history_index):
    """The spot target as a float Series on ``history_index`` (validated)."""
    if not isinstance(target, dict):
        raise TypeError("target must be a dict of legs, e.g. {'spot': series}")
    other = [k for k in target if k != SPOT_LEG]
    if other:
        raise NotImplementedError("perp legs and funding: Phase 5")
    if SPOT_LEG not in target:
        raise ValueError("target needs a 'spot' leg")
    s = target[SPOT_LEG]
    if not isinstance(s, pd.Series):
        raise ValueError("the spot target must be a pd.Series")
    s = s.loc[:history_index[-1]] if len(history_index) else s
    if not s.index.equals(history_index):
        raise ValueError("the spot target must have the same index as the bars (up to end)")
    v = pd.to_numeric(s, errors="raise").astype(float)
    known = v.dropna().to_numpy()
    if np.any(known < 0):
        raise ValueError("negative position (short): Phase 5")
    if np.any((known > 0) & (known < 1)):
        raise NotImplementedError("fractional size not supported yet")
    if np.any(known > 1):
        raise ValueError("position above 1 (leverage) is not supported")
    return v


def _make_cost(cost_scale):
    if not np.isfinite(cost_scale) or cost_scale <= 0:
        raise ValueError("cost_scale must be > 0")
    base = partial(per_side_parts, venue=VENUE, order_type=ORDER_TYPE)
    if cost_scale == 1:
        return base

    def scaled(notional):
        return {k: v * cost_scale for k, v in base(notional).items()}
    return scaled


# --- engine ------------------------------------------------------------------------------------

def run(bars, rule, start, end=DEV_END, *, initial=1_000.0, cost_scale=1.0) -> BacktestResult:
    """Run a rule: ``rule(bars.loc[:end])`` -> target position at the close of each day (same index).

    The rule never receives data after ``end``. Its output is wrapped as ``{"spot": series}`` and
    passed to ``run_positions``.
    """
    _check_bars(bars)
    end = _check_end(end)
    history = bars.loc[:end]
    signal = rule(history)
    if not isinstance(signal, pd.Series) or not signal.index.equals(history.index):
        raise ValueError("rule must return a pd.Series with the same index as the bars it received")
    return run_positions(bars, {SPOT_LEG: signal}, start, end, initial=initial, cost_scale=cost_scale)


def run_positions(bars, target, start, end=DEV_END, *, initial=1_000.0, cost_scale=1.0) -> BacktestResult:
    """Run a target position decided at each close: ``{"spot": series}`` with values 0 or 1.

    The signal may use history before ``start`` (warm-up). The account starts flat with ``initial``
    USDT on the first segment that starts at or after ``start``, as notebook 19's walk-forward
    account. NaN is allowed only before the account starts.
    """
    _check_bars(bars)
    end = _check_end(end)
    cost = _make_cost(cost_scale)
    return _run_positions(bars, target, start, end, initial=initial, cost=cost, cost_scale=cost_scale)


def _run_positions(bars, target, start, end=DEV_END, *, initial=1_000.0, cost, cost_scale=1.0):
    """``run_positions`` with an explicit ``cost`` function (``notional -> parts``).

    Private: only for tests that need a hand-checkable cost (e.g. a flat fee without spread). It
    runs the same checks; it does not change the execution convention.
    """
    _check_bars(bars)
    end = _check_end(end)
    if not np.isfinite(initial) or initial <= 0:
        raise ValueError("initial must be > 0")
    start = _utc(start)
    if start > end:
        raise ValueError("start must be on or before end")
    history = bars.loc[:end]
    signal = _check_target(target, history.index)

    seg_all = build_segments(history, signal, EXECUTION_TIMING)
    seg = seg_all[seg_all.index >= start]
    if seg.empty:
        raise ValueError("no active day: start is too late for these bars")
    if seg["exposure"].isna().any():
        first = seg.index[seg["exposure"].isna()][0]
        raise ValueError(f"NaN position on an active day ({first:%Y-%m-%d}): the warm-up is not over")

    acc = close_at_end(run_long_flat(seg, cost=cost, initial=initial), cost)

    daily = pd.DataFrame({
        "target_position": signal.shift(1).reindex(seg.index),
        "executed_position": acc.seg["exposure"].astype(float),
        "price": seg["entry_price"].astype(float),
        "exit_price": seg["exit_price"].astype(float),
        "cost_usdt": acc.costs[list(COST_PARTS)].sum(axis=1),
        "equity_usdt": acc.equity.astype(float),
    }, index=seg.index, columns=list(DAILY_COLUMNS))
    daily.index.name = "time"

    t = acc.trades
    trades = pd.DataFrame({
        "time": pd.DatetimeIndex(t["time"]) if len(t) else pd.DatetimeIndex([], tz="UTC"),
        "side": t["side"].astype(str).to_numpy(),
        "price": t["price"].astype(float).to_numpy(),
        "qty": (t["notional"] / t["price"]).astype(float).to_numpy(),
        "notional_usdt": t["notional"].astype(float).to_numpy(),
        "cost_usdt": t[list(COST_PARTS)].sum(axis=1).astype(float).to_numpy(),
        **{f"{p}_usdt": t[p].astype(float).to_numpy() for p in COST_PARTS},
    }, columns=list(TRADE_COLUMNS))

    meta = {"start": seg.index[0], "end": seg["end"].iloc[-1], "initial": float(initial),
            "cost_scale": float(cost_scale), "timing": EXECUTION_TIMING, "venue": VENUE,
            "order_type": ORDER_TYPE, "n_days": int(len(seg))}
    return BacktestResult(daily=daily, trades=trades, meta=meta)


# --- helpers -----------------------------------------------------------------------------------

def daily_returns(result) -> pd.Series:
    """Simple daily return of the equity; the first day is compared with the initial equity."""
    eq = result.daily["equity_usdt"].astype(float)
    prev = eq.shift(1)
    prev.iloc[0] = result.meta["initial"]
    return (eq / prev - 1).rename("net simple return")


def assert_causal(rule, bars, check_dates) -> None:
    """Raise ``AssertionError`` if ``rule`` looks at the future on any of ``check_dates``.

    For each date d: ``rule(bars.loc[:d]).loc[d]`` must equal ``rule(bars).loc[d]`` (NaN equals NaN).
    """
    _check_bars(bars)
    full = rule(bars)
    for d in check_dates:
        d = _utc(d)
        cut = rule(bars.loc[:d]).loc[d]
        ref = full.loc[d]
        same = (pd.isna(cut) and pd.isna(ref)) or (not pd.isna(cut) and not pd.isna(ref) and cut == ref)
        if not same:
            raise AssertionError(f"rule uses the future at {d:%Y-%m-%d %H:%M} UTC: "
                                 f"{cut!r} with data up to that day vs {ref!r} with all data")
