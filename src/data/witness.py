"""The files of the third witness of Phase 8, M1 (addenda 5, H1, and 6, J1, J2 and J7): how one is read and
what it must have. No network.

They are the historical prices of The Wall Street Journal, downloaded by hand by the owner:
``Date, Open, High, Low, Close, Volume``, with dates such as ``11/28/08`` (month, day, year). Only the date, the open and the
close are used. A problem is told with counts and dates, never with a price.
"""

from __future__ import annotations

import csv
import io
import re

import numpy as np
import pandas as pd

from src.fund_audit import LATE_START_FUND, LATEST_START, START, WITNESS_COVERAGE, WITNESS_END, expected_sessions, iso

COLUMNS = ["Date", "Open", "High", "Low", "Close", "Volume"]
DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4}|\d{2})")
EPS = 1e-9


class WitnessError(ValueError):
    """The file cannot be used. Its text has no price."""


def read_date(text) -> pd.Timestamp:
    """00:00 UTC of a date written month/day/year. Two digits of the year always mean 20xx: the files start in 2006, so a
    year of another century falls outside the window and is refused there."""
    found = DATE.fullmatch(str(text).strip())
    if not found:
        raise WitnessError("a date is not written month/day/year")
    month, day, year = (int(x) for x in found.groups())
    try:
        return pd.Timestamp(year=year if year > 99 else 2000 + year, month=month, day=day, tz="UTC")
    except ValueError:
        raise WitnessError("a date does not exist") from None


def read_witness(blob: bytes) -> pd.DataFrame:
    """``open`` and ``close`` as they came, sorted by date. An empty price stays empty (NaN). Every row must have exactly six
    fields, so a row that was cut is seen (J7)."""
    try:
        rows = [[x.strip() for x in row] for row in csv.reader(io.StringIO(blob.decode("utf-8-sig"), newline=""), skipinitialspace=True)
                if row]
    except (UnicodeDecodeError, csv.Error):
        raise WitnessError("it is not a table with commas") from None
    if not rows:
        raise WitnessError("it is not a table with commas")
    if rows[0] != COLUMNS:
        raise WitnessError(f"its columns are not {', '.join(COLUMNS)}")
    wrong = sum(len(row) != len(COLUMNS) for row in rows)
    if wrong:
        raise WitnessError(f"{wrong} rows do not have exactly {len(COLUMNS)} fields: the file may be cut")
    if len(rows) == 1:
        raise WitnessError("it has no rows")
    table = pd.DataFrame(rows[1:], columns=COLUMNS)
    dates = pd.DatetimeIndex([read_date(d) for d in table["Date"]], name="date")
    outside = int(((dates < START) | (dates > WITNESS_END)).sum())
    if outside:
        raise WitnessError(f"{outside} rows are outside {iso(START)} to {iso(WITNESS_END)} (H1)")
    if dates.has_duplicates:
        raise WitnessError(f"{int(dates.duplicated().sum())} dates are repeated")
    out = {}
    for name in ("Open", "Close"):
        number = pd.to_numeric(table[name], errors="coerce")
        if (number.isna() & (table[name] != "")).any():
            raise WitnessError(f"the column {name} has something that is not a number")
        out[name.lower()] = number.to_numpy(float)
    return pd.DataFrame(out, index=dates).sort_index()


def join(pieces: list[pd.DataFrame]) -> pd.DataFrame:
    """The files of one fund together. A day that is in two of them must have the same open and close."""
    table = pd.concat(pieces).sort_index(kind="stable")
    first = table.groupby(level=0).transform("first")
    same = (table == first) | (table.isna() & first.isna())
    # "first" skips empty prices: an empty one beside a number is a contradiction too
    if not same.to_numpy().all():
        raise WitnessError("two files have a day in common with different prices")
    return table[~table.index.duplicated()]


def sessions_of(fund: str, first=START, last=WITNESS_END) -> pd.DatetimeIndex:
    """The sessions that a file of ``fund`` should have. DBC counts from 2006-02-28, because its first day is not the same in
    every source (A4)."""
    return expected_sessions(max(first, LATEST_START) if fund == LATE_START_FUND else first, last)


def missing(table: pd.DataFrame, fund: str, field: str, first=START, last=WITNESS_END) -> pd.DatetimeIndex:
    """The sessions without a price above 0 in ``field``."""
    sessions, price = sessions_of(fund, first, last), table[field].to_numpy(float)
    return sessions[~sessions.isin(table.index[np.isfinite(price) & (price > 0)])]


def coverage(table: pd.DataFrame, fund: str, first=START, last=WITNESS_END, field: str = "close") -> tuple[int, int]:
    """``(found, expected)``: sessions from ``first`` to ``last`` with a price, and all of them."""
    expected = len(sessions_of(fund, first, last))
    return expected - len(missing(table, fund, field, first, last)), expected


def enough(found: int, expected: int) -> bool:
    return found >= WITNESS_COVERAGE * expected - EPS


def same_prices(a: pd.DataFrame, b: pd.DataFrame) -> bool:
    """Every day on which both tables have a close, it is the same: they are the same fund. Empty ones do not count (J7)."""
    a, b = a.dropna(subset="close"), b.dropna(subset="close")
    days = a.index.intersection(b.index)
    return len(days) > 0 and bool((a.loc[days, "close"] == b.loc[days, "close"]).all())
