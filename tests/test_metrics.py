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


# --- Performance metrics (notebook 17) ---------------------------------------------------------

from src.metrics import (annualize_sharpe, cagr, calmar, downside_deviation,  # noqa: E402
                         drawdown_durations, drawdown_series, max_drawdown, psr, sharpe,
                         sharpe_standard_error, sortino)

RET_C = [0.07, -0.01, -0.01, -0.01]
RET_D = [0.03, 0.03, 0.03, -0.05]


def test_cagr_round_trip_to_start_is_zero():
    assert cagr([1000, 2000, 1000], years=2) == pytest.approx(0.0)


def test_cagr_doubling_in_one_year():
    assert cagr([1000, 1500, 2000], years=1) == pytest.approx(1.0)
    assert cagr([1000, 4000], years=2) == pytest.approx(1.0)        # x4 in 2 years = x2 per year


def test_max_drawdown_and_durations_class_example():
    eq = [1000, 1200, 900, 1100, 1300]
    assert max_drawdown(eq) == pytest.approx(-0.25)
    assert np.allclose(drawdown_series(eq), [0, 0, -0.25, 1100 / 1200 - 1, 0])
    ep = drawdown_durations(eq)
    assert len(ep) == 1
    row = ep.iloc[0]
    assert row["depth"] == pytest.approx(-0.25)
    assert row["peak_to_trough"] == 1 and row["peak_to_recovery"] == 3 and row["recovered"]
    assert (row["peak"], row["trough"], row["recovery"]) == (1, 2, 4)


def test_drawdown_not_recovered_is_censored():
    eq = pd.Series([100, 120, 90, 80, 110],
                   index=pd.date_range("2024-01-01", periods=5, freq="D", tz="UTC"))
    ep = drawdown_durations(eq)
    row = ep.iloc[0]
    assert not row["recovered"] and row["recovery"] is None
    assert row["peak_to_trough"] == 2
    assert row["peak_to_recovery"] == 3                   # peak (day 1) -> last day (day 4): censored
    assert row["peak"] == eq.index[1] and row["trough"] == eq.index[3]


def test_drawdown_episodes_sorted_by_depth():
    ep = drawdown_durations([100, 90, 100, 50, 100, 101])
    assert list(ep["depth"]) == pytest.approx([-0.5, -0.1])
    assert ep["recovered"].all()


def test_sharpe_same_for_c_and_d_but_sortino_differs():
    assert sharpe(RET_C) == pytest.approx(0.25)
    assert sharpe(RET_D) == pytest.approx(0.25)
    assert sortino(RET_C) == pytest.approx(1.1547, abs=1e-4)
    assert sortino(RET_D) == pytest.approx(0.40)
    assert downside_deviation(RET_D) == pytest.approx(0.025)       # sqrt(0.05**2 / 4): ALL days


def test_annualization_uses_sqrt_of_periods():
    assert sharpe(RET_C, periods_per_year=365) == pytest.approx(0.25 * math.sqrt(365))
    assert annualize_sharpe(0.25) == pytest.approx(0.25 * math.sqrt(365))
    assert np.allclose(annualize_sharpe(np.array([0.1, 0.2]), 4), [0.2, 0.4])


def test_calmar_class_example():
    assert calmar(0.20, -0.40) == pytest.approx(0.5)


def test_psr_and_lo_standard_errors():
    rng = np.random.default_rng(0)
    r = rng.normal(0.001, 0.02, 2_000)
    # PSR = 0.5 exactly when the benchmark equals the estimate
    assert psr(r, sr_star=sharpe(r)) == pytest.approx(0.5)
    # PSR grows with n for a positive Sharpe: the same returns repeated 4 times
    r_pos = r - r.mean() + 0.002
    assert psr(np.tile(r_pos, 4)) > psr(r_pos) > 0.5
    # the PSR error is Lo's error plus a skewness and a kurtosis term; both vanish at skew 0, kurt 3
    m = moments(r)
    sr = m["mean"] / m["sigma"]
    extra = -m["skewness"] * sr + (m["raw kurtosis"] - 3) / 4 * sr ** 2
    se_psr, se_lo = sharpe_standard_error(r, "psr"), sharpe_standard_error(r, "lo")
    assert se_psr ** 2 == pytest.approx(se_lo ** 2 + extra / (m["n"] - 1), rel=1e-12)
    assert se_lo == pytest.approx(math.sqrt((1 + sr ** 2 / 2) / (m["n"] - 1)))


