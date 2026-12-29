"""Tests of the study of rules that follow what rose (synthetic data only)."""

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

from src import fallen_bar as fb
from src import rehearsal as rh
from src import strong_bar as sb
from src import team_bar as tb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_power_map as rpm  # noqa: E402
import run_strong_bar as rs  # noqa: E402


def cell(idea="2-3", world="equal", noise="fat", mean=0.3, skill=False):
    return dict(idea=idea, world=world, noise=noise, mean=mean, skill=skill)


def row(k, enough=10_000, advantage=-0.2, error=0.002, **c):
    passed = {g: {str(q): k for q in sb.LADDER[g]} for g in sb.LADDER}
    return {**cell(**c), "worlds": 20_000, "enough": enough, "advantage": advantage, "advantage_error": error, "amount": 0.0,
            "median_changes": 150.0, "yearly_cost": 0.02, "passed": passed}


def test_the_numbers_of_the_design():
    c = sb.cells()
    assert len(c) == 141 and [x["skill"] for x in c] == [False] * 110 + [True] * 6 + [False] * 25
    assert [sum(x["idea"] == i and not x["skill"] for x in c) for i in ("2-3", "2-4")] == [75, 60]
    assert [i for i, x in enumerate(c) if x["noise"] == "year"] == list(range(116, 141))                         # at the end: no other seed moves
    assert {(x["world"], x["mean"]) for x in c if x["skill"]} == {("equal", 0.3)}
    assert (sb.MONTHS, sb.LATER, sb.N_TRIALS) == ({"2-3": 320, "2-4": 231}, {"2-3": 320, "2-4": 191}, 31)
    assert sb.KINDS["2-3"] == ("broad stocks",) * 9 and sb.KINDS["2-4"] == ("broad stocks", "broad stocks", "government bonds", "gold and commodities", "broad stocks")
    assert (sb.AVERAGE, sb.LOOK, sb.PICKS) == (10, 3, 3)
    assert sb.CRISES == {"long": (-0.06,) * 6, "short": (-0.12,) * 2, "rebound": (-0.12, -0.12, 0.08, 0.08), "shelter": (-0.06,) * 6, "year": (-0.04,) * 12}
    assert sb.WORLDS == {"2-3": ("equal", "unequal", "vols"), "2-4": ("equal", "unequal")} and sb.MEANS == (0.0, 0.3, 0.6, 0.9, 1.2)
    assert (sb.UNEQUAL, sb.VOLS, sb.MEMORY, sb.GOOD_NOISES) == (0.2, (0.12, 0.27), 0.90, ("fat", "short", "rebound"))
    assert sb.LADDER == {"open": (95.0, 97.5, 99.0), "indications": (90.0, 95.0, 97.5, 99.0)}
    assert (sb.LIMIT, sb.MIN_ENOUGH, sb.GAIN, sb.TOLERANCE, sb.MARGIN) == ({"open": 0.15, "indications": 0.10}, 1_000, 0.20, 0.005, 0.05)
    assert (sb.N_WORLDS, sb.N_MEASURE, sb.BLOCK, sb.ROOT_SEED) == (20_000, 10_000, 1_000, 20261232)


def test_the_weights_by_a_slow_second_way():
    x = np.random.default_rng(1).normal(0.003, 0.05, (3, sb.WARMUP + 40, 9))
    p, cash = sb.weights("2-3", x), 0
    for w in range(3):
        market = [1.0]
        for m in range(x.shape[1]):
            market.append(market[-1] * (1 + x[w, m].mean()))
        for g in range(40):
            now = sb.WARMUP + g                                                 # the month it trades; market[now] is the last close
            want = np.zeros(9)
            if market[now] > sum(market[now - 9:now + 1]) / 10:
                rise = [math.prod(1 + v for v in x[w, now - 3:now, j]) for j in range(9)]
                want[sorted(range(9), key=lambda j: rise[j])[-3:]] = 1 / 3
            else:
                cash += 1
            assert np.allclose(p[w, g], want)
    assert 10 < cash < 110
    y = x[:, :, :5]
    q = sb.weights("2-4", y)
    assert q.shape == (3, 40, 5) and np.array_equal(q.argmax(axis=2), y[:, sb.WARMUP - 1:-1].argmax(axis=2)) and np.all(q.sum(axis=2) == 1)


