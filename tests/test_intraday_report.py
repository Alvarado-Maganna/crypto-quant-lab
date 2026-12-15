"""Intraday report, search, verdict and kill switch (Phase 6, M2; protocol v1.2 section 12; decisions C1-C20).
Synthetic candles only: no file in data/ is read.

What is checked: every metric (Sharpe, DSR, n_obs, bootstrap) of a 4h report equals the same number computed
outside the report on its calendar-day returns; benchmarks 1-2 run on the 1d bars (C7); benchmarks 3-4 shuffle
the spells in bars (C8); costs × 3 never reach the label (C15); the walk-forward selects on daily rows and
its causality dates follow C10; the refit never sees a future cut at midday; ``run_status`` (C14); the kill
switch on daily rows with the calendar-day timing (C16).
"""

import warnings

import numpy as np
import pandas as pd
import pytest

from src import backtest, intraday, kill_switch, metrics, report, search
from src import verdict as vd
from src.long_flat import shuffle_spells, sma_signal
from src.search import Variant

H4 = pd.Timedelta(hours=4)
DAY = pd.Timedelta(days=1)
NOW = pd.Timestamp("2026-12-14 12:00", tz="UTC")


def ts(s):
    return pd.Timestamp(s, tz="UTC")


def gbm4(seed, days, start, sigma=0.012, drift=0.0003):
    rng = np.random.default_rng(seed)
    n = days * 6
    idx = pd.date_range(start, periods=n, freq="4h", tz="UTC")
    close = 100 * np.exp(np.cumsum(rng.normal(drift, sigma, n)))
    open_ = np.r_[100.0, close[:-1]] * np.exp(rng.normal(0, sigma / 4, n))
    high = np.maximum(open_, close) * np.exp(np.abs(rng.normal(0, sigma / 2, n)))
    low = np.minimum(open_, close) * np.exp(-np.abs(rng.normal(0, sigma / 2, n)))
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close, "volume": 1.0}, index=idx)


def to_daily(b4):
    g = b4.groupby(b4.index.normalize())
    return pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                         "close": g["close"].last(), "volume": g["volume"].sum()})


def pair(seed, days, start, drop=0.03):
    """4h bars with random missing bars, and the complete native 1d bars of the same path."""
    full = gbm4(seed, days, start)
    keep = np.random.default_rng(seed + 1).random(len(full)) >= drop
    keep[:200] = True
    return full[keep], to_daily(full)


def sma_bars(n):
    def rule(b):
        return sma_signal(b["close"], n)
    rule.__name__ = f"sma{n}_bars"
    return rule


def daily_r(res):
    eq = res.daily["equity_usdt"].to_numpy(dtype=float)
    return np.r_[eq[0] / res.meta["initial"] - 1, eq[1:] / eq[:-1] - 1]


@pytest.fixture(scope="module")
def rep4():
    b4, b1 = pair(11, 560, "2020-06-01")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rep = report.build_report(b4, sma_bars(30), "2020-08-01", "2021-12-01", seeds=[1, 2], n_trials_after=3,
                                  counter_is_floor=True, n_reps=12, sharpe_threshold=0.5, now=NOW, name="4h",
                                  bar_size="4h", daily_bars=b1, decision_points=intraday.EVERY_BAR)
    return rep, b4, b1


# --- a. metrics come from the daily rows ----------------------------------------------------------

def test_sharpe_dsr_and_n_obs_equal_the_daily_returns_computed_outside(rep4):
    rep, _, _ = rep4
    strat = rep.base["results"]["strategy"]
    r = daily_r(strat)
    n_days = (ts("2021-12-01") - ts("2020-08-01")).days
    assert len(r) == n_days == rep.window["n_days"] == rep.window["calendar days (B8)"] < rep.window["n_bars"]
    assert rep.base["rows"]["strategy"]["sharpe"] == pytest.approx(metrics.sharpe(r, 365), rel=1e-12)
    d = rep.base["dsr"]
    m = metrics.moments(r)
    assert d["n_obs"] == n_days
    se = metrics.sharpe_standard_error(r, "psr")
    want = metrics.deflated_sharpe(metrics.sharpe(r), n_days, m["skewness"], m["raw kurtosis"], 3, se ** 2)
    assert d["dsr"] == pytest.approx(want, rel=1e-12)
    assert rep.base["uncertainty"]["strategy"]["se"] == pytest.approx(metrics.annualize_sharpe(se, 365), rel=1e-12)


