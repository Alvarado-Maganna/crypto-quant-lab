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

Phase 6, M2 (intraday bars; protocol v1.2 section 12, decisions C1-C20 of
``experiments/intraday-code-decisions-f6.md``): the bar size is an explicit argument ``bar_size``, ``"1d"``
by default (nothing changes for 1d), ``"4h"`` or ``"1h"``. On intraday bars the result holds two tables:
``bars`` (one row per bar: positions, prices, costs, equity at the next open) and ``daily`` (one row per
calendar day, built by ``intraday.daily_rows``: equity at 00:00 UTC, decision C1). The intraday ``daily``
table has **no** ``executed_position`` column on purpose: exposure, round trips and spells are read from
``bars``, and a reader that looks for them in ``daily`` gets a ``KeyError``.
The target position is a dict of legs (``{"spot": series}``) so that a perp leg can be added later
without changing the API; today any other leg raises ``NotImplementedError``. In Phase 4
``target_position`` equals ``executed_position`` by construction (all-or-nothing fills); they can
differ once fractional size or failed fills exist (Phase 5+).

Input checks, in this order, on the bars exactly as they arrive (nothing is trimmed silently):
(i) the index is a ``pd.DatetimeIndex`` (else ``ValueError``); (ii) it is tz-aware UTC (else
``ValueError``); (iii) ``validation.assert_no_holdout(bars, require_dev=True)``: any row on or after
``SEEN_START`` (2025-12-01) raises ``HoldoutViolation``; (iv) the columns open/high/low/close, a
strictly increasing index and daily candles (every timestamp at 00:00 UTC), else ``ValueError``.
On intraday bars (iv) checks the 00:00 UTC grid of the bar size instead (I1), and a bar with fewer hours
than its size (an ``n_hours`` column below 4 for 4h) raises (plan D1.1, C5), and so does a bar with more
hours than its size (4h bars declared as ``"1h"``; R2 finding H5). ``start`` and ``end`` are dates at 00:00 UTC (another time raises ``ValueError``); an ``end`` after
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

