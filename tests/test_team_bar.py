"""Phase 9, M1: tests of the team study (``src/team_bar.py``). Synthetic data only."""
import math

import numpy as np
import pytest

from src import metrics
from src import team_bar as tb

T = 225


def world(seed=0, w=6, k=4):
    rng = np.random.default_rng(seed)
    return 0.006 + 0.05 * rng.standard_t(5, (w, T, k)), rng.random((w, T, k)) < 0.5


def slow_account(r, pos):
    """Independent account of one world, month by month."""
    k, held, out = r.shape[1], [False] * r.shape[1], []
    for m in range(len(r)):
        x = 0.0
        for i in range(k):
            x += r[m, i] / k * pos[m, i] - 0.0034 / k * (bool(pos[m, i]) != held[i])
            held[i] = bool(pos[m, i])
        out.append(x)
    return np.array(out)


def test_account_matches_a_slow_account():
    r, pos = world()
    net, cost, changes = tb.account(r, pos)
    for w in range(len(r)):
        assert np.allclose(net[w], slow_account(r[w], pos[w]))
    assert changes[0] == sum(any(pos[0, m] != (pos[0, m - 1] if m else np.zeros(4, bool))) for m in range(T))


def test_first_purchase_pays():
    net, cost, changes = tb.account(np.zeros((1, 3, 2)), np.ones((1, 3, 2), bool))
    assert np.allclose(net, [[-0.0034, 0, 0]]) and changes[0] == 1


@pytest.mark.parametrize("q", [0.5, 0.65, 0.8, 0.95])
@pytest.mark.parametrize("n", [26, 34, 80])
def test_dsr_line_agrees_with_the_repository(q, n):
    r, pos = world(3, 200)
    net = tb.account(r, pos)[0]
    mine = tb.t_ratio(net) >= tb.dsr_line(q, n)
    for x, y in zip(net, mine):
        m, se = metrics.moments(x), metrics.sharpe_standard_error(x, "psr")
        dsr = metrics.deflated_sharpe(metrics.sharpe(x), m["n"], m["skewness"], m["raw kurtosis"], n, se ** 2)
        assert (dsr >= q) == y


def test_percentile_matches_a_slow_loop():
    r, pos = world(4, 3)
    r *= 0.02                                                     # small returns: where the cost falls matters
    net, cost, _ = tb.account(r, pos)
    got = tb.percentile(r, pos, cost, tb.sharpe(net))
    for w in range(3):
        own, below = net[w].mean() / net[w].std(ddof=1), 0
        for h in range(12, T - 13 + 1):
            x = np.array([sum(r[w, m, i] / 4 * pos[w, (m - h) % T, i] for i in range(4)) - cost[w, (m - h) % T] for m in range(T)])
            below += x.mean() / x.std(ddof=1) < own
        assert got[w] == pytest.approx(100 * below / (T - 24))


def test_grade_conditions_by_hand():
    """Every world against a slow reference, with worlds close to each limit (few changes, small gains)."""
    rng, seen = np.random.default_rng(5), np.zeros(6, dtype=int)
    for scale, edge, switch in ((0.05, 0.012, 0.5), (0.01, 0.004, 0.5), (0.004, 0.0030, 0.5), (0.03, 0.02, 0.035)):
        pos = tb.markov(rng, 1200, T, switch, switch).reshape(300, 4, T).transpose(0, 2, 1)
        r = scale * rng.standard_normal((300, T, 4)) + edge * (pos - 0.5)
        g = tb.grade(r, pos)
        cost, changes = tb.account(r, pos)[1:]
        for w in range(300):
            net = slow_account(r[w], pos[w])
            basket = r[w].mean(axis=1)
            basket[0] -= 0.0034
            sr = lambda x: x.mean() / x.std(ddof=1)
            blocks = [net[a:a + 12] for a in range(0, 216, 12)]
            best = max(range(18), key=lambda j: np.prod(1 + blocks[j]))
            rest = sum(b.sum() for j, b in enumerate(blocks) if j != best)
            cond = [changes[w] >= 30, sr(net) > sr(basket), sr(net - cost[w]) > 0, rest > 0]
            assert g["base"][w] == all(cond)
            assert g["later"][w] == (sr(net[-155:]) > sr(basket[-155:]))
            for j, c in enumerate(cond):
                seen[j] += not c and all(cond[:j] + cond[j + 1:])
    assert (seen[:3] > 0).all()                                   # each of these conditions decided some world alone


