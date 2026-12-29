"""Tests of the rehearsals of Phase 9, M5 (synthetic data only)."""

import inspect
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from src import rehearsal as rh
from src import team_bar as tb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_power_map as rpm  # noqa: E402
import run_rehearsals as rr  # noqa: E402

STOCK, BOND, GOLD, FX, SMALL = "broad stocks", "government bonds", "gold and commodities", "currencies", "small stocks"


def idea(*kinds, number=1, months=225, later=155, weights=None):
    return rh.Idea(number, months, tuple((f"m{i}", k) for i, k in enumerate(kinds)), later, weights)


# --- The plan and the note -------------------------------------------------------------------------------
def test_table_and_grid_are_those_of_the_plan():
    assert rh.ROWS == {STOCK: (0.18, 0.7, 4, 0.0034), SMALL: (0.25, 0.6, 4, 0.0068), BOND: (0.07, 0.6, 6, 0.0034),
                       GOLD: (0.20, 0.3, 5, 0.0034), FX: (0.09, 0.4, 5, 0.0034)}
    assert rh.GRID == (0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60)
    assert (rh.ROOT_SEED, rh.N_COUNT, rh.N_FIND, rh.BLOCK) == (20261229, 20_000, 10_000, 1_000)
    assert "Coins" not in rh.ROWS and "coins" not in rh.ROWS


def test_correlation_by_hand():
    c = rh.correlation((STOCK, STOCK, SMALL, BOND, BOND, GOLD, FX))
    assert np.allclose(c[0], [1, 0.7, 0.6, 0, 0, 0.2, 0.2])
    assert np.allclose(c[3], [0, 0, 0, 1, 0.6, 0, 0])
    assert np.allclose(c, c.T) and np.linalg.eigvalsh(c).min() > 0


def test_season_probability_depends_on_the_number_of_markets():
    assert [leg.switch for leg in rh.idea_case(idea(STOCK)).legs] == [0.20]
    assert [leg.switch for leg in rh.idea_case(idea(STOCK, BOND)).legs] == [0.10, 0.10]


def test_what_waits_or_is_wrong_is_refused():
    for bad in (idea("coins"), idea(STOCK, months=119, later=None), idea(STOCK, later=119), idea(STOCK, later=226),
                idea(STOCK, BOND, weights=(0.6, 0.6)), idea(STOCK, BOND, weights=(1.0,)), idea(STOCK, number=101),
                rh.Idea(1, 225, (("a", STOCK), ("a", STOCK)))):
        with pytest.raises(ValueError):
            rh.idea_case(bad)
    assert rh.idea_case(idea(STOCK, later=225)).later == 225       # every month may come after the study


# --- Invented markets ------------------------------------------------------------------------------------
def test_long_run_mean_volatility_and_tails():
    case = rh.idea_case(idea(STOCK, BOND, months=360, later=None))
    r, _ = rh.draw(case, np.random.default_rng(3), 6000)
    vol = rh.monthly_vol(case.kinds)
    assert np.allclose(r.mean(axis=(0, 1)) / vol * math.sqrt(12), 0.3, atol=0.03)
    # variance: calm 1, crisis 1.5^2, and the gap between the two means
    f, low = tb.crisis_share(), rh.CRISIS_IN_VOLS
    calm = (0.3 / math.sqrt(12) - f * low) / (1 - f)
    want = math.sqrt((1 - f) + f * 2.25 + f * (1 - f) * (calm - low) ** 2)
    assert np.allclose(r.std(axis=(0, 1)) / vol, want, rtol=0.03)


def test_crisis_is_in_proportion_to_the_volatility():
    vol = rh.monthly_vol((STOCK, BOND))
    assert np.allclose(rh.CRISIS_IN_VOLS * vol, [-0.06, -0.06 * 7 / 18])


