"""Backtester core (Phase 4): a thin, guarded layer over ``src/long_flat.py``.

This module does **not** re-implement the accounting. It validates the inputs, enforces the data
blocks of ``src/validation.py``, builds the holding segments and runs the account with
``long_flat.run_long_flat`` + ``long_flat.close_at_end``, then returns the result in a fixed format.

Execution convention (read from the code that notebooks 17-19 use; not a parameter). Notebook
citations use the cell index (0-based) over all cells and the line inside that cell.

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
Capital and size           1,000 USDT; f = 1 (100% of equity)                      notebook 17, cell index
                                                                                   (0-based) 2, line 35
Daily return               Simple, of the equity: equity_t / equity_{t-1} - 1      notebook 17, cell index
                           (same as notebook 19: equity / equity_start - 1)        (0-based) 12; notebook 19,
                                                                                   cell index (0-based) 6, line 9
Window                     ``build_segments`` drops the first and the last candle  src/long_flat.py:122
=========================  ======================================================  ===============================

Additional assumed slippage = 0 (the only execution cost beyond the fee is the measured spread +
impact of ``src/costs.py``; execution at the exact open is assumed).

Phase 4: spot 1d long/flat only; perp legs, funding and fractional size are an open door for Phase 5.
The target position is a dict of legs (``{"spot": series}``) so that a perp leg can be added later
without changing the API; today any other leg raises ``NotImplementedError``. In Phase 4
``target_position`` equals ``executed_position`` by construction (all-or-nothing fills); they can
differ once fractional size or failed fills exist (Phase 5+).

Input checks, in this order, on the bars exactly as they arrive (nothing is trimmed silently):
(i) the index is a ``pd.DatetimeIndex`` (else ``ValueError``); (ii) it is tz-aware UTC (else
``ValueError``); (iii) ``validation.assert_no_holdout(bars, require_dev=True)``: any row on or after
``SEEN_START`` (2025-12-01) raises ``HoldoutViolation``; (iv) the columns open/high/low/close, a
strictly increasing index and daily candles (every timestamp at 00:00 UTC), else ``ValueError``.
``start`` and ``end`` are dates at 00:00 UTC (another time raises ``ValueError``); an ``end`` after
``DEV_END`` raises ``HoldoutViolation``. Every leg of a target position gets the same holdout check
before anything else, and its index must equal the bars' index up to ``end``. All of this happens
before the signal rule sees any data.

Missing days are not filled: the row spans until the next available open (``src/long_flat.py:112``,
as notebooks 17-19 computed them); see ``meta["gap_rows"]`` (rows of ``daily`` that span more than
one day) and ``meta["gap_days"]`` (calendar days missing inside the active window). A warning is
emitted when ``gap_rows > 0``.

No metrics here (Sharpe, drawdown, percentiles): see ``src/metrics.py``.
"""

from __future__ import annotations

