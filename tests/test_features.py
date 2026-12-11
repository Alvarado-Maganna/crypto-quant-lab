"""Tests of src/features.py (decisions B12-B14). Synthetic data only (no file in data/ is read).

Values marked HAND come from ``experiments/code-b-decisions-f5.md`` (computed outside the repo).
"""

import warnings

import numpy as np
import pandas as pd
import pytest

from src import backtest, features, report
from src.validation import HoldoutViolation

FRAC = 1e-9


def ts(s):
    return pd.Timestamp(s, tz="UTC")


# --- expanding_percentile (B13) -------------------------------------------------------------------

def test_expanding_percentile_hand_a():                                               # HAND
    out = features.expanding_percentile(pd.Series([3, 1, 4, 1, 5, 9, 2], dtype=float), min_periods=3)
    np.testing.assert_allclose(out.to_numpy(), [np.nan, np.nan, np.nan, 0, 100, 100, 33.333333333333336],  # HAND
                               rtol=0, atol=FRAC)


def test_expanding_percentile_hand_b():                                               # HAND
    out = features.expanding_percentile(pd.Series([1, np.nan, 2, 3]), min_periods=2)
    np.testing.assert_allclose(out.to_numpy(), [np.nan, np.nan, np.nan, 100], rtol=0, atol=FRAC)  # HAND


def random_with_nan(seed=3, n=120):
    rng = np.random.default_rng(seed)
    x = rng.normal(size=n)
    x[rng.random(n) < 0.15] = np.nan
    return pd.Series(x, index=pd.date_range("2020-01-01", periods=n, freq="D", tz="UTC"))


def test_expanding_percentile_truncation():
    x = random_with_nan()
    full = features.expanding_percentile(x, min_periods=5)
    for t in range(len(x)):
        cut = features.expanding_percentile(x.iloc[:t + 1], min_periods=5).iloc[t]
        assert (np.isnan(cut) and np.isnan(full.iloc[t])) or cut == full.iloc[t]
    assert full.index.equals(x.index)


def test_expanding_percentile_future_does_not_change_the_past():
    x = random_with_nan()
    y = x.copy()
    y.iloc[60:] = 1e6
    a, b = features.expanding_percentile(x, min_periods=5), features.expanding_percentile(y, min_periods=5)
    pd.testing.assert_series_equal(a.iloc[:60], b.iloc[:60])


def test_expanding_percentile_needs_min_periods():
    x = pd.Series([1.0, 2.0, 3.0])
    with pytest.raises(TypeError):
        features.expanding_percentile(x)
    for bad in (0, -1, 1.5, True, None):
        with pytest.raises(ValueError, match="min_periods"):
            features.expanding_percentile(x, min_periods=bad)


# --- daily_funding_signal (B14) -------------------------------------------------------------------

def prints(items):
    return pd.Series([v for _, v in items], index=pd.DatetimeIndex([ts(t) for t, _ in items]), dtype=float)


HAND_PRINTS = [("2020-01-01 00:00:00.007", 0.0001), ("2020-01-01 08:00", 0.0002), ("2020-01-01 16:00", -0.00005),  # HAND
               ("2020-01-02 00:00", 0.0003), ("2020-01-02 08:00", 0.0001), ("2020-01-02 16:00", 0.0001),         # HAND
               ("2020-01-03 00:00", 0.0001), ("2020-01-03 08:00", 0.0001)]                                       # HAND


def test_daily_funding_hand():                                                        # HAND
    out = features.daily_funding_signal(prints(HAND_PRINTS))
    assert list(out.index) == [ts("2020-01-01"), ts("2020-01-02"), ts("2020-01-03")]
    assert out.loc[ts("2020-01-01"), "funding_day"] == pytest.approx(0.00025, abs=FRAC)   # HAND
    assert out.loc[ts("2020-01-02"), "funding_day"] == pytest.approx(0.0005, abs=FRAC)    # HAND
    assert np.isnan(out.loc[ts("2020-01-03"), "funding_day"])                              # HAND
    assert list(out["n_prints"]) == [3, 3, 2]                                              # HAND


def test_daily_funding_missing_day_is_nan():
    items = [(f"2020-01-01 {h}", 0.0001) for h in ("00:00", "08:00", "16:00")] + \
            [(f"2020-01-03 {h}", 0.0001) for h in ("00:00", "08:00", "16:00")]
    out = features.daily_funding_signal(prints(items))
    assert np.isnan(out.loc[ts("2020-01-02"), "funding_day"]) and out.loc[ts("2020-01-02"), "n_prints"] == 0
    assert out.loc[ts("2020-01-03"), "funding_day"] == pytest.approx(0.0003, abs=FRAC)


def test_daily_funding_bad_hour():
    with pytest.raises(ValueError, match="2020-01-01 04:00"):
        features.daily_funding_signal(prints([("2020-01-01 00:00", 0.0001), ("2020-01-01 04:00", 0.0001)]))


def test_daily_funding_duplicates_after_rounding():
    with pytest.raises(ValueError, match="duplicate"):
        features.daily_funding_signal(prints([("2020-01-01 08:00", 0.0001), ("2020-01-01 08:00:00.020", 0.0001)]))


def test_daily_funding_nan_rate():
    with pytest.raises(ValueError, match="NaN"):
        features.daily_funding_signal(prints([("2020-01-01 08:00", np.nan)]))


