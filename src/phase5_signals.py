"""Phase 5 signals and the preflight count (decisions P5, P8, P13, P14 of ``experiments/cards-decisions-f5.md``).

- ``f62_signal``: F6.2 extreme funding, long/flat spot (card ``experiments/25_f62_extreme_funding.md``, P8).
- ``f43_signal``: F4.3 Donchian breakouts, long/flat spot (card ``experiments/27_f43_breakouts.md``, P13).
- ``f61_signal``: F6.1 funding carry on/off state (card ``experiments/28_f61_carry.md``, P14).
- ``preflight_counts``: aggregate counts from a signal's positions only, never prices (plan D4, P6).

Every signal is a ``pd.Series`` named ``"signal"`` on the index of ``bars``, with values 1.0 / 0.0 / NaN,
decided at the close of each bar (the convention of ``backtest.run``: executed at the next open). The
funding signals read funding only from the ``funding_day`` column of the bars they receive (protocol v1.1
1.2.c; the column is built with ``features.daily_funding_signal`` and ``features.join_non_candle``).

Any change to these functions after the cards' preflight = +1 trial for the cards that use them (P5).
Times in UTC.
"""

from __future__ import annotations

import numbers

import numpy as np
import pandas as pd

from src.features import expanding_percentile


def _check_int(value, name, minimum=1):
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)) or value < minimum:
        raise ValueError(f"{name} must be an integer ≥ {minimum}")
    return int(value)


def _check_real(value, name):
    if isinstance(value, bool) or not isinstance(value, numbers.Real) or not np.isfinite(value):
        raise ValueError(f"{name} must be a finite real number")
    return float(value)


def _check_bars(bars, columns):
    if not isinstance(bars, pd.DataFrame):
        raise ValueError("bars must be a pd.DataFrame")
    missing = [c for c in columns if c not in bars.columns]
    if missing:
        raise ValueError(f"bars has no column(s) {missing}")


def f62_signal(bars, *, q=10, hold, min_periods=180, col="funding_day") -> pd.Series:
    """F6.2 extreme funding (card 25 section 4; decisions P8).

    ``p_t = features.expanding_percentile(bars[col], min_periods=min_periods)`` (past only, strictly
    below); trigger at the close of t: ``p_t ≤ q`` (a NaN ``p_t`` is no trigger). Signal at the close of
    t = 1 if a trigger happened at any close in ``[t − hold + 1, t]``, else 0; NaN for every bar before
    the first defined ``p_t``. Stateless given p. ``hold`` is required (integer ≥ 1); ``q`` a real
    number in [0, 100]; ``min_periods`` an integer ≥ 1. Reads only ``bars[col]``.
    """
    _check_bars(bars, [col])
    hold = _check_int(hold, "hold")
    q = _check_real(q, "q")
    if not 0 <= q <= 100:
        raise ValueError("q must be in [0, 100]")
    min_periods = _check_int(min_periods, "min_periods")
    p = expanding_percentile(bars[col].astype(float), min_periods=min_periods)
    trigger = (p <= q).astype(float)                  # NaN <= q is False: no trigger
    signal = trigger.rolling(hold, min_periods=1).max()
    defined = p.notna().to_numpy()
    first = int(np.argmax(defined)) if defined.any() else len(p)
    signal.iloc[:first] = np.nan
    return pd.Series(signal.to_numpy(dtype=float), index=bars.index, name="signal")


def f43_signal(bars, *, n_entry, n_exit) -> pd.Series:
    """F4.3 Donchian breakout, long/flat (card 27 section 4; decisions P13).

    ``H_t = max(high_{t−n_entry … t−1})`` and ``L_t = min(low_{t−n_exit … t−1})`` (today's candle
    excluded: ``shift(1)`` then ``rolling(n, min_periods=n)``). The state starts at 0 at bar index
    ``max(n_entry, n_exit)`` (0-based) and the rule already applies on that bar: close_t > H_t → 1;
    close_t < L_t → 0 (both strict); otherwise the previous state. NaN before that bar. The state is
    carried from the first bar received, so the first bar passed is part of the rule (card 27 section 3b).
    """
    _check_bars(bars, ["high", "low", "close"])
    n_entry = _check_int(n_entry, "n_entry")
    n_exit = _check_int(n_exit, "n_exit")
    high_ch = bars["high"].astype(float).shift(1).rolling(n_entry, min_periods=n_entry).max().to_numpy()
    low_ch = bars["low"].astype(float).shift(1).rolling(n_exit, min_periods=n_exit).min().to_numpy()
    close = bars["close"].astype(float).to_numpy()
    out = np.full(len(bars), np.nan)
    state = 0.0
    for i in range(max(n_entry, n_exit), len(bars)):
        if close[i] > high_ch[i]:
            state = 1.0
        elif close[i] < low_ch[i]:
            state = 0.0
        out[i] = state
    return pd.Series(out, index=bars.index, name="signal")


