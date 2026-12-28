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
    return {**dict(kind=kind, years=19, noise="fat", mean=0.3, signal="random", skill=False), **k}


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
    for kind in sb.KINDS:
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
    assert sb.margin_fall(2) == pytest.approx(1 / 3) and sb.margin_fall(3) == pytest.approx(1 / 9) and sb.margin_fall(1) == math.inf


def test_ladder_more_debt_more_pain():
    a = sb.ladder("fat", True, 1500, 1)
    assert [x["lever"] for x in a] == [1, 1.5, 2, 3]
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
        rows.append({**c, "index": i, "n_worlds": 10_000, "count": [[t[d]] * 3 for d in sb.DOORS]})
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
    one[[i for i, c in enumerate(sb.cells()) if c["kind"] == "neutral" and not c["skill"]][-1]]["count"][sb.DOORS.index((0.50, 95.0))] = [0, 0, 1500]
    assert sb.choose(one) == (0.65, 95.0)                                               # one kind and one N are enough to drop a door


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


def test_runner_writes_once(monkeypatch, tmp_path):
    monkeypatch.setattr(rs, "OUT", tmp_path / "out")
    monkeypatch.setattr(rpm, "check_repo", lambda root, head: head)
    monkeypatch.setattr(sb, "N_WORLDS", 20)
    assert rs.main(["--expected-head", "h", "--workers", "1"]) == 0
    saved = json.loads((tmp_path / "out" / "results.json").read_text(encoding="utf-8"))
    assert len(saved["cases"]) == len(sb.cells()) and len(saved["ladder"]) == 16
    assert (tmp_path / "out" / "tables.md").read_text(encoding="utf-8").count("\n| ") > 50
    with pytest.raises(rpm.RunRefused):
        rs.main(["--expected-head", "h", "--workers", "1"])
