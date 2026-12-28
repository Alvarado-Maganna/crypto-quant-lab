"""Phase 9, M1: the team study (``experiments/phase-9-m1-design.md``, T1-T9).

Synthetic data only: invented markets, monthly returns in excess of cash. 0 trials, no verdict on any strategy.

Arrays have shape ``(worlds, months, members)``. Member k trades market k only: each month it holds it or stays in cash.
The team gives 1/K to each member; its basket holds the K markets always. Every rate is per month unless it says annual.
"""

from __future__ import annotations

import math

import numpy as np

from src.metrics import expected_max_sharpe
from src.power_map import wilson
from statistics import NormalDist

# --- T1. Markets and noise -------------------------------------------------------------------------------
VOL = 0.18 / math.sqrt(12)                        # monthly volatility of every market, ASSUMED
WARMUP = 12
YEARS = {19: 225, 30: 360}                        # graded months (225 = 18.75 years)
LATER = {225: 155, 360: 248}                      # months of the later window, at the end
NOISES = ("normal", "fat", "crisis")
T_DOF = 4
CRISIS_START = 1 / 72                             # chance per calm month
CRISIS_MONTHS = 6
CRISIS_DRIFT = -0.06                              # mean return of a crisis month
CRISIS_VOL, CRISIS_RHO = 1.5, 0.8
RETURN_FLOOR = -0.99
# --- T2. Members -----------------------------------------------------------------------------------------
SWITCH = {"slow": (0.10, 0.10), "fast": (1 / 3, 1 / 3), "mostly": (0.10, 0.40)}     # P(leave), P(enter)
# Good members hold their market in its good seasons. Chance of a new season per month, and annual Sharpe that the season
# adds or takes, set so that a good member alone has about 0.40 net. "good_fast" is the good strategy graded alone: with
# the slow one, 19 years give about 22 changes, below the minimum of 30, and nothing could be measured.
GOOD = {"good": (0.10, 0.317), "good_fast": (0.20, 0.365)}
COST = 0.0034
# --- T3, T4. Grade ---------------------------------------------------------------------------------------
TRIALS = {1: (26, 30, 34, 40, 60, 80), 4: (30, 34, 40, 60, 80)}
MIN_CHANGES = 30
SHIFT_MIN = 12
STRICT_LIMIT, OPEN_LIMIT = 0.05, 0.10
STRICT = tuple((d, p, True) for d in (0.80, 0.90, 0.95) for p in (90.0, 92.5, 95.0, 97.5))   # DSR, percentile, later
OPEN = tuple((d, p, w) for d in (0.50, 0.65, 0.80) for p in (80.0, 90.0, 95.0) for w in (False, True))
TODAY = (0.80, 90.0, True)
TIE = 0.01
# --- T5. Worlds ------------------------------------------------------------------------------------------
MEANS = (0.0, 0.3, 0.45, 0.6, 0.75, 0.9, 1.2)
RHOS = (0.0, 0.2, 0.5, 0.8)
TEAMS = {"same": ("slow",) * 4, "mixed": ("trend", "dip", "fast", "mostly")}
CRISIS_TEAMS = {"same": ("slow",) * 4, "mixed": ("slow", "fast", "mostly", "mostly")}
N_WORLDS = 20_000
ROOT_SEED = 20261228


def cells() -> list[dict]:
    """Every case of the study, in a fixed order (its position is part of the seed)."""
    out = []
    for years in YEARS:
        for noise in NOISES:
            for mean in MEANS:
                single = ("slow", "fast", "mostly") if noise == "crisis" else ("trend", "dip", "slow", "fast", "mostly")
                out += [dict(years=years, noise=noise, mean=mean, rho=0.0, members=(k,), good=0, skill=False) for k in single]
                teams = CRISIS_TEAMS if noise == "crisis" else TEAMS
                out += [dict(years=years, noise=noise, mean=mean, rho=rho, members=t, good=0, skill=False)
                        for t in teams.values() for rho in RHOS]
        for noise in NOISES:
            out.append(dict(years=years, noise=noise, mean=0.3, rho=0.0, members=("good_fast",), good=1, skill=True))
            out += [dict(years=years, noise=noise, mean=0.3, rho=rho, members=("good",) * g + ("slow",) * (4 - g), good=g,
                         skill=True) for g in (4, 3, 2, 1) for rho in RHOS]
    return out


def crisis_path(rng, w: int, t: int) -> np.ndarray:
    """True in crisis months, common to all markets. A crisis lasts 6 months; the path starts in a random state."""
    left = np.where(rng.random(w) < crisis_share(), rng.integers(1, CRISIS_MONTHS + 1, w), 0)
    out = np.empty((w, t), dtype=bool)
    start = rng.random((w, t)) < CRISIS_START
    for m in range(t):
        left = np.where((left == 0) & start[:, m], CRISIS_MONTHS, left)
        out[:, m] = left > 0
        left = np.maximum(left - 1, 0)
    return out


