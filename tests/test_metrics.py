"""Tests for src/metrics.py with small hand-checkable numbers (no data, no network)."""

import math

import numpy as np
import pandas as pd
import pytest

from src.metrics import (aggregate_log_returns, compound_simple_returns, consecutive_log_returns,
                         historical_var_es, log_returns, log_to_simple, moments,
                         normal_tail_probability, normal_var_es, portfolio_simple_return,
                         simple_returns, simple_to_log)

PRICES = pd.Series([100.0, 110.0, 99.0])   # +10%, then -10%


def test_simple_returns_up_then_down():
    r = simple_returns(PRICES)
    assert list(r.round(12)) == [0.10, -0.10]


def test_log_returns_sum_and_back_to_simple():
    l = log_returns(PRICES)
    assert l.iloc[0] == pytest.approx(math.log(1.1))
    assert l.iloc[1] == pytest.approx(math.log(0.9))
    total = aggregate_log_returns(l)
    assert total == pytest.approx(-0.01005, abs=1e-5)          # ln(0.99)
    assert total == pytest.approx(math.log(99 / 100))
    assert log_to_simple(total) == pytest.approx(-0.01)         # exp(-0.01005) - 1


def test_time_aggregation_of_simple_returns_compounds_not_sums():
    r = simple_returns(PRICES)
    assert compound_simple_returns(r) == pytest.approx(-0.01)   # the true -1%
    assert r.sum() == pytest.approx(0.0)                        # naive sum says 0%: wrong


def test_conversions_are_inverse():
    r = np.array([-0.5, -0.1, 0.0, 0.1, 2.0])
    assert np.allclose(log_to_simple(simple_to_log(r)), r)


def test_simple_to_log_rejects_total_loss():
    with pytest.raises(ValueError):
        simple_to_log(-1.0)


def test_prices_must_be_positive():
    with pytest.raises(ValueError):
        simple_returns([100.0, 0.0])
    with pytest.raises(ValueError):
        log_returns([100.0, -1.0])


def test_portfolio_50_50_simple_is_zero_and_weighted_logs_are_wrong():
    simple = pd.Series({"BTC": 0.10, "ETH": -0.10})
    weights = {"BTC": 0.5, "ETH": 0.5}
    assert portfolio_simple_return(simple, weights) == pytest.approx(0.0)
    # Wrong method: weight the LOG returns, then convert back.
    wrong = log_to_simple(0.5 * math.log(1.1) + 0.5 * math.log(0.9))
    assert wrong == pytest.approx(math.sqrt(0.99) - 1)          # about -0.50%
    assert wrong == pytest.approx(-0.005013, abs=1e-6)


def test_portfolio_over_several_periods_and_weight_checks():
    frame = pd.DataFrame({"ETH": [-0.10, 0.20], "BTC": [0.10, 0.00]})
    out = portfolio_simple_return(frame, {"BTC": 0.75, "ETH": 0.25})   # aligned by name
    assert list(out.round(12)) == [0.05, 0.05]
    with pytest.raises(ValueError, match="sum to 1"):
        portfolio_simple_return(frame, {"BTC": 0.5, "ETH": 0.6})
    with pytest.raises(ValueError, match="missing"):
        portfolio_simple_return(frame, {"BTC": 1.0, "SOL": 0.0})


def test_portfolio_missing_return_gives_nan_not_zero():
    frame = pd.DataFrame({"BTC": [0.10], "ETH": [np.nan]})
    assert np.isnan(portfolio_simple_return(frame, {"BTC": 0.75, "ETH": 0.25}).iloc[0])
    single = pd.Series({"BTC": 0.10, "ETH": np.nan})
    assert np.isnan(portfolio_simple_return(single, {"BTC": 0.75, "ETH": 0.25}))
    with pytest.raises(ValueError, match="missing"):
        portfolio_simple_return(pd.Series({"BTC": 0.10}), {"BTC": 0.75, "ETH": 0.25})


def test_compound_simple_returns_propagates_nan():
    assert np.isnan(compound_simple_returns([0.1, np.nan]))


# ---------------------------------------------------------------- notebook 15: distributions


def test_moments_of_a_small_symmetric_sample():
    m = moments([-2.0, -1.0, 0.0, 1.0, 2.0])
    assert m["n"] == 5 and m["mean"] == pytest.approx(0.0)
    assert m["sigma"] == pytest.approx(math.sqrt(2.5))        # sum of squares 10 / (5 - 1)
    assert m["skewness"] == pytest.approx(0.0)
    # m2 = 2, m4 = (16 + 1 + 0 + 1 + 16) / 5 = 6.8 -> raw 6.8 / 4 = 1.7, excess -1.3
    assert m["raw kurtosis"] == pytest.approx(1.7)
    assert m["excess kurtosis"] == pytest.approx(-1.3)


