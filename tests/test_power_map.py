"""Tests of src/power_map.py and scripts/run_power_map.py (Phase 7, M1; decisions MP1-MP20).

Toy markets only (MP16): other parameters (buy and hold Sharpe 0.4, volatility 30 %, rule Sharpe 0.6 or 3.0, 40 % of
the time in the market, or hand-made paths) and other root seeds (777, 4242, ...). No market of S0-S4 is drawn or
graded here. The exception of MP16: ``test_calibration_equations`` and ``test_calibration_long_series`` use the
reference inputs to check the calibration of MP2 / MP5 (the equations, and long series with another root seed:
Sharpe, volatility, time in the market and round trips only), never a DSR, a percentile or a label. No file in
data/ is read.

Values marked HAND were computed outside the repo.
"""

import importlib.util
import json
import subprocess
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import backtest, metrics, report
from src import power_map as pm
from src import verdict as vd

REPO = Path(__file__).resolve().parents[1]
TOY = pm.MarketSpec(bh_sharpe=0.4, vol=0.30)                       # MP16: other parameters
TOY_ROOT = 777                                                     # MP16: another root seed
SHORT = pm.MarketSpec(start="2021-01-01", end="2021-10-28", bh_sharpe=0.4, vol=0.30)   # 300 days
E2E = pm.MarketSpec(bh_sharpe=0.4, vol=0.30, history_days=25)      # build_report needs the SMA(20) warm-up
SHARPE_TOL, BALANCE_TOL = 1e-6, 1e-9                               # MP8