def test_psr_error_equals_lo_with_skew_0_and_kurtosis_3(monkeypatch):
    import src.metrics as mt
    fake = {"n": 1_000, "mean": 0.001, "sigma": 0.02, "skewness": 0.0, "excess kurtosis": 0.0,
            "raw kurtosis": 3.0}
    monkeypatch.setattr(mt, "moments", lambda _: fake)
    assert mt.sharpe_standard_error([0.0], "psr") == pytest.approx(mt.sharpe_standard_error([0.0], "lo"))


def test_fat_tails_widen_the_psr_error():
    rng = np.random.default_rng(1)
    r = rng.standard_t(3, 3_000) * 0.01 + 0.001
    assert sharpe_standard_error(r, "psr") > sharpe_standard_error(r, "lo")


def test_sharpe_standard_error_rejects_unknown_method():
    with pytest.raises(ValueError):
        sharpe_standard_error(RET_C, "bootstrap")


def test_sortino_and_downside_deviation_refuse_empty_input():
    with pytest.raises(ValueError):
        sortino([])
    with pytest.raises(ValueError):
        downside_deviation([np.nan])


def test_sortino_with_a_nonzero_threshold():
    # excess over 0.01: [0.01, -0.02]; downside deviation = sqrt((0 + 0.02**2) / 2) over ALL days
    r = [0.02, -0.01]
    assert downside_deviation(r, threshold=0.01) == pytest.approx(math.sqrt(0.0002))
    assert sortino(r, threshold=0.01) == pytest.approx((0.005 - 0.01) / math.sqrt(0.0002))


def test_cagr_is_minus_one_when_the_account_is_wiped_out():
    assert cagr([1000, 500, 0], years=1) == -1.0
    assert cagr([1000, -10], years=2) == -1.0


def test_sharpe_standard_error_refuses_a_non_positive_variance_term(monkeypatch):
    import src.metrics as mt
    fake = {"n": 100, "mean": 2.0, "sigma": 1.0, "skewness": 5.0, "excess kurtosis": 0.0, "raw kurtosis": 3.0}
    monkeypatch.setattr(mt, "moments", lambda _: fake)       # 1 - 5*2 + 0.5*4 = -7 < 0
    with pytest.raises(ValueError):
        mt.sharpe_standard_error([0.0], "psr")


# --------------------------------------------------------------------------------------
# Multiple testing: expected maximum Sharpe, Deflated Sharpe, effective N (notebook 18)
# --------------------------------------------------------------------------------------
from src.metrics import deflated_sharpe, effective_n_trials, expected_max_sharpe  # noqa: E402


def test_one_trial_has_no_selection_bonus_and_dsr_equals_psr():
    assert expected_max_sharpe(1, 0.5) == 0.0
    rng = np.random.default_rng(18)
    r = rng.standard_t(4, 2_500) * 0.02 + 0.001
    m = moments(r)
    dsr = deflated_sharpe(sharpe(r), m["n"], m["skewness"], m["raw kurtosis"], n_trials=1, sharpe_variance=0.01)
    assert dsr == pytest.approx(psr(r, sr_star=0.0), rel=1e-12)


def test_expected_max_grows_with_n_and_with_the_variance():
    vals = [expected_max_sharpe(n, 1.0) for n in (2, 5, 10, 100, 1_000)]
    assert all(a < b for a, b in zip(vals, vals[1:]))
    assert expected_max_sharpe(10, 0.04) < expected_max_sharpe(10, 0.09)
    assert expected_max_sharpe(10, 0.0) == 0.0