def f61_signal(bars, *, theta, window=7, col="funding_day") -> pd.Series:
    """F6.1 carry on/off (card 28 section 4; decisions P14).

    ``m_t = bars[col].rolling(window, min_periods=window).mean()`` (defined only if all ``window``
    values are defined); signal = 1 if ``m_t > theta`` else 0; a NaN ``m_t`` after the first defined one
    → 0 (off); NaN before the first defined ``m_t``. ``theta`` a finite real number; ``window`` an
    integer ≥ 1. Reads only ``bars[col]``.
    """
    _check_bars(bars, [col])
    theta = _check_real(theta, "theta")
    window = _check_int(window, "window")
    m = bars[col].astype(float).rolling(window, min_periods=window).mean()
    signal = (m > theta).astype(float)                # NaN > theta is False: off
    defined = m.notna().to_numpy()
    first = int(np.argmax(defined)) if defined.any() else len(m)
    signal.iloc[:first] = np.nan
    return pd.Series(signal.to_numpy(dtype=float), index=bars.index, name="signal")


def _utc(ts, name):
    try:
        t = pd.Timestamp(ts)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a date") from exc
    return t.tz_localize("UTC") if t.tz is None else t.tz_convert("UTC")


def preflight_counts(signal, start, end) -> dict:
    """Aggregate counts of a signal on the window ``[start, end)`` (plan D4; decisions P5, P6).

    Active days = index dates d with ``start ≤ d < end`` (the rows of ``backtest.run(..., start, end)``).
    The executed position on d is ``signal.shift(1)`` (the signal at the previous bar), so a signal long
    at the close before ``start`` counts an entry on the first active day. Returns a dict of ints:
    ``oos_days`` = (end − start) in calendar days; ``n_active``; ``nan_days`` = active days whose
    executed position is NaN; then NaN is read as 0 and ``round_trips`` = the number of runs of 1 (a run
    still open on the last active day counts: the forced exit); ``position_changes`` = entries + exits,
    a run open at the end adding one exit. Uses positions only, never prices or returns.
    """
    if not isinstance(signal, pd.Series):
        raise ValueError("signal must be a pd.Series")
    idx = signal.index
    if not isinstance(idx, pd.DatetimeIndex) or idx.tz is None or str(idx.tz) != "UTC":
        raise ValueError("signal must have a tz-aware UTC DatetimeIndex")
    if not (idx.is_unique and idx.is_monotonic_increasing):
        raise ValueError("signal index must be strictly increasing")
    values = signal.astype(float)
    bad = values.notna() & ~values.isin([0.0, 1.0])
    if bad.any():
        raise ValueError("signal values must be 1.0, 0.0 or NaN")
    start, end = _utc(start, "start"), _utc(end, "end")
    if not start < end:
        raise ValueError("start must be before end")
    executed = values.shift(1)
    active = executed[(idx >= start) & (idx < end)]
    pos = active.fillna(0.0).to_numpy()
    prev = np.concatenate([[0.0], pos[:-1]])
    entries = int(((pos == 1.0) & (prev == 0.0)).sum())
    exits = int(((pos == 0.0) & (prev == 1.0)).sum())
    open_at_end = bool(len(pos) and pos[-1] == 1.0)
    return {
        "oos_days": int((end - start).days),
        "n_active": int(len(active)),
        "nan_days": int(active.isna().sum()),
        "round_trips": entries,
        "position_changes": entries + exits + int(open_at_end),
    }