def test_correlations_calm_and_in_a_crisis(monkeypatch):
    # with 6 degrees of freedom the sample correlation is stable enough
    monkeypatch.setitem(rh.ROWS, STOCK, (0.18, 0.7, 6, 0.0034))
    case = rh.idea_case(idea(STOCK, STOCK, BOND, months=240, later=None))
    for crisis, want in ((False, (0.7, 0.0)), (True, (0.8, 0.8))):
        monkeypatch.setattr(tb, "crisis_path", lambda rng, w, t, c=crisis: np.full((w, t), c))
        r, _ = rh.draw(case, np.random.default_rng(5), 1500)
        c = np.corrcoef(r.reshape(-1, 3).T)
        assert np.allclose((c[0, 1], c[0, 2]), want, atol=0.03)


def test_extreme_months_are_shared():
    case = rh.idea_case(idea(STOCK, BOND, months=240, later=None))
    r, _ = rh.draw(case, np.random.default_rng(6), 2000)
    a, b = (np.abs(r[:, :, i]).ravel() for i in (0, 1))
    assert np.corrcoef(np.minimum(a, np.quantile(a, 0.99)), np.minimum(b, np.quantile(b, 0.99)))[0, 1] > 0.05


# --- Accounts, by hand -----------------------------------------------------------------------------------
def test_weights_costs_and_push_by_hand():
    a = rh.Idea(1, 225, (("x", STOCK),), 155)
    b = rh.Idea(2, 225, (("x", STOCK), ("y", SMALL)), 155, (0.5, 0.25))
    case = rh.team_case(101, (a, b), (0.4, 0.6), 225, 155)
    assert case.kinds == (STOCK, SMALL)
    assert [(g.market, round(g.weight, 4), g.switch, g.member) for g in case.legs] == [(0, 0.4, 0.2, 0), (0, 0.3, 0.1, 1), (1, 0.15, 0.1, 1)]
    good = np.array([[[1, 0, 1], [0, 1, 1], [0, 0, 0]]], dtype=bool)
    p = rh.held_weights(case, good)
    assert np.allclose(p, [[[0.4, 0.15], [0.3, 0.15], [0, 0]]])
    # month 2: the two members trade the same market in opposite directions, and only the net change pays
    assert np.allclose(rh.costs(case, p), [[0.4 * 0.0034 + 0.15 * 0.0068, 0.1 * 0.0034, 0.3 * 0.0034 + 0.15 * 0.0068]])
    unit = rh.monthly_vol(case.kinds) / math.sqrt(12)
    assert np.allclose(rh.push(case, good, (1.0, 0.5))[0], np.array([[0.5, 0.5], [-0.5, 0.5], [-1.5, -0.5]]) * unit)
    r = np.array([[[0.10, 0.02], [0.0, 0.04], [-0.10, 0.0]]])
    assert np.allclose(rh.basket_returns(case, r), [[0.073 - 0.7 * 0.0034 - 0.15 * 0.0068, 0.006, -0.07]])


def test_percentile_against_a_slow_count():
    rng = np.random.default_rng(8)
    case = rh.idea_case(idea(STOCK, BOND, months=130, later=None))
    r, good = rh.draw(case, rng, 3)
    p = rh.held_weights(case, good)
    cost = rh.costs(case, p)
    own = tb.sharpe((r * p).sum(axis=2) - cost)
    for w in range(3):
        below = []
        for h in range(12, 130 - 12):
            x = [sum(p[w, (m - h) % 130, k] * r[w, m, k] for k in range(2)) - cost[w, (m - h) % 130] for m in range(130)]
            below.append(np.mean(x) / np.std(x, ddof=1) < own[w])
        assert rh.percentile(r, p, cost, own)[w] == pytest.approx(100 * np.mean(below))


def test_grade_agrees_with_the_study_of_m1():
    """One market of 18 %: the same worlds graded by the code of M1, which its reviewer repeated."""
    case = rh.idea_case(idea(STOCK))
    r, good = rh.draw(case, np.random.default_rng(9), 600)
    r = np.maximum(r + rh.push(case, good, (0.6,)), -0.99)
    got, old = rh.grade(case, r, rh.held_weights(case, good), 30), tb.grade(r, good)
    assert np.array_equal(got["open"], tb.passes(old, (0.50, 95.0, False), 30))
    assert np.array_equal(got["today"], tb.passes(old, (0.80, 90.0, True), 30))
    assert 60 < got["open"].sum() < 500 and got["today"].sum() > 30


