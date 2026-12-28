"""Tests of src/report.py. Synthetic prices only (no file in data/ is read).

Values marked HAND were computed outside the repo: they are fixed, with fixed tolerances.
"""

import re
from functools import partial
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import pytest

matplotlib.use("Agg")

from src import backtest, report                                       # noqa: E402
from src.costs import SPOT, TAKER, per_side_parts                       # noqa: E402
from src.long_flat import build_segments, close_at_end, run_long_flat   # noqa: E402
from src.long_flat import round_trips as lf_round_trips                 # noqa: E402
from src.long_flat import shuffle_spells                                # noqa: E402
from src.metrics import max_drawdown as metrics_max_drawdown            # noqa: E402
from src.sizing import max_drawdown as sizing_max_drawdown              # noqa: E402
from src.validation import HoldoutViolation                             # noqa: E402

FRAC, USDT = 1e-9, 1e-6
REPO = Path(__file__).resolve().parents[1]


# --- synthetic data ---------------------------------------------------------------------------

def gbm_bars(seed, n=850, sigma=0.03, start="2018-01-01"):
    rng = np.random.default_rng(seed)
    idx = pd.date_range(start, periods=n, freq="D", tz="UTC")
    close = 100 * np.exp(np.cumsum(rng.normal(0.0005, sigma, n)))
    open_ = np.r_[100.0, close[:-1]]
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close) * 1.01,
                         "low": np.minimum(open_, close) * 0.99, "close": close}, index=idx)


