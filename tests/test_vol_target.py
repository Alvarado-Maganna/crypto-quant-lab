"""Tests of src/vol_target.py (Phase 7, M4). Toy seed 4242; no result of a rule is asserted or printed."""

import math

import numpy as np
import pytest

from src import vol_target as vt

TOY = 4242


def ledger(price, weights, band, c):
    """The same account written slowly, one market and one order at a time."""
    cash, q, peak, dd, eqs, fees, orders, expo = 1000.0, 0.0, 1000.0, 0.0, [], 0.0, 0, []
    for t, p in enumerate(price):
        eq = cash + q * p
        new = None
        if t == len(price) - 1:
            new = 0.0
        elif t == 0 or abs(weights[t] - q * p / eq) >= band:
            new = weights[t] * eq / p
            if new > q and (new - q) * p * (1 + c) > cash:
                new = q + cash / (1 + c) / p
            orders += t > 0
        if new is not None:
            fee = c * abs(new - q) * p
            cash, q, fees = cash - (new - q) * p - fee, new, fees + fee / eq
        eq = cash + q * p
        if t < len(price) - 1:
            expo.append(q * p / eq)
        peak = max(peak, eq)
        dd = max(dd, 1 - eq / peak)
        eqs.append(eq)
    r = np.diff(eqs) / np.array(eqs[:-1])
    return {"final": eqs[-1], "max_dd": dd, "sharpe": r.mean() / r.std(ddof=1) * math.sqrt(365), "resizes": orders,
            "vol": r.std(ddof=1) * math.sqrt(365), "exposure": np.mean(expo),
            "annual_cost": fees / (len(r) / 365)}


@pytest.fixture(scope="module")
def toy():
    return {k: vt.draw_prices(k, range(4), root=TOY, n_days=400)[0] for k in vt.MARKETS}


@pytest.mark.parametrize("kind", vt.MARKETS)
@pytest.mark.parametrize("variant", vt.VARIANTS)
@pytest.mark.parametrize("scale", vt.COST_SCALES)
def test_account_equals_slow_ledger(toy, kind, variant, scale):
    target, window, band = vt.VARIANTS[variant]
    w, p = vt.target_weights(toy[kind], target, window), toy[kind][:, vt.WARM_UP:]
    got = vt.simulate(p, w, band, cost_scale=scale)
    for i in range(len(p)):
        for k, v in ledger(p[i], w[i], band, 0.001 * scale).items():
            assert got[k][i] == pytest.approx(v, rel=1e-9, abs=1e-9), k


def test_hand_example():
    # 100 -> 100 -> 80: half the account, then the cut to a quarter, by hand with cost 0.1 % per side
    p = np.array([[100.0, 100.0, 80.0]])
    out = vt.simulate(p, np.array([[0.5, 0.25, 0.25]]), 0.05)
    eq0 = 1000 - 0.5                          # buys 500, pays 0.50
    held = 0.25 * eq0                         # sells 500 - 249.875 = 250.125, pays 0.250125
    cash = 500 - 0.5 + 250.125 - 0.250125
    assert out["final"][0] == pytest.approx(cash + held * 0.8 * 0.999, abs=1e-9)
    assert out["resizes"][0] == 1


def test_buy_and_hold_closed_form(toy):
    p = toy["storms_flat"][:, vt.WARM_UP:]
    out = vt.simulate(p, np.ones_like(p), 2.0)
    assert out["final"] == pytest.approx(1000 / 1.001 * p[:, -1] / p[:, 0] * 0.999, rel=1e-12)
    assert (out["resizes"] == 0).all() and out["exposure"] == pytest.approx(1.0)


def test_full_weight_never_trades_against_its_own_fee(toy):
    p = toy["steady"][:, vt.WARM_UP:]
    assert (vt.simulate(p, np.ones_like(p), 0.001)["resizes"] == 0).all()


@pytest.mark.parametrize("scale", vt.COST_SCALES)
def test_never_above_1x_nor_short(toy, scale):
    for full in toy.values():
        w = vt.target_weights(full, 0.40, 30)
        size = vt.simulate(full[:, vt.WARM_UP:], w, 0.05, cost_scale=scale, record=True)["path"][1]
        assert size.min() >= 0 and size.max() <= 1 + 1e-12


def test_weights_by_hand_and_cap(toy):
    full = toy["storms_paid"]
    w = vt.target_weights(full, 0.40, 30)
    for t in (0, 1, 57, 400):
        seg = full[2, vt.WARM_UP + t - 30:vt.WARM_UP + t + 1]
        sigma = np.std(seg[1:] / seg[:-1] - 1, ddof=1) * math.sqrt(365)
        assert w[2, t] == pytest.approx(min(1, 0.40 / sigma), rel=1e-12)
    assert w.max() <= 1


