"""Tests of the slingshot rule (``experiments/phase-9-slingshot-rule.md``) with invented prices only."""

import math
from pathlib import Path

import numpy as np
import pytest

from src import slingshot as sl


def by_hand(x, when, hold=12):
    """The rule again, one market, written from the text and without the code of ``src/slingshot.py``. ``x``: list of weekly closes (log)."""
    states, groups, out = [], [], dict(state=0, exit=None, ceiling=None, n=None, bought=None, sold=-10 ** 6)
    last_mark = {"fallen": -10 ** 6, "only": -10 ** 6}
    before = -1
    for j, t in enumerate(when):
        past = x[:t + 1]
        price = past[-1]
        since, before = past[before + 1:], t
        if t < 156 or t == len(x) - 1:                                          # no history yet, or the fund is gone
            if out["state"]:
                out.update(state=0, sold=t)
            states.append(0)
            groups.append("")
            continue
        moves = [past[i] - past[i - 1] for i in range(t - 155, t + 1)]
        mean = sum(moves) / 156
        v = math.sqrt(sum((m - mean) ** 2 for m in moves) / 155 * 52)
        top = max(past)
        t_top = past.index(top)
        low = min(past[t_top:])
        t_low = t_top + past[t_top:].index(low)
        fell, took = top - low >= v, t_low - t_top
        if out["state"] < 2:
            out["n"] = next(k for k in (52, 39, 26, 13) if took // 2 >= k or k == 13)
        n = out["n"]
        window = past[-n:]
        quiet = max(window) - min(window) <= 0.5 * v * math.sqrt(n / 26)
        sold_now = False
        if out["state"] and (min(since) < out["exit"] or (out["state"] < 3 and t - out["bought"] > 260)):
            out.update(state=0, sold=t)
            sold_now = True
        if out["state"] == 2 and price > out["ceiling"]:
            out["state"] = 3
        if out["state"] == 1 and price >= (top + low) / 2:
            out.update(state=3, exit=max(out["exit"], min(window)))
        if out["state"] == 3 and quiet:
            out["exit"] = max(out["exit"], min(window))
        if out["state"] == 1 and quiet and t - t_low >= n:
            out.update(state=2, exit=min(window), ceiling=max(window))
        if out["state"] == 0 and not sold_now and fell and price < (top + low) / 2 and t - max(t_low, out["sold"]) >= max(4, took / 4):
            out.update(state=1, exit=low, bought=t)
        half = past[-26:]
        if max(half) - min(half) <= 0.5 * v:
            if not fell:
                last_mark["only"] = j
            elif t - t_low >= 26:
                last_mark["fallen"] = j
        states.append(out["state"])
        groups.append("fallen" if j - last_mark["fallen"] < hold else "only" if j - last_mark["only"] < hold else "")
    return states, groups


def paths(seed, n=60, t=1300):
    rng = np.random.default_rng(seed)
    calm = np.repeat(rng.choice([0.25, 1.0, 2.5], (n, t // 50 + 1), p=[0.4, 0.4, 0.2]), 50, axis=1)[:, :t]
    return np.cumsum(0.0006 + 0.02 * calm * rng.standard_normal((n, t)), axis=1)


def wild(seed, n=150, t=900):
    """Sudden falls and jumps, very quiet years, and steep rises just before a fall."""
    rng = np.random.default_rng(seed)
    size = np.repeat(rng.choice([0.002, 0.01, 0.04], (n, t // 100 + 1), p=[0.4, 0.4, 0.2]), 100, axis=1)[:, :t]
    jump = np.where(rng.random((n, t)) < 0.012, rng.choice([-0.5, -0.25, 0.25, 0.5], (n, t)), 0)
    x = np.cumsum(0.0006 + size * rng.standard_normal((n, t)) + jump, axis=1)
    x[: n // 3] = np.cumsum(np.concatenate([0.03 * rng.standard_normal((n // 3, 300)) + 0.004, np.full((n // 3, 1), -0.6),
                                            0.0012 * rng.standard_normal((n // 3, t - 301))], axis=1), axis=1)       # one crash and a very long sleep
    return x


@pytest.mark.parametrize("x", [paths(1), wild(1)], ids=["paths", "wild"])
def test_the_rule_by_a_slow_second_way(x):
    when = np.arange(3, x.shape[1], 4)
    d = sl.decide(x, when)
    seen = set()
    for i in range(len(x)):
        s, g = by_hand([float(v) for v in x[i]], [int(t) for t in when])
        assert d.state[i].tolist() == s
        assert d.fallen[i].tolist() == [v == "fallen" for v in g] and d.only_calm[i].tolist() == [v == "only" for v in g]
        seen |= {(a, b) for a, b in zip(s, s[1:])}
    assert {(0, 1), (1, 2), (1, 3), (2, 3), (1, 0), (2, 0), (3, 0)} <= seen


def test_the_rule_does_not_see_the_future():
    x, when = paths(2, 30, 900), np.arange(3, 900, 4)
    a = sl.decide(x, when)
    y = x.copy()
    y[:, 601:] += np.linspace(0, 3, 299)
    b = sl.decide(y, when)
    k = int(np.searchsorted(when, 600, side="right"))
    for f in a.__dataclass_fields__:
        assert np.array_equal(getattr(a, f)[:, :k], getattr(b, f)[:, :k])
    assert not np.array_equal(a.state[:, k:], b.state[:, k:])
    assert sl.decide(x, [898]).alive.all() and not sl.decide(x, [899]).alive.any()       # after its last close there is nothing to hold


def test_uneven_months_and_lives():
    """Real months have 4 or 5 weeks, and each fund has its own life. A market is treated as if it were alone and began at its first close."""
    rng = np.random.default_rng(3)
    x = paths(3, 20, 1000)
    when = np.cumsum(rng.choice([4, 4, 5], 220))
    when = when[when < 1000]
    first, last = rng.integers(0, 300, 20), rng.integers(700, 1000, 20)
    y = np.where((np.arange(1000) >= first[:, None]) & (np.arange(1000) <= last[:, None]), x, np.nan)
    d = sl.decide(y, when, first, last)
    for i in range(20):
        mine = when[(when >= first[i]) & (when <= last[i])]
        s, g = by_hand([float(v) for v in x[i, first[i]:last[i] + 1]], [int(t - first[i]) for t in mine])
        inside = np.isin(when, mine)
        ok = when[inside] < last[i]
        assert d.state[i, inside][ok].tolist() == np.array(s)[ok].tolist()
        assert not d.state[i, ~inside].any() and not d.alive[i, when >= last[i]].any() and not d.alive[i, when - first[i] < 156].any()
        assert np.array_equal(d.fallen[i, inside][ok], np.array(g)[ok] == "fallen")


def test_bad_input_stops():
    x = paths(4, 2, 300)
    with pytest.raises(ValueError, match="order"):
        sl.decide(x, [200, 196])
    with pytest.raises(ValueError, match="order"):
        sl.decide(x, [200, 300])
    x[1, 50] = np.nan
    with pytest.raises(ValueError, match="missing"):
        sl.decide(x, [200, 204])


def story(*legs):
    """Three quiet years at a normal move of 18 % a year, and then straight legs of ``(weeks, change)``."""
    wave = 0.18 / math.sqrt(52) * np.where(np.arange(160) % 2 == 0, -1, 1) + 0.001
    x = np.concatenate([[0.0], np.cumsum(wave)])                                # its last close is the highest
    for n, change in legs:
        x = np.concatenate([x, x[-1] + change * np.arange(1, n + 1) / n])
    return x


def test_a_life_in_order():
    x = story((40, -0.45), (30, 0.0), (4, 0.03), (60, 0.60), (26, 0.0), (8, -0.30))
    when = np.arange(160, len(x), 4)
    s = sl.decide(x[None], when).state[0]
    path = [int(v) for i, v in enumerate(s) if i == 0 or v != s[i - 1]]
    assert path[:4] == [0, 1, 2, 3] and path[4] == 0
    low = 200
    bought = when[np.flatnonzero(s == 1)[0]]
    assert 10 <= bought - low <= 13                                             # a quarter of a fall of 40 weeks
    assert when[np.flatnonzero(s == 2)[0]] - low in range(13, 24)               # half of 40, in blocks of 13: 13 weeks
    assert when[np.flatnonzero((s == 0) & (when > 260))[0]] > 320                # the ladder: it leaves after breaking the last calm


def test_one_close_below_the_exit_is_enough_and_one_above_the_ceiling_is_not():
    x = story((40, -0.45), (40, 0.0))
    t = len(x)
    when = [t - 1, t + 3, t + 7]
    for bump, want in ((-0.05, 0), (0.05, 2)):
        y = np.concatenate([x, np.full(8, x[-1])])
        y[t + 1] += bump                                                        # a week between two decisions
        d = sl.decide(y[None], np.concatenate([np.arange(160, t - 4, 4), when]))
        assert d.state[0, -3] == 2 and d.state[0, -2] == want


def test_it_does_not_buy_what_already_recovered_half():
    fast = story((40, -0.45), (6, 0.30), (30, 0.0))
    d = sl.decide(fast[None], np.arange(160, len(fast), 4))
    assert not d.state.any()


def test_after_five_years_without_breaking_it_leaves():
    x = story((100, -0.6))
    rng = np.random.default_rng(1)
    noise = 0.5 * 0.6 * 0.4 * np.sin(np.arange(400) / 5) + 0.06                 # never quiet, never half way, never a new low
    x = np.concatenate([x, x[-1] + 0.02 + np.abs(noise) * 0.9 + 0.001 * rng.random(400)])
    when = np.arange(160, len(x), 4)
    s = sl.decide(x[None], when).state[0]
    held = when[s > 0]
    assert s.max() == 1 and 256 <= held[0] - 260 + 256 and (s[(when > held[0]) & (when <= held[0] + 260)] == 1).all()
    assert s[np.searchsorted(when, held[0] + 261)] == 0


def test_five_years_in_a_calm_also_end():
    x = story((40, -0.45), (420, 0.0))
    when = np.arange(160, len(x), 4)
    s = sl.decide(x[None], when).state[0]
    bought = when[np.flatnonzero(s == 1)[0]]
    assert (s[(when > bought + 4) & (when <= bought + 260)] == 2).all() and s[np.searchsorted(when, bought + 261)] == 0


def test_the_short_cut_never_lowers_the_exit():
    """A steep rise just before the fall: the last 13 weeks still have closes below the low of the fall."""
    x = np.concatenate([story((4, 1.20), (1, -0.60), (4, 0.0)), [0.0] * 8])
    t, low = len(x) - 9, x[165]                                                  # t: a decision four weeks after the low
    x[t + 1:t + 5], x[t + 5:] = low + 0.35, low - 0.01
    d = sl.decide(x[None], [t - 4, t, t + 4, t + 8 - 1])
    assert x[t - 8:t + 5].min() < low - 0.1 and d.state[0].tolist() == [0, 1, 3, 0]


def test_a_new_top_is_not_enough_to_buy_more():
    """With one part, it makes a new top inside the month and falls again below half way: it does not buy (review of version 1, M1)."""
    x = np.concatenate([story((12, -0.45), (5, 0.0)), np.zeros(8)])
    t = len(x) - 9
    x[t + 1:t + 5] = x[160] + 0.30, x[160] + 0.05, x[160] - 0.1, x[160] - 0.15
    x[t + 5:] = x[160] + 0.29
    d = sl.decide(x[None], [t - 1, t, t + 4, t + 7])
    assert x[t + 1] == x.max() and d.state[0, 1:].tolist() == [1, 1, 3]


def test_the_funds_are_those_of_the_inventory():
    text = (Path(__file__).resolve().parents[1] / "experiments" / "phase-9-m4-data-inventory.md").read_text(encoding="utf-8")
    rows = [r for r in text.splitlines() if r.startswith("|")]
    for name, (born, closed) in sl.FUNDS.items():
        mine = [r for r in rows if name in r.replace(",", " ").replace("(", " ").replace("|", " ").split()]
        assert any(born in r for r in mine), name
        assert closed is None or any(closed in r for r in mine), name


def test_the_funds():
    assert " ".join(sl.FUNDS) == ("EWA EWC EWD EWG EWH EWI EWJ EWK EWL EWM EWN EWO EWP EWQ EWS EWU EWW XLB XLE XLF XLI XLK XLP XLU XLV XLY EWY EWT EWZ EZA FXI RSX "
                                  "ECH EPI EIS TUR THD IDX COLO EPU EIRL EPOL ENZL EPHE NORW GREK EDEN EFNL PGAL")
    assert len(sl.FUNDS) == 49 and [k for k, v in sl.FUNDS.items() if v[1]] == ["RSX", "PGAL"]
    assert sum(k.startswith("XL") for k in sl.FUNDS) == 9
    assert (sl.PAST, sl.FELL, sl.QUIET, sl.CALMS, sl.STOPPED, sl.STOPPED_MIN, sl.PATIENCE, sl.TWIN) == (156, 1.0, 0.5, (13, 26, 39, 52), 0.25, 4, 260, 26)
    assert sl.PARTS.tolist() == [0, 0.25, 0.75, 1] and (sl.LINE, sl.MIN_MONTHS, sl.MEMORY) == (1.645, 60, 6)


def exam(seed=5, n=30, t=200, lift=0.0):
    rng = np.random.default_rng(seed)
    a, b = rng.random((n, t)) < 0.2, rng.random((n, t)) < 0.3
    a[:, :20], a[:, 100:103] = False, False                                      # months without the two groups, also in the middle
    v = rng.uniform(0.1, 0.4, (n, t))
    d = sl.Decisions(np.zeros((n, t), np.int8), np.ones((n, t), bool), v, a, b & ~a, rng.uniform(1, 3, (n, t)))
    return v / math.sqrt(12) * (rng.standard_normal((n, t)) + rng.standard_normal((1, t)) + lift * a), d


def test_the_exam_by_a_slow_second_way():
    r, d = exam(lift=0.2)
    gaps, w, deep, when = [], [], [], []
    for m in range(200):
        z = [r[i, m] / (d.v[i, m] / math.sqrt(12)) for i in range(30)]
        a, b = ([i for i in range(30) if g[i, m]] for g in (d.fallen, d.only_calm))
        if a:
            mid = sum(d.depth[i, m] for i in a) / len(a)
            deep.append(sum((d.depth[i, m] - mid) * z[i] for i in a))
        if a and b:
            gaps.append(sum(z[i] for i in a) / len(a) - sum(z[i] for i in b) / len(b))
            w.append(1 / (1 / len(a) + 1 / len(b)))
            when.append(m)
    mean = sum(g * x for g, x in zip(gaps, w)) / sum(w)
    u = [x * (g - mean) for g, x in zip(gaps, w)]
    near = sum(max(0, 1 - abs(p - q) / 7) * u[i] * u[j] for i, p in enumerate(when) for j, q in enumerate(when))
    error = math.sqrt(near * len(w) / (len(w) - 1)) / sum(w)
    got = sl.twin(r, d)
    assert got["months"] == len(w) and got["gap"] == pytest.approx(mean) and got["t"] == pytest.approx(mean / error)
    assert got["deeper"] == pytest.approx(sum(deep) / math.sqrt(sum(s * s for s in deep)))


def test_the_exam_ignores_what_moves_all_alike_and_needs_five_years():
    r, d = exam(lift=0.5)
    same = r + 0.3 * d.v / math.sqrt(12) * np.sin(np.arange(200))
    assert sl.twin(same, d)["t"] == pytest.approx(sl.twin(r, d)["t"]) and sl.twin(r, d)["passes"]
    assert not sl.twin(r, d, line=99.0)["passes"]
    assert sl.twin(r, d, 13)["gap"] == pytest.approx(sl.twin(r, d)["gap"] * math.sqrt(13 / 12))
    d.fallen[:, 80:] = False                                                    # 60 months with the two groups, and then 59
    got = sl.twin(r + 5 * d.fallen, d)
    assert got["months"] == 60 and got["t"] > 5 and got["passes"]
    d.fallen[:, 79:] = False
    got = sl.twin(r + 5 * d.fallen, d)
    assert got["months"] == 59 and got["t"] > 5 and not got["passes"]
    assert not sl.twin(-r, exam()[1])["passes"] and sl.twin(-r, exam()[1])["t"] < -2
    d.fallen[:] = False
    assert sl.twin(r, d)["passes"] is False


def test_the_depth_is_that_of_the_last_calm():
    x = np.concatenate([story((40, -0.45), (30, 0.0)), np.zeros(12)])
    t = len(x) - 13
    x[t + 1:] = x[t] - 0.25                                                     # it falls more after the calm
    d = sl.decide(x[None], [t, t + 4])
    assert d.fallen[0].all() and d.depth[0, 0] == d.depth[0, 1] > 1