def crisis_share() -> float:
    """Long-run share of crisis months: 6 / (6 + 71), because a new crisis can start right after another."""
    calm = 1 / CRISIS_START - 1                   # mean number of calm months between two crises
    return CRISIS_MONTHS / (CRISIS_MONTHS + calm)


def markov(rng, w: int, t: int, leave: float, enter: float) -> np.ndarray:
    """0/1 path with those chances of leaving and entering each month; the first month is drawn from the long run."""
    u = rng.random((w, t))
    out = np.empty((w, t), dtype=bool)
    out[:, 0] = u[:, 0] < enter / (enter + leave)
    for m in range(1, t):
        out[:, m] = np.where(out[:, m - 1], u[:, m] >= leave, u[:, m] < enter)
    return out


def draw(cell: dict, rng, w: int) -> tuple[np.ndarray, np.ndarray]:
    """``(returns, positions)`` of the graded months, both ``(w, T, K)``."""
    k, t = len(cell["members"]), YEARS[cell["years"]] + WARMUP
    rho = np.full((w, t, 1), cell["rho"])
    scale = np.ones((w, t, 1))
    drift = np.full((w, t, k), VOL * cell["mean"] / math.sqrt(12))
    if cell["noise"] == "crisis":
        c = crisis_path(rng, w, t)[:, :, None]
        f = crisis_share()
        calm = (VOL * cell["mean"] / math.sqrt(12) - f * CRISIS_DRIFT) / (1 - f)     # keeps the long-run mean
        drift = np.where(c, CRISIS_DRIFT, calm) * np.ones((1, 1, k))
        rho, scale = np.where(c, CRISIS_RHO, rho), np.where(c, CRISIS_VOL, 1.0)
    z = np.sqrt(rho) * rng.standard_normal((w, t, 1)) + np.sqrt(1 - rho) * rng.standard_normal((w, t, k))
    if cell["noise"] == "fat":                    # one common draw per month: extreme months are extreme for all
        z = z * np.sqrt((T_DOF - 2) / rng.chisquare(T_DOF, (w, t, 1)))
    season = None
    if cell["skill"]:
        switch, amp = GOOD[cell["members"][0]]
        season = np.stack([markov(rng, w, t, switch, switch) for _ in range(k)], axis=2)
        drift = drift + np.where(season, 1, -1) * VOL * amp / math.sqrt(12)
    r = np.maximum(drift + VOL * scale * z, RETURN_FLOOR)
    pos = np.empty((w, t, k), dtype=bool)
    past = np.concatenate([np.zeros((w, 1, k)), np.cumsum(r, axis=1)], axis=1)       # past[m] = sum of months 0..m-1
    for i, kind in enumerate(cell["members"]):
        if kind in GOOD:
            pos[:, :, i] = season[:, :, i]
        elif kind in SWITCH:
            pos[:, :, i] = markov(rng, w, t, *SWITCH[kind])
        else:                                     # price rules: only months before the one they trade
            n, sign = (12, 1) if kind == "trend" else (3, -1)
            pos[:, :, i] = False
            pos[:, n:, i] = sign * (past[:, n:t, i] - past[:, :t - n, i]) > 0
    return r[:, WARMUP:], pos[:, WARMUP:]


def sharpe(x: np.ndarray) -> np.ndarray:
    """Monthly Sharpe (ddof 1) over the last axis; 0 when the deviation is 0."""
    s = x.std(axis=-1, ddof=1)
    return np.divide(x.mean(axis=-1), s, out=np.zeros(s.shape), where=s > 1e-12)


def t_ratio(x: np.ndarray) -> np.ndarray:
    """Sharpe over its standard error of the PSR (skewness and raw kurtosis). With V (b) of protocol 5.3.e,
    DSR = Phi(t_ratio - expected maximum of N standard normals)."""
    n = x.shape[-1]
    d = x - x.mean(axis=-1, keepdims=True)
    v = (d ** 2).mean(axis=-1)
    ok = v > 1e-24
    v = np.where(ok, v, 1.0)
    sk, ku, s = (d ** 3).mean(axis=-1) / v ** 1.5, (d ** 4).mean(axis=-1) / v ** 2, sharpe(x)
    var = (1 - sk * s + (ku - 1) / 4 * s ** 2) / (n - 1)
    return np.where(ok & (var > 0), s / np.sqrt(np.where(var > 0, var, 1.0)), -np.inf)