def every5_rule(bars):
    """Long 5 days, flat 5 days, by position only (causal, binary)."""
    return pd.Series(((np.arange(len(bars)) // 5) % 2).astype(float), index=bars.index)


def daily(values, start="2021-01-01"):
    return pd.Series(values, index=pd.date_range(start, periods=len(values), freq="D", tz="UTC"),
                     dtype=float)


# --- 1. drawdown ------------------------------------------------------------------------------

def ts(s):
    return pd.Timestamp(s, tz="UTC")


def test_drawdown_hand_a():                                             # HAND
    d = report.drawdown_stats(daily([1300, 1040]), 1000)
    assert d["max_dd_usdt"] == pytest.approx(260, abs=USDT)
    assert d["max_dd_usdt_peak_time"] == ts("2021-01-01")
    assert d["max_dd_usdt_trough_time"] == ts("2021-01-02")
    assert d["max_dd_pct"] == pytest.approx(0.20, abs=FRAC)
    assert d["max_dd_pct_peak_time"] == ts("2021-01-01")
    assert d["max_dd_pct_trough_time"] == ts("2021-01-02")
    assert d["recovered"] is False and d["open_days_at_end"] == 1 and d["peak_to_recovery_days"] is None
    assert d["largest_usdt_fall"] == pytest.approx(260, abs=USDT)


def test_drawdown_hand_b():                                             # HAND
    d = report.drawdown_stats(daily([800, 3000, 2550]), 1000)
    assert d["max_dd_pct"] == pytest.approx(0.20, abs=FRAC)
    assert d["max_dd_pct_peak_time"] is None
    assert d["max_dd_pct_trough_time"] == ts("2021-01-01")
    assert d["max_dd_usdt"] == pytest.approx(200, abs=USDT)          # the same fall, from its peak
    assert d["max_dd_usdt_peak_time"] is None
    assert d["max_dd_usdt_trough_time"] == ts("2021-01-01")
    assert d["largest_usdt_fall"] == pytest.approx(450, abs=USDT)    # extra, not the table column
    assert d["largest_usdt_fall_peak_time"] == ts("2021-01-02")
    assert d["largest_usdt_fall_trough_time"] == ts("2021-01-03")
    assert d["recovered"] is True and d["peak_to_recovery_days"] == 2   # initial placed on 2020-12-31


def test_drawdown_hand_c():                                             # HAND
    d = report.drawdown_stats(daily([1010, 1020, 1030]), 1000)
    assert d["max_dd_usdt"] == pytest.approx(0, abs=USDT)
    assert d["max_dd_pct"] == pytest.approx(0, abs=FRAC)
    assert report.recovery_text(d) == "no drawdown"


def test_drawdown_matches_sizing_and_metrics():
    for seed in (1, 2, 3):
        rng = np.random.default_rng(seed)
        eq = daily(1000 * np.exp(np.cumsum(rng.normal(0, 0.03, 300))))
        d = report.drawdown_stats(eq, 1000)
        full = np.r_[1000.0, eq.to_numpy()]
        assert d["max_dd_pct"] == pytest.approx(float(sizing_max_drawdown(full)), abs=FRAC)
        assert d["max_dd_pct"] == pytest.approx(-metrics_max_drawdown(full), abs=FRAC)


def test_recovery_text_not_recovered():
    d = report.drawdown_stats(daily([1300, 1040, 1100]), 1000)
    assert report.recovery_text(d) == "not recovered, ≥ 2 days"


# --- 2. round trips and hit rate --------------------------------------------------------------

def test_hit_rate_hand():                                               # HAND
    assert report.hit_rate(pd.Series([0.05, -0.02, 0.0, 0.10])) == pytest.approx(0.5, abs=FRAC)


def test_hit_rate_empty_is_nan():
    assert np.isnan(report.hit_rate(pd.Series([], dtype=float)))


def test_round_trips_equal_long_flat():
    bars = gbm_bars(7, n=400)
    signal = every5_rule(bars)
    res = backtest.run(bars, every5_rule, "2018-01-05", "2019-01-31")
    seg_all = build_segments(bars.loc[:"2019-01-31"], signal.loc[:"2019-01-31"], "next_open")
    seg = seg_all[seg_all.index >= pd.Timestamp("2018-01-05", tz="UTC")]
    cost = partial(per_side_parts, venue=SPOT, order_type=TAKER)
    lf = lf_round_trips(close_at_end(run_long_flat(seg, cost=cost, initial=1_000.0), cost))
    mine = report.round_trips(res)
    assert len(mine) == len(lf) > 10
    assert (pd.DatetimeIndex(mine["entry_time"]) == pd.DatetimeIndex(lf["entry_time"])).all()
    assert (pd.DatetimeIndex(mine["exit_time"]) == pd.DatetimeIndex(lf["exit_time"])).all()
    np.testing.assert_allclose(mine["net_ret"], lf["net_ret"], rtol=0, atol=FRAC)
    np.testing.assert_allclose(mine["gross_ret"], lf["gross_ret"], rtol=0, atol=FRAC)


def test_round_trip_forced_exit_rising_price():
    idx = pd.date_range("2019-01-01", periods=60, freq="D", tz="UTC")
    p = 100 * 1.01 ** np.arange(60)
    bars = pd.DataFrame({"open": p, "high": p, "low": p, "close": p}, index=idx)
    res = backtest.run_positions(bars, {"spot": pd.Series(1.0, index=idx)}, "2019-01-02", "2019-03-01")
    rt = report.round_trips(res)
    assert len(rt) == 1 and bool(rt["forced_exit"].iloc[0])
    assert report.hit_rate(rt["net_ret"]) == 1.0


# --- 3. percentile and max of N ---------------------------------------------------------------

def test_percentile_below_hand():                                       # HAND
    assert report.percentile_below(0.3, [0.1, 0.2, 0.3, 0.4]) == pytest.approx(50.0, abs=FRAC)
    assert report.percentile_below(0.35, [0.1, 0.2, 0.3, 0.4]) == pytest.approx(75.0, abs=FRAC)


def test_max_of_n_hand():                                               # HAND
    mx = report.max_of_n([[0.1, 0.5], [0.3, 0.2], [0.4, 0.4]])
    np.testing.assert_allclose(mx, [0.5, 0.3, 0.4], rtol=0, atol=FRAC)
    assert report.percentile_below(0.45, mx) == pytest.approx(200 / 3, abs=FRAC)
    assert report.threshold_value(mx, 95) == pytest.approx(0.49, abs=FRAC)


@pytest.fixture(scope="module")
def small_case():
    bars = gbm_bars(11, n=150)
    res = backtest.run(bars, every5_rule, "2018-01-03", "2018-05-20")
    return bars, res


def test_random_sharpes_same_seed_same_array(small_case):
    bars, res = small_case
    expo = res.daily["executed_position"]
    kw = dict(n_strategies=2, n_reps=5, seed=3)
    a = report.random_sharpes(bars, expo, "2018-01-03", "2018-05-20", **kw)
    b = report.random_sharpes(bars, expo, "2018-01-03", "2018-05-20", **kw)
    assert a.shape == (5, 2)
    np.testing.assert_array_equal(a, b)


def test_random_sharpes_needs_a_seed(small_case):
    bars, res = small_case
    with pytest.raises(TypeError):
        report.random_sharpes(bars, res.daily["executed_position"], "2018-01-03", "2018-05-20",
                              n_strategies=1, n_reps=2)


def entries(x):
    x = np.asarray(x)
    return int(x[0] == 1) + int(((x[1:] == 1) & (x[:-1] == 0)).sum())


def test_random_paths_keep_exposure_and_entries(small_case):
    bars, res = small_case
    expo = res.daily["executed_position"]
    for _, _, path in report.random_exposures(expo, n_strategies=3, n_reps=4, seed=5):
        assert path.sum() == expo.sum()
        assert entries(path) == entries(expo.to_numpy())
    # the target built from a path is executed as that path
    path = next(report.random_exposures(expo, n_strategies=1, n_reps=1, seed=5))[2]
    target = report._target_from_exposure(bars, "2018-05-20", expo.index, path)
    run = backtest.run_positions(bars, {"spot": target}, "2018-01-03", "2018-05-20")
    np.testing.assert_array_equal(run.daily["executed_position"].to_numpy(), path)


def test_n1_column_is_benchmark_3(small_case):
    bars, res = small_case
    expo = res.daily["executed_position"]
    one = report.random_sharpes(bars, expo, "2018-01-03", "2018-05-20", n_strategies=1, n_reps=6, seed=9)
    rng = np.random.default_rng(9)
    by_hand = []
    for _ in range(6):
        path = shuffle_spells(expo.to_numpy(), rng)
        target = report._target_from_exposure(bars, "2018-05-20", expo.index, path)
        by_hand.append(report.annual_sharpe(backtest.run_positions(bars, {"spot": target}, "2018-01-03",
                                                                   "2018-05-20")))
    np.testing.assert_allclose(one[:, 0], by_hand, rtol=0, atol=FRAC)


# --- 4. random row ----------------------------------------------------------------------------

def test_random_row_median_hand():                                      # HAND
    row = report.random_benchmark_row([[1, 10], [3, 30], [2, 20]])
    np.testing.assert_allclose(row.to_numpy(), [2, 20], rtol=0, atol=FRAC)
    assert row.name == "median of 3"


# --- 5. non-binary blocks ---------------------------------------------------------------------

def test_shuffle_blocks_properties():
    pos = daily([0.5] * 20 + [1.0] * 20 + [0.0] * 5)
    out = report.shuffle_blocks(pos, np.random.default_rng(4))
    assert len(out) == 45 and out.sum() == pos.sum() and out.index.equals(pos.index)
    original = {tuple(pos.to_numpy()[i:i + 20]) for i in range(0, 45, 20)}
    v, i, got = out.to_numpy(), 0, []
    while i < len(v):                     # walk the output block by block (lengths 20 or 5)
        for blk in original:
            if tuple(v[i:i + len(blk)]) == blk:
                got.append(blk)
                i += len(blk)
                break
        else:
            raise AssertionError(f"output at {i} is not an original block")
    assert sorted(got) == sorted(original)
    again = report.shuffle_blocks(pos, np.random.default_rng(4))
    pd.testing.assert_series_equal(out, again)


# --- 6.-10. small functions -------------------------------------------------------------------

def test_walk_forward_optimism_hand():                                  # HAND
    assert report.walk_forward_optimism([1.2, 0.8, 1.0], 0.7) == pytest.approx(0.3, abs=FRAC)


def test_dsr_usdt_decomposition_hand():                                 # HAND
    d = report.dsr_usdt_decomposition(0.001, 0.02, 0.02, 20, 0.0004)
    assert d["sr0_daily"] == pytest.approx(0.03801415902362396, abs=FRAC)
    assert d["total"] == pytest.approx(365.0, abs=USDT)
    assert d["explained"] == pytest.approx(277.5033608724549, abs=USDT)
    assert d["rest"] == pytest.approx(87.49663912754511, abs=USDT)
    assert d["se"] == pytest.approx(146.0, abs=USDT)
    assert d["low95"] == pytest.approx(-198.66336087245492, abs=USDT)
    assert d["high95"] == pytest.approx(373.65663912754513, abs=USDT)
    assert d["label"] == "DERIVED"


def test_margins_and_mixed_hand():                                      # HAND
    m = report.sharpe_margin_se(1.0, 0.677, 0.41)
    assert m["margin_se"] == pytest.approx(0.7878048780487804, abs=FRAC)
    assert m["firm_margin"] is False
    assert report.probability_margin(0.99, 0.95) == pytest.approx(0.6814942470893692, abs=FRAC)
    assert report.is_mixed(1.2, 0.9, 4000, 20000) is True
    assert report.is_mixed(0.8, 0.9, 4000, 20000) is False


def test_min_sample_hand():                                             # HAND
    assert report.min_sample_check(729, 30)["inconclusive_forced"] is True
    assert report.min_sample_check(730, 29)["inconclusive_forced"] is True
    assert report.min_sample_check(730, 30)["inconclusive_forced"] is False


def test_position_agreement_hand():                                     # HAND
    a, b = daily([1, 1, 0, 0]), daily([1, 0, 0, 1])
    assert report.position_agreement(a, b) == pytest.approx(50.0, abs=FRAC)
    with pytest.raises(ValueError):
        report.position_agreement(a, daily([1, 0, 0, 1], start="2021-02-01"))


# --- 11. full report --------------------------------------------------------------------------

START, END = "2018-01-25", "2020-04-28"


@pytest.fixture(scope="module")
def full_report():
    bars = gbm_bars(21, n=850)
    return report.build_report(bars, every5_rule, START, END, seeds=[18, 19], n_trials_after=3,
                               counter_is_floor=True, sharpe_threshold=0.5, n_reps=20,
                               name="every-5-days test rule", now="2026-12-09 12:00:00+00:00")


def test_report_table_has_every_column(full_report):
    for ev in (full_report.base, full_report.x2):
        t = ev["table"]
        assert list(t.columns[:12]) == list(report.TABLE_COLUMNS)
        assert len(t) == 4 and t["label"].iloc[0] == "MEASURED" and t["label"].iloc[-1] == "DERIVED"
        assert t.index[-1] == "random, same exposure (median of 20)"


def test_report_costs_double(full_report):
    one = full_report.base["rows"]["strategy"]["costs_usdt"]
    two = full_report.x2["rows"]["strategy"]["costs_usdt"]
    assert two > one > 0
    assert full_report.x2["rows"]["strategy"]["final_balance"] < full_report.base["rows"]["strategy"]["final_balance"]


def test_report_not_applicable_rows(full_report):
    na = full_report.not_applicable
    assert len(na) == 5
    assert all(v.startswith("not applicable (") for v in na.values())
    md = full_report.to_markdown()
    for v in na.values():
        assert v in md


def test_report_dsr_floor_text(full_report):
    assert full_report.base["dsr"]["text"].startswith("DSR ≤ ")
    assert "DSR ≤ " in full_report.to_markdown()


def test_report_window_and_seeds(full_report):
    w = full_report.window
    assert w["start"] == ts(START) and w["gap_days"] == 0 and w["longest warm-up (bars)"] == 20
    assert w["n_days"] == (ts(END) - ts(START)).days
    assert set(full_report.base["random"]["max of N, main (N = variants)"]["by_seed"]) == {18, 19}
    assert set(full_report.x2["random"]["max of N, main (N = variants)"]["by_seed"]) == {18}
    assert full_report.base["random"]["max of N, sensitivity (N = counter after)"]["N"] == 3


def test_report_markdown_has_table_and_utc_stamp(full_report):
    md = full_report.to_markdown()
    assert "| row | Final balance (USDT) |" in md
    assert "Run time: 2026-12-09 12:00:00 UTC" in md
    assert "MEASURED" in md and "DERIVED" in md and "ASSUMED" in md


def test_report_n1_main_equals_benchmark_3(full_report):
    r = full_report.base["random"]
    assert r["max of N, main (N = variants)"]["by_seed"][18]["percentile"] == r["benchmark 3"]["percentile"]


def test_report_refuses_different_dates():
    bars = gbm_bars(3, n=200)
    a = backtest.run(bars, every5_rule, "2018-01-10", "2018-06-01")
    b = backtest.run(bars, every5_rule, "2018-01-11", "2018-06-01")
    with pytest.raises(ValueError, match="same dates"):
        report.check_same_dates({"a": a, "b": b})


def test_report_refuses_start_inside_warmup():
    bars = gbm_bars(3, n=200)
    with pytest.raises(ValueError, match="warm-up"):
        report.build_report(bars, every5_rule, "2018-01-10", "2018-06-01", seeds=[1], n_trials_after=1,
                            counter_is_floor=False, n_reps=2)


def test_report_sma20_strategy_row_says_equal():
    bars = gbm_bars(5, n=400)
    rep = report.build_report(bars, lambda b: report._sma20_rule(b), "2018-01-25", "2019-01-31",
                              seeds=[1], n_trials_after=1, counter_is_floor=False, n_reps=3)
    assert (rep.base["table"].loc["SMA(20) fixed", list(report.TABLE_COLUMNS)] == "= strategy").all()
    assert rep.position_agreement_sma20 == 100.0
    assert rep.base["dsr"]["text"].startswith("DSR = ")


def test_boot_sharpe_flat_resample_is_nan():
    assert np.isnan(report._boot_sharpe(np.zeros(30)))


def test_plot_smoke(full_report):
    import matplotlib.pyplot as plt
    fig = report.plot_equity_drawdown(full_report)
    assert len(fig.axes) == 2
    plt.close(fig)


# --- after the independent review (findings 1, 11, 12, 15, 17) ------------------------------------

def hand_result():
    """Daily returns [0.10, -0.10, 0.10] on 1,000 USDT: 1,100 -> 990 -> 1,089 over 3 days."""
    idx = pd.date_range("2021-01-01", periods=3, freq="D", tz="UTC")
    d = pd.DataFrame({"target_position": 1.0, "executed_position": 1.0, "price": 100.0, "exit_price": 100.0,
                      "cost_usdt": 0.0, "equity_usdt": [1100.0, 990.0, 1089.0]}, index=idx)
    trades = pd.DataFrame(columns=list(backtest.TRADE_COLUMNS))
    meta = {"start": idx[0], "end": ts("2021-01-04"), "initial": 1000.0, "n_days": 3}
    return backtest.BacktestResult(daily=d, trades=trades, meta=meta)


def test_metrics_row_hand():                                            # HAND
    res = hand_result()
    assert (res.meta["end"] - res.meta["start"]).days == 3                # years = 3 / 365
    m = report.metrics_row(res)
    assert m["cagr"] == pytest.approx(31992.275338198557, rel=1e-9)
    assert m["max_dd_pct"] == pytest.approx(0.10, abs=FRAC)
    assert m["calmar"] == pytest.approx(319922.753381986, rel=1e-9)
    assert m["sharpe"] == pytest.approx(5.515130702591431, abs=FRAC)
    assert m["sortino"] == pytest.approx(11.030261405182863, abs=FRAC)


def test_report_buy_hold_pays_two_sides(full_report):
    for ev in (full_report.base, full_report.x2):
        t = ev["results"]["buy & hold"].trades
        assert list(t["side"]) == ["buy", "sell"] and (t["cost_usdt"] > 0).all()


def cost_ratio(trades):
    per_side = np.array([sum(per_side_parts(float(n), SPOT, TAKER).values()) for n in trades["notional_usdt"]])
    return trades["cost_usdt"].to_numpy() / (trades["notional_usdt"].to_numpy() * per_side)


def test_costs_x2_exact_for_every_row(full_report):
    for name in ("strategy", "buy & hold", "SMA(20) fixed"):
        np.testing.assert_allclose(cost_ratio(full_report.x2["results"][name].trades), 2.0, rtol=0, atol=1e-9)
        np.testing.assert_allclose(cost_ratio(full_report.base["results"][name].trades), 1.0, rtol=0, atol=1e-9)
    bars = gbm_bars(21, n=850)
    expo = full_report.base["results"]["strategy"].daily["executed_position"]
    _, _, rnd = next(report._random_results(bars, expo, START, END, n_strategies=1, n_reps=1, seed=18,
                                            cost_scale=2.0))
    np.testing.assert_allclose(cost_ratio(rnd.trades), 2.0, rtol=0, atol=1e-9)


def test_build_report_checks_bars_before_the_rule():
    calls = []

    def spy(b):
        calls.append(b.index[-1])
        return every5_rule(b)
    holdout_bars = gbm_bars(1, n=811, start="2024-01-01")                # last bar 2026-03-21
    assert holdout_bars.index[-1] >= ts("2026-03-19")
    with pytest.raises(HoldoutViolation):
        report.build_report(holdout_bars, spy, "2024-03-01", "2025-11-30", seeds=[1], n_trials_after=1,
                            counter_is_floor=False, n_reps=2)
    assert calls == []
    naive = gbm_bars(1, n=200)
    naive.index = naive.index.tz_localize(None)
    with pytest.raises(ValueError):
        report.build_report(naive, spy, "2018-02-01", "2018-06-01", seeds=[1], n_trials_after=1,
                            counter_is_floor=False, n_reps=2)
    assert calls == []


@pytest.mark.parametrize("bad", [None, 1.5, "18", True])
def test_build_report_rejects_bad_seeds(bad):
    with pytest.raises(ValueError, match="seed"):
        report.build_report(gbm_bars(3, n=200), every5_rule, "2018-01-25", "2018-06-01", seeds=[18, bad],
                            n_trials_after=1, counter_is_floor=False, n_reps=2)


def test_report_log_sensitivities_and_seeds(full_report):
    u = full_report.base["uncertainty"]["strategy"]
    res = full_report.base["results"]["strategy"]
    assert u["sharpe_log"] == pytest.approx(report.log_sharpe(res), abs=FRAC)
    assert 0 <= u["psr_log"] <= 1 and full_report.base["dsr_log"]["text"].startswith("DSR ≤ ")
    assert set(u["ci_bootstrap_by_seed"]) == {18, 19}
    b3 = full_report.base["random"]["benchmark 3"]
    assert {"percentile_log", "threshold_sharpe_log"} <= set(b3)
    md = full_report.to_markdown()
    assert "log returns: percentile" in md and "NaN resamples" in md


def test_report_mixed_flag(full_report):
    rows, mx = full_report.base["rows"], full_report.base["mixed"]
    assert mx["mixed"] == report.is_mixed(rows["strategy"]["sharpe"], rows["buy & hold"]["sharpe"],
                                          rows["strategy"]["final_balance"], rows["buy & hold"]["final_balance"])
    assert "mixed: " in full_report.to_markdown()


def test_dsr_upper_bound_flag():
    rng = np.random.default_rng(0)
    idx = pd.date_range("2018-01-01", periods=900, freq="D", tz="UTC")
    p = 100 * np.exp(np.cumsum(rng.normal(0.004, 0.01, 900)))           # strong drift: DSR near 1
    bars = pd.DataFrame({"open": np.r_[100.0, p[:-1]], "high": p * 1.01, "low": p * 0.99, "close": p}, index=idx)
    rep = report.build_report(bars, report._bh_rule, "2018-01-25", "2020-06-01", seeds=[1], n_trials_after=2,
                              counter_is_floor=True, n_reps=3)
    m = rep.base["margins"]["DSR vs threshold"]
    assert rep.base["dsr"]["dsr_min"] >= 0.95 and m["upper_bound_only"] is True
    assert "upper bound: the margin cannot show a firm pass" in rep.to_markdown()


def gap_bars():
    """Days 1, 2, 3, 5, 6, 7 of January 2018 (the 4th is missing)."""
    idx = pd.DatetimeIndex([ts(f"2018-01-0{d}") for d in (1, 2, 3, 5, 6, 7)])
    p = np.array([100.0, 101, 102, 103, 104, 105])
    return pd.DataFrame({"open": p, "high": p, "low": p, "close": p}, index=idx)


def test_exposure_weighted_by_duration_with_gap():
    bars = gap_bars()
    target = pd.Series([0.0, 1.0, 0.0, 0.0, 0.0, 0.0], index=bars.index)  # long only on the 3rd -> 5th row
    with pytest.warns(UserWarning):
        res = backtest.run_positions(bars, {"spot": target}, "2018-01-02", "2018-01-07")
    assert list(res.daily["executed_position"]) == [0.0, 1.0, 0.0, 0.0]
    assert report.metrics_row(res)["exposure"] == pytest.approx(40.0, abs=FRAC)   # 2 of 5 days, not 1 of 4 rows


def test_dsr_two_variances_hand():                                      # HAND
    d = report.dsr_two_variances(0.06, 2000, 0.0, 3.0, [0.05, 0.04, 0.06, 0.03], 25, True)
    assert d["V_a"] == pytest.approx(0.00016666666666666666, abs=FRAC)
    assert d["sr0_a"] == pytest.approx(0.025783094180136988, abs=FRAC)
    assert d["dsr_a"] == pytest.approx(0.9368019252174336, abs=FRAC)
    assert d["V_b"] == pytest.approx(0.0005011505752876438, abs=FRAC)
    assert d["sr0_b"] == pytest.approx(0.044708981535325924, abs=FRAC)
    assert d["dsr_b"] == pytest.approx(0.7527122766212075, abs=FRAC)
    assert d["dsr_min"] == pytest.approx(0.7527122766212075, abs=FRAC)
    assert d["n_trials"] == 25 and d["text"].startswith("DSR ≤ 0.753")


def test_walk_forward_optimism_fold_table_hand():                       # HAND
    assert report.walk_forward_optimism([1.2, 1.0, 1.4], 0.43) == pytest.approx(0.77, abs=FRAC)


def test_build_report_points_to_search_report():
    with pytest.raises(ValueError, match="build_search_report"):
        report.build_report(gbm_bars(3, n=200), every5_rule, "2018-01-25", "2018-06-01", seeds=[1],
                            n_trials_after=2, counter_is_floor=False, n_variants=2, n_reps=2)


def test_report_protocol_stamp(full_report):
    md = full_report.to_markdown()
    assert report.PROTOCOL_VERSION == "2.1"                       # C18, BK17: every new report
    assert "protocol v2.1" in md and "protocol v2.0" not in md and "protocol v1.3" not in md and "protocol v1.1" not in md and "protocol v1.0" not in md
    assert full_report.settings["protocol version"] == "2.1" and full_report.search is None


# (protocol version, code version) declared on purpose. A new protocol may be written before its code: the second one moves
# only when the code meets it. v2.0: 8.4.c is in src/verdict.py, and section 13 in src/basket.py and src/basket_grade.py.
# v2.1: the team line of PF9 and OD2 are in src/doors.py.
DECLARED_VERSIONS = ("2.1", "2.1")


def test_protocol_version_matches_protocol_and_template():
    """TC16 (phase 7 plan; phase 8 v2.0): the protocol header and the card template name one version, and the pair
    (protocol version, code version) is exactly ``DECLARED_VERSIONS``.

    The protocol has exactly one line starting with "**Version x.y". The first line of experiments/TEMPLATE.md and
    its "Protocol version" field must both say "v" + that version. ``report.PROTOCOL_VERSION`` is the code version.
    A change to any one of the three versions alone makes this test fail."""
    proto = (REPO / "docs" / "evaluation-protocol.md").read_text(encoding="utf-8").splitlines()
    found = [m.group(1) for line in proto if (m := re.match(r"\*\*Version (\d+\.\d+)\b", line))]
    assert len(found) == 1
    template = (REPO / "experiments" / "TEMPLATE.md").read_text(encoding="utf-8").splitlines()
    first = re.fullmatch(r"Follows docs/evaluation-protocol\.md v(\d+\.\d+) — complete its checklist\.", template[0])
    assert first is not None and first.group(1) == found[0]
    field = [m.group(1) for line in template if (m := re.match(r"- \*\*Protocol version:\*\* v(\d+\.\d+)\b", line))]
    assert field == found
    assert (found[0], report.PROTOCOL_VERSION) == DECLARED_VERSIONS


def test_drawdown_and_n5_with_missing_days():
    eq = pd.Series([1100.0, 990.0, 1200.0], index=pd.DatetimeIndex([ts("2021-01-01"), ts("2021-01-02"),
                                                                    ts("2021-01-05")]))
    d = report.drawdown_stats(eq, 1000)
    assert d["max_dd_pct_peak_time"] == ts("2021-01-01") and d["peak_to_recovery_days"] == 4
    with pytest.warns(UserWarning):
        res = backtest.run_positions(gap_bars(), {"spot": pd.Series(1.0, index=gap_bars().index)},
                                     "2018-01-02", "2018-01-07")
    assert res.meta["n_days"] == 4 and report.test_days(res) == 5


# --- Phase 5, code B: Sharpe without the best year (B11) and the new Markdown lines ---------------

def result_from_returns(dates, returns, initial=1000.0):
    """A BacktestResult built by hand (as ``hand_result``): equity = initial × cumulative (1 + r)."""
    idx = pd.DatetimeIndex([ts(d) for d in dates])
    eq = initial * np.cumprod(1 + np.asarray(returns, dtype=float))
    d = pd.DataFrame({"target_position": 1.0, "executed_position": 1.0, "price": 100.0, "exit_price": 100.0,
                      "cost_usdt": 0.0, "equity_usdt": eq}, index=idx)
    trades = pd.DataFrame(columns=list(backtest.TRADE_COLUMNS))
    meta = {"start": idx[0], "end": idx[-1] + pd.Timedelta(days=1), "initial": initial, "n_days": len(idx)}
    return backtest.BacktestResult(daily=d, trades=trades, meta=meta)


EX_DATES = ["2020-12-30", "2020-12-31", "2021-12-30", "2021-12-31", "2022-01-01", "2022-01-02"]


def test_sharpe_ex_best_year_hand():                                                 # HAND
    res = result_from_returns(EX_DATES, [0.10, 0.10, -0.10, 0.05, 0.20, -0.10])     # HAND
    eb = report.sharpe_ex_best_year(res)
    np.testing.assert_allclose(eb["yearly"].to_numpy(), [0.21, -0.055, 0.08], rtol=0, atol=FRAC)  # HAND
    assert eb["best_year"] == 2020                                                  # HAND
    assert eb["best_year_return"] == pytest.approx(0.21, abs=FRAC)
    assert eb["sharpe_ex_best_year"] == pytest.approx(1.662874473660449, abs=FRAC)  # HAND
    assert eb["n_days_ex"] == 4
    # with every day (no year dropped) the same formula gives the HAND value 6.6298356402380225
    assert report.annual_sharpe(res) == pytest.approx(6.6298356402380225, abs=FRAC)  # HAND


def test_sharpe_ex_best_year_tie_goes_to_the_earliest():
    res = result_from_returns(EX_DATES, [0.10, 0.10, 0.10, 0.10, -0.05, 0.02])
    assert report.sharpe_ex_best_year(res)["best_year"] == 2020


def test_sharpe_ex_best_year_needs_two_years():
    res = result_from_returns(["2021-01-01", "2021-01-02", "2021-12-31"], [0.1, -0.1, 0.1])
    with pytest.raises(ValueError, match="2 calendar years"):
        report.sharpe_ex_best_year(res)


def test_sharpe_ex_best_year_flat_rest_is_nan():
    res = result_from_returns(["2020-12-31", "2021-01-01", "2021-01-02"], [0.5, 0.0, 0.0])
    eb = report.sharpe_ex_best_year(res)
    assert eb["best_year"] == 2020 and np.isnan(eb["sharpe_ex_best_year"])


def test_report_ex_best_year_and_kill_switch_lines(full_report):
    for ev in (full_report.base, full_report.x2):
        eb = ev["ex_best_year"]
        assert eb["sharpe_ex_best_year"] == pytest.approx(
            report.sharpe_ex_best_year(ev["results"]["strategy"])["sharpe_ex_best_year"], abs=FRAC)
        assert "kill_switch" in ev
    md = full_report.to_markdown()
    assert md.count("- Sharpe without the best year (informative; plan D10, B11): ") == 2
    assert md.count("sensitivity (plan D9): no verdict, DSR or label") == 2


def test_report_ex_best_year_not_applicable_in_one_year():
    rep = report.build_report(gbm_bars(3, n=200), every5_rule, "2018-01-25", "2018-06-01", seeds=[1],
                              n_trials_after=1, counter_is_floor=False, n_reps=2)
    assert rep.base["ex_best_year"] == report.EX_BEST_YEAR_NOT_APPLICABLE
    assert "Sharpe without the best year (informative; plan D10, B11): not applicable (fewer than 2 calendar " \
           "years)" in rep.to_markdown()
