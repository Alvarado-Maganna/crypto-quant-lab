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
    r, _ = pb.draw_world(kind, rng)
    return r, rng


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
    r = np.vstack([pb.draw_world("N1", rng)[0] for _ in range(6)])
    vol = r.std(axis=0) * math.sqrt(252)
    assert np.allclose(vol, pb.VOLS, rtol=0.03)
    assert np.allclose(np.corrcoef(r.T), pb.CORR, atol=0.03)


def test_drift_matches_p1(monkeypatch):
    """draw_world with the noise switched off returns the drift alone: Sharpe x vol / 252 per day, the same on
    every day of a month (N3: 0.6 x vol / 252 every day; S3: the month's +-0.7 around 0.3)."""
    monkeypatch.setattr(pb, "T_SCALE", 0.0)
    r, floored = pb.draw_world("N3", np.random.default_rng(1))
    assert floored == 0 and r.shape == (238 * D, 7)
    assert np.allclose(r, np.tile(0.6 * pb.VOLS / 252, (238 * D, 1)), rtol=1e-12, atol=0)
    r, _ = pb.draw_world("S3", np.random.default_rng(2))
    sr = pb.monthly_sharpe("S3", np.random.default_rng(2))       # the same first draws of the stream (O9)
    assert np.allclose(r, np.repeat(sr * pb.VOLS / 252, D, axis=0), rtol=1e-12, atol=0)
    assert set(np.unique(np.round(r / (pb.VOLS / 252), 12))) == {-0.4, 1.0}


def test_floor_at_minus_99_percent():
    """Addendum 1, A3: a return of -120 % becomes -99 %, is counted, and gives no NaN downstream."""
    r = np.zeros((238 * D, 7))
    r[:, 0] = 0.001
    r[5 * D + 3, 0] = -1.20                          # warm-up day: would make log1p NaN
    r[100 * D + 7, 2] = -1.20                        # graded day
    r[100 * D + 8, 2] = -0.99                        # exactly the floor: not changed, not counted
    f, n = pb.floor_returns(r)
    assert n == 2 and f[5 * D + 3, 0] == -0.99 and f[100 * D + 7, 2] == -0.99 and f[100 * D + 8, 2] == -0.99
    assert np.array_equal(np.delete(f.ravel(), [(5 * D + 3) * 7, (100 * D + 7) * 7 + 2]),
                          np.delete(r.ravel(), [(5 * D + 3) * 7, (100 * D + 7) * 7 + 2]))
    with np.errstate(invalid="ignore"):
        assert np.isnan(np.log1p(r)).any()
    assert not np.isnan(np.log1p(f)).any()
    res = pb.evaluate_returns(f, np.random.default_rng(0))
    for k in ("sharpe_s", "sharpe_b", "dsr", "percentile", "final_s", "final_b", "mdd_s", "mdd_b"):
        assert np.isfinite(res[k]), k


def test_draw_world_applies_the_floor_and_counts_it(monkeypatch):
    """A3 inside draw_world: with a huge noise many returns fall below -99 %; all are floored and counted.

    N3 has a drift that is not 0, so a floor applied before the drift is added is caught (second review, L1)."""
    assert pb.WORLDS["N3"]["mean"] > 0
    monkeypatch.setattr(pb, "T_SCALE", 50.0)
    r, n = pb.draw_world("N3", np.random.default_rng(4))
    monkeypatch.setattr(pb, "RETURN_FLOOR", -np.inf)
    raw, n0 = pb.draw_world("N3", np.random.default_rng(4))
    assert n0 == 0 and n == int((raw < -0.99).sum()) > 0
    assert r.min() == -0.99 and np.array_equal(r, np.maximum(raw, -0.99))
    monkeypatch.undo()                                    # back to the real noise and floor
    res = pb.evaluate_world("N1", 0, TOY)
    assert res["floored_asset_days"] == pb.draw_world("N1", pb.world_rng(0, 0, TOY))[1]


