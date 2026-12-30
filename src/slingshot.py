"""The slingshot: buy a market that fell a lot and went quiet (``experiments/phase-9-slingshot-rule.md``).

It reads weekly closes only (logarithm of the price with dividends), ``(markets, weeks)``, and decides at some of those weeks.
``decide`` gives the parts of the ticket that each market holds after each decision, and what the twin exam needs. Nothing here
looks after the week of its decision. The same code serves invented and real prices.

``twin`` is the exam of the idea: markets that fell and went quiet against markets just as quiet that had not fallen.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

WEEKS = 52
PAST = 156                                         # weeks of returns behind the normal move; also the history a market needs
FELL = 1.0                                         # size of the fall, in normal moves of a year
QUIET = 0.5                                        # widest range of a calm of 26 weeks, in normal moves of a year
CALMS = (13, 26, 39, 52)
STOPPED, STOPPED_MIN = 0.25, 4                     # part of the length of the fall without a new low
PATIENCE = 5 * WEEKS                               # weeks without breaking up
PARTS = np.array([0, 1, 3, 4]) / 4                 # of the ticket: out, stopped falling, calm, broke up
TWIN = 26                                          # weeks of the calm of the exam, the same for the two groups
OUT, FIRST, CALM, FULL = range(4)
LINE, MIN_MONTHS = 1.645, 60                       # the exam: one-sided 5 %, and months with the two groups
MEMORY = 6                                         # months that the error of the exam lets a gap last (Newey and West, 1987)
# One fund per market, the oldest of ``phase-9-m4-data-inventory.md``. First day of life, and last one if it closed.
FUNDS = {
    **dict.fromkeys("EWA EWC EWD EWG EWH EWI EWJ EWK EWL EWM EWN EWO EWP EWQ EWS EWU EWW".split(), ("1996-03-12", None)),
    **dict.fromkeys("XLB XLE XLF XLI XLK XLP XLU XLV XLY".split(), ("1998-12-16", None)),
    "EWY": ("2000-05-09", None), "EWT": ("2000-06-20", None), "EWZ": ("2000-07-10", None), "EZA": ("2003-02-03", None),
    "FXI": ("2004-10-05", None), "RSX": ("2007-04-24", "2022-03-04"), "ECH": ("2007-11-12", None), "EPI": ("2008-02-22", None),
    "EIS": ("2008-03-26", None), "TUR": ("2008-03-26", None), "THD": ("2008-03-26", None), "IDX": ("2009-01-15", None),
    "COLO": ("2009-02-05", None), "EPU": ("2009-06-19", None), "EIRL": ("2010-05-05", None), "EPOL": ("2010-05-25", None),
    "ENZL": ("2010-09-01", None), "EPHE": ("2010-09-28", None), "NORW": ("2010-11-09", None), "GREK": ("2011-12-07", None),
    "EDEN": ("2012-01-25", None), "EFNL": ("2012-01-25", None), "PGAL": ("2013-11-12", "2024-02-16"),
}


@dataclass(frozen=True)
class Decisions:
    """All ``(markets, decisions)``. ``state``: 0 to 3 after the decision; ``alive``: the market can be held; ``v``: normal move of a
    year; ``fallen`` and ``only_calm``: groups of the exam from this decision to the next; ``depth``: fall of its last calm, in normal moves."""
    state: np.ndarray
    alive: np.ndarray
    v: np.ndarray
    fallen: np.ndarray
    only_calm: np.ndarray
    depth: np.ndarray


def decide(x: np.ndarray, when, first=None, last=None, hold: int = 12) -> Decisions:
    """``when``: weeks (positions) with a decision, in order. ``first`` and ``last``: positions of the first and last close of each
    market. ``hold``: decisions that a market stays in a group of the exam after a calm (12 months)."""
    x = np.asarray(x, dtype=float)
    n, t_all = x.shape
    first = np.zeros(n, int) if first is None else np.asarray(first)
    last = np.full(n, t_all - 1) if last is None else np.asarray(last)
    at = {int(t): j for j, t in enumerate(when)}
    if list(at) != sorted(at) or len(at) != len(when) or min(at) < 0 or max(at) >= t_all:
        raise ValueError("the weeks of decision must be in order, without repeats and inside the prices")
    weeks = np.arange(t_all)
    inside = (weeks >= first[:, None]) & (weeks <= last[:, None])
    if not np.isfinite(x[inside]).all():
        raise ValueError("a weekly close is missing inside the life of a market")
    x = np.where(inside, x, 0.0)
    step = np.zeros((n, t_all))
    step[:, 1:] = np.where(inside[:, 1:] & inside[:, :-1], np.diff(x, axis=1), 0.0)
    s1 = np.concatenate([np.zeros((n, 1)), np.cumsum(step, axis=1)], axis=1)
    s2 = np.concatenate([np.zeros((n, 1)), np.cumsum(step ** 2, axis=1)], axis=1)

    shape = (n, len(at))
    out = Decisions(np.zeros(shape, np.int8), np.zeros(shape, bool), np.ones(shape), np.zeros(shape, bool), np.zeros(shape, bool), np.zeros(shape))
    top, low = np.zeros(n), np.zeros(n)
    t_top, t_low, bought, sold = (np.zeros(n, int) for _ in range(4))
    state, exit_, ceiling, length = np.zeros(n, int), np.zeros(n), np.zeros(n), np.full(n, CALMS[0])
    mark = {"fallen": np.full(n, -hold), "only_calm": np.full(n, -hold)}
    deep, before = np.zeros(n), -1
    for t in range(t_all):
        p, live = x[:, t], inside[:, t]
        new = live & ((p > top) | (t == first))
        top[new], low[new], t_top[new], t_low[new] = p[new], p[new], t, t
        new = live & (p < low)
        low[new], t_low[new] = p[new], t
        if t not in at:
            continue
        j = at[t]
        alive = (t - first >= PAST) & (t < last)
        a = max(t + 1 - PAST, 0)
        v = np.sqrt(np.maximum((s2[:, t + 1] - s2[:, a] - (s1[:, t + 1] - s1[:, a]) ** 2 / PAST) / (PAST - 1), 1e-12) * WEEKS)
        fall, took = (top - low) / v, t_low - t_top
        fell = alive & (fall >= FELL)

        # the rule, in this order
        choose = state <= FIRST                                                     # the length of the calm is fixed when it buys
        length[choose] = (np.clip(took // 2, CALMS[0], CALMS[-1]) // 13 * 13)[choose]
        ceil_, floor_ = _range(x, t, length)
        quiet = ceil_ - floor_ <= QUIET * v * np.sqrt(length / 26)
        month = x[:, before + 1:t + 1]                                              # weekly closes since the last decision
        before = t
        sell = (state > OUT) & ((month.min(axis=1) < exit_) | ~alive | ((state < FULL) & (t - bought > PATIENCE)))
        state[sell], sold[sell] = OUT, t
        state[(state == CALM) & (p > ceiling)] = FULL
        half = (top + low) / 2
        jump = (state == FIRST) & (p >= half)
        state[jump], exit_[jump] = FULL, np.maximum(exit_, floor_)[jump]
        up = (state == FULL) & quiet
        exit_[up] = np.maximum(exit_, floor_)[up]
        calm = (state == FIRST) & quiet & (t - t_low >= length)
        state[calm], exit_[calm], ceiling[calm] = CALM, floor_[calm], ceil_[calm]
        buy = (state == OUT) & fell & (p < half) & (t - np.maximum(t_low, sold) >= np.maximum(STOPPED_MIN, STOPPED * took))
        state[buy], exit_[buy], bought[buy] = FIRST, low[buy], t

        # the groups of the exam: they do not depend on what the rule holds
        c, f = _range(x, t, np.full(n, TWIN))
        still = alive & (c - f <= QUIET * v)
        is_fallen = still & fell & (t - t_low >= TWIN)
        mark["fallen"][is_fallen], deep[is_fallen] = j, fall[is_fallen]
        mark["only_calm"][still & ~fell] = j
        out.state[:, j], out.alive[:, j], out.v[:, j], out.depth[:, j] = state, alive, v, deep
        out.fallen[:, j] = alive & (j - mark["fallen"] < hold)
        out.only_calm[:, j] = alive & (j - mark["only_calm"] < hold) & ~out.fallen[:, j]
    return out


def _range(x: np.ndarray, t: int, length: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Highest and lowest close of the last ``length`` weeks, this one included."""
    hi, lo = np.zeros(len(x)), np.zeros(len(x))
    for k in np.unique(length):
        g = length == k
        w = x[g, max(t - k + 1, 0):t + 1]
        hi[g], lo[g] = w.max(axis=1), w.min(axis=1)
    return hi, lo


