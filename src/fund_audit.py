"""Data audit of Phase 8, M1: pure functions, no network and no files.

"The rules" always means ``experiments/phase-8-m1-audit-rules.md`` (A0 to A12) with its addendum 1,
``experiments/phase-8-m1-audit-rules-addendum-1.md`` (B1 to B4), and its addenda 2, ``...-addendum-2.md``
(D1 to D5), 3, ``...-addendum-3.md`` (E1 to E5), 4, ``...-addendum-4.md`` (F1 to F5), 5, ``...-addendum-5.md``
(H0 to H6), 6, ``...-addendum-6.md`` (J1 to J7), 7, ``...-addendum-7.md`` (K1 to K5), 8, ``...-addendum-8.md`` (L1),
9, ``...-addendum-9.md`` (M0 to M6), 10, ``...-addendum-10.md`` (N1 to N8), and 11, ``...-addendum-11.md`` (P1 to P5). Where they
differ, the last one wins.

It computes no signal, weight, volatility, Sharpe ratio, average return or cumulative return (A0). Every threshold is
written once below, as a constant next to the number of its rule.

**Shapes.** A price table is a DataFrame indexed by date (00:00 UTC of the New York date of the session, PF2) with
``open, high, low, close, volume``; the one of Tiingo also has ``dividend`` and ``split``. Events are a dictionary
``{date: (dividend, split)}``: dividend in USD per NEW share (0 = none) and new shares per old share (1 = none).

**Outcome of a fund.** ``failures`` are final: the fund does not pass. ``doubtful`` are cases that wait for the record of
the issuer or for the owner; the program never decides them. A fund passes only if both lists are empty (A10).

**Resolutions.** What the issuer or the owner decided comes from outside, as a dictionary with these lists. Each entry
also needs ``decided_on`` (YYYY-MM-DD), ``by``, ``reason`` and ``source``. ``by`` is fixed for each kind (D2.1):

- ``days`` ("owner"): ``fund, date, field`` ("open" / "close"), ``use`` ("tiingo" / "yahoo") (A7, step 3).
  With a third witness they are refused: a price that it does not settle stops M1 (J3);
- ``names`` ("owner"): ``fund, name``: the exact name that Tiingo gives (copy it from ``results.json``) is the one of the
  fund. If Tiingo gives another name, the decision no longer applies (B2, C1). It also settles a ticker or a name saved as
  "None", and then ``source`` is the record of the issuer (F4, R6);
- ``events`` ("issuer"; or "owner" if the issuer has no record, and then ``reason`` must contain "no record"):
  ``fund, date, dividend, split, cause``: what really happened that day; 0 and 1 mean nothing (A8). ``cause`` is one of
  ``CAUSES`` and must exist on that date (D2.2);
- ``confirmations`` ("owner"): ``fund, date, dividend, split``: that resolved event, with exactly those numbers, is right
  although it leaves a step, the step cannot be checked (E2.2), or it matches no source (F1). It covers only the change
  that its own event produces (F2). One that is not needed, or has other numbers than the event, is refused (F4, R5);
- ``issuer_years`` ("issuer"): ``fund, year, payments`` (list of ``{"date", "amount"}``; empty if it paid nothing) (A8).
  Amounts go in the units of the day of the payment, before any later split; whoever writes them checks it (B3, 19). Those of
  EEM before its split go as the table of the issuer shows them, and the audit finds their units (M2 and P1, ``units_of_the_day``).
  A payment of DBC may also have ``decimals``: how many its document gives. With fewer than four, the payment of Tiingo is rounded
  to them before it is compared (P2, ``dividends_agree``). For SPY, EFA, EEM and IEF the payments must be the ones of
  ``issuer-payments.json`` (P4, ``check_the_two_records``).
  Payments of the same day are added together (D2.7). An entry of GLD also needs ``fiscal_years``, a list of ``[from, to]``:
  the fiscal years of the reports that were read. The year counts only if they cover it whole (N4);
- ``issuer_totals`` ("issuer"), only for VNQ: ``fund, from, to, total``: what one share received in that fiscal year, both days
  included. It checks the total and not each payment, which is weaker than A8 (M4 and N4, ``check_totals``);
- ``gaps`` ("issuer"): ``fund, from, to``: no payment between these two dates (A8). At the ends of the history, one of
  them is the first or the last session (D2.6). One that is not in doubt is refused (F4, R5);
- ``rate`` ("H.15"): ``date``: the value outside the limits is the one of the H.15 release (A9).

The file is public. It may have amounts and factors of the record of the issuer, which is public too, and never a price of
Tiingo or Yahoo nor an amount copied from them (D2.8).

**The third witness (addenda 5 to 7).** Optional. Without it, the audit is the one of addenda 1 to 4 with K3, and its result has
no field about a witness. With it, ``ThirdWitness`` looks at the closes and at the opens that trade on which Tiingo and Yahoo
disagree, and it can only choose between their two prices: its own price is never used.

**What a result may contain (A0).** Counts, dates, pass or fail, and ``diff_pct``: the size, without sign, of a difference
between the two sources, in percent. The same difference in USD is never shown next to it: both together give the price.
Above 100 it is the text ``MORE_THAN_100`` (H6). Of the third witness, only counts and which source it agrees with.
"""

from __future__ import annotations

import copy
import math
import re
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

import numpy as np
import pandas as pd

from src.validation import DEV_END, assert_no_holdout

# --- constants of the rules ---------------------------------------------------------------------------
FUNDS = ("SPY", "EFA", "EEM", "VNQ", "IEF", "GLD", "DBC")              # A1
START = pd.Timestamp("2006-01-01", tz="UTC")                            # A2.1
END = DEV_END                                                           # A2.1: 2025-11-30
ADJ_STEP = 0.0010                                                       # A3, D2.3 and D2.4: step above 0.10 %
SPECIAL_CLOSINGS = ("2007-01-02", "2012-10-29", "2012-10-30", "2018-12-05", "2025-01-09")   # A4
JUNETEENTH_FROM = 2022                                                  # A4
LATE_START_FUND = "DBC"                                                 # A4
LATEST_START = pd.Timestamp("2006-02-28", tz="UTC")                     # A4: also the close that every fund needs
DAY_WITHOUT_LATE_FUND = pd.Timestamp("2006-01-31", tz="UTC")            # A4
FIRST_GRADED_MONTH = "2007-03"                                          # A4
LAST_GRADED_MONTH = "2025-11"                                           # A7
RANGE_TOL_USD = 0.01                                                    # A5, C4
MAX_REPLACED = 5                                                        # A6.2
CLOSE_TOL = (0.02, 0.0005)                                              # A7: USD, share of the price of Tiingo
OPEN_TOL = (0.05, 0.0025)                                               # A7
MAX_CLOSE_DISAGREE = 0.005                                              # A7: share of the sessions
MAX_OPEN_DISAGREE = 0.05                                                # A7: share of the months
KEEP_MAIN_DIFF = 0.01                                                   # A7, step 2
DIVIDEND_TOL = (0.001, 0.005)                                           # A8: USD, share of the amount
ADDENDA = 11                                                            # the last addendum that this code follows
ISSUER_YEARS = (2008, 2020)                                             # A8: for the funds without a file of their issuer
EVERY_YEAR_FUNDS = ("SPY", "EFA", "EEM", "IEF")                         # N1: every year is compared, from START to END
ROUNDED_FUND = "DBC"                                                    # P2: the only fund whose issuer may give rounded amounts
ROUNDED_FUND_YEARS = (2006, 2022)                                       # P2: first and last year read, all compared
FULL_DECIMALS = 4                                                       # P2: an amount given with fewer of them is a rounded one
NO_PAYMENT_FUND = "GLD"                                                 # A8. Its years come from reports of fiscal years (N4)
UNITS_FUND, UNITS_SPLIT_DAY, UNITS_FACTOR = "EEM", pd.Timestamp("2008-07-24", tz="UTC"), 3.0       # M2. No other factor is tried
TOTALS_FUND = "VNQ"                                                     # M4: the only fund whose years may be checked by totals
MAX_FISCAL_YEAR = 366                                                   # M4: days. The total of a longer time is not of one year
MAX_GAP_RATIO = 1.5                                                     # A8
RATE_MAX_AGE_DAYS = 5                                                   # A9
RATE_RANGE = (0.0, 8.0)                                                 # A9, percent
MIN_COVERAGE = 0.95                                                     # B1, D1.1, E1.2: share of the expected sessions
LATE_SPLIT_AGREE = 0.995                                                # B2 (A7): share of the common sessions
WITNESS_END = pd.Timestamp("2017-03-31", tz="UTC")                      # H1: its files go from START to this day
WITNESS_COVERAGE = 0.95                                                 # H2.2 and J1: share of the sessions of its window
WITNESS_CLOSES = 0.99                                                   # H2.2 and J1: share of the control closes with a price
WITNESS_OPENS = 0.95                                                    # H2.3 and J1: share of the control opens with a price
WITNESS_OTHER_FUND = 0.50                                               # J2.2 and K1: below it, the owner may have to repeat a file
WITNESS_GROUPS = {"EEM": ("2007-02-22", "2007-08-17"), "VNQ": ("2008-08-08", "2008-09-18"),
                  "DBC": ("2008-08-11", "2008-11-24")}                  # H4
NEAR_SESSIONS = 20                      # not in addendum 5: information that the owner asked for on 2026-12-24
FIRST_AUDIT = "b677531c80c5247ce157d54556a7926e869abc28"                # H0: the commit of the first audit

# L1.4: what the second audit found in EEM, before its split was settled (``report.md`` of that commit): disagreements without the
# witness, and those that it left
SECOND_AUDIT = "da26bd124c14f4a06113194fa51c14a98ab18c2c"
SECOND_AUDIT_EEM = {"close": (29, 0), "open": (3, 0)}

# C1. These words must all be in the name that Tiingo gives. If one is not, the fund is doubtful and the owner decides
# about that exact name (B2); the report shows the name.
NAME_WORDS = {
    "SPY": ("SPDR", "S&P 500"), "EFA": ("ISHARES", "EAFE"), "EEM": ("ISHARES", "EMERGING MARKETS"),
    "VNQ": ("VANGUARD", "REAL ESTATE"), "IEF": ("ISHARES", "7-10 YEAR"), "GLD": ("SPDR", "GOLD"),
    "DBC": ("DB COMMODITY",),
}

# Prices are in cents, but the sources send binary numbers with small noise (Yahoo: about 7 digits). Differences are
# rounded to 4 decimals of a dollar before they are compared, so that a difference of exactly 0.02 counts as 0.02.
DIFF_DECIMALS = 4
EPS = 1e-9

PRICES = ["open", "high", "low", "close"]
RESOLUTION_KEYS = ("days", "names", "events", "confirmations", "issuer_years", "issuer_totals", "gaps", "rate")
DECIDES = {"days": ("owner",), "names": ("owner",), "events": ("issuer", "owner"), "confirmations": ("owner",),
           "issuer_years": ("issuer",), "issuer_totals": ("issuer",), "gaps": ("issuer",), "rate": ("H.15",)}                      # D2.1
IMPOSSIBLE = "impossible factor"                                        # E2.1
MISSING = "None"                                                        # F4, R6: how the download saved an absent text
CAUSES = ("sources differ", "step", "gap", "issuer year", IMPOSSIBLE)   # D2.2 and E2.1
MIN_PAYMENTS = 3                                                        # B3 point 21 and E2.6
INFORMATION = "for information"                                         # an open that does not trade (B2)
NOT_CHECKED = "payments not checked with the issuer"                    # A8. The draft of resolutions looks for these words
SPLITS_DIFFER = "the splits differ"                                     # A8 and L1.1
WEAKER = ("This is weaker than A8: it checks the total and not each payment, and a payment with the same wrong date in both sources "
          "would not be seen.")                                         # M4, with its words
WEAKER_UNITS = ("The units before the split were chosen because they agree with Tiingo. An error of exactly 3 times in both sources "
                "would not be seen.")                                   # N5, with its words
WEAKER_TOTALS = ("The tolerance is taken over the total of the year. One payment can be wrong by several times what A8 allows, and "
                 "two errors can cancel.")                             # N5, with its words
WEAKER_ROUNDED = ("The issuer gives these amounts with fewer than four decimals. They agree if the payment of Tiingo, rounded to the "
                  "same decimals, is equal. This is less strict than A8: with two decimals, up to half a cent. It is only for "
                  f"{ROUNDED_FUND}.")                                    # P2
NOTHING = (0.0, 1.0)                                                    # no dividend, no split
MORE_THAN_100 = "more than 100"                                         # H6
TOLERANCES = {"close": CLOSE_TOL, "open": OPEN_TOL}
SIDES = ("tiingo", "yahoo", "both", "neither", "no price")              # H3 and H4: with which source the witness agrees
SETTLES = {"tiingo": "tiingo", "yahoo": "yahoo", "both": "tiingo"}      # H3: whose price is used. The others settle nothing


class ResolutionError(ValueError):
    """The file of resolutions has an entry that is incomplete, repeated or not allowed."""


def iso(ts) -> str:
    return f"{pd.Timestamp(ts):%Y-%m-%d}"


