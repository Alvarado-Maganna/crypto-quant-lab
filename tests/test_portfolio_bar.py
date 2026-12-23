"""Tests of ``src/portfolio_bar.py`` and ``scripts/run_portfolio_bar.py`` (Phase 8 M0a, P1-P12). Invented data only.

Every world here uses root seed 1 or hand-made returns, never the study's root seed.
"""

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

from src import metrics
from src import portfolio_bar as pb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_portfolio_bar as runner  # noqa: E402

D = pb.DAYS_PER_MONTH
TOY = 1


def toy_world(kind="S3", idx=0):
    rng = pb.world_rng(pb.WORLD_TYPES.index(kind), idx, TOY)
    return pb.draw_world(kind, rng), rng


# --- P1, P2, P10: the worlds --------------------------------------------------------------------------------

def test_world_shape_and_constants():
    r, _ = toy_world()
    assert r.shape == (238 * 21, 7)
    assert pb.T_GRADED == 226 and pb.WARMUP == 12
    assert np.allclose(pb.CHOL @ pb.CHOL.T, pb.CORR)
    assert pb.WORLD_TYPES == ("N1", "N2", "N3", "N4", "S1", "S2", "S3", "S4")
    assert pb.N_WORLDS == {"N1": 10_000, "N2": 10_000, "N3": 10_000, "N4": 10_000,
                           "S1": 4_000, "S2": 4_000, "S3": 4_000, "S4": 4_000}
    assert pb.REGIME_NORM == pytest.approx(math.sqrt(0.25 * 1.6 ** 2 + 0.75 * 0.7 ** 2))


def test_world_stream_is_its_own():
    a, _ = toy_world("N2", 3)
    b, _ = toy_world("N2", 3)
    c, _ = toy_world("N2", 4)
    d, _ = toy_world("N3", 3)
    assert np.array_equal(a, b) and not np.array_equal(a, c) and not np.array_equal(a, d)
    ss = np.random.SeedSequence([TOY, 1, 3])
    assert np.array_equal(pb.world_rng(1, 3, TOY).random(5), np.random.default_rng(ss).random(5))


def test_no_skill_worlds_have_constant_drift():
    """N1-N4: the monthly Sharpe of every asset is the same in every month (no timing skill by design)."""
    for kind in pb.NO_SKILL:
        sr = pb.monthly_sharpe(kind, np.random.default_rng(0))
        assert np.all(sr == pb.WORLDS[kind]["mean"])


def test_skill_worlds_take_two_values():
    sr = pb.monthly_sharpe("S2", np.random.default_rng(0))
    assert set(np.unique(sr)) <= {0.3 - 0.5, 0.3 + 0.5}
    flips = (np.diff(sr, axis=0) != 0).mean()
    assert 0.0 < flips < 2 / 18          # a redraw changes the sign half of the time: about 1/36


def test_moments_of_the_noise_match_p1():
    """Long sample of N1 (Sharpe 0): annual vols and correlations close to the assumed ones."""
    rng = np.random.default_rng(5)
    r = np.vstack([pb.draw_world("N1", rng) for _ in range(6)])
    vol = r.std(axis=0) * math.sqrt(252)
    assert np.allclose(vol, pb.VOLS, rtol=0.03)
    assert np.allclose(np.corrcoef(r.T), pb.CORR, atol=0.03)


def test_drift_matches_p1():
    """N3, noise switched off: daily drift = 0.6 x vol / 252."""
    rng = np.random.default_rng(1)
    sr = pb.monthly_sharpe("N3", rng)
    drift = np.repeat(sr * pb.VOLS / 252, D, axis=0)
    assert np.allclose(drift[0], 0.6 * pb.VOLS / 252)


def test_regimes_n4():
    m = pb.regime_multiplier("N4", np.random.default_rng(2), n_months=200_000)
    assert set(np.round(np.unique(m) * pb.REGIME_NORM, 12)) == {0.7, 1.6}
    assert (m > 1).mean() == pytest.approx(0.25, abs=0.01)                  # stationary share
    assert np.mean(m ** 2) == pytest.approx(1.0, abs=0.02)                  # variance kept on average
    assert np.all(pb.regime_multiplier("N2", np.random.default_rng(2)) == 1)


