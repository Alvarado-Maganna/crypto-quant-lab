"""Tests of src/search.py and report.build_search_report. Synthetic prices only (no file in data/ is read).

Values marked HAND were computed outside the repo: they are fixed, with fixed tolerances.
"""

import numpy as np
import pandas as pd
import pytest

from src import backtest, metrics, report, search
from src.long_flat import sma_signal
from src.search import Variant

FRAC = 1e-9


def ts(s):
    return pd.Timestamp(s, tz="UTC")


def gbm_bars(seed, n=1676, sigma=0.03, start="2017-06-01"):
    """Synthetic GBM candles; the default runs 2017-06-01 -> 2022-01-02."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range(start, periods=n, freq="D", tz="UTC")
    close = 100 * np.exp(np.cumsum(rng.normal(0.0005, sigma, n)))
    open_ = np.r_[100.0, close[:-1]]
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close) * 1.01,
                         "low": np.minimum(open_, close) * 0.99, "close": close}, index=idx)


def sma20(bars):
    return sma_signal(bars["close"], window=20)


def always(value):
    def rule(bars):
        return pd.Series(float(value), index=bars.index)
    return rule


def ret20(bars):
    return (bars["close"] / bars["close"].shift(20) - 1).to_frame("ret20")


def spy_make_rule():
    """Refitted toy rule: scale the 20-day return with the training mean and SD; long if > 0.
    Records the last date and the scaler of every call."""
    log = {"last": [], "params": []}

    def make_rule(train):
        log["last"].append(train.index[-1])
        params = search.fit_standardizer(ret20(train).dropna())
        log["params"].append(params)

        def rule(bars):
            z = search.apply_standardizer(ret20(bars), params)["ret20"]
            return (z > 0).astype(float).where(z.notna())
        return rule
    return make_rule, log


FOLDS3 = [("2019-01-01", "2020-01-01"), ("2020-01-01", "2021-01-01"), ("2021-01-01", "2022-01-01")]
TRAIN_START = "2017-09-01"


# --- T2. effective N ----------------------------------------------------------------------------

Z = np.array([[1, 1, 1, 1], [-1, 1, -1, 1], [1, -1, -1, 1], [-1, -1, 1, 1],
              [1, 1, 1, -1], [-1, 1, -1, -1], [1, -1, -1, -1], [-1, -1, 1, -1]], dtype=float)
Z0 = np.array([1, -1, 1, -1, -1, 1, -1, 1], dtype=float)


def test_effective_n_identical_independent_intermediate():                    # HAND
    same = pd.DataFrame(np.repeat(0.01 * Z[:, [0]], 4, axis=1))
    assert metrics.effective_n_trials(returns=same) == pytest.approx(1.0, abs=FRAC)
    assert metrics.effective_n_trials(returns=pd.DataFrame(0.01 * Z)) == pytest.approx(4.0, abs=FRAC)
    mid = pd.DataFrame(0.01 * (Z + Z0[:, None]))                             # off-diagonal correlation 0.5
    assert metrics.effective_n_trials(returns=mid) == pytest.approx(2.5, abs=FRAC)   # formula (i)


# --- T4. selection ----------------------------------------------------------------------------

def test_select_best_ties_and_nan():                                          # HAND
    assert search.select_best([[0.5, 0.9, 0.9], [np.nan, 0.2, 0.1], [0.3, 0.3, 0.3]]) == [1, 1, 0]
    with pytest.raises(ValueError):
        search.select_best([[0.5, 0.9], [np.nan, np.nan]])


# --- folds ------------------------------------------------------------------------------------

def test_every_oos_row_in_exactly_one_fold():
    folds, end = search.check_folds(FOLDS3)
    assert end == ts("2021-12-31")
    days = pd.date_range("2019-01-01", "2021-12-31", freq="D", tz="UTC")
    which = search.fold_of(days, folds)
    assert (which >= 0).all()
    for k, (a, b) in enumerate(folds):
        assert ((days >= a) & (days < b)).sum() == (which == k).sum()
    assert search.fold_of([ts("2018-12-31"), ts("2022-01-01")], folds).tolist() == [-1, -1]


def test_last_fold_cut_at_dev_end():
    folds, end = search.check_folds([("2024-01-01", "2025-01-01"), ("2025-01-01", "2025-12-01")])
    assert end == backtest.DEV_END


# --- T5. stitching ----------------------------------------------------------------------------

def test_stitch_switches_once_and_pays():                                     # HAND
    bars = gbm_bars(3, n=1000, start="2017-06-01")
    folds, end = search.check_folds([("2019-01-01", "2019-07-01"), ("2019-07-01", "2020-01-01")])
    a_rule, b_rule = always(1), always(0)
    chosen = search.select_best([[1.0, 0.5], [0.2, 0.9]])                    # forced: fold 1 -> A, fold 2 -> B
    assert chosen == [0, 1]
    rules = [[a_rule, b_rule][c] for c in chosen]
    target = search.stitch_target(bars, folds, rules, end)
    res = backtest.run_positions(bars, {"spot": target}, folds[0][0], end)
    pos = res.daily["executed_position"]
    in1 = pos.index < folds[1][0]
    assert (pos[in1] == 1).all() and (pos[~in1] == 0).all()
    assert int((pos.diff().fillna(0) != 0).sum()) == 1                       # one change, between the folds
    t = res.trades
    assert list(t["side"]) == ["buy", "sell"]
    assert t["time"].iloc[1] == folds[1][0] and t["cost_usdt"].iloc[1] > 0


# --- T6. purge --------------------------------------------------------------------------------

def test_purge_hand():                                                        # HAND
    bars = gbm_bars(1, n=900, start="2019-06-01")
    tb = search.purged_train_bars(bars, "2019-07-01", "2021-01-01", purge_days=21)
    assert tb.index[-1] == ts("2020-12-10")
    with pytest.raises(ValueError):
        search.purged_train_bars(bars, "2019-07-01", "2021-01-01", purge_days=20)
    with pytest.raises(ValueError):
        search.purged_train_bars(bars, "2019-07-01", "2021-01-01", purge_days=21, label_horizon_days=30)


# --- T7. leak test ----------------------------------------------------------------------------

def _leak_run(bars):
    make_rule, log = spy_make_rule()
    variants = [Variant("refit z20", make_rule=make_rule), Variant("SMA(20)", rule=sma20)]
    folds, end = search.check_folds(FOLDS3)
    sr = search.run_search(bars, variants, folds, end, train_start=TRAIN_START, purge_days=21,
                           label_horizon_days=20)
    res = backtest.run_positions(bars, {"spot": sr.target}, folds[0][0], end)
    return sr, log, res, folds


def test_refit_never_sees_the_future():
    bars = gbm_bars(5)
    sr, log, res, folds = _leak_run(bars)
    # (a) make_rule received only dates before a_k - purge_days
    assert len(log["last"]) == 3
    for last, (a, _) in zip(log["last"], folds):
        assert last < a - pd.Timedelta(days=21)
    # (b) multiply the future (from a_3 on) by 10: nothing decided before a_3 may change
    a3 = folds[2][0]
    future = bars.copy()
    cols = ["open", "high", "low", "close"]
    future.loc[future.index >= a3, cols] *= 10
    sr2, log2, res2, _ = _leak_run(future)
    assert sr2.chosen == sr.chosen
    np.testing.assert_array_equal(sr2.in_sample_sharpes, sr.in_sample_sharpes)
    for p, q in zip(log["params"], log2["params"]):
        pd.testing.assert_series_equal(p["mean"], q["mean"], check_exact=True)
        pd.testing.assert_series_equal(p["std"], q["std"], check_exact=True)
    up_to = res.daily.index <= a3
    np.testing.assert_array_equal(res2.daily["executed_position"].to_numpy()[up_to],
                                  res.daily["executed_position"].to_numpy()[up_to])
    assert res.daily.index[up_to][-1] == a3


# --- T8. end to end, identical variants -------------------------------------------------------

@pytest.fixture(scope="module")
def same_three():
    bars = gbm_bars(7)
    variants = [Variant(f"SMA(20) copy {i}", rule=sma20) for i in (1, 2, 3)]
    rep = report.build_search_report(bars, variants, FOLDS3, train_start=TRAIN_START, seeds=[11, 12],
                                     n_trials_after=7, counter_is_floor=True, n_reps=3,
                                     name="three identical variants", now="2026-12-10 12:00:00+00:00")
    return bars, rep


def test_identical_variants_equal_the_fixed_rule(same_three):
    bars, rep = same_three
    s = rep.search
    assert s["main"]["run"].chosen == [0, 0, 0] and s["rolling"]["run"].chosen == [0, 0, 0]
    strat = rep.base["results"]["strategy"]
    alone = backtest.run(bars, sma20, FOLDS3[0][0], "2021-12-31")
    np.testing.assert_allclose(backtest.daily_returns(strat).to_numpy(),
                               backtest.daily_returns(alone).to_numpy(), rtol=0, atol=1e-12)
    assert (search.fold_of(strat.daily.index, s["folds"]) >= 0).all()


def test_identical_variants_dsr_and_effective_n(same_three):
    _, rep = same_three
    d = rep.base["dsr"]
    r = backtest.daily_returns(rep.base["results"]["strategy"]).to_numpy()
    assert rep.search["effective_n"] == pytest.approx(1.0, abs=FRAC)
    assert d["V_a"] == 0
    assert d["dsr_a"] == pytest.approx(metrics.psr(r, sr_star=0.0), abs=1e-12)
    assert d["dsr_min"] == min(d["dsr_a"], d["dsr_b"])
    assert d["text"].startswith("DSR ≤ ")
    assert rep.base["margins"]["DSR vs threshold"]["margin_se"] == pytest.approx(
        report.probability_margin(d["dsr_min"], 0.95), abs=FRAC)


def test_identical_variants_max_of_n_and_markdown(same_three):
    _, rep = same_three
    rnd = rep.base["random"]
    assert rnd["max of N, main (N = variants)"]["N"] == 3
    assert set(rnd["max of N, main (N = variants)"]["by_seed"]) == {11, 12}
    assert rnd["max of N, sensitivity (N = counter after)"]["N"] == 7
    md = rep.to_markdown()
    assert "Search (4.3.a, 5.3)" in md and "protocol v2.0" in md and "protocol v1.0" not in md   # T12; C18
    assert report.EFFECTIVE_N_NOTE in md
    for k in report.SEARCH_NOT_APPLICABLE_REMOVED:
        assert k not in rep.not_applicable
    assert rep.settings["protocol version"] == "2.0"


def test_x2_block_recomputes_v_a_at_costs_x2():
    bars = gbm_bars(4)
    rules = {"SMA(20)": sma20, "SMA(40)": lambda b: sma_signal(b["close"], window=40)}
    variants = [Variant(k, rule=r) for k, r in rules.items()]
    rep = report.build_search_report(bars, variants, FOLDS3, train_start=TRAIN_START, seeds=[1],
                                     n_trials_after=4, counter_is_floor=True, n_reps=2)
    by_hand = [metrics.sharpe(backtest.daily_returns(
        backtest.run(bars, r, FOLDS3[0][0], "2021-12-31", cost_scale=2.0)).to_numpy()) for r in rules.values()]
    assert rep.x2["dsr"]["V_a"] == pytest.approx(float(np.var(by_hand, ddof=1)), abs=1e-12)
    assert rep.x2["dsr"]["V_a"] != rep.base["dsr"]["V_a"]
    # the x2 block runs the same stitched positions as the base block
    np.testing.assert_array_equal(rep.x2["results"]["strategy"].daily["executed_position"].to_numpy(),
                                  rep.base["results"]["strategy"].daily["executed_position"].to_numpy())


# --- R2 M1 / M2: a flat variant, dsr = dsr_min --------------------------------------------------

def sma40(bars):
    return sma_signal(bars["close"], window=40)


@pytest.fixture(scope="module")
def with_flat():
    bars = gbm_bars(6)
    variants = [Variant("SMA(20)", rule=sma20), Variant("SMA(40)", rule=sma40), Variant("flat", rule=always(0))]
    rep = report.build_search_report(bars, variants, FOLDS3, train_start=TRAIN_START, seeds=[1],
                                     n_trials_after=5, counter_is_floor=True, n_reps=2)
    return bars, rep


def _oos_returns(bars, rule, cost_scale=1.0):
    return backtest.daily_returns(backtest.run(bars, rule, FOLDS3[0][0], "2021-12-31", cost_scale=cost_scale))


def test_flat_variant_sharpe_is_zero_in_v_a(with_flat):
    bars, rep = with_flat
    for ev, scale in ((rep.base, 1.0), (rep.x2, 2.0)):
        s1, s2 = (metrics.sharpe(_oos_returns(bars, r, scale).to_numpy()) for r in (sma20, sma40))
        assert ev["dsr"]["V_a"] == pytest.approx(float(np.var([s1, s2, 0.0], ddof=1)), abs=1e-12)
        assert ev["dsr"]["flat_variants"] == ["flat"]
        assert ev["dsr"]["variant_sharpes_daily"]["flat"] == 0.0
    assert rep.search["flat_variants"] == ["flat"]
    assert report.FLAT_VARIANT_NOTE in rep.to_markdown()


def test_flat_variant_left_out_of_effective_n(with_flat):
    bars, rep = with_flat
    two = pd.DataFrame({"SMA(20)": _oos_returns(bars, sma20), "SMA(40)": _oos_returns(bars, sma40)})
    assert rep.search["effective_n"] == pytest.approx(metrics.effective_n_trials(returns=two), abs=1e-12)


def test_effective_n_not_applicable_with_one_non_flat_variant():
    variants = [Variant("SMA(20)", rule=sma20), Variant("flat", rule=always(0))]
    rep = report.build_search_report(gbm_bars(6), variants, FOLDS3, train_start=TRAIN_START, seeds=[1],
                                     n_trials_after=2, counter_is_floor=True, n_reps=2)
    assert rep.search["effective_n"] == report.EFFECTIVE_N_TOO_FEW
    assert report.EFFECTIVE_N_TOO_FEW in rep.to_markdown()


def test_search_dsr_is_the_minimum(with_flat):
    _, rep = with_flat
    for ev in (rep.base, rep.x2):
        d = ev["dsr"]
        assert d["dsr"] == d["dsr_min"] == min(d["dsr_a"], d["dsr_b"])


def test_bars_must_cover_the_oos_window():
    with pytest.raises(ValueError, match="before the end of the out-of-sample window"):
        report.build_search_report(gbm_bars(4).loc[:"2021-06-30"], [Variant("a", rule=sma20),
                                   Variant("b", rule=sma40)], FOLDS3, train_start=TRAIN_START, seeds=[1],
                                   n_trials_after=2, counter_is_floor=True, n_reps=2)


# --- R2 M3: the in-sample cut of the backtest ----------------------------------------------------

M3_FOLDS = [("2020-01-01", "2021-01-01"), ("2021-01-01", "2021-07-01")]     # fold k = 2 starts 2021-01-01


def _spy_in_sample(monkeypatch):
    """Record, per rule name, the last bar date each in-sample ``backtest.run`` of ``run_search`` passes
    to the rule."""
    seen = {}
    real_run = backtest.run

    def run(bars, rule, start, end, **kw):
        def spy(h):
            seen.setdefault(getattr(rule, "tag", "?"), []).append(h.index[-1])
            return rule(h)
        return real_run(bars, spy, start, end, **kw)
    monkeypatch.setattr(search.backtest, "run", run)
    return seen


def tagged(rule, tag):
    rule.tag = tag
    return rule


def _refit_always_long(tag):
    """Refitted variant: fits a scaler on the training bars (recorded) and is always long, so any bar
    read after the cut changes its in-sample Sharpe."""
    params = []

    def make_rule(train):
        params.append(search.fit_standardizer(ret20(train).dropna()))
        return tagged(always(1), tag)
    return make_rule, params


def test_fixed_rules_in_sample_cut(monkeypatch):
    seen = _spy_in_sample(monkeypatch)
    folds, end = search.check_folds(M3_FOLDS)

    def run_once(bars):
        seen.clear()
        variants = [Variant("long", rule=tagged(always(1), "long")), Variant("SMA(20)", rule=tagged(sma20, "sma"))]
        sr = search.run_search(bars, variants, folds, end, train_start=TRAIN_START, check_causal=False)
        return sr, {k: list(v) for k, v in seen.items()}
    bars = gbm_bars(5)
    sr, reads = run_once(bars)
    # HAND: fold from 2021-01-01, fixed rule -> the in-sample backtest reads bars up to 2020-12-30
    assert reads["long"][1] == ts("2020-12-30") and reads["sma"][1] == ts("2020-12-30")
    future = bars.copy()
    future.loc[future.index >= ts("2020-12-31"), ["open", "high", "low", "close"]] *= 10
    sr2, _ = run_once(future)
    np.testing.assert_array_equal(sr2.in_sample_sharpes[1], sr.in_sample_sharpes[1])
    assert sr2.chosen[1] == sr.chosen[1]


def test_refitted_rules_in_sample_cut(monkeypatch):
    seen = _spy_in_sample(monkeypatch)
    folds, end = search.check_folds(M3_FOLDS)

    def run_once(bars):
        seen.clear()
        (mr1, p1), (mr2, p2) = _refit_always_long("r1"), _refit_always_long("r2")
        variants = [Variant("r1", make_rule=mr1), Variant("r2", make_rule=mr2)]
        sr = search.run_search(bars, variants, folds, end, train_start=TRAIN_START, purge_days=21,
                               label_horizon_days=20, check_causal=False)
        return sr, {k: list(v) for k, v in seen.items()}, p1
    bars = gbm_bars(5)
    sr, reads, params = run_once(bars)
    # HAND: fold from 2021-01-01, purge 21 days -> the in-sample backtest reads bars up to 2020-12-10
    assert reads["r1"][1] == ts("2020-12-10") and reads["r2"][1] == ts("2020-12-10")
    future = bars.copy()
    future.loc[future.index >= ts("2020-12-11"), ["open", "high", "low", "close"]] *= 10
    sr2, _, params2 = run_once(future)
    np.testing.assert_array_equal(sr2.in_sample_sharpes[1], sr.in_sample_sharpes[1])
    assert sr2.chosen[1] == sr.chosen[1]
    pd.testing.assert_series_equal(params2[1]["mean"], params[1]["mean"], check_exact=True)


# --- T9. end to end with a refitted variant ---------------------------------------------------

def test_search_report_with_refit_runs():
    make_rule, _ = spy_make_rule()
    variants = [Variant("refit z20", make_rule=make_rule), Variant("SMA(20)", rule=sma20)]
    rep = report.build_search_report(gbm_bars(9), variants, FOLDS3, train_start=TRAIN_START, seeds=[1],
                                     n_trials_after=2, counter_is_floor=False, label_horizon_days=20, n_reps=2)
    s = rep.search
    assert len(s["main"]["fold_table"]) == 3 and len(s["rolling"]["fold_table"]) == 3
    assert np.isfinite(s["rolling"]["optimism"]) and np.isfinite(s["main"]["optimism"])
    assert rep.base["dsr"]["text"].startswith("DSR = ")


# --- T10. input errors ------------------------------------------------------------------------

def _build(variants=None, folds=FOLDS3, **kw):
    variants = variants if variants is not None else [Variant("a", rule=sma20), Variant("b", rule=always(1))]
    return report.build_search_report(gbm_bars(2), variants, folds, train_start=TRAIN_START, seeds=[1],
                                      n_trials_after=5, counter_is_floor=True, n_reps=2, **kw)


@pytest.mark.parametrize("folds, msg", [
    ([("2019-01-01", "2020-01-01"), ("2020-02-01", "2021-01-01")], "contiguous"),   # not contiguous
    ([("2025-01-01", "2026-01-01")], "DEV_END"),                                    # passes DEV_END
])
def test_bad_folds(folds, msg):
    with pytest.raises(ValueError, match=msg):
        _build(folds=folds)


def test_bad_variants():
    with pytest.raises(ValueError, match="at least 2"):
        _build(variants=[Variant("a", rule=sma20)])                          # one variant
    with pytest.raises(ValueError, match="unique"):
        _build(variants=[Variant("a", rule=sma20), Variant("a", rule=always(1))])
    with pytest.raises(ValueError, match="exactly one"):
        Variant("both", rule=sma20, make_rule=lambda b: sma20)
    with pytest.raises(ValueError, match="exactly one"):
        Variant("neither")
    with pytest.raises(ValueError, match="label_horizon_days"):              # refit without label horizon
        _build(variants=[Variant("r", make_rule=lambda b: sma20), Variant("s", rule=sma20)])


# --- T13. causal scaling ----------------------------------------------------------------------

def test_fit_standardizer_hand():                                             # HAND
    p = search.fit_standardizer(pd.DataFrame({"x": [1.0, 2.0, 3.0, 4.0]}))
    assert p["mean"]["x"] == pytest.approx(2.5, abs=FRAC)
    assert p["std"]["x"] == pytest.approx(1.2909944487358056, abs=FRAC)
    z = search.apply_standardizer(pd.DataFrame({"x": [2.5]}), p)
    assert z["x"].iloc[0] == pytest.approx(0.0, abs=FRAC)
    with pytest.raises(ValueError):
        search.fit_standardizer(pd.DataFrame({"x": [3.0, 3.0, 3.0]}))