def test_the_weights_do_not_see_their_own_month():
    for idea, k in (("2-3", 9), ("2-4", 5)):
        x = np.random.default_rng(2).normal(0.01, 0.03, (20, sb.WARMUP + 30, k))
        y = x.copy()
        y[:, -1] = np.linspace(-0.9, 0.9, k)
        assert np.array_equal(sb.weights(idea, x), sb.weights(idea, y))
        y = x.copy()
        y[:, -2] = np.linspace(0.9, 0.1, k)
        a, b = sb.weights(idea, x), sb.weights(idea, y)
        assert np.array_equal(a[:, :-1], b[:, :-1]) and not np.array_equal(a[:, -1], b[:, -1])


def test_the_crises_last_what_they_should():
    for length in (2, 4, 6, 12):
        n = sb.crisis_month(np.random.default_rng(3), 4000, 300, length)
        assert set(np.unique(n)) == set(range(length + 1))
        assert (n > 0).mean() == pytest.approx(length / (length + 71), abs=0.004)
        assert (n[:, 0] > 0).mean() == pytest.approx(length / (length + 71) + 1 / 72, abs=0.015)       # as in team_bar; it falls in the warm-up
        after = n[:, 1:][(n[:, :-1] > 0) & (n[:, :-1] < length)]
        assert np.array_equal(after, n[:, :-1][(n[:, :-1] > 0) & (n[:, :-1] < length)] + 1)
        assert set(np.unique(n[:, 1:][n[:, :-1] == length])) <= {0, 1}
        assert (n[:, 1:][n[:, :-1] == 0] == 1).mean() == pytest.approx(1 / 72, abs=0.001)
    assert sb.share(6) == pytest.approx(tb.crisis_share())


def test_the_long_run_mean_does_not_depend_on_the_noise():
    for idea in sb.KINDS:
        vol = rh.monthly_vol(sb.KINDS[idea])
        for noise in (*sb.NOISES[idea], "year"):
            for world in sb.WORLDS[idea]:
                if world == "vols":
                    continue
                x = sb.draw(cell(idea, world, noise, 0.6), np.random.default_rng(4), 3000)
                assert np.allclose((x.mean(axis=(0, 1)) / vol)[:] * math.sqrt(12), 0.6, atol=0.05), (idea, noise, world)


def _split(monkeypatch, c, w=3000):
    seen, real = {}, sb.crisis_month
    monkeypatch.setattr(sb, "crisis_month", lambda *a: seen.setdefault("n", real(*a)))
    x = sb.draw(c, np.random.default_rng(5), w)
    monkeypatch.setattr(sb, "crisis_month", real)
    return x, seen["n"]


def test_each_month_of_a_crisis_has_its_mean(monkeypatch):
    for noise in ("long", "short", "rebound", "year"):
        x, n = _split(monkeypatch, cell("2-3", noise=noise))
        calm = np.median(np.abs(x[n == 0] - x[n == 0].mean()))
        for i, want in enumerate(sb.CRISES[noise], 1):
            assert x[n == i].mean() == pytest.approx(want, abs=0.006)
            assert np.median(np.abs(x[n == i] - want)) / calm == pytest.approx(1.5, abs=0.12)                    # all its months shake more
        big = np.median(np.abs(x[n == 1] - sb.CRISES[noise][0])) / np.median(np.abs(x[n == 0] - x[n == 0].mean()))
        assert big == pytest.approx(1.5, abs=0.1)
        c = np.corrcoef(np.clip(x[n == 1] - sb.CRISES[noise][0], -0.25, 0.25).T)
        assert c[np.triu_indices(9, 1)].mean() == pytest.approx(0.8, abs=0.04)
    x, n = _split(monkeypatch, cell("2-4", noise="long"))
    bad = x[n > 0].mean(axis=0)
    assert np.allclose(bad, -0.06 * np.array([0.18, 0.18, 0.07, 0.20, 0.18]) / 0.18, atol=0.006)
    x, n = _split(monkeypatch, cell("2-4", noise="year"))
    assert x[n > 0].mean(axis=0)[2] > 0 and x[n > 0].mean(axis=0)[0] == pytest.approx(-0.04, abs=0.004)
    x, n = _split(monkeypatch, cell("2-4", noise="shelter"))
    assert x[n > 0].mean(axis=0)[2] > 0 and x[n > 0].mean(axis=0)[0] == pytest.approx(-0.06, abs=0.006)
    assert np.median(np.abs(x[n > 0][:, 2])) / np.median(np.abs(x[n == 0][:, 2])) == pytest.approx(1, abs=0.06)
    assert abs(np.corrcoef(np.clip(x[n > 0][:, [0, 2]], -0.2, 0.2).T)[0, 1]) < 0.05


