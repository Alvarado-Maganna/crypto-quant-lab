"""Tests of the study of the exam of the slingshot (synthetic data only)."""

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

from src import rehearsal as rh
from src import slingshot as sl
from src import slingshot_bar as sb
from src import team_bar as tb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_power_map as rpm  # noqa: E402
import run_slingshot_bar as rs  # noqa: E402

K = 49


def cell(kind="equal", crisis="none", mean=0.3, push=0.0, deeper=False):
    return dict(kind=kind, crisis=crisis, mean=mean, push=push, deeper=deeper)


def steps(c, w=60, seed=1):
    """Weekly returns ``(w, markets, weeks)`` with NaN outside the life of each fund."""
    x, first, last = sb.draw(c, np.random.default_rng(seed), w)
    d, weeks = np.diff(x, axis=1), np.arange(1, x.shape[1])
    return np.where((weeks > first[:, None]) & (weeks <= last[:, None]), d, np.nan).reshape(w, K, -1)


def test_the_numbers_of_the_design():
    c = sb.cells()
    assert len(c) == 101 and sum(x["push"] > 0 for x in c) == 21 and not any(x["kind"] == "uneven" and x["crisis"] == "none" for x in c)
    assert [sum(x["crisis"] == n for x in c) for n in ("none", "long", "short")] == [31, 47, 23]
    assert sb.KINDS == ("equal", "vols", "unequal", "loads", "own", "uneven") and sb.MEANS == (0.0, 0.3, 0.6, 0.9, 1.2)
    assert (sb.N_WORLDS, sb.BLOCK, sb.ROOT_SEED, sb.N_TRIALS, sb.DOOR, sb.LIMIT) == (10_000, 50, 20261230, 40, 95.0, 0.10)
    assert sb.LINES == (1.645, 1.960, 2.326) and sb.LINES[0] == sl.LINE and sb.PUSHES == (0.1, 0.2, 0.4)
    assert (sb.VOL, sb.RHO, sb.CASH, sb.MOOD, sb.DOF, sb.CRISES) == (0.18, 0.7, 0.02, 0.97, 5, {"long": (26, -0.72), "short": (6, -2.60)})


def test_every_case_of_the_design_in_its_place():
    """The whole list, written again: its order is part of the seed, and without the hardest world the line could be softer."""
    def null(kinds, crisis):
        return [(k, c, m, 0.0, False) for k in kinds for c in crisis for m in (0.0, 0.3, 0.6, 0.9, 1.2)]
    want = null(("equal", "vols", "unequal", "loads", "own"), ("none", "long")) + null(("uneven",), ("long",))
    want += [("equal", c, 0.3, p, d) for c in ("none", "long") for p in (0.1, 0.2, 0.4) for d in (True, False)]
    want += [("unequal", "long", 0.3, p, True) for p in (0.1, 0.2, 0.4)]
    want += null(("equal", "loads", "uneven"), ("short",)) + [("equal", "short", 0.3, p, True) for p in (0.1, 0.2, 0.4)]
    want += null(("always",), ("long", "short")) + [("always", "long", 0.3, p, True) for p in (0.1, 0.2, 0.4)]
    assert [(c["kind"], c["crisis"], c["mean"], c["push"], c["deeper"]) for c in sb.cells()] == want


def test_the_lives_are_those_of_the_funds():
    first, last, t = sb.lives()
    names = list(sl.FUNDS)
    assert t == 1551 and first[names.index("EWA")] == 0 and first[names.index("XLB")] == 144
    assert last[names.index("RSX")] == 1355 and last[names.index("PGAL")] == 1457 and (last == t - 1).sum() == 47
    d = steps(cell(), 2)
    assert np.array_equal(np.isfinite(d[0]).sum(axis=1), last - first)


def test_the_markets_have_what_was_asked():
    for crisis in ("none", "long", "short"):
        d = steps(cell(crisis=crisis, mean=0.6), 400)
        year = np.nanmean(np.where(np.isfinite(d), np.expm1(d), np.nan)) * 52
        assert year == pytest.approx(0.6 * 0.18 + 0.02, abs=0.012)
    d = steps(cell(), 100)
    z = d[:, :10, 800:]
    assert z.std() * math.sqrt(52) == pytest.approx(0.18, rel=0.04)
    c = np.mean([np.corrcoef(np.clip(w, -0.08, 0.08))[np.triu_indices(10, 1)].mean() for w in z])
    assert c == pytest.approx(0.7, abs=0.03)
    assert (np.abs(z) > 5 * z.std()).mean() > 1e-4                              # a normal gives 0.00006 %


