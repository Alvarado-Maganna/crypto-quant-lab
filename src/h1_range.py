"""H1, range on BTC (Phase 7, card 38): long/flat signal on past support and resistance.

Levels, zones and exits are those of ``experiments/phase-7-sealed-list.md``; the entry filter and the re-entry rule
are RB2-RB5 of ``experiments/phase-7-m3-decisions.md``. Positions only: nothing here reads a return.
"""
import numpy as np
import pandas as pd

from src.phase5_signals import _check_bars, _check_int

NEAR = 0.20          # sealed: "near the support" is 0 <= z <= 0.20
FAR = 0.80           # sealed: "near the resistance" is z >= 0.80
MIDDLE = 0.50        # RB2: the upper half of the range


def h1_signal(bars, *, n_bars) -> pd.Series:
    """Signal at the close of each bar: 1.0 long, 0.0 flat, NaN before ``n_bars`` earlier bars exist.

    For bar t, over the ``n_bars`` existing bars before it (bar t excluded): S = lowest low, R = highest high and
    z(x) = (x - S) / (R - S). Every comparison with a zone uses z, in float64, without tolerance.

    - Exit (long): close_t < S, or z(close_t) >= 0.80.
    - Entry (flat): 0 <= z(close_t) <= 0.20, and the support was tested (an earlier bar i of the window has
      z(low_i) <= 0.20 and a later bar j > i of the window has z(close_j) >= 0.50), and the rule is not waiting.
    - Waiting: starts at any close_t < S, long or flat; ends at a bar with z(close_t) > 0.20.
    - R = S: z is undefined, so there is no entry and the waiting does not end; close_t < S still exits and waits.

    The state starts flat and not waiting at bar index ``n_bars`` (0-based), where the rule already applies. It is
    carried from the first bar received, so the first bar passed is part of the rule. A NaN or infinite price raises
    ``ValueError``: it would otherwise keep the previous state in silence.
    """
    _check_bars(bars, ["high", "low", "close"])
    n_bars = _check_int(n_bars, "n_bars")
    if not np.isfinite(bars[["high", "low", "close"]].to_numpy(dtype=float)).all():
        raise ValueError("high, low and close must be finite numbers")
    high = bars["high"].astype(float)
    low = bars["low"].astype(float)
    support = low.shift(1).rolling(n_bars, min_periods=n_bars).min().to_numpy()
    resistance = high.shift(1).rolling(n_bars, min_periods=n_bars).max().to_numpy()
    low, close = low.to_numpy(), bars["close"].astype(float).to_numpy()
    out = np.full(len(bars), np.nan)
    long, waiting = False, False
    for t in range(n_bars, len(bars)):
        s, width = support[t], resistance[t] - support[t]
        broken = close[t] < s
        z = (close[t] - s) / width if width > 0 else np.nan
        if broken:
            waiting = True
        elif z > NEAR:
            waiting = False
        if long:
            if broken or z >= FAR:
                long = False
        elif not waiting and 0 <= z <= NEAR:
            long = _tested(low[t - n_bars:t], close[t - n_bars:t], s, width)
        out[t] = float(long)
    return pd.Series(out, index=bars.index, name="signal")


def _tested(low, close, s, width) -> bool:
    """RB2: some bar touched the lower zone and a LATER bar closed in the upper half (S may be newer than the touch)."""
    touches = np.flatnonzero((low - s) / width <= NEAR)        # never empty: S is one of these lows
    return bool(((close[touches[0] + 1:] - s) / width >= MIDDLE).any())
