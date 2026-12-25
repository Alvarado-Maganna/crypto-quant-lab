"""The files of the third witness of Phase 8, M1 (addendum 5, H1): how one is read and what it must have. No network.

They are the historical prices of The Wall Street Journal, downloaded by hand by the owner:
``Date, Open, High, Low, Close, Volume``, with dates such as ``11/28/08`` (month, day, year). Only the date, the open and the
close are used. A problem is told with counts and dates, never with a price.
"""

from __future__ import annotations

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
    """``open`` and ``close`` as they came, sorted by date. An empty price stays empty (NaN)."""
    try:
        table = pd.read_csv(io.BytesIO(blob), dtype=str, encoding="utf-8-sig", skipinitialspace=True, index_col=False)
    except Exception:                                                   # noqa: BLE001 (its text may hold prices)
        raise WitnessError("it is not a table with commas") from None
    table.columns = [str(c).strip() for c in table.columns]
    if list(table.columns) != COLUMNS:
        raise WitnessError(f"its columns are not {', '.join(COLUMNS)}")
    if len(table) == 0:
        raise WitnessError("it has no rows")
    dates = pd.DatetimeIndex([read_date(d) for d in table["Date"]], name="date")
    outside = int(((dates < START) | (dates > WITNESS_END)).sum())
    if outside:
        raise WitnessError(f"{outside} rows are outside {iso(START)} to {iso(WITNESS_END)} (H1)")
    if dates.has_duplicates:
        raise WitnessError(f"{int(dates.duplicated().sum())} dates are repeated")
    out = {}
    for name in ("Open", "Close"):
        text = table[name].str.strip()
        number = pd.to_numeric(text, errors="coerce")
        if (number.isna() & text.notna() & (text != "")).any():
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


def coverage(table: pd.DataFrame, fund: str, first=START, last=WITNESS_END) -> tuple[int, int]:
    """``(found, expected)``: sessions from ``first`` to ``last`` with a close, and all of them. DBC counts from
    2006-02-28, because its first day is not the same in every source (A4)."""
    sessions = expected_sessions(max(first, LATEST_START) if fund == LATE_START_FUND else first, last)
    close = table["close"].to_numpy(float)
    return int(sessions.isin(table.index[np.isfinite(close) & (close > 0)]).sum()), len(sessions)


def enough(found: int, expected: int) -> bool:
    return found >= WITNESS_COVERAGE * expected - EPS


def same_prices(a: pd.DataFrame, b: pd.DataFrame) -> bool:
    """Every day that both tables share has the same close: they are the same fund."""
    days = a.index.intersection(b.index)
    return len(days) > 0 and bool((a.loc[days, "close"] == b.loc[days, "close"]).all())