def weights(d: Decisions) -> tuple[np.ndarray, np.ndarray]:
    """``(slingshot, always held)``: target weights. The ticket is 1 / markets alive on that date."""
    base = d.alive / np.maximum(d.alive.sum(axis=0), 1)
    return PARTS[d.state] * base, base


def twin(r: np.ndarray, d: Decisions, per_year: int = 12, line: float = LINE) -> dict:
    """The exam. ``r``: return above cash of each market from the trade of each decision to the next, ``(markets, decisions)``.

    Each month, the mean of the fallen and quiet minus the mean of the quiet that had not fallen, each return divided by the normal
    move known at the decision. A month weighs by its number of markets: 1 / (1 / fallen + 1 / quiet). ``t``: the weighted mean over its
    own error, which lets the gaps of MEMORY months go together (a crisis lasts). ``deeper``: a plain t for "the more it fell, the more it rises"; for
    information. ``line``: the one that S4 of the design chooses."""
    z = r / (d.v / np.sqrt(per_year))
    a, b = d.fallen, d.only_calm
    na, nb = a.sum(axis=0), b.sum(axis=0)
    both = (na > 0) & (nb > 0)
    if both.sum() < 2:
        return {"months": int(both.sum()), "gap": 0.0, "t": 0.0, "deeper": 0.0, "passes": False}
    na, nb = np.where(both, na, 1), np.where(both, nb, 1)
    gap = (z * a).sum(axis=0) / na - (z * b).sum(axis=0) / nb
    w = both / (1 / na + 1 / nb)
    mean, m = (w * gap).sum() / w.sum(), both.sum()
    u = w * (gap - mean)                                                          # 0 in the months without the two groups
    error = (u ** 2).sum() + 2 * sum((1 - k / (MEMORY + 1)) * (u[k:] * u[:-k]).sum() for k in range(1, MEMORY + 1))
    t = mean * w.sum() / np.sqrt(max(error, 1e-18) * m / (m - 1))
    n = np.maximum(a.sum(axis=0), 1)
    s = ((d.depth - (d.depth * a).sum(axis=0) / n) * a * z).sum(axis=0)
    return {"months": int(m), "gap": float(mean), "t": float(t), "deeper": float(s.sum() / np.sqrt(max((s ** 2).sum(), 1e-18))),
            "passes": bool(m >= MIN_MONTHS and t > line)}