def test_bootstrap_uses_blocks_of_20_days(rep4):
    rep, _, _ = rep4
    r = daily_r(rep.base["results"]["strategy"])

    def stat(x):
        return metrics.sharpe(x, 365) if np.std(x) > 0 else float("nan")
    _, lo, hi = metrics.bootstrap_ci(r, stat=stat, n_boot=5_000, level=0.95, block_len=20, seed=1)
    assert rep.base["uncertainty"]["strategy"]["ci_bootstrap"] == pytest.approx((lo, hi), rel=1e-12)


def test_best_year_and_yearly_use_daily_rows(rep4):
    rep, _, _ = rep4
    strat = rep.base["results"]["strategy"]
    eb = rep.base["ex_best_year"]
    r = pd.Series(daily_r(strat), index=strat.daily.index)
    rest = r[r.index.year != eb["best_year"]].to_numpy()
    assert eb["n_days_ex"] == len(rest) and eb["sharpe_ex_best_year"] == pytest.approx(metrics.sharpe(rest, 365))


# --- b. benchmarks -----------------------------------------------------------------------------------

def test_benchmarks_1_2_run_on_the_1d_bars_with_the_same_daily_dates(rep4):
    rep, _, b1 = rep4
    res = rep.base["results"]
    sma1d = backtest.run(b1, lambda b: sma_signal(b["close"], 20), "2020-08-01", "2021-12-01")
    bh1d = backtest.run(b1, lambda b: pd.Series(1.0, index=b.index), "2020-08-01", "2021-12-01")
    pd.testing.assert_frame_equal(res["SMA(20) fixed"].daily, sma1d.daily)
    pd.testing.assert_frame_equal(res["buy & hold"].daily, bh1d.daily)
    assert res["strategy"].daily.index.equals(res["buy & hold"].daily.index)
    assert np.isnan(rep.position_agreement_sma20) and "position agreement with the SMA(20) (6.a)" in rep.not_applicable


def test_benchmark_inputs_are_checked():
    b4, b1 = pair(12, 120, "2021-01-01")
    kw = dict(seeds=[1], n_trials_after=1, counter_is_floor=True, n_reps=2)
    with pytest.raises(ValueError, match="daily_bars"):
        report.build_report(b4, sma_bars(20), "2021-02-15", "2021-04-01", bar_size="4h", decision_points=intraday.EVERY_BAR, **kw)
    with pytest.raises(ValueError, match="daily_bars is only"):
        report.build_report(b1, lambda b: sma_signal(b["close"], 20), "2021-02-15", "2021-04-01", daily_bars=b1, **kw)
    with pytest.raises(ValueError, match="same dates"), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        report.build_report(b4, sma_bars(20), "2021-02-15", "2021-04-01", bar_size="4h",
                            daily_bars=b1.drop(ts("2021-03-10")), decision_points=intraday.EVERY_BAR, **kw)


def test_random_benchmark_shuffles_spells_in_bars_on_4h(rep4):
    rep, b4, _ = rep4
    strat = rep.base["results"]["strategy"]
    expo = strat.bars["executed_position"]
    rng = np.random.default_rng(1)
    manual = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for _ in range(12):
            path = shuffle_spells(expo.to_numpy(), rng)
            assert path.sum() == expo.sum() and (np.diff(np.r_[0, path]) == 1).sum() == (np.diff(np.r_[0, expo]) == 1).sum()
            target = report._target_from_exposure(b4, ts("2021-12-01"), expo.index, path)
            res = backtest.run_positions(b4, {"spot": target}, "2020-08-01", "2021-12-01", bar_size="4h")
            manual.append(report.annual_sharpe(res))
        again = report.random_sharpes(b4, expo, "2020-08-01", "2021-12-01", n_strategies=1, n_reps=12, seed=1,
                                      bar_size="4h")
    sr = rep.base["rows"]["strategy"]["sharpe"]
    assert rep.base["random"]["benchmark 3"]["percentile"] == report.percentile_below(sr, manual)
    np.testing.assert_allclose(again[:, 0], manual, rtol=0, atol=0)          # same seed -> same result