def test_expected_max_is_clipped_at_zero_just_above_one_trial():
    # raw formula at N = 1.01: 0.42278 * Phi^-1(0.0099) + 0.57722 * Phi^-1(0.6358) < 0 -> clipped to 0
    assert expected_max_sharpe(1.01, 1.0) == 0.0
    assert expected_max_sharpe(1.2, 0.5) == 0.0
    assert expected_max_sharpe(2, 1.0) > 0                       # from N = 2 on the clip is inactive
    ns = np.linspace(1, 3, 201)
    vals = [expected_max_sharpe(n, 1.0) for n in ns]
    assert all(v >= 0 for v in vals) and all(a <= b for a, b in zip(vals, vals[1:]))   # continuous at 1, rising


def test_expected_max_scales_with_the_standard_deviation():
    assert expected_max_sharpe(12, 0.25) == pytest.approx(0.5 * expected_max_sharpe(12, 1.0))


def test_expected_max_by_hand():
    # N = 10, V = 0.04 (sigma = 0.2): Phi^-1(0.9) = 1.28155, Phi^-1(1 - 1/(10 e)) = Phi^-1(0.96321) = 1.78924
    # 0.2 * (0.42278 * 1.28155 + 0.57722 * 1.78924) = 0.2 * 1.57460 = 0.31492
    assert expected_max_sharpe(10, 0.04) == pytest.approx(0.31492, abs=1e-5)


@pytest.mark.parametrize("n", [10, 100])
def test_expected_max_matches_monte_carlo_of_standard_normals(n):
    rng = np.random.default_rng(n)
    sims = 200_000
    mc = np.mean(np.max(rng.standard_normal((sims, n)), axis=1))
    assert expected_max_sharpe(n, 1.0) == pytest.approx(mc, rel=0.03)


def test_dsr_falls_as_the_number_of_trials_grows():
    args = dict(sr=0.05, n_obs=3_000, skew=-0.2, kurtosis=6.0, sharpe_variance=0.02 ** 2)
    dsr = [deflated_sharpe(n_trials=n, **args) for n in (1, 5, 12, 100)]
    assert all(a > b for a, b in zip(dsr, dsr[1:]))
    assert all(0 < d < 1 for d in dsr)


def test_effective_n_trials_at_the_corners():
    def equicorr(rho, n):
        return np.full((n, n), rho) + (1 - rho) * np.eye(n)

    assert effective_n_trials(corr=equicorr(0.0, 12)) == pytest.approx(12)
    assert effective_n_trials(corr=equicorr(1.0, 12)) == pytest.approx(1)
    assert effective_n_trials(corr=equicorr(0.8, 20)) == pytest.approx(4.8)
    assert effective_n_trials(corr=equicorr(-0.05, 5)) == pytest.approx(5)     # clipped to N


def test_effective_n_trials_from_returns():
    rng = np.random.default_rng(3)
    common = rng.standard_normal(5_000)
    df = pd.DataFrame({f"s{i}": common + rng.standard_normal(5_000) for i in range(6)})   # rho ~ 0.5
    expected = effective_n_trials(corr=df.corr().to_numpy())
    assert effective_n_trials(df) == pytest.approx(expected)
    assert effective_n_trials(df.to_numpy()) == pytest.approx(expected)
    assert 3.0 < expected < 4.0                                                          # 0.5 + 0.5 * 6 = 3.5


@pytest.mark.parametrize("call", [
    lambda: expected_max_sharpe(0.5, 1.0),
    lambda: expected_max_sharpe(10, -0.1),
    lambda: deflated_sharpe(0.05, 1_000, 0.0, 3.0, n_trials=0, sharpe_variance=0.01),
    lambda: deflated_sharpe(0.05, 1, 0.0, 3.0, n_trials=5, sharpe_variance=0.01),
    lambda: effective_n_trials(),
    lambda: effective_n_trials(np.ones((5, 2)), corr=np.eye(2)),
    lambda: effective_n_trials(corr=np.ones((2, 3))),
    lambda: effective_n_trials(corr=np.array([[1.0, 0.2], [0.3, 1.0]])),
    lambda: effective_n_trials(corr=np.eye(1)),
])
def test_multiple_testing_input_errors(call):
    with pytest.raises(ValueError):
        call()