def test_floored_count_reaches_the_results_when_above_zero(monkeypatch):
    """A3: a count above 0 travels from draw_world through evaluate_world and run_block (second review, L2)."""
    monkeypatch.setattr(pb, "T_SCALE", 50.0)
    expected = pb.draw_world("S3", pb.world_rng(pb.WORLD_TYPES.index("S3"), 0, TOY))[1]
    assert expected > 0
    assert pb.evaluate_world("S3", 0, TOY)["floored_asset_days"] == expected
    assert pb.run_block("S3", [0], TOY)["floored_asset_days"].tolist() == [expected]


def test_order_of_the_draws_o9():
    """O9 pinned: signs (S) or regime path (N4), then the t(5) noise (days x assets), then the bootstrap."""
    for kind, idx in [("S3", 2), ("N4", 1), ("N2", 0)]:
        t = pb.WORLD_TYPES.index(kind)
        g = np.random.default_rng(np.random.SeedSequence([TOY, t, idx]))
        if kind == "S3":
            first, redraw, new = g.random(7), g.random((237, 7)), g.random((237, 7))
            sign = np.empty((238, 7))
            sign[0] = np.where(first < 0.5, 1.0, -1.0)
            for m in range(1, 238):
                sign[m] = np.where(redraw[m - 1] < 1 / 18, np.where(new[m - 1] < 0.5, 1.0, -1.0), sign[m - 1])
            sr, mult = 0.3 + 0.7 * sign, np.ones(238)
        else:
            sr = np.full((238, 7), 0.3)
            mult = np.ones(238)
            if kind == "N4":
                u = g.random(238)
                turb = np.empty(238, dtype=bool)
                turb[0] = u[0] < 1 / 4
                for m in range(1, 238):
                    turb[m] = (u[m] >= 1 / 6) if turb[m - 1] else (u[m] < 1 / 18)
                mult = np.where(turb, 1.6, 0.7) / pb.REGIME_NORM
        z = g.standard_t(5, size=(238 * D, 7)) * math.sqrt(3 / 5)
        want = (np.repeat(sr * pb.VOLS / 252, D, axis=0)
                + (z @ pb.CHOL.T) * np.repeat(mult, D)[:, None] * pb.VOLS / math.sqrt(252))
        want = np.maximum(want, -0.99)
        rng = pb.world_rng(t, idx, TOY)
        got, _ = pb.draw_world(kind, rng)
        assert np.allclose(got, want, rtol=1e-12, atol=1e-15)
        assert rng.random() == g.random()                       # the bootstrap starts where the returns end
        res = pb.evaluate_world(kind, idx, TOY)
        r2, rng2 = toy_world(kind, idx)
        assert res["boot_share"] == pb.evaluate_returns(r2, rng2)["boot_share"]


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
    """Same markets every month, weights that differ only because of the cap: 0 changes after the entry.

    Asset 0 is always held (+2 % a day plus a swing that changes size each month, so the cap factor moves);
    the others always lose. The only change P6 may count is the first month's entry from cash (O4)."""
    n = 238 * D
    r = np.full((n, 7), -0.001)
    swing = np.repeat(0.05 + 0.05 * (np.arange(238) % 5) / 4, D)          # 5 % to 10 % a day, by month
    r[:, 0] = 0.02 + swing * np.where(np.arange(n) % 2 == 0, 1.0, -1.0)
    w, h = pb.rule_weights(r)
    assert np.all(h[:, 0]) and not h[:, 1:].any()                         # the same markets every month
    assert np.any(np.diff(w[:, 0]) != 0) and np.all(w[:, 0] < 1 / 7)       # weights differ: the cap moved
    res = pb.evaluate_returns(r, np.random.default_rng(0))
    assert res["switch_months"] == 1                                       # the entry only; cap changes count 0
    assert pb.switch_months(h[1:]) - 1 == 0                                # without the entry: 0 changes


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

N_N, N_S3 = 10_000, 4_000


def table(a_n, b_n, a_s3, b_s3, n_n=N_N, n_s3=N_S3):
    """Whole counts of accepted worlds: a_n / b_n in each N world (of n_n), a_s3 / b_s3 in S3 (of n_s3)."""
    def c(k, n):
        return {"k": k, "n": n}
    return {"a": {**{w: c(a_n, n_n) for w in pb.NO_SKILL}, "S3": c(a_s3, n_s3)},
            "b": {**{w: c(b_n, n_n) for w in pb.NO_SKILL}, "S3": c(b_s3, n_s3)}}