def test_pct_max_n_reproduces_the_intraday_sensitivity_percentile(rep4):
    rep, b4, _ = rep4
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pct = vd._pct_max_n(rep, b4, rep.settings["n_trials_after"])
    assert pct == rep.base["random"]["max of N, sensitivity (N = counter after)"]["percentile"]


# --- c. costs × 3, fall inside the day, Markdown ---------------------------------------------------------

def test_costs_x3_are_informative_and_never_change_the_label(rep4):
    rep, b4, _ = rep4
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        x3 = backtest.run(b4, sma_bars(30), "2020-08-01", "2021-12-01", cost_scale=3.0, bar_size="4h")
    assert rep.x3["sharpe"] == pytest.approx(report.annual_sharpe(x3), rel=1e-12)
    assert rep.x3["final_usdt"] == pytest.approx(float(x3.daily["equity_usdt"].iloc[-1]), rel=1e-12)
    assert "never an input of the label" in rep.x3["label"]
    inputs = vd.phase_label_inputs(rep, b4, n_final=3)
    saved = rep.x3
    try:
        rep.x3 = {**saved, "sharpe": -99.0, "final_usdt": 1.0}
        assert vd.phase_label_inputs(rep, b4, n_final=3) == inputs
    finally:
        rep.x3 = saved


def test_fall_inside_day_and_markdown(rep4):
    rep, _, _ = rep4
    for block in (rep.base, rep.x2):
        f = block["fall_inside_day"]
        bars_eq = block["results"]["strategy"].bars["equity_usdt"]
        want = report.drawdown_stats(bars_eq, 1_000.0)
        assert (f["pct"], f["usdt"]) == (want["max_dd_pct"], want["max_dd_usdt"])
        assert f["pct"] >= block["rows"]["strategy"]["max_dd_pct"] - 1e-12     # daily marks are a subset
        assert "never changes the label" in f["label"]
    md = rep.to_markdown()
    for text in ("protocol v1.2", "### Costs × 3 (I8)", "Largest fall measured at bar opens", "4h bars:",
                 "bar_size: 4h", "Position agreement with the fixed SMA(20) (D2.e): see Not applicable"):
        assert text in md


def test_kill_switch_of_the_report_reads_daily_rows(rep4):
    rep, _, _ = rep4
    ks = rep.base["kill_switch"]
    pd.testing.assert_frame_equal(ks["result_without"].daily, rep.base["results"]["strategy"].daily)


# --- d. kill switch timing (C16) -----------------------------------------------------------------------

def test_kill_switch_intraday_sells_at_00_00_two_days_after_the_trigger_row():
    opens = np.r_[np.full(18, 100.0), 100.0, np.full(5, 60.0), np.full(18, 60.0), np.full(12, 90.0), 90.0]
    idx = pd.date_range("2024-01-01", periods=len(opens), freq="4h", tz="UTC")
    bars = pd.DataFrame({"open": opens, "high": opens, "low": opens, "close": np.r_[opens[1:], opens[-1]]}, index=idx)
    target = pd.Series(1.0, index=bars.loc[:"2024-01-10"].index)
    ks = kill_switch.kill_switch_curve(bars, target, "2024-01-02", "2024-01-10", bar_size="4h")
    assert ks["triggered"] and ks["trigger_time"] == ts("2024-01-04")      # row of 01-04 valued at 01-05 00:00
    assert ks["exit_time"] == ts("2024-01-06 00:00") and ks["exit_price"] == 60.0
    assert ks["exit_caused_by_switch"] and ks["final_usdt"] < ks["final_usdt_without"]


# --- e. run_status (C14) -------------------------------------------------------------------------------

@pytest.mark.parametrize("status", ["not run — data gate", "not run — N5 by design", "not run — cost gate",
                                    "not run — condition not met"])
def test_run_status_not_run_values_give_not_evaluable(status):
    out = vd.phase_label(run_status=status, verdict=None, n5_met=None, n_final=None, dsr_min=None,
                         pct_max_n=None, sharpe_costs_x2=None, sharpe_ex_best_year=None)
    assert out["label"] == "not evaluable" and out["text"] == f"not evaluable ({status})"
    assert status in vd.NOT_RUN_STATUSES


