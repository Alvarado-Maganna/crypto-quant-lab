"""Phase 9, M5: the rehearsals (``experiments/phase-9-m5-rehearsal-note.md``, E1-E7, and amendment 4, G2).

Synthetic data only: invented markets, monthly returns in excess of cash. 0 trials, no verdict on any strategy.

An idea or a team is a ``Case``: markets, and one ``Leg`` for each pair (member, market it may hold). Arrays of markets have
shape ``(worlds, months, markets)`` and arrays of legs ``(worlds, months, legs)``. "Amount" is the yearly Sharpe ratio that a good
season adds to a market and a bad one takes away (E3).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from src import team_bar as tb
from src.doors import OPEN_DSR, OPEN_MIN_TRIALS, OPEN_PERCENTILE, TEAM_PERCENTILE

# Section 5 of the plan: volatility a year, correlation with its own kind, degrees of freedom, cost per side
ROWS = {
    "broad stocks": (0.18, 0.7, 4, 0.0034),
    "small stocks": (0.25, 0.6, 4, 0.0068),
    "government bonds": (0.07, 0.6, 6, 0.0034),
    "gold and commodities": (0.20, 0.3, 5, 0.0034),
    "currencies": (0.09, 0.4, 5, 0.0034),
}
STOCKS = {"broad stocks", "small stocks"}
GRID = tuple(round(0.05 * i, 2) for i in range(1, 13))
MARKET_SHARPE = 0.3
CRISIS_IN_VOLS = tb.CRISIS_DRIFT / tb.VOL              # C1 of amendment 3: -6 % a month for a market with 18 % a year
SWITCH_ONE, SWITCH_SEVERAL = 0.20, 0.10
COMMON_VALUE = 0.20                                    # the same advantage for every idea orders the queue (amendment 4, G2)
TOLERANCE = 0.005
MIN_MONTHS, MIN_LATER = 120, 120
TODAY_DSR, TODAY_PERCENTILE = 0.80, 90
FIND, COUNT = 1, 2
N_FIND, N_COUNT, BLOCK = 10_000, 20_000, 1_000
ROOT_SEED = 20261229
FIRST_TEAM = 101


@dataclass(frozen=True)
class Idea:
    """The settings committed with the list of finalists. ``markets``: (name, kind of the table)."""
    number: int
    months: int
    markets: tuple
    later: int | None = None                           # months of the later window, at the end; None = it has none
    weights: tuple | None = None                       # base weights; None = equal


@dataclass(frozen=True)
class Leg:
    market: int                                        # position in Case.kinds
    weight: float                                      # weight in the account while it is held
    switch: float                                      # chance of a new season each month
    member: int = 0


@dataclass(frozen=True)
class Case:
    number: int
    months: int
    later: int | None
    kinds: tuple
    legs: tuple
    team: bool = False


def idea_case(idea: Idea, months: int | None = None) -> Case:
    """The case of an idea alone, with its own months or with those of a team."""
    k = len(idea.markets)
    names, kinds = [m[0] for m in idea.markets], tuple(m[1] for m in idea.markets)
    weights = idea.weights if idea.weights is not None else (1 / k,) * k
    months = idea.months if months is None else months
    if not k or len(set(names)) != k or not set(kinds) <= set(ROWS):
        raise ValueError("markets: at least one, without repeating a name, each one with a row of the table")
    if len(weights) != k or min(weights) <= 0 or sum(weights) > 1 + 1e-9:
        raise ValueError("weights: one per market, above 0, and 1 at most in all")
    _check_months(months, idea.later)
    if not 1 <= idea.number < FIRST_TEAM:
        raise ValueError(f"the number of an idea goes from 1 to {FIRST_TEAM - 1}")
    switch = SWITCH_ONE if k == 1 else SWITCH_SEVERAL
    return Case(idea.number, months, idea.later, kinds, tuple(Leg(i, w, switch) for i, w in enumerate(weights)))


def team_case(number: int, ideas: tuple, shares: tuple, months: int, later: int | None = None) -> Case:
    """E5: the markets of the members together. A market with the same name is the same market."""
    if number < FIRST_TEAM or len(ideas) < 2 or len(shares) != len(ideas) or len({i.number for i in ideas}) != len(ideas):
        raise ValueError(f"a team: a number from {FIRST_TEAM}, two or more different ideas and one share for each")
    if min(shares) <= 0 or sum(shares) > 1 + 1e-9:
        raise ValueError("shares: above 0, and 1 at most in all")
    if months > min(i.months for i in ideas):
        raise ValueError("a team only has the months that all its members have")
    _check_months(months, later)
    kinds, legs = {}, []
    for member, (idea, share) in enumerate(zip(ideas, shares)):
        for (name, kind), leg in zip(idea.markets, idea_case(idea).legs):
            if kinds.setdefault(name, kind) != kind:
                raise ValueError(f"{name}: two rows of the table for the same market")
            legs.append(Leg(list(kinds).index(name), share * leg.weight, leg.switch, member))
    return Case(number, months, later, tuple(kinds.values()), tuple(legs), team=True)


def _check_months(months: int, later: int | None) -> None:
    if months < MIN_MONTHS:
        raise ValueError(f"under {MIN_MONTHS} months the idea waits (PF8)")
    if later is not None and not MIN_LATER <= later <= months:
        raise ValueError(f"the later window has {MIN_LATER} months or more and is not longer than the whole window")


# --- E2. Invented markets --------------------------------------------------------------------------------
def correlation(kinds: tuple) -> np.ndarray:
    """Calm months: the table of the plan."""
    def pair(a, b):
        if a == b:
            return ROWS[a][1]
        if {a, b} == STOCKS:
            return 0.6
        return 0.0 if "government bonds" in (a, b) else 0.2
    c = np.array([[pair(a, b) for b in kinds] for a in kinds], dtype=float)
    np.fill_diagonal(c, 1.0)
    return c


def monthly_vol(kinds: tuple) -> np.ndarray:
    return np.array([ROWS[k][0] for k in kinds]) / math.sqrt(12)


def draw(case: Case, rng, w: int) -> tuple[np.ndarray, np.ndarray]:
    """``(returns without any skill and without the floor, good seasons of each leg)``."""
    t, k = case.months, len(case.kinds)
    crisis = tb.crisis_path(rng, w, t)[:, :, None]
    e = rng.standard_normal((w, t, k))
    calm = e @ np.linalg.cholesky(correlation(case.kinds)).T
    together = math.sqrt(tb.CRISIS_RHO) * rng.standard_normal((w, t, 1)) + math.sqrt(1 - tb.CRISIS_RHO) * e
    squares = np.cumsum(rng.standard_normal((w, t, 6)) ** 2, axis=2)              # nested chi-squared draws
    dof = np.array([ROWS[x][2] for x in case.kinds])
    tails = np.sqrt((dof - 2) / squares[:, :, dof - 1])
    f, mean = tb.crisis_share(), MARKET_SHARPE / math.sqrt(12)
    quiet = (mean - f * CRISIS_IN_VOLS) / (1 - f)                                 # keeps the long-run mean
    x = np.where(crisis, CRISIS_IN_VOLS + tb.CRISIS_VOL * together * tails, quiet + calm * tails)
    good = np.stack([tb.markov(rng, w, t, leg.switch, leg.switch) for leg in case.legs], axis=2)
    return x * monthly_vol(case.kinds), good


def push(case: Case, good: np.ndarray, amounts) -> np.ndarray:
    """What the seasons add to each market. ``amounts``: one per member. Two legs on the same market add up."""
    out = np.zeros((*good.shape[:2], len(case.kinds)))
    vol = monthly_vol(case.kinds) / math.sqrt(12)
    for i, leg in enumerate(case.legs):
        out[:, :, leg.market] += np.where(good[:, :, i], 1.0, -1.0) * amounts[leg.member] * vol[leg.market]
    return out


def base_weights(case: Case) -> np.ndarray:
    out = np.zeros(len(case.kinds))
    for leg in case.legs:
        out[leg.market] += leg.weight
    return out


def held_weights(case: Case, good: np.ndarray) -> np.ndarray:
    """Weight of the account in each market, each month."""
    out = np.zeros((*good.shape[:2], len(case.kinds)))
    for i, leg in enumerate(case.legs):
        out[:, :, leg.market] += leg.weight * good[:, :, i]
    return out


def costs(case: Case, weights: np.ndarray) -> np.ndarray:
    """Cost of each month: every change of weight, first purchase included, at the rate of its market."""
    before = np.concatenate([np.zeros_like(weights[:, :1]), weights[:, :-1]], axis=1)
    return np.abs(weights - before) @ np.array([ROWS[k][3] for k in case.kinds])


def basket_returns(case: Case, r: np.ndarray) -> np.ndarray:
    base = base_weights(case)
    out = r @ base
    out[:, 0] -= base @ np.array([ROWS[k][3] for k in case.kinds])
    return out


# --- E3. The amount of an idea ---------------------------------------------------------------------------
def stream(root: int, number: int, stage: int, block: int):
    return np.random.default_rng(np.random.SeedSequence([root, number, stage, block]))


def _moments(case: Case, rng, w: int) -> np.ndarray:
    """Per world, for the rule and for the basket: mean and slope, and the three second moments. Without the floor, both
    returns are ``a + amount * b``, so their Sharpe ratios for any amount follow from these numbers."""
    r, good = draw(case, rng, w)
    p, s = held_weights(case, good), push(case, good, (1.0,))
    out = []
    for a, b in (((r * p).sum(axis=2) - costs(case, p), (s * p).sum(axis=2)), (basket_returns(case, r), s @ base_weights(case))):
        da, db = a - a.mean(axis=1, keepdims=True), b - b.mean(axis=1, keepdims=True)
        n = case.months - 1
        out += [a.mean(axis=1), b.mean(axis=1), (da * da).sum(axis=1) / n, (da * db).sum(axis=1) / n, (db * db).sum(axis=1) / n]
    return np.array(out)


def _gap(m: np.ndarray, amount: float) -> float:
    def s(a, b, aa, ab, bb):
        v = aa + 2 * amount * ab + amount ** 2 * bb
        ok = v > 1e-24
        return np.where(ok, (a + amount * b) / np.sqrt(np.where(ok, v, 1.0)), 0.0)
    return float((s(*m[:5]) - s(*m[5:])).mean() * math.sqrt(12))


def measured_gaps(case: Case, amounts: list, rng, w: int) -> np.ndarray:
    """Sum over the worlds of the yearly difference of Sharpe ratios for each amount, with the floor of -99 %."""
    r, good = draw(case, rng, w)
    p, s = held_weights(case, good), push(case, good, (1.0,))
    cost, out = costs(case, p), []
    for a in amounts:
        x = np.maximum(r + a * s, tb.RETURN_FLOOR)
        out.append((tb.sharpe((x * p).sum(axis=2) - cost) - tb.sharpe(basket_returns(case, x))).sum() * math.sqrt(12))
    return np.array(out)


def find_amounts(case: Case, targets: tuple, root: int = ROOT_SEED, n_worlds: int = N_FIND, block: int = BLOCK) -> dict:
    """E3: by bisection, the amount whose mean difference is each target. It is then measured again with the floor."""
    if case.team:
        raise ValueError("the amounts belong to an idea alone (E5)")
    sizes = [min(block, n_worlds - a) for a in range(0, n_worlds, block)]
    m = np.concatenate([_moments(case, stream(root, case.number, FIND, j), w) for j, w in enumerate(sizes)], axis=1)
    found = []
    for target in targets:
        low, high = 0.0, 1.0
        while _gap(m, high) < target:
            low, high = high, 2 * high
            if high > 64:
                raise ValueError(f"no amount gives a difference of {target}")
        while high - low > 1e-5:
            mid = (low + high) / 2
            low, high = (mid, high) if _gap(m, mid) < target else (low, mid)
        found.append((low + high) / 2)
    real = sum(measured_gaps(case, found, stream(root, case.number, FIND, j), w) for j, w in enumerate(sizes)) / n_worlds
    if np.abs(real - np.array(targets)).max() > TOLERANCE:
        raise ValueError(f"the amounts miss their targets by more than {TOLERANCE}")
    return dict(zip(targets, found))


# --- E4. The two grades ----------------------------------------------------------------------------------
def percentile(r: np.ndarray, p: np.ndarray, cost: np.ndarray, own: np.ndarray) -> np.ndarray:
    """PF7: share (0-100) of the circular shifts 12..T-13 of the whole table, with its costs, strictly below."""
    t = r.shape[1]
    below, shifts = np.zeros(len(r)), range(tb.SHIFT_MIN, t - tb.SHIFT_MIN)
    for h in shifts:
        below += tb.sharpe(np.einsum("wtk,wtk->wt", np.roll(p, h, axis=1), r) - np.roll(cost, h, axis=1)) < own
    return 100 * below / len(shifts)


def grade(case: Case, r: np.ndarray, p: np.ndarray, n_trials: int) -> dict:
    """Per world: ``open`` (OD2), ``today`` (PF9, "indications"; ``None`` without a later window) and ``only_changes``, the
    worlds that miss the open door only for the 30 months with a change."""
    cost, held = costs(case, p), p > 0
    net, basket = (r * p).sum(axis=2) - cost, basket_returns(case, r)
    before = np.concatenate([np.zeros_like(held[:, :1]), held[:, :-1]], axis=1)
    enough = (held != before).any(axis=2).sum(axis=1) >= tb.MIN_CHANGES
    s, years = tb.sharpe(net), case.months // 12
    blocks = net[:, :years * 12].reshape(len(r), years, 12)
    best = np.argmax(np.prod(1 + blocks, axis=2), axis=1)
    rest = blocks.sum(axis=(1, 2)) - blocks[np.arange(len(r)), best].sum(axis=1)
    base = (s > tb.sharpe(basket)) & (tb.sharpe(net - cost) > 0) & (rest > 0)
    x = tb.t_ratio(net)
    open_line = tb.dsr_line(OPEN_DSR, max(n_trials, OPEN_MIN_TRIALS[case.team]))
    today_line = tb.dsr_line(TODAY_DSR, n_trials)
    ask = base & (x >= min(open_line, today_line))
    pct = np.full(len(r), -1.0)
    if ask.any():
        pct[ask] = percentile(r[ask], p[ask], cost[ask], s[ask])
    fits = base & (x >= open_line) & (pct >= OPEN_PERCENTILE)
    today = None
    if case.later is not None:
        n = case.later
        today = (base & enough & (x >= today_line) & (pct >= (TEAM_PERCENTILE if case.team else TODAY_PERCENTILE))
                 & (tb.sharpe(net[:, -n:]) > tb.sharpe(basket[:, -n:])))
    return {"open": fits & enough, "today": today, "only_changes": fits & ~enough}


# --- E6. The count ---------------------------------------------------------------------------------------
def count_block(case: Case, amounts: list, n_trials: int, root: int, j: int, w: int) -> list[list]:
    """Worlds of one block that meet ``open``, ``today`` and ``only_changes``, for each set of amounts. The same worlds for all."""
    r, good = draw(case, stream(root, case.number, COUNT, j), w)
    p, out = held_weights(case, good), []
    for a in amounts:
        g = grade(case, np.maximum(r + push(case, good, a), tb.RETURN_FLOOR), p, n_trials)
        out.append([None if v is None else int(v.sum()) for v in (g["open"], g["today"], g["only_changes"])])
    return out


def count(case: Case, amounts: list, n_trials: int, root: int = ROOT_SEED, n_worlds: int = N_COUNT, block: int = BLOCK,
          mapper=map) -> list[dict]:
    """Shares of worlds. ``amounts``: a list with one amount per member for each value. The result does not depend on ``mapper``."""
    sizes = [min(block, n_worlds - a) for a in range(0, n_worlds, block)]
    n = len(sizes)
    parts = list(mapper(count_block, [case] * n, [amounts] * n, [n_trials] * n, [root] * n, range(n), sizes))
    out = []
    for i in range(len(amounts)):
        rows = [part[i] for part in parts]
        out.append({name: None if rows[0][c] is None else sum(row[c] for row in rows) / n_worlds
                    for c, name in enumerate(("open", "today", "only_changes"))})
    return out


def rehearse_idea(idea: Idea, n_trials: int, root: int = ROOT_SEED, n_find: int = N_FIND, n_count: int = N_COUNT,
                  mapper=map) -> dict:
    case = idea_case(idea)
    amounts = find_amounts(case, GRID, root, n_find)
    rows = count(case, [(amounts[g],) for g in GRID], n_trials, root, n_count, mapper=mapper)
    grid = [{"advantage": g, "amount": amounts[g], **row} for g, row in zip(GRID, rows)]
    return {"number": idea.number, "months": idea.months, "n_trials": n_trials, "value": COMMON_VALUE,
            "share": grid[GRID.index(COMMON_VALUE)]["open"], "grid": grid}


def rehearse_team(case: Case, ideas: tuple, n_trials: int, root: int = ROOT_SEED, n_find: int = N_FIND, n_count: int = N_COUNT,
                  mapper=map) -> dict:
    """E5 and amendment 4, G2: every member has the same advantage, each one with the amount found for it alone."""
    if not case.team or len(ideas) != 1 + max(leg.member for leg in case.legs):
        raise ValueError("a team needs its ideas")
    found = [find_amounts(idea_case(_without_later(i), case.months), GRID, root, n_find) for i in ideas]
    rows = count(case, [tuple(f[g] for f in found) for g in GRID], n_trials, root, n_count, mapper=mapper)
    grid = [{"advantage": g, **row} for g, row in zip(GRID, rows)]
    return {"number": case.number, "members": [i.number for i in ideas], "months": case.months, "n_trials": n_trials,
            "value": COMMON_VALUE, "share": grid[GRID.index(COMMON_VALUE)]["open"], "grid": grid}


def _without_later(idea: Idea) -> Idea:
    """The later window does not change an amount, and the months of a team may be too few for that of a member."""
    return Idea(idea.number, idea.months, idea.markets, None, idea.weights)


def queue(results: list[dict]) -> list[int]:
    """A6: numbers in order. Share in whole percent, then more months, then the order of the list."""
    def key(x):
        return -math.floor(100 * x["share"] + 0.5 + 1e-9), -x["months"], x["number"]
    return [x["number"] for x in sorted(results, key=key)]