def test_best_year_and_basket_cost_decide():
    net = np.full((1, T, 1), 1e-4)
    net[0, ::2] = -2e-4                                           # loses a little every month pair ...
    net[0, 24:36] = 0.05                                          # ... except in one great year
    pos = np.ones((1, T, 1), dtype=bool)
    pos[0, 40:200:5] = False
    market = net.copy()
    market[~pos] = -0.01
    assert not tb.grade(market, pos)["base"][0]                   # only the great year holds it up
    market[0, 100:112] = np.where(pos[0, 100:112], 0.05, -0.01)
    assert tb.grade(market, pos)["base"][0]                       # with a second one it stands
    r = np.random.default_rng(1).normal(0.001, 0.0005, (1, T, 1))
    assert tb.grade(r, pos)["basket"][0] == pytest.approx(tb.sharpe(r[:, :, 0] - 0.0034 * (np.arange(T) == 0))[0])


def test_no_candidate_is_lost_by_the_shortcut():
    """The percentile is skipped only where every candidate already fails at the smallest N."""
    r, pos = world(6, 300)
    g = tb.grade(r, pos)
    skipped = g["pct"] < 0
    assert skipped.any()
    for c in tb.CANDIDATES:
        full = dict(g, pct=np.full(300, 100.0))
        for n in tb.TRIALS[4]:
            assert not tb.passes(full, c, n)[skipped].any()


def test_stricter_candidates_and_larger_n_pass_less():
    r, pos = world(7, 500)
    r += 0.03 * (pos - 0.5)
    g = tb.grade(r, pos)
    a = tb.passes(g, (0.5, 80.0, False), 30)
    for c in tb.CANDIDATES:
        assert not (tb.passes(g, c, 34) & ~a).any()
        assert not (tb.passes(g, c, 80) & ~tb.passes(g, c, 30)).any()


def cell(**kw):
    return {**dict(years=19, noise="normal", mean=0.3, rho=0.2, members=("slow",) * 4, good=0, skill=False), **kw}


@pytest.mark.parametrize("noise", tb.NOISES)
@pytest.mark.parametrize("mean", [0.0, 0.75])
def test_market_mean_and_volatility(noise, mean):
    r, _ = tb.draw(cell(noise=noise, mean=mean), np.random.default_rng(1), 4000)
    se = r.mean(axis=(1, 2)).std() / math.sqrt(4000)
    assert r.mean() == pytest.approx(tb.VOL * mean / math.sqrt(12), abs=5 * se)
    if noise != "crisis":
        assert r.std() == pytest.approx(tb.VOL, rel=0.03)
    else:
        f = tb.crisis_share()
        calm = (tb.VOL * mean / math.sqrt(12) + f * 0.06) / (1 - f)
        var = tb.VOL ** 2 * (1 - f + f * 1.5 ** 2) + f * (1 - f) * (calm + 0.06) ** 2
        assert r.std() == pytest.approx(math.sqrt(var), rel=0.03)


def test_correlation_and_crisis():
    r, _ = tb.draw(cell(rho=0.5), np.random.default_rng(2), 2000)
    assert np.corrcoef(r[:, :, 0].ravel(), r[:, :, 1].ravel())[0, 1] == pytest.approx(0.5, abs=0.02)
    c = tb.crisis_path(np.random.default_rng(3), 4000, T)
    assert c.mean() == pytest.approx(tb.crisis_share(), rel=0.03)
    r, _ = tb.draw(cell(rho=0.0, noise="crisis"), np.random.default_rng(4), 3000)
    c = tb.crisis_path(np.random.default_rng(4), 3000, T + tb.WARMUP)[:, tb.WARMUP:]      # the path is the first draw
    assert np.corrcoef(r[c][:, 0], r[c][:, 1])[0, 1] == pytest.approx(0.8, abs=0.02)
    assert abs(np.corrcoef(r[~c][:, 0], r[~c][:, 1])[0, 1]) < 0.01


