"""Hit rate of the card 38 rule on invented prices with no edge (Phase 7 M6, correction C13).

Invented prices only: no market file is read. 0 trials (protocol 5.1). It explains how to read a hit rate; it does not
grade the rule. The market generator is the random walk of phase-7-m3-synthetic/counts.py, with the two drifts in DRIFTS.
The signal is the literal rule of card 38 (tested support, wait after a break, sealed exits). Entry and exit at the close
of the decision bar (in this market the next open is the same price); a trade still open at the end is not counted.
Usage: python hit_rate.py [output.md]   (seed 11, 150 markets per L)
"""
import sys

import numpy as np

SEED, MARKETS, YEAR_BARS, STEPS, WARM = 11, 150, 365 * 6, 16, 200
N = 2160 * 6 + WARM
VOL, SHARPE_BH, COST = 0.61, 1.007, 0.0020             # plan section 4; cost = 20 bps per round trip
DRIFTS = {"Fair game (mean return 0)": -VOL**2 / 2, "Buy and hold with Sharpe 1.007": VOL * SHARPE_BH - VOL**2 / 2}


def random_walk(rng, drift):
    scale = VOL / np.sqrt(YEAR_BARS) * np.sqrt(3 / rng.chisquare(5, N))
    x = rng.standard_normal((N, STEPS)) * scale[:, None] / np.sqrt(STEPS) + drift / (YEAR_BARS * STEPS)
    p = np.cumsum(x.ravel()).reshape(N, STEPS)
    first = np.r_[0.0, p[:-1, -1]]
    return np.exp(np.maximum(p.max(1), first)), np.exp(np.minimum(p.min(1), first)), np.exp(p[:, -1])


def signal(high, low, close, L):
    """Position 0/1 decided at each close; the first L bars are 0."""
    view = np.lib.stride_tricks.sliding_window_view
    wl, wh, wc = (view(a, L)[:-1] for a in (low, high, close))
    S, w = wl.min(1), wh.max(1) - wl.min(1)
    c = close[L:]
    z, brk = (c - S) / w, c < S
    touched = wl <= (S + 0.20 * w)[:, None]
    after = np.cumsum(touched, 1) - touched > 0
    tested = (after & (wc >= (S + 0.50 * w)[:, None])).any(1)
    out, state, wait = np.zeros(len(close), int), 0, False
    for i in range(len(c)):
        if brk[i]:
            wait = True
        elif z[i] > 0.20:
            wait = False
        if state:
            if brk[i] or z[i] >= 0.80:
                state = 0
        elif 0 <= z[i] <= 0.20 and not wait and tested[i]:
            state = 1
        out[L + i] = state
    return out


def trades(position, close):
    pos = position[WARM:]
    price = close[WARM:]
    change = np.diff(np.r_[0, pos])
    entry, leave = np.flatnonzero(change == 1), np.flatnonzero(change == -1)
    return price[leave] / price[entry[:len(leave)]] - 1


def main():
    lines = ["# Hit rate of the card 38 rule on invented prices (output of hit_rate.py, seed 11)", "",
             "Random walks with no edge for any timing rule. 150 markets per row, 2,160 days of 4h bars.",
             "Median [5th, 95th percentile] over markets; gain / loss = mean win over mean loss of all trades, before costs.", "",
             "| Market | L | Round trips | Hit rate, before costs | Hit rate, after 20 bps | Gain / loss |", "|---|---|---|---|---|---|"]
    for name, drift in DRIFTS.items():
        for L in (90, 180):
            rng = np.random.default_rng(SEED)
            runs = []
            for _ in range(MARKETS):
                h, l, c = random_walk(rng, drift)
                runs.append(trades(signal(h, l, c, L), c))
            n = np.array([len(r) for r in runs])
            q = [np.percentile([100 * (r > k).mean() for r in runs], [50, 5, 95]) for k in (0.0, COST)]
            r = np.concatenate(runs)
            lines.append(f"| {name} | {L} | {np.median(n):.0f} | " + " | ".join(f"{a:.1f} % [{b:.1f}, {d:.1f}]" for a, b, d in q)
                         + f" | {r[r > 0].mean() / -r[r <= 0].mean():.2f} |")
    text = "\n".join(lines) + "\n"
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    print(text)


if __name__ == "__main__":
    main()
