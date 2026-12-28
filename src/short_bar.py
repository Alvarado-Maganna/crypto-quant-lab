"""Phase 9, study of a door for rules with shorts or debt, and for rules that decide twice a year (amendment 4, G5 and G8). Synthetic data only: 0 trials, no verdict.

Invented markets, monthly returns in excess of cash. Weights may be negative (shorts) or add up to more than 1 (debt).
Arrays have shape ``(worlds, months, markets)``. Every rate is per month unless it says annual. All the numbers are ASSUMED.
"""

from __future__ import annotations

import math

import numpy as np

from src import team_bar as tb
from src.power_map import wilson

COST = 0.0034                                      # per side, on every change of weight (PF5)
BORROW = 0.01 / 12                                 # fee on what is sold short, 1 % a year
SPREAD = 0.015 / 12                                # what the debt pays above cash, 1.5 % a year
YEARS = {19: 225, 30: 360}
MEANS = (0.0, 0.3, 0.6, 0.9)
# kind -> (markets, correlation, reference). "basket": the markets always held at 1; "cash": a Sharpe ratio above 0
KINDS = {
    "timing": (1, 0.0, "basket"),                  # one market, long or short with all the money
    "tilt": (1, 0.0, "basket"),                    # one market, 50 or 150 % of the money
    "trend": (10, 0.3, "cash"),                    # each market long or short, 1/10 each
    "neutral": (10, 0.5, "cash"),                  # the better half long, the other half short, 1 on each side
    "twice": (10, 0.7, "basket"),                  # no shorts, no debt: the better half, chosen twice a year
}
FALSE = ("random", "price")                        # signals without skill: a random path, or the sign of the last 12 months
SWITCH = {"timing": 0.15, "tilt": 0.15, "trend": 0.15, "neutral": 0.15, "twice": 0.05}   # chance of a new season or random signal a month
HOLD = 6                                           # months between two decisions of "twice"
AMOUNT = {"timing": 0.49, "tilt": 0.40, "trend": 0.22, "neutral": 0.26, "twice": 0.18}   # yearly Sharpe that a season adds: 0.40 net, 0.10 above a basket
NOISES = ("fat", "crisis")
WARMUP = 12
DOORS = tuple((d, p) for d in (0.50, 0.65, 0.80) for p in (90.0, 95.0, 97.5))
TRIALS = (26, 34, 60)
LIMIT = 0.10                                       # as in T7 of M1: upper end of the false passes
N_WORLDS, BLOCK, ROOT_SEED = 20_000, 1_000, 20261230


def cells() -> list[dict]:
    out = [dict(kind=k, years=y, noise=n, mean=m, signal=s, skill=False)
           for k in KINDS for y in YEARS for n in NOISES for m in MEANS for s in FALSE if not (s == "price" and n == "crisis")]
    return out + [dict(kind=k, years=y, noise=n, mean=0.3, signal="season", skill=True) for k in KINDS for y in YEARS for n in NOISES]