def test_a_team_of_four_agrees_with_m1_and_asks_95_today():
    ideas = tuple(rh.Idea(i, 225, ((f"m{i}", STOCK),), 155) for i in range(1, 5))
    case = rh.team_case(101, ideas, (0.25,) * 4, 225, 155)
    r, good = rh.draw(case, np.random.default_rng(10), 600)
    r = np.maximum(r + rh.push(case, good, (0.35,) * 4), -0.99)
    got, old = rh.grade(case, r, rh.held_weights(case, good), 34), tb.grade(r, good)
    assert np.array_equal(got["open"], tb.passes(old, (0.50, 95.0, False), 34))
    assert np.array_equal(got["today"], tb.passes(old, (0.80, 95.0, True), 34))
    assert not np.array_equal(got["today"], tb.passes(old, (0.80, 90.0, True), 34))


def test_smallest_n_of_the_open_door_and_no_later_window():
    case = rh.idea_case(idea(STOCK, later=None))
    r, good = rh.draw(case, np.random.default_rng(11), 400)
    r, p = r + rh.push(case, good, (0.5,)), rh.held_weights(case, good)
    a, b, c = (rh.grade(case, r, p, n) for n in (2, 26, 200))
    assert a["today"] is None
    assert np.array_equal(a["open"], b["open"]) and c["open"].sum() < b["open"].sum()


def test_a_later_window_as_long_as_the_whole_one_adds_nothing():
    r, good = rh.draw(rh.idea_case(idea(STOCK)), np.random.default_rng(14), 400)
    whole, part = (rh.idea_case(idea(STOCK, later=n)) for n in (225, 155))
    r, p = r + rh.push(whole, good, (0.6,)), rh.held_weights(whole, good)
    a, b = rh.grade(whole, r, p, 29)["today"], rh.grade(part, r, p, 29)["today"]
    assert not (b & ~a).any() and a.sum() > b.sum() > 0            # the basket is already beaten in the whole window


def test_only_changes_counts_the_worlds_that_miss_nothing_else(monkeypatch):
    case = rh.idea_case(idea(GOLD, months=144, later=120))
    r, good = rh.draw(case, np.random.default_rng(12), 500)
    r, p = r + rh.push(case, good, (1.2,)), rh.held_weights(case, good)
    g = rh.grade(case, r, p, 30)
    assert g["only_changes"].any() and not (g["only_changes"] & g["open"]).any()
    monkeypatch.setattr(tb, "MIN_CHANGES", 0)
    assert np.array_equal(rh.grade(case, r, p, 30)["open"], g["open"] | g["only_changes"])


def test_each_condition_alone_against_a_slow_grade(monkeypatch):
    """With the DSR and the percentile open, the other conditions decide. Each one has to decide some world."""
    monkeypatch.setattr(rh, "percentile", lambda r, *a: np.full(len(r), 100.0))
    monkeypatch.setattr(tb, "dsr_line", lambda q, n: -1e9)
    for kind in (SMALL, GOLD):                                     # dear enough for the costs x 2 to decide alone
        monkeypatch.setitem(rh.ROWS, kind, (*rh.ROWS[kind][:3], 0.03))
    case = rh.idea_case(idea(SMALL, GOLD, months=126, later=120))
    r, good = rh.draw(case, np.random.default_rng(13), 3000)
    r[1500:] += rh.push(case, good, (0.8,))[1500:] - 0.008         # half of the worlds: poor markets and a rule with skill
    r[:1500] += 0.02                                               # the other half: rich markets
    p = rh.held_weights(case, good)
    cost = rh.costs(case, p)
    got, alone = rh.grade(case, r, p, 30), {}

    def s(x):
        return np.mean(x) / np.std(x, ddof=1)
    for w in range(3000):
        net, base = (r[w] * p[w]).sum(axis=1) - cost[w], rh.basket_returns(case, r[w:w + 1])[0]
        years = [net[i:i + 12] for i in range(0, 120, 12)]
        gone = max(range(10), key=lambda i: np.prod(1 + years[i]))
        held = [tuple(x > 0) for x in p[w]]
        ok = {"basket": s(net) > s(base), "costs": s(net - cost[w]) > 0,
              "best": sum(x.sum() for i, x in enumerate(years) if i != gone) > 0,
              "changes": sum(x != y for x, y in zip(held, [(False, False), *held])) >= 30, "later": s(net[-120:]) > s(base[-120:])}
        assert got["open"][w] == all(ok[x] for x in ("basket", "costs", "best", "changes"))
        assert got["today"][w] == all(ok.values())
        if sum(ok.values()) == 4:
            name = next(x for x in ok if not ok[x])
            alone[name] = alone.get(name, 0) + 1
    assert set(alone) == {"basket", "costs", "best", "changes", "later"}


