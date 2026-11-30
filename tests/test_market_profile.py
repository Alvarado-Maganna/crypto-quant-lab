"""Tests for src/market_profile.py and src/data/bybit.py (no network)."""

import math

import numpy as np
import pandas as pd
import pytest

from src.data.bybit import bybit_funding_frame, call_bybit, fetch_bybit_funding
from src.market_profile import (break_even_days, funding_bps_per_day, funding_by_year,
                                holding_cost_bps, hourly_profile_by_month, past_only_percentile,
                                percentile_in, profile_rank_stability, time_in_labels)

H8 = 8 * 3_600_000
T0 = int(pd.Timestamp("2021-01-01", tz="UTC").timestamp() * 1000)


# --- percentiles -----------------------------------------------------------------------------

def test_percentile_in_counts_strictly_below():
    assert percentile_in([1, 2, 3, 4], 3) == 50.0
    assert percentile_in([1, 2, np.nan], 5) == 100.0
    assert math.isnan(percentile_in([], 1.0))


def test_past_only_percentile_uses_only_earlier_days():
    x = pd.Series([1.0, 3.0, 2.0, np.nan, 10.0])
    p = past_only_percentile(x)
    assert math.isnan(p[0])            # nothing before day 0
    assert p[1] == 100.0               # 3 > 1
    assert p[2] == 50.0                # 2 vs [1, 3]
    assert math.isnan(p[3])            # NaN stays NaN and is not added to the past
    assert p[4] == 100.0               # 10 vs [1, 3, 2]


def test_past_only_percentile_does_not_change_when_future_is_cut():
    rng = np.random.default_rng(0)
    x = pd.Series(rng.normal(size=200))
    full, cut = past_only_percentile(x, min_periods=10), past_only_percentile(x[:120], min_periods=10)
    pd.testing.assert_series_equal(full[:120], cut)


# --- profile stability --------------------------------------------------------------------------

def _hourly(months, shape):
    rows = [{"month": m, "hour_utc": h, "v": shape(m, h)} for m in months for h in range(24)]
    return pd.DataFrame(rows)


def test_identical_profiles_have_rank_corr_one():
    prof = hourly_profile_by_month(_hourly(["a", "b", "c"], lambda m, h: h * 2.0 + 1), "v")
    st = profile_rank_stability(prof)
    assert math.isnan(st.loc["a", "vs previous month"])
    assert np.allclose(st["vs other months pooled"], 1.0)
    assert np.allclose(st["vs previous month"].dropna(), 1.0)


def test_reversed_profile_has_rank_corr_minus_one():
    prof = hourly_profile_by_month(_hourly(["a", "b"], lambda m, h: h if m == "a" else -h), "v")
    st = profile_rank_stability(prof)
    assert st.loc["b", "vs previous month"] == pytest.approx(-1.0)


# --- holding cost -------------------------------------------------------------------------------

def test_funding_bps_per_day_is_mean_times_three():
    assert funding_bps_per_day([0.0001, 0.0001, 0.0001]) == pytest.approx(3.0)
    assert funding_bps_per_day([0.0002, 0.0]) == pytest.approx(3.0)


def test_holding_cost_and_break_even_meet():
    rt_spot, rt_perp, f = 20.0, 10.0, 2.5
    d = break_even_days(rt_spot, rt_perp, f)
    assert d == pytest.approx(4.0)
    assert holding_cost_bps(d, rt_perp, f) == pytest.approx(holding_cost_bps(d, rt_spot))
    assert holding_cost_bps([0, 1], rt_perp, f).tolist() == [10.0, 12.5]


def test_break_even_edge_cases():
    assert break_even_days(20.0, 10.0, 0.0) == float("inf")
    assert break_even_days(20.0, 10.0, -1.0) == float("inf")
    assert break_even_days(10.0, 10.0, 3.0) == 0.0
    assert break_even_days(5.0, 10.0, 3.0) == 0.0          # spot cheaper and the perp pays funding
    assert break_even_days(10.0, 10.0, -1.0) == float("inf")


def test_break_even_refuses_the_reversed_crossing():
    # spot cheaper to trade, but the perp earns funding: the perp wins later, not spot
    with pytest.raises(ValueError, match="not spot"):
        break_even_days(5.0, 10.0, -1.0)


# --- funding by year ----------------------------------------------------------------------------