# --- P3: causality ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("m", [12, 13, 40, 120, 237])
def test_weights_do_not_use_the_month_they_apply_to(m):
    """Changing the returns from month m on (absolute month) leaves the weights of months <= m unchanged."""
    r, _ = toy_world("S3", 7)
    w, h = pb.rule_weights(r)
    r2 = r.copy()
    r2[m * D:] = np.random.default_rng(m).normal(0, 0.05, r2[m * D:].shape)
    w2, h2 = pb.rule_weights(r2)
    g = m - pb.WARMUP                      # graded index of month m
    assert np.array_equal(w[:g + 1], w2[:g + 1]) and np.array_equal(h[:g + 1], h2[:g + 1])
    if m < 237:
        assert not np.array_equal(w[g + 1:], w2[g + 1:])        # the change is seen from month m + 1 on


# --- P3, P4: a small case by hand ---------------------------------------------------------------------------

def hand_returns():
    """15 months (12 warm-up, 3 graded). Asset 0 alternates +6 % and -5 %; asset 1 is -0.1 % every day; the
    others are 0. From month 12 on asset 1 is +2 % every day."""
    n = 15 * D
    r = np.zeros((n, 7))
    r[:, 0] = np.where(np.arange(n) % 2 == 0, 0.06, -0.05)
    r[:, 1] = -0.001
    r[12 * D:, 1] = 0.02
    return r


def test_hand_case_weights_costs_cash():
    r = hand_returns()
    w, h = pb.rule_weights(r)
    # month 12 (graded 0): asset 0 held (log sum > 0), asset 1 not (negative), others not (sum is exactly 0)
    assert h[0].tolist() == [True] + [False] * 6
    window = r[9 * D:12 * D, 0] / 7
    vol0 = np.std(window) * math.sqrt(252)
    f0 = min(1, 0.10 / vol0)
    assert f0 < 1
    assert w[0] == pytest.approx([f0 / 7] + [0] * 6)
    # month 13: asset 1 had 21 days at +2 % plus 231 at -0.1 % -> held; window has asset 1 at +2 % in month 12
    assert h[1].tolist() == [True, True] + [False] * 5
    window1 = r[10 * D:13 * D, :2].sum(axis=1) / 7
    f1 = min(1, 0.10 / (np.std(window1) * math.sqrt(252)))
    assert w[1] == pytest.approx([f1 / 7, f1 / 7] + [0] * 5)
    # costs: first purchase included, then every absolute change
    c = pb.monthly_costs(w)
    assert c[0] == pytest.approx(0.0029 * f0 / 7)
    assert c[1] == pytest.approx(0.0029 * (abs(f1 - f0) / 7 + f1 / 7))
    # cash: 1 - sum of weights, earning 0; the cost is paid on the month's first day only
    graded = r[12 * D:]
    d = pb.daily_returns(w, graded, c)
    assert d[0] == pytest.approx(w[0, 0] * graded[0, 0] - c[0])
    assert d[1] == pytest.approx(w[0, 0] * graded[1, 0])
    assert d[D] == pytest.approx(w[1] @ graded[D] - c[1])
    assert 1 - w[0].sum() == pytest.approx(1 - f0 / 7)


def test_vol_cap_factor_is_one_when_vol_is_zero():
    r = np.zeros((15 * D, 7))
    r[:, 2] = 0.001                        # constant: held, past vol of the base weights is 0
    w, _ = pb.rule_weights(r)
    assert w[0] == pytest.approx([0, 0, 1 / 7, 0, 0, 0, 0])


def test_cap_never_raises_a_weight_nor_exceeds_one():
    for kind, i in [("N1", 0), ("N3", 1), ("N4", 2), ("S4", 3)]:
        r, _ = toy_world(kind, i)
        w, h = pb.rule_weights(r)
        assert np.all(w <= h / 7 + 1e-15) and np.all(w >= 0)
        assert np.all(w.sum(axis=1) <= 1 + 1e-12)
        assert np.all(w[~h] == 0)


def test_basket_and_costs():
    wb = pb.basket_weights()
    c = pb.monthly_costs(wb)
    assert c[0] == pytest.approx(0.0029) and np.all(c[1:] == 0)
    assert np.all(pb.monthly_costs(wb, 2 * pb.COST_RATE)[:1] == pytest.approx(0.0058))