# --- The amount and the count ----------------------------------------------------------------------------
def test_the_amount_gives_the_advantage_in_worlds_not_used_to_find_it():
    case = rh.idea_case(idea(STOCK, BOND, GOLD))
    found = rh.find_amounts(case, (0.0, 0.1, 0.4), 5, 3000)
    assert 0 < found[0.0] < found[0.1] < found[0.4]
    gaps = sum(rh.measured_gaps(case, list(found.values()), rh.stream(5, 1, rh.COUNT, j), 1000) for j in range(4)) / 4000
    assert np.allclose(gaps, [0.0, 0.1, 0.4], atol=0.02)


def test_moments_give_the_same_difference_as_the_accounts():
    case = rh.idea_case(idea(BOND, BOND))                          # bonds never touch the floor
    m = rh._moments(case, rh.stream(5, 1, 1, 0), 300)
    slow = rh.measured_gaps(case, [0.0, 0.5, 3.0], rh.stream(5, 1, 1, 0), 300) / 300
    assert np.allclose([rh._gap(m, x) for x in (0.0, 0.5, 3.0)], slow, atol=1e-10)


def test_finding_and_counting_use_different_streams(monkeypatch):
    seen, real = [], rh.stream
    monkeypatch.setattr(rh, "stream", lambda *a: seen.append(a) or real(*a))
    case = rh.idea_case(idea(BOND, number=4))
    rh.find_amounts(case, (0.1,), 5, 300, 200)
    found, seen = set(seen), seen.clear() or seen
    rh.count(case, [(0.5,)], 30, 5, 300, block=200)
    assert found == {(5, 4, 1, 0), (5, 4, 1, 1)} and seen == [(5, 4, 2, 0), (5, 4, 2, 1)]


def test_streams_differ_by_number_stage_and_block():
    first = {rh.stream(*x).random() for x in ((1, 1, 1, 0), (2, 1, 1, 0), (1, 2, 1, 0), (1, 1, 2, 0), (1, 1, 1, 1))}
    assert len(first) == 5


def test_count_does_not_depend_on_the_mapper_and_grows_with_the_amount():
    case = rh.idea_case(idea(STOCK))
    a = rh.count(case, [(0.3,), (0.9,)], 30, 3, 700, 300)
    b = rh.count(case, [(0.3,), (0.9,)], 30, 3, 700, 300, mapper=lambda f, *x: reversed([f(*y) for y in reversed(list(zip(*x)))]))
    assert a == b and a[0]["open"] < a[1]["open"] and a[1]["today"] <= a[1]["open"]


def test_known_answer_of_the_note():
    """E8, one stock market with 19 years, advantage of 0.20: 41 % by the open door and 22 % by today's grade."""
    case = rh.idea_case(idea(STOCK))
    got = rh.count(case, [(rh.find_amounts(case, (0.2,), 1, 4000)[0.2],)], 30, 1, 4000)[0]
    assert got["open"] == pytest.approx(0.41, abs=0.04) and got["today"] == pytest.approx(0.22, abs=0.04)


# --- Value used, teams and queue -------------------------------------------------------------------------
def test_the_same_value_orders_every_idea(monkeypatch):
    monkeypatch.setattr(rh, "find_amounts", lambda c, targets, root, n: {t: t for t in targets})
    monkeypatch.setattr(rh, "count", lambda c, amounts, *a, **k: [{"open": x[0] / 2} for x in amounts])
    out = rh.rehearse_idea(idea(STOCK), 29)
    assert rh.COMMON_VALUE == out["value"] == 0.20 and out["share"] == pytest.approx(0.10)
    assert [row["advantage"] for row in out["grid"]] == list(rh.GRID) and out["n_trials"] == 29


