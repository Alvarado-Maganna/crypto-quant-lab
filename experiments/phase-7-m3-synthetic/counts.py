"""Synthetic counts behind RB2 and RB3 of experiments/phase-7-m3-decisions.md (Phase 7 M3, card 38).

Invented prices only: no market file is read. It computes round trips, time in the market and, for the last table, the
share of the moments near the support that a filter accepts. It computes NO return, balance or Sharpe. 0 trials
(protocol 5.1). Usage: python counts.py [output.md]   (seed 7; about 1 minute, one core)

The levels, zones and exits are those of the sealed list. For the decision bar t and the L bars before it:
S = lowest low, R = highest high, z(x) = (x - S) / (R - S). "Near" = 0 <= z(close_t) <= 0.20. A break = close_t < S.
Every filter below only limits entries.
"""
import sys

import numpy as np

SEED, YEAR_BARS, STEPS, WARM = 7, 365 * 6, 16, 200
N = 2160 * 6 + WARM                                    # 2,160 days of 4h bars after 200 warm-up bars
VOL = 0.61                                             # annual, plan section 4
BH_DRIFT = VOL * 1.007 - VOL**2 / 2                    # log drift of buy and hold with Sharpe 1.007, plan section 4

# name -> definition. "Separate" touches: between two touches of a level some close reached the middle (or the bar
# touched the opposite zone, where it says so). A touch of the support: z(low) <= 0.20; of the resistance: z(high) >= 0.80.
FILTERS = {
    "F0": "no filter",
    "F1": "first idea: 2 separate touches of each level, counted from the bar after the last break",
    "F2": "2 separate touches of each level, not reset by a break",
    "F3": "1 touch of each level, counted from the bar after the last break",
    "F4": "as F1, but separate = the opposite zone was touched in between",
    "F5": "after a break, wait until a close with z >= 0.50",
    "F6": "RB3 alone: after a break, wait until a close with z > 0.20",
    "F7": "the middles of the two halves of the window differ by at most 0.20 of the range",
    "F8": "F7 and F5",
    "F9": "the lowest low is at least L/2 bars old",
    "F10": "the lowest low is at least L/4 bars old",
    "F11": "2 separate touches of the support, not reset by a break",
    "F12": "F11 and F5",
    "F13": "RB2 alone: a touch of the support and a later close with z >= 0.50",
    "F14": "CHOSEN: RB2 and RB3 (F13 and F6)",
}


def bars_from(path, n):
    p = path.reshape(n, STEPS)
    first = np.r_[0.0, p[:-1, -1]]
    return np.exp(np.maximum(p.max(1), first)), np.exp(np.minimum(p.min(1), first)), np.exp(p[:, -1])


def random_walk(rng, drift):
    """Each 4h bar has its own Student t (5) scale, shared by its 16 Gaussian steps; yearly log drift ``drift``."""
    scale = VOL / np.sqrt(YEAR_BARS) * np.sqrt(3 / rng.chisquare(5, N))
    x = rng.standard_normal((N, STEPS)) * scale[:, None] / np.sqrt(STEPS) + drift / (YEAR_BARS * STEPS)
    return bars_from(np.cumsum(x.ravel()), N)


def pulled(rng, half_life=15, sd=0.06):
    """Log price pulled to 0: half-life in bars and long-run standard deviation (both ASSUMED)."""
    a = np.log(2) / half_life / STEPS
    e = (rng.standard_normal(N * STEPS) * sd * np.sqrt(2 * a)).tolist()
    out, x = np.empty(N * STEPS), 0.0
    for i, step in enumerate(e):
        x += -a * x + step
        out[i] = x
    return bars_from(out, N)


def last_event(on, off, start):
    """State switched on by ``on`` and off by ``off`` (never both on the same bar)."""
    idx = np.where(on | off, np.arange(len(on)), -1)
    idx = np.maximum.accumulate(idx)
    return np.where(idx >= 0, on[np.maximum(idx, 0)], start)


def touches(zl, zh, zc, first, *, opposite):
    """Separate touches of support and resistance per window (rows), using columns >= ``first``."""
    m, width = zl.shape
    f, g = np.zeros(m, int), np.zeros(m, int)
    free_f, free_g = np.ones(m, bool), np.ones(m, bool)
    for i in range(width):
        use = i >= first
        low, high = (zl[:, i] <= 0.2) & use, (zh[:, i] >= 0.8) & use
        if opposite:
            free_g |= low
            free_f |= high
        hit = low & free_f
        f += hit
        free_f &= ~hit
        hit = high & free_g
        g += hit
        free_g &= ~hit
        if opposite:
            free_g |= low
            free_f |= high
        else:
            free_f |= (zc[:, i] >= 0.5) & use
            free_g |= (zc[:, i] <= 0.5) & use
    return f, g