def test_daily_funding_holdout():
    with pytest.raises(HoldoutViolation):
        features.daily_funding_signal(prints([("2025-11-30 16:00", 0.0001), ("2025-12-01 00:00", 0.0001)]))


def test_daily_funding_holdout_after_rounding():
    """R3 finding 12: 23:59:45 on the last development day passes the first check, but it rounds to
    2025-12-01 00:00 (the seen block): the second check, after rounding, must refuse it."""
    with pytest.raises(HoldoutViolation):
        features.daily_funding_signal(prints([("2025-11-30 16:00", 0.0001), ("2025-11-30 23:59:45", 0.0001)]))


# --- join_non_candle (B12) ------------------------------------------------------------------------

def gbm_bars(seed, n=300, sigma=0.03, start="2019-01-01"):
    rng = np.random.default_rng(seed)
    idx = pd.date_range(start, periods=n, freq="D", tz="UTC")
    close = 100 * np.exp(np.cumsum(rng.normal(0.0005, sigma, n)))
    open_ = np.r_[100.0, close[:-1]]
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close) * 1.01,
                         "low": np.minimum(open_, close) * 0.99, "close": close}, index=idx)


def daily_series(bars, seed=8):
    rng = np.random.default_rng(seed)
    return pd.Series(rng.normal(size=len(bars)), index=bars.index)


def sma20_rule(bars):
    c = bars["close"]
    sma = c.rolling(20, min_periods=20).mean()
    return (c > sma).astype(float).where(sma.notna())


def reads_extra(bars):
    """Long when today's extra value is > 0 (known at the close of the day: causal)."""
    return (bars["extra"] > 0).astype(float)


def reads_extra_tomorrow(bars):
    """Reads tomorrow's extra value: look-ahead."""
    return (bars["extra"].shift(-1) > 0).astype(float).where(bars["extra"].shift(-1).notna())


def test_join_same_pnl_with_and_without_the_column():
    bars = gbm_bars(1)
    joined = features.join_non_candle(bars, daily_series(bars), "extra")
    a = backtest.run(bars, sma20_rule, "2019-02-01", "2019-10-01")
    b = backtest.run(joined, sma20_rule, "2019-02-01", "2019-10-01")
    pd.testing.assert_frame_equal(a.daily, b.daily)
    pd.testing.assert_frame_equal(a.trades, b.trades)
    assert "extra" not in bars.columns                                  # the input is not changed


def test_join_assert_causal_catches_tomorrow():
    bars = gbm_bars(2)
    joined = features.join_non_candle(bars, daily_series(bars), "extra")
    dates = joined.index[[30, 100, 200]]
    backtest.assert_causal(reads_extra, joined, dates)
    with pytest.raises(AssertionError, match="uses the future"):
        backtest.assert_causal(reads_extra_tomorrow, joined, dates)


def test_join_refuses_holdout_and_leaves_bars_alone():
    bars = gbm_bars(3, n=40, start="2025-11-01")
    late = pd.Series(1.0, index=pd.date_range("2025-11-01", "2025-12-05", freq="D", tz="UTC"))
    before = bars.copy()
    with pytest.raises(HoldoutViolation):
        features.join_non_candle(bars.loc[:"2025-11-30"], late, "extra")
    pd.testing.assert_frame_equal(bars, before)


def test_join_name_clash_and_bad_series():
    bars = gbm_bars(4, n=30)
    with pytest.raises(ValueError, match="already has a column"):
        features.join_non_candle(bars, daily_series(bars), "close")
    with pytest.raises(ValueError, match="non-empty str"):
        features.join_non_candle(bars, daily_series(bars), 3)
    intraday = pd.Series(1.0, index=bars.index + pd.Timedelta(hours=8))
    with pytest.raises(ValueError, match="00:00"):
        features.join_non_candle(bars, intraday, "extra")
    with pytest.raises(ValueError, match="strictly increasing"):
        features.join_non_candle(bars, daily_series(bars).iloc[::-1], "extra")
    with pytest.raises(ValueError, match="pd.Series"):
        features.join_non_candle(bars, daily_series(bars).to_frame("x"), "extra")


def test_join_gap_stays_nan():
    bars = gbm_bars(5, n=30)
    s = daily_series(bars).drop(bars.index[10])
    joined = features.join_non_candle(bars, s, "extra")
    assert np.isnan(joined.loc[bars.index[10], "extra"])
    assert joined["extra"].isna().sum() == 1


def test_join_warns_for_dates_that_are_not_candles():
    bars = gbm_bars(6, n=30)
    s = pd.Series(1.0, index=pd.date_range(bars.index[0], periods=33, freq="D", tz="UTC"))
    with pytest.warns(UserWarning, match="3 date"):
        joined = features.join_non_candle(bars, s, "extra")
    assert joined["extra"].notna().all()
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        features.join_non_candle(bars, daily_series(bars), "extra")


def test_build_report_runs_with_an_extra_column():
    bars = gbm_bars(7, n=200, start="2018-01-01")
    joined = features.join_non_candle(bars, daily_series(bars), "extra")
    rep = report.build_report(joined, reads_extra, "2018-01-25", "2018-06-01", seeds=[1], n_trials_after=1,
                              counter_is_floor=False, n_reps=2)
    assert rep.base["rows"]["strategy"]["round_trips"] > 0