def test_the_markets_are_those_of_the_table():
    x = sb.draw(cell("2-4"), np.random.default_rng(6), 3000)
    assert np.allclose(x.std(axis=(0, 1)) * math.sqrt(12), [0.18, 0.18, 0.07, 0.20, 0.18], rtol=0.06)
    c = np.corrcoef(np.clip(x, -0.2, 0.2).reshape(-1, 5).T)
    assert c[0, 1] == pytest.approx(0.7, abs=0.04) and c[0, 3] == pytest.approx(0.2, abs=0.04) and c[0, 2] == pytest.approx(0, abs=0.04)
    assert (np.abs(x[:, :, 0]) > 4 * 0.18 / math.sqrt(12)).mean() > 10 * 6.3e-5
    x = sb.draw(cell("2-3", "vols"), np.random.default_rng(6), 2000)
    assert np.allclose(x.std(axis=(0, 1))[[0, -1]] * math.sqrt(12), sb.VOLS, rtol=0.08)
    x = sb.draw(cell("2-3", "unequal"), np.random.default_rng(6), 3000)
    m = x.mean(axis=1) / tb.VOL * math.sqrt(12)
    assert math.sqrt(m.std(axis=1, ddof=1).mean() ** 2 - 12 * 0.3 / x.shape[1]) == pytest.approx(sb.UNEQUAL, abs=0.03)


def test_play_gives_the_graded_months(monkeypatch):
    seen, real = {}, sb.weights
    monkeypatch.setattr(sb, "weights", lambda i, x: seen.update(x=x) or real(i, x))
    for idea, t, k in (("2-3", 320, 9), ("2-4", 231, 5)):
        r, p = sb.play(cell(idea), np.random.default_rng(7), 4)
        assert r.shape == p.shape == (4, t, k) and np.array_equal(r, seen["x"][:, 12:])


def test_the_advantage_is_after_costs(monkeypatch):
    monkeypatch.setattr(sb, "BLOCK", 100)
    i = next(j for j, c in enumerate(sb.cells()) if c["idea"] == "2-4")
    g = sb.gaps(i, 1, 200)
    r, p = sb.play(sb.cells()[i], fb.stream(1, i, 1, 1), 100)
    cost = 0.0034 * np.abs(np.diff(p, axis=1, prepend=0)).sum(axis=2)
    want = (tb.sharpe((r * p).sum(axis=2) - cost) - tb.sharpe(fb.basket(r))) * math.sqrt(12)
    assert len(g) == 200 and np.allclose(g[100:], want)


def test_the_good_ones_have_the_advantage_asked(monkeypatch):
    for idea in sb.KINDS:
        i = next(j for j, c in enumerate(sb.cells()) if c["skill"] and c["idea"] == idea)
        amount = sb.find_amount(i, 1, 1000)
        assert amount > 0 and sb.gaps(i, 2, 3000, amount).mean() == pytest.approx(sb.GAIN, abs=0.04)
    x = [sb.draw(cell(skill=True), np.random.default_rng(1), 1500, a) for a in (0.0, 5.0)]
    d = (x[1] - x[0]) / tb.VOL * math.sqrt(12)                                  # the hidden drift alone
    assert d.std() == pytest.approx(5, abs=0.2) and d.mean() == pytest.approx(0, abs=0.1)
    assert np.corrcoef(d[:, 1:].ravel(), d[:, :-1].ravel())[0, 1] == pytest.approx(0.90, abs=0.02)
    assert d[:, 0].std() == pytest.approx(5, abs=0.2) and d[:, 1].std() == pytest.approx(5, abs=0.2)             # it starts in the long run
    monkeypatch.setattr(sb, "gaps", lambda *a: np.array([0.3]))
    with pytest.raises(ValueError):
        sb.find_amount(0, 1, 10)


def test_merit_and_luck():
    assert not sb.earns(row(1, advantage=-0.1)) and sb.earns(row(1, advantage=0.1))
    assert not sb.earns(row(1, advantage=0.003, error=0.002)) and sb.earns(row(1, advantage=0.005, error=0.002))    # in doubt, luck
    assert not sb.earns(row(1, advantage=0.05), 0.05)


