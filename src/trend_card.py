"""Phase 8, M4: the constants of card 39 and its two steps (``experiments/phase-8-m4-decisions.md``, EK2-EK6).

- ``count``: the count made before the run (EK4), and ``count_lines``, the only five lines that may be shown.
- ``grade``: signal, cap and grade of E1, with the four checks of EK6. It returns nothing if a check fails.
- ``recorded_count``: the count that the card says, taken from its text.

Every function is pure: it receives a ``BasketData`` already loaded, or a text. Nothing here opens a file or prints. Only the
two notebooks of the card load the real prices.
"""

from __future__ import annotations

import re
from typing import NamedTuple

import pandas as pd

from src import basket, basket_grade
from src.basket_data import BasketData

# --- Constants of the card (EK3) ------------------------------------------------------------------------
FIRST_SESSION = "2006-02-28"         # the close from which the first 12 months are measured
FIRST_MONTH = "2007-03"              # first graded month
LAST_MONTH = "2025-11"               # last graded month
LATER = "2013-01"                    # first month of the later window
COST = 0.0034                        # per side, ASSUMED
N_TRIALS = 19                        # the N of the label (OE1)
OTHER_N = (21, 22, 26)               # for information
SEED_PASS = 39                       # bootstrap of "pass"
SEED_INTERVAL = 139                  # interval of 95 %
SEED_RANGE = 239                     # range of worst drawdowns

# --- What the checks expect (EK6) -----------------------------------------------------------------------
GRADED_MONTHS = 225
GRADED_SESSIONS = 4_719
LATER_MONTHS = 155
LATER_START = "2013-01-02"           # first session of the later window
SHIFTS = 201
YAHOO_OPENS = 19                     # first opens that the audit took from Yahoo: exactly these
MAX_YAHOO_CLOSES = 126               # at most: the audit also covers sessions before FIRST_SESSION

RECORDED = re.compile(r"^\*\*Count before the run:\*\* (\d+) months with a change\b", re.M)


class CheckFailed(RuntimeError):
    """A check of EK6 failed. The message is the name of the check and never a number of the result."""


class CountShown(NamedTuple):
    """The five things that the count may show (EK4). No fund, month, weight, price, return or balance."""
    graded_months: int
    graded_sessions: int
    years: float
    change_months: int
    enough: bool                     # PF8 is met


# --- The count before the run (EK4) ---------------------------------------------------------------------

def _held(data: BasketData) -> pd.DataFrame:
    return basket.trend_signal(data.closes, data.cash, data.sessions, FIRST_MONTH)


def _count(held: pd.DataFrame, data: BasketData) -> CountShown:
    graded = data.sessions[data.sessions >= held.index[0]]
    c = basket.count_changes(held, graded)
    return CountShown(graded_months=len(held), graded_sessions=len(graded), years=c.years,
                      change_months=c.change_months, enough=c.enough)


def count(data: BasketData) -> CountShown:
    """The count of PF8, from the signal alone. The volatility cap is not computed."""
    return _count(_held(data), data)


def short_label(shown: CountShown) -> basket_grade.Label:
    """The label when the count falls short (EK5): there is no run. An error if the count is enough."""
    return basket_grade.label_not_run(basket.Count(change_months=shown.change_months, years=shown.years,
                                                   enough=shown.enough))


def count_lines(shown: CountShown) -> list[str]:
    """The five lines of the count, and nothing else."""
    met = "yes" if shown.enough else f"no: {short_label(shown).text}"
    return [f"graded months: {shown.graded_months}",
            f"graded sessions: {shown.graded_sessions}",
            f"years: {shown.years:.2f}",
            f"months with a change: {shown.change_months}",
            f"PF8 met (at least {basket.MIN_YEARS} years and {basket.MIN_CHANGE_MONTHS} months with a change): {met}"]


def recorded_count(card_text: str) -> int:
    """The months with a change written in section 6 of the card: ``**Count before the run:** N months with a change``."""
    found = RECORDED.findall(card_text.replace("\r\n", "\n"))
    if len(found) != 1:
        raise ValueError("the card must have exactly one line '**Count before the run:** N months with a change'")
    return int(found[0])


# --- The run (EK6) --------------------------------------------------------------------------------------

def _require(met: bool, name: str) -> None:
    if not met:
        raise CheckFailed(f"check failed: {name}. No result is shown")


def _check_sources(data: BasketData) -> None:
    """Check 4: how many prices come from the second source, as in the audit."""
    _require(int(data.open_sources["yahoo"].sum()) == YAHOO_OPENS, "first opens from Yahoo")
    _require(int(data.close_sources["yahoo"].sum()) <= MAX_YAHOO_CLOSES, "closes from Yahoo")


def _check_held(data: BasketData, held: pd.DataFrame, recorded: int) -> None:
    """Check 3: the signal of these data, with the count that the card says, and enough changes to run (EK5)."""
    _require(held.equals(_held(data)), "markets held")
    shown = _count(held, data)
    _require(type(recorded) is int and shown.change_months == recorded, "count recorded in the card")
    _require(shown.enough, "minimum sample")


def _check_calendar(result: basket_grade.Grade) -> None:
    """Check 1: the lengths that the card gives."""
    rule = result.accounts["rule"]
    _require(len(rule.paid) == GRADED_MONTHS, "graded months")
    _require(len(rule.returns) == GRADED_SESSIONS, "graded sessions")
    _require(int((rule.paid.index >= result.later_start).sum()) == LATER_MONTHS, "months of the later window")
    _require(len(result.shift_sharpes) == SHIFTS, "shifts")


def _check_settings(result: basket_grade.Grade) -> None:
    """Check 2: what the grade says it was run with is what the card fixes."""
    _require(result.rate == COST, "cost")
    _require((result.seed_pass, result.seed_interval, result.seed_range) == (SEED_PASS, SEED_INTERVAL, SEED_RANGE), "seeds")
    _require((str(result.first_month), str(result.last_month)) == (FIRST_MONTH, LAST_MONTH), "first and last graded month")
    _require(result.later_start == pd.Timestamp(LATER_START, tz="UTC"), "start of the later window")
    _require(result.n_trials == N_TRIALS and tuple(result.dsr_by_n) == (N_TRIALS, *OTHER_N), "N of the DSR")
    _require(result.weights_are_capped is True, "weights with the cap")


def grade(data: BasketData, recorded: int) -> basket_grade.Grade:
    """Signal, cap and grade of E1. ``recorded``: the months with a change that the card says.

    The checks on the inputs come first, so a wrong count stops before any account is computed. ``CheckFailed`` names the
    check that failed; the result is returned only if all of them pass.
    """
    _check_sources(data)
    held = _held(data)
    _check_held(data, held, recorded)
    weights = basket.volatility_cap(data.closes, data.cash, data.sessions, held).weights
    result = basket_grade.grade_basket(
        data.closes, data.opens, data.cash, data.sessions, held, weights, later=LATER, rate=COST, n_trials=N_TRIALS,
        other_n=OTHER_N, seed_pass=SEED_PASS, seed_interval=SEED_INTERVAL, seed_range=SEED_RANGE)
    _check_calendar(result)
    _check_settings(result)
    return result