from src import intraday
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
BAR_COLUMNS = DAILY_COLUMNS           # the per-bar table of an intraday run has the columns of the 1d table
INTRADAY_DAILY_COLUMNS = ("cost_usdt", "equity_usdt", "mark_time")      # C1: no executed_position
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
      gap_rows, gap_days (on 1d one bar = one day; there is no ``bar_size`` key, 1d is the default).
    - ``bars``: one row per bar. On 1d it is the same table as ``daily``.

    On intraday bars (``meta["bar_size"]`` "4h" or "1h"): ``bars`` has ``BAR_COLUMNS`` (one row per bar,
    indexed by its open); ``daily`` has one row per calendar day of ``[start, end)`` with
    ``INTRADAY_DAILY_COLUMNS`` (decision C1, ``intraday.daily_rows``): ``equity_usdt`` = the equity at 00:00
    UTC of the next day, ``cost_usdt`` = the costs paid between the two marks, ``mark_time`` = when that
    next-day mark was measured. ``meta``: ``start`` / ``end`` are the dates of the window; ``n_days`` =
    calendar days (rows of ``daily``); ``n_bars`` = bars (rows of ``bars``); ``gap_rows`` = bar rows that
    span more than one bar; ``gap_days`` = ``empty_days`` = days with no bar; ``missing_bars``;
    ``late_marks``; ``end_mark_early``; ``last_mark_time`` (the open that gives the last price).
    """
    daily: pd.DataFrame
    trades: pd.DataFrame
    meta: dict
    bars: pd.DataFrame | None = None

    def __post_init__(self):
        if self.bars is None:                       # 1d: one bar = one day, the same table
            object.__setattr__(self, "bars", self.daily)


# --- input checks ------------------------------------------------------------------------------

def _date(ts, name):
    """``ts`` as a UTC timestamp at 00:00 (a date); another time of day raises ``ValueError``."""
    t = pd.Timestamp(ts)
    t = t.tz_localize("UTC") if t.tz is None else t.tz_convert("UTC")
    if t != t.normalize():
        raise ValueError(f"{name} must be a date at 00:00 UTC, got {t}")
    return t


def _check_bars(bars, bar_size="1d"):
    """(i) DatetimeIndex, (ii) UTC, (iii) holdout, (iv) columns, order and daily candles (or, on intraday
    bars, the 00:00 UTC grid of ``bar_size`` and complete bars: ``n_hours`` below the bar's hours raises,
    C5; above them too, R2 finding H5). The holdout check is on bar opens: the last development 4h bar opens 2025-11-30 20:00 (I2)."""
    intraday.check_bar_size(bar_size)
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
    if bar_size == intraday.DAILY:
        if not idx.normalize().equals(idx):
            raise ValueError("bars must be daily candles: every timestamp at 00:00 UTC")
        return
    intraday.check_grid(idx, bar_size)
    if "n_hours" in bars.columns:
        hours = intraday.BAR_HOURS[bar_size]
        long_ = bars["n_hours"].to_numpy() > hours
        if long_.any():                    # e.g. 4h bars declared as "1h" (R2 finding H5; C4)
            raise ValueError(f"{int(long_.sum())} bar(s) with more than {hours} hour(s): these are not {bar_size} "
                             "bars; declare the bar size the bars really have")
        short = bars["n_hours"].to_numpy() < hours
        if short.any():
            raise ValueError(f"{int(short.sum())} {bar_size} bar(s) with fewer than {hours} hours: a bar with "
                             "a missing hour is a missing bar (plan D1.1); drop them with "
                             "intraday.drop_incomplete_bars first")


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

def run(bars, rule, start, end=DEV_END, *, initial=1_000.0, cost_scale=1.0, bar_size="1d") -> BacktestResult:
    """Run a rule: ``rule(bars.loc[:end])`` -> target position at the close of each day (same index).

    Every input check runs before the rule is called; the rule never receives data after ``end``.
    Its output is wrapped as ``{"spot": series}`` and passed to ``run_positions``. ``bar_size``: ``"1d"``
    (default), ``"4h"`` or ``"1h"`` (C4); on intraday bars the rule decides at the close of each bar.
    """
    _check_bars(bars, bar_size)
    end = _check_end(end)
    _check_start(start, end)
    _check_initial(initial)
    _make_cost(cost_scale)
    history = bars.loc[:end]
    signal = rule(history)
    if not isinstance(signal, pd.Series) or not signal.index.equals(history.index):
        raise ValueError("rule must return a pd.Series with the same index as the bars it received")
    return run_positions(bars, {SPOT_LEG: signal}, start, end, initial=initial, cost_scale=cost_scale,
                         bar_size=bar_size)


def run_positions(bars, target, start, end=DEV_END, *, initial=1_000.0, cost_scale=1.0,
                  bar_size="1d") -> BacktestResult:
    """Run a target position decided at each close: ``{"spot": series}`` with values 0 or 1.

    The signal may use history before ``start`` (warm-up). The account starts flat with ``initial``
    USDT on the first segment that starts at or after ``start``, as notebook 19's walk-forward
    account. NaN is allowed only before the account starts. ``bar_size`` as in ``run``.
    """
    _check_bars(bars, bar_size)
    end = _check_end(end)
    cost = _make_cost(cost_scale)
    return _run_positions(bars, target, start, end, initial=initial, cost=cost, cost_scale=cost_scale,
                          cost_model=DEFAULT_COST_MODEL, bar_size=bar_size)


def _run_positions(bars, target, start, end=DEV_END, *, initial=1_000.0, cost, cost_scale=1.0,
                   cost_model="custom", bar_size="1d"):
    """``run_positions`` with an explicit ``cost`` function (``notional -> parts``).

    Private: only for tests that need a hand-checkable cost (e.g. a flat fee without spread). It
    runs the same checks; it does not change the execution convention. ``cost=None`` is refused (it
    would silently run without costs); ``meta["cost_model"]`` is ``"custom"`` unless called by
    ``run_positions``.

    On intraday bars ``end`` stays a date at 00:00 UTC (C2): the bar that opens at ``end`` gives only the
    last price (the bars after it on that day are not read); if it is missing, the last existing bar before
    it gives the last price and ``meta["end_mark_early"]`` is True.
    """
    _check_bars(bars, bar_size)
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
    daily_bars = bar_size == intraday.DAILY
    if seg["exposure"].isna().any():
        first = seg.index[seg["exposure"].isna()][0]
        when = f"{first:%Y-%m-%d}" if daily_bars else f"{first:%Y-%m-%d %H:%M}"
        raise ValueError(f"NaN position on an active day ({when}): the warm-up is not over")

    if daily_bars:
        span = (seg["end"] - seg.index.to_series()).dt.days.to_numpy()
        gap_rows, gap_days = int((span > 1).sum()), int((span - 1).sum())
        if gap_rows:
            warnings.warn(f"{gap_rows} row(s) of daily span more than one day ({gap_days} missing calendar "
                          "day(s)): missing days are not filled", UserWarning, stacklevel=3)
    else:
        n_span = ((seg["end"] - seg.index.to_series()) // intraday.bar_length(bar_size)).to_numpy()
        gap_rows, missing_bars = int((n_span > 1).sum()), int((n_span - 1).sum())
        if gap_rows:
            warnings.warn(f"{gap_rows} {bar_size} row(s) span more than one bar ({missing_bars} missing bar(s)): "
                          "no decision at a missing bar, the position is held to the next open (C6)",
                          UserWarning, stacklevel=3)

    acc = close_at_end(run_long_flat(seg, cost=cost, initial=initial), cost)

    per_bar = pd.DataFrame({
        "target_position": signal.shift(1).reindex(seg.index),
        "executed_position": acc.seg["exposure"].astype(float),
        "price": seg["entry_price"].astype(float),
        "exit_price": seg["exit_price"].astype(float),
        "cost_usdt": acc.costs[list(COST_PARTS)].sum(axis=1),
        "equity_usdt": acc.equity.astype(float),
    }, index=seg.index, columns=list(DAILY_COLUMNS))
    per_bar.index.name = "time"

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
            "gap_rows": gap_rows}
    if daily_bars:
        meta["gap_days"] = gap_days                 # 1d meta unchanged (no bar_size key: 1d is the default)
        return BacktestResult(daily=per_bar, trades=trades, meta=meta)

    # intraday: the one conversion to calendar-day rows (I3, C1)
    times = seg.index.append(pd.DatetimeIndex([seg["end"].iloc[-1]]))
    values = np.r_[float(initial), per_bar["equity_usdt"].to_numpy(dtype=float)]
    daily, counts = intraday.daily_rows(times, values, per_bar["cost_usdt"].to_numpy(dtype=float), start, end)
    meta.update(start=start, end=end, n_days=int(len(daily)), gap_days=counts["empty_days"], bar_size=bar_size,
                n_bars=int(len(seg)), missing_bars=missing_bars, late_marks=counts["late_marks"],
                empty_days=counts["empty_days"], end_mark_early=counts["end_mark_early"],
                last_mark_time=seg["end"].iloc[-1])
    return BacktestResult(daily=daily, trades=trades, meta=meta, bars=per_bar)


# --- helpers -----------------------------------------------------------------------------------

def daily_returns(result) -> pd.Series:
    """Simple daily return of the equity; the first day is compared with the initial equity.

    On an intraday run these are the calendar-day rows (I3); the guard ``intraday.check_one_row_per_day``
    raises if the rows that reach the metrics are not one per calendar day."""
    if result.meta.get("bar_size", intraday.DAILY) != intraday.DAILY:
        intraday.check_one_row_per_day(result.daily, result.meta["start"], result.meta["end"])
    eq = result.daily["equity_usdt"].astype(float)
    prev = eq.shift(1)
    prev.iloc[0] = result.meta["initial"]
    return (eq / prev - 1).rename("net simple return")


def assert_causal(rule, bars, check_dates, *, bar_size="1d", decision_points=None) -> None:
    """Raise ``AssertionError`` if ``rule`` looks at the future on any of ``check_dates``.

    For each date d: ``rule(bars.loc[:d]).loc[d]`` must equal ``rule(bars).loc[d]`` (NaN equals NaN).
    Each d must be a candle of ``bars`` and not the last one (there the two calls see the same data,
    so the comparison proves nothing); otherwise ``ValueError``.

    Protocol I10 (decision C10), checked here so that no caller can skip it: on intraday bars at least one
    date must be a bar that does not open at 00:00 UTC; with ``decision_points`` (a function ``index ->``
    boolean array, e.g. ``intraday.cadence_decision_points``) at least one date must be a decision point
    of that cadence. Otherwise ``ValueError``. On intraday bars ``decision_points`` is required (R2 finding
    H4): a cadence function or ``intraday.EVERY_BAR`` (the rule decides at every bar); None raises
    ``ValueError``. On 1d it stays optional.
    """
    _check_bars(bars, bar_size)
    decision_points = intraday.check_decision_points(decision_points, bar_size, "assert_causal")
    dates = [pd.Timestamp(d).tz_localize("UTC") if pd.Timestamp(d).tz is None
             else pd.Timestamp(d).tz_convert("UTC") for d in check_dates]
    for d in dates:
        if d not in bars.index:
            raise ValueError(f"check date {d} is not a candle of bars")
        if d == bars.index[-1]:
            raise ValueError(f"check date {d} is the last candle: the comparison would prove nothing")
    if bar_size != intraday.DAILY and not intraday.not_midnight(pd.DatetimeIndex(dates)).any():
        raise ValueError("on intraday bars at least one check date must be a bar that does not open at "
                         "00:00 UTC (protocol I10)")
    if decision_points is not None:
        is_point = pd.Series(intraday.decision_mask(decision_points, bars.index), index=bars.index)
        if not any(bool(is_point.loc[d]) for d in dates):
            raise ValueError("at least one check date must be a decision point of the declared cadence "
                             "(protocol I10)")
    full = rule(bars)
    for d in dates:
        cut = rule(bars.loc[:d]).loc[d]
        ref = full.loc[d]
        same = (pd.isna(cut) and pd.isna(ref)) or (not pd.isna(cut) and not pd.isna(ref) and cut == ref)
        if not same:
            raise AssertionError(f"rule uses the future at {d:%Y-%m-%d %H:%M} UTC: "
                                 f"{cut!r} with data up to that day vs {ref!r} with all data")