def weights(kind: str, s: np.ndarray) -> np.ndarray:
    """From a score per market and month (larger = better) to the weights of the account."""
    if kind == "timing":
        return np.where(s > 0, 1.0, -1.0)
    if kind == "tilt":
        return np.where(s > 0, 1.5, 0.5)
    k = s.shape[2]
    if kind == "trend":
        return np.where(s > 0, 1.0, -1.0) / k
    if kind == "twice":                            # the decision of months 0, 6, 12... is kept until the next one
        s = s[:, np.arange(s.shape[1]) // HOLD * HOLD]
        return (s.argsort(axis=2).argsort(axis=2) >= k // 2) / (k // 2)
    rank = s.argsort(axis=2).argsort(axis=2)
    return np.where(rank >= k // 2, 1.0, -1.0) / (k // 2)


def draw(cell: dict, rng, w: int) -> tuple[np.ndarray, np.ndarray]:
    """``(returns, weights)`` of the graded months."""
    k, rho, _ = KINDS[cell["kind"]]
    t, vol = YEARS[cell["years"]] + WARMUP, tb.VOL
    base = np.full((w, t, 1), cell["mean"] / math.sqrt(12))
    r_all, scale = np.full((w, t, 1), rho), np.ones((w, t, 1))
    if cell["noise"] == "crisis":
        c, f = tb.crisis_path(rng, w, t)[:, :, None], tb.crisis_share()
        low = tb.CRISIS_DRIFT / vol
        base = np.where(c, low, (cell["mean"] / math.sqrt(12) - f * low) / (1 - f))
        r_all, scale = np.where(c, tb.CRISIS_RHO, r_all), np.where(c, tb.CRISIS_VOL, 1.0)
    z = np.sqrt(r_all) * rng.standard_normal((w, t, 1)) + np.sqrt(1 - r_all) * rng.standard_normal((w, t, k))
    z = z * np.sqrt(2 / rng.chisquare(4, (w, t, 1)))                      # fat tails, extreme months for all at once
    path = np.stack([tb.markov(rng, w, t, SWITCH[cell["kind"]], SWITCH[cell["kind"]]) for _ in range(k)], axis=2)
    lift = np.where(path, 1, -1) * AMOUNT[cell["kind"]] / math.sqrt(12) if cell["skill"] else 0.0
    r = np.maximum(vol * (base + lift + scale * z), tb.RETURN_FLOOR)
    if cell["signal"] == "price":
        past = np.concatenate([np.zeros((w, 1, k)), np.cumsum(r, axis=1)], axis=1)
        score = np.zeros((w, t, k))
        score[:, WARMUP:] = past[:, WARMUP:t] - past[:, :t - WARMUP]      # only months before the one it trades
    else:                                                                 # ties of the ranking are broken by a slow random score
        score = np.where(path, 1.0, -1.0) + 1e-3 * rng.standard_normal((w, 1, k))
    return r[:, WARMUP:], weights(cell["kind"], score)[:, WARMUP:]


def charges(p: np.ndarray, cost: float = COST) -> np.ndarray:
    """Trading, borrowing of the shorts and interest of the debt, each month."""
    before = np.concatenate([np.zeros_like(p[:, :1]), p[:, :-1]], axis=1)
    short, long = np.maximum(-p, 0).sum(axis=2), np.maximum(p, 0).sum(axis=2)
    return cost * np.abs(p - before).sum(axis=2) + BORROW * short + SPREAD * np.maximum(long - 1, 0)


def percentile(r: np.ndarray, p: np.ndarray, cost: np.ndarray, own: np.ndarray) -> np.ndarray:
    t = r.shape[1]
    below, shifts = np.zeros(len(r)), range(tb.SHIFT_MIN, t - tb.SHIFT_MIN)
    for h in shifts:
        below += tb.sharpe(np.einsum("wtk,wtk->wt", np.roll(p, h, axis=1), r) - np.roll(cost, h, axis=1)) < own
    return 100 * below / len(shifts)


def reference(kind: str, r: np.ndarray) -> np.ndarray:
    """Monthly returns to beat: the markets always held at 1, first purchase included, or cash (0)."""
    b = r.mean(axis=2)
    b[:, 0] -= COST
    return b if KINDS[kind][2] == "basket" else np.zeros_like(b)


def grade(kind: str, r: np.ndarray, p: np.ndarray) -> dict:
    """What every door needs, per world. An account that loses everything in a month fails."""
    cost = charges(p)
    net = (p * r).sum(axis=2) - cost
    before = np.concatenate([np.zeros_like(p[:, :1]), p[:, :-1]], axis=1)
    changes = (np.abs(p - before) > 1e-12).any(axis=2).sum(axis=1)
    s, years = tb.sharpe(net), r.shape[1] // 12
    blocks = net[:, :years * 12].reshape(len(r), years, 12)
    best = np.argmax(np.prod(1 + blocks, axis=2), axis=1)
    rest = blocks.sum(axis=(1, 2)) - blocks[np.arange(len(r)), best].sum(axis=1)
    twice = net - charges(p, COST) + charges(p, 0.0)                      # the trading cost once more
    ruined = (net <= -1).any(axis=1)
    base = (changes >= tb.MIN_CHANGES) & (s > tb.sharpe(reference(kind, r))) & (tb.sharpe(twice) > 0) & (rest > 0) & ~ruined
    x = tb.t_ratio(net)
    ask = base & (x >= tb.dsr_line(min(d for d, _ in DOORS), TRIALS[0]))
    pct = np.full(len(r), -1.0)
    if ask.any():
        pct[ask] = percentile(r[ask], p[ask], cost[ask], s[ask])
    path = np.cumprod(np.maximum(1 + net, 0.0), axis=1)
    fall = 1 - path / np.maximum(np.maximum.accumulate(path, axis=1), 1.0)
    return {"sharpe": s, "t": x, "base": base, "pct": pct, "half": fall.max(axis=1) >= 0.5, "ruined": ruined}


def run_cell(index: int, n_worlds: int = N_WORLDS, root: int = ROOT_SEED, block: int = BLOCK) -> dict:
    cell = cells()[index]
    count, sums = np.zeros((len(DOORS), len(TRIALS)), dtype=int), np.zeros(3)
    for j, a in enumerate(range(0, n_worlds, block)):
        w = min(block, n_worlds - a)
        g = grade(cell["kind"], *draw(cell, np.random.default_rng(np.random.SeedSequence([root, index, j])), w))
        count += [[int((g["base"] & (g["t"] >= tb.dsr_line(d, n)) & (g["pct"] >= q)).sum()) for n in TRIALS] for d, q in DOORS]
        sums += g["sharpe"].sum() * math.sqrt(12), g["half"].sum(), g["ruined"].sum()
    s, half, ruined = sums / n_worlds
    return {**cell, "index": index, "n_worlds": n_worlds, "count": count.tolist(), "sharpe": s, "half": half, "ruined": ruined}


def worst(rows: list[dict], door: tuple, kind: str) -> dict:
    """World without skill and N with the most false passes."""
    i, out = DOORS.index(door), {"high": -1.0}
    for row in rows:
        if row["kind"] == kind and not row["skill"]:
            for n, c in zip(TRIALS, row["count"][i]):
                p, _, high = wilson(c, row["n_worlds"])
                if high > out["high"]:
                    out = {"p": p, "high": high, "n_trials": n, "index": row["index"]}
    return out


def recognized(rows: list[dict], door: tuple, kind: str, years: int = 19, noise: str = "fat", n_trials: int = 34) -> float:
    row = next(x for x in rows if x["skill"] and (x["kind"], x["years"], x["noise"]) == (kind, years, noise))
    return row["count"][DOORS.index(door)][TRIALS.index(n_trials)] / row["n_worlds"]


def choose(rows: list[dict]) -> tuple | None:
    """V5: one door for every kind. ``None`` = none qualifies."""
    left = [d for d in DOORS if max(worst(rows, d, k)["high"] for k in KINDS) <= LIMIT]
    if not left:
        return None
    value = {d: sum(recognized(rows, d, k) for k in KINDS) / len(KINDS) - max(worst(rows, d, k)["p"] for k in KINDS) for d in left}
    top = max(value.values())
    return max(d for d in left if top - value[d] < tb.TIE)                # a tie goes to the most demanding


# --- V6. How much debt hurts ------------------------------------------------------------------------------
LEVERS = (1.0, 1.5, 2.0, 3.0)
MAINTENANCE = 0.25                                 # the broker closes when what is yours is under 25 % of what you hold


def margin_fall(lever: float) -> float:
    """Fall of the market inside a month, from its start, that sounds the margin call."""
    return (1 - MAINTENANCE * lever) / (lever * (1 - MAINTENANCE)) if lever > 1 else math.inf


def ladder(noise: str, good: bool, n_worlds: int = N_WORLDS, root: int = ROOT_SEED, block: int = BLOCK) -> list[dict]:
    """One market for 19 years, always held with each size. A good strategy has a yearly Sharpe ratio of 0.40, a bad one 0."""
    cell = dict(kind="tilt", years=19, noise=noise, mean=0.40 if good else 0.0, signal="random", skill=False)
    sums = {x: np.zeros(4) for x in LEVERS}
    ends = {x: [] for x in LEVERS}
    for j, a in enumerate(range(0, n_worlds, block)):
        w = min(block, n_worlds - a)
        r, _ = draw(cell, np.random.default_rng(np.random.SeedSequence([root, 9000 + 2 * NOISES.index(noise) + good, j])), w)
        for x in LEVERS:
            net = x * r[:, :, 0] - SPREAD * (x - 1)
            alive = np.cumprod(np.maximum(1 + net, 0.0), axis=1)
            fall = 1 - alive / np.maximum(np.maximum.accumulate(alive, axis=1), 1.0)
            sums[x] += (fall.max(axis=1) >= 0.5).sum(), (r[:, :, 0].min(axis=1) <= -margin_fall(x)).sum(), (alive[:, -1] < 1).sum(), (alive[:, -1] <= 0).sum()
            ends[x].append(alive[:, -1])
    return [{"lever": x, "noise": noise, "good": good, "half": sums[x][0] / n_worlds, "margin_call": sums[x][1] / n_worlds,
             "loses": sums[x][2] / n_worlds, "nothing_left": sums[x][3] / n_worlds, "median_of_1000": 1000 * float(np.median(np.concatenate(ends[x])))}
            for x in LEVERS]


def tables(rows: list[dict], steps: list[dict]) -> str:
    """V7, in Markdown. No interpretation."""
    door = choose(rows)
    out = ["# Rules with shorts or debt: tables", "", "Synthetic data only: 0 trials, no verdict, not evidence of an edge in any market. Shares in %.", "",
           f"Door chosen by the rule: **{'none qualifies' if door is None else f'DSR >= {door[0]:.2f}, percentile >= {door[1]:g}'}**", "",
           "| Kind | DSR | Percentile | Worst false (upper end) | Where | Good, 19 y | Good, 30 y | Good, 19 y, crisis |", "|" + "---|" * 8]
    for k in KINDS:
        for d in DOORS:
            f = worst(rows, d, k)
            c = cells()[f["index"]]
            got = [recognized(rows, d, k, 19), recognized(rows, d, k, 30), recognized(rows, d, k, 19, "crisis")]
            out.append(f"| {k} | {d[0]:.2f} | {d[1]:g} | {100 * f['p']:.2f} ({100 * f['high']:.2f}) | {c['years']} y, {c['noise']}, mean {c['mean']}, "
                       f"{c['signal']}, N {f['n_trials']} | " + " | ".join(f"{100 * x:.1f}" for x in got) + " |")
    out += ["", "## Falls of the good ones", "", "| Kind | Years | Noise | Sharpe | Touches a fall of 50 % | Loses everything in one month |", "|" + "---|" * 6]
    out += [f"| {r['kind']} | {r['years']} | {r['noise']} | {r['sharpe']:.2f} | {100 * r['half']:.1f} | {100 * r['ruined']:.2f} |" for r in rows if r["skill"]]
    out += ["", "## The same market with more debt, 19 years", "",
            "| Noise | Sharpe | Size | Touches a fall of 50 % | Margin call | Ends below the start | Nothing left | Median of 1,000 |", "|" + "---|" * 8]
    out += [f"| {s['noise']} | {'0.40' if s['good'] else '0.00'} | {s['lever']:g}x | {100 * s['half']:.1f} | {100 * s['margin_call']:.1f} | "
            f"{100 * s['loses']:.1f} | {100 * s['nothing_left']:.2f} | {s['median_of_1000']:,.0f} |" for s in steps]
    return "\n".join(out) + "\n"