def test_price_rules_never_see_the_month_they_trade():
    """Changing the returns from month m on cannot change a position up to month m."""
    members = ("trend", "dip", "trend", "dip")

    class Fixed:                                                  # the same draws, with a shock from one month on
        def __init__(self, shock):
            self.rng, self.shock, self.calls = np.random.default_rng(9), shock, 0

        def standard_normal(self, size):
            z = self.rng.standard_normal(size)
            self.calls += 1
            if self.calls == 2:
                z[:, tb.WARMUP + 100:] += self.shock
            return z

        def __getattr__(self, name):
            return getattr(self.rng, name)

    r0, p0 = tb.draw(cell(members=members), Fixed(0.0), 200)
    r1, p1 = tb.draw(cell(members=members), Fixed(5.0), 200)
    assert (r0[:, 100:] != r1[:, 100:]).all() and (p0[:, :101] == p1[:, :101]).all() and (p0[:, 101:] != p1[:, 101:]).any()


def test_members_without_skill_have_none():
    """Held months earn the same as the others, on average, for every kind."""
    for kind in ("slow", "fast", "mostly", "trend", "dip"):
        r, p = tb.draw(cell(members=(kind,), rho=0.0, noise="fat"), np.random.default_rng(11), 8000)
        gap = r[p].mean() - r[~p].mean()
        se = r.std() * math.sqrt(1 / p.sum() + 1 / (~p).sum())
        assert abs(gap) < 5 * se, kind


def test_good_members_have_about_0_40():
    for members in (("good_fast",), ("good",)):
        r, p = tb.draw(cell(members=members, rho=0.0, good=1, skill=True), np.random.default_rng(12), 20000)
        assert tb.grade(r, p)["sharpe"].mean() * math.sqrt(12) == pytest.approx(0.40, abs=0.01)


def fake_rows(false_, good):
    rows = []
    for i, c in enumerate(tb.cells()):
        k = len(c["members"])
        src = good if c["skill"] else false_
        rows.append({**c, "index": i, "n_worlds": 10_000, "count": [[src[x]] * len(tb.TRIALS[k]) for x in tb.CANDIDATES]})
    return rows


def test_later_window_only_where_it_is_asked():
    g = {"base": np.array([True, True]), "t": np.array([99.0, 99.0]), "pct": np.array([99.0, 99.0]), "later": np.array([True, False])}
    assert tb.passes(g, (0.5, 95.0, False), 30).tolist() == [True, True]
    assert tb.passes(g, (0.5, 95.0, True), 30).tolist() == [True, False]


def test_choice_is_mechanical():
    none = {c: 5000 for c in tb.CANDIDATES}
    assert tb.choose(fake_rows(none, none)) == {"strict": None, "open": None}
    false_ = {c: 300 if c[1] >= 95 else 900 for c in tb.CANDIDATES}
    good = {c: int(9000 - 4000 * c[0]) for c in tb.CANDIDATES}
    got = tb.choose(fake_rows(false_, good))
    assert got["strict"] == (0.8, 97.5, True)                     # 95 and 97.5 tie: the most demanding
    assert got["open"] == (0.5, 95.0, True)                       # good minus false; ties go to the most demanding
    edge = {**false_, (0.8, 95.0, True): 480, (0.8, 97.5, True): 480}      # 4.80 % has an upper end above 5 %
    assert tb.choose(fake_rows(edge, good))["strict"] == (0.9, 97.5, True)
    more = {c: (900 if c == (0.5, 80.0, False) else 200) for c in tb.CANDIDATES}
    got = {c: (3300 if c == (0.5, 80.0, False) else 3000 if c == (0.5, 95.0, False) else 1000) for c in tb.CANDIDATES}
    assert tb.choose(fake_rows(more, got))["open"] == (0.5, 95.0, False)    # 3 points more good, 7 more false: no
    rows = fake_rows({c: 100 for c in tb.CANDIDATES}, good)
    for row in rows:                                              # false passes only in strategies graded alone
        if not row["skill"] and len(row["members"]) == 1:
            row["count"] = [[2000] * 6 for _ in tb.CANDIDATES]
    assert tb.choose(rows)["open"] is None and tb.choose(rows)["strict"] is not None