def study(high, low, close, n_bars, names):
    view = np.lib.stride_tricks.sliding_window_view
    n, t0 = len(close), n_bars
    wl, wh, wc = (view(a, n_bars)[:-1] for a in (low, high, close))   # row k = window of bar k + n_bars
    s, r, c = wl.min(1), wh.max(1), close[t0:]
    z, brk = (c - s) / (r - s), c < s
    near = (z >= 0) & (z <= 0.2)
    exits = brk | (z >= 0.8)
    k = np.flatnonzero(near)
    norm = [(a[k] - s[k, None]) / (r - s)[k, None] for a in (wl, wh, wc)]
    zl, zh, zc = norm
    rows = np.arange(n - t0)
    last_break = np.maximum.accumulate(np.where(brk, rows, -10**9))[k]
    first = np.maximum(last_break + 1 - (k - n_bars), 0)              # first column after the last break
    wait5 = last_event(brk, z >= 0.5, False)[k]
    wait2 = last_event(brk, z > 0.2, False)[k]
    ok = {"F0": np.ones(len(k), bool), "F6": ~wait2}
    touch = zl <= 0.2
    after = np.cumsum(touch, 1) - touch > 0                            # an earlier bar of the window touched
    ok["F13"] = (after & (zc >= 0.5)).any(1)
    ok["F14"] = ok["F13"] & ok["F6"]
    if len(names) > 4:
        f, g = touches(zl, zh, zc, first, opposite=False)
        ok["F1"] = (f >= 2) & (g >= 2)
        ok["F3"] = (f >= 1) & (g >= 1)
        f, g = touches(zl, zh, zc, first, opposite=True)
        ok["F4"] = (f >= 2) & (g >= 2)
        f, g = touches(zl, zh, zc, np.zeros(len(k), int), opposite=False)
        ok["F2"], ok["F11"] = (f >= 2) & (g >= 2), f >= 2
        ok["F5"] = ~wait5
        h = n_bars - n_bars // 2
        mid = [(zh[:, a:b].max(1) + zl[:, a:b].min(1)) / 2 for a, b in ((0, h), (h, n_bars))]
        ok["F7"] = np.abs(mid[1] - mid[0]) <= 0.2
        ok["F8"], ok["F12"] = ok["F7"] & ok["F5"], ok["F11"] & ok["F5"]
        age = np.argmin(wl[k][:, ::-1], 1) + 1                         # bars since the latest lowest low
        ok["F9"], ok["F10"] = age >= n_bars // 2, age >= n_bars // 4
    out = {}
    for name in names:
        entry = np.zeros(n - t0, bool)
        entry[k] = ok[name]
        held = last_event(entry, exits, False)[WARM - t0:]
        trips = int((held[1:] & ~held[:-1]).sum() + held[0])
        out[name] = (trips, held.mean(), ok[name].mean())
    return out


def table(make, n_markets, n_bars, names):
    rng = np.random.default_rng(SEED)
    runs = [study(*make(rng), n_bars, names) for _ in range(n_markets)]
    return {name: np.array([x[name] for x in runs]) for name in names}


def main():
    lines = ["# Synthetic counts (output of counts.py, seed 7)", "",
             "Invented prices. Round trips over 2,160 days: median [5th, 95th percentile]. In = mean time in the market.",
             "No return was computed.", "", "| Filter | Definition |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in FILTERS.items()]
    for title, drift in (("Random walk, log drift 0", 0.0), ("Random walk, drift of buy and hold", BH_DRIFT)):
        res = {n: table(lambda g, d=drift: random_walk(g, d), 300, n, list(FILTERS)) for n in (90, 180)}
        lines += ["", f"## {title} (300 markets)", "", "| Filter | L = 90 | In | L = 180 | In |", "|---|---|---|---|---|"]
        for name in FILTERS:
            cells = []
            for n in (90, 180):
                a = res[n][name]
                q = np.percentile(a[:, 0], [50, 5, 95])
                cells.append(f"{q[0]:.0f} [{q[1]:.0f}, {q[2]:.0f}] | {a[:, 1].mean():.0%}")
            lines.append(f"| {name} | " + " | ".join(cells) + " |")
    lines += ["", "## Share of the moments near the support that the filter accepts", "",
              "| Filter | Fall, L = 90 | Fall, L = 180 | Range, L = 90 | Range, L = 180 |", "|---|---|---|---|---|"]
    names = ["F0", "F13", "F6", "F14"]
    res = [table(m, k, n, names) for m, k in ((lambda g: random_walk(g, -1.5), 100), (pulled, 25)) for n in (90, 180)]
    lines += [f"| {x} | " + " | ".join(f"{r[x][:, 2].mean():.0%}" for r in res) + " |" for x in names]
    lines += ["", "Fall: random walk with log drift −1.5 per year (100 markets). Range: log price pulled to a fixed level,",
              "half-life 15 bars, standard deviation 6 % (25 markets). Both ASSUMED."]
    text = "\n".join(lines) + "\n"
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    print(text)


if __name__ == "__main__":
    main()