@pytest.mark.parametrize("status", ["not run — data", "not run - cost gate", "not run", "Run", None, ""])
def test_run_status_other_text_raises(status):
    with pytest.raises(ValueError, match="run_status"):
        vd.phase_label(run_status=status, verdict=None, n5_met=None, n_final=None, dsr_min=None,
                       pct_max_n=None, sharpe_costs_x2=None, sharpe_ex_best_year=None)


# --- f. walk-forward on 4h bars --------------------------------------------------------------------------

FOLDS = [("2020-07-01", "2021-01-01"), ("2021-01-01", "2021-07-01"), ("2021-07-01", "2022-01-01")]
TRAIN_START = "2019-09-01"


def ret_bars(b):
    return (b["close"] / b["close"].shift(60) - 1).to_frame("ret60")


def spy_make_rule():
    log = {"last": [], "params": []}

    def make_rule(train):
        log["last"].append(train.index[-1])
        params = search.fit_standardizer(ret_bars(train).dropna())
        log["params"].append(params)

        def rule(b):
            z = search.apply_standardizer(ret_bars(b), params)["ret60"]
            return (z > 0.3).astype(float).where(z.notna())
        return rule
    return make_rule, log


def test_fold_check_dates_add_a_bar_off_midnight_and_a_decision_point():
    days = pd.date_range("2024-01-01", periods=5, freq="D", tz="UTC")
    idx = days.append(pd.DatetimeIndex([ts("2024-01-04 12:00"), ts("2024-01-06")])).sort_values()
    a, b, end = ts("2024-01-01"), ts("2024-01-06"), ts("2024-01-06")
    assert search._fold_check_dates(idx, a, b, end) == [ts("2024-01-01"), ts("2024-01-03"), ts("2024-01-05")]
    got = search._fold_check_dates(idx, a, b, end, bar_size="4h")
    assert ts("2024-01-04 12:00") in got and len(got) == 4
    fri = lambda i: np.asarray(i.day_of_week == 4)                     # noqa: E731  2024-01-05 is a Friday
    tue = lambda i: np.asarray(i == ts("2024-01-02"))                  # noqa: E731
    assert len(search._fold_check_dates(idx, a, b, end, bar_size="4h", decision_points=fri)) == 4   # already in
    assert ts("2024-01-02") in search._fold_check_dates(idx, a, b, end, bar_size="4h", decision_points=tue)
    with pytest.raises(ValueError, match="decision point"):
        search._fold_check_dates(idx, a, b, end, decision_points=lambda i: np.zeros(len(i), bool))


def test_run_search_checks_causality_on_a_bar_off_midnight():
    """A rule that peeks only at bars that do not open at 00:00 is caught by the walk-forward's own checks."""
    full = gbm4(31, 960, "2019-06-01")
    days = full.loc[full.index == full.index.normalize()]
    bars = pd.concat([days, full.loc[[ts("2020-09-15 12:00"), ts("2021-03-15 12:00"), ts("2021-09-15 12:00")]]]).sort_index()

    def sneaky(b):
        s = sma_signal(b["close"], 30)
        late = intraday.not_midnight(b.index)
        return s.where(~late, (b["close"].shift(-1) > b["close"]).astype(float))
    folds, end = search.check_folds(FOLDS)
    with pytest.raises(AssertionError, match="12:00"), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        search.run_search(bars, [Variant("sneaky", rule=sneaky, decision_points=intraday.EVERY_BAR),
                                 Variant("sma", rule=sma_bars(30), decision_points=intraday.EVERY_BAR)], folds, end,
                          train_start=TRAIN_START, bar_size="4h")


@pytest.fixture(scope="module")
def search4():
    b4, b1 = pair(21, 960, "2019-06-01", drop=0.02)
    cadence = intraday.cadence_decision_points
    variants = [Variant("sma30", rule=sma_bars(30), decision_points=intraday.EVERY_BAR),
                Variant("sma90", rule=sma_bars(90), decision_points=cadence),
                Variant("sma180", rule=sma_bars(180), decision_points=intraday.EVERY_BAR)]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rep = report.build_search_report(b4, variants, FOLDS, train_start=TRAIN_START, seeds=[3], n_trials_after=5,
                                         counter_is_floor=True, n_reps=6, now=NOW, bar_size="4h", daily_bars=b1)
    return rep, b4, b1, variants