def test_the_decision():
    rows = [row(100, idea=i) for i in sb.KINDS] + [row(9_000, idea=i, skill=True, advantage=-0.1) for i in sb.KINDS]
    assert sb.choose(rows) == {i: {"open": 95.0, "indications": 90.0} for i in sb.KINDS}
    merit = row(5_000, noise="long", advantage=0.04)
    assert sb.choose(rows + [merit])["2-3"]["open"] == 95.0                     # to get out of a crisis counts in favour
    assert sb.choose(rows + [merit], sb.MARGIN)["2-3"]["open"] is None and sb.choose(rows + [merit], None)["2-3"]["open"] is None
    assert sb.choose(rows + [row(5_000, noise="long", advantage=0.0)])["2-3"] == {"open": None, "indications": None}
    assert sb.choose(rows + [row(500, enough=999)])["2-3"]["open"] == 95.0 and sb.choose(rows + [row(500, enough=1_000)])["2-3"]["open"] is None
    edge = row(100, idea="2-4", world="unequal")
    edge["passed"]["open"] = {"95.0": 1_600, "97.5": 1_480, "99.0": 1_400}      # 14.8 %: its upper end is over 15 %
    assert sb.choose(rows + [edge])["2-4"] == {"open": 99.0, "indications": 90.0}
    assert sb.choose(rows + [edge], limit=0.10)["2-4"]["open"] is None
    both = row(1_200, idea="2-4", world="unequal")                              # 12 %: enough to practise, not for "indications"
    assert sb.choose(rows + [both])["2-4"] == {"open": 95.0, "indications": None}
    with pytest.raises(ValueError):
        sb.choose([row(5, idea="2-3"), row(5, idea="2-4", advantage=0.3)])
    many, few = row(900, enough=10_000), row(88, enough=1_000)
    assert sb.worst([many, few], "open", 95.0) is few


def test_the_tables_say_what_was_decided():
    rows = [row(100, idea=i) for i in sb.KINDS] + [row(9_000, idea=i, skill=True) for i in sb.KINDS]
    rows += [row(5_000, noise="long", advantage=0.04), row(5, world="vols", enough=10)]
    text = sb.tables(rows)
    assert text.isascii() and "| 2-3 | open | 95 | 15 % | 95 |" in text and "| 2-3 | open | 95 | 95 | none | none |" in text
    assert "| 2-3 | indications | 90 | 10 % | 90 |" in text and "| 2-4 | open | 95 | none | 95 | 95 |" in sb.tables(rows + [row(1_200, idea="2-4", world="unequal")])
    assert "with a change: 2-3 (vols, fat, mean 0.3)." in text
    line = next(x for x in text.splitlines() if x.startswith("| 2-3 | equal, long"))
    assert "+0.040 (0.002) | merit" in line and "| 2-3 | long | +0.040 |" in text
    mixed = [row(100, idea=i) for i in sb.KINDS] + [row(2_000, noise="year", advantage=0.2), row(1_700, world="vols", advantage=0.03)]
    assert "| 2-3 | open | 95 | 95 | none | none |" in sb.tables(mixed) and "| 2-3 | year | +0.200 |" in sb.tables(mixed)
    assert "| 2-3 | open | 95 | 95 | 95 | none |" in sb.tables(mixed[:-1])      # the two last columns are not the same
    assert "| 2-3 | open | 95 | 1.00 (1.21) | equal, fat, mean 0.3 | 90.0 to 90.0 |" in text


def test_run_cell_counts_and_repeats(monkeypatch):
    monkeypatch.setattr(sb, "BLOCK", 100)
    a = sb.run_cell(9, 200, 1, 200)
    assert a == sb.run_cell(9, 200, 1, 200) and a != sb.run_cell(9, 200, 2, 200)
    assert json.loads(json.dumps(a)) == a and (a["worlds"], a["enough"], a["amount"]) == (200, 200, 0)
    g = sb.gaps(9, 1, 200)
    assert a["advantage"] == g.mean() and a["advantage_error"] == pytest.approx(g.std(ddof=1) / math.sqrt(200))
    assert 0.01 < a["yearly_cost"] < 0.05 and 100 < a["median_changes"] < 300