def test_cash_mix_keeps_the_sharpe():
    """P5: the basket mixed with cash in a constant share, without costs, has the same excess Sharpe."""
    r, _ = toy_world("N2", 1)
    g = r[12 * D:]
    base = pb.daily_returns(pb.basket_weights(), g, np.zeros(226))
    for share in (0.2, 0.55, 0.9):
        mixed = pb.daily_returns(share * pb.basket_weights(), g, np.zeros(226))
        assert metrics.sharpe(mixed, 252) == pytest.approx(metrics.sharpe(base, 252), rel=1e-12)


# --- P6 ------------------------------------------------------------------------------------------------------

def test_switch_months_counts_once_per_month_and_ignores_the_cap():
    held = np.zeros((6, 7), dtype=bool)
    held[0, 0] = True                        # month 0: enters from cash -> 1
    held[1, [0, 1, 2]] = True                # month 1: two enter -> 1
    held[2, [0, 1, 2]] = True                # month 2: nothing -> 0
    held[3, [1, 2, 3]] = True                # month 3: one leaves, one enters -> 1
    held[4, [1, 2, 3]] = True                # month 4: same set (a cap change would only change weights) -> 0
    held[5, :] = False                       # month 5: all leave -> 1
    assert pb.switch_months(held) == 4
    assert pb.switch_months(np.zeros((5, 7), dtype=bool)) == 0


def test_cap_change_alone_is_not_a_switch():
    """Same held set, different weights (the cap moved): P6 reads the held set, so it counts 0."""
    r, _ = toy_world("N2", 2)
    w, h = pb.rule_weights(r)
    same = np.repeat(h[:1], 5, axis=0)
    assert pb.switch_months(same) == (1 if same[0].any() else 0)
    res = pb.evaluate_returns(r, np.random.default_rng(0))
    assert res["switch_months"] == pb.switch_months(h)


# --- P7.3: circular shifts -----------------------------------------------------------------------------------

def test_shifts_are_exactly_those_of_p7():
    assert pb.SHIFTS == tuple(range(12, 214)) and len(pb.SHIFTS) == 202


def test_shifted_tables_keep_the_seven_columns_together():
    r, _ = toy_world("S3", 4)
    w, _ = pb.rule_weights(r)
    c = pb.monthly_costs(w)
    ws, cs = pb.shifted_tables(w, c)
    assert ws.shape == (202, 226, 7) and cs.shape == (202, 226)
    for i, s in enumerate(pb.SHIFTS):
        for m in (0, 1, 100, 225):
            assert np.array_equal(ws[i, (m + s) % 226], w[m])       # the whole row moves, the columns together
        assert cs[i, s % 226] == c[0]
        assert cs[i].sum() == pytest.approx(c.sum())                # the original's total cost


def test_month_sums_match_the_daily_series():
    r, _ = toy_world("N4", 5)
    g = r[12 * D:]
    w, _ = pb.rule_weights(r)
    c = pb.monthly_costs(w)
    sums = pb.MonthSums(g)
    ws, cs = pb.shifted_tables(w, c, shifts=(0, 12, 99, 213))
    s, q = sums.month_stats(ws, cs)
    for i in range(4):
        d = pb.daily_returns(ws[i], g, cs[i])
        assert pb.sharpe_from_sums(s[i].sum(), q[i].sum(), d.size) == pytest.approx(metrics.sharpe(d, 252),
                                                                                     rel=1e-9)


# --- P7, P8 ------------------------------------------------------------------------------------------------

def test_dsr_uses_the_repository_formulas():
    r, _ = toy_world("S4", 0)
    res = pb.evaluate_returns(r, np.random.default_rng(0))
    w, _ = pb.rule_weights(r)
    g = r[12 * D:]
    d = pb.daily_returns(w, g, pb.monthly_costs(w))
    m = metrics.moments(d)
    se = metrics.sharpe_standard_error(d, "psr")
    want = metrics.deflated_sharpe(metrics.sharpe(d), m["n"], m["skewness"], m["raw kurtosis"], 13, se ** 2)
    assert res["dsr"] == pytest.approx(want, rel=1e-12)
    assert res["sharpe_s"] == pytest.approx(metrics.sharpe(d, 252), rel=1e-12)


