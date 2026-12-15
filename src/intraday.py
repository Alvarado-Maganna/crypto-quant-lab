"""Intraday bars (Phase 6, M2): bar sizes, the bar -> calendar-day conversion and decision cadences.

Rules: ``docs/evaluation-protocol.md`` v1.2, section 12 (I1-I10), and the code decisions C1-C20 of
``experiments/intraday-code-decisions-f6.md``. What lives here:

- ``BAR_HOURS`` / ``check_bar_size`` (C4): the allowed bar sizes, ``"1d"`` (default everywhere), ``"4h"``
  and ``"1h"``. The size is always an explicit argument, never inferred from the data.
- ``check_grid`` (I1, C4): every bar opens on the 00:00 UTC grid of its size.
- ``drop_incomplete_bars`` (D1.1, C5): keeps only the bars with all their hours.
- ``daily_rows`` (I3, C1): **the one function** that turns the marks of a bar-by-bar account into one row
  per calendar day. Every metric, the DSR, the bootstrap and the benchmark comparison read those rows.
- ``bars_to_days`` (I5): days = ceil(bars × bar hours / 24), to compare a quantity in bars with one in days.
- ``cadence_decision_points`` (C11) and ``signal_at_decision_points``: a decision cadence by open time
  (e.g. F8.1-4h: Sunday 00:00 and every 28 h after it, re-anchored each Sunday) and the signal that only
  changes on those bars.
- ``EVERY_BAR`` / ``check_decision_points`` / ``decision_mask`` (I10; R2 finding H4): on intraday bars every
  rule declares its decision points, a cadence function or ``EVERY_BAR`` ("decides at every bar").

Times in UTC. Synthetic data only in the tests.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

BAR_HOURS = {"1d": 24, "4h": 4, "1h": 1}       # protocol I1 (C4)
DAILY = "1d"
DAY = pd.Timedelta(days=1)
HOUR = pd.Timedelta(hours=1)
WEEK = pd.Timedelta(days=7)
SUNDAY = 6                                     # pandas day_of_week of Sunday
F81_STEP_HOURS = 28                            # phase 6 plan D3.1: F8.1-4h decides every 28 h from Sunday 00:00


# --- bar sizes ---------------------------------------------------------------------------------

def check_bar_size(bar_size) -> str:
    """``bar_size`` if it is one of ``BAR_HOURS`` (``"1d"``, ``"4h"``, ``"1h"``), else ``ValueError`` (C4)."""
    if not isinstance(bar_size, str) or bar_size not in BAR_HOURS:
        raise ValueError(f"bar_size must be one of {list(BAR_HOURS)}, got {bar_size!r} (protocol I1)")
    return bar_size


def is_intraday(bar_size) -> bool:
    """True for a bar size below one day (``"4h"``, ``"1h"``)."""
    return check_bar_size(bar_size) != DAILY


def bar_length(bar_size) -> pd.Timedelta:
    """The length of one bar (a bar opens at its index and closes one length later, I1)."""
    return BAR_HOURS[check_bar_size(bar_size)] * HOUR


def bars_to_days(n_bars, bar_size) -> int:
    """Protocol I5: a quantity in bars turned into calendar days, ``ceil(n_bars × bar hours / 24)``.

    Exact integer arithmetic (no float rounding). HAND: 30 bars of 4h = 5 days; 31 = 6; 6 = 1; 7 = 2;
    30 of 1d = 30; 30 of 1h = 2.
    """
    if isinstance(n_bars, bool) or not isinstance(n_bars, (int, np.integer)) or n_bars < 0:
        raise ValueError(f"n_bars must be an integer ≥ 0, got {n_bars!r}")
    hours = int(n_bars) * BAR_HOURS[check_bar_size(bar_size)]
    return -(-hours // 24)


def check_grid(index, bar_size) -> None:
    """``ValueError`` unless every timestamp opens on the 00:00 UTC grid of ``bar_size`` (I1, C4): 4h bars at
    00, 04, ..., 20 UTC, 1h bars on the hour, 1d bars at 00:00. Nothing below the second is allowed."""
    idx = pd.DatetimeIndex(index)
    step = bar_length(bar_size)
    off = idx - idx.normalize()
    bad = (off % step) != pd.Timedelta(0)
    if bad.any():
        raise ValueError(f"bars must open on the 00:00 UTC grid of {bar_size} bars; first bad open: "
                         f"{idx[bad][0]} (protocol I1)")


def not_midnight(index) -> np.ndarray:
    """Boolean array: the bar does not open at 00:00 UTC (protocol I10)."""
    idx = pd.DatetimeIndex(index)
    return np.asarray(idx != idx.normalize())


# --- incomplete bars (D1.1, C5) ----------------------------------------------------------------

def drop_incomplete_bars(bars, bar_size) -> tuple[pd.DataFrame, int]:
    """Keep only the bars that hold all their hours (plan D1.1; C5): ``n_hours == hours of the bar``.

    ``bars`` comes from ``long_flat.resample_bars`` (which keeps bars with missing hours and counts them; it is
    not changed). A dropped bar becomes a **missing bar**: the engine makes no decision at it and holds the
    position to the next existing open (C6). Returns ``(kept bars, number of bars dropped)``. A bar with more
    hours than its size, or no ``n_hours`` column, raises ``ValueError``.
    """
    hours = BAR_HOURS[check_bar_size(bar_size)]
    if not isinstance(bars, pd.DataFrame) or "n_hours" not in bars.columns:
        raise ValueError("bars must be a DataFrame with an n_hours column (long_flat.resample_bars)")
    n = bars["n_hours"].to_numpy()
    if (n > hours).any():
        raise ValueError(f"a {bar_size} bar cannot hold more than {hours} hours")
    keep = n == hours
    return bars[keep], int((~keep).sum())


# --- bar marks -> calendar-day rows (I3, C1) ---------------------------------------------------

def daily_rows(times, values, bar_costs, start, end) -> tuple[pd.DataFrame, dict]:
    """One row per calendar day from the marks of a bar-by-bar account (protocol I3; decision C1).

    Inputs (the account of ``backtest`` on intraday bars, n segments):

    - ``times``: n + 1 mark times, the open of each segment and the exit of the last one (the open of the
      bar that only gives the last price);
    - ``values``: n + 1 equity values at those times, **before any trade at that open**: the initial balance
      at the first open, then the equity of each segment valued at its exit (the last one net of the sale of
      ``close_at_end``);
    - ``bar_costs``: n costs, paid at the open of each segment (the last one includes the final sale);
    - ``start`` / ``end``: dates at 00:00 UTC; the rows are the days ``start, ..., end - 1 day``.

    V(D), the equity at 00:00 UTC of day D, is the mark at the first existing open of day D; if day D has no
    mark, the mark at the last open before D (the initial balance before the first open). Row D runs from
    V(D) to V(D + 1): ``equity_usdt`` = V(D + 1); ``cost_usdt`` = the costs paid at the opens between those
    two marks (a sale at exactly 00:00 belongs to the day it opens); ``mark_time`` = the time V(D + 1) was
    measured. So every calendar day has exactly one row and the returns of the rows chain without a hole.

    Also returns ``{"late_marks", "empty_days", "end_mark_early"}``: days of ``[start, end)`` whose first
    bar does not open at 00:00; days of ``[start, end)`` with no bar; and True if the last mark is before
    ``end`` (the bar at ``end`` is missing, C2).
    """
    t = pd.DatetimeIndex(times)
    v = np.asarray(values, dtype=float)
    c = np.asarray(bar_costs, dtype=float)
    n = len(c)
    if len(t) != n + 1 or len(v) != n + 1:
        raise ValueError("need n + 1 mark times and values for n bars")
    if not (t.is_unique and t.is_monotonic_increasing):
        raise ValueError("mark times must be strictly increasing")
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    if start != start.normalize() or end != end.normalize() or not start < end:
        raise ValueError("start and end must be dates at 00:00 UTC with start < end")
    if t[-1] > end:
        raise ValueError("a mark after end: nothing after end may be read (C2)")
    days = pd.date_range(start, end, freq="D")                   # the n_rows + 1 points V(start) .. V(end)
    first = np.asarray(t.searchsorted(days, side="left"))        # first mark at or after 00:00 of D
    t_first = t[np.minimum(first, len(t) - 1)]
    inside = (first < len(t)) & np.asarray(t_first < days + DAY)
    k = np.where(inside, first, first - 1)                       # -1: before the first mark (initial balance)
    late = inside & np.asarray(t_first != days)
    marks = np.r_[v[0], v][k + 1]                                # k = -1 -> the initial balance (before any trade)
    cum = np.r_[0.0, np.cumsum(c)]                               # costs paid at opens 0 .. j-1
    kk = np.maximum(k, 0)
    rows = pd.DataFrame({
        "cost_usdt": cum[kk[1:]] - cum[kk[:-1]],
        "equity_usdt": marks[1:],
        "mark_time": pd.DatetimeIndex([t[j] if j >= 0 else pd.NaT for j in k[1:]]),
    }, index=days[:-1])
    rows.index.name = "time"
    counts = {"late_marks": int(late[:-1].sum()), "empty_days": int((~inside[:-1]).sum()),
              "end_mark_early": bool(t[-1] < end)}
    return rows, counts


def check_one_row_per_day(daily, start, end) -> None:
    """Guard of protocol I3: ``ValueError`` unless ``daily`` has exactly one row per calendar day of
    ``[start, end)``. Every metric of an intraday run reads these rows, never the bar rows."""
    want = pd.date_range(start, pd.Timestamp(end) - DAY, freq="D")
    if not pd.DatetimeIndex(daily.index).equals(want):
        raise ValueError("intraday metrics need exactly one row per calendar day (protocol I3): these rows "
                         f"are not the days {want[0] if len(want) else None} .. {want[-1] if len(want) else None}")


# --- decision cadence (C11) --------------------------------------------------------------------

EVERY_BAR = "every bar"          # the declaration "this rule decides at every bar" (I10; R2 finding H4)


def _is_every_bar(decision_points) -> bool:
    return isinstance(decision_points, str) and decision_points == EVERY_BAR


def check_decision_points(decision_points, bar_size, what="the rule"):
    """``decision_points`` if it is a valid declaration, else ``ValueError`` (protocol I10; R2 finding H4).

    A declaration is a function ``index -> boolean array`` (e.g. ``cadence_decision_points``) or ``EVERY_BAR``.
    On intraday bars it is required: None raises, so no rule's cadence goes unchecked. On 1d bars None is
    allowed (nothing changes for 1d)."""
    if decision_points is None:
        if is_intraday(bar_size):
            raise ValueError(f"{what}: on {bar_size} bars declare decision_points, a cadence function (e.g. "
                             "intraday.cadence_decision_points) or intraday.EVERY_BAR (protocol I10)")
        return None
    if _is_every_bar(decision_points):
        return EVERY_BAR
    if not callable(decision_points):
        raise ValueError(f"{what}: decision_points must be a function index -> booleans or intraday.EVERY_BAR, "
                         f"got {decision_points!r}")
    return decision_points


def decision_mask(decision_points, index) -> np.ndarray:
    """Boolean array over ``index``: the bars that are decision points of the declaration (``EVERY_BAR``: all)."""
    if _is_every_bar(decision_points):
        return np.ones(len(index), dtype=bool)
    mask = np.asarray(decision_points(index), dtype=bool)
    if mask.shape != (len(index),):
        raise ValueError("decision_points must give one boolean per bar")
    return mask


def cadence_decision_points(index, *, step_hours=F81_STEP_HOURS, anchor_weekday=SUNDAY) -> np.ndarray:
    """Boolean array: the bars of ``index`` whose close is a decision of the cadence (decision C11).

    By **open time**: the bar that opens at 00:00 UTC of ``anchor_weekday`` (Sunday by default) and every
    ``step_hours`` hours after it, re-anchored each week (with 28 h: Sun 00:00, Mon 04:00, Tue 08:00,
    Wed 12:00, Thu 16:00, Fri 20:00, then Sun 00:00 again: 6 decisions per week). A scheduled bar that is
    missing is simply not in ``index``: there is no decision until the next scheduled bar. ``step_hours``
    is a positive integer that does not exceed a week.
    """
    if isinstance(step_hours, bool) or not isinstance(step_hours, (int, np.integer)) or not 0 < step_hours <= 168:
        raise ValueError("step_hours must be an integer in 1 .. 168")
    if isinstance(anchor_weekday, bool) or anchor_weekday not in range(7):
        raise ValueError("anchor_weekday must be 0 (Monday) .. 6 (Sunday)")
    idx = pd.DatetimeIndex(index)
    if idx.tz is None:
        raise ValueError("the index has no time zone: every timestamp in this repo must be UTC")
    idx = idx.tz_convert("UTC")
    days_back = (idx.day_of_week - anchor_weekday) % 7
    anchor = idx.normalize() - pd.to_timedelta(days_back, unit="D")
    offset = idx - anchor                                         # 0 <= offset < 7 days
    return np.asarray((offset % (step_hours * HOUR)) == pd.Timedelta(0))


def signal_at_decision_points(pred, decide) -> pd.Series:
    """A long/flat signal that only changes on decision bars (the general form of ``f81_ridge.weekly_signal``).

    At each decision bar (``decide`` True) the signal is 1 if ``pred`` > 0 else 0 (a tie 0.0 is flat); a
    decision bar with a NaN ``pred`` makes no decision and the previous position carries. Other bars take
    the value of the most recent decision (forward fill); NaN before the first decision. Named ``"signal"``.
    """
    if not isinstance(pred, pd.Series) or not isinstance(pred.index, pd.DatetimeIndex):
        raise ValueError("pred must be a pd.Series on a DatetimeIndex")
    d = np.asarray(decide, dtype=bool)
    if d.shape != (len(pred),):
        raise ValueError("decide must have one boolean per bar of pred")
    p = pred.astype(float)
    decided = d & p.notna().to_numpy()
    out = pd.Series(np.nan, index=p.index, name="signal")
    out[decided] = np.where(p[decided].to_numpy() > 0, 1.0, 0.0)
    return out.ffill().rename("signal")