def _load_launcher():
    spec = importlib.util.spec_from_file_location("run_power_map", REPO / "scripts" / "run_power_map.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


LAUNCHER = _load_launcher()


# --- helpers: engine numbers for the same random paths -----------------------------------------------

def engine_paths(bars, position, market, *, n_strategies, n_reps, seed, cost_scale):
    """Annual Sharpe (``report.random_sharpes``) and final balance (``backtest.run_positions`` on each path of
    ``report.random_exposures``) of the random strategies, shape (n_reps, n_strategies)."""
    s, e = market.start_ts, market.end_ts
    expo = backtest.run_positions(bars, {"spot": pm.target_from_position(bars, position, market)}, s, e
                                  ).bars["executed_position"]
    sr = report.random_sharpes(bars, expo, s, e, n_strategies=n_strategies, n_reps=n_reps, seed=seed,
                               cost_scale=cost_scale)
    bal = np.empty((n_reps, n_strategies))
    for i, j, path in report.random_exposures(expo, n_strategies=n_strategies, n_reps=n_reps, seed=seed):
        res = backtest.run_positions(bars, {"spot": pm.target_from_position(bars, path, market)}, s, e,
                                     cost_scale=cost_scale)
        bal[i, j] = res.daily["equity_usdt"].iloc[-1]
    return sr, bal


def compare(returns, position, market, *, n_strategies=4, n_reps=3, seed=11, cost_scale=1.0):
    """Max |Δ annual Sharpe| and max relative |Δ final balance| of the fast version against the engine, and the
    engine's balances."""
    bars = pm.make_bars(returns, market)
    price = bars.loc[market.start_ts:market.end_ts, "open"].to_numpy()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        sr, bal = engine_paths(bars, position, market, n_strategies=n_strategies, n_reps=n_reps, seed=seed,
                               cost_scale=cost_scale)
    fsr, fbal = pm.fast_random_sharpes(price, position, n_strategies=n_strategies, n_reps=n_reps, seed=seed,
                                       cost_scale=cost_scale)
    return float(np.abs(fsr - sr).max()), float(np.abs(fbal / bal - 1).max()), bal


def toy_returns(market, seed, drift=0.0005, vol=0.02, tails="t5"):
    rng = np.random.default_rng(seed)
    noise = rng.standard_t(5, market.n_days) / np.sqrt(5 / 3) if tails == "t5" else rng.standard_normal(market.n_days)
    return drift + vol * noise


def blocks(n, pattern):
    """A position repeating ``pattern`` (a list of 0/1) to length n."""
    return np.resize(np.asarray(pattern, dtype=float), n)


VARIED = [1] * 12 + [0] * 3 + [1] * 5 + [0] * 2 + [1] * 20 + [0] * 4   # spells of several lengths


# Cases of MP8 (name → returns, position, cost scale, balance range of the engine's finals)
def _cases():
    n = SHORT.n_days
    cases = {}
    r = toy_returns(SHORT, 1)
    cases["t5 tails, starts in, ends in"] = (r, np.r_[blocks(n - 5, [1] * 9 + [0] * 6), [1] * 5], 1.0, None)
    cases["normal tails, starts out, ends out"] = (toy_returns(SHORT, 2, tails="normal"),
                                                   np.r_[blocks(n - 3, [0] * 7 + [1] * 8), [0] * 3], 1.0, None)
    cases["starts in, ends out, costs x2"] = (toy_returns(SHORT, 3), np.r_[blocks(n - 4, [1, 1, 1, 0, 0]), [0] * 4],
                                              2.0, None)
    cases["starts out, ends in, costs x2"] = (toy_returns(SHORT, 4), np.r_[[0] * 5, blocks(n - 5, [1] * 6 + [0] * 4)],
                                              2.0, None)
    one = np.r_[blocks(n - 1, [1, 0, 0, 1, 0, 1, 1, 0]), [1.0]]
    one[-2] = 0.0                                                  # the last spell is 1 day long
    cases["1-day spells, the last one too"] = (toy_returns(SHORT, 5), one, 1.0, None)
    r99 = toy_returns(SHORT, 6)
    pos99 = blocks(n, [1] * 10 + [0] * 5 + [1] * 3 + [0] * 7)
    r99[3], r99[12] = pm.LOSS_FLOOR, pm.LOSS_FLOOR                  # a -99 % day in the market and one out of it
    cases["a -99 % day (in and out of the market)"] = (r99, pos99, 1.0, None)
    cases["balances below 1,000 USDT"] = (toy_returns(SHORT, 7, drift=-0.004), blocks(n, VARIED), 1.0,
                                          (0, 1_000))
    cases["balances 10,000 to 1,000,000 USDT"] = (toy_returns(SHORT, 8, drift=0.016, vol=0.01),
                                                  blocks(n, VARIED), 1.0, (10_000, 1_000_000))
    cases["balances above 1,000,000 USDT"] = (toy_returns(SHORT, 9, drift=0.04, vol=0.01),
                                              blocks(n, VARIED), 2.0, (1_000_000, np.inf))
    return cases


CASES = _cases()


# --- MP8: the fast version against the engine ------------------------------------------------------

@pytest.mark.parametrize("name", list(CASES))
def test_fast_matches_engine(name):
    r, pos, scale, rng_bal = CASES[name]
    starts_in, ends_in = "starts in" in name, "ends in" in name
    if "starts" in name:
        assert pos[0] == float(starts_in) and pos[-1] == float(ends_in)
    d_sr, d_bal, bal = compare(r, pos, SHORT, cost_scale=scale)
    assert d_sr <= SHARPE_TOL and d_bal <= BALANCE_TOL
    if rng_bal is not None:
        assert rng_bal[0] < bal.min() and bal.max() < rng_bal[1]


def test_fast_matches_engine_full_window_toy_market():
    """A toy market of the full window (2,160 days), drawn by ``draw_market``, at costs × 1 and × 2."""
    mk = pm.draw_market(pm.Scenario("toy", 9, 0.4, 0.6, "t5", (5,), skip=False), 0, market=TOY, root=TOY_ROOT)
    for scale in (1.0, 2.0):
        d_sr, d_bal, _ = compare(mk.returns, mk.position, TOY, n_strategies=3, n_reps=2, seed=5, cost_scale=scale)
        assert d_sr <= SHARPE_TOL and d_bal <= BALANCE_TOL


@pytest.mark.parametrize("scale", [1.0, 2.0])
def test_fast_matches_engine_long_high_volatility_large_balances(scale):
    """A toy series of the full window (2,160 days), annual volatility about 114 %, and final balances above
    1,000,000 USDT on every path, at costs × 1 and × 2."""
    r = toy_returns(TOY, 10, drift=0.012, vol=0.06)
    assert r.std() * np.sqrt(365) > 1.0
    d_sr, d_bal, bal = compare(r, blocks(TOY.n_days, VARIED), TOY, n_strategies=3, n_reps=2, seed=13,
                               cost_scale=scale)
    assert d_sr <= SHARPE_TOL and d_bal <= BALANCE_TOL and bal.min() > 1_000_000


def test_leftover_cash_is_what_the_reference_kernel_missed():
    """With balances between 10,000 and 1,000,000 USDT the spread term makes the cash left after a buy > 0; the
    corrected kernel stays at the engine's numbers (here below 1e-12), far inside the 1e-6 of MP8."""
    r, pos, scale, _ = CASES["balances 10,000 to 1,000,000 USDT"]
    d_sr, d_bal, _ = compare(r, pos, SHORT, cost_scale=scale)
    assert d_sr < 1e-12 and d_bal < 1e-12


def test_same_paths_as_random_exposures_and_group_size_changes_nothing():
    mk = pm.draw_market(pm.Scenario("toy", 9, 0.4, 0.6, "t5", (5,), skip=False), 1, market=TOY, root=TOY_ROOT)
    lengths, states = pm.spell_structure(mk.position)
    rng = np.random.default_rng(23)
    mine = pm.draw_lengths(lengths[states == 1].copy(), lengths[states == 0].copy(), states, 3 * 4, rng)
    theirs = list(report.random_exposures(mk.position, n_strategies=3, n_reps=4, seed=23))
    assert len(theirs) == 12
    for g, (i, j, path) in enumerate(theirs):
        assert g == i * 3 + j
        np.testing.assert_array_equal(np.repeat(states, mine[g]), path)
    price = mk.bars.loc[TOY.start_ts:TOY.end_ts, "open"].to_numpy()
    runs = [pm.fast_random_sharpes(price, mk.position, n_strategies=3, n_reps=4, seed=23, group=g)
            for g in (1, 5, 12, 3_000)]
    for sr, eq in runs[1:]:
        np.testing.assert_array_equal(sr, runs[0][0])
        np.testing.assert_array_equal(eq, runs[0][1])


def test_fast_refuses_bad_inputs():
    with pytest.raises(ValueError):
        pm.fast_random_sharpes(np.ones(5), np.ones(4), n_strategies=1, n_reps=1, seed=None)
    with pytest.raises(ValueError):
        pm.fast_accounts(np.ones(5), np.array([[2, 1]]), np.array([1.0, 0.0]))      # 3 days, not 4


# --- end to end against build_report + phase_label_inputs + phase_label ------------------------------

def _mid(sharpe):
    return pm.Scenario("mid", 53, 0.4, sharpe, "t5", (4,), skip=False)


# (scenario, market, market spec, expected label, property of the case written as an assert below)
E2E_CASES = [(pm.Scenario("edge", 50, 0.4, 3.0, "t5", (4,), skip=False), 0, E2E, "indications", None),
             (pm.Scenario("edge", 50, 0.4, 3.0, "t5", (4,), skip=False), 1, E2E, "indications", None),
             (pm.Scenario("none", 51, 0.4, None, "normal", (4,), skip=False), 0, E2E, "nothing", None),
             (pm.Scenario("few", 52, 0.4, 3.0, "t5", (4,), skip=False), 0,
              pm.MarketSpec(bh_sharpe=0.4, vol=0.30, history_days=25, round_trips=12), "not evaluable", None),
             (_mid(0.6), 0, E2E, "nothing", "percentile strictly between 0 and 100"),
             (_mid(0.6), 5, E2E, "nothing", "percentile strictly between 0 and 100"),
             (_mid(0.9), 0, E2E, "nothing", "percentile strictly between 0 and 100"),
             (_mid(0.6), 2, E2E, "nothing", "mixed"),
             (_mid(0.6), 4, E2E, "indications", None),
             (_mid(0.6), 16, E2E, "nothing", "buy and hold between the Sharpe x1 and x2"),
             (_mid(0.6), 10, E2E, "nothing", "buy and hold between the Sharpe x1 and x2")]


@pytest.mark.parametrize("case", range(len(E2E_CASES)))
def test_end_to_end_matches_build_report(case):
    sc, i, market, expected, prop = E2E_CASES[case]
    n, reps = sc.n_trials[0], 40
    mk = pm.draw_market(sc, i, market=market, root=TOY_ROOT)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rep = report.build_report(mk.bars, lambda b: mk.target.loc[b.index], market.start_ts, market.end_ts,
                                  seeds=[mk.strategy_seed], n_trials_after=n, counter_is_floor=True, n_reps=reps)
    inp = vd.phase_label_inputs(rep, mk.bars, n_final=n)
    old = {k: x for k, x in inp.items() if k not in ("sharpe", "sharpe_benchmark")}        # the closed study: rule of v1.3
    lab = vd.phase_label(run_status=vd.RUN, verdict=pm.placeholder_verdict(rep.n5, rep.base["mixed"]["mixed"]), rule="1.3",
                         **old)
    row = pm.grade_market(mk, n_trials=(n,), n_reps=reps, market=market)[0]
    if prop == "percentile strictly between 0 and 100":
        assert 0 < inp["pct_max_n"] < 100
    elif prop == "mixed":
        assert bool(rep.base["mixed"]["mixed"])
    elif prop == "buy and hold between the Sharpe x1 and x2":                # "mixed" must use the Sharpe x1
        assert (row["sharpe"] - row["sharpe_bh"]) * (inp["sharpe_costs_x2"] - row["sharpe_bh"]) < 0
    assert row["label"] == lab["label"] == expected
    assert row["accepted"] == (expected == "indications")
    assert row["pct"] == inp["pct_max_n"] and not row["near_tie"] and row["pct_fast"] == row["pct"]
    for mine, theirs in ((row["dsr_min"], inp["dsr_min"]), (row["sharpe_costs_x2"], inp["sharpe_costs_x2"]),
                         (row["sharpe_ex_best_year"], inp["sharpe_ex_best_year"]),
                         (row["sharpe"], rep.base["rows"]["strategy"]["sharpe"])):
        assert mine == pytest.approx(theirs, abs=1e-9)
    assert row["n5_met"] == inp["n5_met"] and row["mixed"] == rep.base["mixed"]["mixed"]


# --- MP10: the placeholder verdict -------------------------------------------------------------------

GOOD = dict(n_final=69, dsr_min=0.999, pct_max_n=100.0, sharpe_costs_x2=1.0, sharpe_ex_best_year=1.0)
N5_OK, N5_NO = report.min_sample_check(800, 40), report.min_sample_check(800, 10)


def test_placeholder_never_gives_pass():
    assert pm.label_of(n5=N5_OK, mixed=False, **GOOD)["label"] == "indications"
    confirmed = vd.verdict([vd.Criterion("x", True, 2.0, {}, no_sensitivities=True)], n5=N5_OK, mixed=False)
    assert vd.phase_label(run_status=vd.RUN, verdict=confirmed, n5_met=True, rule="1.3",
                          **GOOD)["label"] == "pass"                         # contrast
    assert pm.placeholder_verdict(N5_OK, False).outcome == "refuted"


def test_the_study_keeps_the_label_rule_of_v1_3():
    """BK15: the closed study has the six conditions it had, without the one of protocol 8.4.c."""
    checks = pm.label_of(n5=N5_OK, mixed=False, **GOOD)["checks"]["indications"]
    assert tuple(sorted(checks)) == tuple(sorted(pm.CONDITIONS)) and vd.ABOVE_BENCHMARK not in checks


@pytest.mark.parametrize("broken", [("dsr_min", 0.7999), ("pct_max_n", 89.9), ("sharpe_costs_x2", 0.0),
                                    ("sharpe_ex_best_year", 0.0), ("mixed", True)])
def test_each_condition_breaks_indications(broken):
    key, value = broken
    kw = {**GOOD, "mixed": False, key: value}
    assert pm.label_of(n5=N5_OK, **kw)["label"] == "nothing"


def test_n5_not_met_is_not_evaluable():
    assert pm.label_of(n5=N5_NO, mixed=False, **GOOD)["label"] == "not evaluable"


def test_thresholds_are_inclusive_as_in_d10():
    assert pm.label_of(n5=N5_OK, mixed=False, **{**GOOD, "dsr_min": 0.80, "pct_max_n": 90.0})["label"] == "indications"


# --- MP9, MP11, MP15 ---------------------------------------------------------------------------------

def test_near_tie():
    maxima = np.arange(100) / 100
    d = pm.percentile_decision(0.89 + 5e-7, maxima)                 # 90 maxima below; 0.89 is within 1e-6
    assert d["pct"] == 90.0 and d["near_tie"]
    far = pm.percentile_decision(0.895, maxima)
    assert far["pct"] == 90.0 and not far["near_tie"]


def test_near_tie_is_decided_by_the_engine_both_ways(monkeypatch):
    """MP9: a forced near tie calls ``report.random_sharpes`` (same seed, N, repetitions, costs × 1) and its
    percentile decides: the engine can turn "indications" into "nothing" and "nothing" into "indications"."""
    sc, i, market, *_ = E2E_CASES[0]
    mk = pm.draw_market(sc, i, market=market, root=TOY_ROOT)
    base = pm.grade_market(mk, n_trials=(4,), n_reps=40, market=market)[0]
    assert base["accepted"] and base["pct"] == base["pct_fast"] == 100.0 and not base["near_tie"]
    real_decision, real_engine = pm.percentile_decision, report.random_sharpes
    monkeypatch.setattr(pm, "percentile_decision", lambda s, m: {**real_decision(s, m), "near_tie": True})
    calls = []

    def spy(*a, **k):
        calls.append(k)
        return real_engine(*a, **k)
    monkeypatch.setattr(report, "random_sharpes", spy)
    row = pm.grade_market(mk, n_trials=(4,), n_reps=40, market=market)[0]
    assert len(calls) == 1 and calls[0]["seed"] == mk.strategy_seed and calls[0]["n_strategies"] == 4
    assert calls[0]["n_reps"] == 40 and calls[0].get("cost_scale", 1.0) == 1.0
    assert row["near_tie"] and row["pct"] == 100.0 and row["label"] == "indications" and row["accepted"]
    # the engine says no: its maxima beat the strategy
    monkeypatch.setattr(report, "random_sharpes", lambda *a, **k: np.full((40, 4), 1e9))
    row = pm.grade_market(mk, n_trials=(4,), n_reps=40, market=market)[0]
    assert row["pct_fast"] == 100.0 and row["pct"] == 0.0 and row["label"] == "nothing" and not row["accepted"]
    # the engine says yes: the fast maxima beat the strategy, the engine's do not
    monkeypatch.setattr(report, "random_sharpes", real_engine)
    monkeypatch.setattr(pm, "fast_random_sharpes",
                        lambda *a, **k: (np.full((40, 4), 1e9), np.full((40, 4), 1e9)))
    row = pm.grade_market(mk, n_trials=(4,), n_reps=40, market=market)[0]
    assert row["pct_fast"] == 0.0 and row["pct"] == 100.0 and row["label"] == "indications" and row["accepted"]


def test_maxima_come_from_the_strategy_seed_for_each_n(monkeypatch):
    """MP14: for N = 3, 4 and 6 the random strategies use the same integer seed ``strategy_seed``, that N, those
    repetitions and costs × 1; the fast percentile of each row is the one of those maxima."""
    sc, i = _mid(0.6), 0
    mk = pm.draw_market(sc, i, market=E2E, root=TOY_ROOT)
    real_fast, calls = pm.fast_random_sharpes, []

    def spy(*a, **k):
        calls.append(k)
        return real_fast(*a, **k)
    monkeypatch.setattr(pm, "fast_random_sharpes", spy)
    rows = pm.grade_market(mk, n_trials=(3, 4, 6), n_reps=30, market=E2E)
    assert [c["n_strategies"] for c in calls] == [3, 4, 6]
    for c in calls:
        assert c["seed"] == mk.strategy_seed and c["n_reps"] == 30 and c.get("cost_scale", 1.0) == 1.0
    price = mk.bars.loc[E2E.start_ts:E2E.end_ts, "open"].to_numpy()
    for row, n in zip(rows, (3, 4, 6)):
        assert row["n_trials"] == n and row["strategy_seed"] == mk.strategy_seed
        sims, _ = real_fast(price, mk.position, n_strategies=n, n_reps=30, seed=mk.strategy_seed)
        assert row["pct_fast"] == report.percentile_below(row["sharpe"], report.max_of_n(sims))
    assert any(0 < row["pct_fast"] < 100 for row in rows)                # the percentile is not at an end


@pytest.mark.parametrize("p", [0.25, 0.75])
def test_first_day_is_in_the_market_with_probability_p(p):
    """MP5: over 4,000 toy markets the share that start in the market is p (within 4 standard errors)."""
    cal = pm.calibrate(p, 0.6, TOY)
    first = np.array([pm.draw_position(pm.market_seeds(9, i, TOY_ROOT)[0], cal, TOY.n_days)[0] for i in range(4_000)])
    assert abs(first.mean() - p) < 4 * np.sqrt(p * (1 - p) / len(first))


def test_skipping_work_does_not_change_the_answer():
    seen = set()
    for sc in (pm.Scenario("edge", 50, 0.4, 3.0, "t5", (4, 6), skip=False),
               pm.Scenario("none", 51, 0.4, None, "normal", (4,), skip=False)):
        for i in range(3):
            mk = pm.draw_market(sc, i, market=E2E, root=TOY_ROOT)
            full = pm.grade_market(mk, n_trials=sc.n_trials, n_reps=30, market=E2E, skip=False)
            fast = pm.grade_market(mk, n_trials=sc.n_trials, n_reps=30, market=E2E, skip=True)
            for a, b in zip(full, fast):
                assert a["accepted"] == b["accepted"]
                seen.add(b["skipped"])
                if b["skipped"]:
                    assert a["label"] != "indications"
                else:
                    assert a["label"] == b["label"] and a["pct"] == b["pct"]
    assert seen == {True, False}                                    # both paths were exercised


def test_errors_and_nan_stop(monkeypatch):
    with pytest.raises(ValueError):
        pm.label_of(n5=N5_OK, mixed=False, **{**GOOD, "dsr_min": float("nan")})
    with pytest.raises(FloatingPointError):
        pm._finite("x", [1.0, np.nan])
    sc, i, market, *_ = E2E_CASES[0]
    mk = pm.draw_market(sc, i, market=market, root=TOY_ROOT)
    monkeypatch.setattr(report, "dsr_block", lambda *a, **k: {"dsr_min": float("nan")})
    with pytest.raises(FloatingPointError):
        pm.grade_market(mk, n_trials=(4,), n_reps=5, market=market)


# --- MP2, MP5, MP13: calibration ------------------------------------------------------------------

@pytest.mark.parametrize("p", [0.25, 0.4, 0.5, 0.75])
def test_calibration_equations(p):
    for market, sharpe in ((TOY, 0.6), (pm.MarketSpec(), 1.5)):
        c = pm.calibrate(p, sharpe, market)
        s, mu = market.vol / np.sqrt(365), market.bh_sharpe * market.vol / 365
        k = 2 * market.round_trips * market.cost / market.n_days
        assert abs(p * c.m1 + (1 - p) * c.m0 - mu) <= 1e-12
        assert abs(c.sigma ** 2 + p * (1 - p) * (c.m1 - c.m0) ** 2 - s ** 2) <= 1e-12
        assert abs((p * c.m1 - k) / np.sqrt(p * (c.sigma ** 2 + c.m1 ** 2) - (p * c.m1) ** 2) * np.sqrt(365)
                   - sharpe) <= 1e-12
        assert c.m1 > c.m0 and c.mean_in == pytest.approx(p * (market.n_days - 1) / (market.round_trips - p))


def test_calibration_no_edge():
    c = pm.calibrate(0.5, None, TOY)
    assert c.m1 == c.m0 == pytest.approx(0.4 * 0.3 / 365) and c.sigma == pytest.approx(0.3 / np.sqrt(365))
    with pytest.raises(ValueError):
        pm.calibrate(0.5, 1.5, pm.MarketSpec(round_trips=2_000))      # mean spell below 1 day


@pytest.mark.parametrize("p", [0.25, 0.5, 0.75])
def test_calibration_long_series(p):
    """Reference inputs (MP2), another root seed (31415), 300 markets of 2,160 days, no grading: the rule's net
    Sharpe (flat cost of 10 bps per side on each buy and sale, the forced exit included), buy and hold's Sharpe and
    volatility, the time in the market and the round trips, each within 4 standard errors."""
    market = pm.MarketSpec()
    cal = pm.calibrate(p, 1.5, market)
    sc = pm.Scenario("calibration", 0, p, 1.5, "t5", (69,), skip=False)
    rs, rule, inside, trips = [], [], [], []
    for i in range(300):
        rng, _ = pm.market_seeds(sc.index, i, root=31415)
        pos = pm.draw_position(rng, cal, market.n_days)
        r, _ = pm.draw_returns(rng, cal, pos, sc.tails)
        buys = np.flatnonzero(np.diff(np.r_[0.0, pos]) == 1)
        sells = np.flatnonzero(np.diff(pos) == -1) + 1
        cost = np.zeros(len(pos))
        cost[buys] += market.cost
        cost[sells] += market.cost
        if pos[-1] == 1:
            cost[-1] += market.cost
        rs.append(r)
        rule.append(pos * r - cost)
        inside.append(pos.mean())
        trips.append(len(buys))
    r, rule = np.concatenate(rs), np.concatenate(rule)
    se_rule = metrics.annualize_sharpe(metrics.sharpe_standard_error(rule), 365)
    se_bh = metrics.annualize_sharpe(metrics.sharpe_standard_error(r), 365)
    assert abs(metrics.sharpe(rule, 365) - 1.5) < 4 * se_rule
    assert abs(metrics.sharpe(r, 365) - 1.007) < 4 * se_bh
    vol = r.std(ddof=1) * np.sqrt(365)
    se_vol = 0.61 * np.sqrt((9 - 1) / (4 * len(r)))                 # t5: raw kurtosis 9
    assert abs(vol - 0.61) < 4 * se_vol
    inside, trips = np.asarray(inside), np.asarray(trips, dtype=float)
    assert abs(inside.mean() - p) < 4 * inside.std(ddof=1) / np.sqrt(len(inside))
    assert abs(trips.mean() - 60) < 4 * trips.std(ddof=1) / np.sqrt(len(trips))


# --- MP14: seeds --------------------------------------------------------------------------------------

def test_a_market_does_not_change_with_other_scenarios_or_markets():
    sc = pm.Scenario("toy", 3, 0.4, 0.6, "t5", (5,), skip=False)
    alone = pm.draw_market(sc, 7, market=TOY, root=TOY_ROOT)
    for other in range(5):                                          # other markets and another scenario first
        pm.draw_market(sc, other, market=TOY, root=TOY_ROOT)
        pm.draw_market(pm.Scenario("other", 4, 0.3, None, "normal", (5,), skip=True), other, market=TOY, root=TOY_ROOT)
    again = pm.draw_market(sc, 7, market=TOY, root=TOY_ROOT)
    np.testing.assert_array_equal(alone.returns, again.returns)
    np.testing.assert_array_equal(alone.position, again.position)
    assert alone.strategy_seed == again.strategy_seed
    assert pm.market_seeds(3, 7, TOY_ROOT)[1] != pm.market_seeds(3, 8, TOY_ROOT)[1]
    assert pm.market_seeds(3, 7, TOY_ROOT)[1] != pm.market_seeds(4, 7, TOY_ROOT)[1]


def test_market_is_valid_for_the_engine():
    mk = pm.draw_market(pm.Scenario("toy", 3, 0.4, 0.6, "t5", (5,), skip=False), 0, market=TOY, root=TOY_ROOT)
    assert len(mk.bars) == TOY.n_days + 2 and mk.bars.index[-1] == TOY.end_ts
    o = mk.bars["open"].to_numpy()
    np.testing.assert_allclose(o[2:] / o[1:-1] - 1, mk.returns, rtol=0, atol=1e-12)
    np.testing.assert_array_equal(mk.bars["close"].to_numpy()[:-1], o[1:])
    res = backtest.run_positions(mk.bars, {"spot": mk.target}, TOY.start_ts, TOY.end_ts)
    np.testing.assert_array_equal(res.bars["executed_position"].to_numpy(), mk.position)
    assert len(res.daily) == TOY.n_days == 2160


def test_loss_floor_is_counted():
    cal = pm.calibrate(0.5, 0.6, TOY)
    cal = pm.Calibration(**{**cal.__dict__, "sigma": 0.6})            # huge noise: some days below -99 %
    r, n = pm.draw_returns(np.random.default_rng(1), cal, np.ones(5_000), "t5")
    assert n > 0 and r.min() == pm.LOSS_FLOOR and int((r == pm.LOSS_FLOOR).sum()) == n


# --- MP18: Wilson and budget ----------------------------------------------------------------------

@pytest.mark.parametrize("k, n, lo, hi", [(1000, 2000, 0.47810795057881, 0.52189204942118),   # HAND
                                          (0, 10, 0.0, 0.27753280302605),                      # HAND
                                          (7, 50, 0.06950833389170, 0.26186193823689),         # HAND
                                          (380, 2000, 0.17340746542925, 0.20778110390383)])    # HAND
def test_wilson(k, n, lo, hi):
    p, a, b = pm.wilson(k, n)
    assert p == k / n and a == pytest.approx(lo, abs=1e-13) and b == pytest.approx(hi, abs=1e-13)


@pytest.mark.parametrize("p, lo, hi, want", [(0.6, 0.55, 0.65, 4), (0.6, 0.50, 0.70, 2), (0.5, 0.48, 0.52, 2),
                                             (0.3, 0.25, 0.35, 2), (0.3, 0.20, 0.40, 1), (0.25, 0.21, 0.5, 2),
                                             (0.19, 0.17, 0.21, 1), (0.1, 0.05, 0.15, 1), (0.45, 0.18, 0.55, 1)])
def test_budget(p, lo, hi, want):
    assert pm.budget(p, lo, hi) == want


def test_summarize_counts():
    spec = pm.RunSpec(TOY, (pm.Scenario("A", 0, 0.4, 0.6, "t5", (3,), skip=False),), 3, 5, TOY_ROOT, ("A", 3))
    base = {"scenario": "A", "n_trials": 3, "n5_met": True, "dsr_min": 0.9, "sharpe_costs_x2": 1.0, "mixed": False,
            "sharpe_ex_best_year": 1.0, "skipped": False, "n_floored": 0}
    rows = [{**base, "market": 0, "pct": 95.0, "near_tie": False, "label": "indications", "accepted": True},
            {**base, "market": 1, "pct": 95.0, "near_tie": True, "label": "nothing", "accepted": False},
            {**base, "market": 2, "pct": 50.0, "near_tie": False, "label": "nothing", "accepted": False, "n_floored": 2}]
    rows = [{**r, **pm.conditions(r)} for r in rows]
    s = pm.summarize(rows, spec)
    a = s["by_scenario"]["A N=3"]
    assert s["P"] == pytest.approx(1 / 3) and a["accepted"] == 1 and a["near_ties"] == 1 and a["floored_days"] == 2
    assert a["conditions"]["pct_max_N ≥ 90"] == {"pass": 2, "of": 3} and s["budget"] == 1
    assert s["limits"] == pm.LIMITS and "not BTC" in s["limits"]                       # MP19
    with pytest.raises(ValueError):
        pm.summarize(rows[:2], spec)                                                  # a market missing
    with pytest.raises(ValueError):
        pm.summarize([rows[0], rows[0], rows[2]], spec)                               # a market repeated
    with pytest.raises(ValueError):
        pm.summarize(rows + [rows[0]], spec)                                          # one too many
    with pytest.raises(ValueError):
        pm.summarize(rows + [{**rows[0], "scenario": "B"}], spec)                     # a group not in the spec
    with pytest.raises(ValueError):
        pm.summarize([{**r, "n_trials": 4} for r in rows], spec)                      # the N of the spec missing


def test_peak_memory_is_measured():
    mb = pm.peak_memory_mb()
    assert mb is None or 1 < mb < 1e6


def test_reference_specification():
    """The constants of MP1, MP12 and MP14 as written (checked, never run here)."""
    ref = pm.REFERENCE
    assert ref.market.n_days == 2160 and ref.n_markets == 2000 and ref.n_reps == 1000 and ref.root_seed == 20261221
    assert [s.name for s in ref.scenarios] == ["S0", "S1", "S2", "S3", "S4"] and ref.reference == ("S0", 69)
    assert ref.scenarios[0].n_trials == (69, 65, 80) and not ref.scenarios[0].skip
    assert all(s.skip and s.n_trials == (69,) for s in ref.scenarios[1:])
    assert [(s.p, s.sharpe, s.tails) for s in ref.scenarios] == [(0.5, 1.5, "t5"), (0.5, None, "t5"),
                                                                  (0.25, 1.5, "t5"), (0.75, 1.5, "t5"),
                                                                  (0.5, 1.5, "normal")]


# --- launcher (MP17), toy scenarios only ------------------------------------------------------------

TOY_RUN = pm.RunSpec(market=E2E, scenarios=(pm.Scenario("T0", 60, 0.4, 3.0, "t5", (3, 4), skip=False),
                                            pm.Scenario("T1", 61, 0.4, None, "normal", (3,), skip=True)),
                     n_markets=3, n_reps=15, root_seed=TOY_ROOT, reference=("T0", 3))
COMMIT = "a" * 40


def _read(out):
    return pd.read_csv(out / "markets.csv"), json.loads((out / "results.json").read_text(encoding="utf-8"))


def test_run_continues_after_a_cut_and_matches_one_and_several_processes(tmp_path):
    msgs = []
    full = LAUNCHER.run_map(tmp_path / "full", TOY_RUN, commit=COMMIT, workers=1, progress=msgs.append)
    assert full == tmp_path / "full" / "results.json"
    assert all(m.startswith("markets done: ") for m in msgs)
    cut = tmp_path / "cut"
    assert LAUNCHER.run_map(cut, TOY_RUN, commit=COMMIT, workers=1, progress=lambda m: None, stop_after=2) is None
    assert len(list((cut / "parts").rglob("*.json"))) == 2 and not (cut / "results.json").exists()
    LAUNCHER.run_map(cut, TOY_RUN, commit=COMMIT, workers=1, progress=lambda m: None)
    many = tmp_path / "many"
    LAUNCHER.run_map(many, TOY_RUN, commit=COMMIT, workers=2, progress=lambda m: None)
    a, ra = _read(tmp_path / "full")
    for other in (cut, many):
        b, rb = _read(other)
        pd.testing.assert_frame_equal(a, b)
        assert ra["summary"] == rb["summary"]
    assert len(a) == 3 * 2 + 3 and list(a["scenario"].unique()) == ["T0", "T1"]
    assert ra["commit"] == COMMIT and set(ra["versions"]) >= {"python", "numpy", "pandas"}
    assert ra["environment"] == LAUNCHER.environment(LAUNCHER.versions())
    assert ra["finished_utc"] and ra["summary"]["reference"] == ["T0", 3] and ra["summary"]["limits"] == pm.LIMITS
    assert len(ra["launches_utc"]) == 1 and len(rb["launches_utc"]) == 1                # "many": one launch
    manifest = json.loads((cut / "run.json").read_text(encoding="utf-8"))
    assert len(manifest["launches_utc"]) == 2 and manifest["environment"] == ra["environment"]
    part = json.loads(next((cut / "parts").rglob("*.json")).read_text(encoding="utf-8"))
    assert part["environment"] == ra["environment"]


def test_run_refuses_another_commit_or_specification(tmp_path):
    out = tmp_path / "r"
    LAUNCHER.run_map(out, TOY_RUN, commit=COMMIT, workers=1, progress=lambda m: None, stop_after=1)
    with pytest.raises(LAUNCHER.RunRefused):
        LAUNCHER.run_map(out, TOY_RUN, commit="b" * 40, workers=1, progress=lambda m: None)
    other = pm.RunSpec(**{**TOY_RUN.__dict__, "n_reps": 16})
    with pytest.raises(LAUNCHER.RunRefused):
        LAUNCHER.run_map(out, other, commit=COMMIT, workers=1, progress=lambda m: None)
    part = next((out / "parts").rglob("*.json"))
    data = json.loads(part.read_text(encoding="utf-8"))
    part.write_text(json.dumps({**data, "commit": "c" * 40}), encoding="utf-8")
    with pytest.raises(LAUNCHER.RunRefused):
        LAUNCHER.run_map(out, TOY_RUN, commit=COMMIT, workers=1, progress=lambda m: None)


def _fake_requirements(tmp_path, numpy, pandas):
    path = tmp_path / "requirements.txt"
    path.write_text(f"pandas=={pandas}   # x\nnumpy=={numpy}      # y\npytest==1.0\n", encoding="utf-8")
    return path


def test_requirements_are_checked_before_anything(tmp_path, monkeypatch):
    real = LAUNCHER.versions()
    assert LAUNCHER.pinned_versions(_fake_requirements(tmp_path, "1.2.3", "4.5.6")) == {"numpy": "1.2.3",
                                                                                         "pandas": "4.5.6"}
    monkeypatch.setattr(LAUNCHER, "REQUIREMENTS", _fake_requirements(tmp_path, "0.0.0", real["pandas"]))
    out = tmp_path / "never"
    with pytest.raises(LAUNCHER.RunRefused):
        LAUNCHER.run_map(out, TOY_RUN, commit=COMMIT, workers=1, progress=lambda m: None)
    assert not out.exists()
    monkeypatch.setattr(LAUNCHER, "REQUIREMENTS", _fake_requirements(tmp_path, real["numpy"], "0.0.0"))
    with pytest.raises(LAUNCHER.RunRefused):
        LAUNCHER.check_requirements(real)


@pytest.mark.parametrize("changed", ["python", "numpy", "pandas"])
def test_run_refuses_to_continue_or_finish_with_another_environment(tmp_path, monkeypatch, changed):
    real = LAUNCHER.versions()
    cut, done = tmp_path / "cut", tmp_path / "done"
    LAUNCHER.run_map(cut, TOY_RUN, commit=COMMIT, workers=1, progress=lambda m: None, stop_after=1)
    LAUNCHER.run_map(done, TOY_RUN, commit=COMMIT, workers=1, progress=lambda m: None)
    other = {**real, changed: "0.0.0"}
    monkeypatch.setattr(LAUNCHER, "versions", lambda: other)
    monkeypatch.setattr(LAUNCHER, "REQUIREMENTS", _fake_requirements(tmp_path, other["numpy"], other["pandas"]))
    with pytest.raises(LAUNCHER.RunRefused):                                      # continue
        LAUNCHER.run_map(cut, TOY_RUN, commit=COMMIT, workers=1, progress=lambda m: None)
    with pytest.raises(LAUNCHER.RunRefused):                                      # finish
        LAUNCHER.finish(done, TOY_RUN, commit=COMMIT)
    monkeypatch.setattr(LAUNCHER, "versions", lambda: real)                       # a part of another environment
    part = done / "parts" / "T1" / "00001.json"
    part.write_text(json.dumps({**json.loads(part.read_text(encoding="utf-8")),
                                "environment": LAUNCHER.environment(other)}), encoding="utf-8")
    with pytest.raises(LAUNCHER.RunRefused):
        LAUNCHER.finish(done, TOY_RUN, commit=COMMIT)


def test_finish_refuses_a_part_missing_extra_repeated_or_renamed(tmp_path):
    out = tmp_path / "r"
    LAUNCHER.run_map(out, TOY_RUN, commit=COMMIT, workers=1, progress=lambda m: None)
    parts = out / "parts"
    original = {p: p.read_bytes() for p in parts.rglob("*.json")}

    def restore():
        for p in list(parts.rglob("*.json")):
            if p not in original:
                p.unlink()
        for p, b in original.items():
            p.write_bytes(b)
        LAUNCHER.finish(out, TOY_RUN, commit=COMMIT)                              # the folder is good again

    def refused():
        with pytest.raises(LAUNCHER.RunRefused):
            LAUNCHER.finish(out, TOY_RUN, commit=COMMIT)
        restore()

    (parts / "T0" / "00001.json").write_bytes(original[parts / "T0" / "00000.json"])   # copied with another name
    refused()
    (parts / "T1" / "00000.json").write_bytes(original[parts / "T0" / "00000.json"])   # into another scenario
    refused()
    (parts / "T0" / "00003.json").write_bytes(original[parts / "T0" / "00000.json"])   # repeated, an extra market
    refused()
    (parts / "T9").mkdir()
    (parts / "T9" / "00000.json").write_bytes(original[parts / "T0" / "00000.json"])   # a scenario not in the spec
    refused()
    (parts / "T9").rmdir()
    (parts / "T1" / "00002.json").unlink()                                             # missing
    refused()
    data = json.loads(original[parts / "T0" / "00002.json"])
    (parts / "T0" / "00002.json").write_text(json.dumps({**data, "rows": data["rows"][:1]}), encoding="utf-8")
    refused()                                                                          # an N missing
    (parts / "T0" / "00002.json").write_text(json.dumps({**data, "rows": data["rows"] + data["rows"][:1]}),
                                             encoding="utf-8")
    refused()                                                                          # an N repeated


def test_run_stops_on_an_error_and_writes_nothing_for_it(tmp_path, monkeypatch):
    calls = []

    def boom(task):
        calls.append(task)
        if len(calls) == 2:
            raise FloatingPointError("NaN (MP11)")
        return [{"scenario": task[1], "market": task[2]}]
    monkeypatch.setattr(pm, "grade_task", boom)
    out = tmp_path / "e"
    with pytest.raises(FloatingPointError):
        LAUNCHER.run_map(out, TOY_RUN, commit=COMMIT, workers=1, progress=lambda m: None)
    assert len(list((out / "parts").rglob("*.json"))) == 1 and not (out / "results.json").exists()


def test_check_repo_and_out_dir(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()

    def g(*a):
        return subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True).stdout
    g("init", "-q")
    g("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "x")
    head = g("rev-parse", "HEAD").strip()
    assert LAUNCHER.check_repo(repo, head) == head
    with pytest.raises(LAUNCHER.RunRefused):
        LAUNCHER.check_repo(repo, "0" * 40)
    with pytest.raises(LAUNCHER.RunRefused):
        LAUNCHER.check_repo(repo, head[:12])
    (repo / "new.txt").write_text("x", encoding="utf-8")
    with pytest.raises(LAUNCHER.RunRefused):
        LAUNCHER.check_repo(repo, head)
    with pytest.raises(LAUNCHER.RunRefused):
        LAUNCHER.check_out_dir(repo / "out", repo)
    assert LAUNCHER.check_out_dir(tmp_path / "elsewhere", repo) == (tmp_path / "elsewhere").resolve()