def test_team_uses_the_amounts_of_its_members_with_its_months(monkeypatch):
    ideas = (rh.Idea(1, 360, (("x", STOCK),), 248), rh.Idea(7, 225, (("x", STOCK), ("y", BOND)), 155))
    case = rh.team_case(102, ideas, (0.5, 0.5), 225, 155)
    asked, sets = [], []

    def find(c, targets, root, n):
        asked.append((c.number, c.months, len(c.legs), targets))
        return {t: 100 * c.number + t for t in targets}
    monkeypatch.setattr(rh, "find_amounts", find)
    monkeypatch.setattr(rh, "count", lambda c, amounts, *a, **k: sets.extend(amounts) or [{"open": x[0] - 100} for x in amounts])
    out = rh.rehearse_team(case, ideas, 40)
    assert asked == [(1, 225, 1, rh.GRID), (7, 225, 2, rh.GRID)]
    assert sets[0] == (100.05, 700.05) and sets[3] == (100.2, 700.2) and len(sets) == 12
    assert out["value"] == 0.2 and out["members"] == [1, 7] and out["share"] == pytest.approx(0.2)


def test_wrong_teams_are_refused():
    a, b = idea(STOCK), idea(BOND, number=2)                       # both call their market "m0", with two kinds
    c = rh.Idea(3, 200, (("z", GOLD),), 130)
    for args in ((101, (a, b), (0.5, 0.5), 225), (101, (a, c), (0.5, 0.5), 225), (100, (a, c), (0.5, 0.5), 200),
                 (101, (a, a), (0.5, 0.5), 225), (101, (a, c), (0.8, 0.5), 200), (101, (a,), (1.0,), 200)):
        with pytest.raises(ValueError):
            rh.team_case(*args)


def test_queue_order():
    rows = [dict(number=1, share=0.404, months=225), dict(number=2, share=0.0, months=119), dict(number=3, share=0.396, months=360),
            dict(number=4, share=0.41, months=120), dict(number=5, share=0.404, months=225), dict(number=6, share=0.0, months=120)]
    assert rh.queue(rows) == [4, 3, 1, 5, 6, 2]


# --- Runner ----------------------------------------------------------------------------------------------
def settings():
    one = dict(number=1, name="a", months=225, later=155, markets=[["x", STOCK]], weights=None, n_trials=30)
    two = {**one, "number": 2, "name": "b", "markets": [["y", BOND], ["z", GOLD]], "later": None, "weights": [0.7, 0.2]}
    team = dict(number=101, name="t", members=[1, 2], shares=[0.5, 0.5], months=225, later=155, n_trials=33)
    return {"ideas": [one, two], "teams": [team]}


def test_runner_rehearses_each_one_once(monkeypatch, tmp_path):
    monkeypatch.setattr(rr, "SETTINGS", tmp_path / "s.json")
    monkeypatch.setattr(rr, "OUT", tmp_path / "out")
    monkeypatch.setattr(rpm, "check_repo", lambda root, head: head)
    monkeypatch.setattr(rh, "rehearse_idea", lambda i, *a, **k: {"number": i.number, "args": a})
    monkeypatch.setattr(rh, "rehearse_team", lambda c, i, *a, **k: {"number": c.number, "args": a})
    rr.SETTINGS.write_text(json.dumps(settings()), encoding="utf-8")
    assert rr.main(["--expected-head", "h", "--workers", "1"]) == 0
    saved = {p.name: json.loads(p.read_text(encoding="utf-8")) for p in rr.OUT.iterdir()}
    assert sorted(saved) == ["001.json", "002.json", "101.json"]
    assert saved["101.json"]["result"] == {"number": 101, "args": [33]} and saved["001.json"]["run"]["commit"] == "h"
    monkeypatch.setattr(rh, "rehearse_idea", lambda *a, **k: pytest.fail("repeated"))
    monkeypatch.setattr(rh, "rehearse_team", lambda *a, **k: pytest.fail("repeated"))
    assert rr.main(["--expected-head", "h", "--workers", "1"]) == 0