def test_p9_a_wins():
    out = pb.choose_form(table(300, 200, 1600, 1200))
    assert out["qualify"] == ["a", "b"] and out["chosen"] == "a"
    assert out["false_pass"]["a"]["N1"] == 0.03 and out["s3_acceptance"]["a"] == 0.4


def test_p9_b_wins():
    assert pb.choose_form(table(300, 200, 1200, 1600))["chosen"] == "b"
    assert pb.choose_form(table(600, 200, 3600, 400))["chosen"] == "b"            # only (b) qualifies


def test_p9_tie_goes_to_b():
    out = pb.choose_form(table(300, 200, 1620, 1600))
    assert out["chosen"] == "b" and "less than 1 percentage point" in out["reason"]
    assert pb.choose_form(table(300, 200, 1644, 1600))["chosen"] == "a"


def test_p9_tie_in_whole_worlds():
    """A1: 43 against 3 worlds of 4,000 is a gap of exactly 1 point, not a tie; 42 against 3 is a tie."""
    out = pb.choose_form(table(0, 0, 43, 3))
    assert out["chosen"] == "a" and "accepts more worlds" in out["reason"]
    out = pb.choose_form(table(0, 0, 42, 3))
    assert out["chosen"] == "b" and "less than 1 percentage point" in out["reason"]


def test_p9_every_pair_with_a_gap_of_40_is_not_a_tie():
    """A1: every pair of S3 counts 40 worlds apart (of 4,000) goes to the form with more, never to the tie."""
    for k in range(0, N_S3 - 40 + 1):
        up = pb.choose_form(table(0, 0, k + 40, k))
        assert up["chosen"] == "a" and "accepts more worlds" in up["reason"], k
        down = pb.choose_form(table(0, 0, k, k + 40))
        assert down["chosen"] == "b" and "accepts more worlds" in down["reason"], k
        tie = pb.choose_form(table(0, 0, k + 39, k))
        assert tie["chosen"] == "b" and "less than 1 percentage point" in tie["reason"], k


def test_p9_five_percent_limit_in_whole_worlds():
    """A1: 500 of 10,000 qualifies, 501 does not."""
    assert pb.choose_form(table(500, 501, 100, 3000))["qualify"] == ["a"]
    assert pb.choose_form(table(501, 500, 3000, 100))["qualify"] == ["b"]
    assert pb.choose_form(table(500, 500, 100, 3000))["qualify"] == ["a", "b"]


def test_p9_none_qualifies_and_one_world_is_enough_to_fail():
    out = pb.choose_form(table(510, 600, 3600, 3600))
    assert out["chosen"] is None and out["qualify"] == []
    t = table(100, 100, 2000, 800)
    t["a"]["N4"] = {"k": 501, "n": N_N}             # fails in one of the four only
    assert pb.choose_form(t)["chosen"] == "b"
    assert pb.choose_form(table(500, 500, 2000, 800))["chosen"] == "a"          # 5 % exactly qualifies


def test_p9_refuses_shares_instead_of_counts():
    with pytest.raises((ValueError, TypeError)):
        pb.choose_form({f: {w: 0.01 for w in (*pb.NO_SKILL, "S3")} for f in pb.FORMS})
    with pytest.raises(ValueError):
        pb.choose_form(table(0, 0, 4.0, 3))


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


def test_alarm_seed_is_pinned():
    """P11: stream SeedSequence([root, 100, noise type]), type 0 normal and 1 t5, t5 scaled by sqrt(3/5)."""
    for t, noise in enumerate(("normal", "t5")):
        g = np.random.default_rng(np.random.SeedSequence([TOY, 100, t]))
        want = g.standard_normal((40, 25)) if noise == "normal" else g.standard_t(5, size=(40, 25)) * math.sqrt(0.6)
        assert np.array_equal(pb.alarm_noise(noise, root=TOY, n_accounts=40, n_days=25), want)
    assert pb.ALARM_SEED_TAG == 100 and pb.ALARM_NOISES == ("normal", "t5")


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


