"""Tests of the study of rules that buy what fell (synthetic data only)."""

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

from src import fallen_bar as fb
from src import rehearsal as rh
from src import team_bar as tb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_fallen_bar as rf  # noqa: E402
import run_power_map as rpm  # noqa: E402


def cell(idea="6-12", signal=(0.97, 0.9), noise="fat", mean=0.3, skill=False):
    return dict(idea=idea, signal=signal, noise=noise, mean=mean, skill=skill)


def row(k, n=20_000, enough=10_000, **c):
    passed = {g: {str(q): [k, k] for q in fb.LADDER[g]} for g in fb.LADDER}
    return {**cell(**c), "worlds": n, "enough": enough, "passed": passed}


def test_the_numbers_of_the_design():
    c = fb.cells()
    assert len(c) == 88 and sum(x["skill"] for x in c) == 8
    assert sum(x["idea"] == "6-12" and not x["skill"] for x in c) == 56
    assert fb.IDEAS == {"6-12": (394, 299, 1, 31), "2-7": (267, 203, 16, 31)}
    assert fb.LADDER == {"open": (95.0, 97.5, 99.0), "indications": (90.0, 95.0, 97.5, 99.0)}
    assert fb.N_WORLDS == {"6-12": 60_000, "2-7": 20_000} and fb.MIN_ENOUGH == 1_000
    assert (fb.LIMIT, fb.DSR, fb.PAST, fb.LOOK, fb.PARTS, fb.PICKS) == (0.10, {"open": 0.5, "indications": 0.8}, 372, 54, 36, 5)


def test_threshold_is_the_linear_percentile():
    s = np.random.default_rng(3).standard_normal((5, 80))
    got = fb.above_threshold(s, 30)
    want = np.stack([s[:, i] > np.percentile(s[:, :i + 1], 10, axis=1) for i in range(30, 80)], axis=1)
    assert np.array_equal(got, want) and got.shape == (5, 50)


def test_parts_by_a_slow_second_way():
    months, k = 9, 16
    x = np.random.default_rng(4).normal(0, 0.05, (2, fb.LOOK + fb.PARTS - 1 + months, k))
    p = fb.parts_held(x)
    assert p.shape == (2, months, k) and np.allclose(p.sum(axis=2), 1)
    for w in range(2):
        for g in range(months):
            want, now = np.zeros(k), fb.LOOK + fb.PARTS - 1 + g                 # the month it trades
            for age in range(fb.PARTS):
                bought = now - age
                past = np.prod(1 + x[w, bought - fb.LOOK:bought], axis=0)
                want[np.argsort(past)[:5]] += 1 / 180
            assert np.allclose(p[w, g], want)


def test_the_weights_do_not_see_their_own_month():
    x = np.random.default_rng(5).normal(0, 0.05, (1, fb.LOOK + fb.PARTS - 1 + 6, 16))
    y = x.copy()
    y[:, -1] = np.linspace(-0.9, 0.9, 16)
    assert np.array_equal(fb.parts_held(x), fb.parts_held(y))
    y = x.copy()
    y[:, -2, :] = np.linspace(-0.9, 0.9, 16)
    a, b = fb.parts_held(x), fb.parts_held(y)
    assert np.array_equal(a[:, :-1], b[:, :-1]) and not np.array_equal(a[:, -1], b[:, -1])


def _signal(monkeypatch, c, w=400, seed=6):
    seen = {}
    real = fb.above_threshold
    monkeypatch.setattr(fb, "above_threshold", lambda s, first: seen.update(s=s) or real(s, first))
    r, p, lift = fb.draw(c, np.random.default_rng(seed), w)
    return seen["s"], r, p, lift


def test_the_signal_moves_against_the_month_before_the_trade(monkeypatch):
    for memory, against in ((0.97, 0.9), (0.90, 0.5), (0.97, 0.0)):
        s, r, p, _ = _signal(monkeypatch, cell(signal=(memory, against)))
        news = (s[:, 1:] - memory * s[:, :-1])[:, fb.PAST:]                     # news of the decisions that trade graded months 1, 2, ...
        assert np.corrcoef(news.ravel(), r[:, :-1].ravel())[0, 1] == pytest.approx(-against, abs=0.03)
        assert np.corrcoef(news.ravel(), r[:, 1:].ravel())[0, 1] == pytest.approx(0, abs=0.03)
        assert s.std() == pytest.approx(1, abs=0.06) and p.shape == (400, 394, 1)
        want = s[:, fb.PAST:] > np.stack([np.percentile(s[:, :i + 1], 10, axis=1) for i in range(fb.PAST, s.shape[1])], axis=1)
        assert np.array_equal(p[:, :, 0], want)


