"""Can the exam of the slingshot be fooled, and does it see a real one? (``experiments/phase-9-slingshot-design.md``).

Synthetic data only: invented markets, weekly returns. 0 trials, no verdict on any strategy. Each world has the 49 funds of the rule with
their real dates of birth and closing, and nothing else that is real. A "month" is a period of 4 weeks. Arrays: ``(worlds, weeks, markets)``.
"""

from __future__ import annotations

import math
from datetime import date

import numpy as np
from scipy.signal import lfilter

from src import slingshot as sl
from src import team_bar as tb
from src.power_map import wilson

FIRST_DAY, LAST_DAY = date(1996, 3, 12), date(2025, 11, 28)
STEP, YEAR = 4, 13                                 # weeks of a month; months of a year
VOL, RHO, CASH = 0.18, 0.7, 0.02                   # a year, ASSUMED
MOOD = 0.97                                        # weekly memory of the volatility
DOF = 5
CRISIS_START = 1 / 312                             # chance a week: one every six years or so
CRISES = {"long": (26, -0.72), "short": (6, -2.60)}         # weeks and mean return a year: about -36 % and -30 %. The long one is that of M1
CRISIS_VOL, CRISIS_RHO = 1.5, 0.8
VOLS, LOADS, UNEQUAL = (0.09, 0.27), (0.35, 0.90), 0.2
KINDS = ("equal", "vols", "unequal", "loads", "own", "uneven")       # and "always", added after the first review
MEANS = (0.0, 0.3, 0.6, 0.9, 1.2)
PUSHES = (0.1, 0.2, 0.4)                           # extra return a year that a slingshot gives, during two years
PUSH_WEEKS, PUSH_FULL, WAKES = 104, 2.0, (0.25, 1.5)
N_TRIALS, DOOR = 40, 95.0
LINES = (1.645, 1.960, 2.326)                      # 5, 2.5 and 1 %
LIMIT = 0.10
N_WORLDS, BLOCK = 10_000, 50
ROOT_SEED = 20261230


def cells() -> list[dict]:
    """Every case, in a fixed order (its position is part of the seed)."""
    out = [dict(kind=k, crisis=c, mean=m, push=0.0, deeper=False) for k in KINDS for c in ("none", "long") if c != "none" or k != "uneven" for m in MEANS]
    out += [dict(kind="equal", crisis=c, mean=0.3, push=p, deeper=d) for c in ("none", "long") for p in PUSHES for d in (True, False)]
    out += [dict(kind="unequal", crisis="long", mean=0.3, push=p, deeper=True) for p in PUSHES]
    out += [dict(kind=k, crisis="short", mean=m, push=0.0, deeper=False) for k in ("equal", "loads", "uneven") for m in MEANS]
    out += [dict(kind="equal", crisis="short", mean=0.3, push=p, deeper=True) for p in PUSHES]
    out += [dict(kind="always", crisis=c, mean=m, push=0.0, deeper=False) for c in ("long", "short") for m in MEANS]
    return out + [dict(kind="always", crisis="long", mean=0.3, push=p, deeper=True) for p in PUSHES]


# --- S2. Markets -----------------------------------------------------------------------------------------
def lives() -> tuple[np.ndarray, np.ndarray, int]:
    """``(first, last, weeks)``: positions of the first and last weekly close of each fund."""
    def week(day):
        return (date.fromisoformat(day) - FIRST_DAY).days // 7
    end = (LAST_DAY - FIRST_DAY).days // 7
    return np.array([week(a) for a, _ in sl.FUNDS.values()]), np.array([end if b is None else week(b) for _, b in sl.FUNDS.values()]), end + 1


def crises(rng, w: int, t: int, k: int, length: int, uneven: bool) -> tuple[np.ndarray, np.ndarray]:
    """``(crisis weeks, how hard each market is hit)``. In "uneven" each crisis hits each market between 0 and 2 times the usual."""
    left, start = np.zeros(w, int), rng.random((w, t)) < CRISIS_START
    on, hit, now = np.zeros((w, t), bool), np.ones((w, t, k) if uneven else (1, 1, 1), np.float32), np.ones((w, k))
    for i in range(t):
        new = (left == 0) & start[:, i]
        left = np.where(new, length, left)
        if uneven:
            if new.any():
                now[new] = rng.uniform(0, 2, (new.sum(), k))
            hit[:, i] = now
        on[:, i] = left > 0
        left = np.maximum(left - 1, 0)
    return on[:, :, None], hit