def test_the_kinds_of_world():
    s = np.nanstd(steps(cell("vols"), 100), axis=2) * math.sqrt(52)
    assert np.percentile(s, [2, 98]) == pytest.approx([0.09, 0.27], rel=0.2)
    assert np.corrcoef(s[0], s[1])[0, 1] < 0.6                                  # the funds change places from world to world
    z = steps(cell("loads", mean=0.6), 60)[:, :, 1000:1350]
    common = z.mean(axis=1, keepdims=True)
    tie = np.array([[np.corrcoef(m, c[0])[0, 1] for m in w] for w, c in zip(z, common)])
    assert np.percentile(tie, 5) < 0.7 and np.percentile(tie, 95) > 0.9
    m = np.nanmean(steps(cell("unequal"), 300), axis=2)[:, :10] * 52
    n = np.nanmean(steps(cell(), 300), axis=2)[:, :10] * 52
    extra = m.std(axis=1, ddof=1).mean() ** 2 - n.std(axis=1, ddof=1).mean() ** 2
    assert math.sqrt(extra) / 0.18 == pytest.approx(0.2, abs=0.05)


def test_the_own_mood_and_the_uneven_crises():
    def together(kind):
        size = np.abs(steps(cell(kind), 40)[:, :10, 800:1300]).reshape(40, 10, 50, 10).mean(axis=3)
        return np.mean([np.corrcoef(w)[np.triu_indices(10, 1)].mean() for w in size])
    assert together("equal") > together("own") + 0.15
    on, hit = sb.crises(np.random.default_rng(1), 400, 1551, K, 26, True)
    assert on.mean() == pytest.approx(sb.crisis_share(26), abs=0.01) and hit.min() >= 0 and hit.max() <= 2
    assert hit[np.broadcast_to(on, hit.shape)].mean() == pytest.approx(1, abs=0.03)
    w = np.flatnonzero(on[:, :, 0].any(axis=1))[0]
    t = np.flatnonzero(on[w, :, 0])[0]
    assert np.ptp(hit[w, t]) > 1 and np.array_equal(hit[w, t], hit[w, t + 25]) and on[w, t:t + 26].all()
    on, _ = sb.crises(np.random.default_rng(1), 400, 1551, K, 6, False)
    assert on.mean() == pytest.approx(6 / 317, abs=0.003)
    assert np.ptp(sb.crises(np.random.default_rng(1), 5, 100, K, 6, False)[1]) == 0


def test_the_push_starts_after_the_fall_and_lasts_two_years():
    step = np.zeros((1, 700))
    step[0, 1:301] = 0.18 / math.sqrt(52) * np.where(np.arange(300) % 2 == 0, -1, 1) + 0.001
    step[0, 301:341] = -0.006                                                   # 40 weeks, about 1.5 normal moves
    first = np.zeros(1, int)
    for deeper in (False, True):
        out = sb.push(step, first, 0.2, deeper, np.random.default_rng(1)) - step
        on = np.flatnonzero(out[0] > 1e-12)
        assert len(on) == 104 and on[-1] - on[0] == 103 and 340 + 10 <= on[0] <= 340 + 62
        size = out[0, on[0]] * 52
        assert 0.1 < size < 0.18 if deeper else size == pytest.approx(0.2)
    wakes = []
    for seed in range(60):                                                      # a fall of 40 weeks: from 10 to 60 weeks after its low
        out = sb.push(step, first, 0.2, False, np.random.default_rng(seed)) - step
        wakes.append(np.flatnonzero(out[0] > 1e-12)[0] - 340)
    assert 9 <= min(wakes) < 16 and 50 < max(wakes) <= 60
    slow = np.zeros((1, 900))                                                    # a fall of 100 weeks takes longer to wake up
    slow[0, :301], slow[0, 301:401] = step[0, :301], -0.004
    late = [np.flatnonzero((sb.push(slow, first, 0.2, False, np.random.default_rng(i)) - slow)[0] > 1e-12)[0] - 400 for i in range(20)]
    assert min(late) >= 24 and max(late) > 100
    small = step.copy()
    small[0, 311:341] = 0                                                       # it fell less than one
    assert np.array_equal(sb.push(small, first, 0.2, False, np.random.default_rng(1)), small)


