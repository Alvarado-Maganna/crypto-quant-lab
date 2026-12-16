"""Phase 6 preflight of cards 31-33: decision counts, the cost gate and the route of a card (M3).

Decisions S2-S4 and section 4 of ``experiments/cards-decisions-f6.md``; gates (b) and (c) of the phase 6 plan
(protocol v1.2, N5 and the cost gate). Counts only: no function here reads a price, a return or a funding rate.

- ``decision_counts(index, start, end)``: F8.1-4h decisions in a window (S2): the ``scheduled`` decisions of
  the 28 h cadence (C11) and the ``existing`` ones (the decision bar exists and its position is executed, at
  the open of the next existing bar, inside the window).
- ``annual_cost_pct(round_trips, oos_days)``: round trips per year × 0.40 % per round trip (costs × 2: 2 × 20 bps).
- ``gate_b(round_trips, oos_days)``: N5 by design, ``oos_days ≥ 730`` and ``floor(round_trips) ≥ 30``.
- ``gate_c(round_trips, oos_days)``: the cost gate, annual cost ≤ 25 %, in exact arithmetic (S3).
- ``card_route(results)``: the (b) and (c) of every variant of a card → ``run_status`` and ``route`` (S1, S4).

``round_trips`` may be a count (int) or an estimate that is not an integer (card 32: decisions × 0.25 / 2,
``proxy_round_trips``); every comparison converts it with ``fractions.Fraction`` (the exact value of the
number), so exactly 25 % passes and 25.025 % fails (S3). Times in UTC. Synthetic data only in the tests.
"""

from __future__ import annotations

import math
import numbers
from fractions import Fraction

import numpy as np
import pandas as pd

from src import intraday

BAR_SIZE = "4h"                                   # the F8.1-4h cadence (C11) is defined on 4h bars
BAR = intraday.bar_length(BAR_SIZE)
MIN_OOS_DAYS = 730                                # gate (b): at least 2 years out of sample (N5)
MIN_ROUND_TRIPS = 30                              # gate (b): at least 30 round trips (N5)
MAX_COST_PCT = Fraction(25)                       # gate (c): annual cost ≤ 25 % (exactly 25 % passes, S3)
COST_PER_ROUND_TRIP_PCT = Fraction(2, 5)          # 0.40 % per round trip: costs × 2 (2 × 20 bps)
DAYS_PER_YEAR = 365
SWITCH_RATE = Fraction(1, 4)                      # F8.1 switching rate 0.25, ASSUMED (P10, fixed in M0); not measured

RUN = ("run", "M4")
N5_BY_DESIGN = ("not run — N5 by design", "A2")
COST_GATE = ("not run — cost gate", "out of plan A")


def _utc(ts, name):
    t = pd.Timestamp(ts)
    t = t.tz_localize("UTC") if t.tz is None else t.tz_convert("UTC")
    intraday.check_grid(pd.DatetimeIndex([t]), BAR_SIZE)
    return t


def _exact(x, name) -> Fraction:
    """``x`` as an exact fraction (a float is taken at its exact binary value); ``ValueError`` if it is not a
    finite real number ≥ 0."""
    if isinstance(x, bool) or not isinstance(x, numbers.Real):
        raise ValueError(f"{name} must be a real number ≥ 0, got {x!r}")
    if isinstance(x, float) and not math.isfinite(x):
        raise ValueError(f"{name} must be finite, got {x!r}")
    f = Fraction(x)
    if f < 0:
        raise ValueError(f"{name} must be ≥ 0, got {x!r}")
    return f


def _days(oos_days) -> int:
    if isinstance(oos_days, bool) or not isinstance(oos_days, (int, np.integer)) or oos_days < 1:
        raise ValueError(f"oos_days must be an integer ≥ 1, got {oos_days!r}")
    return int(oos_days)


# --- decisions of the F8.1-4h cadence (S2) ------------------------------------------------------