def test_moments_skewness_sign_and_nan_skipped():
    m = moments([0.0, 0.0, 0.0, 3.0, np.nan])                 # one big up move: right skew
    assert m["n"] == 4 and m["skewness"] > 0
    # dev = [-.75, -.75, -.75, 2.25]; m2 = 1.6875, m3 = 2.53125 -> g1 = 2.53125 / 1.6875**1.5
    assert m["skewness"] == pytest.approx(2.53125 / 1.6875 ** 1.5)
    assert moments([0.0, 0.0, 0.0, -3.0])["skewness"] < 0


def test_normal_tail_probability_known_values():
    assert normal_tail_probability(0, "both") == pytest.approx(1.0)
    assert normal_tail_probability(1.959964, "both") == pytest.approx(0.05, abs=1e-6)
    assert normal_tail_probability(3, "both") == pytest.approx(0.0026998, abs=1e-6)
    assert normal_tail_probability(3, "left") == normal_tail_probability(3, "right")
    assert normal_tail_probability(1.644854, "right") == pytest.approx(0.05, abs=1e-6)
    with pytest.raises(ValueError):
        normal_tail_probability(3, "up")


def test_historical_var_es_on_one_to_hundred():
    # returns -0.01, -0.02, ..., -1.00 (losses 1%..100%); 1% quantile with linear interpolation
    r = -np.arange(1, 101) / 100
    var, es = historical_var_es(r, 0.99)
    assert var == pytest.approx(0.9901)       # quantile at position 0.99 between -1.00 and -0.99
    assert es == pytest.approx(1.0)           # only -1.00 is at or below that quantile
    var95, es95 = historical_var_es(r, 0.95)
    assert var95 == pytest.approx(0.9505)
    assert es95 == pytest.approx(np.mean([0.96, 0.97, 0.98, 0.99, 1.0]))
    assert es95 >= var95


def test_normal_var_es_standard_normal():
    var, es = normal_var_es(0.0, 1.0, 0.99)
    assert var == pytest.approx(2.326348, abs=1e-6)
    assert es == pytest.approx(2.665214, abs=1e-6)          # pdf(2.326) / 0.01
    var95, es95 = normal_var_es(0.001, 0.02, 0.95)          # mean shifts, sigma scales
    assert var95 == pytest.approx(-0.001 + 0.02 * 1.644854, abs=1e-8)
    assert es95 == pytest.approx(-0.001 + 0.02 * 2.062713, abs=1e-8)
    with pytest.raises(ValueError):
        normal_var_es(0.0, 0.0)


def test_consecutive_log_returns_drops_the_return_across_a_gap():
    idx = pd.to_datetime(["2024-01-01 00:00", "2024-01-01 01:00", "2024-01-01 04:00",
                          "2024-01-01 05:00"], utc=True)
    prices = pd.Series([100.0, 110.0, 121.0, 121.0], index=idx)
    l = consecutive_log_returns(prices, pd.Timedelta(hours=1))
    assert list(l.index) == [idx[1], idx[3]]                 # 01:00 -> 04:00 jump is dropped
    assert l.iloc[0] == pytest.approx(math.log(1.1)) and l.iloc[1] == pytest.approx(0.0)


def test_moments_rejects_constant_returns():
    with pytest.raises(ValueError):
        moments([0.01, 0.01, 0.01])


def test_var_es_reject_bad_levels():
    for bad in (0.0, 1.0, 1.5):
        with pytest.raises(ValueError):
            historical_var_es([-0.01, 0.02, 0.0], bad)
        with pytest.raises(ValueError):
            normal_var_es(0.0, 0.01, bad)


def test_consecutive_log_returns_rejects_bad_input():
    with pytest.raises(TypeError):
        consecutive_log_returns([100.0, 101.0], pd.Timedelta(hours=1))
    idx = pd.to_datetime(["2024-01-01 01:00", "2024-01-01 00:00"], utc=True)
    with pytest.raises(ValueError):
        consecutive_log_returns(pd.Series([100.0, 101.0], index=idx), pd.Timedelta(hours=1))


# --- Sampling uncertainty (notebook 16) -------------------------------------------------

from src.metrics import bootstrap_ci, mean_ci, resample_indices, standard_error, years_needed  # noqa: E402


