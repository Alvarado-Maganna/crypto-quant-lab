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
Sharpe ratio needs to reach a target t-statistic. Notebook 17 (M8) adds performance metrics of an
equity curve: CAGR, drawdowns and their durations, Sharpe, Sortino, Calmar, the standard error of the
Sharpe ratio and the Probabilistic Sharpe Ratio (PSR). Notebook 18 (M9) adds multiple-testing tools:
the expected maximum Sharpe of N skill-less trials, the Deflated Sharpe Ratio (DSR) and the
effective number of trials.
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


# --------------------------------------------------------------------------------------
# Performance metrics (notebook 17, M8)
# --------------------------------------------------------------------------------------
# Conventions:
# - ``equity``: account value (e.g. USDT) at the end of each period, oldest first, starting with
#   the initial value. ``returns``: per-period returns (simple or log, the caller decides).
# - The risk-free rate is 0 everywhere ("Sharpe with rf = 0"); sigma uses ddof = 1.
# - Per-period ratios are annualized by sqrt(periods_per_year) (365 for daily crypto data).
# - Drawdowns are negative fractions (-0.25 = 25% below the running peak).


def annualize_sharpe(sharpe_per_period, periods_per_year=365):
    """Per-period Sharpe ratio (or its standard error) -> annual: ``x * sqrt(periods_per_year)``.

    Assumes independent periods (the mean scales with n and sigma with sqrt(n)).
    """
    out = np.asarray(sharpe_per_period, dtype=float) * np.sqrt(periods_per_year)
    return float(out) if out.ndim == 0 else out


def sharpe(returns, periods_per_year=1):
    """Sharpe ratio with rf = 0: ``mean / sigma (ddof=1) * sqrt(periods_per_year)``.

    ``periods_per_year=1`` (default) gives the per-period ratio; 365 gives the annual ratio of daily
    returns. Unitless. NaNs are ignored.
    """
    arr = _clean(returns)
    if arr.size < 2:
        raise ValueError("need at least 2 non-NaN returns")
    sd = arr.std(ddof=1)
    if sd == 0:
        raise ValueError("sigma is 0: the Sharpe ratio is undefined")
    return float(arr.mean() / sd * np.sqrt(periods_per_year))


def downside_deviation(returns, threshold=0.0):
    """``sqrt(mean(min(r - threshold, 0)**2))``, the mean taken over ALL periods (not only losing ones)."""
    arr = _clean(returns)
    return float(np.sqrt(np.mean(np.minimum(arr - threshold, 0.0) ** 2)))


def sortino(returns, periods_per_year=1, threshold=0.0):
    """Sortino ratio: ``(mean - threshold) / downside_deviation * sqrt(periods_per_year)``.

    Like the Sharpe ratio, but only periods below ``threshold`` (default 0) count as risk, and the
    downside deviation divides by ALL periods. Unitless; NaNs are ignored.
    """
    arr = _clean(returns)
    dd = downside_deviation(arr, threshold)
    if dd == 0:
        raise ValueError("no period below the threshold: the Sortino ratio is undefined")
    return float((arr.mean() - threshold) / dd * np.sqrt(periods_per_year))


def cagr(equity, years):
    """Compound annual growth rate: ``(final / initial) ** (1 / years) - 1`` (a fraction per year).

    ``equity``: the account value over time (first = initial, last = final). ``years``: length of
    the period in years (for daily data, number of days / 365). Only the two ends matter.
    """
    eq = np.asarray(equity, dtype=float)
    if years <= 0:
        raise ValueError("years must be > 0")
    if eq[0] <= 0:
        raise ValueError("initial equity must be > 0")
    if eq[-1] <= 0:
        return -1.0
    return float((eq[-1] / eq[0]) ** (1 / years) - 1)


def drawdown_series(equity):
    """``equity / running max - 1`` at each point: 0 on a new high, negative below it (a fraction).

    Keeps the type of the input (a Series keeps its index). Same formula as
    ``regimes.drawdown_from_running_max``, which applies it to prices.
    """
    if isinstance(equity, pd.Series):
        return equity / equity.cummax() - 1
    eq = np.asarray(equity, dtype=float)
    return eq / np.maximum.accumulate(eq) - 1


def max_drawdown(equity):
    """Deepest drawdown as a negative fraction (-0.25 = the account fell 25% from a peak).

    ``sizing.max_drawdown`` returns the same depth as a positive number; this one keeps the sign
    of ``drawdown_series``.
    """
    return float(np.min(np.asarray(drawdown_series(equity), dtype=float)))