def decision_counts(index, start, end) -> dict:
    """F8.1-4h decisions in the window ``[start, end)`` (cards-decisions-f6 S2; cadence C11): ``{"scheduled",
    "existing"}``.

    ``index``: the opens of the 4h bars that exist (after ``intraday.drop_incomplete_bars``). A decision is
    taken at the close of a cadence bar (Sunday 00:00 UTC and every 28 h after it, by open time,
    ``intraday.cadence_decision_points``) and executed at the open of the next bar.

    - ``scheduled``: cadence times u of the calendar (whether the bar exists or not) with u + 4 h in
      ``[start, end)``. Informative only.
    - ``existing``: decision bars that **exist** in ``index`` and whose position is **executed** inside
      ``[start, end)``, at the open of the next existing bar (a missing bar after the decision bar delays the
      execution, C6). A missing decision bar makes no decision (C11, S9); the last bar of ``index`` has no next
      bar, so its decision is not executed. This is the number gate (b) and (c) use (S2).

    ``start`` / ``end`` on the 4h grid (dates at 00:00 UTC in the cards). Positions only: no prices.
    """
    idx = pd.DatetimeIndex(index)
    if idx.tz is None or str(idx.tz) != "UTC":
        raise ValueError("index must be a tz-aware UTC DatetimeIndex")
    if not (idx.is_unique and idx.is_monotonic_increasing):
        raise ValueError("index must be strictly increasing")
    intraday.check_grid(idx, BAR_SIZE)
    start, end = _utc(start, "start"), _utc(end, "end")
    if not start < end:
        raise ValueError("start must be before end")
    grid = pd.date_range(start - BAR, end - BAR, freq=BAR, inclusive="left")    # u with u + 4 h in [start, end)
    scheduled = int(intraday.cadence_decision_points(grid).sum())
    decide = intraday.cadence_decision_points(idx)
    executed_at = idx[1:]                                                     # the next existing open of bar i
    inside = np.asarray((executed_at >= start) & (executed_at < end))
    existing = int((decide[:-1] & inside).sum()) if len(idx) else 0
    return {"scheduled": scheduled, "existing": existing}


def proxy_round_trips(decisions) -> Fraction:
    """Card 32's estimate of round trips (plan D14, P10): decisions × 0.25 / 2, exact and **unrounded** (S3).
    Gate (b) floors it (``gate_b``); gate (c) uses it as it is (``gate_c``)."""
    if isinstance(decisions, bool) or not isinstance(decisions, (int, np.integer)) or decisions < 0:
        raise ValueError(f"decisions must be an integer ≥ 0, got {decisions!r}")
    return Fraction(int(decisions)) * SWITCH_RATE / 2


# --- gates (b) and (c) --------------------------------------------------------------------------

def _cost(round_trips, oos_days) -> Fraction:
    return _exact(round_trips, "round_trips") / Fraction(_days(oos_days), DAYS_PER_YEAR) * COST_PER_ROUND_TRIP_PCT


def annual_cost_pct(round_trips, oos_days) -> float:
    """Annual cost in % of the account: round_trips / (oos_days / 365) × 0.40 (for printing; the gate compares
    the exact value, ``gate_c``). HAND: 30 round trips over 1,794 days → 2.4414715719 %."""
    return float(_cost(round_trips, oos_days))


def gate_b(round_trips, oos_days) -> bool:
    """Gate (b), N5 by design: ``oos_days ≥ 730`` and ``floor(round_trips) ≥ 30`` (P10, S3)."""
    return bool(_days(oos_days) >= MIN_OOS_DAYS and math.floor(_exact(round_trips, "round_trips")) >= MIN_ROUND_TRIPS)


def gate_c(round_trips, oos_days) -> bool:
    """Gate (c), the cost gate: annual cost ≤ 25 %, computed and compared in exact arithmetic on the
    **unrounded** round trips (S3, D5). Exactly 25 % passes."""
    return bool(_cost(round_trips, oos_days) <= MAX_COST_PCT)


# --- route of a card (S1, S4) -------------------------------------------------------------------

def card_route(results) -> dict:
    """The status and route of a card from the gates of **every** variant (S1: decided per card, no variant
    is dropped).

    ``results``: ``{variant name: (b passed, c passed)}`` in the card's declared order, booleans. Returns
    ``{"run_status", "route", "failed_b", "failed_c"}`` (the two lists name the variants that fail each gate,
    so a card whose variants fail both gates names both failures, S4):

    - every (b) and every (c) pass → "run", "M4";
    - any (c) fails → "not run — cost gate", "out of plan A" (no A2, S4), whatever (b) gives;
    - otherwise some (b) fails and every (c) passes → "not run — N5 by design", "A2".
    """
    if not isinstance(results, dict) or not results:
        raise ValueError("results must be a non-empty dict {variant: (b, c)}")
    failed_b, failed_c = [], []
    for name, gates in results.items():
        if not isinstance(gates, tuple) or len(gates) != 2 or not all(isinstance(g, (bool, np.bool_)) for g in gates):
            raise ValueError(f"variant {name!r}: give (b passed, c passed) as two booleans")
        if not gates[0]:
            failed_b.append(name)
        if not gates[1]:
            failed_c.append(name)
    status, route = COST_GATE if failed_c else N5_BY_DESIGN if failed_b else RUN
    return {"run_status": status, "route": route, "failed_b": failed_b, "failed_c": failed_c}