def test_strict_json_with_an_undefined_value(tmp_path):
    """The JSON is strict: NaN and infinities are written as null, and json.dumps(allow_nan=False) never fails."""
    obj = {"a": float("nan"), "b": np.float64("nan"), "c": [1.5, np.inf, -np.inf], "d": np.array([np.nan, 2.0]),
           "e": np.int64(3), "f": np.bool_(True), "g": "text"}
    runner.write_strict_json(tmp_path / "x.json", obj)
    raw = (tmp_path / "x.json").read_text(encoding="utf-8")
    assert "NaN" not in raw and "Infinity" not in raw
    back = json.loads(raw, parse_constant=lambda c: pytest.fail(f"non-strict constant {c}"))
    assert back == {"a": None, "b": None, "c": [1.5, None, None], "d": [None, 2.0], "e": 3, "f": True, "g": "text"}
    with pytest.raises(ValueError):
        json.dumps(float("nan"), allow_nan=False)


def test_results_json_is_strict_with_an_all_undefined_world(tmp_path, monkeypatch):
    """A world type whose strategy Sharpe is always undefined: its mean Sharpe is written as null."""
    real = pb.evaluate_world

    def never_invested(kind, i, root=pb.ROOT_SEED):
        res = real(kind, i, root)
        return res | {"sharpe_s": float("nan")} if kind == "N1" else res
    monkeypatch.setattr(pb, "evaluate_world", never_invested)
    runner.run_study(tiny_spec(), tmp_path / "o", workers=1, progress=lambda s: None)
    raw = (tmp_path / "o" / "results.json").read_text(encoding="utf-8")
    doc = json.loads(raw, parse_constant=lambda c: pytest.fail(f"non-strict constant {c}"))
    n1 = doc["summary"]["per_world"]["N1"]
    assert n1["mean_sharpe_strategy"] is None and n1["undefined_sharpe_strategy"] == 5


def test_smoke_deletes_its_outputs_and_prints_only_times(tmp_path, monkeypatch, capsys):
    made = tmp_path / "smoke_tmp"
    monkeypatch.setattr(runner.tempfile, "mkdtemp", lambda prefix="": (made.mkdir(), str(made))[1])
    monkeypatch.setattr(runner, "smoke_spec", tiny_spec)
    assert runner.main(["--smoke", "--workers", "1"]) == 0
    assert not made.exists()
    out = capsys.readouterr().out.strip().splitlines()
    assert len(out) == 2 and out[0].startswith("Smoke (root 1") and out[1].startswith("Estimated full run")
    assert all(" s" in line or " min" in line for line in out) and str(made) not in "".join(out)
    assert not any(w in "".join(out).lower() for w in ("share", "accept", "sharpe", "json", "%"))


def test_new_fields_o7_o11_a3():
    res = pb.evaluate_world("N4", 3, TOY)
    r, _ = toy_world("N4", 3)
    w, _ = pb.rule_weights(r)
    assert res["mean_total_weight"] == pytest.approx(w.sum(axis=1).mean(), rel=1e-12)
    assert res["mean_total_weight"] <= res["time_in_market"] + 1e-12
    assert res["undefined_shift_sharpes"] == 0 and res["floored_asset_days"] == 0
    never = pb.evaluate_returns(np.full((238 * D, 7), -0.001), np.random.default_rng(0))
    assert never["undefined_shift_sharpes"] == 202 and never["mean_total_weight"] == 0
    never["floored_asset_days"] = 0
    rows = {f: np.array([res[f], never[f]]) for f in pb.FIELDS}
    rows["floored_asset_days"] = np.array([3, 4])                 # A3: summed per world type
    v = pb.summarize({"N1": rows})["per_world"]["N1"]
    assert v["undefined_shift_sharpes"] == 202 and v["undefined_sharpe_strategy"] == 1
    assert v["floored_asset_days"] == 7
    assert v["mean_total_weight"] == pytest.approx(res["mean_total_weight"] / 2)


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
