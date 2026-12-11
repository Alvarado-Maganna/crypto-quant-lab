"""Features that are not candles (Phase 5, code B; decisions B12-B14 of ``experiments/code-b-decisions-f5.md``).

- ``join_non_candle``: the guard of protocol v1.1 1.2.c for a non-candle series (funding, a signal of
  another source) before it enters the bars a rule reads (B12).
- ``daily_funding_signal``: daily funding from the 8-hour prints (plan D8, B14).
- ``expanding_percentile``: past-only percentile, strictly below (protocol 6, B4; B13).

Times in UTC. Synthetic data only in the tests.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

from src import backtest
from src.market_profile import past_only_percentile
from src.validation import assert_no_holdout

FUNDING_TIMES = ("00:00", "08:00", "16:00")       # UTC times of the funding prints (plan D8)
PRINTS_PER_DAY = len(FUNDING_TIMES)


def _check_utc_series(series, what):
    if not isinstance(series, pd.Series):
        raise ValueError(f"{what} must be a pd.Series")
    idx = series.index
    if not isinstance(idx, pd.DatetimeIndex) or idx.tz is None or str(idx.tz) != "UTC":
        raise ValueError(f"{what} must have a tz-aware UTC DatetimeIndex")


def join_non_candle(bars, series, name) -> pd.DataFrame:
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
    """
    assert_no_holdout(series, require_dev=True)
    _check_utc_series(series, "series")
    idx = series.index
    if not (idx.is_unique and idx.is_monotonic_increasing):
        raise ValueError("series index must be strictly increasing (sorted, without duplicates)")
    if not idx.normalize().equals(idx):
        raise ValueError("series must be daily: every timestamp at 00:00 UTC")
    backtest._check_bars(bars)
    if not isinstance(name, str) or not name:
        raise ValueError("name must be a non-empty str")
    if name in bars.columns:
        raise ValueError(f"bars already has a column {name!r}")
    extra = int((~idx.isin(bars.index)).sum())
    if extra:
        warnings.warn(f"{extra} date(s) of {name!r} are not candles of bars: dropped", UserWarning, stacklevel=2)
    out = bars.copy()
    out[name] = series.reindex(bars.index).astype(float)
    return out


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