def test_run_cell_asks_for_both_things(monkeypatch):
    seen = []
    x = {"changes": np.array([30, 5, 40, 50, 60]), "enough": np.array([True, False, True, True, True]), "open": np.array([True] * 4 + [False]),
         "indications": np.array([True, True, True, False, False]), "percentile": np.array([95.0, 99.5, 98.0, 99.0, 99.9])}
    monkeypatch.setattr(fb, "grade", lambda r, p, later, n: seen.append((later, n)) or x)
    monkeypatch.setattr(sb, "BLOCK", 5)
    a = sb.run_cell(60, 10, 1, 10)
    assert sb.cells()[60]["idea"] == "2-4" and seen == [(191, 31)] * 2 and a["enough"] == 8 and a["median_changes"] == 40
    assert a["passed"] == {"open": {"95.0": 6, "97.5": 4, "99.0": 2}, "indications": {"90.0": 4, "95.0": 4, "97.5": 2, "99.0": 0}}


def test_blocks_and_stages_have_their_own_worlds(monkeypatch):
    seen, real = [], fb.stream
    monkeypatch.setattr(fb, "stream", lambda *a: seen.append(a) or real(*a))
    monkeypatch.setattr(sb, "BLOCK", 50)
    sb.run_cell(3, 150, 7, 100)
    assert seen == [(7, 3, 1, 0), (7, 3, 1, 1), (7, 3, 2, 0), (7, 3, 2, 1), (7, 3, 2, 2)]


def test_the_skill_is_in_the_count(monkeypatch):
    monkeypatch.setattr(sb, "BLOCK", 200)
    i = next(j for j, c in enumerate(sb.cells()) if c["skill"])
    good = sb.run_cell(i, 200, 1, 400)
    monkeypatch.setattr(sb, "find_amount", lambda *a: 0.0)
    assert good["advantage"] == pytest.approx(0.2, abs=0.002) and good["passed"]["open"]["95.0"] > sb.run_cell(i, 200, 1, 400)["passed"]["open"]["95.0"] + 60


def test_the_whole_window_asks_for_nothing_more():
    """2-3 has no later window: with the whole one, that condition is already in the others (S4)."""
    r, p = sb.play(cell(noise="long", mean=0.9), np.random.default_rng(8), 400)
    g = fb.grade(r, p, 320, 31)
    assert g["indications"].any() and np.all(g["open"][g["indications"]])
    assert not np.array_equal(g["indications"], fb.grade(r, p, 60, 31)["indications"])


def test_the_runner_refuses_and_saves_the_cases_first(monkeypatch, tmp_path):
    monkeypatch.setattr(rpm, "check_repo", lambda *a: "x")
    monkeypatch.setattr(rs, "OUT", tmp_path)
    with pytest.raises(rpm.RunRefused):
        rs.main(["--expected-head", "0" * 40])
    with pytest.raises(SystemExit):
        rs.main([])
    monkeypatch.setattr(rs, "OUT", tmp_path / "out")
    monkeypatch.setattr(rs, "run_all", lambda *a: [row(1)])
    monkeypatch.setattr(sb, "choose", lambda *a: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        rs.main(["--expected-head", "0" * 40])
    assert json.loads((tmp_path / "out" / "cases.json").read_text())["cases"][0]["worlds"] == 20_000
    assert "scipy" in json.loads((tmp_path / "out" / "run.json").read_text())["versions"]


def test_the_runner_uses_the_sizes_of_the_design(monkeypatch, tmp_path):
    seen, rows = [], [row(100, idea=i) for i in sb.KINDS] + [row(1_200, idea="2-4", world="unequal")]              # 12 %: 10 and 15 % differ
    monkeypatch.setattr(rpm, "check_repo", lambda *a: "x")
    monkeypatch.setattr(rs, "OUT", tmp_path / "out")
    monkeypatch.setattr(rs, "run_all", lambda *a: seen.append(a) or rows)
    assert rs.main(["--smoke"]) == 0 and rs.main(["--expected-head", "0" * 40, "--workers", "3"]) == 0
    assert seen == [(200, 100, 1, 4), (20_000, 10_000, 20261232, 3)]
    d = json.loads((tmp_path / "out" / "decision.json").read_text())
    assert d["limit"] == {"open": 0.15, "indications": 0.10} and d["choice"]["2-4"]["open"] == 95.0 and d["for_information"]["limit_10"]["2-4"]["open"] is None
    assert d["choice"] == sb.choose(rows) and set(d["for_information"]) == {"limit_10", "margin", "every_world"}
    assert (tmp_path / "out" / "tables.md").read_text() == sb.tables(rows)