def dsr_line(q: float, n_trials: int) -> float:
    """Smallest ``t_ratio`` that gives DSR >= q with N trials."""
    return NormalDist().inv_cdf(q) + expected_max_sharpe(n_trials, 1.0)


def account(r: np.ndarray, pos: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """``(net returns, costs, months with a change)`` of a table of 0/1 positions, 1/K each, first purchase included."""
    k = r.shape[2]
    prev = np.concatenate([np.zeros_like(pos[:, :1]), pos[:, :-1]], axis=1)
    moved = pos != prev
    cost = COST * moved.sum(axis=2) / k
    return (r * pos).sum(axis=2) / k - cost, cost, moved.any(axis=2).sum(axis=1)


def percentile(r: np.ndarray, pos: np.ndarray, cost: np.ndarray, own: np.ndarray) -> np.ndarray:
    """Share (0-100) of the circular shifts 12..T-13 of the table, with its costs, whose Sharpe is strictly below."""
    t, k = r.shape[1:]
    p = pos.astype(float) / k
    below, shifts = np.zeros(len(r)), range(SHIFT_MIN, t - SHIFT_MIN)
    for h in shifts:
        x = np.einsum("wtk,wtk->wt", np.roll(p, h, axis=1), r) - np.roll(cost, h, axis=1)
        below += sharpe(x) < own
    return 100 * below / len(shifts)


def grade(r: np.ndarray, pos: np.ndarray) -> dict:
    """What every candidate needs, per world. The percentile is -1 where no candidate could pass (T4)."""
    t = r.shape[1]
    net, cost, changes = account(r, pos)
    basket = r.mean(axis=2)
    basket[:, 0] -= COST
    s, last = sharpe(net), LATER[t]
    n12 = t // 12
    blocks = net[:, :n12 * 12].reshape(len(r), n12, 12)
    best = np.argmax(np.prod(1 + blocks, axis=2), axis=1)
    rest = blocks.sum(axis=(1, 2)) - blocks[np.arange(len(r)), best].sum(axis=1)
    base = (changes >= MIN_CHANGES) & (s > sharpe(basket)) & (sharpe(net - cost) > 0) & (rest > 0)
    x = t_ratio(net)
    n0 = TRIALS[r.shape[2]][0]
    maybe = base & (x >= dsr_line(min(c[0] for c in OPEN), n0))
    pct = np.full(len(r), -1.0)
    if maybe.any():
        pct[maybe] = percentile(r[maybe], pos[maybe], cost[maybe], s[maybe])
    return {"sharpe": s, "basket": sharpe(basket), "t": x, "base": base, "pct": pct,
            "later": sharpe(net[:, -last:]) > sharpe(basket[:, -last:])}


def passes(g: dict, cand: tuple, n_trials: int) -> np.ndarray:
    q, p, later = cand
    return g["base"] & (g["t"] >= dsr_line(q, n_trials)) & (g["pct"] >= p) & (g["later"] | (not later))


CANDIDATES = tuple(dict.fromkeys(STRICT + OPEN))


def run_cell(index: int, n_worlds: int = N_WORLDS, root: int = ROOT_SEED, block: int = 1000) -> dict:
    """Counts of worlds that pass, per candidate and N, and the mean Sharpe ratios. Each block has its own stream."""
    cell = cells()[index]
    k = len(cell["members"])
    count = np.zeros((len(CANDIDATES), len(TRIALS[k])), dtype=int)
    s = b = 0.0
    for j, a in enumerate(range(0, n_worlds, block)):
        w = min(block, n_worlds - a)
        g = grade(*draw(cell, np.random.default_rng(np.random.SeedSequence([root, index, j])), w))
        count += [[int(passes(g, c, n).sum()) for n in TRIALS[k]] for c in CANDIDATES]
        s, b = s + g["sharpe"].sum(), b + g["basket"].sum()
    return {**cell, "index": index, "n_worlds": n_worlds, "count": count.tolist(),
            "sharpe": s / n_worlds * math.sqrt(12), "basket": b / n_worlds * math.sqrt(12)}


def worst_false(rows: list[dict], cand: tuple, k: int) -> dict:
    """The world without skill and the N with the most false passes for teams of ``k`` members."""
    i = CANDIDATES.index(cand)
    out = {"high": -1.0}
    for row in rows:
        if row["skill"] or len(row["members"]) != k:
            continue
        for n, c in zip(TRIALS[k], row["count"][i]):
            p, _, high = wilson(c, row["n_worlds"])
            if high > out["high"]:
                out = {"p": p, "high": high, "n_trials": n, "index": row["index"]}
    return out


def recognized(rows: list[dict], cand: tuple, k: int, n_trials: int, good: int, years: int = 19, rho: float = 0.2,
               noise: str = "normal") -> float:
    rho = rho if k > 1 else 0.0
    row = next(x for x in rows if x["skill"] and len(x["members"]) == k and x["good"] == good and x["years"] == years
               and x["rho"] == rho and x["noise"] == noise)
    return row["count"][CANDIDATES.index(cand)][TRIALS[k].index(n_trials)] / row["n_worlds"]


def choose(rows: list[dict]) -> dict:
    """T6 and T7: the mechanical choice of both doors. ``None`` = no candidate qualifies."""
    def pick(cands, ok, value):
        left = [c for c in cands if ok(c)]
        if not left:
            return None
        top = max(value(c) for c in left)
        near = [c for c in left if top - value(c) < TIE]
        return max(near, key=lambda c: (c[0], c[1], c[2]))        # a tie goes to the most demanding
    strict = pick(STRICT, lambda c: worst_false(rows, c, 4)["high"] <= STRICT_LIMIT, lambda c: recognized(rows, c, 4, 34, 4))
    worst = {c: max((worst_false(rows, c, k) for k in (1, 4)), key=lambda f: f["high"]) for c in OPEN}
    open_ = pick(OPEN, lambda c: worst[c]["high"] <= OPEN_LIMIT, lambda c: recognized(rows, c, 1, 30, 1) - worst[c]["p"])
    return {"strict": strict, "open": open_}


def tables(rows: list[dict]) -> str:
    """T8: the tables, in Markdown. No interpretation."""
    names, every = choose(rows), cells()

    def show(c):
        return f"DSR >= {c[0]:.2f}, percentile >= {c[1]:g}, later window {'yes' if c[2] else 'no'}"

    def false(c, k):
        f = worst_false(rows, c, k)
        d = every[f["index"]]
        return (f"{100 * f['p']:.2f} ({100 * f['high']:.2f})",
                f"{d['years']} y, {d['noise']}, mean {d['mean']}, rho {d['rho']}, {'+'.join(d['members'])}, N {f['n_trials']}")

    out = ["# Team study: tables", "", "Synthetic data only: 0 trials, no verdict, not evidence of an edge in any market. Shares in %.", ""]
    for door, cands in (("strict", STRICT), ("open", OPEN)):
        out += [f"## The {door} door", "", f"Chosen by the rule: **{show(names[door]) if names[door] else 'none qualifies'}**", "",
                "| Candidate | Team of 4 good, 19 y, N 34 | The same, 30 y | One good alone, 19 y, N 30 | The same, 30 y "
                "| Worst false team (upper end) | Where | Worst false alone (upper end) | Where |", "|" + "---|" * 9]
        for c in cands:
            got = [recognized(rows, c, 4, 34, 4), recognized(rows, c, 4, 34, 4, 30), recognized(rows, c, 1, 30, 1),
                   recognized(rows, c, 1, 30, 1, 30)]
            out.append("| " + " | ".join([show(c), *[f"{100 * x:.1f}" for x in got], *false(c, 4), *false(c, 1)]) + " |")
        out.append("")
    picks = [("today", TODAY)] + [(d, names[d]) for d in ("strict", "open") if names[d]]
    out += ["## Padding: teams of 4 by number of good members, 19 years, correlation 0.2, N 34", "",
            "| Door | 4 good | 3 | 2 | 1 |", "|---|---|---|---|---|"]
    out += ["| " + " | ".join([f"{d}: {show(c)}", *[f"{100 * recognized(rows, c, 4, 34, g):.1f}" for g in (4, 3, 2, 1)]]) + " |" for d, c in picks]
    out += ["", "## Four good members, 19 years: by N, correlation and noise", "",
            "| Door | N | " + " | ".join(f"{x}, rho {r}" for x in NOISES for r in RHOS) + " |", "|" + "---|" * (2 + len(NOISES) * len(RHOS))]
    out += [f"| {d} | {n} | " + " | ".join(f"{100 * recognized(rows, c, 4, n, 4, 19, r, x):.1f}" for x in NOISES for r in RHOS) + " |"
            for d, c in picks for n in TRIALS[4]]
    out += ["", "## One good strategy alone, normal noise, by N", "", "| Door | Years | " + " | ".join(f"N {n}" for n in TRIALS[1]) + " |",
            "|" + "---|" * (2 + len(TRIALS[1]))]
    out += [f"| {d} | {y} | " + " | ".join(f"{100 * recognized(rows, c, 1, n, 1, y):.1f}" for n in TRIALS[1]) + " |" for d, c in picks for y in YEARS]
    return "\n".join(out) + "\n"