def test_worlds_have_what_was_asked():
    for noise in fb.NOISES:
        r, _, _ = fb.draw(cell("2-7", "equal", noise, 0.6), np.random.default_rng(1), 1500)
        assert r.mean() / tb.VOL * math.sqrt(12) == pytest.approx(0.6, abs=0.1)
        r, _, _ = fb.draw(cell(noise=noise, mean=0.6), np.random.default_rng(1), 3000)
        assert r.mean() / tb.VOL * math.sqrt(12) == pytest.approx(0.6, abs=0.06)
    r, _, _ = fb.draw(cell("2-7", "equal"), np.random.default_rng(2), 1000)
    c = np.corrcoef(np.clip(r, -0.2, 0.2).reshape(-1, 16).T)
    assert c[np.triu_indices(16, 1)].mean() == pytest.approx(0.7, abs=0.04)
    r, _, _ = fb.draw(cell("2-7", "vols"), np.random.default_rng(2), 1000)
    assert np.allclose(r.std(axis=(0, 1))[[0, -1]] * math.sqrt(12), fb.VOLS, rtol=0.08)
    r, _, _ = fb.draw(cell("2-7", "unequal"), np.random.default_rng(2), 2000)
    m = r.mean(axis=1) / tb.VOL * math.sqrt(12)
    gap = m.std(axis=1, ddof=1).mean() ** 2 - 12 * 0.3 / 267                    # what the noise alone would give is taken out
    assert math.sqrt(gap) == pytest.approx(fb.UNEQUAL, abs=0.03)


def test_the_grade_is_that_of_the_rehearsals():
    """One market: the code of the rehearsals, already reviewed, gives the same two grades at the percentiles of today."""
    c = cell(signal=(0.90, 0.9), skill=True)
    r, p, lift = fb.draw(c, np.random.default_rng(8), 300)
    r = np.maximum(r + 2.0 * lift, tb.RETURN_FLOOR)
    g = fb.grade(r, p, 299, 31)
    case = rh.idea_case(rh.Idea(1, 394, (("A", "broad stocks"),), 299))
    want = rh.grade(case, r, p, 31)
    assert np.array_equal(g["open"] & g["enough"] & (g["percentile"] >= 95), want["open"])
    assert np.array_equal(g["indications"] & g["enough"] & (g["percentile"] >= 90), want["today"])
    assert 0 < want["open"].sum() < 300 and 0 < want["today"].sum() < want["open"].sum() + want["only_changes"].sum()


def test_the_grade_with_sixteen_markets():
    c = cell("2-7", "equal", skill=True)
    r, p, lift = fb.draw(c, np.random.default_rng(9), 120)
    r = np.maximum(r + 0.5 * lift, tb.RETURN_FLOOR)
    g = fb.grade(r, p, 203, 35)
    case = rh.idea_case(rh.Idea(1, 267, tuple((str(i), "broad stocks") for i in range(16)), 203))
    want = rh.grade(case, r, p, 35)
    assert np.array_equal(g["open"] & g["enough"] & (g["percentile"] >= 95), want["open"])
    assert np.array_equal(g["indications"] & g["enough"] & (g["percentile"] >= 90), want["today"])
    assert want["open"].any()


def test_the_good_ones_have_the_advantage_asked():
    i = next(j for j, c in enumerate(fb.cells()) if c["skill"] and c["idea"] == "2-7")
    amount = fb.find_amount(i, 1, 1000)
    r, p, lift = fb.draw(fb.cells()[i], np.random.default_rng(10), 2000)
    assert np.allclose(lift.sum(axis=2), 0)                                     # it takes from some markets what it gives to others
    r = np.maximum(r + amount * lift, tb.RETURN_FLOOR)
    gap = (tb.sharpe((r * p).sum(axis=2) - fb.costs(p)) - tb.sharpe(fb.basket(r))).mean() * math.sqrt(12)
    assert gap == pytest.approx(fb.GAIN, abs=0.02)


def test_the_rate_uses_the_worlds_with_30_changes_and_the_upper_end():
    p, high = fb.rate(row(900), "open", 95.0)
    assert p == 0.09 and high == pytest.approx(0.0958, abs=1e-3)