def drawdown_durations(equity):
    """One row per drawdown episode (a fall below a peak, until the peak is reached again).

    Columns: ``peak``, ``trough``, ``recovery`` (labels from the index; ``recovery`` is None if the
    episode is still open at the end), ``depth`` (negative fraction), ``peak_to_trough`` and
    ``peak_to_recovery`` in **periods** (rows: days for a daily curve), and ``recovered``.
    An episode not recovered at the end is **censored**: ``peak_to_recovery`` then counts the
    periods from the peak to the last point (a lower bound of the true duration).
    Recovery = the first point back at or above the peak value. Sorted by depth (deepest first).
    """
    s = equity if isinstance(equity, pd.Series) else pd.Series(np.asarray(equity, dtype=float))
    v = s.to_numpy(dtype=float)
    peak_val = np.maximum.accumulate(v)
    under = v < peak_val
    rows = []
    i, n = 0, len(v)
    while i < n:
        if not under[i]:
            i += 1
            continue
        p = i - 1                                   # last point at the peak before the fall
        j = i
        while j < n and under[j]:
            j += 1
        seg = v[i:j]
        t = i + int(np.argmin(seg))
        recovered = j < n
        end = j if recovered else n - 1
        rows.append({"peak": s.index[p], "trough": s.index[t],
                     "recovery": s.index[j] if recovered else None,
                     "depth": float(v[t] / v[p] - 1), "peak_to_trough": t - p,
                     "peak_to_recovery": end - p, "recovered": recovered})
        i = j
    cols = ["peak", "trough", "recovery", "depth", "peak_to_trough", "peak_to_recovery", "recovered"]
    out = pd.DataFrame(rows, columns=cols)
    return out.sort_values("depth", kind="stable").reset_index(drop=True)


def calmar(cagr_value, max_dd):
    """Calmar ratio: ``CAGR / |max drawdown|`` (both fractions, over the same window). Unitless."""
    if max_dd == 0:
        raise ValueError("max drawdown is 0: the Calmar ratio is undefined")
    return float(cagr_value / abs(max_dd))


def sharpe_standard_error(returns, method="psr"):
    """Standard error of the **per-period** Sharpe ratio (rf = 0). Annualize with ``annualize_sharpe``.

    - ``"lo"``: Lo (2002), i.i.d. normal returns: ``sqrt((1 + SR**2 / 2) / (n - 1))``.
    - ``"psr"``: Mertens (2002) / Bailey & Lopez de Prado (2012), i.i.d. but non-normal returns:
      ``sqrt((1 - skew * SR + (kurt - 1) / 4 * SR**2) / (n - 1))`` with the sample skewness and
      RAW kurtosis (normal = 3) of ``moments``. Fat tails (kurt > 3) and negative skew widen it.

    Both use ``n - 1`` (as the PSR paper) so they coincide exactly when skew = 0 and kurt = 3; Lo
    writes n, a difference of 1/(2n) in relative terms. Neither accounts for autocorrelation.
    """
    if method not in ("psr", "lo"):
        raise ValueError("method must be 'psr' or 'lo'")
    m = moments(returns)
    sr = m["mean"] / m["sigma"]
    if method == "lo":
        return _sharpe_se_from_moments(sr, m["n"], 0.0, 3.0)
    return _sharpe_se_from_moments(sr, m["n"], m["skewness"], m["raw kurtosis"])


def _sharpe_se_from_moments(sr, n_obs, skew, kurtosis):
    """``sqrt((1 - skew * SR + (kurtosis - 1) / 4 * SR**2) / (n - 1))``: the formula behind
    ``sharpe_standard_error`` from summary numbers (per-period SR, RAW kurtosis: normal = 3).
    With skew = 0 and kurtosis = 3 it is Lo's ``sqrt((1 + SR**2 / 2) / (n - 1))``."""
    if n_obs < 2:
        raise ValueError("need n_obs >= 2")
    var = 1 - skew * sr + (kurtosis - 1) / 4 * sr ** 2
    if var <= 0:
        raise ValueError(f"variance term {var:.4g} <= 0 (extreme skewness for this Sharpe): no standard error")
    return float(np.sqrt(var / (n_obs - 1)))


def psr(returns, sr_star=0.0):
    """Probabilistic Sharpe Ratio: P(true Sharpe > ``sr_star``) = ``Phi((SR - sr_star) / SE)``.

    SR and ``sr_star`` are **per period** (daily for daily returns, NOT annual); SE is
    ``sharpe_standard_error(returns, "psr")``. A probability between 0 and 1 (0.5 when SR equals
    ``sr_star``; it grows with n when SR > sr_star).
    """
    m = moments(returns)
    return _psr_from_moments(sharpe(returns), m["n"], m["skewness"], m["raw kurtosis"], sr_star)


def _psr_from_moments(sr, n_obs, skew, kurtosis, sr_star):
    """PSR from summary numbers: ``Phi((SR - sr_star) / SE)``, SE from ``_sharpe_se_from_moments``."""
    return float(_STD_NORMAL.cdf((sr - sr_star) / _sharpe_se_from_moments(sr, n_obs, skew, kurtosis)))