def test_the_grade_is_that_of_the_rehearsals(monkeypatch):
    """Markets that live the whole time and years of 12 months: the code of the rehearsals, already reviewed, gives the same open door."""
    monkeypatch.setattr(sb, "YEAR", 12)
    rng = np.random.default_rng(8)
    held = tb.markov(rng, 150, 240 * 4, 0.1, 0.1).reshape(150, 240, 4)
    r = tb.VOL * rng.standard_normal((150, 240, 4)) + 0.022 * held
    p, base = held / 4, np.full((150, 240, 4), 0.25)
    case = rh.idea_case(rh.Idea(1, 240, tuple((str(i), "broad stocks") for i in range(4)), 120))
    want = rh.grade(case, r, p, 40)["open"]
    got = sb.grade(r, p, base, base > 0)
    assert np.array_equal(got["door"], want) and 5 < want.sum() < 145


def test_a_block_joins_the_rule_and_the_exam(monkeypatch):
    c, seen = cell(crisis="long"), {}
    real = sb.grade
    monkeypatch.setattr(sb, "grade", lambda r, p, base, alive: seen.update(r=r, p=p, base=base, alive=alive) or real(r, p, base, alive))
    g = sb.play(c, np.random.default_rng(4), 3)
    x, first, last = sb.draw(c, np.random.default_rng(4), 3)
    when = np.arange(159, 1547, 4)
    for w in range(3):
        i = slice(w * K, w * K + K)
        d = sl.decide(x[i], when, first[i], last[i], hold=13)
        r = np.where(d.alive, np.exp(x[i][:, when + 4] - x[i][:, when]) - math.exp(0.02 / 13), 0)
        assert np.allclose(seen["r"][w], r.T)
        e = sl.twin(r, d, 13)
        assert (g["months"][w], g["t"][w]) == (e["months"], pytest.approx(e["t"]))
        n = d.alive.sum(axis=0)
        assert np.allclose(seen["p"][w], (sl.PARTS[d.state] * d.alive / n).T) and np.allclose(seen["base"][w].sum(axis=1), 1)
        assert np.array_equal(seen["alive"][w], d.alive.T)
        assert np.allclose(sl.weights(d)[0].T, seen["p"][w]) and np.allclose(sl.weights(d)[1].T, seen["base"][w])
        assert n[0] == 17 and n[-1] == 47


def row(k, n=10_000, door=0, **c):
    f = {str(q): k for q in sb.LINES}
    return {**cell(**c), "case": 0, "worlds": n, "enough": n, "exam": f, "exam_and_wins": f, "exam_and_door": {str(q): door for q in sb.LINES}, "wins": k,
            "door": k, "deeper_positive": k, "months": [1.0, 2.0, 3.0], "median_changes": 5.0, "sharpe": 0.1, "always": 0.2, "money": 0.4}


def test_the_decision():
    good = row(9_000, push=0.2)
    assert sb.choose([good, row(500), row(940)]) == 1.645
    bad = row(960)                                                              # 9.6 %: its upper end is over 10 %
    bad["exam"] = {"1.645": 960, "1.96": 700, "2.326": 300}
    assert sb.choose([good, row(500), bad]) == 1.96 and sb.worst([good, row(500), bad], 1.645) is bad
    assert sb.choose([good, row(2_000)]) is None
    text = sb.tables([good, row(500), bad])
    odd = {**row(500), "exam_and_wins": {str(q): 300 for q in sb.LINES}, "exam_and_door": {str(q): 100 for q in sb.LINES}, "wins": 6_000, "door": 2_000}
    assert "| none | 5.0 | 60.0 | 20.0 | 3.0 | 1.0 |" in sb.tables([odd])
    assert text.isascii() and "**t > 1.96**" in text and "none" in sb.tables([row(2_000)])


def test_run_cell_counts_and_repeats(monkeypatch):
    monkeypatch.setattr(sb, "BLOCK", 10)
    a = sb.run_cell(6, 20, 1)
    assert a == sb.run_cell(6, 20, 1) and a != sb.run_cell(6, 20, 2) and json.loads(json.dumps(a)) == a
    blocks = iter(range(2))

    def fake(c, rng, w):
        j = next(blocks)
        return {"months": np.array([59, 60, 80]), "t": np.array([9.0, 1.7, 2.4]) - j, "deeper": np.array([1.0, -1.0, 1.0]), "wins": np.array([True, True, False]),
                "door": np.array([True, True, True]), "sharpe": np.zeros(3), "always": np.zeros(3), "money": np.zeros(3), "changes": np.arange(3) + 10 * j}
    monkeypatch.setattr(sb, "play", fake)
    monkeypatch.setattr(sb, "BLOCK", 3)
    a = sb.run_cell(6, 6, 1)
    assert a["enough"] == 4 and a["exam"] == {"1.645": 2, "1.96": 1, "2.326": 1} and a["median_changes"] == 6
    assert a["exam_and_wins"] == {"1.645": 1, "1.96": 0, "2.326": 0} and a["exam_and_door"] == a["exam"] and a["deeper_positive"] == 4


