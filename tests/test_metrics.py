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
