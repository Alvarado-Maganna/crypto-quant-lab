"""Return conversions: simple vs. log returns, and how each one aggregates (notebook 14).

Definitions:
- Simple return: ``r = P_t / P_{t-1} - 1``. Simple returns **add across assets** (a portfolio's
  return is the weighted sum of its assets' simple returns) but **compound over time**
  (``prod(1 + r) - 1``).
- Log return: ``l = ln(P_t / P_{t-1}) = ln(1 + r)``. Log returns **add over time** (their sum is
  ``ln(P_end / P_start)``) but do **not** add across assets.

Inputs can be pandas Series / DataFrames or NumPy arrays. "Consecutive" means consecutive rows:
check for missing periods before computing returns (a gap would hide a multi-period return).

This module will grow in M8 (performance metrics); for now it holds only the conversions.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def simple_to_log(simple):
    """Log return from a simple return: ``ln(1 + r)``. Needs ``r > -1`` (price stays above 0)."""
    simple_arr = np.asarray(simple, dtype=float)
    if np.any(simple_arr[~np.isnan(simple_arr)] <= -1):
        raise ValueError("a simple return <= -1 (price <= 0) has no log return")
    return np.log1p(simple)


def log_to_simple(log_ret):
    """Simple return from a log return: ``exp(l) - 1``."""
    return np.expm1(log_ret)


def _check_prices(prices):
    values = np.asarray(prices, dtype=float)
    if np.any(values[~np.isnan(values)] <= 0):
        raise ValueError("prices must be > 0")


def simple_returns(prices):
    """``P_t / P_{t-1} - 1`` between consecutive rows; the first row (no previous price) is dropped."""
    _check_prices(prices)
    prices = pd.Series(prices) if not isinstance(prices, (pd.Series, pd.DataFrame)) else prices
    return (prices / prices.shift(1) - 1).iloc[1:]


def log_returns(prices):
    """``ln(P_t / P_{t-1})`` between consecutive rows; the first row is dropped."""
    _check_prices(prices)
    prices = pd.Series(prices) if not isinstance(prices, (pd.Series, pd.DataFrame)) else prices
    return np.log(prices).diff().iloc[1:]


def aggregate_log_returns(log_ret):
    """Total log return over a period: the plain **sum** of the per-period log returns.

    Equals ``ln(P_end / P_start)``; ``log_to_simple`` turns it into the period's simple return.
    NaNs are not skipped (a NaN means a missing period, so the total is unknown).
    """
    return np.sum(np.asarray(log_ret, dtype=float))


def compound_simple_returns(simple):
    """Total simple return over a period: ``prod(1 + r) - 1`` (NOT the sum of the r's).

    NaNs are not skipped: a missing period makes the total NaN (unknown).
    """
    return np.prod(1 + np.asarray(simple, dtype=float)) - 1


def portfolio_simple_return(simple, weights):
    """Return of a portfolio held over one period: ``sum_i w_i * r_i`` with **simple** returns.

    ``simple``: one value per asset (Series / array), or a DataFrame with one column per asset and
    one row per period (weights rebalanced to ``weights`` at the start of every period).
    ``weights``: same assets (a Series / dict is aligned by name), fully invested: they must sum
    to 1. Weighting **log** returns this way is wrong (see the tests): convert to simple first.
    A missing return (NaN) for any asset makes that period's result NaN (never counted as 0), and
    an asset without a weight (or a weight without an asset) raises ``ValueError``.
    """
    if isinstance(weights, dict):
        weights = pd.Series(weights, dtype=float)
    w = np.asarray(weights, dtype=float)
    if not np.isclose(w.sum(), 1.0):
        raise ValueError(f"weights must sum to 1 (fully invested), got {w.sum():.6f}")
    if isinstance(simple, pd.DataFrame):
        if isinstance(weights, pd.Series):
            weights = weights.reindex(simple.columns)
            if weights.isna().any():
                raise ValueError("weights are missing for some assets")
        return simple.mul(np.asarray(weights, dtype=float), axis=1).sum(axis=1, skipna=False)
    if isinstance(simple, pd.Series) and isinstance(weights, pd.Series):
        if set(simple.index) != set(weights.index):
            raise ValueError("weights are missing for some assets (or given for absent ones)")
        simple = simple.reindex(weights.index)
    return float(np.dot(np.asarray(simple, dtype=float), w))
