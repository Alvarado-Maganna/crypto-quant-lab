"""Tests of the study of rules with shorts or debt (synthetic data only)."""

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

from src import short_bar as sb
from src import team_bar as tb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_power_map as rpm  # noqa: E402
import run_short_bar as rs  # noqa: E402


def cell(kind, **k):
    return {**dict(kind=kind, years=19, noise="fat", mean=0.3, signal="random", skill=False, core=True), **k}


def test_weights_by_hand():
    s = np.array([[[3.0, -1.0, 2.0, 0.5]]])
    assert np.allclose(sb.weights("neutral", s), [[[0.5, -0.5, 0.5, -0.5]]])
    assert np.allclose(sb.weights("trend", s), [[[0.25, -0.25, 0.25, 0.25]]])
    one = np.array([[[2.0], [-2.0]]])
    assert np.allclose(sb.weights("timing", one)[0, :, 0], [1, -1]) and np.allclose(sb.weights("tilt", one)[0, :, 0], [1.5, 0.5])


def test_twice_a_year_keeps_its_decision():
    s = np.random.default_rng(11).standard_normal((2, 20, 10))
    p = sb.weights("twice", s)
    assert np.allclose(p.sum(axis=2), 1) and set(np.unique(p)) == {0, 0.2}
    for m in range(20):
        assert np.array_equal(p[:, m], p[:, m // 6 * 6])
    top = np.argsort(s[0, 6])[5:]
    assert p[0, 8, top].min() == 0.2


def test_charges_by_hand():
    p = np.array([[[1.5, 0.0], [0.5, -0.5], [0.5, -0.5]]])
    fee, debt = 0.01 / 12, 0.015 / 12
    assert np.allclose(sb.charges(p), [[1.5 * 0.0034 + 0.5 * debt, 1.5 * 0.0034 + 0.5 * fee, 0.5 * fee]])


def test_worlds_have_the_mean_and_the_volatility_asked():
    for noise in sb.NOISES:
        r, _ = sb.draw(cell("trend", noise=noise, mean=0.6, years=30), np.random.default_rng(1), 4000)
        assert r.mean() / tb.VOL * math.sqrt(12) == pytest.approx(0.6, abs=0.06)
    r, _ = sb.draw(cell("neutral", years=30), np.random.default_rng(2), 3000)
    assert r.std() / tb.VOL == pytest.approx(1, abs=0.04)
    a = np.corrcoef(np.clip(r, -0.2, 0.2).reshape(-1, 10).T)
    assert a[np.triu_indices(10, 1)].mean() == pytest.approx(0.5, abs=0.04)


def test_the_price_signal_does_not_see_its_own_month(monkeypatch):
    c = cell("timing", signal="price")
    seen = []
    monkeypatch.setattr(sb, "weights", lambda kind, s: seen.append(s) or np.sign(s))
    r, _ = sb.draw(c, np.random.default_rng(3), 5)
    s = seen[0][:, sb.WARMUP:]
    for m in (12, 40, 224):
        assert np.allclose(s[:, m, 0], r[:, m - 12:m, 0].sum(axis=1))


def test_random_signals_have_no_skill_and_good_ones_have_about_040():
    for kind in sb.CORE:
        r, p = sb.draw(cell(kind, mean=0.0), np.random.default_rng(4), 3000)
        assert tb.sharpe((p * r).sum(axis=2)).mean() * math.sqrt(12) == pytest.approx(0, abs=0.03)
        r, p = sb.draw(cell(kind, signal="season", skill=True), np.random.default_rng(5), 3000)
        assert tb.sharpe((p * r).sum(axis=2) - sb.charges(p)).mean() * math.sqrt(12) == pytest.approx(0.45 if kind == "twice" else 0.40, abs=0.04)


def test_percentile_against_a_slow_count():
    r, p = sb.draw(cell("neutral"), np.random.default_rng(6), 2)
    r, p = r[:, :60], p[:, :60]
    c = sb.charges(p, 0.05)                                            # dear, so that a cost in the wrong month is seen
    own = tb.sharpe((p * r).sum(axis=2) - c)
    for w in range(2):
        below = []
        for h in range(12, 48):
            x = [sum(p[w, (m - h) % 60] * r[w, m]) - c[w, (m - h) % 60] for m in range(60)]
            below.append(np.mean(x) / np.std(x, ddof=1) < own[w])
        assert sb.percentile(r, p, c, own)[w] == pytest.approx(100 * np.mean(below))


def test_each_condition_against_a_slow_grade():
    for kind, want in (("timing", {"reference", "changes", "costs", "best"}), ("trend", {"costs", "best"})):
        alone = set()
        for seed, shift in ((7, 0.0), (8, 0.004), (9, 0.008)):
            r, p = sb.draw(cell(kind, signal="season", skill=True), np.random.default_rng(seed), 1200)
            r = r - shift
            if seed == 7 and kind == "timing":
                p[:600, 120:] = p[:600, 120:121]                       # few changes in half of the worlds
            g, c, free = sb.grade(kind, r, p), sb.charges(p), sb.charges(p, 0.0)
            for w in range(1200):
                net = (p[w] * r[w]).sum(axis=1) - c[w]
                b = r[w].mean(axis=1) - np.eye(1, len(net))[0] * 0.0034
                years = [net[i:i + 12] for i in range(0, 216, 12)]
                gone = max(range(18), key=lambda i: np.prod(1 + years[i]))
                before = np.vstack([np.zeros(p.shape[2]), p[w, :-1]])

                def s(x):
                    return x.mean() / x.std(ddof=1)
                ok = {"changes": (np.abs(p[w] - before) > 1e-12).any(axis=1).sum() >= 30, "reference": s(net) > (s(b) if kind == "timing" else 0),
                      "costs": s(net - (c[w] - free[w])) > 0, "best": sum(x.sum() for i, x in enumerate(years) if i != gone) > 0,
                      "alive": (net > -1).all()}
                assert g["base"][w] == all(ok.values())
                if sum(ok.values()) == 4:
                    alone |= {x for x in ok if not ok[x]}
        assert want <= alone, (kind, alone)


def test_an_account_that_loses_everything_fails():
    r = np.full((1, 225, 1), 0.02) + 0.01 * np.random.default_rng(10).standard_normal((1, 225, 1))
    p = np.where(np.arange(225) % 4 < 2, 1.5, 0.5)[None, :, None]
    assert sb.grade("tilt", r, p)["ruined"][0] == 0
    r += np.where(p > 1, 0.04, -0.05)
    p[0, 100, 0] = 1.5
    for month, ruined in ((-0.6, False), (-0.7, True)):                 # -90 % and -105 % of the account
        r[0, 100, 0] = month
        g = sb.grade("tilt", r, p)
        assert g["ruined"][0] == ruined and g["base"][0] != ruined and g["half"][0]


def test_reference_by_hand():
    r = np.array([[[0.02, 0.04], [0.00, 0.02]]])
    assert np.allclose(sb.reference("twice", r), [[0.03 - 0.0034, 0.01]]) and np.allclose(sb.reference("trend", r), 0)


def test_a_fall_of_half_is_counted_at_half():
    r = np.full((2, 225, 1), sb.SPREAD * 0.5 / 1.5)                    # pays the interest of the debt, no more
    r[0, 50, 0], r[1, 50, 0] = -0.34, -0.30                             # with 1.5x: -51 % and -45 %
    assert sb.grade("tilt", r, np.full((2, 225, 1), 1.5))["half"].tolist() == [True, False]


def test_margin_call_by_hand():
    # 2x: 200 held, 100 borrowed; after a fall of a third, 133.3 held and 33.3 yours, 25 %
    assert sb.margin_move(2) == pytest.approx(1 / 3) and sb.margin_move(3) == pytest.approx(1 / 9) and sb.margin_move(1) == math.inf
    # short 1x: 100 yours and 100 sold; after a rise of 60 %, 160 sold and 40 yours, 25 %. Short 2x: 200 sold, +20 %, 240 and 60
    assert sb.margin_move(-1) == pytest.approx(0.6) and sb.margin_move(-2) == pytest.approx(0.2)


def test_ladder_more_debt_more_pain():
    a = sb.ladder("fat", True, 1500, 1)
    assert [x["lever"] for x in a] == [1, 1.5, 2, 3, -1, -2]
    assert all(a[5][n] >= a[4][n] for n in ("half", "margin_call", "nothing_left"))
    assert all(x["median_without_fees"] > x["median_of_1000"] for x in a[1:]) and a[0]["median_without_fees"] == a[0]["median_of_1000"]
    a = a[:4]
    for name in ("half", "margin_call", "nothing_left"):
        assert all(x[name] <= y[name] for x, y in zip(a, a[1:]))
    assert a[0]["margin_call"] == 0 and a[3]["margin_call"] > 0.9
    # 1x by hand
    r, _ = sb.draw(cell("tilt", mean=0.40), np.random.default_rng(np.random.SeedSequence([1, 9001, 0])), 1000)
    two = np.maximum(1 + 2 * r[:, :, 0] - 0.015 / 12, 0)
    assert sb.ladder("fat", True, 1000, 1)[2]["median_of_1000"] == pytest.approx(1000 * np.median(np.prod(two, axis=1)))
    assert sb.ladder("fat", True, 1000, 1)[0]["median_of_1000"] == pytest.approx(1000 * np.median(np.prod(1 + r[:, :, 0], axis=1)))


def fake(count_false, count_good):
    rows = []
    for i, c in enumerate(sb.cells()):
        t = count_good if c["skill"] else count_false
        rows.append({**c, "index": i, "n_worlds": 10_000, "count": [[t[d]] * 3 for d in sb.DOORS], "count_free": [[t[d]] * 3 for d in sb.DOORS],
                     "count_markets": [[t[d]] * 3 for d in sb.DOORS], "sharpe": 0.4, "half": 0.1, "ruined": 0.0, "enough": 0.9})
    return rows


def test_choice():
    false = {d: 2000 for d in sb.DOORS} | {(0.50, 95.0): 500, (0.65, 95.0): 450, (0.80, 97.5): 100}
    good = {d: 9000 for d in sb.DOORS} | {(0.50, 95.0): 5000, (0.65, 95.0): 4000, (0.80, 97.5): 2000}
    assert sb.choose(fake(false, good)) == (0.50, 95.0)
    assert sb.choose(fake(false, good | {(0.65, 95.0): 4900})) == (0.65, 95.0)          # less than one point: the most demanding
    assert sb.choose(fake({d: 2000 for d in sb.DOORS}, good)) is None
    assert sb.choose(fake(false | {(0.50, 90.0): 1200}, good)) == (0.50, 95.0)          # 12 % is over the limit of 10 %
    assert sb.choose(fake(false | {(0.50, 90.0): 850}, good | {(0.50, 90.0): 5200})) == (0.50, 95.0)    # false passes are subtracted
    one = fake(false, good)
    one[[i for i, c in enumerate(sb.cells()) if c["kind"] == "neutral" and c["core"] and not c["skill"]][-1]]["count"][sb.DOORS.index((0.50, 95.0))] = [0, 0, 1500]
    assert sb.choose(one) == (0.65, 95.0)                                               # one kind and one N are enough to drop a door
    for sig in ("long", "fixed"):
        rows = fake(false, good)
        next(x for x in rows if x["signal"] == sig)["count"][sb.DOORS.index((0.50, 95.0))] = [1500] * 3
        assert sb.choose(rows) == (0.65, 95.0)


def test_run_cell_counts_and_does_not_mix_streams():
    i = next(i for i, c in enumerate(sb.cells()) if c["skill"] and c["kind"] == "trend")
    a = sb.run_cell(i, 400, 3, 200)
    total = np.zeros(3, dtype=int)
    for j in range(2):
        g = sb.grade("trend", *sb.draw(sb.cells()[i], np.random.default_rng(np.random.SeedSequence([3, i, j])), 200))
        total += [(g["base"] & (g["t"] >= tb.dsr_line(0.65, n)) & (g["pct"] >= 95)).sum() for n in sb.TRIALS]
    i = next(i for i, c in enumerate(sb.cells()) if (c["kind"], c["years"], c["noise"], c["mean"], c["signal"]) == ("twice", 30, "crisis", 0.9, "random"))
    g = sb.grade("twice", *sb.draw(sb.cells()[i], np.random.default_rng(np.random.SeedSequence([3, i, 0])), 400))
    passes = [int((g["base"] & (g["t"] >= tb.dsr_line(0.5, 26)) & (g["pct"] >= q)).sum()) for q in (0, 97.5)]
    assert passes[0] > passes[1] == sb.run_cell(i, 400, 3, 400)["count"][sb.DOORS.index((0.50, 97.5))][0]
    assert a["count"][sb.DOORS.index((0.65, 95.0))] == total.tolist() and total[0] > total[2] > 0


def test_the_numbers_of_the_design():
    assert sb.KINDS == {"timing": (1, 0.0, "basket"), "tilt": (1, 0.0, "basket"), "trend": (10, 0.3, "cash"), "neutral": (10, 0.5, "cash"),
                        "twice": (10, 0.7, "basket"), "slow": (1, 0.0, "basket"), "mix": (11, 0.3, "first")}
    assert sb.CORE == ("timing", "tilt", "trend", "neutral", "twice") and sb.YEARS == {19: 225, 30: 360} and sb.WARMUP == 12 and sb.HOLD == 6
    assert (sb.LIMIT, sb.TRIALS, sb.N_WORLDS, sb.BLOCK, sb.ROOT_SEED) == (0.10, (26, 34, 60), 20_000, 1_000, 20261230)
    assert sb.DOORS == tuple((d, p) for d in (0.5, 0.65, 0.8) for p in (90, 95, 97.5)) and sb.MEANS == (0, 0.3, 0.6, 0.9)
    assert (sb.COST, sb.BORROW, sb.SPREAD, sb.SIZE_MOVE) == (0.0034, 0.01 / 12, 0.015 / 12, 0.25)
    c = sb.cells()
    assert len(c) == 220 and sum(x["core"] for x in c) == 140 + 16 + 4 and len({tuple(x.values()) for x in c}) == 220
    assert not [x for x in c if x["signal"] == "price" and x["noise"] == "crisis"]
    assert [(x["kind"], x["signal"]) for x in c[140:]] == ([("trend", "long")] * 16 + [("slow", "random")] * 16 + [("slow", "season")] * 4
                                                           + [("mix", "random")] * 16 + [("mix", "season")] * 4 + [("neutral", "fixed")] * 4 + [("neutral", "premium")] * 4
                                                           + [("slow", "value")] * 16)
    assert sb.VALUE == 0.9
    assert sum(x["skill"] for x in c) == 20 + 4 + 4 + 4 and all(x["mean"] == 0.3 for x in c if x["skill"])


def test_noise_and_correlation(monkeypatch):
    def corr(x):
        a = np.corrcoef(np.clip(x, -0.3, 0.3).reshape(-1, x.shape[-1]).T)
        return a[np.triu_indices(x.shape[-1], 1)].mean()
    for kind, rho in (("trend", 0.3), ("twice", 0.7), ("mix", 0.3)):
        assert corr(sb.draw(cell(kind, years=30), np.random.default_rng(21), 2000)[0]) == pytest.approx(rho, abs=0.05)
    r, _ = sb.draw(cell("timing", years=30), np.random.default_rng(22), 3000)
    assert ((r - r.mean()) ** 4).mean() / r.var() ** 2 > 6                                # a normal one has 3
    seen, real = [], tb.crisis_path
    monkeypatch.setattr(tb, "crisis_path", lambda *a: seen.append(real(*a)) or seen[-1])
    r, _ = sb.draw(cell("trend", years=30, noise="crisis"), np.random.default_rng(23), 3000)
    c = seen[0][:, sb.WARMUP:]
    assert r[c].std() / r[~c].std() == pytest.approx(1.5, abs=0.15) and r[c].mean() == pytest.approx(-0.06, abs=0.004)
    assert corr(r[c]) == pytest.approx(0.8, abs=0.05) and corr(r[~c]) == pytest.approx(0.3, abs=0.05)


def test_the_new_rules():
    s = np.array([[[1.0, 2.0, -3.0]]])
    assert np.allclose(sb.weights("mix", s), [[[0.8, 0.1, -0.1]]])
    assert np.allclose(sb.weights("slow", np.array([[[0.0], [9.0], [-9.0], [1.0]]]))[0, :, 0], [1.0, 1.5, 0.5, 1.3413447])
    r, p = sb.draw(cell("trend", signal="long", mean=0.0), np.random.default_rng(24), 3000)
    assert (p > 0).mean() == pytest.approx(0.80, abs=0.01) and (np.diff(p, axis=1) != 0).mean() == pytest.approx(0.04, abs=0.003)
    assert tb.sharpe((p * r).sum(axis=2)).mean() * math.sqrt(12) == pytest.approx(0, abs=0.03)
    r, p = sb.draw(cell("slow", mean=0.0), np.random.default_rng(25), 3000)
    x = p[:, :, 0] - 1
    assert (x[:, 1:] * x[:, :-1]).mean() / (x ** 2).mean() > 0.97 and x[:, 0].std() == pytest.approx(x[:, -1].std(), abs=0.02)
    assert np.mean((x[:, 1:] - x[:, :-1]) * r[:, 1:, 0]) == pytest.approx(0, abs=1e-5) and abs(np.corrcoef(x.ravel(), r.ravel())[0, 1]) < 0.01


def test_the_good_ones_that_only_report():
    for kind, signal, want, reference in (("slow", "season", 0.40, 0.30), ("mix", "season", 0.34, 0.30), ("neutral", "premium", 0.40, 0)):
        r, p = sb.draw(cell(kind, signal=signal, skill=True, core=False), np.random.default_rng(26), 4000)
        assert tb.sharpe((p * r).sum(axis=2) - sb.charges(p)).mean() * math.sqrt(12) == pytest.approx(want, abs=0.04), kind
        assert tb.sharpe(sb.reference(kind, r)).mean() * math.sqrt(12) == pytest.approx(reference, abs=0.03) if reference else True
    r, p = sb.draw(cell("neutral", signal="fixed", skill=False), np.random.default_rng(27), 4000)
    assert tb.sharpe((p * r).sum(axis=2)).mean() * math.sqrt(12) == pytest.approx(0, abs=0.04)
    means = r.mean(axis=1)
    assert means.std(axis=1).mean() > 1.3 * sb.draw(cell("neutral"), np.random.default_rng(27), 4000)[0].mean(axis=1).std(axis=1).mean()


def test_reference_of_every_kind():
    r = np.random.default_rng(28).normal(0, 0.05, (3, 40, 11))
    first = np.eye(1, 40)[0] * 0.0034
    for kind, want in (("timing", r.mean(axis=2) - first), ("tilt", r.mean(axis=2) - first), ("twice", r.mean(axis=2) - first),
                       ("slow", r.mean(axis=2) - first), ("mix", r[:, :, 0] - first), ("trend", 0 * r[:, :, 0]), ("neutral", 0 * r[:, :, 0])):
        assert np.allclose(sb.reference(kind, r), want), kind
    assert (r[:, 0] == np.random.default_rng(28).normal(0, 0.05, (3, 40, 11))[:, 0]).all()        # the returns are not touched


def test_the_value_signal_moves_against_the_month_before_and_knows_nothing():
    for noise in sb.NOISES:
        r, p = sb.draw(cell("slow", signal="value", mean=0.9, noise=noise), np.random.default_rng(26), 3000)
        signal, r = sb.norm.ppf(p[:, :, 0] - 0.5), r[:, :, 0]
        move = signal[:, 1:] - signal[:, :-1]
        gain = ((p[:, :, 0] - 1) * (r - r.mean())).mean(axis=1)
        error = 4 * gain.std() / math.sqrt(len(gain))
        assert gain.mean() < error
        if noise == "fat":                                                              # in a crisis it buys while the fall goes on, and loses
            assert np.corrcoef(move.ravel(), r[:, :-1].ravel())[0, 1] == pytest.approx(-0.9, abs=0.03)
            assert abs(np.corrcoef(move.ravel(), r[:, 1:].ravel())[0, 1]) < 0.02
            assert gain.mean() > -error


def test_a_month_with_a_change():
    r = np.random.default_rng(29).normal(0.02, 0.03, (1, 225, 1))
    for low, high, want in ((1.0, 1.25, True), (1.0, 1.24, False), (0.5, 1.5, True), (-0.1, 0.1, True), (0.0, 0.1, True), (0.1, 0.2, False)):
        p = np.where(np.arange(225) % 2 == 0, low, high)[None, :, None]
        assert sb.grade("trend", r, p)["enough"][0] == want, (low, high)
    p = np.full((1, 225, 1), 1.0)                                                       # 29 changes with the purchase, and then 30
    p[0, 1:29, 0] = np.where(np.arange(28) % 2 == 0, 1.5, 1.0)
    assert not sb.grade("trend", r, p)["enough"][0]
    p[0, 100:, 0] = 1.5
    assert sb.grade("trend", r, p)["enough"][0]


def test_percentile_against_other_markets(monkeypatch):
    monkeypatch.setattr(sb, "PERMUTATIONS", 30)
    r, p = sb.draw(cell("neutral", signal="premium", skill=True), np.random.default_rng(30), 2)
    c = sb.charges(p)
    own, rng, below = tb.sharpe((p * r).sum(axis=2) - c), np.random.default_rng(0), np.zeros(2)
    for _ in range(30):
        order = rng.permutation(10)
        for w in range(2):
            x = np.array([sum(p[w, m, order[k]] * r[w, m, k] for k in range(10)) for m in range(225)]) - c[w]
            below[w] += x.mean() / x.std(ddof=1) < own[w]
    assert np.allclose(sb.percentile_markets(r, p, c, own), 100 * below / 30)
    # a rule that likes the same markets always, and is right: only this comparison sees it
    r = np.random.default_rng(31).normal(0, 0.05, (40, 225, 10)) + np.where(np.arange(10) < 5, 0.012, -0.012)
    p = np.broadcast_to(np.where(np.arange(10) < 5, 0.2, -0.2), r.shape).copy()
    flip = np.arange(225) % 6 < 1                                                       # and has its 30 months with a change
    p[:, flip] = np.where(np.arange(10) % 5 == 0, -p[:, flip], p[:, flip])
    g = sb.grade("neutral", r, p)
    assert (g["pct_markets"] >= 95).mean() > 0.9 > (g["pct"] >= 95).mean() + 0.2


def test_ladder_by_hand():
    for noise, good, case in (("fat", True, 9001), ("crisis", True, 9003), ("crisis", False, 9002), ("fat", False, 9000)):
        out = {x["lever"]: x for x in sb.ladder(noise, good, 500, 1)}
        mean = 0.40 if good else 0.0
        up = sb.draw(cell("tilt", noise=noise, mean=mean), np.random.default_rng(np.random.SeedSequence([1, case, 0])), 500)[0][:, :, 0]
        down = sb.draw(cell("tilt", noise=noise, mean=-mean), np.random.default_rng(np.random.SeedSequence([1, case, 0, 1])), 500)[0][:, :, 0]
        for x, r, fee, call in ((1, up, 0, None), (1.5, up, 0.5 * 0.015 / 12, -(1 - 0.375) / 1.125), (2, up, 0.015 / 12, -1 / 3), (3, up, 0.03 / 12, -1 / 9),
                                (-1, down, 0.01 / 12, 0.6), (-2, down, 0.02 / 12, 0.2)):
            path = np.cumprod(np.maximum(1 + x * r - fee, 0), axis=1)
            top = np.maximum.accumulate(np.hstack([np.ones((500, 1)), path]), axis=1)[:, 1:]
            assert out[x]["half"] == ((path / top).min(axis=1) <= 0.5).mean() and out[x]["loses"] == (path[:, -1] < 1).mean()
            assert out[x]["nothing_left"] == (path[:, -1] == 0).mean()
            assert out[x]["median_of_1000"] == pytest.approx(1000 * np.median(path[:, -1]))
            assert out[x]["median_without_fees"] == pytest.approx(1000 * np.median(np.prod(np.maximum(1 + x * r, 0), axis=1)))
            if call:
                assert out[x]["margin_call"] == ((r <= call) if x > 0 else (r >= call)).any(axis=1).mean()


def test_choice_uses_its_own_case():
    false = {d: 100 for d in sb.DOORS}
    good = {d: 1000 for d in sb.DOORS} | {(0.50, 95.0): 5000}
    rows = fake(false, good)
    for row in rows:                                                                    # every other good case prefers another door
        if row["skill"]:
            n = row["count"][sb.DOORS.index((0.80, 97.5))]
            if (row["kind"] in sb.CORE and row["core"], row["years"], row["noise"]) == (True, 19, "fat"):
                n[0] = n[2] = 9999                                                      # N = 26 and 60
            else:
                n[:] = [9999] * 3
    assert sb.choose(rows) == (0.50, 95.0)
    for row in rows:                                                                    # what only reports does not drop a door
        if not row["core"] and not row["skill"]:
            row["count"][sb.DOORS.index((0.50, 95.0))] = [9999] * 3
    assert sb.choose(rows) == (0.50, 95.0)
    v = sb.values(rows)[(0.50, 95.0)]
    assert v["good"] == pytest.approx(0.5) and v["value"] == pytest.approx(0.49) and 0.01 < v["high"] < 0.013


def test_tables_put_each_figure_in_its_place():
    rows = fake({d: 0 for d in sb.DOORS}, {d: 0 for d in sb.DOORS})
    i = sb.DOORS.index((0.50, 95.0))
    for n, row in enumerate(rows):
        if row["skill"]:
            row["count"][i], row["count_free"][i], row["count_markets"][i] = [0, 10 * n, 0], [0, 10 * n + 1000, 0], [0, 10 * n + 2000, 0]
    at = {(c["kind"], c["signal"], c["years"], c["noise"]): 10 * n for n, c in enumerate(sb.cells()) if c["skill"]}
    text = sb.tables(rows, sb.ladder("fat", True, 50, 1))

    def three(kind, signal, more=0):
        return " | ".join(f"{(at[kind, signal, y, n] + more) / 100:.1f}" for y, n in ((19, "fat"), (30, "fat"), (19, "crisis"))) + " |"
    lines = text.splitlines()
    for start, end in ((f"| {k} | 0.50 | 95 |", three(k, "season")) for k in (*sb.CORE, "mix")):
        assert [x for x in lines if x.startswith(start)][0].endswith(end)
    assert [x for x in lines if x.startswith("| slow | 0.50 | 95 |")][0].endswith(three("slow", "season", 1000))
    assert [x for x in lines if x.startswith("| who always pays more | other markets | 0.50 | 95 |")][0].endswith(three("neutral", "premium", 2000))
    assert [x for x in lines if x.startswith("| the seasons | other dates | 0.50 | 95 |")][0].endswith(three("neutral", "season"))
    assert "| 0.50 | 95 | 0.04 | " in text and "Door chosen by the rule: **DSR >= 0.50, percentile >= 95**" in text


def test_what_each_count_asks():
    at = {(c["kind"], c["signal"], c["years"], c["noise"]): i for i, c in enumerate(sb.cells()) if c["skill"]}
    door = sb.DOORS.index((0.50, 95.0))
    slow, know = sb.run_cell(at["slow", "season", 30, "fat"], 300, 5), sb.run_cell(at["neutral", "premium", 30, "fat"], 300, 5)
    assert slow["enough"] == 0 and np.sum(slow["count"]) == 0 and slow["count_free"][door][0] > 60
    assert know["count_markets"][door][0] > 100 > 60 > know["count"][door][0] and know["count_free"] == know["count"]


def test_the_good_mix_knows_nothing_of_its_first_market(monkeypatch):
    before = sb.draw(cell("mix", signal="season", skill=True), np.random.default_rng(32), 50)[0]
    monkeypatch.setitem(sb.AMOUNT, "mix", 3.0)
    after = sb.draw(cell("mix", signal="season", skill=True), np.random.default_rng(32), 50)[0]
    assert np.array_equal(before[:, :, 0], after[:, :, 0]) and not np.allclose(before[:, :, 1], after[:, :, 1])


def test_smallest_n_gets_its_percentile():
    i = next(i for i, c in enumerate(sb.cells()) if (c["kind"], c["years"], c["noise"], c["skill"]) == ("trend", 19, "fat", True))
    g = sb.grade("trend", *sb.draw(sb.cells()[i], np.random.default_rng(np.random.SeedSequence([5, i, 0])), 1000))
    between = g["free"] & (g["t"] >= tb.dsr_line(0.5, 26)) & (g["t"] < tb.dsr_line(0.5, 34))
    assert between.sum() > 5 and (g["pct"][between] >= 0).all()
    want = (g["base"] & (g["t"] >= tb.dsr_line(0.5, 26)) & (g["pct"] >= 97.5)).sum()
    row = sb.run_cell(i, 1000, 5)
    assert row["count"][sb.DOORS.index((0.50, 97.5))][0] == want and row["enough"] == g["enough"].mean() and "count_markets" not in row


def test_runner_runs_what_the_design_says(monkeypatch, tmp_path):
    calls, checked = [], []
    monkeypatch.setattr(rs, "OUT", tmp_path / "out")
    monkeypatch.setattr(rpm, "check_repo", lambda root, head: checked.append((root, head)) or head)
    cells, false_rows = sb.cells(), fake({d: 0 for d in sb.DOORS}, {d: 9 for d in sb.DOORS})
    steps = sb.ladder("fat", True, 20, 1)
    monkeypatch.setattr(sb, "run_cell", lambda i, n, root: calls.append(("cell", i, n, root)) or false_rows[i])
    monkeypatch.setattr(sb, "ladder", lambda noise, good, n, root: calls.append((noise, good, n, root)) or steps)
    rs.main(["--smoke", "--workers", "1"])
    assert not checked and {c[-1] for c in calls} == {1} and not rs.OUT.exists()
    del calls[:]
    rs.main(["--expected-head", "abc", "--workers", "1"])
    assert checked == [(rs.REPO_ROOT, "abc")]
    assert calls == [("cell", i, 20_000, 20261230) for i in range(len(cells))] + [(n, g, 20_000, 20261230) for n in ("fat", "crisis") for g in (True, False)]
    assert json.loads((rs.OUT / "results.json").read_text(encoding="utf-8"))["root_seed"] == 20261230


def test_runner_writes_once(monkeypatch, tmp_path):
    monkeypatch.setattr(rs, "OUT", tmp_path / "out")
    monkeypatch.setattr(rpm, "check_repo", lambda root, head: head)
    monkeypatch.setattr(sb, "N_WORLDS", 20)
    assert rs.main(["--expected-head", "h", "--workers", "1"]) == 0
    saved = json.loads((tmp_path / "out" / "results.json").read_text(encoding="utf-8"))
    assert len(saved["cases"]) == len(sb.cells()) and len(saved["ladder"]) == 24
    assert (tmp_path / "out" / "tables.md").read_text(encoding="utf-8").count("\n| ") > 50
    with pytest.raises(rpm.RunRefused):
        rs.main(["--expected-head", "h", "--workers", "1"])
