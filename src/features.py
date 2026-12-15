"""Features that are not candles (Phase 5, code B; decisions B12-B14 of ``experiments/code-b-decisions-f5.md``).

- ``join_non_candle``: the guard of protocol v1.1 1.2.c for a non-candle series (funding, a signal of
  another source) before it enters the bars a rule reads (B12).
- ``daily_funding_signal``: daily funding from the 8-hour prints (plan D8, B14).
- ``expanding_percentile``: past-only percentile, strictly below (protocol 6, B4; B13).
- ``bar_funding_signal``: funding at each bar of any size (Phase 6, decision C12; protocol I7).

Intraday bars (Phase 6, M2): ``join_non_candle(..., bar_size="4h")`` joins by the exact open time, without
filling; a series that does not have a timestamp for every bar inside its span (e.g. a daily series on 4h
bars, which would leave 5 of 6 bars empty) raises instead. NaN values are still accepted (C12: no filling),
but counted: ``missing_value_counts`` gives the bars without a value before the first value, in the middle
and after the last value, and ``join_non_candle`` warns with those three counts (R2 review, finding H2).

Times in UTC. Synthetic data only in the tests.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

from src import backtest, intraday
from src.market_profile import past_only_percentile
from src.validation import assert_no_holdout

FUNDING_TIMES = ("00:00", "08:00", "16:00")       # UTC times of the funding prints (plan D8)
PRINTS_PER_DAY = len(FUNDING_TIMES)
FUNDING_STEP = pd.Timedelta(hours=8)              # one print every 8 hours, on the 00:00 UTC grid


def _check_utc_series(series, what):
    if not isinstance(series, pd.Series):
        raise ValueError(f"{what} must be a pd.Series")
    idx = series.index
    if not isinstance(idx, pd.DatetimeIndex) or idx.tz is None or str(idx.tz) != "UTC":
        raise ValueError(f"{what} must have a tz-aware UTC DatetimeIndex")


def join_non_candle(bars, series, name, *, bar_size="1d") -> pd.DataFrame:
    """A copy of ``bars`` with ``series`` as the new column ``name`` (protocol v1.1 1.2.c; B12).

    In this order: ``assert_no_holdout(series, require_dev=True)`` **before** the join (a series with
    holdout or seen-block rows is refused and ``bars`` is not touched); ``series`` is a ``pd.Series``
    with a UTC index, strictly increasing, every timestamp at 00:00 (a daily value, dated by the day it
    belongs to); the bars pass ``backtest``'s checks *[post-inspection]*; ``name`` is a ``str`` that is
    not already a column of ``bars``. The values are ``series.reindex(bars.index)``: **no filling**
    (a missing day stays NaN). Dates of ``series`` that are not candles are dropped with a
    ``UserWarning`` that says how many.

    The rule then reads the column from the bars it receives, so ``backtest.run`` cuts it at ``end`` and
    ``backtest.assert_causal`` checks it like any column. **Limit (closure):** the code cannot force a
    rule to read the series from ``bars`` instead of from a variable it closes over; a rule that does
    so escapes both the cut and the causality check. Documented in ``docs/backtester.md`` §5.

    ``bar_size`` (Phase 6, M2): on 4h / 1h bars the series is joined by the **exact open time** of each bar,
    without filling. Its timestamps must lie on the grid of the bar size, and every bar between the series'
    first and last timestamp must have one (a value may be NaN, a timestamp may not be missing): a daily
    series on 4h bars raises ``ValueError`` instead of leaving 5 of 6 bars empty. Build a per-bar series
    first (e.g. ``bar_funding_signal``).

    Missing values on intraday bars (R2 finding H2): NaN is accepted and **not filled** (C12), but if any bar
    of ``bars`` has no value, a ``UserWarning`` gives the three counts of ``missing_value_counts`` over all the
    bars (before the first value, in the middle, after the last value). A rule that reads NaN as 0 (e.g.
    ``(x < c).astype(float)``) would fill without saying so: every card that uses an external series reports
    these counts over its window and says how its rule treats NaN (``docs/backtester.md`` §5). 1d unchanged.
    """
    assert_no_holdout(series, require_dev=True)
    _check_utc_series(series, "series")
    idx = series.index
    if not (idx.is_unique and idx.is_monotonic_increasing):
        raise ValueError("series index must be strictly increasing (sorted, without duplicates)")
    if bar_size == intraday.DAILY:
        if not idx.normalize().equals(idx):
            raise ValueError("series must be daily: every timestamp at 00:00 UTC")
    else:
        intraday.check_grid(idx, bar_size)
    backtest._check_bars(bars, bar_size)
    if bar_size != intraday.DAILY and len(idx):
        span = bars.index[(bars.index >= idx[0]) & (bars.index <= idx[-1])]
        absent = ~span.isin(idx)
        if absent.any():
            raise ValueError(f"{int(absent.sum())} of {len(span)} {bar_size} bars inside the series' span have no "
                             f"value of {name!r} (first: {span[absent][0]}); join a series with one timestamp per "
                             "bar (a daily series on intraday bars would leave most bars empty)")
    if not isinstance(name, str) or not name:
        raise ValueError("name must be a non-empty str")
    if name in bars.columns:
        raise ValueError(f"bars already has a column {name!r}")
    extra = int((~idx.isin(bars.index)).sum())
    if extra:
        warnings.warn(f"{extra} date(s) of {name!r} are not candles of bars: dropped", UserWarning, stacklevel=2)
    out = bars.copy()
    out[name] = series.reindex(bars.index).astype(float)
    if bar_size != intraday.DAILY:
        n = missing_value_counts(out[name])
        if any(n.values()):
            warnings.warn(f"{sum(n.values())} {bar_size} bar(s) have no value of {name!r}: before the first value "
                          f"{n['before']}, in the middle {n['middle']}, after the last value {n['after']} (NaN, "
                          "not filled, C12; report these counts and how the rule treats NaN)", UserWarning,
                          stacklevel=2)
    return out


def missing_value_counts(values, start=None, end=None) -> dict:
    """Bars of ``values`` without a value (NaN) inside ``[start, end)``, in three groups (R2 finding H2).

    ``values``: a Series on the bar opens (e.g. a column joined by ``join_non_candle``). ``start`` / ``end``:
    UTC timestamps; None means from the first bar / through the last bar. Returns ``{"before", "middle",
    "after"}``: NaN bars before the first bar with a value in the window, between the first and the last bar
    with a value, and after the last one. Explicit NaN at the start count as "before" and at the end as
    "after". A window with no value at all counts every bar as "before". Nothing is filled.
    """
    if not isinstance(values, pd.Series) or not isinstance(values.index, pd.DatetimeIndex):
        raise ValueError("values must be a pd.Series on a DatetimeIndex")
    lo = values.index[0] if start is None or not len(values) else pd.Timestamp(start)
    inside = values.index >= lo
    if end is not None:
        if pd.Timestamp(end) <= lo:
            raise ValueError("start must be before end")
        inside &= values.index < pd.Timestamp(end)
    known = values[inside].notna().to_numpy()
    if not known.any():
        return {"before": int(len(known)), "middle": 0, "after": 0}
    first, last = int(np.argmax(known)), int(len(known) - 1 - np.argmax(known[::-1]))
    return {"before": first, "middle": int((~known[first:last + 1]).sum()), "after": int(len(known) - 1 - last)}


def daily_funding_signal(rates) -> pd.DataFrame:
    """Daily funding from the funding prints (plan D8; B14).

    ``rates``: a Series of funding rates (fraction per 8-hour interval) indexed by the UTC payment time.
    In this order: ``assert_no_holdout(rates, require_dev=True)``; a UTC index; a NaN rate →
    ``ValueError``; each time rounded to the minute (``index.round("min")``, which absorbs the API's
    millisecond offsets such as 16:00:00.007) and allowed only at 00:00, 08:00 or 16:00 UTC (else
    ``ValueError`` naming the first bad time); duplicates after rounding → ``ValueError``.

    Output: one row per day at 00:00 UTC, from the first to the last day, with ``funding_day`` = the
    sum of the 3 prints of the day (NaN with fewer than 3) and ``n_prints``.

    **Time convention:** the funding of day t is known at the close of day t (its last print is at
    16:00); the 00:00 print of t+1 belongs to t+1. A rule deciding at the close of day t may use
    ``funding_day`` of t.
    """
    assert_no_holdout(rates, require_dev=True)
    _check_utc_series(rates, "rates")
    v = pd.to_numeric(rates, errors="raise").astype(float)
    if v.isna().any():
        raise ValueError(f"NaN funding rate at {v.index[v.isna()][0]}")
    when = v.index.round("min")
    assert_no_holdout(when, require_dev=True)         # rounding may cross midnight
    hhmm = when.strftime("%H:%M")
    bad = ~np.isin(hhmm, FUNDING_TIMES)
    if bad.any():
        raise ValueError(f"funding print at {v.index[bad][0]} is not at 00:00, 08:00 or 16:00 UTC")
    if when.has_duplicates:
        raise ValueError(f"duplicate funding print after rounding to the minute: {when[when.duplicated()][0]}")
    v = pd.Series(v.to_numpy(), index=when).sort_index()
    if v.empty:
        raise ValueError("no funding prints")
    day = v.index.normalize()
    grouped = v.groupby(day)
    days = pd.date_range(day.min(), day.max(), freq="D", tz="UTC")
    n = grouped.size().reindex(days, fill_value=0).astype(int)
    total = grouped.sum().reindex(days)
    out = pd.DataFrame({"funding_day": total.where(n == PRINTS_PER_DAY), "n_prints": n}, index=days)
    out.index.name = "time"
    return out


def bar_funding_signal(rates, index, bar_size) -> pd.Series:
    """Funding known at the close of each bar: the sum of the 3 prints scheduled last before it (C12).

    ``rates``: funding prints as in ``daily_funding_signal`` (same checks: holdout, UTC, NaN, rounding to the
    minute, only 00:00 / 08:00 / 16:00 UTC, no duplicates). ``index``: the bar opens (``bar_size`` "1d", "4h"
    or "1h"; on its grid). For a bar that closes at c = open + bar length, the 3 prints are the scheduled
    times L, L − 8 h and L − 16 h, where L is the last scheduled print time **strictly before** c (protocol
    I7: a print at τ may be used only by bars that close strictly after τ; a print exactly at the close is
    not used). Their sum, or NaN if any of the 3 is missing (no filling). On 1d bars this equals
    ``daily_funding_signal(...)["funding_day"]`` of the bar's day. ``daily_funding_signal`` is unchanged.

    HAND (units of 1e-4; prints 2024-01-01 = 10, 20, 30; 2024-01-02 = 1, 2, 3; 2024-01-03 = 4, 5, 6): the 12
    4h bars from 2024-01-02 00:00 give 51, 51, 33, 33, 6, 6, 9, 9, 12, 12, 15, 15.
    """
    assert_no_holdout(rates, require_dev=True)
    _check_utc_series(rates, "rates")
    v = pd.to_numeric(rates, errors="raise").astype(float)
    if v.isna().any():
        raise ValueError(f"NaN funding rate at {v.index[v.isna()][0]}")
    when = v.index.round("min")
    assert_no_holdout(when, require_dev=True)
    bad = ~np.isin(when.strftime("%H:%M"), FUNDING_TIMES)
    if bad.any():
        raise ValueError(f"funding print at {v.index[bad][0]} is not at 00:00, 08:00 or 16:00 UTC")
    if when.has_duplicates:
        raise ValueError(f"duplicate funding print after rounding to the minute: {when[when.duplicated()][0]}")
    prints = pd.Series(v.to_numpy(), index=when).sort_index()
    idx = pd.DatetimeIndex(index)
    if idx.tz is None or str(idx.tz) != "UTC":
        raise ValueError("index must be a tz-aware UTC DatetimeIndex")
    intraday.check_grid(idx, bar_size)
    assert_no_holdout(idx, require_dev=True)
    close = idx + intraday.bar_length(bar_size)
    last = (close - pd.Timedelta(1, unit="ns")).floor(FUNDING_STEP)       # last scheduled time < close
    total = np.zeros(len(idx))
    for k in range(PRINTS_PER_DAY):
        total = total + prints.reindex(last - k * FUNDING_STEP).to_numpy(dtype=float)   # NaN if missing
    return pd.Series(total, index=idx, name="funding_3_prints")


def expanding_percentile(x, *, min_periods) -> pd.Series:
    """For each t: 100 × the share of the past non-NaN values (s < t) strictly below ``x_t`` (B13).

    Past only; strictly below (protocol 6, B4); NaN values of the past are skipped; NaN when ``x_t`` is
    NaN or fewer than ``min_periods`` past values exist. ``min_periods`` is required (the card fixes
    it), an integer ≥ 1. It calls ``market_profile.past_only_percentile``, which already computes
    exactly this (checked on the HAND cases of B13); the only difference is that here ``min_periods``
    has no default and is validated.
    """
    if isinstance(min_periods, bool) or not isinstance(min_periods, (int, np.integer)) or min_periods < 1:
        raise ValueError("min_periods must be an integer ≥ 1")
    return past_only_percentile(x, min_periods=int(min_periods))
