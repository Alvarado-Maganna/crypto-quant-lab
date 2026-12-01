"""Tests for src/metrics.py with small hand-checkable numbers (no data, no network)."""

import math

import numpy as np
import pandas as pd
import pytest

from src.metrics import (aggregate_log_returns, compound_simple_returns, log_returns,
                         log_to_simple, portfolio_simple_return, simple_returns, simple_to_log)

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
