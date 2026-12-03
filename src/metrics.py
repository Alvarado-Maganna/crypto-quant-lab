"""Return conversions: simple vs. log returns, and how each one aggregates (notebook 14).

Definitions:
- Simple return: ``r = P_t / P_{t-1} - 1``. Simple returns **add across assets** (a portfolio's
  return is the weighted sum of its assets' simple returns) but **compound over time**
  (``prod(1 + r) - 1``).
- Log return: ``l = ln(P_t / P_{t-1}) = ln(1 + r)``. Log returns **add over time** (their sum is
  ``ln(P_end / P_start)``) but do **not** add across assets.

Inputs can be pandas Series / DataFrames or NumPy arrays. "Consecutive" means consecutive rows:
check for missing periods before computing returns (a gap would hide a multi-period return).

Notebook 15 adds distribution tools: moments, normal tail probabilities, historical and normal
VaR / ES, and log returns that skip gaps. Notebook 16 adds sampling uncertainty: standard error,
analytic and bootstrap confidence intervals (i.i.d. or circular block), and the years of data a
Sharpe ratio needs to reach a target t-statistic. Performance metrics come in M8.
"""

from __future__ import annotations

from statistics import NormalDist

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


# --------------------------------------------------------------------------------------
# Distributions and tails (notebook 15)
# --------------------------------------------------------------------------------------
# Conventions:
# - Moments use the plain sample formulas below (no small-sample bias correction except ddof=1
#   for sigma). Skewness g1 = m3 / m2**1.5 and excess kurtosis g2 = m4 / m2**2 - 3, where
#   m_k = mean((x - mean)**k). With this convention a normal distribution has skewness 0,
#   excess kurtosis 0 and "raw" kurtosis 3.
# - VaR and ES are reported as **positive losses** in the same units as the returns
#   (e.g. 0.05 = a loss of 5% in log terms). VaR at level 99% is the loss exceeded on 1% of days.

_STD_NORMAL = NormalDist()


def _clean(x):
    """Returns as a float array without NaNs (raise if nothing is left)."""
    arr = np.asarray(x, dtype=float)
    arr = arr[~np.isnan(arr)]
    if arr.size == 0:
        raise ValueError("no non-NaN returns")
    return arr


def consecutive_log_returns(prices, step):
    """Log returns only between rows exactly ``step`` apart (a ``pd.Timedelta``).

    ``prices`` must be a Series indexed by time, sorted. When candles are missing (e.g. an
    exchange maintenance), the return across the hole would cover several periods at once; it
    is **dropped**, not kept and not filled. Each kept return is dated by its second candle.
    """
    if not isinstance(prices, pd.Series):
        raise TypeError("prices must be a pd.Series indexed by time")
    if not prices.index.is_monotonic_increasing:
        raise ValueError("prices must be sorted by time")
    l = log_returns(prices)
    gaps = prices.index.to_series().diff().iloc[1:]
    return l[(gaps == step).to_numpy()]


def moments(x):
    """n, mean, sigma (ddof=1), skewness, excess kurtosis (normal = 0) and raw kurtosis (normal = 3)."""
    arr = _clean(x)
    dev = arr - arr.mean()
    m2, m3, m4 = (dev ** 2).mean(), (dev ** 3).mean(), (dev ** 4).mean()
    if m2 == 0:
        raise ValueError("all returns are equal: skewness and kurtosis are undefined")
    excess = m4 / m2 ** 2 - 3
    return {"n": int(arr.size), "mean": float(arr.mean()), "sigma": float(arr.std(ddof=1)),
            "skewness": float(m3 / m2 ** 1.5), "excess kurtosis": float(excess),
            "raw kurtosis": float(excess + 3)}


def normal_tail_probability(k, side="both"):
    """P(Z < -k) ("left"), P(Z > k) ("right") or P(|Z| > k) ("both") for a standard normal Z."""
    left = _STD_NORMAL.cdf(-k)
    if side == "left" or side == "right":
        return left
    if side == "both":
        return 2 * left
    raise ValueError("side must be 'left', 'right' or 'both'")


def historical_var_es(returns, level=0.99):
    """Historical VaR and ES at ``level`` as positive losses: ``(var, es)``.

    VaR = minus the (1 - level) quantile of the returns (numpy's default linear interpolation).
    ES = minus the mean of the returns at or below that quantile (the average of the bad tail).
    """
    if not 0 < level < 1:
        raise ValueError("level must be between 0 and 1")
    arr = _clean(returns)
    q = np.quantile(arr, 1 - level)
    return float(-q), float(-arr[arr <= q].mean())


def normal_var_es(mean, sigma, level=0.99):
    """VaR and ES of a normal(mean, sigma) at ``level`` as positive losses: ``(var, es)``.

    With z = the (1 - level) quantile of the standard normal (negative):
    VaR = -(mean + sigma * z) and ES = -(mean - sigma * pdf(z) / (1 - level)).
    """
    if not 0 < level < 1:
        raise ValueError("level must be between 0 and 1")
    if sigma <= 0:
        raise ValueError("sigma must be > 0")
    z = _STD_NORMAL.inv_cdf(1 - level)
    return float(-(mean + sigma * z)), float(-(mean - sigma * _STD_NORMAL.pdf(z) / (1 - level)))


