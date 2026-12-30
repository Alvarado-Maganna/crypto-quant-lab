"""Phase 9, C45: do rules that buy what fell get through our doors too easily? (``experiments/phase-9-fallen-design.md``).

Synthetic data only: invented markets, monthly returns in excess of cash. 0 trials, no verdict on any strategy.

Two rules of the sealed list, each one with its own months: "6-12" (one market or cash, by a slow signal that falls when the price
rises) and "2-7" (the five of 16 markets that did worst in 54 months, held for 36). Arrays: ``(worlds, months, markets)``.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.signal import lfilter

from src import rehearsal as rh
from src import team_bar as tb
from src.power_map import wilson

# months graded, months of the later window, markets, smallest N that its card can have (F4)
IDEAS = {"6-12": (394, 299, 1, 31), "2-7": (267, 203, 16, 31)}
PAST = 372                                         # 6-12: months of signal from January 1962 to December 1992
LOOK, PARTS, PICKS = 54, 36, 5                     # 2-7
SIGNALS = ((0.99, 0.9), (0.97, 0.9), (0.90, 0.9), (0.99, 0.5), (0.97, 0.5), (0.90, 0.5), (0.97, 0.0))      # memory, against the price
WORLDS = ("equal", "unequal", "vols")
RHO, UNEQUAL, VOLS = 0.7, 0.2, (0.09, 0.27)
MEANS, NOISES = (0.0, 0.3, 0.6, 0.9, 1.2), ("fat", "crisis")
LADDER = {"open": (95.0, 97.5, 99.0), "indications": (90.0, 95.0, 97.5, 99.0)}
DSR = {"open": 0.50, "indications": 0.80}
LIMIT, MIN_ENOUGH = 0.10, 1_000
GAIN, TOLERANCE = 0.20, 0.005                      # advantage of the good ones: yearly Sharpe ratio above the basket
N_WORLDS = {"6-12": 60_000, "2-7": 20_000}            # few worlds of 6-12 have 30 months with a change
N_FIND, BLOCK = 10_000, 1_000
ROOT_SEED = 20261231


def cells() -> list[dict]:
    """Every case, in a fixed order (its position is part of the seed)."""
    out = []
    for skill in (False, True):
        means = (0.3,) if skill else MEANS
        out += [dict(idea="6-12", signal=s, noise=n, mean=m, skill=skill)
                for s in (SIGNALS[:3] if skill else SIGNALS) for n in NOISES for m in means]
        out += [dict(idea="2-7", signal=s, noise=n, mean=m, skill=skill)
                for s in (WORLDS[:1] if skill else WORLDS) for n in NOISES for m in means]
    return out


# --- F2, F3. Markets and the two rules -------------------------------------------------------------------
def shocks(cell: dict, rng, w: int, t: int, k: int) -> tuple[np.ndarray, np.ndarray]:
    """``(mean, surprise)`` of each month, in monthly volatilities. The long-run mean does not depend on the noise."""
    mean = cell["mean"] / math.sqrt(12)
    base, rho, scale = np.full((w, t, 1), mean), np.full((w, t, 1), RHO), np.ones((w, t, 1))
    if cell["noise"] == "crisis":
        c, f, low = tb.crisis_path(rng, w, t)[:, :, None], tb.crisis_share(), tb.CRISIS_DRIFT / tb.VOL
        base = np.where(c, low, (mean - f * low) / (1 - f))
        rho, scale = np.where(c, tb.CRISIS_RHO, rho), np.where(c, tb.CRISIS_VOL, 1.0)
    z = np.sqrt(rho) * rng.standard_normal((w, t, 1)) + np.sqrt(1 - rho) * rng.standard_normal((w, t, k))
    return base, scale * z * np.sqrt(2 / rng.chisquare(4, (w, t, 1)))


def above_threshold(s: np.ndarray, first: int) -> np.ndarray:
    """True where ``s[:, i]``, i >= first, is above the 10th percentile (linear) of ``s[:, :i + 1]``. That happens when more than
    ``i // 10`` earlier values are below it, so no quantile is computed."""
    return np.stack([(s[:, :i] < s[:, i:i + 1]).sum(axis=1) > i // 10 for i in range(first, s.shape[1])], axis=1)


def parts_held(x: np.ndarray) -> np.ndarray:
    """2-7: weights of the graded months. ``x``: returns of LOOK + PARTS - 1 months and of the graded ones."""
    w, t, k = x.shape
    total = np.concatenate([np.zeros((w, 1, k)), np.cumsum(np.log1p(x), axis=1)], axis=1)
    past = total[:, LOOK:t] - total[:, :t - LOOK]                                 # known at the close before the month t it trades
    pick = past.argsort(axis=2).argsort(axis=2) < PICKS
    n = np.concatenate([np.zeros((w, 1, k)), np.cumsum(pick, axis=1)], axis=1)
    return (n[:, PARTS:] - n[:, :-PARTS]) / (PARTS * PICKS)


def draw(cell: dict, rng, w: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """``(returns without skill, weights, what one unit of skill adds)`` of the graded months. No floor yet."""
    months, _, k, _ = IDEAS[cell["idea"]]
    if cell["idea"] == "6-12":
        t = PAST + 1 + months
        base, z = shocks(cell, rng, w, t, k)
        memory, against = cell["signal"]
        surprise = (base + z)[:, :-1, 0] - cell["mean"] / math.sqrt(12)
        e = math.sqrt(1 - against ** 2) * rng.standard_normal((w, t - 1)) - against * surprise
        e[:, 1:] *= math.sqrt(1 - memory ** 2)
        s = lfilter([1.0], [1.0, -memory], e, axis=1)
        p = above_threshold(s, PAST).astype(float)[:, :, None]
        return (tb.VOL * (base + z))[:, PAST + 1:], p, tb.VOL * (p - p.mean()) / math.sqrt(12)
    t = LOOK + PARTS - 1 + months
    base, z = shocks(cell, rng, w, t, k)
    vol = np.full(k, tb.VOL)
    if cell["signal"] == "unequal":                                               # some markets always pay more; the past shows it a little
        base = base + UNEQUAL / math.sqrt(12) * rng.standard_normal((w, 1, k))
    if cell["signal"] == "vols":
        vol = np.linspace(*VOLS, k) / math.sqrt(12)
    r = np.maximum(vol * (base + z), tb.RETURN_FLOOR)
    p = parts_held(r)
    return r[:, -months:], p, vol * (k * p - 1) / math.sqrt(12)


# --- F4. The grades --------------------------------------------------------------------------------------
def costs(p: np.ndarray) -> np.ndarray:
    before = np.concatenate([np.zeros_like(p[:, :1]), p[:, :-1]], axis=1)
    return tb.COST * np.abs(p - before).sum(axis=2)


def basket(r: np.ndarray) -> np.ndarray:
    out = r.mean(axis=2)
    out[:, 0] -= tb.COST
    return out


def grade(r: np.ndarray, p: np.ndarray, later: int, n_trials: int) -> dict:
    """Per world: ``changes`` (months with a change), ``enough`` (30 or more), and for each grade its conditions but the percentile; and the percentile
    (-1 where no grade needs it)."""
    cost, held = costs(p), p > 0
    net, b = (r * p).sum(axis=2) - cost, basket(r)
    before = np.concatenate([np.zeros_like(held[:, :1]), held[:, :-1]], axis=1)
    s, years = tb.sharpe(net), r.shape[1] // 12
    blocks = net[:, :years * 12].reshape(len(r), years, 12)
    best = np.argmax(np.prod(1 + blocks, axis=2), axis=1)
    rest = blocks.sum(axis=(1, 2)) - blocks[np.arange(len(r)), best].sum(axis=1)
    base = (s > tb.sharpe(b)) & (tb.sharpe(net - cost) > 0) & (rest > 0)
    x = tb.t_ratio(net)
    fits = base & (x >= tb.dsr_line(DSR["open"], n_trials))
    strict = base & (x >= tb.dsr_line(DSR["indications"], n_trials)) & (tb.sharpe(net[:, -later:]) > tb.sharpe(b[:, -later:]))
    pct = np.full(len(r), -1.0)
    if fits.any():
        pct[fits] = rh.percentile(r[fits], p[fits], cost[fits], s[fits])
    changes = (held != before).any(axis=2).sum(axis=1)
    return {"changes": changes, "enough": changes >= tb.MIN_CHANGES, "open": fits, "indications": strict, "percentile": pct}


# --- F5. The good ones -----------------------------------------------------------------------------------
def stream(root: int, i: int, stage: int, block: int):
    return np.random.default_rng(np.random.SeedSequence([root, i, stage, block]))


def find_amount(i: int, root: int, n: int) -> float:
    """Skill that gives a mean advantage of GAIN over the basket, in worlds that are not used for the count."""
    sizes = [min(BLOCK, n - a) for a in range(0, n, BLOCK)]

    def gap(amount: float) -> float:
        total = 0.0
        for j, w in enumerate(sizes):
            r, p, lift = draw(cells()[i], stream(root, i, 1, j), w)
            r = np.maximum(r + amount * lift, tb.RETURN_FLOOR)
            total += (tb.sharpe((r * p).sum(axis=2) - costs(p)) - tb.sharpe(basket(r))).sum() * math.sqrt(12)
        return total / n
    low, high = 0.0, 1.0
    while gap(high) < GAIN:
        low, high = high, 2 * high
        if high > 64:
            raise ValueError("no amount gives that advantage")
    while True:
        mid = (low + high) / 2
        g = gap(mid)
        if abs(g - GAIN) <= TOLERANCE / 5:
            return mid
        low, high = (mid, high) if g < GAIN else (low, mid)


def run_cell(i: int, n_worlds: int, root: int = ROOT_SEED, n_find: int = N_FIND) -> dict:
    cell = cells()[i]
    _, later, _, n_trials = IDEAS[cell["idea"]]
    amount = find_amount(i, root, n_find) if cell["skill"] else 0.0
    enough, changes, out = 0, [], {g: {str(q): [0, 0] for q in LADDER[g]} for g in LADDER}
    for j, a in enumerate(range(0, n_worlds, BLOCK)):
        r, p, lift = draw(cell, stream(root, i, 2, j), min(BLOCK, n_worlds - a))
        g = grade(np.maximum(r + amount * lift, tb.RETURN_FLOOR), p, later, n_trials)
        enough += int(g["enough"].sum())
        changes.append(g["changes"])
        for name, row in out.items():
            for q in LADDER[name]:
                ok = g[name] & (g["percentile"] >= q)
                row[str(q)][0] += int((ok & g["enough"]).sum())                   # what the door lets through
                row[str(q)][1] += int(ok.sum())                                   # the same without asking for the 30 months
    return {**cell, "signal": list(cell["signal"]) if cell["idea"] == "6-12" else cell["signal"], "case": i, "amount": amount,
            "worlds": n_worlds, "enough": enough, "median_changes": float(np.median(np.concatenate(changes))), "passed": out}


# --- F6. The decision, written before the run ------------------------------------------------------------
def rate(row: dict, name: str, q: float) -> tuple[float, float]:
    """``(share, upper end)`` among the worlds with 30 months with a change: without them the idea does not run."""
    k = row["passed"][name][str(q)][0]
    return k / row["enough"], wilson(k, row["enough"])[2]


def worst(rows: list[dict], idea: str, name: str, q: float) -> dict:
    found = [(rate(r, name, q)[1], r) for r in rows if r["idea"] == idea and not r["skill"] and r["enough"] >= MIN_ENOUGH]
    if not found:
        raise ValueError(f"{idea}: no case has {MIN_ENOUGH} worlds with 30 months with a change")
    return max(found, key=lambda x: x[0])[1]


def choose(rows: list[dict]) -> dict:
    """For each idea and grade, the first percentile of its ladder whose worst upper end is LIMIT or less; ``None`` if none is."""
    return {idea: {name: first_step(rows, idea, name) for name in LADDER} for idea in IDEAS}


def first_step(rows: list[dict], idea: str, name: str):
    """The first percentile of the ladder at LIMIT or less, or ``None``."""
    return next((q for q in LADDER[name] if rate(worst(rows, idea, name, q), name, q)[1] <= LIMIT), None)


def by_memory(rows: list[dict]) -> dict:
    """For information (F6 does not use it): the same step for 6-12, with the cases of one memory only."""
    out = {}
    for m in sorted({s[0] for s in SIGNALS}, reverse=True):
        some = [r for r in rows if r["idea"] == "6-12" and not r["skill"] and r["signal"][0] == m]
        if not some:
            continue
        decide = [r for r in some if r["enough"] >= MIN_ENOUGH]
        out[m] = {"median_changes": [min(r["median_changes"] for r in some), max(r["median_changes"] for r in some)],
                  **{n: first_step(decide, "6-12", n) if decide else "not measured" for n in LADDER}}
    return out


def too_few(rows: list[dict]) -> list[str]:
    """Cases without skill that do not decide because under MIN_ENOUGH of their worlds have 30 months with a change."""
    return [f"{r['idea']} ({_where(r)})" for r in rows if not r["skill"] and r["enough"] < MIN_ENOUGH]


def _where(r: dict) -> str:
    s = f"memory {r['signal'][0]}, against {r['signal'][1]}" if r["idea"] == "6-12" else r["signal"]
    return f"{s}, {r['noise']}, mean {r['mean']}"


def tables(rows: list[dict]) -> str:
    chosen = choose(rows)
    out = ["# Rules that buy what fell: tables", "", "Synthetic data only: 0 trials, no verdict, not evidence of an edge in any market. "
           "Shares in %, among the worlds with 30 months with a change.", "", "## The decision (F6)", "",
           "| Idea | Grade | Percentile of today | Percentile that stays at 10 % or less |", "|---|---|---|---|"]
    for idea, row in chosen.items():
        out += [f"| {idea} | {n} | {LADDER[n][0]:g} | {'none' if q is None else f'{q:g}'} |" for n, q in row.items()]
    few = too_few(rows)
    out += ["", f"Cases that do not decide, with under {MIN_ENOUGH} worlds with 30 months with a change: {'; '.join(few) if few else 'none'}."]
    out += ["", "## 6-12 by the memory of its signal (for information, it decides nothing)", "",
            "| Memory | Median of months with a change, lowest to highest case | Open | Indications |", "|---|---|---|---|"]
    for m, x in by_memory(rows).items():
        low, high = x["median_changes"]
        a, b = ("none" if x[n] is None else x[n] if isinstance(x[n], str) else f"{x[n]:g}" for n in LADDER)
        out.append(f"| {m} | {low:g} to {high:g} | {a} | {b} |")
    out += ["", "## The two numbers of each step", "",
            "The skill of the good ones is added exactly where the rule has its money, so they lose little with a higher percentile. "
            "A real skill, less exact, would lose more (F5).", "", "| Idea | Grade | Percentile | Worst false (upper end) | Where | Good ones recognized, lowest to highest |",
            "|---|---|---|---|---|---|"]
    for idea in IDEAS:
        for name, steps in LADDER.items():
            for q in steps:
                bad = worst(rows, idea, name, q)
                a, b = rate(bad, name, q)
                good = [100 * r["passed"][name][str(q)][0] / r["enough"] for r in rows
                        if r["idea"] == idea and r["skill"] and r["enough"] >= MIN_ENOUGH]
                g = f"{min(good):.1f} to {max(good):.1f}" if good else "not measured"
                out.append(f"| {idea} | {name} | {q:g} | {100 * a:.2f} ({100 * b:.2f}) | {_where(bad)} | {g} |")
    out += ["", "## Every case", "", "\"All\": share of all the worlds that pass, with the 30 months asked for / not asked for.", "",
            "| Idea | Case | Skill | Median changes | Has 30 months | Open, 95 | Open, 95, all | Open, 97.5 | Open, 99 | Indications, 90 | Decides |",
            "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        def f(name, q):
            return f"{100 * rate(r, name, q)[0]:.2f}" if r["enough"] else "-"
        a, b = (100 * v / r["worlds"] for v in r["passed"]["open"]["95.0"])
        ok = "yes" if r["enough"] >= MIN_ENOUGH and not r["skill"] else "no"
        out.append(f"| {r['idea']} | {_where(r)} | {'good' if r['skill'] else 'none'} | {r['median_changes']:g} | {100 * r['enough'] / r['worlds']:.1f} | {f('open', 95.0)} | "
                   f"{a:.2f} / {b:.2f} | {f('open', 97.5)} | {f('open', 99.0)} | {f('indications', 90.0)} | {ok} |")
    return "\n".join(out) + "\n"