def test_costs_x2_doubles_the_cost():
    r, _ = toy_world("S2", 1)
    w, _ = pb.rule_weights(r)
    g = r[12 * D:]
    c = pb.monthly_costs(w)
    res = pb.evaluate_returns(r, np.random.default_rng(0))
    assert res["sharpe_s_x2"] == pytest.approx(metrics.sharpe(pb.daily_returns(w, g, 2 * c), 252), rel=1e-12)
    assert res["sharpe_s_x2"] < res["sharpe_s"]


def test_mean_ex_best_year():
    d = np.zeros(226 * D)
    d[:18 * 252] = 0.001
    d[5 * 252:6 * 252] = 0.01                       # block 5 is the best
    d[18 * 252:] = -1.0                             # the last 10 months are left out of this check
    assert pb.mean_ex_best_year(d) == pytest.approx(0.001)


def test_bootstrap_same_months_and_ties():
    r, _ = toy_world("N2", 6)
    g = r[12 * D:]
    sums = pb.MonthSums(g)
    wb, cb = pb.basket_weights(), pb.monthly_costs(pb.basket_weights())
    assert pb.bootstrap_share(sums, wb, cb, wb, cb, np.random.default_rng(0)) == 0.0   # identical: never > 0
    w = 0.5 * wb                                     # no cost against a basket paying 1 % every month: always > 0
    heavy = np.full(226, 0.01)
    assert pb.bootstrap_share(sums, w, np.zeros(226), wb, heavy, np.random.default_rng(0)) == 1.0


def test_bootstrap_draws_months_with_resample_indices():
    r, _ = toy_world("N2", 6)
    sums = pb.MonthSums(r[12 * D:])
    wb = pb.basket_weights()
    w = np.zeros_like(wb)
    w[:, 0] = 0.1
    a = pb.bootstrap_share(sums, w, np.zeros(226), wb, np.zeros(226), np.random.default_rng(3), n_boot=20)
    rng = np.random.default_rng(3)
    idx = np.stack([metrics.resample_indices(226, 3, rng) for _ in range(20)])
    s1, q1 = sums.month_stats(w, np.zeros(226))
    s2, q2 = sums.month_stats(wb, np.zeros(226))
    n = 226 * D
    diff = pb.sharpe_from_sums(s1[idx].sum(1), q1[idx].sum(1), n) - pb.sharpe_from_sums(s2[idx].sum(1),
                                                                                         q2[idx].sum(1), n)
    assert a == pytest.approx(np.mean(diff > 0))


def test_labels_follow_the_conditions():
    for kind, i in [("S3", 0), ("S4", 1), ("N1", 0)]:
        res = pb.evaluate_world(kind, i, TOY)
        common = all(res[f"cond_{c}"] for c in pb.CONDITIONS)
        assert res["label_none"] == common
        assert res["label_a"] == (common and res["sharpe_s"] > res["sharpe_b"])
        assert res["label_b"] == (common and res["boot_share"] >= 0.80)
        assert res["label_not_mixed"] == (common and not res["mixed"])
        assert res["cond_percentile"] == (res["percentile"] >= 90)


def test_never_invested_fails_every_condition():
    r = np.full((238 * D, 7), -0.001)
    res = pb.evaluate_returns(r, np.random.default_rng(0))
    assert math.isnan(res["sharpe_s"]) and not any(res[f"label_{f}"] for f in ("a", "b", "none", "not_mixed"))
    assert res["time_in_market"] == 0


# --- P9 ------------------------------------------------------------------------------------------------------

def table(a_n, b_n, a_s3, b_s3):
    return {"a": {**dict.fromkeys(pb.NO_SKILL, a_n), "S3": a_s3}, "b": {**dict.fromkeys(pb.NO_SKILL, b_n), "S3": b_s3}}


def test_p9_a_wins():
    out = pb.choose_form(table(0.03, 0.02, 0.40, 0.30))
    assert out["qualify"] == ["a", "b"] and out["chosen"] == "a"


def test_p9_b_wins():
    assert pb.choose_form(table(0.03, 0.02, 0.30, 0.40))["chosen"] == "b"
    assert pb.choose_form(table(0.06, 0.02, 0.90, 0.10))["chosen"] == "b"          # only (b) qualifies