@pytest.fixture
def runner(monkeypatch, tmp_path):
    """The runner on a temporary folder, with quick false rehearsals that note what they are asked."""
    calls = []

    def false(kind, number, months, a, k):
        calls.append((kind, number, a, k))
        share = {1: 0.40, 2: 0.4999, 101: 0.50}[number]
        grid = [{"advantage": g, "open": share, "today": None if number == 2 else round(g + 0.05, 2)} for g in rh.GRID]
        out = {"number": number, "months": months, "n_trials": a[0], "value": 0.2, "share": share, "grid": grid}
        return out if kind == "idea" else {**out, "members": [1, 2]}
    monkeypatch.setattr(rr, "SETTINGS", tmp_path / "s.json")
    monkeypatch.setattr(rr, "OUT", tmp_path / "out")
    monkeypatch.setattr(rh, "rehearse_idea", lambda i, *a, **k: false("idea", i.number, i.months, (*a, i), k))
    monkeypatch.setattr(rh, "rehearse_team", lambda c, i, *a, **k: false("team", c.number, c.months, (*a, i), k))
    rr.SETTINGS.write_text(json.dumps(settings()), encoding="utf-8")
    return calls


RUN = ["--expected-head", "h", "--workers", "1"]


def test_runner_passes_the_settings_and_no_size_or_seed(monkeypatch, runner):
    monkeypatch.setattr(rpm, "check_repo", lambda root, head: head)
    assert rr.main(RUN) == 0
    a = rh.Idea(1, 225, (("x", STOCK),), 155)
    b = rh.Idea(2, 225, (("y", BOND), ("z", GOLD)), None, (0.7, 0.2))
    assert [c[:3] for c in runner] == [("idea", 1, (30, a)), ("idea", 2, (30, b)), ("team", 101, (33, (a, b)))]
    assert all(set(c[3]) == {"mapper"} for c in runner)            # sizes and seed are those of the note


def test_sizes_and_seed_by_default_are_those_of_the_note():
    for function in (rh.rehearse_idea, rh.rehearse_team):
        d = {n: p.default for n, p in inspect.signature(function).parameters.items()}
        assert (d["root"], d["n_find"], d["n_count"]) == (20261229, 10_000, 20_000)


def test_runner_needs_a_clean_tree_at_that_commit(monkeypatch, runner, tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *a], cwd=repo, check=True,
                              capture_output=True, text=True).stdout.strip()
    git("init", "-q")
    (repo / "a.txt").write_text("a", encoding="utf-8")
    git("add", "a.txt")
    git("commit", "-q", "-m", "a")
    head = git("rev-parse", "HEAD")
    monkeypatch.setattr(rr, "REPO_ROOT", repo)
    with pytest.raises(rpm.RunRefused):
        rr.main(["--expected-head", "0" * 40, "--workers", "1"])
    (repo / "b.txt").write_text("b", encoding="utf-8")
    with pytest.raises(rpm.RunRefused):
        rr.main(["--expected-head", head, "--workers", "1"])
    assert not runner and not rr.OUT.exists()
    (repo / "b.txt").unlink()
    assert rr.main(["--expected-head", head, "--workers", "1"]) == 0 and len(runner) == 3


def test_an_output_keeps_its_settings_and_other_settings_are_refused(monkeypatch, runner):
    monkeypatch.setattr(rpm, "check_repo", lambda root, head: head)
    rr.main(RUN)
    one, two, team = json.loads((rr.OUT / "001.json").read_text(encoding="utf-8")), settings()["ideas"][1], settings()["teams"][0]
    assert one["settings"] == {"idea": settings()["ideas"][0]} and one["root_seed"] == rh.ROOT_SEED
    assert json.loads((rr.OUT / "101.json").read_text(encoding="utf-8"))["settings"] == {"team": team, "members": [one["settings"]["idea"], two]}
    (rr.OUT / "002.json").unlink()                                 # what is missing must not start either
    del runner[:]
    for change in (lambda s: s["ideas"][0].update(months=226), lambda s: s["teams"].clear()):
        s = settings()
        change(s)
        rr.SETTINGS.write_text(json.dumps(s), encoding="utf-8")
        for mode in (RUN, ["--queue"]):
            with pytest.raises(rpm.RunRefused):
                rr.main(mode)
    assert not runner