def test_funding_by_year_flags_partial_years_and_annualizes():
    idx = pd.date_range("2021-01-01", "2022-12-31 16:00", freq="8h", tz="UTC")
    rates = pd.Series(0.0001, index=idx)
    rates[idx.year == 2022] = -0.0001
    df = pd.DataFrame({"funding_rate": rates})
    out = funding_by_year(df)
    assert out.loc[2021, "annualized mean (bps / yr)"] == pytest.approx(365 * 3)
    assert out.loc[2022, "negative (%)"] == 100.0
    assert not out["partial"].any()
    half = funding_by_year(df[df.index < "2021-07-01"])
    assert bool(half.loc[2021, "partial"])


def test_time_in_labels_shares_sum_to_100():
    t = time_in_labels(["a", "a", "b", None], order=["a", "b", "c"])
    assert t["days"].tolist() == [2, 1, 0]
    assert t["share (%)"].sum() == pytest.approx(100.0)


# --- Bybit funding download ----------------------------------------------------------------------

class FakeBybit:
    """Newest-first pages of at most ``limit`` rows with time <= endTime, like Bybit v5."""

    def __init__(self, n, first_ms=T0):
        self.times = [first_ms + i * H8 for i in range(n)]
        self.calls = []

    def __call__(self, params):
        self.calls.append(params)
        rows = [t for t in self.times if t <= params["endTime"]][::-1][:params["limit"]]
        return {"retCode": 0, "retMsg": "OK", "result": {"list": [
            {"symbol": "BTCUSDT", "fundingRate": "0.0001", "fundingRateTimestamp": str(t)}
            for t in rows]}}


def test_bybit_pagination_gets_every_row_once_oldest_first():
    api = FakeBybit(450)
    df = fetch_bybit_funding(api, "BTCUSDT", T0, T0 + 450 * H8, sleep=lambda s: None)
    assert len(df) == 450 and df.index.is_monotonic_increasing and df.index.is_unique
    assert df["funding_time_ms"].iloc[0] == T0
    assert len(api.calls) == 3            # 200 + 200 + 50 (reaches the start)


def test_bybit_window_is_half_open():
    api = FakeBybit(30)
    df = fetch_bybit_funding(api, "BTCUSDT", T0 + 5 * H8, T0 + 10 * H8, sleep=lambda s: None)
    assert df["funding_time_ms"].tolist() == [T0 + i * H8 for i in range(5, 10)]


def test_bybit_rate_limit_backs_off_then_succeeds():
    answers = [{"retCode": 10006, "retMsg": "Too many visits"},
               {"retCode": 0, "retMsg": "OK", "result": {"list": []}}]
    sleeps = []
    out = call_bybit(lambda p: answers.pop(0), {}, sleep=sleeps.append)
    assert out["retCode"] == 0 and sleeps == [10.0]


def test_bybit_rate_limit_gives_up_after_retries():
    with pytest.raises(RuntimeError, match="10006"):
        call_bybit(lambda p: {"retCode": 10006, "retMsg": "Too many visits"}, {},
                   max_retries=2, sleep=lambda s: None)


@pytest.mark.parametrize("message", ["bybit 403 Forbidden", "bybit 418 I'm a teapot",
                                     "bybit 451 Unavailable For Legal Reasons"])
def test_bybit_stop_codes_stop_without_retry(message):
    import ccxt
    calls = []

    def fetch(params):
        calls.append(1)
        raise ccxt.NetworkError(message)

    with pytest.raises(PermissionError):
        call_bybit(fetch, {}, sleep=lambda s: None)
    assert len(calls) == 1


def test_bybit_code_inside_a_timestamp_is_retried_not_stopped():
    import ccxt
    answers = [ccxt.NetworkError("timeout at 1760119200451"),
               {"retCode": 0, "retMsg": "OK", "result": {"list": []}}]

    def fetch(params):
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    assert call_bybit(fetch, {}, sleep=lambda s: None)["retCode"] == 0


def test_bybit_stuck_page_raises_instead_of_returning_partial_data():
    api = FakeBybit(450)

    def ignores_end_time(params):          # always answers the newest page
        return api({**params, "endTime": T0 + 10_000 * H8})

    with pytest.raises(RuntimeError, match="stuck"):
        fetch_bybit_funding(ignores_end_time, "BTCUSDT", T0, T0 + 450 * H8, sleep=lambda s: None)


def test_bybit_conflicting_rows_raise():
    rows = [{"symbol": "BTCUSDT", "fundingRate": r, "fundingRateTimestamp": str(T0)}
            for r in ("0.0001", "0.0002")]
    with pytest.raises(ValueError, match="Conflicting"):
        bybit_funding_frame(rows, "BTCUSDT", T0, T0 + H8)