def test_run_is_reproducible_and_cases_are_complete():
    a, b = tb.run_cell(40, 300, root=1), tb.run_cell(40, 300, root=1)
    assert a == b and a != tb.run_cell(40, 300, root=2)
    every = tb.cells()
    assert len(every) == 620 and len({str(c) for c in every}) == 620
    bad = [c for c in every if not c["skill"]]
    assert {c["noise"] for c in bad} == set(tb.NOISES) and {c["mean"] for c in bad} == set(tb.MEANS)
    assert not any(k in ("trend", "dip") for c in bad if c["noise"] == "crisis" for k in c["members"])
    assert tb.tables(fake_rows({c: 100 for c in tb.CANDIDATES}, {c: 5000 for c in tb.CANDIDATES})).count("\n|") > 40


def test_constants_are_those_of_the_design():
    assert (tb.CRISIS_START, tb.CRISIS_MONTHS, tb.CRISIS_DRIFT, tb.CRISIS_VOL, tb.CRISIS_RHO) == (1 / 72, 6, -0.06, 1.5, 0.8)
    assert (tb.T_DOF, tb.LATER, tb.STRICT_LIMIT, tb.OPEN_LIMIT) == (4, {225: 155, 360: 248}, 0.05, 0.10)
    assert tb.SWITCH == {"slow": (0.10, 0.10), "fast": (1 / 3, 1 / 3), "mostly": (0.10, 0.40)}


def test_fat_noise_is_t4_and_common():
    c = dict(years=19, noise="fat", mean=0.0, rho=0.0, members=("slow",) * 2, good=0, skill=False)
    e = np.abs(tb.draw(c, np.random.default_rng(3), 8000)[0]) > 4 * tb.VOL
    assert e.mean() == pytest.approx(0.00481, rel=0.15)           # 2 P(t4 > 4 sqrt 2); a normal gives 0.00006
    assert e[:, :, 1][e[:, :, 0]].mean() > 0.10                   # extreme together; 0.005 with a draw of its own


def test_price_rules_by_hand():
    c = dict(years=19, noise="normal", mean=0.3, rho=0.0, members=("trend", "dip"), good=0, skill=False)
    r, p = tb.draw(c, np.random.default_rng(4), 20)
    for m in range(12, 225):
        assert (p[:, m, 0] == (r[:, m - 12:m, 0].sum(axis=1) > 0)).all()
        assert (p[:, m, 1] == (r[:, m - 3:m, 1].sum(axis=1) < 0)).all()


def test_padding_has_no_skill():
    c = dict(years=19, noise="normal", mean=0.3, rho=0.0, members=("good", "slow", "slow", "slow"), good=1, skill=True)
    r, p = tb.draw(c, np.random.default_rng(5), 4000)
    gap = [r[:, :, i][p[:, :, i]].mean() - r[:, :, i][~p[:, :, i]].mean() for i in range(4)]
    se = 2 * tb.VOL / np.sqrt(4000 * 225)
    assert gap[0] > 20 * se and max(abs(g) for g in gap[1:]) < 5 * se


def test_choice_reads_every_world_and_the_right_row():
    rows = [{**c, "index": i, "n_worlds": 1000, "count": [[0] * len(tb.TRIALS[len(c["members"])]) for _ in tb.CANDIDATES]}
            for i, c in enumerate(tb.cells())]
    for row in rows:
        k = len(row["members"])
        for n in range(len(tb.TRIALS[k])):
            row["count"][0][n] = 9
            if not row["skill"]:
                got = tb.worst_false(rows, tb.CANDIDATES[0], k)
                assert (got["index"], got["n_trials"]) == (row["index"], tb.TRIALS[k][n])
            row["count"][0][n] = 0
    best = (0.95, 90.0, True)                                     # only the reference row and N make this one win
    ref = next(x for x in rows if x["good"] == 4 and x["years"] == 19 and x["noise"] == "normal" and x["rho"] == 0.2)
    ref["count"][tb.CANDIDATES.index(best)][tb.TRIALS[4].index(34)] = 500
    assert tb.choose(rows)["strict"] == best


def test_blocks_have_their_own_stream():
    one, two = tb.run_cell(40, 100, root=1, block=100), tb.run_cell(40, 200, root=1, block=100)
    assert two["sharpe"] != pytest.approx(one["sharpe"], abs=1e-12)