def crisis_share(length: int) -> float:
    return length / (length + 1 / CRISIS_START - 1)


def draw(cell: dict, rng, w: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """``(log prices with dividends, first, last)`` with one row per market: ``(w * markets, weeks)``."""
    first, last, t = lives()
    k, kind = len(first), cell["kind"]
    order = rng.random((w, k)).argsort(axis=1)                                  # which fund gets which volatility or load
    vol = np.linspace(*VOLS, k)[order][:, None, :] if kind == "vols" else np.full((w, 1, k), VOL)
    rho = np.linspace(*LOADS, k)[order][:, None, :] if kind == "loads" else np.full((w, 1, k), RHO)
    mean = np.full((w, 1, k), float(cell["mean"]))
    if kind == "unequal":                                                       # some markets always pay more
        mean = mean + UNEQUAL * rng.standard_normal((w, 1, k))
    if kind == "loads":                                                         # those tied to the rest pay more, as in the textbook
        mean = mean * np.sqrt(rho / RHO)
    moods = k if kind == "own" else 1
    e = rng.standard_normal((w, moods, t))
    e[:, :, 1:] *= math.sqrt(1 - MOOD ** 2)
    mood = np.exp(0.5 * lfilter([1.0], [1.0, -MOOD], e, axis=2) - 0.25).transpose(0, 2, 1)
    scale = 1.0
    if cell["crisis"] != "none":
        length, bad = CRISES[cell["crisis"]]
        on, hit = crises(rng, w, t, k, length, kind == "uneven")
        if kind == "always":                                                    # the same markets are hit harder in every crisis
            hit = rng.uniform(0, 2, (w, 1, k))
        f, bad = crisis_share(length), bad / VOL
        usual = hit if kind == "always" else 1.0                                # and paid for it the rest of the time: same long-run mean
        mean, rho, scale = np.where(on, bad * hit, (mean - f * bad * usual) / (1 - f)), np.where(on, np.maximum(rho, CRISIS_RHO), rho), np.where(on, CRISIS_VOL, 1.0)
    z = np.sqrt(rho) * rng.standard_normal((w, t, 1)) + np.sqrt(1 - rho) * rng.standard_normal((w, t, k))
    z = z * np.sqrt((DOF - 2) / rng.chisquare(DOF, (w, t, 1))) * scale
    step = vol / math.sqrt(sl.WEEKS) * mood * z + (vol * mean - vol ** 2 / 2 + CASH) / sl.WEEKS
    step = step.transpose(0, 2, 1).reshape(w * k, t)
    first, last = np.tile(first, w), np.tile(last, w)
    if cell["push"]:
        step = push(step, first, cell["push"], cell["deeper"], rng)
    weeks = np.arange(t)
    return np.cumsum(np.where((weeks > first[:, None]) & (weeks <= last[:, None]), step, 0.0), axis=1), first, last


def push(step: np.ndarray, first: np.ndarray, amount: float, deeper: bool, rng) -> np.ndarray:
    """A real slingshot: after a fall of one normal move or more, the market wakes up between 0.25 and 1.5 times the length of the fall
    after its low, calm or not, and rises ``amount`` a year more during two years. With ``deeper``, less if it fell less than 2 moves."""
    n, t = step.shape
    out = np.zeros((n, t))
    x, top, low, size = (np.zeros(n) for _ in range(4))
    t_top, t_low, wake = first.copy(), first.copy(), np.full(n, t + 10 ** 6)
    for i in range(t):
        live = i > first
        out[:, i] = np.where(live, step[:, i] + amount * size / sl.WEEKS * ((i >= wake) & (i < wake + PUSH_WEEKS)), 0.0)
        x += out[:, i]
        new = live & (x > top)
        top[new], low[new], t_top[new], t_low[new] = x[new], x[new], i, i
        new = live & (x < low)
        low[new], t_low[new] = x[new], i
        j = np.flatnonzero(new & (i - first >= sl.PAST))
        if len(j):
            fall = (top[j] - low[j]) / (out[j, i + 1 - sl.PAST:i + 1].std(axis=1, ddof=1) * math.sqrt(sl.WEEKS))
            j, fall = j[fall >= sl.FELL], fall[fall >= sl.FELL]
            size[j] = np.minimum(fall / PUSH_FULL, 1) if deeper else 1.0
            wake[j] = i + np.maximum(4, rng.uniform(*WAKES, len(j)) * (t_low[j] - t_top[j])).astype(int)
    return out


# --- S3. The rule and its grades -------------------------------------------------------------------------
def costs(p: np.ndarray) -> np.ndarray:
    before = np.concatenate([np.zeros_like(p[:, :1]), p[:, :-1]], axis=1)
    return tb.COST * np.abs(p - before).sum(axis=2)


def play(cell: dict, rng, w: int) -> dict:
    """One block of worlds. Per world: the exam, whether the account beats the markets always held, and the open door (OD2)."""
    x, first, last = draw(cell, rng, w)
    when = np.arange(sl.PAST + STEP - 1, x.shape[1] - STEP, STEP)
    d = sl.decide(x, when, first, last, hold=YEAR)
    r = np.where(d.alive, np.exp(x[:, when + STEP] - x[:, when]) - math.exp(CASH * STEP / sl.WEEKS), 0.0)
    k = len(x) // w
    exam = [sl.twin(r[i:i + k], sl.Decisions(*(getattr(d, f)[i:i + k] for f in d.__dataclass_fields__)), YEAR) for i in range(0, len(x), k)]

    def table(a):
        return a.reshape(w, k, -1).transpose(0, 2, 1)
    alive, ret = table(d.alive), table(r)
    base = alive / np.maximum(alive.sum(axis=2, keepdims=True), 1)
    p = sl.PARTS[table(d.state)] * base
    return {**{f: np.array([e[f] for e in exam]) for f in ("months", "t", "deeper")}, **grade(ret, p, base, alive)}


def percentile(r: np.ndarray, p: np.ndarray, cost: np.ndarray, own: np.ndarray, alive: np.ndarray) -> np.ndarray:
    """PF7 with funds that are born and close: the weight that a shift leaves on a fund without life goes to the living ones that the
    shifted account holds, in proportion; without any, to cash. Costs move with the table, as in ``src/rehearsal.py``."""
    t = r.shape[1]
    below, shifts = np.zeros(len(r)), range(tb.SHIFT_MIN, t - tb.SHIFT_MIN)
    for h in shifts:
        q = np.roll(p, h, axis=1)
        good = np.einsum("wtk,wtk->wt", q, alive.astype(float))
        gain = np.einsum("wtk,wtk->wt", q, r)                                   # r is 0 where the fund does not live
        below += tb.sharpe(gain * q.sum(axis=2) / np.where(good > 0, good, 1) - np.roll(cost, h, axis=1)) < own
    return 100 * below / len(shifts)


def grade(r: np.ndarray, p: np.ndarray, base: np.ndarray, alive: np.ndarray) -> dict:
    cost, held = costs(p), p > 0
    net, always = (r * p).sum(axis=2) - cost, (r * base).sum(axis=2) - costs(base)
    before = np.concatenate([np.zeros_like(held[:, :1]), held[:, :-1]], axis=1)
    changes = (held != before).any(axis=2).sum(axis=1)
    s, b, years = tb.sharpe(net), tb.sharpe(always), r.shape[1] // YEAR
    blocks = net[:, :years * YEAR].reshape(len(r), years, YEAR)
    best = np.argmax(np.prod(1 + blocks, axis=2), axis=1)
    rest = blocks.sum(axis=(1, 2)) - blocks[np.arange(len(r)), best].sum(axis=1)
    ask = (s > b) & (tb.sharpe(net - cost) > 0) & (rest > 0) & (changes >= tb.MIN_CHANGES) & (tb.t_ratio(net) >= tb.dsr_line(0.50, N_TRIALS))
    pct = np.full(len(r), -1.0)
    if ask.any():
        pct[ask] = percentile(r[ask], p[ask], cost[ask], s[ask], alive[ask])
    return {"wins": s > b, "door": pct >= DOOR, "sharpe": s * math.sqrt(YEAR), "always": b * math.sqrt(YEAR), "money": p.sum(axis=2).mean(axis=1),
            "changes": changes}


def run_cell(i: int, n_worlds: int = N_WORLDS, root: int = ROOT_SEED) -> dict:
    parts = [play(cells()[i], np.random.default_rng(np.random.SeedSequence([root, i, j])), min(BLOCK, n_worlds - a))
             for j, a in enumerate(range(0, n_worlds, BLOCK))]
    g = {f: np.concatenate([q[f] for q in parts]) for f in parts[0]}
    enough = g["months"] >= sl.MIN_MONTHS
    exam = {str(q): enough & (g["t"] > q) for q in LINES}
    return {**cells()[i], "case": i, "worlds": n_worlds, "enough": int(enough.sum()),
            "exam": {q: int(v.sum()) for q, v in exam.items()},
            "exam_and_wins": {q: int((v & g["wins"]).sum()) for q, v in exam.items()},
            "exam_and_door": {q: int((v & g["door"]).sum()) for q, v in exam.items()},
            "wins": int(g["wins"].sum()), "door": int(g["door"].sum()), "deeper_positive": int((g["deeper"] > 0).sum()),
            "months": np.percentile(g["months"], [5, 50, 95]).tolist(), "median_changes": float(np.median(g["changes"])),
            **{f: float(g[f].mean()) for f in ("sharpe", "always", "money")}}


# --- S4. The decision, written before the run ------------------------------------------------------------
def upper(row: dict, q: float, what: str = "exam") -> float:
    return wilson(row[what][str(q)], row["worlds"])[2]


def worst(rows: list[dict], q: float, what: str = "exam") -> dict:
    return max((r for r in rows if not r["push"]), key=lambda r: upper(r, q, what))


def choose(rows: list[dict]):
    """The first line of ``LINES`` whose worst upper end without a slingshot is LIMIT or less; ``None`` if none is."""
    return next((q for q in LINES if upper(worst(rows, q), q) <= LIMIT), None)


def tables(rows: list[dict]) -> str:
    q = choose(rows)
    out = ["# The exam of the slingshot: tables", "", "Synthetic data only: 0 trials, no verdict, not evidence of an edge in any market. Shares in %.", "",
           f"Line chosen by the rule (S4): **{'none' if q is None else f't > {q:g}'}**", "",
           "| Line | Worst false, exam (upper end) | Where | Worst false, exam and beats always held | Worst false, exam and open door |", "|---|---|---|---|---|"]
    for x in LINES:
        w = [worst(rows, x, f) for f in ("exam", "exam_and_wins", "exam_and_door")]
        s = [f"{100 * r[f][str(x)] / r['worlds']:.2f} ({100 * upper(r, x, f):.2f})" for r, f in zip(w, ("exam", "exam_and_wins", "exam_and_door"))]
        out.append(f"| {x:g} | {s[0]} | {_where(w[0])} | {s[1]} | {s[2]} |")
    out += ["", f"## Every case, with t > {LINES[0]:g}", "",
            "| Case | Extra a year | Exam | Beats always held | Open door | Exam and beats | Exam and door | \"Deeper\" above 0 | Months with the two groups, 5 / 50 / 95 % | "
            "Has 60 | Sharpe, rule / always | Money in | Months with a change |", "|" + "---|" * 13]
    a = str(LINES[0])
    for r in rows:
        n = r["worlds"] / 100
        extra = f"{100 * r['push']:.0f} %, {'more if it fell more' if r['deeper'] else 'the same for all'}" if r["push"] else "none"
        out.append(f"| {_where(r)} | {extra} | {r['exam'][a] / n:.1f} | {r['wins'] / n:.1f} | {r['door'] / n:.1f} | {r['exam_and_wins'][a] / n:.1f} | "
                   f"{r['exam_and_door'][a] / n:.1f} | {r['deeper_positive'] / n:.1f} | {' / '.join(f'{m:.0f}' for m in r['months'])} | {r['enough'] / n:.1f} | "
                   f"{r['sharpe']:.2f} / {r['always']:.2f} | {100 * r['money']:.0f} | {r['median_changes']:.0f} |")
    return "\n".join(out) + "\n"


def _where(r: dict) -> str:
    return f"{r['kind']}, {'no' if r['crisis'] == 'none' else r['crisis']} crises, mean {r['mean']}"