# --------------------------------------------------------------------------------------
# Sampling uncertainty (notebook 16)
# --------------------------------------------------------------------------------------
# A mean computed from data is itself a random number: another sample would give another value.
# The standard error (SE) is the typical size of that sampling error. Confidence intervals here:
# - analytic: mean +- z * SE, with z from the normal (1.96 at 95%); assumes independent draws;
# - bootstrap: resample the data many times, recompute the statistic, and take the middle
#   ``level`` share of the results (percentile interval). The i.i.d. bootstrap draws single
#   observations; the **circular block** bootstrap draws runs of ``block_len`` consecutive
#   observations (wrapping from the end back to the start), so short-range dependence such as
#   volatility clustering survives inside each block.


def standard_error(x):
    """Standard error of the mean: sample sigma (ddof=1) / sqrt(n). NaNs are ignored."""
    arr = _clean(x)
    if arr.size < 2:
        raise ValueError("need at least 2 non-NaN values")
    return float(arr.std(ddof=1) / np.sqrt(arr.size))


def _z_of_level(level):
    if not 0 < level < 1:
        raise ValueError("level must be between 0 and 1")
    return _STD_NORMAL.inv_cdf(0.5 + level / 2)


def mean_ci(x, level=0.95):
    """Analytic confidence interval of the mean: ``(mean, low, high)`` with mean +- z * SE.

    z comes from the normal distribution (1.96 at 95%). Valid for independent observations and
    a large enough n; NaNs are ignored.
    """
    arr = _clean(x)
    z = _z_of_level(level)
    se = standard_error(arr)
    m = float(arr.mean())
    return m, m - z * se, m + z * se


def resample_indices(n, block_len=None, rng=None):
    """Positions ``0..n-1`` of one bootstrap resample of a series of length ``n``.

    ``block_len=None``: i.i.d., each position drawn independently and uniformly.
    ``block_len=b``: circular blocks, ceil(n / b) blocks of b consecutive positions, each starting
    at a uniform random position and wrapping past ``n - 1`` back to 0; cut to length n.
    """
    rng = np.random.default_rng(rng)
    if n < 1:
        raise ValueError("n must be >= 1")
    if block_len is None:
        return rng.integers(0, n, size=n)
    if int(block_len) != block_len or block_len < 1:
        raise ValueError("block_len must be a positive integer or None")
    block_len = int(block_len)
    n_blocks = -(-n // block_len)                       # ceil(n / block_len)
    starts = rng.integers(0, n, size=n_blocks)
    idx = (starts[:, None] + np.arange(block_len)[None, :]) % n
    return idx.ravel()[:n]


def bootstrap_ci(x, stat=np.mean, n_boot=5_000, level=0.95, block_len=None, seed=None):
    """Bootstrap percentile interval of ``stat``: ``(estimate, low, high)``.

    ``estimate`` = ``stat`` on the original data. Each of the ``n_boot`` resamples has the same
    length n as the data (``resample_indices``); ``low`` / ``high`` are the (1 - level) / 2 and
    (1 + level) / 2 quantiles of the resampled statistics. ``seed`` makes the result reproducible.
    NaNs are dropped first, so pass a series without gaps when ``block_len`` is used.
    ``stat`` receives a 1-D NumPy array. To bootstrap a statistic of several aligned columns,
    pass ``x = np.arange(n)`` and let ``stat`` index the columns with the resampled positions.
    """
    arr = _clean(x)
    if np.issubdtype(np.asarray(x).dtype, np.integer):
        arr = arr.astype(np.int64)                       # positions stay usable as indices
    _z_of_level(level)
    if n_boot < 1:
        raise ValueError("n_boot must be >= 1")
    rng = np.random.default_rng(seed)
    stats = np.array([stat(arr[resample_indices(arr.size, block_len, rng)]) for _ in range(n_boot)],
                     dtype=float)
    alpha = (1 - level) / 2
    low, high = np.quantile(stats, [alpha, 1 - alpha])
    return float(stat(arr)), float(low), float(high)


def years_needed(sharpe_annual, t_target=2.0):
    """Years of data for the mean return to reach a t-statistic of ``t_target``.

    The t-statistic of a mean return is ``Sharpe per period * sqrt(n periods)``, which in years is
    ``sharpe_annual * sqrt(years)`` (the per-period count cancels). Solving for years gives
    ``(t_target / sharpe_annual) ** 2``. Assumes independent returns with a constant Sharpe.

    A Sharpe ratio <= 0 never reaches a positive target t, so it returns NaN (not a positive number
    of years, which squaring would otherwise give). Works element-wise on arrays.
    """
    sr = np.asarray(sharpe_annual, dtype=float)
    with np.errstate(divide="ignore"):
        out = np.where(sr > 0, (t_target / np.where(sr > 0, sr, 1.0)) ** 2, np.nan)
    return float(out) if out.ndim == 0 else out