def test_search_selects_on_daily_rows(search4):
    rep, b4, _, variants = search4
    main = rep.search["main"]["run"]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for k, (a, _) in enumerate(main.folds):
            for j, v in enumerate(variants):
                res = backtest.run(b4, v.rule, TRAIN_START, a - 2 * DAY, bar_size="4h")
                assert main.in_sample_sharpes[k, j] == pytest.approx(metrics.sharpe(daily_r(res), 365), rel=1e-12)
    strat = rep.base["results"]["strategy"]
    assert rep.base["dsr"]["n_obs"] == len(strat.daily) == (ts("2021-12-31") - ts("2020-07-01")).days
    vr = rep.search["variant_returns"]
    assert vr.index.equals(strat.daily.index)
    va = np.var([metrics.sharpe(vr[c].to_numpy()) for c in vr.columns], ddof=1)
    assert rep.search["dsr"]["V_a"] == pytest.approx(va, rel=1e-12)
    assert rep.settings["bar_size"] == "4h" and rep.x3 is not None and "fall_inside_day" in rep.base


def test_search_label_horizon_in_bars_is_converted_to_days():
    assert search.label_horizon_in_days(None, 30, "4h") == 5
    assert search.label_horizon_in_days(None, 200, "4h") == 34
    assert search.label_horizon_in_days(30, None, "4h") == 30
    with pytest.raises(ValueError, match="not both"):
        search.label_horizon_in_days(30, 30, "4h")
    search.check_purge(21, search.label_horizon_in_days(None, 30, "4h"))         # max(21, 5) = 21 passes
    with pytest.raises(ValueError):
        search.check_purge(21, search.label_horizon_in_days(None, 200, "4h"))     # 34 days > 21


def _leak_run(bars):
    make_rule, log = spy_make_rule()
    variants = [Variant("refit z60", make_rule=make_rule, decision_points=intraday.EVERY_BAR),
                Variant("sma30", rule=sma_bars(30), decision_points=intraday.EVERY_BAR)]
    folds, end = search.check_folds(FOLDS)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        sr = search.run_search(bars, variants, folds, end, train_start=TRAIN_START, purge_days=21,
                               label_horizon_days=search.label_horizon_in_days(None, 60, "4h"), bar_size="4h")
        res = backtest.run_positions(bars, {"spot": sr.target}, folds[0][0], end, bar_size="4h")
    return sr, log, res, folds


def test_refit_never_sees_a_future_cut_at_midday():
    full = gbm4(41, 960, "2019-06-01")
    sr, log, res, folds = _leak_run(full)
    a3 = folds[2][0]
    t = a3 - DAY + pd.Timedelta(hours=12)                     # cut at 12:00 of the day before fold 3
    moved = full.copy()
    after = moved.index > t                                   # 16:00 and 20:00 of that day are already future
    rng = np.random.default_rng(42)
    for col in ("open", "high", "low", "close"):
        moved.loc[after, col] = moved.loc[after, col].to_numpy() * rng.uniform(0.7, 1.3, after.sum())
    moved["high"] = moved[["open", "high", "low", "close"]].max(axis=1)
    moved["low"] = moved[["open", "high", "low", "close"]].min(axis=1)
    sr2, log2, res2, _ = _leak_run(moved)
    for last, (a, _) in zip(log["last"], folds):
        assert last < a - pd.Timedelta(days=21)
    assert sr2.chosen == sr.chosen
    np.testing.assert_array_equal(sr2.in_sample_sharpes, sr.in_sample_sharpes)
    for p, q in zip(log["params"], log2["params"]):
        pd.testing.assert_series_equal(p["mean"], q["mean"], check_exact=True)
        pd.testing.assert_series_equal(p["std"], q["std"], check_exact=True)
    up_to = res.bars.index <= t
    np.testing.assert_array_equal(res2.bars["executed_position"].to_numpy()[up_to],
                                  res.bars["executed_position"].to_numpy()[up_to])
    assert not np.array_equal(res2.bars["equity_usdt"].to_numpy()[~up_to], res.bars["equity_usdt"].to_numpy()[~up_to])
    assert not res2.bars.loc[res2.bars.index > t, "executed_position"].equals(
        res.bars.loc[res.bars.index > t, "executed_position"])                  # the change reaches later positions
