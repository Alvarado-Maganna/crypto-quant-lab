"""Phase 9, study of a door for rules with shorts or debt, and for rules that decide twice a year (amendment 4, G5 and G8). Synthetic data only: 0 trials, no verdict.

Invented markets, monthly returns in excess of cash. Weights may be negative (shorts) or add up to more than 1 (debt).
Arrays have shape ``(worlds, months, markets)``. Every rate is per month unless it says annual. All the numbers are ASSUMED.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.signal import lfilter
from scipy.stats import norm

from src import team_bar as tb
from src.power_map import wilson

COST = 0.0034                                      # per side, on every change of weight (PF5)
BORROW = 0.01 / 12                                 # fee on what is sold short, 1 % a year
SPREAD = 0.015 / 12                                # what the debt pays above cash, 1.5 % a year
YEARS = {19: 225, 30: 360}
MEANS = (0.0, 0.3, 0.6, 0.9)
# kind -> (markets, correlation, reference). "basket": the markets always held at 1; "first": the first market always held;
# "cash": a Sharpe ratio above 0
KINDS = {
    "timing": (1, 0.0, "basket"),                  # one market, long or short with all the money
    "tilt": (1, 0.0, "basket"),                    # one market, 50 or 150 % of the money
    "trend": (10, 0.3, "cash"),                    # each market long or short, 1/10 each
    "neutral": (10, 0.5, "cash"),                  # the better half long, the other half short, 1 on each side
    "twice": (10, 0.7, "basket"),                  # no shorts, no debt: the better half, chosen twice a year
    "slow": (1, 0.0, "basket"),                    # one market, between 50 and 150 % of the money, moved a little each month
    "mix": (11, 0.3, "first"),                     # 80 % in the first market, always, and 20 % in "trend" with the other ten
}
CORE = ("timing", "tilt", "trend", "neutral", "twice")   # the kinds that choose the door (V5); the others only report
FALSE = ("random", "price")                        # signals without skill: a random path, or the sign of the last 12 months
SWITCH = {"timing": 0.15, "tilt": 0.15, "trend": 0.15, "neutral": 0.15, "twice": 0.05, "mix": 0.15}   # chance of a new season or random signal a month
HOLD = 6                                           # months between two decisions of "twice"
AMOUNT = {"timing": 0.49, "tilt": 0.40, "trend": 0.22, "neutral": 0.26, "twice": 0.18, "mix": 0.22}   # yearly Sharpe that a season adds: 0.40 net, 0.10 above a basket
PREMIUM = 0.31                                     # "neutral": yearly Sharpe of one standard deviation of the fixed premium of a market
MEMORY, SLOW_AMOUNT = 0.99, 1.00                   # "slow": monthly memory of its signal, and yearly Sharpe that one deviation of it adds
VALUE = 0.9                                        # "value": how much the signal of "slow" moves against the return of the month before
LONG = (0.025, 0.10)                               # "long": chance a month to go short and to go back; 80 % long, changes 4 % of the months
SIZE_MOVE, PERMUTATIONS = 0.25, 200
NOISES = ("fat", "crisis")
WARMUP = 12
DOORS = tuple((d, p) for d in (0.50, 0.65, 0.80) for p in (90.0, 95.0, 97.5))
TRIALS = (26, 34, 60)
LIMIT = 0.10                                       # as in T7 of M1: upper end of the false passes
N_WORLDS, BLOCK, ROOT_SEED = 20_000, 1_000, 20261230


def cells() -> list[dict]:
    """``core``: its kind counts for the choice of the door. The first 140 are those of the first version, in the same order."""
    def case(k, y, n, m, s, skill=False, core=True):
        return dict(kind=k, years=y, noise=n, mean=m, signal=s, skill=skill, core=core)
    both = [(y, n) for y in YEARS for n in NOISES]
    out = [case(k, y, n, m, s) for k in CORE for y, n in both for m in MEANS for s in FALSE if not (s == "price" and n == "crisis")]
    out += [case(k, y, n, 0.3, "season", True) for k in CORE for y, n in both]
    out += [case("trend", y, n, m, "long") for y, n in both for m in MEANS]
    for k in ("slow", "mix"):
        out += [case(k, y, n, m, "random", core=False) for y, n in both for m in MEANS]
        out += [case(k, y, n, 0.3, "season", True, False) for y, n in both]
    out += [case("neutral", y, n, 0.3, s, s == "premium", s == "fixed") for s in ("fixed", "premium") for y, n in both]
    return out + [case("slow", y, n, m, "value", core=False) for y, n in both for m in MEANS]


def weights(kind: str, s: np.ndarray) -> np.ndarray:
    """From a score per market and month (larger = better) to the weights of the account."""
    if kind == "timing":
        return np.where(s > 0, 1.0, -1.0)
    if kind == "tilt":
        return np.where(s > 0, 1.5, 0.5)
    if kind == "slow":
        return 0.5 + norm.cdf(s)
    k = s.shape[2]
    if kind == "mix":
        p = np.where(s > 0, 0.2, -0.2) / (k - 1)
        p[:, :, 0] = 0.8
        return p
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
    kind, signal = cell["kind"], cell["signal"]
    if kind == "slow":
        e = rng.standard_normal((w, t, 1)) * math.sqrt(1 - MEMORY ** 2)
        e[:, 0] /= math.sqrt(1 - MEMORY ** 2)
        if signal == "value":                                             # dear after a rise, cheap after a fall: it knows nothing about the future
            x = base + scale * z - cell["mean"] / math.sqrt(12)
            e[:, 1:] = math.sqrt(1 - VALUE ** 2) * e[:, 1:] - VALUE * math.sqrt(1 - MEMORY ** 2) * x[:, :-1]
        path = lfilter([1.0], [1.0, -MEMORY], e, axis=1)
        lift = path * SLOW_AMOUNT / math.sqrt(12) if cell["skill"] else 0.0
    else:
        leave, enter = LONG if signal == "long" else (SWITCH[kind],) * 2
        path = np.stack([tb.markov(rng, w, t, leave, enter) for _ in range(k)], axis=2)
        lift = np.where(path, 1, -1) * AMOUNT[kind] / math.sqrt(12) if signal == "season" else 0.0
        if kind == "mix":
            lift = lift * (np.arange(k) > 0)                              # it knows nothing about the first market
    if signal in ("fixed", "premium"):                                    # some markets pay more, always; "fixed" does not know which
        own, other = rng.standard_normal((2, w, 1, k))
        lift = PREMIUM / math.sqrt(12) * (own - own.mean(axis=2, keepdims=True))
        likes = own if signal == "premium" else other
    r = np.maximum(vol * (base + lift + scale * z), tb.RETURN_FLOOR)
    if signal == "price":
        past = np.concatenate([np.zeros((w, 1, k)), np.cumsum(r, axis=1)], axis=1)
        score = np.zeros((w, t, k))
        score[:, WARMUP:] = past[:, WARMUP:t] - past[:, :t - WARMUP]      # only months before the one it trades
    elif kind == "slow":
        score = path
    elif signal in ("fixed", "premium"):
        score = likes + np.where(path, 0.75, -0.75)
    else:                                                                 # ties of the ranking are broken by a slow random score
        score = np.where(path, 1.0, -1.0) + 1e-3 * rng.standard_normal((w, 1, k))
    return r[:, WARMUP:], weights(kind, score)[:, WARMUP:]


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


def percentile_markets(r: np.ndarray, p: np.ndarray, cost: np.ndarray, own: np.ndarray) -> np.ndarray:
    """The other question for "neutral": the same table with its columns given to other markets, for all the months."""
    below, rng = np.zeros(len(r)), np.random.default_rng(0)
    for _ in range(PERMUTATIONS):
        below += tb.sharpe(np.einsum("wtk,wtk->wt", p[:, :, rng.permutation(p.shape[2])], r) - cost) < own
    return 100 * below / PERMUTATIONS


def reference(kind: str, r: np.ndarray) -> np.ndarray:
    """Monthly returns to beat: the markets always held at 1, first purchase included, or cash (0)."""
    b = r[:, :, 0].copy() if KINDS[kind][2] == "first" else r.mean(axis=2)
    b[:, 0] -= COST
    return np.zeros_like(b) if KINDS[kind][2] == "cash" else b


def grade(kind: str, r: np.ndarray, p: np.ndarray) -> dict:
    """What every door needs, per world. An account that loses everything in a month fails."""
    cost = charges(p)
    net = (p * r).sum(axis=2) - cost
    before = np.concatenate([np.zeros_like(p[:, :1]), p[:, :-1]], axis=1)
    # V3: it enters, leaves or changes side, or its size moves by SIZE_MOVE or more, against the month before
    changes = ((np.sign(p) != np.sign(before)) | (np.abs(p - before) >= SIZE_MOVE)).any(axis=2).sum(axis=1)
    s, years = tb.sharpe(net), r.shape[1] // 12
    blocks = net[:, :years * 12].reshape(len(r), years, 12)
    best = np.argmax(np.prod(1 + blocks, axis=2), axis=1)
    rest = blocks.sum(axis=(1, 2)) - blocks[np.arange(len(r)), best].sum(axis=1)
    twice = net - charges(p, COST) + charges(p, 0.0)                      # the trading cost once more
    ruined = (net <= -1).any(axis=1)
    free = (s > tb.sharpe(reference(kind, r))) & (tb.sharpe(twice) > 0) & (rest > 0) & ~ruined
    x = tb.t_ratio(net)
    ask = free & (x >= tb.dsr_line(min(d for d, _ in DOORS), TRIALS[0]))
    pct, pct_markets = np.full(len(r), -1.0), np.full(len(r), -1.0)
    if ask.any():
        pct[ask] = percentile(r[ask], p[ask], cost[ask], s[ask])
        if kind == "neutral":
            pct_markets[ask] = percentile_markets(r[ask], p[ask], cost[ask], s[ask])
    path = np.cumprod(np.maximum(1 + net, 0.0), axis=1)
    fall = 1 - path / np.maximum(np.maximum.accumulate(path, axis=1), 1.0)
    enough = changes >= tb.MIN_CHANGES
    return {"sharpe": s, "t": x, "base": free & enough, "free": free, "enough": enough, "pct": pct, "pct_markets": pct_markets, "half": fall.max(axis=1) >= 0.5, "ruined": ruined}


COUNTS = {"count": ("base", "pct"), "count_free": ("free", "pct"), "count_markets": ("base", "pct_markets")}


def run_cell(index: int, n_worlds: int = N_WORLDS, root: int = ROOT_SEED, block: int = BLOCK) -> dict:
    """``count``: worlds that pass, by door and N. ``count_free``: without asking for 30 months with a change.
    ``count_markets``: with the percentile against other markets and not other dates (only "neutral")."""
    cell = cells()[index]
    counts = {name: np.zeros((len(DOORS), len(TRIALS)), dtype=int) for name in COUNTS}
    sums = np.zeros(4)
    for j, a in enumerate(range(0, n_worlds, block)):
        w = min(block, n_worlds - a)
        g = grade(cell["kind"], *draw(cell, np.random.default_rng(np.random.SeedSequence([root, index, j])), w))
        for name, (who, pct) in COUNTS.items():
            counts[name] += [[int((g[who] & (g["t"] >= tb.dsr_line(d, n)) & (g[pct] >= q)).sum()) for n in TRIALS] for d, q in DOORS]
        sums += g["sharpe"].sum() * math.sqrt(12), g["half"].sum(), g["ruined"].sum(), g["enough"].sum()
    s, half, ruined, enough = sums / n_worlds
    if cell["kind"] != "neutral":
        del counts["count_markets"]
    return {**cell, "index": index, "n_worlds": n_worlds, **{k: v.tolist() for k, v in counts.items()},
            "sharpe": s, "half": half, "ruined": ruined, "enough": enough}


def worst(rows: list[dict], door: tuple, kind: str, what: str = "count") -> dict:
    """World without skill and N with the most false passes."""
    i, out = DOORS.index(door), {"high": -1.0}
    for row in rows:
        if row["kind"] == kind and not row["skill"]:
            for n, c in zip(TRIALS, row[what][i]):
                p, _, high = wilson(c, row["n_worlds"])
                if high > out["high"]:
                    out = {"p": p, "high": high, "n_trials": n, "index": row["index"]}
    return out


def recognized(rows: list[dict], door: tuple, kind: str, years: int = 19, noise: str = "fat", n_trials: int = 34,
               signal: str = "season", what: str = "count") -> float:
    row = next(x for x in rows if x["skill"] and (x["kind"], x["years"], x["noise"], x["signal"]) == (kind, years, noise, signal))
    return row[what][DOORS.index(door)][TRIALS.index(n_trials)] / row["n_worlds"]


def values(rows: list[dict]) -> dict:
    """For each door: worst upper end, mean of the good ones recognized, and the difference that V5 compares."""
    out = {}
    for d in DOORS:
        bad = [worst(rows, d, k) for k in CORE]
        good = sum(recognized(rows, d, k) for k in CORE) / len(CORE)
        out[d] = {"high": max(b["high"] for b in bad), "good": good, "value": good - max(b["p"] for b in bad)}
    return out


def choose(rows: list[dict]) -> tuple | None:
    """V5: one door for every kind. ``None`` = none qualifies."""
    v = values(rows)
    left = [d for d in DOORS if v[d]["high"] <= LIMIT]
    if not left:
        return None
    top = max(v[d]["value"] for d in left)
    return max(d for d in left if top - v[d]["value"] < tb.TIE)           # a tie goes to the most demanding


# --- V6. How much debt and shorts hurt ----------------------------------------------------------------------
LEVERS = (1.0, 1.5, 2.0, 3.0, -1.0, -2.0)          # negative: sold short
MAINTENANCE = 0.25                                 # the broker closes when what is yours is under 25 % of the position


def margin_move(lever: float) -> float:
    """Move against the position inside a month, from its start, that sounds the margin call: a fall if it is long, a rise if short."""
    s, m = abs(lever), MAINTENANCE
    if lever < 0:
        return (1 - m * s) / (s * (1 + m))
    return (1 - m * s) / (s * (1 - m)) if s > 1 else math.inf


def ladder(noise: str, good: bool, n_worlds: int = N_WORLDS, root: int = ROOT_SEED, block: int = BLOCK) -> list[dict]:
    """One market for 19 years, always held, or always sold short, with each size. A good position has a yearly Sharpe ratio
    of 0.40 before its fees, a bad one 0. For a short, the good market falls."""
    sums, ends = {x: np.zeros(4) for x in LEVERS}, {x: ([], []) for x in LEVERS}
    for j, a in enumerate(range(0, n_worlds, block)):
        w = min(block, n_worlds - a)
        for side in (1, -1):
            cell = dict(kind="tilt", years=19, noise=noise, mean=side * 0.40 if good else 0.0, signal="random", skill=False)
            key = [root, 9000 + 2 * NOISES.index(noise) + good, j] + ([1] if side < 0 else [])
            r = draw(cell, np.random.default_rng(np.random.SeedSequence(key)), w)[0][:, :, 0]
            for x in (x for x in LEVERS if x * side > 0):
                fee = SPREAD * max(x - 1, 0) + BORROW * max(-x, 0)
                alive = np.cumprod(np.maximum(1 + x * r - fee, 0.0), axis=1)
                fall = 1 - alive / np.maximum(np.maximum.accumulate(alive, axis=1), 1.0)
                call = (-side * r).max(axis=1) >= margin_move(x)
                sums[x] += (fall.max(axis=1) >= 0.5).sum(), call.sum(), (alive[:, -1] < 1).sum(), (alive[:, -1] <= 0).sum()
                ends[x][0].append(alive[:, -1])
                ends[x][1].append(np.prod(np.maximum(1 + x * r, 0.0), axis=1))
    return [{"lever": x, "noise": noise, "good": good, "half": sums[x][0] / n_worlds, "margin_call": sums[x][1] / n_worlds,
             "loses": sums[x][2] / n_worlds, "nothing_left": sums[x][3] / n_worlds,
             "median_of_1000": 1000 * float(np.median(np.concatenate(ends[x][0]))),
             "median_without_fees": 1000 * float(np.median(np.concatenate(ends[x][1])))} for x in LEVERS]


def tables(rows: list[dict], steps: list[dict]) -> str:
    """V7, in Markdown. No interpretation."""
    door, v = choose(rows), values(rows)

    def pct(x):
        return f"{100 * x:.1f}"

    def line(k, d, what, signal="season"):
        f = worst(rows, d, k, what)
        c = cells()[f["index"]]
        got = [recognized(rows, d, k, y, n, 34, signal, what) for y, n in ((19, "fat"), (30, "fat"), (19, "crisis"))]
        return (f"{d[0]:.2f} | {d[1]:g} | {100 * f['p']:.2f} ({100 * f['high']:.2f}) | {c['years']} y, {c['noise']}, mean {c['mean']}, {c['signal']}, "
                f"N {f['n_trials']} | " + " | ".join(map(pct, got)) + " |")
    head = " DSR | Percentile | Worst false (upper end) | Where | Good, 19 y | Good, 30 y | Good, 19 y, crisis |"
    out = ["# Rules with shorts or debt: tables", "", "Synthetic data only: 0 trials, no verdict, not evidence of an edge in any market. Shares in %.", "",
           f"Door chosen by the rule: **{'none qualifies' if door is None else f'DSR >= {door[0]:.2f}, percentile >= {door[1]:g}'}**", "",
           "## What V5 compares", "", "| DSR | Percentile | Worst upper end | Good ones, mean of the five kinds | Value |", "|" + "---|" * 5]
    out += [f"| {d[0]:.2f} | {d[1]:g} | {100 * v[d]['high']:.2f} | {pct(v[d]['good'])} | {100 * v[d]['value']:.2f} |" for d in DOORS]
    out += ["", "## Kinds that choose the door", "", "\"neutral\" includes here the worlds where some markets always pay more. Its low false passes come from its costs, "
            "not from a strict grade.", "", "| Kind |" + head, "|" + "---|" * 8]
    out += [f"| {k} | " + line(k, d, "count") for k in CORE for d in DOORS]
    out += ["", "## Kinds that only report", "", "\"slow\" is counted without asking for 30 months with a change.", "", "| Kind |" + head, "|" + "---|" * 8]
    out += ["| slow | " + line("slow", d, "count_free") for d in DOORS] + ["| mix | " + line("mix", d, "count") for d in DOORS]
    out += ["", "## \"neutral\": what the good one knows, and against what it is compared", "", "| Knows | Compared with |" + head, "|" + "---|" * 9]
    out += [f"| {'the seasons' if s == 'season' else 'who always pays more'} | {'other dates' if w == 'count' else 'other markets'} | " + line("neutral", d, w, s)
            for s in ("season", "premium") for w in ("count", "count_markets") for d in DOORS]
    out += ["", "## The good ones", "", "| Kind | Knows | Years | Noise | Sharpe | Touches a fall of 50 % | Loses everything in one month | Has 30 months with a change |",
            "|" + "---|" * 8]
    out += [f"| {r['kind']} | {r['signal']} | {r['years']} | {r['noise']} | {r['sharpe']:.2f} | {pct(r['half'])} | {100 * r['ruined']:.2f} | {pct(r['enough'])} |"
            for r in rows if r["skill"]]
    out += ["", "## The same market with more debt, or sold short, 19 years", "",
            "In excess of cash: \"ends below the start\" means that it earned less than cash, and the median of 1,000 is not a balance. "
            "After a margin call the account goes on as if nothing had been sold.", "",
            "| Noise | Sharpe | Size | Touches a fall of 50 % | Margin call | Ends below the start | Nothing left | Median of 1,000 | Without interest and fees |",
            "|" + "---|" * 9]
    out += [f"| {s['noise']} | {'0.40' if s['good'] else '0.00'} | {s['lever']:g}x | {pct(s['half'])} | {pct(s['margin_call'])} | {pct(s['loses'])} | "
            f"{100 * s['nothing_left']:.2f} | {s['median_of_1000']:,.0f} | {s['median_without_fees']:,.0f} |" for s in steps]
    return "\n".join(out) + "\n"