# --------------------------------------------------------------------------------------
# Multiple testing: Deflated Sharpe Ratio (notebook 18, M9)
# --------------------------------------------------------------------------------------
# Trying N variants and keeping the best one inflates its Sharpe even when none has an edge: the
# maximum of N noisy Sharpe ratios grows with N. The Deflated Sharpe Ratio (Bailey & Lopez de Prado
# 2014) is the PSR with the benchmark SR* raised to the Sharpe that the best of N skill-less trials
# is expected to reach. Everything here is PER PERIOD (daily Sharpe, n_obs = number of days).

EULER_GAMMA = 0.5772156649015329          # Euler-Mascheroni constant


def expected_max_sharpe(n_trials, sharpe_variance):
    """Expected maximum of ``n_trials`` skill-less Sharpe ratios (true Sharpe 0), Bailey & Lopez de
    Prado (2014): ``sqrt(V) * ((1 - g) * Phi^-1(1 - 1/N) + g * Phi^-1(1 - 1/(N e)))``, g = Euler's gamma.

    ``sharpe_variance`` V is the variance of the trials' Sharpe ratios (per period, e.g. daily).
    Assumes the N Sharpe ratios are independent and normal; it approximates the expected maximum of N
    standard normals (about 2% high at N = 10, under 1% at N = 100). ``n_trials`` may be a non-integer
    (an "effective" N); N = 1 returns 0 (one trial: no selection). Just above N = 1 the raw formula
    turns negative (a poor approximation there), so the result is clipped at 0: the best of N >= 1
    trials is never expected below a single trial. Raises ``ValueError`` if N < 1 or V < 0.
    """
    if n_trials < 1:
        raise ValueError("n_trials must be >= 1")
    if sharpe_variance < 0:
        raise ValueError("sharpe_variance must be >= 0")
    if n_trials == 1:
        return 0.0
    g = EULER_GAMMA
    z = (1 - g) * _STD_NORMAL.inv_cdf(1 - 1 / n_trials) + g * _STD_NORMAL.inv_cdf(1 - 1 / (n_trials * np.e))
    return float(np.sqrt(sharpe_variance) * max(0.0, z))


def deflated_sharpe(sr, n_obs, skew, kurtosis, n_trials, sharpe_variance):
    """Deflated Sharpe Ratio: the PSR with ``SR* = expected_max_sharpe(n_trials, sharpe_variance)``.

    ``sr`` is the selected strategy's Sharpe ratio. **Everything per period** (for daily returns: the
    DAILY Sharpe, ``n_obs`` = number of days and
    ``sharpe_variance`` = variance of the trials' DAILY Sharpe ratios). Never mix in annualized values:
    an annual Sharpe with a daily n gives a wrong answer without any error.
    ``skew`` and ``kurtosis`` are the selected strategy's sample skewness and RAW kurtosis (normal = 3),
    the same convention as ``psr`` / ``sharpe_standard_error``. Returns P(true Sharpe > SR*), 0 to 1.
    With ``n_trials = 1`` it equals ``psr`` with SR* = 0.
    """
    sr_star = expected_max_sharpe(n_trials, sharpe_variance)
    return _psr_from_moments(sr, n_obs, skew, kurtosis, sr_star)


def effective_n_trials(returns=None, *, corr=None):
    """Effective number of independent trials: ``rho + (1 - rho) * N``, clipped to [1, N].

    ``rho`` is the mean of the off-diagonal correlations of the N trials. Pass either ``returns`` (a
    DataFrame, one column per trial, or a 2-D array with trials in columns; Pearson correlation on
    the rows without NaN) or ``corr`` (an N x N correlation matrix). rho = 0 gives N (independent
    trials), rho = 1 gives 1 (all the same trial). A rough rule of thumb, not an exact count.
    """
    if (returns is None) == (corr is None):
        raise ValueError("pass exactly one of returns or corr")
    if corr is None:
        df = returns if isinstance(returns, pd.DataFrame) else pd.DataFrame(np.asarray(returns, dtype=float))
        c = df.dropna().corr().to_numpy()
    else:
        c = np.asarray(corr, dtype=float)
        if c.ndim != 2 or c.shape[0] != c.shape[1]:
            raise ValueError("corr must be a square matrix")
        if not np.allclose(c, c.T) or not np.allclose(np.diag(c), 1.0):
            raise ValueError("corr must be symmetric with ones on the diagonal")
    n = c.shape[0]
    if n < 2:
        raise ValueError("need at least 2 trials")
    if np.isnan(c).any():
        raise ValueError("correlation undefined (a trial with zero variance?)")
    rho = float((c.sum() - np.trace(c)) / (n * (n - 1)))
    return float(np.clip(rho + (1 - rho) * n, 1, n))