import warnings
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
DEFAULT_COST_MODEL = "costs.per_side_parts(spot, taker)"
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
    - ``meta``: start, end, initial, cost_scale, cost_model, timing, venue, order_type, n_days,
      gap_rows, gap_days.
    """
    daily: pd.DataFrame
    trades: pd.DataFrame
    meta: dict


# --- input checks ------------------------------------------------------------------------------

def _date(ts, name):
    """``ts`` as a UTC timestamp at 00:00 (a date); another time of day raises ``ValueError``."""
    t = pd.Timestamp(ts)
    t = t.tz_localize("UTC") if t.tz is None else t.tz_convert("UTC")
    if t != t.normalize():
        raise ValueError(f"{name} must be a date at 00:00 UTC, got {t}")
    return t


def _check_bars(bars):
    """(i) DatetimeIndex, (ii) UTC, (iii) holdout, (iv) columns, order and daily candles."""
    if not isinstance(bars, pd.DataFrame):
        raise ValueError("bars must be a pd.DataFrame")
    idx = bars.index
    if not isinstance(idx, pd.DatetimeIndex):
        raise ValueError("bars must have a pd.DatetimeIndex")
    if idx.tz is None or str(idx.tz) != "UTC":
        raise ValueError("bars must have a tz-aware UTC index")
    assert_no_holdout(bars, require_dev=True)
    missing = [c for c in REQUIRED_COLUMNS if c not in bars.columns]
    if missing:
        raise ValueError(f"bars is missing the columns {missing}")
    if not (idx.is_unique and idx.is_monotonic_increasing):
        raise ValueError("bars index must be strictly increasing (sorted, without duplicates)")
    if not idx.normalize().equals(idx):
        raise ValueError("bars must be daily candles: every timestamp at 00:00 UTC")


def _check_end(end):
    end = _date(end, "end")
    if end > DEV_END:
        raise HoldoutViolation(f"end {end} is after the development block (DEV_END = {DEV_END:%Y-%m-%d})")
    return end


def _check_start(start, end):
    start = _date(start, "start")
    if start > end:
        raise ValueError("start must be on or before end")
    return start


def _check_target(target, history_index):
    """The spot target as a float Series on ``history_index`` (validated, never trimmed)."""
    if not isinstance(target, dict):
        raise TypeError("target must be a dict of legs, e.g. {'spot': series}")
    for leg, s in target.items():
        if not isinstance(s, pd.Series):
            raise TypeError(f"the {leg!r} leg must be a pd.Series")
        assert_no_holdout(s, require_dev=True)         # before any alignment
    if any(k != SPOT_LEG for k in target):
        raise NotImplementedError("perp legs and funding: Phase 5")
    if SPOT_LEG not in target:
        raise ValueError("target needs a 'spot' leg")
    s = target[SPOT_LEG]
    if not s.index.equals(history_index):
        raise ValueError("the spot target must have exactly the bars' index up to end (no trimming)")
    v = pd.to_numeric(s, errors="raise").astype(float)
    known = v.dropna().to_numpy()
    if np.any(known < 0):
        raise ValueError("negative position (short): Phase 5")
    if np.any((known > 0) & (known < 1)):
        raise NotImplementedError("fractional size not supported yet")
    if np.any(known > 1):
        raise ValueError("position above 1 (leverage) is not supported")
    return v


def _check_initial(initial):
    if not np.isfinite(initial) or initial <= 0:
        raise ValueError("initial must be a finite number > 0")


def _make_cost(cost_scale):
    if not np.isfinite(cost_scale) or cost_scale <= 0:
        raise ValueError("cost_scale must be a finite number > 0")
    base = partial(per_side_parts, venue=VENUE, order_type=ORDER_TYPE)
    if cost_scale == 1:
        return base

    def scaled(notional):
        return {k: v * cost_scale for k, v in base(notional).items()}
    return scaled


# --- engine ------------------------------------------------------------------------------------

def run(bars, rule, start, end=DEV_END, *, initial=1_000.0, cost_scale=1.0) -> BacktestResult:
    """Run a rule: ``rule(bars.loc[:end])`` -> target position at the close of each day (same index).

    Every input check runs before the rule is called; the rule never receives data after ``end``.
    Its output is wrapped as ``{"spot": series}`` and passed to ``run_positions``.
    """
    _check_bars(bars)
    end = _check_end(end)
    _check_start(start, end)
    _check_initial(initial)
    _make_cost(cost_scale)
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
    return _run_positions(bars, target, start, end, initial=initial, cost=cost, cost_scale=cost_scale,
                          cost_model=DEFAULT_COST_MODEL)


def _run_positions(bars, target, start, end=DEV_END, *, initial=1_000.0, cost, cost_scale=1.0,
                   cost_model="custom"):
    """``run_positions`` with an explicit ``cost`` function (``notional -> parts``).

    Private: only for tests that need a hand-checkable cost (e.g. a flat fee without spread). It
    runs the same checks; it does not change the execution convention. ``cost=None`` is refused (it
    would silently run without costs); ``meta["cost_model"]`` is ``"custom"`` unless called by
    ``run_positions``.
    """
    _check_bars(bars)
    end = _check_end(end)
    start = _check_start(start, end)
    _check_initial(initial)
    if cost is None:
        raise ValueError("cost must be a function notional -> cost parts (None would mean no costs)")
    history = bars.loc[:end]
    signal = _check_target(target, history.index)

    seg_all = build_segments(history, signal, EXECUTION_TIMING)
    seg = seg_all[seg_all.index >= start]
    if seg.empty:
        raise ValueError("no active day: start is too late for these bars")
    if seg["exposure"].isna().any():
        first = seg.index[seg["exposure"].isna()][0]
        raise ValueError(f"NaN position on an active day ({first:%Y-%m-%d}): the warm-up is not over")

    span = (seg["end"] - seg.index.to_series()).dt.days.to_numpy()
    gap_rows, gap_days = int((span > 1).sum()), int((span - 1).sum())
    if gap_rows:
        warnings.warn(f"{gap_rows} row(s) of daily span more than one day ({gap_days} missing calendar "
                      "day(s)): missing days are not filled", UserWarning, stacklevel=3)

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
            "cost_scale": float(cost_scale), "cost_model": cost_model, "timing": EXECUTION_TIMING,
            "venue": VENUE, "order_type": ORDER_TYPE, "n_days": int(len(seg)),
            "gap_rows": gap_rows, "gap_days": gap_days}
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
    Each d must be a candle of ``bars`` and not the last one (there the two calls see the same data,
    so the comparison proves nothing); otherwise ``ValueError``.
    """
    _check_bars(bars)
    dates = [pd.Timestamp(d).tz_localize("UTC") if pd.Timestamp(d).tz is None
             else pd.Timestamp(d).tz_convert("UTC") for d in check_dates]
    for d in dates:
        if d not in bars.index:
            raise ValueError(f"check date {d} is not a candle of bars")
        if d == bars.index[-1]:
            raise ValueError(f"check date {d} is the last candle: the comparison would prove nothing")
    full = rule(bars)
    for d in dates:
        cut = rule(bars.loc[:d]).loc[d]
        ref = full.loc[d]
        same = (pd.isna(cut) and pd.isna(ref)) or (not pd.isna(cut) and not pd.isna(ref) and cut == ref)
        if not same:
            raise AssertionError(f"rule uses the future at {d:%Y-%m-%d %H:%M} UTC: "
                                 f"{cut!r} with data up to that day vs {ref!r} with all data")
