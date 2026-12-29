"""Phase 9, C51: do rules that follow what rose get through our doors by luck? (``experiments/phase-9-strong-design.md``).

Synthetic data only: invented markets, monthly returns in excess of cash. 0 trials, no verdict on any strategy.

Two rules of the sealed list: "2-3" (the three strongest of nine sectors, with a market filter) and "2-4" (the strongest of five classes).
The grade is that of ``src/fallen_bar.py``. Arrays: ``(worlds, months, markets)``.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.signal import lfilter

from src import fallen_bar as fb
from src import rehearsal as rh
from src import team_bar as tb
from src.power_map import wilson

STOCKS, BONDS, GOODS = "broad stocks", "government bonds", "gold and commodities"
KINDS = {"2-3": (STOCKS,) * 9, "2-4": (STOCKS, STOCKS, BONDS, GOODS, STOCKS)}           # SPY, EFA, IEF, GSG, IYR
MONTHS = {"2-3": 320, "2-4": 231}
LATER = {"2-3": 320, "2-4": 191}                   # 2-3 has no later window: the whole one asks for nothing more (S4)
N_TRIALS = 31                                      # smallest N that their cards can have
WARMUP, AVERAGE, LOOK, PICKS = 12, 10, 3, 3        # months before the graded ones; 2-3: closes of the filter, months of the ranking, sectors
WORLDS = {"2-3": ("equal", "unequal", "vols"), "2-4": ("equal", "unequal")}
UNEQUAL, VOLS = 0.2, (0.12, 0.27)
MEANS = (0.0, 0.3, 0.6, 0.9, 1.2)
# Mean return of each month of a crisis, for a market with 18 % of volatility a year. "shelter" is "long" with bonds left out of it; "year" leaves them out too.
CRISES = {"long": (-0.06,) * 6, "short": (-0.12,) * 2, "rebound": (-0.12, -0.12, 0.08, 0.08), "shelter": (-0.06,) * 6, "year": (-0.04,) * 12}
NOISES = {"2-3": ("fat", "long", "short", "rebound"), "2-4": ("fat", "long", "short", "rebound", "shelter")}
LAST = "year"                                      # added after the review: its cases go at the end, so the others keep their seed
GOOD_NOISES, MEMORY = ("fat", "short", "rebound"), 0.90
LADDER, MIN_ENOUGH = fb.LADDER, 1_000
LIMIT = {"open": 0.15, "indications": 0.10}        # S6
GAIN, TOLERANCE, MARGIN = 0.20, 0.005, 0.05
N_WORLDS, N_MEASURE, BLOCK = 20_000, 10_000, 1_000
MEASURE, COUNT = 1, 2
ROOT_SEED = 20261232


def cells() -> list[dict]:
    """Every case, in a fixed order (its position is part of the seed)."""
    out = [dict(idea=i, world=s, noise=n, mean=m, skill=False) for i in KINDS for s in WORLDS[i] for n in NOISES[i] for m in MEANS]
    out += [dict(idea=i, world="equal", noise=n, mean=0.3, skill=True) for i in KINDS for n in GOOD_NOISES]
    return out + [dict(idea=i, world=s, noise=LAST, mean=m, skill=False) for i in KINDS for s in WORLDS[i] for m in MEANS]


# --- S2. Markets -----------------------------------------------------------------------------------------
def crisis_month(rng, w: int, t: int, length: int) -> np.ndarray:
    """0 in calm months; 1, 2, ... in the months of a crisis, common to all markets. The path starts in a random state, as in
    ``team_bar.crisis_path``: its first month, in the warm-up, has a crisis 1.3 points more often than the long run."""
    now = np.where(rng.random(w) < share(length), rng.integers(1, length + 1, w), 0)
    start, out = rng.random((w, t)) < tb.CRISIS_START, np.empty((w, t), dtype=int)
    for m in range(t):
        now = np.where((now == 0) & start[:, m], 1, now)
        out[:, m] = now
        now = np.where((now == 0) | (now == length), 0, now + 1)
    return out


def share(length: int) -> float:
    """Long-run share of crisis months: a new crisis can start right after another."""
    return length / (length + 1 / tb.CRISIS_START - 1)


def draw(cell: dict, rng, w: int, amount: float = 0.0) -> np.ndarray:
    """Returns of the warm-up and of the graded months. ``amount``: size, in yearly Sharpe ratio, of the slow drift of the good ones."""
    kinds, noise = KINDS[cell["idea"]], cell["noise"]
    t, k, mean = WARMUP + MONTHS[cell["idea"]], len(kinds), cell["mean"] / math.sqrt(12)
    vol = np.linspace(*VOLS, k) / math.sqrt(12) if cell["world"] == "vols" else rh.monthly_vol(kinds)
    e = rng.standard_normal((w, t, k))
    z, base = e @ np.linalg.cholesky(rh.correlation(kinds)).T, np.full((w, t, k), mean)
    if noise in CRISES:
        path = np.array(CRISES[noise]) / tb.VOL
        n = crisis_month(rng, w, t, len(path))[:, :, None]
        f = share(len(path))
        low = np.where(n > 0, np.concatenate([[0.0], path])[n], (mean - f * path.mean()) / (1 - f))       # keeps the long-run mean
        together = math.sqrt(tb.CRISIS_RHO) * rng.standard_normal((w, t, 1)) + math.sqrt(1 - tb.CRISIS_RHO) * e
        hit = np.array([noise not in ("shelter", "year") or x != BONDS for x in kinds])
        base = np.where(hit, low, base)
        z = np.where(hit & (n > 0), tb.CRISIS_VOL * together, z)
    squares = np.cumsum(rng.standard_normal((w, t, 6)) ** 2, axis=2)              # nested, so extreme months are extreme for all
    dof = np.array([rh.ROWS[x][2] for x in kinds])
    z = z * np.sqrt((dof - 2) / squares[:, :, dof - 1])
    if cell["world"] == "unequal":
        base = base + UNEQUAL / math.sqrt(12) * rng.standard_normal((w, 1, k))
    if cell["skill"]:
        news = rng.standard_normal((w, t, k))
        news[:, 1:] *= math.sqrt(1 - MEMORY ** 2)
        base = base + amount / math.sqrt(12) * lfilter([1.0], [1.0, -MEMORY], news, axis=1)
    return np.maximum(vol * (base + z), tb.RETURN_FLOOR)


# --- S3. The two rules -----------------------------------------------------------------------------------
def weights(idea: str, x: np.ndarray) -> np.ndarray:
    """Weights of the graded months. ``x``: returns with the warm-up. The weights of a month use only the months before it."""
    w, t, k = x.shape
    if idea == "2-4":
        return (x[:, WARMUP - 1:-1].argmax(axis=2)[:, :, None] == np.arange(k)).astype(float)
    close = np.concatenate([np.zeros((w, 1, k)), np.cumsum(np.log1p(x), axis=1)], axis=1)                 # close[m]: after the months 0..m-1
    past = close[:, WARMUP:t] - close[:, WARMUP - LOOK:t - LOOK]
    best = past.argsort(axis=2).argsort(axis=2) >= k - PICKS
    market = np.concatenate([np.ones((w, 1)), np.cumprod(1 + x.mean(axis=2), axis=1)], axis=1)            # the nine sectors in equal parts stand for SPY
    average = np.stack([market[:, m - AVERAGE + 1:m + 1].mean(axis=1) for m in range(WARMUP, t)], axis=1)
    return best * (market[:, WARMUP:t] > average)[:, :, None] / PICKS


def play(cell: dict, rng, w: int, amount: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
    x = draw(cell, rng, w, amount)
    return x[:, WARMUP:], weights(cell["idea"], x)


# --- S4. The advantage that a world really gives ---------------------------------------------------------
def gaps(i: int, root: int, n: int, amount: float = 0.0) -> np.ndarray:
    """Per world: yearly Sharpe ratio of the rule after costs, minus that of its basket. Worlds that are not used for the count."""
    out = []
    for j, a in enumerate(range(0, n, BLOCK)):
        r, p = play(cells()[i], fb.stream(root, i, MEASURE, j), min(BLOCK, n - a), amount)
        out.append((tb.sharpe((r * p).sum(axis=2) - fb.costs(p)) - tb.sharpe(fb.basket(r))) * math.sqrt(12))
    return np.concatenate(out)


def find_amount(i: int, root: int, n: int) -> float:
    low, high = 0.0, 1.0
    if gaps(i, root, n).mean() >= GAIN:
        raise ValueError("this world already gives more than that advantage")
    while gaps(i, root, n, high).mean() < GAIN:
        low, high = high, 2 * high
        if high > 64:
            raise ValueError("no amount gives that advantage")
    for _ in range(30):
        mid = (low + high) / 2
        g = gaps(i, root, n, mid).mean()
        if abs(g - GAIN) <= TOLERANCE / 5:
            return mid
        low, high = (mid, high) if g < GAIN else (low, mid)
    raise ValueError("the amount was not found")


def run_cell(i: int, n_worlds: int = N_WORLDS, root: int = ROOT_SEED, n_measure: int = N_MEASURE) -> dict:
    cell = cells()[i]
    amount = find_amount(i, root, n_measure) if cell["skill"] else 0.0
    g = gaps(i, root, n_measure, amount)
    enough, changes, cost, passed = 0, [], 0.0, {name: {str(q): 0 for q in LADDER[name]} for name in LADDER}
    for j, a in enumerate(range(0, n_worlds, BLOCK)):
        r, p = play(cell, fb.stream(root, i, COUNT, j), min(BLOCK, n_worlds - a), amount)
        x = fb.grade(r, p, LATER[cell["idea"]], N_TRIALS)
        enough += int(x["enough"].sum())
        changes.append(x["changes"])
        cost += float(fb.costs(p).mean(axis=1).sum()) * 12
        for name, row in passed.items():
            for q in LADDER[name]:
                row[str(q)] += int((x[name] & x["enough"] & (x["percentile"] >= q)).sum())
    return {**cell, "case": i, "amount": amount, "worlds": n_worlds, "enough": enough, "advantage": float(g.mean()),
            "advantage_error": float(g.std(ddof=1) / math.sqrt(len(g))), "median_changes": float(np.median(np.concatenate(changes))),
            "yearly_cost": cost / n_worlds, "passed": passed}


# --- S6. The decision, written before the run ------------------------------------------------------------
def rate(row: dict, name: str, q: float) -> tuple[float, float]:
    """``(share, upper end)`` among the worlds with 30 months with a change."""
    k = row["passed"][name][str(q)]
    return k / row["enough"], wilson(k, row["enough"])[2]


def earns(row: dict, margin: float = 0.0) -> bool:
    """True if in this world the rule beats its basket on average: the lower end of its 95 % interval is above ``margin``."""
    return row["advantage"] - 1.96 * row["advantage_error"] > margin


def by_luck(rows: list[dict], idea: str, margin: float | None = 0.0) -> list[dict]:
    """The cases that decide: no skill, enough worlds, and no advantage. ``margin=None`` takes also those with an advantage."""
    return [r for r in rows if r["idea"] == idea and not r["skill"] and r["enough"] >= MIN_ENOUGH and (margin is None or not earns(r, margin))]


def worst(rows: list[dict], name: str, q: float) -> dict:
    if not rows:
        raise ValueError("no case decides")
    return max(rows, key=lambda r: rate(r, name, q)[1])


def first_step(rows: list[dict], name: str, limit: float | None = None):
    """The first percentile of the ladder whose worst upper end is the limit of that grade or less, or ``None``."""
    limit = LIMIT[name] if limit is None else limit
    return next((q for q in LADDER[name] if rate(worst(rows, name, q), name, q)[1] <= limit), None)


def choose(rows: list[dict], margin: float | None = 0.0, limit: float | None = None) -> dict:
    return {idea: {name: first_step(by_luck(rows, idea, margin), name, limit) for name in LADDER} for idea in KINDS}


def too_few(rows: list[dict]) -> list[str]:
    return [f"{r['idea']} ({_where(r)})" for r in rows if not r["skill"] and r["enough"] < MIN_ENOUGH]


def _where(r: dict) -> str:
    return f"{r['world']}, {r['noise']}, mean {r['mean']}"


def _step(q) -> str:
    return "none" if q is None else f"{q:g}"


def tables(rows: list[dict]) -> str:
    chosen, few = choose(rows), too_few(rows)
    out = ["# Rules that follow what rose: tables", "", "Synthetic data only: 0 trials, no verdict, not evidence of an edge in any market. "
           "Shares in %, among the worlds with 30 months with a change. Advantage: yearly Sharpe ratio after costs, minus that of the basket.",
           "", "## The decision (S6)", "", "| Idea | Grade | Percentile of today | Limit | Percentile that stays at the limit or less |", "|---|---|---|---|---|"]
    out += [f"| {i} | {n} | {LADDER[n][0]:g} | {100 * LIMIT[n]:g} % | {_step(q)} |" for i, row in chosen.items() for n, q in row.items()]
    out += ["", f"Cases that do not decide, with under {MIN_ENOUGH} worlds with 30 months with a change: {'; '.join(few) if few else 'none'}.",
            "", "## The same with other ways of counting (for information, it decides nothing)", "",
            f"| Idea | Grade | Decision | With the limit of 10 % for both grades | If an advantage of up to {MARGIN} counted as none | If every world counted, as in the study of what fell |", "|---|---|---|---|---|---|"]
    old, wide, every = choose(rows, limit=0.10), choose(rows, MARGIN), choose(rows, None)
    out += [f"| {i} | {n} | {_step(chosen[i][n])} | {_step(old[i][n])} | {_step(wide[i][n])} | {_step(every[i][n])} |" for i in KINDS for n in LADDER]
    out += ["", "## The two numbers of each step", "", "| Idea | Grade | Percentile | Worst by luck (upper end) | Where | Good ones recognized, lowest to highest |",
            "|---|---|---|---|---|---|"]
    for i in KINDS:
        good = [r for r in rows if r["idea"] == i and r["skill"] and r["enough"] >= MIN_ENOUGH]
        for n, steps in LADDER.items():
            for q in steps:
                bad = worst(by_luck(rows, i), n, q)
                a, b = rate(bad, n, q)
                g = [100 * rate(r, n, q)[0] for r in good]
                out.append(f"| {i} | {n} | {q:g} | {100 * a:.2f} ({100 * b:.2f}) | {_where(bad)} | {f'{min(g):.1f} to {max(g):.1f}' if g else 'not measured'} |")
    out += ["", "## What each kind of crisis does to the advantage", "", "Mean over the worlds without skill and the means of the market.", "",
            "| Idea | Noise | Mean advantage | Lowest to highest | Open door, 95, lowest to highest |", "|---|---|---|---|---|"]
    for i in KINDS:
        for noise in (*NOISES[i], LAST):
            some = [r for r in rows if r["idea"] == i and r["noise"] == noise and not r["skill"]]
            if some:
                a, b = [r["advantage"] for r in some], [100 * rate(r, "open", 95.0)[0] for r in some if r["enough"]]
                out.append(f"| {i} | {noise} | {np.mean(a):+.3f} | {min(a):+.3f} to {max(a):+.3f} | {f'{min(b):.2f} to {max(b):.2f}' if b else '-'} |")
    out += ["", "## Every case", "", "| Idea | Case | Skill | Advantage (error) | Counts as | Median changes | Cost a year | Open, 95 | Open, 97.5 | Open, 99 | Indications, 90 |",
            "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        kind = "good" if r["skill"] else "too few" if r["enough"] < MIN_ENOUGH else "merit" if earns(r) else "luck"
        f = [f"{100 * rate(r, n, q)[0]:.2f}" if r["enough"] else "-" for n, q in (("open", 95.0), ("open", 97.5), ("open", 99.0), ("indications", 90.0))]
        out.append(f"| {r['idea']} | {_where(r)} | {'good' if r['skill'] else 'none'} | {r['advantage']:+.3f} ({r['advantage_error']:.3f}) | {kind} | "
                   f"{r['median_changes']:g} | {100 * r['yearly_cost']:.1f} | {' | '.join(f)} |")
    return "\n".join(out) + "\n"