def test_queue_mode(monkeypatch, runner):
    monkeypatch.setattr(rpm, "check_repo", lambda root, head: head)
    with pytest.raises(rpm.RunRefused):
        rr.main(["--queue"])
    rr.main(RUN)
    path = rr.OUT / "001.json"
    kept = path.read_bytes()
    path.unlink()
    with pytest.raises(rpm.RunRefused):                            # one without output: no queue
        rr.main(["--queue"])
    assert not (rr.OUT / "queue.json").exists()
    path.write_bytes(kept)
    monkeypatch.setattr(rpm, "check_repo", lambda *a: pytest.fail("the queue runs nothing"))
    before = len(runner)
    assert rr.main(["--queue"]) == 0 and rr.main(["--queue"]) == 0 and len(runner) == before
    out = json.loads((rr.OUT / "queue.json").read_text(encoding="utf-8"))
    # 49.99 % and 50 % tie in whole percent and in months: the order of the list decides, and only one reaches 50 %
    assert [(r["place"], r["number"], r["reaches_50"], r["team"]) for r in out["queue"]] == [
        (1, 2, False, False), (2, 101, True, True), (3, 1, False, False)]
    assert (out["ideas"], out["ideas_under_50"], out["advantage"]) == (2, 2, 0.2)
    text = (rr.OUT / "queue.md").read_text(encoding="utf-8")
    assert "| 1 | 2 | b | 225 | 30 | 49.99 % | not possible | no |" in text and "2 of 2" in text
    assert "| 2 | 101 | t | 225 | 33 | 50.00 % | 25.00 % | yes |" in text


def test_queue_mode_uses_the_order_of_the_note(monkeypatch, runner):
    monkeypatch.setattr(rpm, "check_repo", lambda root, head: head)
    rr.main(RUN)
    monkeypatch.setattr(rh, "queue", lambda results: [101, 1, 2])
    assert [r["number"] for r in rr.write_queue(rr.plan(settings()))] == [101, 1, 2]


def test_wrong_n_is_refused():
    # the first two without the team, whose own N would hide them
    for change in (lambda s: (s["teams"].clear(), s["ideas"][0].update(n_trials=29)),
                   lambda s: (s["teams"].clear(), [d.update(n_trials=28) for d in s["ideas"]]),
                   lambda s: s["teams"][0].update(n_trials=32), lambda s: s["ideas"][0].update(months=225.5),
                   lambda s: s["ideas"][0].update(number=True), lambda s: s["teams"][0].update(n_trials=33.0),
                   lambda s: s["ideas"][0].update(later=155.5), lambda s: s["teams"][0].update(later=155.5)):
        s = settings()
        change(s)
        with pytest.raises(rpm.RunRefused):
            rr.plan(s)
    assert len(rr.plan(settings())) == 3
    s = settings()                                                 # a team of 4 adds 9, and not k + 3
    s["ideas"] += [{**s["ideas"][0], "number": n, "name": str(n), "markets": [[str(n), STOCK]]} for n in (3, 4)]
    s["teams"][0].update(members=[1, 2, 3, 4], shares=[0.25] * 4, n_trials=30 - 2 + 9)
    assert len(rr.plan(s)) == 5
    s["teams"][0].update(n_trials=35)
    with pytest.raises(rpm.RunRefused):
        rr.plan(s)


def test_runner_checks_the_whole_file_first():
    for change in (lambda s: s["ideas"][1].update(number=1), lambda s: s["ideas"][1].update(markets=[["y", "coins"]]),
                   lambda s: (s["ideas"][1].update(markets=[["y", "coins"]]), s["teams"].clear()),
                   lambda s: s["teams"][0].update(months=300)):
        s = settings()
        change(s)
        with pytest.raises((ValueError, rpm.RunRefused)):
            rr.plan(s)