def test_standard_error_by_hand_and_ignores_nan():
    # x = [1, 2, 3, 4]: mean 2.5, sample variance 5/3, SE = sqrt(5/3) / 2
    assert standard_error([1, 2, 3, 4]) == pytest.approx(math.sqrt(5 / 3) / 2)
    assert standard_error([1, 2, np.nan, 3, 4]) == pytest.approx(math.sqrt(5 / 3) / 2)


def test_standard_error_needs_two_values():
    with pytest.raises(ValueError):
        standard_error([1.0])


def test_mean_ci_by_hand():
    m, lo, hi = mean_ci([1, 2, 3, 4], level=0.95)
    se = math.sqrt(5 / 3) / 2
    assert m == 2.5
    assert lo == pytest.approx(2.5 - 1.959964 * se, abs=1e-6)
    assert hi == pytest.approx(2.5 + 1.959964 * se, abs=1e-6)
    _, lo90, hi90 = mean_ci([1, 2, 3, 4], level=0.90)
    assert hi90 - lo90 < hi - lo                      # a lower level gives a narrower interval


def test_resample_length_is_n():
    for block_len in (None, 1, 7, 20, 60, 500):
        assert len(resample_indices(101, block_len, rng=0)) == 101


def test_block_resample_keeps_runs_of_consecutive_positions():
    idx = resample_indices(50, block_len=10, rng=3)
    steps = np.diff(idx) % 50                          # wrap-around counts as consecutive
    # inside each block of 10 the next position is always +1 (mod n)
    for b in range(5):
        assert (steps[b * 10: b * 10 + 9] == 1).all()


def test_resample_rejects_bad_block_len():
    with pytest.raises(ValueError):
        resample_indices(10, block_len=0)
    with pytest.raises(ValueError):
        resample_indices(10, block_len=2.5)


def test_bootstrap_is_reproducible_with_seed():
    x = np.random.default_rng(1).normal(size=200)
    a = bootstrap_ci(x, np.mean, n_boot=300, block_len=10, seed=42)
    b = bootstrap_ci(x, np.mean, n_boot=300, block_len=10, seed=42)
    c = bootstrap_ci(x, np.mean, n_boot=300, block_len=10, seed=43)
    assert a == b
    assert a != c
    assert a[0] == pytest.approx(x.mean())             # the estimate is the statistic on the data


def test_block_len_1_matches_iid_in_distribution():
    # a circular block of length 1 is one uniform draw: same distribution as the i.i.d. bootstrap
    x = np.random.default_rng(2).normal(size=300)
    _, lo_iid, hi_iid = bootstrap_ci(x, np.mean, n_boot=4_000, seed=5)
    _, lo_b1, hi_b1 = bootstrap_ci(x, np.mean, n_boot=4_000, block_len=1, seed=6)
    width = hi_iid - lo_iid
    assert hi_b1 - lo_b1 == pytest.approx(width, rel=0.08)
    assert lo_b1 == pytest.approx(lo_iid, abs=0.05 * width)


def test_coverage_is_about_95_percent_on_simulated_normals():
    rng = np.random.default_rng(7)
    true_mean, n, trials = 0.3, 80, 400
    hits_analytic = hits_boot = 0
    for i in range(trials):
        x = rng.normal(true_mean, 1.0, n)
        _, lo, hi = mean_ci(x)
        hits_analytic += lo <= true_mean <= hi
        if i < 150:                                     # bootstrap is slower: fewer trials
            _, lo, hi = bootstrap_ci(x, np.mean, n_boot=400, seed=i)
            hits_boot += lo <= true_mean <= hi
    assert 0.91 <= hits_analytic / trials <= 0.98
    assert 0.87 <= hits_boot / 150 <= 0.99


def test_bootstrap_of_several_columns_through_positions():
    a = np.array([1.0, 2.0, 3.0, 4.0])
    b = np.array([10.0, 20.0, 30.0, 40.0])
    est, lo, hi = bootstrap_ci(np.arange(4), lambda i: (b[i] - a[i]).mean(), n_boot=200, seed=0)
    assert est == pytest.approx(22.5)
    assert lo <= est <= hi


def test_years_needed():
    assert years_needed(1.0) == 4
    assert years_needed(2.0) == pytest.approx(1.0)
    assert years_needed(0.5, t_target=3.0) == pytest.approx(36.0)
    assert list(years_needed(np.array([1.0, 2.0]))) == [4.0, 1.0]


def test_years_needed_is_nan_for_non_positive_sharpe():
    assert math.isnan(years_needed(0.0))
    assert math.isnan(years_needed(-1.0))                 # not 4 years: squaring must not hide the sign
    out = years_needed(np.array([-0.5, 0.0, 0.5]))
    assert np.isnan(out[0]) and np.isnan(out[1]) and out[2] == pytest.approx(16.0)
