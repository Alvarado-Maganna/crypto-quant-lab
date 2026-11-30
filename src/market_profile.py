"""Small helpers for the descriptive market profile (notebook 13).

Nothing here predicts anything: these functions summarize what already happened.

Units
- Funding rates are **fractions per funding period** (0.0001 = 0.01% = 1 bp per 8 h).
- Costs are in **bps of the notional** (1 bp = 0.01%).
- Days are calendar days (crypto trades every day): a year is 365 days.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

BPS = 1e-4
FUNDING_PER_DAY_8H = 3          # an 8-hour funding interval pays 3 times a day
DAYS_PER_YEAR = 365


# --- Percentiles ------------------------------------------------------------------------------

def percentile_in(values, x):
    """Share (%) of the non-NaN ``values`` that are strictly below ``x``. NaN if none."""
    v = pd.Series(values).dropna().to_numpy()
    if len(v) == 0 or (isinstance(x, float) and math.isnan(x)):
        return float("nan")
    return 100.0 * float((v < x).mean())


def past_only_percentile(x, min_periods=1):
    """For each day t: the percentile of ``x_t`` among the non-NaN values **strictly before** t.

    This is what someone living on day t could have computed (no look-ahead): today's value is
    compared only with the past. NaN where ``x_t`` is NaN or fewer than ``min_periods`` past
    values exist. O(n^2) in the worst case, fine for a few thousand days.
    """
    s = pd.Series(x, dtype=float)
    out = np.full(len(s), np.nan)
    past = []
    for i, value in enumerate(s.to_numpy()):
        if not np.isnan(value) and len(past) >= min_periods:
            out[i] = 100.0 * np.mean(np.asarray(past) < value)
        if not np.isnan(value):
            past.append(value)
    return pd.Series(out, index=s.index)


# --- Stability of an hour-of-day profile -------------------------------------------------------

def hourly_profile_by_month(hourly, value_col, month_col="month", hour_col="hour_utc",
                            stat="median"):
    """Table month x hour (0-23) of the ``stat`` of ``value_col``."""
    return hourly.groupby([month_col, hour_col])[value_col].agg(stat).unstack(hour_col)


def profile_rank_stability(profiles):
    """How stable is the shape of the hour-of-day profile from month to month?

    ``profiles``: month x hour table (``hourly_profile_by_month``). For every month we compute
    the **rank** (Spearman) correlation of its 24-hour profile with (a) the previous month and
    (b) the profile of all the **other** months pooled (median across them, so the month is not
    compared with itself). Returns a DataFrame indexed by month with both columns.
    Rank correlation = 1 means the hours are in exactly the same order.

    Note: "previous month" is the **previous row** of ``profiles``, not the previous calendar
    month. If a month is missing (or was filtered out), the comparison jumps over the gap.
    """
    ranks = profiles.rank(axis=1)
    rows = {}
    months = list(profiles.index)
    for i, m in enumerate(months):
        others = profiles.drop(index=m).median()
        rows[m] = {
            "vs previous month": (ranks.loc[m].corr(ranks.loc[months[i - 1]]) if i else np.nan),
            "vs other months pooled": ranks.loc[m].corr(others.rank()),
        }
    return pd.DataFrame(rows).T


# --- Holding cost spot vs perp ------------------------------------------------------------------

def funding_bps_per_day(rates, per_day=FUNDING_PER_DAY_8H):
    """Mean funding rate x payments per day, in bps of the notional per day (long pays if > 0)."""
    return float(pd.Series(rates, dtype=float).mean()) * per_day / BPS


def holding_cost_bps(days, round_trip_bps, funding_per_day_bps=0.0):
    """Round trip (enter + exit) + funding paid while held, in bps of the notional.

    Assumes the notional stays constant while held (funding is a fraction of the notional at
    each funding time). Spot: ``funding_per_day_bps = 0``.
    """
    return round_trip_bps + np.asarray(days, dtype=float) * funding_per_day_bps


def break_even_days(round_trip_spot_bps, round_trip_perp_bps, funding_per_day_bps):
    """Days held after which spot becomes cheaper than the perp (DERIVED, not measured).

    spot: ``RT_spot``; perp: ``RT_perp + days * funding``. Equal at
    ``days = (RT_spot - RT_perp) / funding``, with ``saved = RT_spot - RT_perp``:

    - saved > 0, funding > 0: the perp is cheaper at first; spot wins after ``saved / funding``.
    - saved >= 0, funding <= 0: the perp is never more expensive -> ``inf``.
    - saved <= 0, funding >= 0: spot is never more expensive -> ``0.0``.
    - saved < 0, funding < 0: the lines cross the **other way** (spot is cheaper at first and the
      perp wins later), so "days until spot becomes cheaper" has no answer -> ``ValueError``.
    """
    saved = round_trip_spot_bps - round_trip_perp_bps
    f = funding_per_day_bps
    if saved < 0 and f < 0:
        raise ValueError("Spot is cheaper to trade and the perp earns funding: the perp becomes "
                         f"cheaper after {saved / f:.2f} days, not spot. Not a spot break-even.")
    if saved >= 0 and f <= 0:
        return float("inf")
    if saved <= 0:
        return 0.0
    return saved / f


# --- Funding by calendar year --------------------------------------------------------------------

def funding_by_year(funding, rate_col="funding_rate", per_day=FUNDING_PER_DAY_8H,
                    expected_per_day=FUNDING_PER_DAY_8H):
    """Per UTC calendar year: n, mean / median rate (bps per period), annualized mean
    (``mean x per_day x 365``, bps of notional per year), share of negative periods (%), first
    and last time, and ``partial`` = the data does not cover the whole year (fewer than
    ``expected_per_day x days in year x 0.99`` rows).
    """
    df = funding[[rate_col]].copy()
    df["year"] = df.index.year
    rows = []
    for year, g in df.groupby("year"):
        r = g[rate_col]
        days = 366 if pd.Timestamp(year=int(year), month=12, day=31).day_of_year == 366 else 365
        rows.append({
            "year": int(year), "n": len(r),
            "first (UTC)": g.index.min(), "last (UTC)": g.index.max(),
            "mean (bps / period)": r.mean() / BPS, "median (bps / period)": r.median() / BPS,
            "annualized mean (bps / yr)": r.mean() * per_day * DAYS_PER_YEAR / BPS,
            "negative (%)": 100.0 * float((r < 0).mean()),
            "partial": len(r) < 0.99 * expected_per_day * days,
        })
    return pd.DataFrame(rows).set_index("year")


# --- Regimes ---------------------------------------------------------------------------------------

def time_in_labels(labels, order=None):
    """Days and share (%) of labelled days spent in each label (NaN = unlabelled, left out)."""
    s = pd.Series(labels).dropna()
    counts = s.value_counts()
    if order is not None:
        counts = counts.reindex(order, fill_value=0)
    return pd.DataFrame({"days": counts, "share (%)": 100.0 * counts / counts.sum()})