def test_p9_tie_goes_to_b():
    out = pb.choose_form(table(0.03, 0.02, 0.405, 0.400))
    assert out["chosen"] == "b" and "less than 1 percentage point" in out["reason"]
    assert pb.choose_form(table(0.03, 0.02, 0.411, 0.400))["chosen"] == "a"


def test_p9_none_qualifies_and_one_world_is_enough_to_fail():
    out = pb.choose_form(table(0.051, 0.06, 0.9, 0.9))
    assert out["chosen"] is None and out["qualify"] == []
    t = table(0.01, 0.01, 0.5, 0.2)
    t["a"]["N4"] = 0.0501                            # fails in one of the four only
    assert pb.choose_form(t)["chosen"] == "b"
    assert pb.choose_form(table(0.05, 0.05, 0.5, 0.2))["chosen"] == "a"          # 5 % exactly qualifies


# --- P11 -----------------------------------------------------------------------------------------------------

def test_alarm_drawdown_by_hand():
    z = np.zeros((3, 10))
    z[1, 3] = -40.0                                  # one large fall
    z[2, 0] = 5.0
    z[2, 1] = -5.0
    hit = pb.touches_drawdown(z, vol=0.2, sr=0.0, limit=0.30)
    sd = 0.2 / math.sqrt(252)
    assert hit[0] == False                           # noqa: E712
    assert hit[1] == (1 - 40 * sd <= 0.70)
    assert hit[2] == ((1 + 5 * sd) * (1 - 5 * sd) / (1 + 5 * sd) - 1 <= -0.30)


def test_alarm_start_is_a_peak():
    z = np.full((1, 5), -60.0)                       # falls from day 1: the start (1) is the peak
    assert pb.touches_drawdown(z, vol=0.1, sr=0.0, limit=0.30)[0]


def test_alarm_same_noise_for_every_cell():
    a = pb.alarm_noise("t5", root=TOY, n_accounts=50, n_days=30)
    b = pb.alarm_noise("t5", root=TOY, n_accounts=50, n_days=30)
    assert np.array_equal(a, b) and not np.array_equal(a, pb.alarm_noise("normal", TOY, 50, 30))
    t = pb.alarm_table(root=TOY, n_accounts=200, n_days=252)
    assert set(t) == {"normal", "t5"} and len(t["normal"]) == 15


# --- runner --------------------------------------------------------------------------------------------------

def tiny_spec():
    return {"root": TOY, "n_worlds": {k: 5 for k in pb.WORLD_TYPES}, "block": 2, "alarm_accounts": 100}


def test_same_result_with_one_and_several_processes(tmp_path):
    runner.run_study(tiny_spec(), tmp_path / "one", workers=1, progress=lambda s: None)
    runner.run_study(tiny_spec(), tmp_path / "three", workers=3, progress=lambda s: None)
    one = (tmp_path / "one" / "results.json").read_bytes()
    three = (tmp_path / "three" / "results.json").read_bytes()
    assert one == three
    assert (tmp_path / "one" / "tables.md").read_bytes() == (tmp_path / "three" / "tables.md").read_bytes()
    doc = json.loads(one)
    assert doc["summary"]["per_world"]["N1"]["n_worlds"] == 5 and doc["summary"]["p9"] is not None


def test_runner_blocks_cover_every_world_once():
    spec = {"root": TOY, "n_worlds": {k: 7 for k in pb.WORLD_TYPES}, "block": 3, "alarm_accounts": 10}
    ts = runner.tasks(spec)
    for kind in pb.WORLD_TYPES:
        idx = [i for t in ts if t[0] == kind for i in range(t[1], t[2])]
        assert idx == list(range(7))


def test_runner_refuses(tmp_path):
    with pytest.raises(runner.RunRefused):
        runner.run_study(tiny_spec(), tmp_path / "x", workers=9)
    with pytest.raises(runner.RunRefused):
        runner.main(["--expected-head", "abc"])
    assert runner.full_spec()["root"] == 20261224 and runner.smoke_spec()["root"] == 1
    assert runner.smoke_spec()["n_worlds"] == {k: 50 for k in pb.WORLD_TYPES}