def test_the_runner(monkeypatch, tmp_path):
    monkeypatch.setattr(rpm, "check_repo", lambda *a: "x")
    monkeypatch.setattr(rs, "OUT", tmp_path)
    with pytest.raises(rpm.RunRefused):
        rs.main(["--expected-head", "0" * 40])
    with pytest.raises(SystemExit):
        rs.main([])
    smoke = []
    with monkeypatch.context() as m:
        m.setattr(rs, "run_all", lambda *a: smoke.append(a) or [])
        rs.main(["--smoke"])
    assert smoke == [(100, 1, 4)]
    monkeypatch.setattr(rs, "OUT", tmp_path / "out")
    seen = []
    monkeypatch.setattr(rs, "run_all", lambda *a: seen.append(a) or [row(1)])
    monkeypatch.setattr(sb, "tables", lambda rows: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        rs.main(["--expected-head", "0" * 40])
    assert seen == [(10_000, 20261230, 4)]
    assert json.loads((tmp_path / "out" / "cases.json").read_text())["cases"][0]["worlds"] == 10_000
    assert json.loads((tmp_path / "out" / "decision.json").read_text())["line"] == 1.645


def test_what_a_crisis_does(monkeypatch):
    """The same 200 weeks are a crisis in every world, and the second half of the funds is hit twice as hard."""
    def fixed(rng, w, t, k, length, uneven):
        on = np.zeros((w, t, 1), bool)
        on[:, 1000:1200] = True
        return on, np.broadcast_to(np.where(np.arange(k) < 25, 0.5, 1.5), (w, t, k))
    monkeypatch.setattr(sb, "crises", fixed)
    d = steps(cell("uneven", "long", 0.6), 500)[:, :26]
    bad, calm = d[:, :, 1000:1199], d[:, :, 700:899]
    means = np.expm1(bad).mean(axis=(0, 2)) * 52 - 0.02
    assert means[:25].mean() == pytest.approx(-0.36, abs=0.04) and means[25] == pytest.approx(-1.08, abs=0.07)
    assert np.median(np.abs(bad)) / np.median(np.abs(calm)) == pytest.approx(1.5, abs=0.1)

    def together(z):
        z = z - z.mean(axis=2, keepdims=True)
        return np.mean([np.corrcoef(np.clip(w, -0.1, 0.1))[np.triu_indices(26, 1)].mean() for w in z])
    assert together(bad) == pytest.approx(0.8, abs=0.02) and together(calm) == pytest.approx(0.7, abs=0.02)


def test_in_always_the_same_markets_are_hit_and_paid(monkeypatch):
    def fixed(rng, w, t, k, length, uneven):
        on = np.zeros((w, t, 1), bool)
        on[:, 1000:1200] = True
        return on, np.ones((1, 1, 1))
    monkeypatch.setattr(sb, "crises", fixed)
    seen, real = [], np.random.default_rng(5)

    class Spy:
        def __getattr__(self, f):
            return getattr(real, f)

        def uniform(self, a, b, size):
            seen.append(np.tile(np.linspace(a, b, size[2]), (size[0], 1, 1)))
            return seen[-1]
    x, _, _ = sb.draw(cell("always", "long", 0.6), Spy(), 500)
    d = np.expm1(np.diff(x, axis=1)).reshape(500, K, -1)[:, :26]
    hit, f = np.linspace(0, 2, K)[:26], sb.crisis_share(26)
    bad, calm = d[:, :, 1000:1199].mean(axis=(0, 2)) * 52 - 0.02, d[:, :, 500:999].mean(axis=(0, 2)) * 52 - 0.02
    size = [np.median(np.diff(x, axis=1)[:, i:i + 199].std(axis=1)) for i in (1000, 700)]
    assert size[0] > 1.35 * size[1]                                             # more nervous too
    assert len(seen) == 1 and seen[0].shape == (500, 1, K)                       # one draw per market and per world
    assert np.polyfit(hit, bad, 1)[0] == pytest.approx(-0.72, abs=0.05)
    assert np.polyfit(hit, calm, 1)[0] == pytest.approx(0.72 * f / (1 - f), abs=0.02)      # the same long-run mean for all


def test_the_most_tied_stay_so_in_a_crisis(monkeypatch):
    monkeypatch.setattr(sb, "crises", lambda rng, w, t, k, length, uneven: (np.ones((w, t, 1), bool), np.ones((1, 1, 1))))
    d = steps(cell("loads", "long"), 60)[:, :, 1000:1350]
    top = [np.sort(np.corrcoef(np.clip(w[:46], -0.15, 0.1))[np.triu_indices(46, 1)])[-30:].mean() for w in d]
    assert np.mean(top) > 0.85                                                  # 0.90 between the most tied, and never less than 0.80
    assert np.mean([np.corrcoef(np.clip(w[:46], -0.15, 0.1))[np.triu_indices(46, 1)].mean() for w in d]) > 0.78


def test_random_timing_with_funds_that_are_born_and_close():
    rng = np.random.default_rng(6)
    t, k = 40, 5
    alive = np.ones((2, t, k), bool)
    alive[:, :15, 1], alive[:, 30:, 2], alive[:, :25, 3] = False, False, False
    p = np.where(alive & (rng.random((2, t, k)) < 0.4), 0.2, 0.0)
    r, cost = np.where(alive, 0.05 * rng.standard_normal((2, t, k)), 0.0), 0.001 * rng.random((2, t))
    own, want = np.array([0.0, 0.1]), []
    for w in range(2):
        below = 0
        for h in range(12, t - 12):
            net = []
            for m in range(t):
                q = p[w, (m - h) % t]
                held = [i for i in range(k) if q[i] and alive[w, m, i]]
                share = sum(q) / sum(q[i] for i in held) if held else 0
                net.append(sum(q[i] * share * r[w, m, i] for i in held) - cost[w, (m - h) % t])
            below += np.mean(net) / np.std(net, ddof=1) < own[w]
        want.append(100 * below / (t - 24))
    assert sb.percentile(r, p, cost, own, alive).tolist() == pytest.approx(want) and 0 < min(want) < 100


def test_a_rule_without_skill_seldom_beats_random_timing():
    """Funds with their real lives, held at random: about 5 % reach percentile 95 (review of version 1, H2: it was 17 to 25 %)."""
    rng, w = np.random.default_rng(7), 300
    first, last, weeks = sb.lives()
    when = np.arange(159, weeks - 4, 4)
    alive = np.broadcast_to(((when[:, None] - first >= 156) & (when[:, None] < last)), (w, len(when), K))
    held = tb.markov(rng, w, len(when) * K, 0.1, 0.1).reshape(w, K, -1).transpose(0, 2, 1) & alive
    p = held / alive.sum(axis=2, keepdims=True)
    r = np.where(alive, 0.05 * (0.23 + 0.84 * rng.standard_normal((w, len(when), 1)) + 0.55 * rng.standard_normal((w, len(when), K))), 0)
    cost = sb.costs(p)
    pct = sb.percentile(r, p, cost, tb.sharpe((r * p).sum(axis=2) - cost), alive)
    assert 0.02 <= (pct >= 95).mean() <= 0.10
    assert (rh.percentile(r, p, cost, tb.sharpe((r * p).sum(axis=2) - cost)) >= 95).mean() > 0.12


def test_the_two_lengths_of_crisis(monkeypatch):
    seen, real = [], sb.crises
    monkeypatch.setattr(sb, "crises", lambda rng, w, t, k, length, uneven: seen.append((length, uneven)) or real(rng, w, t, k, length, uneven))
    for kind, crisis in (("equal", "long"), ("uneven", "short"), ("equal", "none")):
        sb.draw(cell(kind, crisis), np.random.default_rng(1), 2)
    assert seen == [(26, False), (6, True)]


def test_those_tied_to_the_rest_pay_more(monkeypatch):
    real = np.random.default_rng(3)

    class Fixed:
        """The funds keep their order, so the last ones are the most tied to the rest."""
        def __getattr__(self, f):
            return getattr(real, f)

        def random(self, shape):
            return np.broadcast_to(np.arange(shape[1]), shape)
    x, first, last = sb.draw(cell("loads", mean=1.2), Fixed(), 400)
    year = (np.expm1(np.diff(x, axis=1))[:, 1420:].mean(axis=1) * 52).reshape(400, K).mean(axis=0)
    names = list(sl.FUNDS)
    low, high = year[:10].mean(), year[-11:-1].mean()                           # PGAL, the last one, closes before the end
    rho = np.linspace(0.35, 0.90, K)
    want = 0.18 * 1.2 * (np.sqrt(rho[-11:-1] / 0.7).mean() - np.sqrt(rho[:10] / 0.7).mean())
    assert names[-1] == "PGAL" and high - low == pytest.approx(want, abs=0.03) and want > 0.07


def test_each_condition_of_the_door_counts(monkeypatch):
    """One rule that passes, and the same one after breaking a single condition."""
    monkeypatch.setattr(tb, "t_ratio", lambda x: np.full(len(x), 3.0))
    lines, costs_seen, real = [], [], tb.dsr_line
    monkeypatch.setattr(tb, "dsr_line", lambda q, n: lines.append((q, n)) or real(q, n))
    monkeypatch.setattr(sb, "percentile", lambda r, p, cost, own, alive: costs_seen.append((p, cost)) or np.full(len(r), 96.0))
    t = 260
    wave = 0.001 * np.sin(np.arange(t))[None, :, None]
    p = np.ones((1, t, 1))
    p[0, 1::4] = 0
    r, base = np.where(p == 1, 0.02, -0.02) + wave, np.ones((1, t, 1))
    g = sb.grade(r, p, base, base > 0)
    assert g["door"][0] and g["wins"][0] and lines == [(0.5, 40)] and g["changes"][0] == 131
    assert np.array_equal(costs_seen[0][1], sb.costs(p)) and costs_seen[0][1].max() == pytest.approx(0.0034)
    assert g["always"][0] == pytest.approx(tb.sharpe((r[:, :, 0] - np.eye(1, t) * 0.0034))[0] * math.sqrt(13))
    lives, two = [], np.concatenate([base, base]) > 0                            # the second of two worlds is asked with its own lives
    two[1, 200:] = False
    monkeypatch.setattr(sb, "percentile", lambda r, p, cost, own, alive: lives.append(alive) or np.full(len(r), 96.0))
    pair = np.concatenate([np.where(p == 1, 0.02, 0.05) + wave, r])
    assert sb.grade(pair, np.concatenate([p, p]), np.concatenate([base, base]), two)["door"].tolist() == [False, True]
    assert len(lives) == 1 and np.array_equal(lives[0], two[1:])
    monkeypatch.setattr(sb, "percentile", lambda r, *a: np.full(len(r), 94.9))
    assert not sb.grade(r, p, base, base > 0)["door"][0]
    monkeypatch.setattr(sb, "percentile", lambda r, *a: np.full(len(r), 96.0))
    assert not sb.grade(np.where(p == 1, 0.02, 0.05) + wave, p, base, base > 0)["door"][0]                                    # below always held
    poor = np.where(p == 1, 0.003, -0.02) + wave                                                                   # above 0, and not with costs x 2
    assert sb.grade(poor, p, base, base > 0)["sharpe"][0] > 0 and not sb.grade(poor, p, base, base > 0)["door"][0]
    few = np.ones((1, t, 1))
    few[0, 4:224:8] = 0                                                                                             # 28 gaps make 57 changes
    assert sb.grade(np.where(few == 1, 0.02, -0.02) + wave, few, base, base > 0)["door"][0]
    few[0, 100:] = 1                                                                                                # and 12 make 25
    assert not sb.grade(np.where(few == 1, 0.02, -0.02) + wave, few, base, base > 0)["door"][0]
    lucky = np.where(p == 1, 0.0005, -0.02) + wave
    lucky[0, 26:39] = np.where(p[0, 26:39] == 1, 0.1, -0.1)
    assert sb.grade(lucky, p, base, base > 0)["sharpe"][0] > 0 and not sb.grade(lucky, p, base, base > 0)["door"][0]


def test_each_case_and_block_has_its_own_worlds(monkeypatch):
    seen = []

    def fake(c, rng, w):
        seen.append(rng.random())
        return {f: np.zeros(w) for f in ("months", "t", "deeper", "sharpe", "always", "money", "changes")} | {f: np.zeros(w, bool) for f in ("wins", "door")}
    monkeypatch.setattr(sb, "play", fake)
    for i, root in ((0, 1), (1, 1), (0, 2)):
        sb.run_cell(i, 120, root)
    assert len(seen) == len(set(seen)) == 9
