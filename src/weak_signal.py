"""Phase 9, idea 2-7: its signal and the count of PF8 (``experiments/phase-9-2-7-signal-note.md``, W1-W5; amendments 7 and 8).

Pure functions over tables already read. Nothing here gives back a return, a rank or the markets of any month: ``run`` shows a count and the checks.
Months are ``pandas.Period`` with frequency "M".

The main source has no close of March 1996, the base of the first part (bought for October 2000). That part lives until September 2003, the first month
that is counted, so it is left out and the count is given between two numbers, one apart (amendment 8).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.fund_audit import END, adjustment_factors, expected_sessions, month_edges, table_events, usable_closes

FUNDS = ("EWA", "EWC", "EWD", "EWG", "EWH", "EWI", "EWJ", "EWK", "EWL", "EWN", "EWO", "EWP", "EWQ", "EWS", "EWU", "SPY")   # in alphabetical order
START = pd.Timestamp("1996-03-01", tz="UTC")
BASE, FIRST_DECISION, LAST_DECISION, FIRST_GRADED = (pd.Period(x, "M") for x in ("1996-04", "2000-10", "2025-10", "2003-09"))
LOOK, PARTS, PICKS = 54, 36, 5
LATE_CLOSE = 3                                       # W2: sessions that the last close of a month may be before its last session
RETURN_TOL = 0.005                                   # W4: difference of a monthly return between sources
MAX_DIFFERENT = 0.05                                 # W4: share of the months of all the funds
MIN_CHANGES = 30                                     # PF8


class DataStopped(ValueError):
    """The data are not as the note says: nothing is worked out."""


@dataclass(frozen=True)
class Result:
    """All that the count lets anybody see."""
    main: tuple[int, int]
    witness: tuple[int, int]
    outcome: str
    first_month: str
    last_month: str
    months: int
    months_that_differ: int
    months_compared: int
    funds_with_a_difference: int


# --- W2. Value of a fund at the end of each month ----------------------------------------------------------
def month_values(close: pd.Series, events: dict, name: str) -> pd.Series:
    """Adjusted close (A3 of Phase 8) of the last valid close of each month, from ``BASE`` to ``LAST_DECISION``."""
    if not close.index.is_unique or not close.index.is_monotonic_increasing:
        raise DataStopped(f"{name}: the days are repeated or not in order")
    close, moved = usable_closes(close, events)
    try:
        adjusted = close * adjustment_factors(close, moved)
    except ValueError:                                                           # its text may hold a price
        raise DataStopped(f"{name}: a dividend is not possible with the close before it") from None
    sessions = expected_sessions(START, END)
    out, missing = {}, []
    for last in month_edges(sessions)[1]:
        m = pd.Period(year=last.year, month=last.month, freq="M")
        if m < BASE:
            continue
        if m > LAST_DECISION:
            break
        at = int(adjusted.index.searchsorted(last, side="right")) - 1
        limit = sessions[max(sessions.get_loc(last) - LATE_CLOSE, 0)]
        if at < 0 or adjusted.index[at] < limit:
            missing.append(str(m))
        else:
            out[m] = float(adjusted.iloc[at])
    if missing:
        raise DataStopped(f"{name}: no close in the last {LATE_CLOSE + 1} sessions of {', '.join(missing)}")
    return pd.Series(out)


def from_tiingo(table: pd.DataFrame, fund: str) -> pd.Series:
    events, invalid = table_events(table)
    if invalid:
        raise DataStopped(f"Tiingo {fund}: {len(invalid)} days have a dividend or a split that is not valid")
    return month_values(table["close"], events, f"Tiingo {fund}")


def from_yahoo(table: pd.DataFrame, events: dict, fund: str) -> pd.Series:
    """Its closes and its dividends already come in the units of today, so its splits are not applied again."""
    return month_values(table["close"], {d: (dividend, 1.0) for d, (dividend, _) in events.items() if dividend}, f"Yahoo {fund}")


# --- W3. Signal and count ----------------------------------------------------------------------------------
def held(values: pd.DataFrame) -> pd.DataFrame:
    """True if some live part holds the market, in each graded month; in the first one, without the part that is not known."""
    if tuple(values.columns) != FUNDS or not values.index.equals(pd.period_range(BASE, LAST_DECISION, freq="M")):
        raise DataStopped("the funds or the months are not those of the rule")
    past = (values / values.shift(LOOK)).loc[FIRST_DECISION:]
    # a tie goes to the first in alphabetical order, which is that of the columns
    order = np.argsort(past.to_numpy(), axis=1, kind="stable")[:, :PICKS]
    bought = np.zeros(past.shape, dtype=int)
    np.put_along_axis(bought, order, 1, axis=1)
    live = pd.DataFrame(bought, index=past.index + 1, columns=past.columns).rolling(PARTS, min_periods=1).sum()
    return live.loc[FIRST_GRADED:] > 0


def changes(position: pd.DataFrame) -> tuple[int, int]:
    """Lowest and highest number of months in which some market enters or leaves (PF8), for any first part. The month before the first one is all in
    cash, so the first one always counts. The second one may count or not, and no other depends on the first part."""
    now = position.to_numpy()
    low = 1 + int((now[2:] != now[1:-1]).any(axis=1).sum())
    return low, low + 1


# --- W4. Both sources --------------------------------------------------------------------------------------
def outcome(main: tuple[int, int], witness: tuple[int, int], share: float) -> str:
    if share > MAX_DIFFERENT:
        return "whole audit first: the sources differ too much"
    numbers = main + witness
    if max(numbers) < MIN_CHANGES:
        return "not evaluable"
    return "30 or more" if min(numbers) >= MIN_CHANGES else "whole audit first: the numbers are on both sides of 30"


def run(main: pd.DataFrame, witness: pd.DataFrame) -> Result:
    position = held(main)
    far = (main.pct_change().iloc[1:] - witness.pct_change().iloc[1:]).abs().to_numpy() > RETURN_TOL
    a, b = changes(position), changes(held(witness))
    return Result(a, b, outcome(a, b, far.mean()), str(position.index[0]), str(position.index[-1]), len(position), int(far.sum()), far.size,
                  int(far.any(axis=0).sum()))