@pytest.mark.parametrize("cut", (1, 100, 399))
def test_no_future_information(toy, cut):
    full = toy["storms_flat"]
    changed = full.copy()
    changed[:, vt.WARM_UP + cut + 1:] *= 3.0
    a, b = (vt.target_weights(x, 0.40, 30)[:, :cut + 1] for x in (full, changed))
    assert np.array_equal(a, b)
    # and the last known price does matter
    changed = full.copy()
    changed[:, vt.WARM_UP + cut] *= 1.2
    assert not np.array_equal(vt.target_weights(changed, 0.40, 30)[:, cut], a[:, cut])


def test_markets_share_noise_and_differ_as_declared():
    p = {k: vt.draw_prices(k, range(300), root=TOY, n_days=1000)[0] for k in vt.MARKETS}
    r = {k: v[:, 1:] / v[:, :-1] - 1 for k, v in p.items()}

    def memory(x):
        a = np.abs(x)
        return np.mean([np.corrcoef(s[1:], s[:-1])[0, 1] for s in a])
    assert abs(memory(r["steady"])) < 0.02
    assert memory(r["storms_flat"]) > 0.10 and memory(r["storms_paid"]) > 0.10
    for k in vt.MARKETS:
        assert math.sqrt((r[k] ** 2).mean() * 365) == pytest.approx(vt.VOL, rel=0.10)
        assert r[k].mean() == pytest.approx(vt.DAY_MEAN, rel=0.25)
    # storms_paid pays more on the days after big moves; storms_flat does not
    gap = r["storms_paid"] - r["storms_flat"]
    big = np.abs(r["storms_flat"][:, :-1]) > 0.06
    assert gap[:, 1:][big].mean() > 5 * abs(gap[:, 1:][~big].mean())


def test_derived_tail():
    k = 3 + 6 / (vt.T_DF - 4)
    persistence = vt.ALPHA + vt.BETA
    kurt = k * (1 - persistence ** 2) / (1 - persistence ** 2 - (k - 1) * vt.ALPHA ** 2)
    assert kurt - 3 == pytest.approx(15.5, abs=0.4)


def test_twin_holds_the_same_average_size():
    res = vt.run_block("storms_flat", range(4), root=TOY, n_days=400)
    for v in vt.VARIANTS:
        assert res[v, 1.0]["exposure"] == pytest.approx(res[v + "_twin", 1.0]["exposure"], abs=0.05)


def test_blocks_do_not_change_a_market():
    a, b = vt.draw_prices("storms_flat", [0, 7], root=TOY, n_days=50)[0], vt.draw_prices("storms_flat", [7], root=TOY, n_days=50)[0]
    assert np.array_equal(a[1], b[0])


def _summary(saved):
    return {f"{k}|main|x1": {"vs_twin": {"dd_saved": {"mean": m, "low": lo}}} for k, (m, lo) in saved.items()}


def test_reading_rule():
    ok = {"steady": (0.0, -0.01), "storms_flat": (0.03, 0.02), "storms_paid": (0.02, 0.01)}
    assert vt.reading(_summary(ok)) == {"dial_beats_twin": {"storms_flat": True, "storms_paid": True},
                                        "helps": True, "control_ok": True}
    assert not vt.reading(_summary(ok | {"storms_paid": (0.019, 0.01)}))["helps"]
    assert not vt.reading(_summary(ok | {"storms_flat": (0.03, -0.001)}))["helps"]
    assert not vt.reading(_summary(ok | {"steady": (-0.03, -0.04)}))["control_ok"]


def test_summary_signs():
    n = 5
    base = {k: np.full(n, 1.0) + np.arange(n) * 0.01 for k in ("sharpe", "vol", "exposure", "annual_cost")}
    base |= {"kill": np.zeros(n, bool), "resizes": np.zeros(n, int)}
    good = base | {"final": np.full(n, 900.0), "max_dd": np.full(n, 0.2)}
    bad = base | {"final": np.full(n, 1800.0), "max_dd": np.full(n, 0.5)}
    row = vt.summarize({"steady": {("buy_hold", 1.0): bad, ("main", 1.0): good, ("main_twin", 1.0): bad}})["steady|main|x1"]
    assert row["vs_twin"]["dd_saved"]["mean"] == pytest.approx(0.3)
    assert row["vs_twin"]["share_smaller_dd"] == 1 and row["vs_buy_hold"]["final_ratio_median"] == pytest.approx(0.5)


def test_bad_inputs():
    with pytest.raises(ValueError):
        vt.draw_prices("other", [0])
    with pytest.raises(ValueError):
        vt.simulate(np.ones((1, 3)), np.full((1, 3), 1.1), 0.05)
    with pytest.raises(ValueError):
        vt.target_weights(np.ones((1, 200)), 0.4, 91)