def test_the_decision():
    good = [row(9_000, idea=i, skill=True) for i in fb.IDEAS]
    rows = good + [row(100, idea="6-12"), row(100, idea="2-7", signal="equal")]
    assert fb.choose(rows)["6-12"] == {"open": 95.0, "indications": 90.0}
    rows[-1]["passed"]["open"] = {"95.0": [1_200, 0], "97.5": [980, 0], "99.0": [900, 0]}      # 9.8 %: its upper end is over 10 %
    rows[-1]["passed"]["indications"] = {str(q): [2_000, 0] for q in fb.LADDER["indications"]}
    assert fb.choose(rows)["2-7"] == {"open": 99.0, "indications": None}
    few = row(500, enough=999)
    assert fb.choose(rows + [few])["6-12"]["open"] == 95.0                      # too few worlds to decide
    assert fb.choose(rows + [row(500, enough=1_000)])["6-12"]["open"] is None
    with pytest.raises(ValueError):
        fb.choose(good + [few, rows[-1]])
    text = fb.tables(rows)
    assert text.isascii() and "| 2-7 | indications | 90 | none |" in text


def test_run_cell_counts_and_repeats(monkeypatch):
    monkeypatch.setattr(fb, "BLOCK", 100)
    a = fb.run_cell(18, 200, 1)
    assert a == fb.run_cell(18, 200, 1) and a != fb.run_cell(18, 200, 2)
    assert json.loads(json.dumps(a)) == a and a["worlds"] == 200 and a["amount"] == 0
    for name, steps in fb.LADDER.items():
        counts = [a["passed"][name][str(q)] for q in steps]
        assert all(x[0] <= x[1] and x[0] <= a["enough"] for x in counts) and counts == sorted(counts, reverse=True)


def test_the_runner_refuses(monkeypatch, tmp_path):
    monkeypatch.setattr(rpm, "check_repo", lambda *a: "x")
    monkeypatch.setattr(rf, "OUT", tmp_path)
    with pytest.raises(rpm.RunRefused):
        rf.main(["--expected-head", "0" * 40])
    with pytest.raises(SystemExit):
        rf.main([])


def test_the_basket_pays_its_first_purchase():
    assert np.allclose(fb.basket(np.array([[[0.02, 0.04], [0.0, 0.02]]])), [[0.03 - 0.0034, 0.01]])


def test_the_returns_of_2_7_are_those_of_the_graded_months(monkeypatch):
    seen, real = {}, fb.parts_held
    monkeypatch.setattr(fb, "parts_held", lambda x: seen.update(x=x) or real(x))
    r, p, _ = fb.draw(cell("2-7", "vols"), np.random.default_rng(3), 5)
    assert np.array_equal(r, seen["x"][:, fb.LOOK + fb.PARTS - 1:]) and p.shape == r.shape == (5, 267, 16)


def test_each_condition_of_the_grade_counts(monkeypatch):
    """A market that rises a lot. World 0: out in good months, below its basket. World 1: out in the bad months of the first half
    only and in good ones later, so it beats its basket in the whole window and not in the later one. World 2: out in bad months."""
    t, later = 240, 120
    x = np.where(np.arange(t) % 4 == 0, -0.01, 0.03) + 0.002 * np.sin(np.arange(t))
    r = np.repeat(x[None, :, None], 3, axis=0)
    p = np.ones((3, t, 1))
    p[0, 1::4] = 0
    p[1, :later:4], p[1, later + 1::24] = 0, 0
    p[2, ::4] = 0
    lines, real = [], tb.dsr_line
    monkeypatch.setattr(tb, "dsr_line", lambda q, n: lines.append((q, n)) or real(q, n))
    g = fb.grade(r, p, later, 31)
    assert lines == [(0.5, 31), (0.8, 31)]
    assert g["open"].tolist() == [False, True, True] and g["indications"].tolist() == [False, False, True]


def test_run_cell_asks_for_both_things(monkeypatch):
    yes = np.array([True, True, True, True, False])
    monkeypatch.setattr(fb, "grade", lambda *a: {"enough": np.array([True, False, True, True, True]), "open": yes, "indications": yes,
                                                 "percentile": np.array([96.0, 99.5, 98.0, 99.0, 99.9])})
    a = fb.run_cell(18, 5, 1)
    assert a["enough"] == 4
    assert a["passed"]["open"] == {"95.0": [3, 4], "97.5": [2, 3], "99.0": [1, 2]}