def day(text: str) -> pd.Timestamp:
    """00:00 UTC of a date written YYYY-MM-DD, and nothing else."""
    if not isinstance(text, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        raise ValueError("a date must be written YYYY-MM-DD")
    return pd.Timestamp(text, tz="UTC")


# --- A4. calendar -------------------------------------------------------------------------------------

def easter(year: int) -> date:
    """Easter Sunday (Gregorian calendar, anonymous algorithm). Good Friday is two days before."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = divmod(b, 4)
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    month, d0 = divmod(h + m - 7 * n + 114, 31)
    return date(year, month, d0 + 1)


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    first = date(year, month, 1)
    return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))


def _observed(d: date) -> date:
    """Saturday moves to Friday and Sunday to Monday."""
    return d + timedelta(days={5: -1, 6: 1}.get(d.weekday(), 0))


def nyse_holidays(year: int) -> set[date]:
    """Regular holidays of the New York Stock Exchange (A4), without the special closings."""
    new_year = date(year, 1, 1)
    out = {
        new_year if new_year.weekday() == 5 else _observed(new_year),   # on a Saturday it is not moved
        _nth_weekday(year, 1, 0, 3),                                    # Martin Luther King
        _nth_weekday(year, 2, 0, 3),                                    # Washington
        easter(year) - timedelta(days=2),                               # Good Friday
        _nth_weekday(year, 6, 0, 1) - timedelta(days=7),                # Memorial Day: last Monday of May
        _observed(date(year, 7, 4)),
        _nth_weekday(year, 9, 0, 1),                                    # Labor Day
        _nth_weekday(year, 11, 3, 4),                                   # Thanksgiving
        _observed(date(year, 12, 25)),
    }
    if year >= JUNETEENTH_FROM:
        out.add(_observed(date(year, 6, 19)))
    return out


def expected_sessions(start=START, end=END) -> pd.DatetimeIndex:
    """Every session of the exchange from ``start`` to ``end``, both included, at 00:00 UTC of its date."""
    days = pd.date_range(start, end, freq="B")
    closed = {day(d) for d in SPECIAL_CLOSINGS}
    for year in range(days[0].year, days[-1].year + 1):
        closed |= {pd.Timestamp(d, tz="UTC") for d in nyse_holidays(year)}
    return days[~days.isin(list(closed))]


def month_edges(sessions: pd.DatetimeIndex) -> tuple[pd.DatetimeIndex, pd.DatetimeIndex]:
    """First and last session of each calendar month of ``sessions``."""
    s = pd.Series(sessions, index=sessions)
    g = s.groupby(sessions.strftime("%Y-%m"))
    return pd.DatetimeIndex(g.min()), pd.DatetimeIndex(g.max())


def calendar_conflicts(tables: dict, sessions: pd.DatetimeIndex) -> dict:
    """Days on which ALL the funds in BOTH sources disagree with the calendar (A4).

    ``tables``: ``{(fund, source): DataFrame}``. A fund counts from its first row in that source.
    """
    absent, extra = None, None
    for (fund, _), table in tables.items():
        dates = table.index.unique()
        first = dates.min() if fund == LATE_START_FUND and len(dates) else START
        before = set(sessions[sessions < first])                        # not started yet: it has no say
        a = set(sessions.difference(dates)) | before
        absent = a if absent is None else absent & a
        e = set(dates.difference(sessions))
        extra = e if extra is None else extra & e | {d for d in extra if d < first}
    return {"missing_everywhere": sorted(map(iso, absent or ())), "open_everywhere": sorted(map(iso, extra or ()))}


# --- B1. incomplete answers ---------------------------------------------------------------------------

def valid_range_and_volume(table: pd.DataFrame) -> np.ndarray:
    """Rows with a high and a low that are finite and above 0, and a volume that is finite and not below 0 (E1.2)."""
    hl, volume = table[["high", "low"]].to_numpy(dtype=float), table["volume"].to_numpy(dtype=float)
    return (np.isfinite(hl) & (hl > 0)).all(axis=1) & np.isfinite(volume) & (volume >= 0)


def complete_days(table: pd.DataFrame) -> pd.DatetimeIndex:
    """The only days that count in B1: the four prices are finite and above 0, and the volume is valid (D1.1, E1.2)."""
    oc = table[["open", "close"]].to_numpy(dtype=float)
    return table.index[(np.isfinite(oc) & (oc > 0)).all(axis=1) & valid_range_and_volume(table)]


def low_coverage(dates: pd.DatetimeIndex, case: str, fund: str | None = None, sessions=None) -> dict | None:
    """``{"case", "found", "expected"}`` if ``dates`` has fewer than 95 % of the expected sessions; None if it is enough.

    ``dates``: the complete days of a table, or those on which the rate has a value. Repeated days and days that are not
    sessions do not count. DBC counts from 2006-02-28.
    """
    sessions = expected_sessions() if sessions is None else sessions
    if fund == LATE_START_FUND:
        sessions = sessions[sessions >= LATEST_START]
    found = int(sessions.isin(dates).sum())
    return {"case": case, "found": found, "expected": len(sessions)} if found < MIN_COVERAGE * len(sessions) - EPS else None


def no_payment(fund: str, dividends) -> dict | None:
    """The case of a source without any dividend, for a fund other than GLD."""
    paid = int((np.asarray(dividends, dtype=float) > 0).sum())
    return {"case": "no dividend", "found": 0, "expected": 1} if paid == 0 and fund != NO_PAYMENT_FUND else None


# --- A3. adjustment -----------------------------------------------------------------------------------

def event_factor(dividend: float, split: float, prev_close: float) -> float:
    """g = (1 / s) x (1 - D x s / C) of A3. D is per new share; C is the raw close of the session before."""
    g = (1.0 / split) * (1.0 - dividend * split / prev_close)
    if not (math.isfinite(g) and g > 0):
        raise ValueError("an event gives an adjustment factor that is not a positive number")
    return g


def both_factors(dividend: float, split: float, prev_close: float, close: float) -> tuple[float, float] | None:
    """The factor of an event with the two conventions of D2.4: with the close of the session before, and with the one of the
    ex-date, P / (P + D). None if the first one is not a positive number. Without a dividend no price takes part."""
    if dividend == 0:
        return 1.0 / split, 1.0 / split
    if not (math.isfinite(prev_close) and prev_close > 0):
        return None
    try:
        return event_factor(dividend, split, prev_close), close / (close + dividend) / split
    except ValueError:
        return None


def adjustment_factors(close: pd.Series, events: dict) -> pd.Series:
    """Factor of each day: the product of g over all LATER ex-dates; 1 on the last day (A3).

    The same number multiplies the open and the close of that day (PF4). ``close``: raw closes, one row per session.
    An event on the first day changes nothing, because no earlier day exists.
    """
    if not (close.index.is_unique and close.index.is_monotonic_increasing):
        raise ValueError("the closes must be sorted and have one row per day")
    g = np.ones(len(close))
    values = close.to_numpy(dtype=float)
    for when, (dividend, split) in events.items():
        if when not in close.index:
            raise ValueError(f"the event of {iso(when)} is not on a day of the table")
        i = close.index.get_loc(when)
        if i > 0:
            g[i] = event_factor(dividend, split, values[i - 1])
    later = np.append(np.cumprod(g[::-1])[::-1][1:], 1.0)
    return pd.Series(later, index=close.index, name="factor")


def table_events(table: pd.DataFrame) -> tuple[dict, list]:
    """Events in the rows of Tiingo, and the dates whose dividend or split is not a valid number."""
    events, invalid = {}, []
    for when, d, s in zip(table.index, table["dividend"].to_numpy(float), table["split"].to_numpy(float)):
        if not (math.isfinite(d) and d >= 0 and math.isfinite(s) and s > 0):
            invalid.append(when)
        elif (d, s) != NOTHING:
            events[when] = (float(d), float(s))
    return events, invalid


def usable_closes(close: pd.Series, events: dict) -> tuple[pd.Series, dict]:
    """``(closes, events)``: the valid raw closes, and the events moved to the first of them on or after their date (an
    event on a day without a valid close is applied on the next valid one)."""
    close = close.astype(float)
    close = close[np.isfinite(close) & (close > 0)]
    moved: dict = {}
    for when in sorted(events):
        later = close.index[close.index >= when]
        if len(later):
            (d0, s0), (d, s) = moved.get(later[0], NOTHING), events[when]
            moved[later[0]] = (d0 / s + d, s0 * s)
    return close, moved


def scaled_adjusted_close(adjusted: pd.Series) -> pd.Series:
    """The adjusted close of Tiingo over its own value on the last session that has it (E1.1). NaN where it is not valid.

    The division removes every dividend and split paid after the window. Nothing else takes part, so an absurd value in
    another column cannot spoil it. It is saved in ``data/`` and never shown; the column itself never leaves the memory.
    """
    one = adjusted[~adjusted.index.duplicated()].astype(float)
    one = one.where(np.isfinite(one) & (one > 0)).rename("adjusted")
    return one / one.dropna().iloc[-1] if one.notna().any() else one


class Track:
    """Our adjusted close over the one of Tiingo, session by session, to find the steps of A3 (E2.1).

    ``close``: raw closes; ``adjusted``: ``scaled_adjusted_close``; ``events``: the dividends and splits to apply. An event
    whose factor is not a positive number is left out, and its date is in ``impossible``. ``checkable``: the days that
    should have an adjusted close; those that lack it are in ``unchecked``.
    """

    def __init__(self, close: pd.Series, adjusted: pd.Series, events: dict, checkable: pd.DatetimeIndex):
        close, events = usable_closes(close, events)
        values = close.to_numpy()
        # D2.4: g with the previous close, over g with the close P of the ex-date, P / (P + D). 1 without a dividend.
        convention, self.impossible, possible, self.factors = np.ones(len(close)), set(), {}, {}
        for when, (dividend, split) in events.items():
            i = close.index.get_loc(when)
            if i == 0:
                continue                                                # no earlier day exists: it changes nothing
            pair = both_factors(dividend, split, values[i - 1], values[i])
            if pair is None:
                self.impossible.add(when)
                continue
            possible[when], self.factors[when] = (dividend, split), pair
            convention[i] = pair[0] / pair[1]
        r = close * adjustment_factors(close, possible) / adjusted.reindex(close.index)
        valid = (np.isfinite(r) & (r > 0)).to_numpy()
        self.days = close.index[valid]                                  # sessions with a ratio
        self.unchecked = close.index[~valid].intersection(checkable)
        self._ratio = r.to_numpy()[valid]
        self._other = self._ratio * np.cumprod(convention)[valid]       # what it would be with the other convention

    def _moves(self, i, j):
        """How much the ratio changes from position ``i`` to ``j``, with the convention that changes it less."""
        return np.minimum(np.abs(self._ratio[j] / self._ratio[i] - 1.0), np.abs(self._other[j] / self._other[i] - 1.0))

    def steps(self) -> list[tuple]:
        """Pairs (session before, session) between which it moves more than 0.10 % with both conventions (D2.4)."""
        i = np.arange(max(len(self.days) - 1, 0))
        jump = self._moves(i, i + 1) > ADJ_STEP + EPS
        return [(self.days[k], self.days[k + 1]) for k in i[jump]]

    def around(self, first, last) -> tuple | None:
        """The last session with a ratio before ``first`` and the first one after ``last``; None if one is missing."""
        i, j = self.days.searchsorted(first) - 1, self.days.searchsorted(last, side="right")
        return (self.days[i], self.days[j]) if i >= 0 and j < len(self.days) else None

    def comes_back(self, before, after) -> bool:
        """The ratio is the same on both days, within 0.10 % (D2.3)."""
        i, j = self.days.get_indexer([before, after])
        return bool(self._moves(i, j) <= ADJ_STEP + EPS)

    def change(self, before, after) -> tuple[float, float]:
        """What the ratio is multiplied by between the two days, with each convention."""
        i, j = self.days.get_indexer([before, after])
        return float(self._ratio[j] / self._ratio[i]), float(self._other[j] / self._other[i])

    def without(self, changes: dict) -> Track:
        """The same track once the changes ``{date: (change, change with the other convention)}`` are taken out (F2)."""
        out = copy.copy(self)
        for when, (a, b) in changes.items():
            later = self.days >= when
            out._ratio, out._other = np.where(later, out._ratio / a, out._ratio), np.where(later, out._other / b, out._other)
        return out


def sides_of(track: Track, when, moved_closes) -> tuple | None:
    """The last session with a ratio before ``when`` and the first one from ``when`` on, without the days of
    ``moved_closes``, whose close has a step of its own. None if one side is missing."""
    days = track.days[~track.days.isin(list(moved_closes))]
    k = days.searchsorted(when)
    return (days[k - 1], days[k]) if 0 < k < len(days) else None


def step_left(track: Track, when, moved_closes) -> str:
    """D2.5: the step of a day once its event has the resolved amount: "none", "REMAINS" or "cannot be checked"."""
    sides = sides_of(track, when, moved_closes)
    if when in track.impossible or sides is None:
        return "cannot be checked"
    return "none" if track.comes_back(*sides) else "REMAINS"


def sent_factors(tiingo: pd.DataFrame, when, close: float) -> tuple[float, float] | None:
    """F2.1: the factor of a day with the amount and the closes as Tiingo sent them (the two of ``both_factors``). None if it
    is impossible (F2.2). ``tiingo``: its rows, sorted and one per day. A day without a row has no event, and its session
    before is the last row that exists. ``close``: used for the ex-date if Tiingo sent no valid one."""
    i = tiingo.index.searchsorted(when)
    if i == 0 or i == len(tiingo) or tiingo.index[i] != when:
        return 1.0, 1.0
    prev, (sent, dividend, split) = float(tiingo["close"].iloc[i - 1]), tiingo[["close", "dividend", "split"]].iloc[i].astype(float)
    if not (math.isfinite(dividend) and dividend >= 0 and math.isfinite(split) and split > 0):
        return None
    return both_factors(float(dividend), float(split), prev, float(sent) if math.isfinite(sent) and sent > 0 else close)


def confirmed_changes(track: Track, tiingo: pd.DataFrame, confirmed, moved_closes, close: pd.Series, others: set,
                      sessions: pd.DatetimeIndex) -> tuple[dict, dict]:
    """F2: what each confirmed event that leaves a step covers. Returns ``(changes, impossible)``.

    ``changes`` goes to ``Track.without``: the factor with the values that Tiingo sent, over the one with the resolved ones.
    If the first is impossible, the date is a key of ``impossible``, and its value says if the whole step is covered: only
    if no date of ``others`` is within one session of it, nor inside the same stretch of resolved closes, where the step
    of the other one would be covered too.
    """
    changes, impossible = {}, {}
    for when in sorted(confirmed):
        if when in track.impossible:
            continue                                                    # the resolved event is impossible too: still doubtful
        sent = sent_factors(tiingo, when, float(close.get(when, np.nan)))
        if sent is not None:
            changes[when] = tuple(a / b for a, b in zip(sent, track.factors.get(when, (1.0, 1.0))))
            continue
        k = track.days.searchsorted(when)
        sides = sides_of(track, when, moved_closes) or ((track.days[k - 1], track.days[k]) if 0 < k < len(track.days) else None)
        p = sessions.searchsorted(when)
        lo, hi = sessions[max(p - 1, 0)], sessions[min(p + 1, len(sessions) - 1)]
        impossible[when] = not any(d != when and (lo <= d <= hi or (sides and sides[0] < d <= sides[1])) for d in others)
        if impossible[when] and sides:
            changes[when] = track.change(*sides)
    return changes, impossible


def explain_with_closes(track: Track, moved_closes: dict, sessions: pd.DatetimeIndex):
    """D2.3 and E2.4: a function that gives, for a step ``(lo, hi)``, the closes that explain it.

    A group of these closes in a row explains the steps around it only if the ratio comes back. What a confirmation covers
    is taken out of ``track`` before (F2).
    """
    back = []
    for first, last in runs(moved_closes, sessions):
        sides = track.around(first, last)
        if sides and track.comes_back(*sides):
            back.append((first, last, *sides))
    return lambda lo, hi: [
        f"close of {iso(d)}, resolved: {moved_closes[d]}" for first, last, before, after in back
        if before <= lo and hi <= after for d in sorted(moved_closes) if first <= d <= last]


def runs(days, sessions: pd.DatetimeIndex) -> list[tuple]:
    """``(first, last)`` of each group of ``days`` that are sessions in a row."""
    out: list[list] = []
    for p in sorted(sessions.get_indexer(list(days))):
        if out and p == out[-1][1] + 1:
            out[-1][1] = p
        else:
            out.append([p, p])
    return [(sessions[a], sessions[b]) for a, b in out]


# --- A5. checks of the rows of one source -------------------------------------------------------------

def check_rows(table: pd.DataFrame, sessions: pd.DatetimeIndex) -> dict:
    """C2, C3 and C5. ``rows`` are the rows that count; a row that fails C3 or C5 counts as missing."""
    repeated = table.index[table.index.duplicated()].unique()
    one = table[~table.index.duplicated()].sort_index()
    closed = one.index.difference(sessions)
    one = one[one.index.isin(sessions)]
    oc = one[["open", "close"]].to_numpy(dtype=float)
    bad = ~(np.isfinite(oc) & (oc > 0)).all(axis=1)                     # C3
    five = one[PRICES + ["volume"]].to_numpy(dtype=float)
    copied = np.zeros(len(one), dtype=bool)
    copied[1:] = (five[1:] == five[:-1]).all(axis=1)                    # C5
    return {"rows": one[~bad & ~copied], "repeated": list(repeated), "closed": list(closed),
            "bad": list(one.index[bad]), "copied": list(one.index[copied])}


def in_range(price, low, high):
    """C4, with its tolerance, for numbers or columns. A range that is not a number contains nothing."""
    return (price >= low - RANGE_TOL_USD - EPS) & (price <= high + RANGE_TOL_USD + EPS)


# --- A7. units and agreement --------------------------------------------------------------------------

def split_units(index: pd.DatetimeIndex, events: dict) -> np.ndarray:
    """Product of the splits after each day: what a split-adjusted price is multiplied by to be raw again."""
    units = np.ones(len(index))
    for when, (_, split) in events.items():
        if split != 1.0:
            units[index < when] *= split
    return units


def difference(main, witness):
    return np.round(np.abs(main - witness), DIFF_DECIMALS)


def agree(main, witness, tol: tuple[float, float], tiingo=None):
    """At most ``tol[0]`` USD or ``tol[1]`` of the price of Tiingo, the larger. For numbers or columns. ``tiingo``: that
    price, when ``main`` is another one."""
    return difference(main, witness) <= np.maximum(tol[0], tol[1] * (main if tiingo is None else tiingo)) + EPS


def shown_difference(main: float, other: float | None) -> float | str | None:
    """``diff_pct``: percent of the price of Tiingo, without sign. Above 100 only that is said (H6)."""
    if other is None:
        return None
    pct = float(100 * difference(main, other) / main)
    return MORE_THAN_100 if pct > 100 else round(pct, 3)


def late_split(main: pd.Series, witness: pd.Series) -> float:
    """The number that turns the witness into the main source if a split came after the window (A7); 1 if none did.

    The median ratio, rounded, must be a whole number of 2 or more (or its inverse) and, once undone, the closes must
    agree on at least 99.5 % of the common sessions (B2). The other days stay as disagreements.
    """
    both = main.index.intersection(witness.index)
    if len(both) == 0:
        return 1.0
    a, b = main.loc[both].to_numpy(float), witness.loc[both].to_numpy(float)
    ratio = float(np.median(a / b))
    k = round(max(ratio, 1.0 / ratio))
    if k < 2:
        return 1.0
    scale = float(k) if ratio > 1 else 1.0 / k
    return scale if agree(a, b * scale, CLOSE_TOL).sum() >= LATE_SPLIT_AGREE * len(both) - EPS else 1.0


def settle(main: pd.Series, witness: pd.Series | None, field: str) -> str:
    """How A7 resolves one price: "yahoo" or "tiingo" (step 1), "kept" (step 2) or "doubtful" (step 3)."""
    if witness is None:
        return "doubtful"
    m, w = main[field], witness[field]
    ranges = [(main["low"], main["high"]), (witness["low"], witness["high"])]
    m_in, w_in = ([in_range(p, lo, hi) for lo, hi in ranges] for p in (m, w))
    if not any(m_in) and all(w_in):
        return "yahoo"
    if not any(w_in) and all(m_in):
        return "tiingo"
    if difference(m, w) <= KEEP_MAIN_DIFF * m + EPS:
        return "kept"
    return "doubtful"


# --- H2 to H4. the third witness ----------------------------------------------------------------------

def percent_down(part: int, whole: int) -> float | None:
    """Percent with two decimals, rounded down, so that 98.996 is never shown as 99."""
    return math.floor(10_000 * part / whole + EPS) / 100 if whole else None


class ThirdWitness:
    """The prices of the third witness for one fund, already in the units of each day, and whether it is valid (H2).

    ``table``: its rows, one per day, with ``open`` and ``close`` as they came; nothing else of it is used (H1). ``t`` and
    ``y``: the rows of Tiingo and Yahoo that count, in the units of each day. ``units(index)``: what a split-adjusted price
    is multiplied by, the same as for Yahoo. ``sessions``: those of the fund.

    The control days of a price are those on which ``t`` and ``y`` agree. How many sessions have a price and how often it
    agrees are measured apart, for closes and for opens (J1): a control day without a price says nothing about the second.
    The days in dispute take no part in the agreement. ``files``: ``{name: rows}`` of each file, for J2.2 and K1.
    """

    def __init__(self, table: pd.DataFrame, t: pd.DataFrame, y: pd.DataFrame, units, sessions: pd.DatetimeIndex,
                 files: dict | None = None):
        if not table.index.is_unique or len(table) and (table.index.min() < START or table.index.max() > WITNESS_END):
            raise ValueError("the witness has a repeated day or a row outside its dates (H1)")
        self.sessions = sessions[sessions <= WITNESS_END]
        self.not_sessions = int((~table.index.isin(expected_sessions(START, WITNESS_END))).sum())       # counted, never used
        self.main = t.reindex(self.sessions)
        both = self.sessions[self.sessions.isin(t.index) & self.sessions.isin(y.index)]
        self.control = {f: both[agree(t.loc[both, f], y.loc[both, f], tol).to_numpy(bool)] for f, tol in TOLERANCES.items()}
        # H2.1: raw, or adjusted for splits if that agrees on more control closes. No other correction
        self.split_factor = factor = pd.Series(units(self.sessions), index=self.sessions, dtype=float)
        options = self._options(table)
        raw = options["raw"]
        self.units_agree = {name: len(self._agrees(prices, "close")) for name, prices in options.items()}
        self.units = "adjusted for splits" if self.units_agree["adjusted for splits"] > self.units_agree["raw"] else "raw"
        self.prices = options[self.units]
        self.sent = raw                                                 # J7: as the file came
        self.factor = factor if self.units != "raw" else factor * 0 + 1.0
        self.agrees = {f: self._agrees(self.prices, f) for f in TOLERANCES}
        self.priced = {f: self.control[f][raw.loc[self.control[f], f].notna()] for f in TOLERANCES}
        self.found = {f: int(raw[f].notna().sum()) for f in TOLERANCES}
        self.valid = {f: self.found[f] >= WITNESS_COVERAGE * len(self.sessions) - EPS
                      and 0 < len(self.priced[f]) and len(self.agrees[f]) >= share * len(self.priced[f]) - EPS
                      for f, share in (("close", WITNESS_CLOSES), ("open", WITNESS_OPENS))}                      # J1
        # J2.2: each file apart. It settles nothing. ``other_funds`` and ``is_of`` are filled by ``find_the_fund`` (K1)
        self.files = {}
        for name, rows in (files or {}).items():
            x = self.count_file(rows)
            self.files[name] = x | {"below_half": x["agrees"] < WITNESS_OTHER_FUND * x["control_closes"] - EPS,
                                    "other_funds": {}, "is_of": []}
        self.disputes: list[tuple] = []                                 # (day, price, side, equal to Tiingo, equal to Yahoo)

    def _options(self, table: pd.DataFrame) -> dict:
        """The prices of ``table`` on the sessions, in each of the two units of H2.1. A price that is not above 0 is none."""
        raw = table[["open", "close"]].astype(float).reindex(self.sessions)
        raw = raw.where(np.isfinite(raw) & (raw > 0))
        return {"raw": raw, "adjusted for splits": raw.mul(self.split_factor, axis=0)}

    def count_file(self, rows: pd.DataFrame) -> dict:
        """On how many control closes of this fund a file has a price, and on how many it agrees with Tiingo, in the better of
        the two units for that file (J2.2). The file may be the one of another fund (K1)."""
        options, days = self._options(rows), self.control["close"]
        n = int(options["raw"].loc[days, "close"].notna().sum())
        k = max(len(self._agrees(prices, "close")) for prices in options.values())
        return {"control_closes": n, "agrees": k, "agrees_pct": percent_down(k, n)}

    def _agrees(self, prices: pd.DataFrame, field: str) -> pd.DatetimeIndex:
        days = self.control[field]
        return days[agree(self.main.loc[days, field], prices.loc[days, field], TOLERANCES[field]).to_numpy(bool)]

    def side(self, when, field: str, tiingo: float, yahoo: float | None, note: bool = True) -> str:
        """With which source it agrees that day: one of ``SIDES`` (H3). ``note``: it counts in H4."""
        price = float(self.prices.at[when, field]) if when in self.prices.index else math.nan
        tol = TOLERANCES[field]
        if math.isnan(price):
            side = "no price"
        else:
            a, b = bool(agree(tiingo, price, tol)), yahoo is not None and bool(agree(yahoo, price, tol, tiingo))
            side = "both" if a and b else "tiingo" if a else "yahoo" if b else "neither"
        if note:
            # J7: in the units of the file. Half a cent is what rounding to the cent can move a price
            sent, factor = (self.sent.at[when, field], self.factor[when]) if when in self.prices.index else (math.nan, 1.0)
            cent = [p is not None and bool(difference(p / factor, sent) <= 0.005 + EPS) for p in (tiingo, yahoo)]
            self.disputes.append((when, field, side, *cent))
        return side

    def _count(self, field: str, first=None, last=None) -> dict:
        """H4: days in dispute by side, and on how many of them it is equal to the cent to the one it agrees with."""
        rows = [d for d in self.disputes if d[1] == field and (first is None or first <= d[0] <= last)]
        return {side: {"days": sum(d[2] == side for d in rows)}
                | ({"equal_to_tiingo": sum(d[2] == side and d[3] for d in rows)} if side in ("tiingo", "both") else {})
                | ({"equal_to_yahoo": sum(d[2] == side and d[4] for d in rows)} if side in ("yahoo", "both") else {})
                for side in SIDES}

    def _near(self, days: pd.DatetimeIndex) -> dict:
        return {f: {"control_days": int(self.control[f].isin(days).sum()), "with_price": int(self.priced[f].isin(days).sum()),
                    "agrees": int(self.agrees[f].isin(days).sum())} for f in TOLERANCES}

    def summary(self, fund: str) -> dict:
        """What the report says about it (H4 and J2). It decides nothing."""
        out = {"units": self.units, "control_closes_by_units": self.units_agree, "sessions": len(self.sessions),
               "rows_not_sessions": self.not_sessions, "files": self.files}
        for f in TOLERANCES:
            n, k = len(self.priced[f]), len(self.agrees[f])
            out[f] = {"valid": self.valid[f], "sessions_with_price": self.found[f],
                      "sessions_pct": percent_down(self.found[f], len(self.sessions)), "control_days": len(self.control[f]),
                      "control_days_with_price": n, "agrees": k, "agrees_pct": percent_down(k, n), "disputes": self._count(f)}
        if fund in WITNESS_GROUPS:
            first, last = (day(d) for d in WITNESS_GROUPS[fund])
            i, j = self.sessions.searchsorted(first), self.sessions.searchsorted(last, side="right")
            out["group"] = {"from": iso(first), "to": iso(last)} | {f: self._count(f, first, last) for f in TOLERANCES}
            out["near_group"] = {"before": self._near(self.sessions[max(i - NEAR_SESSIONS, 0):i]),
                                 "inside": self._near(self.sessions[i:j]),
                                 "after": self._near(self.sessions[j:j + NEAR_SESSIONS])}
        return out


def find_the_fund(thirds: dict, witness_files: dict) -> None:
    """K1: a file below 50 % in its own fund is compared with the control closes of the other six. ``is_of``: the fund whose
    control closes it repeats, with the percentage of H2.2. Without one, nobody knows whose it is and it is not repeated.
    ``thirds``: the ``ThirdWitness`` of each fund, whose ``files`` are filled here."""
    for fund, third in thirds.items():
        for name, x in third.files.items():
            if x["below_half"]:
                rows = witness_files[fund][name]
                x["other_funds"] = {f: other.count_file(rows) for f, other in thirds.items() if f != fund}
                x["is_of"] = [f for f, c in x["other_funds"].items()
                              if 0 < c["control_closes"] and c["agrees"] >= WITNESS_CLOSES * c["control_closes"] - EPS]


# --- A8. events ---------------------------------------------------------------------------------------

def issuer_years(fund: str) -> tuple[int, ...]:
    """The years whose payments are always checked with the issuer (A8, P2 and N1, which includes the 2007 of EEM of K3)."""
    if fund == ROUNDED_FUND:
        return tuple(range(ROUNDED_FUND_YEARS[0], ROUNDED_FUND_YEARS[1] + 1))
    return tuple(range(START.year, END.year + 1)) if fund in EVERY_YEAR_FUNDS else ISSUER_YEARS


def dividends_agree(a: float, b: float, decimals: int | None = None) -> bool:
    """``a`` is the amount of Tiingo: the 0.5 % is taken over it (D2.7). ``decimals``: how many the document of ``b`` gives, only
    for DBC. With fewer than four, ``a`` rounded to them must be equal to ``b``, and the tolerance of A8 is not used (P2)."""
    if decimals is not None and decimals < FULL_DECIMALS:
        # Decimal, because the binary round() sends 0.615 to 0.61: a half goes up, as in the usual rounding
        a, b = (Decimal(str(float(x))).quantize(Decimal(1).scaleb(-decimals), ROUND_HALF_UP) for x in (a, b))
        return a == b
    return abs(a - b) <= max(DIVIDEND_TOL[0], DIVIDEND_TOL[1] * a) + EPS


def same_event(sent: tuple[float, float], resolved: tuple[float, float]) -> bool:
    """The dividend and the split are the same, with the tolerance of A8, which is taken over what the source sent."""
    (d1, s1), (d2, s2) = sent, resolved
    return (d1 > 0) == (d2 > 0) and dividends_agree(d1, d2) and math.isclose(s1, s2, rel_tol=EPS)


def matching_sources(tiingo, yahoo, resolved) -> str:
    """F1: "both", "Tiingo", "Yahoo" or "neither". A source that sent no valid number is None."""
    found = [n for n, e in (("Tiingo", tiingo), ("Yahoo", yahoo)) if e is not None and same_event(e, resolved)]
    return {0: "neither", 1: found[0] if found else "", 2: "both"}[len(found)]


def event_flags(fund: str, main: dict, witness: dict, invalid=()) -> dict:
    """``{date: [reasons]}``: the events that only the issuer can settle (A3 last point and A8)."""
    flags: dict = {when: ["the dividend or split of Tiingo is not a valid number"] for when in invalid}
    for when in sorted(set(main) | set(witness)):
        (d1, s1), (d2, s2) = main.get(when, NOTHING), witness.get(when, NOTHING)
        why = []
        if (d1 > 0) != (d2 > 0):
            why.append(f"dividend only in {'Tiingo' if d1 > 0 else 'Yahoo'}")
        elif not dividends_agree(d1, d2):
            why.append("the amounts of the dividend differ")
        if not math.isclose(s1, s2, rel_tol=EPS):
            why.append(SPLITS_DIFFER)
        if max(d1, d2) > 0 and (s1 != 1.0 or s2 != 1.0):
            why.append("dividend and split on the same day")
        if fund == NO_PAYMENT_FUND and max(d1, d2) > 0:
            why.append("this fund is expected to pay nothing")
        if why:
            flags.setdefault(when, []).extend(why)
    return flags


def payments(events: dict, year: int | None = None) -> dict:
    return {t: d for t, (d, _) in events.items() if d > 0 and (year is None or t.year == year)}


def same_payments(a: dict, b: dict, stated: dict | None = None) -> bool:
    """``stated``: ``{date: decimals}`` of the amounts of ``b`` (P2)."""
    return set(a) == set(b) and all(dividends_agree(a[t], b[t], (stated or {}).get(t)) for t in a)


def units_of_the_day(checked: dict, paid: dict, factor_known: bool) -> tuple[dict, dict | None]:
    """M2 and P1: ``checked`` with the payments of EEM before its split in the units of the day, and what was done (None if no
    year from before the split was checked).

    ``checked``: ``{year: payments of the issuer}``. ``paid``: the payments of Tiingo. All those before the split are tried as they
    come and all multiplied by the factor of the issuer. The way in which more of them agree with Tiingo is used for all, and the
    others are left as differences, in those units (P1). ``used`` is None, and nothing is changed, if both have the same number, or
    if the multiplied ones win and ``factor_known`` is false: the split is not settled yet with the issuer and that factor. Then EEM
    does not pass. The payments after the split are never changed.
    """
    if not any(y <= UNITS_SPLIT_DAY.year for y in checked):
        return checked, None
    before = {d: v for p in checked.values() for d, v in p.items() if d < UNITS_SPLIT_DAY}
    as_they_come, multiplied = (sum(d in paid and dividends_agree(paid[d], v * times) for d, v in before.items())
                                for times in (1.0, UNITS_FACTOR))
    used = None
    if as_they_come > multiplied:
        used = "as they come"
    elif multiplied > as_they_come and factor_known:
        used = f"all multiplied by {UNITS_FACTOR:.0f}"
        checked = {y: {d: v * UNITS_FACTOR if d < UNITS_SPLIT_DAY else v for d, v in p.items()} for y, p in checked.items()}
    return checked, {"used": used, "payments": len(before), "agree_as_they_come": as_they_come, "agree_multiplied": multiplied,
                     "factor_settled": factor_known}


def issuer_differences(sent: dict, checked: dict, events: dict, stated: dict | None = None) -> list[dict]:
    """N1: ``[{"date", "why"}]``, every date on which the issuer differs from Tiingo.

    ``sent``: the payments of Tiingo. ``checked``: ``{year: payments of the issuer}``. ``events``: ``{date: dividend}`` of the
    events that were resolved with the issuer; they count here only in the years without a record. ``stated``: ``{date: decimals}``
    of the amounts of ``checked`` (P2)."""
    said = {d: v for p in checked.values() for d, v in p.items()} | {d: v for d, v in events.items() if d.year not in checked}
    out = []
    for d in sorted({d for d in sent if d.year in checked} | set(said)):
        a, b = sent.get(d, 0.0), said.get(d, 0.0)
        if (a > 0) != (b > 0) or not dividends_agree(a, b, (stated or {}).get(d)):
            out.append({"date": iso(d), "why": "the amounts differ" if a > 0 and b > 0 else
                        "only in Tiingo" if a > 0 else "only in the record of the issuer"})
    return out


def cover_the_year(periods, year: int) -> bool:
    """N4: the fiscal years ``(from, to)`` cover that calendar year, from January 1 to December 31, without a hole."""
    missing = day(f"{year}-01-01")                                      # the first day that nothing covers yet
    for a, b in sorted(periods):
        if a <= missing <= b:
            missing = b + pd.Timedelta(days=1)
    return missing > day(f"{year}-12-31")


def check_totals(totals: dict, paid: dict, final: dict, flagged, year: int) -> str | None:
    """M4 and N4: None if the totals of the issuer check that calendar year, or why they do not.

    ``totals``: ``{(from, to): total}`` of the fiscal years read. ``paid``: the payments of Tiingo. ``final``: the payments that are
    used at the end. ``flagged``: the dates on which Tiingo and Yahoo do not agree, even if they were resolved later."""
    if not any(d.year == year for d in paid):
        return "Tiingo has no payment that year"
    if not cover_the_year(totals, year):
        return "the fiscal years that were read do not cover the whole year (N4)"
    used = [(a, b) for a, b in totals if a.year <= year <= b.year]
    if not all(total_agrees(k, totals[k], p) for k in used for p in (paid, final)):
        return "a total does not agree"
    if any(d.year == year or any(a <= d <= b for a, b in used) for d in flagged):
        return "Tiingo and Yahoo do not agree on a payment"
    return None


def total_agrees(period: tuple, total: float, paid: dict) -> bool:
    """The payments with an ex-date in the fiscal year add up to the total, with the tolerance of A8."""
    return dividends_agree(sum(v for d, v in paid.items() if period[0] <= d <= period[1]), total)


def long_gaps(events: dict, first=None, last=None) -> list[tuple]:
    """Pairs of consecutive payments further apart than 1.5 times the usual gap (the median, calendar days).

    ``first`` and ``last``: the first and the last session. With them, the time before the first payment and after the last
    one is looked at too (D2.6). The usual gap is always the one between payments.
    """
    dates = sorted(payments(events))
    if len(dates) < MIN_PAYMENTS:
        return []
    usual = float(np.median([(b - a).days for a, b in zip(dates, dates[1:])]))
    points = ([] if first is None else [first]) + dates + ([] if last is None else [last])
    return [(a, b) for a, b in zip(points, points[1:]) if (b - a).days > MAX_GAP_RATIO * usual + EPS]


def cause_exists(cause: str, when, *, flags: dict, steps: list, impossible: set, gaps: list, main: dict,
                 checked: dict, stated: dict | None = None) -> bool:
    """D2.2: is there, on that date, the cause that a resolution names? Every argument is as if it were not resolved.

    - "sources differ": the comparison sent the date to the referee (``event_flags``). It includes a dividend and a split
      on the same day and a payment of GLD, which go there even if both sources agree (E3);
    - "step": a step of A3 that nothing else explains falls on it, or its close could not be checked (E2.5);
    - "gap": it lies inside a gap without payments;
    - "issuer year": the record of the issuer for that year differs from Tiingo on that date;
    - "impossible factor": the factor of its event is not a positive number (E2.1).
    """
    if cause == "sources differ":
        return when in flags
    if cause == "step":
        return any(lo < when <= hi or lo == hi == when for lo, hi in steps)
    if cause == "gap":
        return any(lo < when < hi for lo, hi in gaps)
    if cause == IMPOSSIBLE:
        return when in impossible
    a, b = payments(main).get(when), checked.get(when.year, {}).get(when)
    if when.year not in checked or a is None or b is None:
        return when.year in checked and a is not b
    return not dividends_agree(a, b, (stated or {}).get(when))


# --- resolutions --------------------------------------------------------------------------------------

def _number(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def read_resolutions(raw: dict | None) -> dict:
    """Validate the resolutions and index them. Anything incomplete, repeated or unknown is refused."""
    raw = {} if raw is None else raw
    if not isinstance(raw, dict) or set(raw) - set(RESOLUTION_KEYS):
        raise ResolutionError(f"the resolutions must be a dictionary with only these lists: {RESOLUTION_KEYS}")
    # event_why: (by, cause) of each event. fiscal_years: those of each issuer year of GLD (N4). decimals: of a payment of DBC (P2)
    out: dict = {k: {} for k in RESOLUTION_KEYS} | {"event_why": {}, "fiscal_years": {}, "decimals": {}}
    for kind in RESOLUTION_KEYS:
        for n, e in enumerate(raw.get(kind, []), start=1):
            where = f"resolution {kind} number {n}"
            try:
                day(e["decided_on"])
                if not all(isinstance(e[k], str) and e[k].strip() for k in ("by", "reason", "source")):
                    raise ValueError("by, reason and source cannot be empty")
                if e["by"] not in DECIDES[kind]:
                    raise ValueError("this kind of case is not decided by that person or record")
                if kind != "rate" and e["fund"] not in FUNDS:
                    raise ValueError("unknown fund")
                if kind == "days":
                    if e["field"] not in ("open", "close") or e["use"] not in ("tiingo", "yahoo"):
                        raise ValueError("field is open or close, and use is tiingo or yahoo")
                    key, value = (e["fund"], day(e["date"]), e["field"]), e["use"]
                elif kind == "names":
                    if not (isinstance(e["name"], str) and e["name"].strip()):
                        raise ValueError("the name cannot be empty")
                    key, value = (e["fund"], e["name"]), True
                elif kind in ("events", "confirmations"):
                    if not (_number(e["dividend"]) and e["dividend"] >= 0 and _number(e["split"]) and e["split"] > 0):
                        raise ValueError("dividend must be 0 or more and split above 0")
                    if kind == "events" and e["cause"] not in CAUSES:
                        raise ValueError(f"cause must be one of {CAUSES}")
                    if kind == "events" and e["by"] == "owner" and "no record" not in e["reason"].lower():
                        raise ValueError("the owner settles an event only if the reason says that the issuer has no record")
                    key, value = (e["fund"], day(e["date"])), (float(e["dividend"]), float(e["split"]))
                elif kind == "issuer_years":
                    if not isinstance(e["year"], int) or not START.year <= e["year"] <= END.year:
                        raise ValueError("the year is outside the window")
                    value = {}
                    for p in e["payments"]:
                        when = day(p["date"])
                        if when.year != e["year"] or not _number(p["amount"]) or p["amount"] <= 0:
                            raise ValueError("a payment is of another year or not above 0")
                        if "decimals" in p:                             # P2
                            n = p["decimals"]
                            if e["fund"] != ROUNDED_FUND:
                                raise ValueError(f"the decimals of a payment are only for {ROUNDED_FUND}")
                            if type(n) is not int or n < 0 or round(p["amount"], n) != p["amount"]:
                                raise ValueError("decimals must be how many the amount has in its document")
                            out["decimals"][e["fund"], when] = n
                        if when in value and (e["fund"], when) in out["decimals"]:
                            raise ValueError("two payments of one day cannot have decimals")
                        value[when] = value.get(when, 0.0) + float(p["amount"])         # D2.7
                    key = (e["fund"], e["year"])
                    if "fiscal_years" in e:                             # N4
                        periods = [(day(a), day(b)) for a, b in e["fiscal_years"]]
                        if e["fund"] != NO_PAYMENT_FUND:
                            raise ValueError(f"the fiscal years are only for {NO_PAYMENT_FUND}")
                        if not all(a < b and (b - a).days < MAX_FISCAL_YEAR for a, b in periods):
                            raise ValueError("each of the fiscal years must be one year, with its two dates in order")
                        out["fiscal_years"][key] = periods
                elif kind == "issuer_totals":                           # M4
                    a, b = day(e["from"]), day(e["to"])
                    if e["fund"] != TOTALS_FUND:
                        raise ValueError(f"the totals of a fiscal year are allowed only for {TOTALS_FUND}")
                    if not START <= a < b or (b - a).days >= MAX_FISCAL_YEAR:
                        raise ValueError(f"from and to must be one fiscal year, not before {iso(START)}")
                    if not _number(e["total"]) or e["total"] <= 0:
                        raise ValueError("the total must be above 0")
                    if any(a <= y and x <= b for _, x, y in out[kind]):
                        raise ValueError("it shares days with another fiscal year")
                    key, value = (e["fund"], a, b), float(e["total"])
                elif kind == "gaps":
                    key, value = (e["fund"], day(e["from"]), day(e["to"])), True
                else:
                    key, value = day(e["date"]), True
                problem = "it is repeated" if key in out[kind] else None
            except (KeyError, TypeError) as error:
                problem = f"a field is missing or has the wrong type ({type(error).__name__})"
            except ValueError as error:
                problem = str(error)
            if problem:
                raise ResolutionError(f"{where}: {problem}")
            out[kind][key] = value
            if kind == "events":
                out["event_why"][key] = (e["by"], e["cause"])
    late = [d for k in ("days", "events", "confirmations") for _, d, *_ in out[k] if d > END] \
        + [d for d in out["rate"] if d > END] + [d for v in out["issuer_years"].values() for d in v if d > END] \
        + [d for k in ("gaps", "issuer_totals") for *_, d in out[k] if d > END] \
        + [d for v in out["fiscal_years"].values() for _, d in v if d > END]
    if late:
        raise ResolutionError(f"a resolution is dated after {iso(END)}")
    return out


def check_the_two_records(resolutions: dict, record: dict | None) -> None:
    """P4: every year of SPY, EFA, EEM and IEF in the resolutions has the payments of ``issuer-payments.json`` (``record``), date by
    date and as its table shows them. If not, it refuses, with the fund and the year and no amount."""
    funds = (record or {}).get("funds", {})
    for (fund, year), written in sorted(resolutions["issuer_years"].items()):
        if fund not in EVERY_YEAR_FUNDS:
            continue
        if fund not in funds:
            raise ResolutionError(f"{fund} {year} is in the resolutions and its fund is not in the payments of the issuers (P4)")
        table: dict = {}
        for p in funds[fund]["payments"]:
            if (when := day(p["ex_date"])).year == year:
                table[when] = table.get(when, 0.0) + float(p["amount"])         # D2.7
        if set(table) != set(written) or not all(math.isclose(table[d], written[d], rel_tol=EPS) for d in table):
            raise ResolutionError(f"{fund} {year}: the resolutions and the payments of the issuers do not say the same (P4)")


# --- one fund -----------------------------------------------------------------------------------------

def name_matches(fund: str, name: str) -> bool:
    """C1: the name has every expected word."""
    return all(w in str(name).upper() for w in NAME_WORDS[fund])


def volume_ok(row: dict) -> bool:
    """C6."""
    return math.isfinite(row["volume"]) and row["volume"] > 0


def events_table(events: dict, decided_by: dict) -> pd.DataFrame:
    """The events used, and those that were resolved to nothing, with who resolved each one ("" = not in dispute)."""
    days = sorted(set(events) | set(decided_by))
    return pd.DataFrame({"dividend": [events.get(d, NOTHING)[0] for d in days],
                         "split": [events.get(d, NOTHING)[1] for d in days],
                         "resolved_by": [decided_by.get(d, "") for d in days]},
                        index=pd.DatetimeIndex(days, name="date", tz="UTC"))


def audit_fund(fund: str, tiingo: pd.DataFrame, yahoo: pd.DataFrame, yahoo_events: dict, *, ticker: str, name: str,
               adjusted: pd.Series, resolutions: dict, sessions: pd.DatetimeIndex | None = None,
               other_events: dict | None = None,
               witness: pd.DataFrame | None = None,
               witness_files: dict | None = None,
               thirds: dict | None = None) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    """Checks A5 to A8 of one fund. Returns ``(result, prices, events)``.

    ``yahoo`` and ``yahoo_events`` come as Yahoo sends them, in the units of today. ``adjusted``: output of
    ``scaled_adjusted_close``. ``other_events``: ``{kind: [dates]}``, only reported (D1.5). ``resolutions``: output of
    ``read_resolutions``. ``prices`` has the audited raw ``open`` and ``close``, their source, ``open_trades`` (only those
    opens were resolved, so only they may be used to trade, D3.1) and the ``factor`` of A3 (NaN if it cannot be computed);
    ``events`` is ``events_table``. ``witness``: the rows of the third witness as they came, or None (addendum 5);
    ``witness_files``: ``{name: rows}`` of each of its files; ``thirds``: a dictionary where the ``ThirdWitness`` of the fund
    is left, for ``find_the_fund``.
    Neither of them ever goes into a report.
    """
    for table in (tiingo, yahoo):
        assert_no_holdout(table, require_dev=True)
    if witness is not None:
        assert_no_holdout(witness, require_dev=True)
        by_hand = sorted(k[1:] for k in resolutions["days"] if k[0] == fund)
        if by_hand:                                                     # J3
            raise ResolutionError(f"{fund}: there is a decision for {iso(by_hand[0][0])} ({by_hand[0][1]}). With a third witness "
                                  "no price is chosen by hand: what it does not settle stops M1 (J3)")
    failures: list[str] = []
    doubtful: list[dict] = []
    sessions = expected_sessions() if sessions is None else sessions
    if MISSING in (str(ticker), str(name)):                             # F4, R6
        if str(ticker) != MISSING and str(ticker).upper() != fund:
            failures.append("C1: the ticker is not the one of the fund")
        elif (fund, str(name)) not in resolutions["names"]:
            doubtful.append({"date": "-", "what": "name", "why": "C1: Tiingo sent no ticker or no name"})
    elif str(ticker).upper() != fund:
        failures.append("C1: the ticker is not the one of the fund")
    elif not name_matches(fund, name) and (fund, str(name)) not in resolutions["names"]:
        doubtful.append({"date": "-", "what": "name", "why": "C1: the name lacks the expected words"})
    decided = {d: v for (f, d), v in resolutions["events"].items() if f == fund}
    decided_why = {d: why for (f, d), why in resolutions["event_why"].items() if f == fund}
    decided_by = {d: by for d, (by, _) in decided_why.items()}

    if len(tiingo) == 0:
        return {"fund": fund, "passes": False, "failures": failures + ["C2: Tiingo has no rows"], "doubtful": doubtful}, \
            pd.DataFrame(columns=["open", "close", "open_source", "close_source", "open_trades", "factor"]), \
            events_table({}, {})
    first = tiingo.index.min()
    if fund == LATE_START_FUND:                                         # A4: it counts from its first row
        sessions = sessions[sessions >= first]
        if first > LATEST_START:
            failures.append(f"A4: the first row is later than {iso(LATEST_START)}")

    # C2, C3, C5 in both sources
    main, wit = check_rows(tiingo, sessions), check_rows(yahoo, sessions)
    if main["repeated"]:
        failures.append("C2: repeated days")
    if main["closed"]:
        failures.append("C2: rows on days when the exchange was closed")
    wit["rows"] = wit["rows"][~wit["rows"].index.isin(wit["repeated"])]  # two versions of one day: no witness
    t = main["rows"]

    # Yahoo back to the units of each day (A7): its own splits, except on the dates that were resolved (B2)
    undone = {**yahoo_events, **decided}
    y = wit["rows"][PRICES + ["volume"]].astype(float)
    y[PRICES] = y[PRICES].mul(split_units(y.index, undone), axis=0)
    later = late_split(t["close"], y["close"])
    y[PRICES] = y[PRICES] * later
    y_events = {}
    for when, (d, s) in yahoo_events.items():
        y_events[when] = (d * float(split_units(pd.DatetimeIndex([when]), undone)[0]) * later, s)

    third = None if witness is None else \
        ThirdWitness(witness, t, y, lambda index: split_units(index, undone) * later, sessions, witness_files)
    if third is not None and thirds is not None:
        thirds[fund] = third

    # A6: missing days
    missing = sessions.difference(t.index)
    replaced = missing[missing.isin(y.index)]
    nowhere = missing.difference(replaced)
    position = sessions.get_indexer(replaced)
    if len(nowhere):
        failures.append("A6: days missing in both sources")
    if len(replaced) > MAX_REPLACED:
        failures.append(f"A6: more than {MAX_REPLACED} days taken from Yahoo")
    if (np.diff(position) == 1).any():
        failures.append("A6: two sessions in a row taken from Yahoo")

    # A7 with C4 and C6: every price that needs a decision
    firsts, lasts = month_edges(sessions)
    months = firsts.strftime("%Y-%m")
    trading_opens = firsts[(months >= FIRST_GRADED_MONTH) & (months <= LAST_GRADED_MONTH)]
    is_trading_open, is_last, is_first = (set(x) for x in (trading_opens, lasts, firsts))
    prices = pd.DataFrame(index=sessions, columns=["open", "close"], dtype=float)
    prices.loc[t.index, ["open", "close"]] = t[["open", "close"]].astype(float)
    prices.loc[replaced, ["open", "close"]] = y.loc[replaced, ["open", "close"]]
    source = pd.DataFrame("tiingo", index=sessions, columns=["open", "close"])
    source.loc[replaced] = "yahoo"

    disagreements, range_or_volume = [], []
    count = {"close": 0, "open": 0, "open_other_days": 0, "no_witness": 0}
    by_witness = {"close": 0, "open": 0}                                # H3: settled, so they do not count in the limits
    moved_closes = {d: "taken from Yahoo" for d in replaced}            # E2.4: the only closes that explain a step of A3
    settled_closes = {d: "taken from Yahoo" for d in replaced}          # F3: every close resolved or replaced
    used = set()
    y_rows = {d: r for d, r in zip(y.index, y.to_dict("records"))}

    def ask_owner(when, field, why, options):
        """An owner's decision if there is one; if not, the case stays doubtful."""
        use = resolutions["days"].get((fund, when, field))
        if use in options:
            used.add((fund, when, field))
            return use
        doubtful.append({"date": iso(when), "what": field,
                         "why": why + ("" if third is None else ". The third witness does not settle it: M1 stops (H5, J3)")})
        return None

    def take_yahoo(when, field, row):
        prices.loc[when, field], source.loc[when, field] = row[field], "yahoo"

    def failed(range_ok, has_volume):
        return "+".join(([] if range_ok else ["C4"]) + ([] if has_volume else ["C6"]))

    # Days with nothing to decide are skipped at once: a witness that agrees in both prices, both in range, with volume.
    same_day = y.reindex(t.index)
    quiet = agree(t["close"], same_day["close"], CLOSE_TOL) & agree(t["open"], same_day["open"], OPEN_TOL) \
        & in_range(t["close"], t["low"], t["high"]) & in_range(t["open"], t["low"], t["high"]) \
        & np.isfinite(t["volume"]) & (t["volume"] > 0)
    for when, a in zip(t.index[~quiet], t[~quiet].to_dict("records")):
        b = y_rows.get(when)
        has_volume = volume_ok(a)                                       # C6
        if b is None:
            count["no_witness"] += 1
        for field, tol in (("close", CLOSE_TOL), ("open", OPEN_TOL)):
            range_ok = in_range(a[field], a["low"], a["high"])          # C4
            same = b is not None and agree(a[field], b[field], tol)
            graded = field == "close" or when in is_trading_open
            side = third.side(when, field, a[field], b and b[field]) if third and graded and not same else None
            chosen = SETTLES.get(side) if side and third.valid[field] else None                 # H2.4 and H3
            if chosen:
                by_witness[field] += 1
            elif not same:
                count[field if graded else "open_other_days"] += 1
            if (same or not graded) and range_ok and has_volume:
                continue
            if not graded:
                how = INFORMATION                                       # it does not trade: listed, never resolved (B2)
            elif b is None and range_ok and has_volume:
                how = "no witness"                                      # it counts in the limit and Tiingo stays
            else:
                how = settle(a, b, field)
            without = how
            if chosen:
                how = f"witness: {side}"
            if how == "doubtful":
                use = ask_owner(when, field, "A7, step 3", ("tiingo", "yahoo") if b else ("tiingo",))
                how = f"owner: {use}" if use else how
            if field == "close" and b is not None and not same and how != "doubtful":
                moved_closes[when] = how
            if field == "close" and how not in ("doubtful", "no witness"):
                settled_closes[when] = how
            if how in ("yahoo", "owner: yahoo") or chosen == "yahoo":
                take_yahoo(when, field, b)
            entry = {"date": iso(when), "what": field, "resolution": how,
                     "key_day": when in (is_last if field == "close" else is_first),
                     "diff_pct": shown_difference(a[field], b and b[field])}
            if side:
                entry |= {"witness": side, "without_witness": without}
            if not (range_ok and has_volume):
                range_or_volume.append(entry | {"check": failed(range_ok, has_volume)})
            if not same and graded:
                disagreements.append(entry)

    # A first open before March 2007 is a key day that nobody trades: listed, never resolved.
    for when in firsts.difference(trading_opens):
        if when in t.index and (when not in y_rows or not agree(t.at[when, "open"], y_rows[when]["open"], OPEN_TOL)):
            b = y_rows.get(when)
            m = t.at[when, "open"]
            entry = {"date": iso(when), "what": "open", "resolution": INFORMATION, "key_day": True,
                     "diff_pct": shown_difference(m, b and b["open"])}
            if third:                                                   # H4: listed with the key days, and it settles nothing
                entry |= {"witness": third.side(when, "open", m, b and b["open"], note=False), "without_witness": INFORMATION}
            disagreements.append(entry)
    for when in replaced:                                               # a row of Yahoo that fails its own C4 or C6
        b = y_rows[when]
        has_volume = volume_ok(b)
        for field in ("close", "open"):
            range_ok = in_range(b[field], b["low"], b["high"])
            if range_ok and has_volume:
                continue
            if field == "open" and when not in is_trading_open:
                how = INFORMATION
            else:
                use = ask_owner(when, field, "the row taken from Yahoo fails C4 or C6", ("yahoo",))
                how = f"owner: {use}" if use else "doubtful"
                if field == "close" and not use:
                    del moved_closes[when]
            range_or_volume.append({"date": iso(when), "what": field, "resolution": how, "diff_pct": None,
                                    "key_day": when in (is_last if field == "close" else is_first),
                                    "check": failed(range_ok, has_volume)})
    if count["close"] > MAX_CLOSE_DISAGREE * len(sessions) + EPS:
        failures.append("A7: too many disagreements in the close")
    if count["open"] > MAX_OPEN_DISAGREE * len(trading_opens) + EPS:
        failures.append("A7: too many disagreements in the first open of the month")

    # A8: dividends and splits
    t_events, invalid = table_events(tiingo[~tiingo.index.duplicated()])
    flags = event_flags(fund, t_events, y_events, invalid)
    events = {d: v for d, v in {**t_events, **decided}.items() if v != NOTHING}
    for when, why in flags.items():
        if when not in decided:
            doubtful.append({"date": iso(when), "what": "event", "why": "; ".join(why)})
    ends = (sessions[0], sessions[-1])
    gaps_now = long_gaps(events, *ends)
    for a, b in gaps_now:                                               # D2.6: also at both ends of the history
        if (fund, a, b) not in resolutions["gaps"]:
            doubtful.append({"date": iso(b), "what": "event", "why": f"long gap without payments since {iso(a)}"})
    known = set(payments(events)) | {d for (f, _), p in resolutions["issuer_years"].items() if f == fund for d in p}
    for f, a, b in resolutions["gaps"]:                                 # E2.6
        if f == fund and any(a < d < b for d in known):
            raise ResolutionError(f"{fund}: the gap from {iso(a)} to {iso(b)} is confirmed as empty and has a payment inside")
        if f == fund and (a, b) not in gaps_now:                        # F4, R5
            raise ResolutionError(f"{fund}: the gap from {iso(a)} to {iso(b)} is confirmed as empty and is not in doubt")

    # A8 and N1: the record of the issuer for the years of the fund, or for every year after one difference in anything read
    always = issuer_years(fund)
    checked = {yr: p for (f, yr), p in resolutions["issuer_years"].items() if f == fund}
    units = None
    if fund == UNITS_FUND:                                              # M2
        factor_known = decided.get(UNITS_SPLIT_DAY, NOTHING)[1] == UNITS_FACTOR and decided_by[UNITS_SPLIT_DAY] == "issuer"
        checked, units = units_of_the_day(checked, payments(t_events), factor_known)
        if units and not units["used"]:                                 # P1
            doubtful.append({"date": iso(UNITS_SPLIT_DAY), "what": "issuer", "why":
                             "the units of the payments of the issuer before the split are not known (P1): " + (
                                 "more of them agree multiplied by the factor, and the split is not settled with the issuer"
                                 if units["agree_multiplied"] > units["agree_as_they_come"] else
                                 "the same number of them agree with Tiingo as they come and multiplied by the factor")})
    stated = {d: n for (f, d), n in resolutions["decimals"].items() if f == fund and n < FULL_DECIMALS}                      # P2
    totals = {(a, b): v for (f, a, b), v in resolutions["issuer_totals"].items() if f == fund}
    by_totals = []                                                      # M4: years checked only by their total
    agrees = {k: all(total_agrees(k, v, payments(e)) for e in (t_events, events)) for k, v in totals.items()}               # N4
    differences = issuer_differences(payments(t_events), checked,
                                     {d: v[0] for d, v in decided.items() if decided_by[d] == "issuer"}, stated)
    wrong = bool(differences) or not all(agrees.values())
    not_covered = [yr for yr in checked if fund == NO_PAYMENT_FUND
                   and not cover_the_year(resolutions["fiscal_years"].get((fund, yr), []), yr)]                            # N4
    checked = {yr: p for yr, p in checked.items() if yr not in not_covered}
    few = fund != NO_PAYMENT_FUND and len(payments(events)) < MIN_PAYMENTS                  # E2.6
    needed = range(sessions[0].year, sessions[-1].year + 1) if wrong or few else always
    for yr in needed:
        if yr not in checked:
            why = check_totals(totals, payments(t_events), payments(events), flags, yr) if totals else ""
            if why is None:
                by_totals.append(yr)
            else:
                doubtful.append({"date": str(yr), "what": "issuer",
                                 "why": NOT_CHECKED + (f". By the totals of the issuer (M4): {why}" if why else "") + (
                                     ". The fiscal years that were read do not cover the whole year (N4)" if yr in not_covered else "")})
    for a, b in sorted(totals):                                         # M4: only the record of each payment settles it
        if not agrees[a, b] and not set(range(a.year, b.year + 1)) <= set(checked):
            doubtful.append({"date": iso(b), "what": "issuer", "why": f"the payments from {iso(a)} to {iso(b)} do not add up to the "
                             "total of the issuer: its record of each payment is needed (M4)"})
    of_tiingo = {d: n for d, n in stated.items() if d not in decided}   # P2 rounds a payment of Tiingo, never a resolved one
    for yr in sorted(checked):
        if not same_payments(payments(events, yr), checked[yr], of_tiingo):
            doubtful.append({"date": str(yr), "what": "issuer", "why": "payments differ from the record of the issuer"})

    # A3 (E2.1): the check, with the closes and events as they stand after the resolutions
    def a3(events_now, close=prices["close"]):
        return Track(close, adjusted, events_now, t.index)

    def pairs(track):
        return track.steps() + [(d, d) for d in track.unchecked]

    track, original = a3(events), a3(t_events)                          # original: with the events of Tiingo
    for when in sorted(track.impossible):
        doubtful.append({"date": iso(when), "what": "event", "why": IMPOSSIBLE})

    # D2.2, D2.5, E2.2 and F1: each resolved event has a cause, and it matches a source and its step disappears, or the owner
    # confirms it
    raw_impossible = a3(t_events, t["close"]).impossible
    confirmations = {d: v for (f, d), v in resolutions["confirmations"].items() if f == fund}
    resolved, confirmed, leaves_step, waits = [], set(), set(), set()
    sent_rows = tiingo[~tiingo.index.duplicated()].sort_index()
    for when, (by, cause) in sorted(decided_why.items()):
        without = {**t_events, **decided, when: t_events.get(when, NOTHING)}               # as if it were not resolved
        before = a3(without)
        closes = explain_with_closes(before, moved_closes, sessions)
        if not cause_exists(cause, when, flags=flags, steps=[p for p in pairs(before) if not closes(*p)],
                            impossible=before.impossible | raw_impossible, main=t_events, checked=checked, stated=stated,
                            gaps=long_gaps(t_events, *ends) + long_gaps(without, *ends)):
            raise ResolutionError(f"{fund}: the event of {iso(when)} names the cause '{cause}', which does not exist that day")
        sent = None if when in invalid else t_events.get(when, NOTHING)
        seen = y_events.get(when, NOTHING)
        agreed = sent is not None and same_event(sent, seen)
        step, matches = step_left(track, when, moved_closes), matching_sources(sent, seen, decided[when])
        why = ([] if step == "none" else [f"step with the resolved event: {step}"]) \
            + (["the resolved event matches neither source (F1)"] if matches == "neither" else [])
        # H6: said before the confirmation. The same condition with which confirmed_changes cannot measure it (F2.2)
        unmeasured = step != "none" and when not in track.impossible \
            and sent_factors(sent_rows, when, float(prices["close"].get(when, np.nan))) is None
        if unmeasured:
            why.append("the size of the step cannot be measured, because the factor of Tiingo is impossible (H6)")
        if why:
            waits.add(when)
            if confirmations.get(when) == decided[when]:
                confirmed.add(when)
                if step != "none":
                    leaves_step.add(when)
            elif when not in confirmations:
                doubtful.append({"date": iso(when), "what": "event",
                                 "why": f"{'; '.join(why)}. The owner has not confirmed it"})
        resolved.append({"date": iso(when), "by": by, "cause": cause, "step": step, "matches": matches,
                         "confirmed": when in confirmed, "tiingo_factor_impossible": unmeasured,
                         "changes_agreed_event": agreed and decided[when] != sent})
    for when, value in sorted(confirmations.items()):                   # F4, R5
        problem = "is not of a resolved event" if when not in decided else \
            "has other numbers than the resolved event" if value != decided[when] else \
            "is not needed" if when not in waits else None
        if problem:
            raise ResolutionError(f"{fund}: the confirmation of {iso(when)} {problem}")

    # F2: a confirmation covers only the change of its own event. What is left is judged as any other step
    changes, sent_impossible = confirmed_changes(track, sent_rows, leaves_step, moved_closes, prices["close"],
                                                 set(events) | set(t_events) | set(invalid), sessions)
    covered = track.without(changes)
    for when in sorted(leaves_step):
        if not sent_impossible.get(when, True):
            why = "the confirmation does not cover the step: the factor of Tiingo is impossible and another event is beside it (F2)"
        elif step_left(covered, when, moved_closes) == "REMAINS":
            why = "the confirmation does not cover the whole step: there is another event to resolve (F2)"
        else:
            continue
        doubtful.append({"date": iso(when), "what": "event", "why": why})

    # Every step, and what explains it: a resolved event that made it disappear, a confirmed one, or closes (E2.4)
    now, left, closes = set(pairs(track)), set(pairs(covered)), explain_with_closes(covered, moved_closes, sessions)
    steps, explained, unexplained = sorted(set(original.steps()) | set(track.steps())), [], []
    for lo, hi in sorted(now | set(pairs(original))):
        why, by_close = [], closes(lo, hi)
        for d in sorted(decided):
            by_owner = d in changes and (lo, hi) in now and ((lo, hi) not in left or bool(by_close))
            if (lo < d <= hi or lo == hi == d) and ((lo, hi) not in now or by_owner or lo == hi):
                why.append(f"event of {iso(d)}, "
                           + ("resolved with the issuer" if decided_by[d] == "issuer" else "SETTLED BY THE OWNER")
                           + (", STEP CONFIRMED BY THE OWNER" if by_owner else ""))
        why += by_close
        if why:
            explained.append({"from": iso(lo), "to": iso(hi), "by": "; ".join(why)})
        else:
            unexplained.append(iso(hi))
            doubtful.append({"date": iso(hi), "what": "event", "why": "step against the adjusted close of Tiingo (A3)"})

    # F3: closes resolved or replaced within one session of an ex-date of either source or of a resolved event
    ex_dates = [d for d in sorted(set(events) | set(t_events) | set(y_events)) if d in sessions]
    beside = {}
    for ex, p in zip(ex_dates, sessions.get_indexer(ex_dates)):
        for q in range(max(p - 1, 0), min(p + 2, len(sessions))):
            if sessions[q] in settled_closes:
                beside.setdefault(sessions[q], []).append(iso(ex))

    extra = [k for k in resolutions["days"] if k[0] == fund and k not in used]
    if extra:
        raise ResolutionError(f"{fund}: there is a decision for {iso(extra[0][1])} ({extra[0][2]}), which is not doubtful")

    # A3: the factor, with the events as they were resolved
    prices["open_source"], prices["close_source"] = source["open"], source["close"]
    prices["open_trades"], prices["factor"] = prices.index.isin(trading_opens), np.nan
    if prices["close"].notna().all() and not track.impossible:         # an impossible event is doubtful, not a failure (E2.1)
        try:
            prices["factor"] = adjustment_factors(prices["close"], events)
        except ValueError:
            failures.append("A3: an event is not on a session, or its factor is not a positive number")

    dates = lambda xs: [iso(d) for d in xs]                             # noqa: E731
    result = {
        "fund": fund, "passes": not failures and not doubtful, "failures": failures, "doubtful": doubtful,
        "name_in_tiingo": str(name), "first_row": iso(first), "last_row": iso(tiingo.index.max()),
        "sessions_expected": len(sessions), "rows_tiingo": len(tiingo), "rows_yahoo": len(yahoo),
        "repeated_days": dates(main["repeated"]), "rows_on_closed_days": dates(main["closed"]),
        "bad_rows_c3": dates(main["bad"]), "copied_rows_c5": dates(main["copied"]),
        "yahoo_ignored_rows": {"repeated": dates(wit["repeated"]), "closed_days": dates(wit["closed"]),
                               "c3": dates(wit["bad"]), "c5": dates(wit["copied"])},
        "replaced_days": dates(replaced), "missing_in_both": dates(nowhere),
        "close_disagreements": count["close"], "close_limit": math.floor(MAX_CLOSE_DISAGREE * len(sessions) + EPS),
        "open_disagreements": count["open"], "open_limit": math.floor(MAX_OPEN_DISAGREE * len(trading_opens) + EPS),
        "months_with_trade": len(trading_opens), "open_disagreements_other_days": count["open_other_days"],
        "days_without_witness": count["no_witness"],
        "disagreements": sorted(disagreements, key=lambda e: (e["date"], e["what"])),
        "range_or_volume": range_or_volume,
        "later_split_undone": later != 1.0,
        "payments_used": len(payments(events)), "splits_used": sum(s != 1.0 for _, s in events.values()),
        "events_resolved": resolved,
        "closes_beside_ex_dates": [{"date": iso(d), "resolution": settled_closes[d], "ex_dates": x} for d, x in sorted(beside.items())],
        "issuer_years_checked": sorted(checked), "issuer_differences": differences,
        "yahoo_other_events": {k: list(v) for k, v in sorted((other_events or {}).items())},
        "days_without_high_low_or_volume": {"tiingo": int((~valid_range_and_volume(t)).sum()),
                                            "yahoo": int((~valid_range_and_volume(wit["rows"])).sum())},
        "adjusted_close_days_compared": len(track.days), "adjusted_close_steps": len(steps),
        "adjusted_close_steps_unexplained": unexplained, "adjusted_close_steps_explained": explained,
    }
    if units:
        result["issuer_units"] = units
    if stated:
        result["issuer_rounded"] = dates(sorted(stated))
    if totals:
        result["issuer_totals"] = {
            "years_checked": by_totals,
            "periods": [{"from": iso(a), "to": iso(b), "agrees": agrees[a, b]} for a, b in sorted(totals)]}
    if third:
        result["witness"] = third.summary(fund) | {
            "settled": by_witness, "without_witness": {f: count[f] + by_witness[f] for f in by_witness},
            "prices_of_yahoo": {"close": int((source["close"] == "yahoo").sum()),
                                "open": int((source.loc[trading_opens, "open"] == "yahoo").sum())}}
    return result, prices, events_table(events, decided_by)


# --- A9. rate -----------------------------------------------------------------------------------------

def audit_rate(rate: pd.Series, sessions: pd.DatetimeIndex, resolutions: dict) -> dict:
    """The series DGS3MO: age of the last value on each session, and values outside the limits."""
    assert_no_holdout(rate, require_dev=True)
    if not (rate.index.is_unique and rate.index.is_monotonic_increasing):
        raise ValueError("the rate must be sorted and have one row per day")
    v = rate.dropna()
    pos = v.index.searchsorted(sessions, side="right") - 1              # last value dated on or before the session
    old = [d for d, p in zip(sessions, pos) if p < 0 or (d - v.index[p]).days > RATE_MAX_AGE_DAYS]
    outside = v.index[~((v >= RATE_RANGE[0]) & (v <= RATE_RANGE[1]))]
    pending = [d for d in outside if d not in resolutions["rate"]]
    return {"passes": not old and not pending, "rows": len(rate), "empty_days": int(rate.isna().sum()),
            "first_row": iso(rate.index[0]) if len(rate) else None, "last_row": iso(rate.index[-1]) if len(rate) else None,
            "sessions_with_old_value": [iso(d) for d in old], "outside_limits": [iso(d) for d in outside],
            "outside_limits_not_checked": [iso(d) for d in pending]}


# --- A10. result --------------------------------------------------------------------------------------

def audit_all(funds: dict, rate: pd.Series, raw_resolutions: dict | None = None,
              witnesses: dict | None = None, witness_files: dict | None = None) -> tuple[dict, dict]:
    """``(report, final)`` of the seven funds. ``funds[ticker]`` has the keyword arguments of ``audit_fund``
    ``tiingo, yahoo, yahoo_events, ticker, name, adjusted, other_events``. ``final[ticker]`` is ``{"prices", "events"}``:
    what is saved, only if the whole M1 passes and by another order (E2.3), and never shown. ``witnesses[ticker]``: the rows
    of the third witness, for the seven funds; None if there is no witness (addendum 5). ``witness_files[ticker]``: the same
    rows file by file, ``{name: rows}`` (J2.2 and K1)."""
    if set(funds) != set(FUNDS) or witnesses is not None and set(witnesses) != set(FUNDS):
        raise ValueError(f"the audit needs exactly these funds: {FUNDS}")
    res = read_resolutions(raw_resolutions)
    sessions = expected_sessions()
    results, final, thirds = {}, {}, {}
    for fund in FUNDS:
        results[fund], prices, events = audit_fund(fund, resolutions=res, sessions=sessions,
                                                    witness=witnesses[fund] if witnesses else None,
                                                    witness_files=(witness_files or {}).get(fund), thirds=thirds,
                                                    **funds[fund])
        final[fund] = {"prices": prices, "events": events}
    find_the_fund(thirds, witness_files or {})                          # K1: it needs the seven funds
    conflicts = calendar_conflicts({(f, s): funds[f][s] for f in FUNDS for s in ("tiingo", "yahoo")}, sessions)
    has = {f: set(x["prices"].index[x["prices"]["close"].notna()]) for f, x in final.items()}
    month_ok = all(LATEST_START in has[f] for f in FUNDS) and DAY_WITHOUT_LATE_FUND not in has[LATE_START_FUND]
    rate_result = audit_rate(rate, sessions, res)
    stops = [f"{f} does not pass" for f in FUNDS if not results[f]["passes"]]
    if any(conflicts.values()):
        stops.append("A4: all the funds in both sources disagree with the calendar on some day")
    if not month_ok:
        stops.append("A4: the first graded month is not March 2007")
    if not rate_result["passes"]:
        stops.append("A9: the rate does not meet its checks")
    report = {"passes": not stops, "stops": stops, "addenda": ADDENDA, "sessions_expected": len(sessions),
              "first_graded_month": FIRST_GRADED_MONTH if month_ok else None, "calendar_conflicts": conflicts,
              "rate": rate_result, "funds": results}
    if witnesses:
        report["third_witness"] = True
    return report, final


def _ascii(text) -> str:
    return str(text).encode("ascii", "replace").decode("ascii").replace("|", "/")


def to_read_first(funds: dict) -> list[str]:
    """The cases that the owner must read, by kind and fund. The impossible factors of Tiingo go first (F2.2)."""
    def events_where(title, chosen, text):
        return [f"- {title}: {f} {e['date']}{text(e)}" for f, r in funds.items() for e in r.get("events_resolved", []) if chosen(e)]
    state = lambda e: ", confirmed by the owner" if e["confirmed"] else ", NOT CONFIRMED"               # noqa: E731
    out = events_where("CONFIRMED STEP THAT CANNOT BE MEASURED, because the factor with the values of Tiingo is impossible (F2)",
                       lambda e: e["tiingo_factor_impossible"] and e["confirmed"], lambda e: "")
    out += events_where("STEP THAT CANNOT BE MEASURED, because the factor with the values of Tiingo is impossible (H6)",
                        lambda e: e["tiingo_factor_impossible"] and not e["confirmed"], state)
    out += events_where("Resolved event that matches neither source (F1)", lambda e: e["matches"] == "neither", state)
    out += events_where("Event confirmed by the owner (E2.2, F1, F2)", lambda e: e["confirmed"],
                        lambda e: f", step with the resolved amount: {e['step']}, matches: {e['matches']}")
    out += events_where("Event decided by the owner, without a record of the issuer (D2.1)", lambda e: e["by"] == "owner",
                        lambda e: f", matches: {e['matches']}")
    out += [f"- Close resolved or replaced within one session of an ex-date (F3): {f} {c['date']}, {c['resolution']}, "
            f"ex-date {', '.join(c['ex_dates'])}" for f, r in funds.items() for c in r.get("closes_beside_ex_dates", [])]
    return ["## To read first", ""] + (out or ["- none"]) + [""]


def final_and_pending(report: dict) -> list[str]:
    """What this audit already decides, the limits and the prices, apart from what waits for a record (L1)."""
    funds, third = report["funds"], report.get("third_witness", False)
    doubts = lambda r, *kinds: [d for d in r["doubtful"] if d["what"] in kinds]                         # noqa: E731
    waits_split = [f for f, r in funds.items() if any(SPLITS_DIFFER in d["why"] for d in doubts(r, "event"))]
    out = ["## What is final and what is pending", "",
           "**Final: the limits and the prices.** " + (
               "The third witness was used, and no fourth source is looked for (H5)." if third else
               "NOT YET: the third witness was not used, so nothing of this part is final."), ""]
    for f, r in funds.items():
        prices = doubts(r, "close", "open")
        out.append(f"- {f}: " + ("; ".join(r["failures"]) or "within the limits") + f". Doubtful prices: {len(prices)}"
                   + (". NOT FINAL: its split is pending, and it is judged again when the issuer settles it (addendum 8, L1)"
                      if f in waits_split else ""))
    eem = funds[UNITS_FUND]
    if third and UNITS_FUND not in waits_split and any(e["date"] == iso(UNITS_SPLIT_DAY) for e in eem.get("events_resolved", [])):
        was = SECOND_AUDIT_EEM                                          # L1.4: both counts stay in sight
        out += ["", f"{UNITS_FUND} is judged by this count, with its split settled (L1). Before it was settled, in the second audit "
                f"(commit `{SECOND_AUDIT}`): " + "; ".join(
                    f"{name} in dispute {was[p][0]} without the witness and {was[p][1]} left, now "
                    f"{eem['witness']['without_witness'][p]} and {eem[f'{p}_disagreements']}"
                    for p, name in (("close", "closes"), ("open", "first opens"))) + "."]
    n = sum(len(doubts(r, "event", "issuer")) for r in funds.values())
    out += ["", f"**Pending: the records of the issuers.** Cases: {n}.", ""]
    out += [f"- {f}: {len(cases)} ({', '.join(d['date'] for d in cases)})" for f, r in funds.items()
            if (cases := doubts(r, "event", "issuer"))]
    names = [f for f, r in funds.items() if doubts(r, "name")]
    out += [f"- The owner has not settled the name of: {', '.join(names)}"] if names else []
    by_totals = {f: r["issuer_totals"]["years_checked"] for f, r in funds.items() if r.get("issuer_totals", {}).get("years_checked")}
    for f, years in by_totals.items():
        out += ["", f"**{f}: {', '.join(map(str, years))} checked only by the totals of its fiscal years (M4).** {WEAKER} {WEAKER_TOTALS}"]
    if eem.get("issuer_units", {}).get("used"):                         # N5 and P1: whenever the units were chosen
        out += ["", f"**{UNITS_FUND}: units of the payments of the issuer (M2).** {WEAKER_UNITS}"]
    for f, r in funds.items():
        if r.get("issuer_rounded"):
            out += ["", f"**{f}: rounded amounts of {', '.join(r['issuer_rounded'])} (P2).** {WEAKER_ROUNDED}"]
    return out + [""]


def issuer_section(r: dict) -> list[str]:
    """How the records of the issuer were used in one fund (N1, M2, M4, P1 and P2). No amount."""
    out = []
    if "issuer_differences" in r:                                       # a result of before addendum 10 does not have it
        found = [f"{d['date']} ({d['why']})" for d in r["issuer_differences"]]
        found += ["a total of a fiscal year does not agree"] * any(not p["agrees"] for p in r.get("issuer_totals", {}).get("periods", []))
        read = r["issuer_years_checked"] or r.get("issuer_totals")
        out.append("- Differences between Tiingo and the issuer (N1): "
                   + (", ".join(found) or ("none" if read else "NOT COMPARED, there is no record of the issuer")))
    if u := r.get("issuer_units"):
        out.append(f"- Payments of the issuer before the split of {iso(UNITS_SPLIT_DAY)} (M2 and P1): {u['payments']}. They agree with "
                   f"Tiingo: {u['agree_as_they_come']} as they come and {u['agree_multiplied']} multiplied by {UNITS_FACTOR:.0f}. "
                   + (f"Taken {u['used']}. {WEAKER_UNITS}" if u["used"] else f"THE UNITS ARE NOT KNOWN, and {UNITS_FUND} does not pass"))
    if r.get("issuer_rounded"):
        out.append(f"- Rounded amounts of the issuer (P2): {', '.join(r['issuer_rounded'])}. {WEAKER_ROUNDED}")
    if t := r.get("issuer_totals"):
        out.append("- Fiscal years of the issuer (M4): " + ", ".join(
            f"{p['from']} to {p['to']} {'agrees' if p['agrees'] else 'DOES NOT AGREE'}" for p in t["periods"]))
        out.append(f"- Years checked only by those totals: {', '.join(map(str, t['years_checked'])) or 'none'}. {WEAKER} {WEAKER_TOTALS}")
    return out


def witness_overview(report: dict) -> list[str]:
    """The result with and without the third witness, fund by fund (H0, H3 and H4)."""
    out = ["## The third witness", "",
           "**Addendum 5 is less strict than the rules the funds failed, and it was decided knowing that they failed.** The "
           f"first audit (commit `{FIRST_AUDIT}`) stopped M1: EEM, VNQ and DBC were above the limit of closes of A7. The "
           "columns \"without\" are the count of those rules. Only what the witness does not settle counts in the limits.", "",
           "A settled price means: **\"a second source of unknown origin supports this price\"**. If the witness copies one of the "
           "two sources, it will always be valid and will support that source even where it is wrong. \"Both\" is counted apart, "
           "because it does not say who is right (J4).", "",
           "What addendum 5 did not say (J6):", "",
           "- All seven funds failed the first audit, and 13 closes (DBC 11, VNQ 1, GLD 1) and 3 opens that trade (VNQ) were "
           "doubtful.",
           "- The exchange dates do not fit in the same way: the groups of DBC and VNQ end the session before the move, and the "
           "one of EEM starts after it. The dates do not explain why the groups of DBC and VNQ start in August 2008.",
           "- The window of the witness ends in March 2017 because the last disagreement is of that month.",
           "- The witness was chosen because it could be downloaded, not because it was known to be independent.", "",
           "| Fund | Valid for closes | Valid for opens | Closes in dispute: without the witness | settled | left (limit) | "
           "First opens in dispute: without the witness | settled | left (limit) | Prices of Yahoo used: closes | first opens |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    above = lambda n, limit: f"{n}{' ABOVE THE LIMIT' if n > limit else ''}"                            # noqa: E731
    for f, r in report["funds"].items():
        w = r.get("witness")
        if w is None:
            out.append(f"| {f}{' | -' * 10} |")
            continue
        cells = [f, *("yes" if w[p]["valid"] else "NO" for p in ("close", "open"))]
        for p in ("close", "open"):
            limit = r[f"{p}_limit"]
            both = w[p]["disputes"]["both"]["days"] if w[p]["valid"] else 0
            cells += [above(w["without_witness"][p], limit), f"{w['settled'][p]}{f', {both} of them both' if both else ''}", f"{above(r[f'{p}_disagreements'], limit)} ({limit})"]
        out.append(f"| {' | '.join(map(str, cells + list(w['prices_of_yahoo'].values())))} |")
    files = {n: x for r in report["funds"].values() for n, x in r.get("witness", {}).get("files", {}).items()}
    low = {n: x for n, x in files.items() if x["below_half"]}
    if files:
        out += ["", f"Files that agree with Tiingo on fewer than {WITNESS_OTHER_FUND:.0%} of their control closes (J2): "
                f"{', '.join(low) or 'none'}. At that share or more, a file is never repeated."]
    if low:
        out += [""] + [f"- {n}: {whose(x)}" for n, x in low.items()]
        out += ["", "If a second file is not valid either, it is not repeated again and no other source is looked for. The witness "
                "settles nothing in that fund, the result of the first audit stands there, and if the fund is above a limit or has "
                "a doubtful price, M1 stops (K2)."]
    return out + [""]


def whose(x: dict) -> str:
    """What is said of a file below 50 % (K1)."""
    if x["is_of"]:
        return (f"it is of {' and '.join(x['is_of'])}: it agrees on at least {WITNESS_CLOSES:.0%} of those control closes. It can be "
                "repeated once, only if the owner decides it in writing, with a commit, before the download (J2, K1)")
    return (f"below {100 * WITNESS_OTHER_FUND:.0f} %: it may be of another fund, or adjusted in another way. It is not repeated, and "
            "no other adjustment is tried (K1)")


def witness_section(r: dict) -> list[str]:
    """What the report says about the third witness in one fund (H2, H4, J1, J2 and K1). Counts only."""
    w = r["witness"]
    pct = lambda x: "-" if x is None else f"{x:.2f} %"                  # noqa: E731
    out = ["", "Third witness (addenda 5 to 7):", "",
           f"- Units: {w['units']}. Control closes in agreement: "
           + ", ".join(f"{n} taken as {u}" for u, n in w["control_closes_by_units"].items())]
    for f, name, share in (("close", "closes", WITNESS_CLOSES), ("open", "opens", WITNESS_OPENS)):
        x = w[f]
        out.append(f"- {'Valid' if x['valid'] else 'NOT VALID, it settles nothing'} for the {name}: it has a price on "
                   f"{x['sessions_with_price']} of {w['sessions']} sessions ({pct(x['sessions_pct'])}, at least {WITNESS_COVERAGE:.0%}), "
                   f"and agrees on {x['agrees']} of the {x['control_days_with_price']} control {name} with a price "
                   f"({pct(x['agrees_pct'])}, at least {share:.0%}). Control {name} in all: {x['control_days']}")
    out += [f"- File {name}: it agrees on {x['agrees']} of its {x['control_closes']} control closes with a price "
            f"({pct(x['agrees_pct'])})" + (f". {whose(x)}. Control closes of the other funds: "
                                           + ", ".join(f"{f} {c['agrees']} of {c['control_closes']} ({pct(c['agrees_pct'])})"
                                                       for f, c in x["other_funds"].items()) if x["below_half"] else "")
            for name, x in w["files"].items()]
    out.append(f"- Rows on days that are not sessions: {w['rows_not_sessions']}. They are not used")
    out += ["", "| Days in dispute | Tiingo only | equal to the cent | Yahoo only | equal to the cent | Both | equal to Tiingo | "
            "equal to Yahoo | Neither | No price |", "|---|---|---|---|---|---|---|---|---|---|"]
    rows = [("Closes, all", w["close"]["disputes"]), ("First opens, all", w["open"]["disputes"])]
    if "group" in w:
        g = f"{w['group']['from']} to {w['group']['to']}"
        rows += [(f"Closes, {g}", w["group"]["close"]), (f"First opens, {g}", w["group"]["open"])]
    out += [f"| {title} | {c['tiingo']['days']} | {c['tiingo']['equal_to_tiingo']} | {c['yahoo']['days']} | "
            f"{c['yahoo']['equal_to_yahoo']} | {c['both']['days']} | {c['both']['equal_to_tiingo']} | "
            f"{c['both']['equal_to_yahoo']} | {c['neither']['days']} | {c['no price']['days']} |" for title, c in rows]
    if "near_group" in w:
        out += ["", f"Agreement with Tiingo on the control days in and around {g}. For information: it is not in addendum 5, the "
                "owner asked for it before the files of the witness were downloaded, and it decides nothing.", "",
                "| Sessions | Control closes | with a price | it agrees | Control opens | with a price | it agrees |",
                "|---|---|---|---|---|---|---|"]
        names = {"before": f"{NEAR_SESSIONS} sessions before", "inside": "Inside", "after": f"{NEAR_SESSIONS} sessions after"}
        out += [f"| {names[k]} | {' | '.join(str(v) for f in ('close', 'open') for v in n[f].values())} |"
                for k, n in w["near_group"].items()]
    key = [e for e in r["disagreements"] if e["key_day"]]
    out += ["", "Key days in dispute:" + ("" if key else " none")]
    if key:
        out += ["", "| Date | Price | The witness agrees with | Result | Without the witness |", "|---|---|---|---|---|"]
        out += [f"| {e['date']} | {e['what']} | {e['witness']} | {e['resolution']} | {e['without_witness']} |" for e in key]
    return out


def report_markdown(report: dict) -> str:
    """The report as Markdown, ASCII only. It prints only what is already in ``report`` (A0)."""
    yes = lambda ok: "passes" if ok else "DOES NOT PASS"                # noqa: E731
    some = lambda xs: ", ".join(map(str, xs)) or "none"                 # noqa: E731
    percent = lambda x: "no witness" if x is None else x if isinstance(x, str) else f"{x:.3f}"              # noqa: E731
    rate, third = report["rate"], report.get("third_witness", False)
    out = ["# Phase 8, M1. Data audit", "",
           "Written by `scripts/run_phase8_m1_audit.py` with the rules of `experiments/phase-8-m1-audit-rules.md` and "
           f"its addenda 1 to {report.get('addenda', 4)}. It has counts, dates, pass or fail, and the size without sign of the differences "
           "between sources. It has no price and no return.", "",
           f"**Result: {'M1 passes' if report['passes'] else 'M1 STOPS'}.**", ""]
    if report.get("saved_prices_must_not_be_used"):                     # D3.2
        out[2:2] = ["**DO NOT USE THE SAVED PRICES. An earlier audit saved them in `data/`, and this audit does not pass.**", ""]
    out += [f"- {s}" for s in report["stops"]] + ([""] if report["stops"] else [])
    if report.get("addenda", 4) >= 9:                                   # a result of before is written as it was
        out += final_and_pending(report)
    out += to_read_first(report["funds"])
    if third:
        out += witness_overview(report)
    out += [f"- Expected sessions: {report['sessions_expected']}",
            f"- First graded month: {report['first_graded_month'] or 'NOT CONFIRMED'}",
            f"- Expected sessions missing in every fund and source: {some(report['calendar_conflicts']['missing_everywhere'])}",
            f"- Closed days present in every fund and source: {some(report['calendar_conflicts']['open_everywhere'])}", "",
            "## The seven funds", "",
            "| Fund | Result | Name in Tiingo | First row | Last row | Sessions | Replaced days | Close disagreements (limit) "
            "| First-open disagreements (limit) | Doubtful |", "|---|---|---|---|---|---|---|---|---|---|"]
    for f, r in report["funds"].items():
        if "sessions_expected" not in r:
            out.append(f"| {f} | {yes(False)} | - | - | - | - | - | - | - | - |")
            continue
        out.append(f"| {f} | {yes(r['passes'])} | {_ascii(r['name_in_tiingo'])} | {r['first_row']} | {r['last_row']} | "
                   f"{r['sessions_expected']} | {len(r['replaced_days'])} | {r['close_disagreements']} ({r['close_limit']}) | "
                   f"{r['open_disagreements']} ({r['open_limit']}) | {len(r['doubtful'])} |")
    for f, r in report["funds"].items():
        out += ["", f"## {f}", ""] + [f"- FAILS: {x}" for x in r["failures"]]
        out += [f"- DOUBTFUL: {d['date']}, {d['what']}: {d['why']}" for d in r["doubtful"]]
        if "sessions_expected" not in r:
            continue
        ign = r["yahoo_ignored_rows"]
        out += [f"- Rows: {r['rows_tiingo']} in Tiingo, {r['rows_yahoo']} in Yahoo",
                f"- Repeated days: {some(r['repeated_days'])}. Rows on closed days: {some(r['rows_on_closed_days'])}",
                f"- Rows that count as missing: C3 {some(r['bad_rows_c3'])}; C5 {some(r['copied_rows_c5'])}",
                f"- Rows of Yahoo that do not count: repeated {some(ign['repeated'])}; closed days {some(ign['closed_days'])}; "
                f"C3 {some(ign['c3'])}; C5 {some(ign['c5'])}",
                f"- Days taken from Yahoo: {some(r['replaced_days'])}. Missing in both: {some(r['missing_in_both'])}",
                f"- Days without witness: {r['days_without_witness']}. Opens of other days that differ (for information): "
                f"{r['open_disagreements_other_days']}",
                f"- Days without high, low or volume: {r['days_without_high_low_or_volume']['tiingo']} in Tiingo, "
                f"{r['days_without_high_low_or_volume']['yahoo']} in Yahoo",
                f"- Split after the window undone in Yahoo: {'yes' if r['later_split_undone'] else 'no'}",
                f"- Payments used: {r['payments_used']}. Splits used: {r['splits_used']}. Events resolved: "
                f"{some(e['date'] for e in r['events_resolved'])}. Years checked with the issuer: {some(r['issuer_years_checked'])}",
                f"- Adjusted close of Tiingo: {r['adjusted_close_days_compared']} days compared, "
                f"{r['adjusted_close_steps']} steps, not explained: {some(r['adjusted_close_steps_unexplained'])}"]
        out += issuer_section(r)
        out += [f"- Step explained: {e['from']} to {e['to']}: {e['by']}" for e in r["adjusted_close_steps_explained"]]
        out += [f"- Other events of Yahoo, not used: {_ascii(k)}, {len(v)}: {some(v)}" for k, v in
                r["yahoo_other_events"].items()]
        if r["events_resolved"]:
            out += ["", "Events resolved:", "", "| Date | By | Cause | Matches | Step with the resolved amount | "
                    "Confirmed by the owner |", "|---|---|---|---|---|---|"]
            out += [f"| {e['date']} | {e['by']} | {e['cause']} | {e['matches']} | {e['step']} | {'yes' if e['confirmed'] else '-'} |"
                    for e in r["events_resolved"]]
        for title, rows in (
                ("RESOLVED EVENTS THAT CHANGE ONE ON WHICH BOTH SOURCES AGREED",
                 [e for e in r["events_resolved"] if e["changes_agreed_event"]]),
                ("RESOLVED EVENTS WHOSE STEP DOES NOT DISAPPEAR, for the owner to read",
                 [e for e in r["events_resolved"] if e["step"] != "none"])):
            if rows:
                out += ["", f"{title}: {some(e['date'] for e in rows)}"]
        if "witness" in r:
            out += witness_section(r)
        for title, rows in (("Disagreements between sources", r["disagreements"]),
                            ("Prices outside their range (C4) or without volume (C6)", r["range_or_volume"])):
            if rows:
                out += ["", f"{title}:", "", "| Date | Price | Key day | Difference (%) | Resolution |", "|---|---|---|---|---|"]
                out += [f"| {e['date']} | {e['what']} | {'yes' if e['key_day'] else 'no'} | {percent(e['diff_pct'])} | "
                        f"{e['resolution']}{' (without the witness: ' + e['without_witness'] + ')' if e.get('witness') else ''}"
                        f"{' (' + e['check'] + ')' if 'check' in e else ''} |" for e in rows]
    out += ["", "## Rate DGS3MO", "", f"- Result: {yes(rate['passes'])}",
            f"- Rows: {rate['rows']}, from {rate['first_row']} to {rate['last_row']}. Empty days: {rate['empty_days']}",
            f"- Sessions whose last value is more than {RATE_MAX_AGE_DAYS} days old: {some(rate['sessions_with_old_value'])}",
            f"- Values outside the limits: {some(rate['outside_limits'])}. Not checked with H.15: "
            f"{some(rate['outside_limits_not_checked'])}"]
    return "\n".join(out) + "\n"
