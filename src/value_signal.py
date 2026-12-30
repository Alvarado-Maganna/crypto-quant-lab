"""Phase 9, idea 6-12: its signal and the count of PF8 (``experiments/phase-9-6-12-signal-note.md``, S1-S5; amendment 6).

Pure functions over tables already read. Nothing here reads a price of SPY, works out a return or knows an account.
Months are ``pandas.Period`` with frequency "M". A file that is not as the note says raises ``DataStopped``.
"""

from __future__ import annotations

from dataclasses import dataclass
from xml.etree import ElementTree

import numpy as np
import pandas as pd

FIRST_SPREAD, FIRST_DECISION, LAST_DECISION = (pd.Period(x, "M") for x in ("1962-01", "1993-01", "2025-10"))
FIRST_EARNINGS = pd.Period("1961-09", "M")
DELAY = 3                                          # S1: months between the end of a quarter and its first use
PERCENTILE = 10
WEEK = 5                                           # S3: days of "the last week"
RATE_RANGE = (-1.0, 20.0)
BENT_LIMIT, BENT_TOLERANCE = 0.05, 0.005           # S5, point 2: share of quarters, and distance to the line over its value
FIRST_SESSION_MONTH = pd.Period("2006-01", "M")    # S3: from here, the last trading day; before, the last day with a rate
NO_RATE = ("ND", "NC", "NA")                       # states of the file of the Board for a day without a rate; "A" is a rate
BILLS = "RIFSGFSM03_N.B"                           # S3: name of the daily series in the file of the Board
MIN_CHANGES = 30                                   # PF8


class DataStopped(ValueError):
    """The data are not as the note says: nothing is worked out (S5)."""


@dataclass(frozen=True)
class Count:
    """All that amendment 6 lets anybody see."""
    months_with_a_change: int
    reaches_30: bool
    first_month: str
    last_month: str
    months: int


def months(first: pd.Period, last: pd.Period) -> pd.PeriodIndex:
    return pd.period_range(first, last, freq="M")


# --- S1. Earnings ----------------------------------------------------------------------------------------
def quarter_known(month: pd.Period) -> pd.Period:
    """Last end of quarter (March, June, September, December) that is ``DELAY`` months before ``month`` or earlier."""
    m = month - DELAY
    return m - m.month % 3


def bent_share(earnings: pd.Series) -> float:
    """Share of quarters whose two months inside are not on the straight line between its ends."""
    ends = [m for m in earnings.index if m.month % 3 == 0 and m + 3 in earnings.index]
    bent = 0
    for m in ends:
        a, b, c, d = (float(earnings[m + i]) for i in range(4))
        lines = ((b, (2 * a + d) / 3), (c, (a + 2 * d) / 3))
        bent += not all(abs(x - line) <= BENT_TOLERANCE * line for x, line in lines)      # a month without a value is not on the line
    return bent / len(ends)


def checked_index(table: pd.DataFrame) -> pd.DataFrame:
    """``table``: columns ``price`` and ``earnings`` by month. Only the months of the note, already checked (S5, 1 and 2)."""
    if not table.index.is_unique:
        raise DataStopped("the file of the index repeats a month")
    out = table.reindex(months(FIRST_EARNINGS, LAST_DECISION))[["price", "earnings"]].astype(float)
    needed = out["price"][out.index >= FIRST_SPREAD]
    ends = out.index.month % 3 == 0
    last = quarter_known(LAST_DECISION)
    used = out["earnings"][ends & (out.index <= last)]
    for name, values in (("price", needed), ("earnings", used)):
        bad = values.index[~(np.isfinite(values) & (values > 0))]
        if len(bad):
            raise DataStopped(f"the file of the index: {len(bad)} months without a valid {name}, the first {bad[0]}")
    share = bent_share(out["earnings"][out.index <= last])
    if not share <= BENT_LIMIT:
        raise DataStopped(f"the earnings are not on a line in {100 * share:.1f} % of the quarters")
    return out


# --- S3. Bills -------------------------------------------------------------------------------------------
def bill_yields(rates: pd.Series, sessions: pd.DatetimeIndex) -> pd.Series:
    """Yield of each month: mean of the last five days with a rate, dated before the last trading day of the month. ``rates``: % a year by
    day, without the days that have none. ``sessions``: the exchange calendar, used from ``FIRST_SESSION_MONTH``; before, the last day with a rate."""
    if not rates.index.is_monotonic_increasing or not rates.index.is_unique:
        raise DataStopped("the rates are not in order, or repeat a day")
    if not (np.isfinite(rates) & (rates >= RATE_RANGE[0]) & (rates <= RATE_RANGE[1])).all():
        raise DataStopped("a rate is not a number between -1 and 20 %")
    sessions = sessions.tz_localize(None)
    last_session = pd.Series(sessions, index=sessions.to_period("M")).groupby(level=0).max()
    groups, out = dict(list(rates.groupby(rates.index.to_period("M")))), {}
    for m in months(FIRST_SPREAD, LAST_DECISION):
        days = groups.get(m)
        if days is None or len(days) < WEEK:
            raise DataStopped(f"{m}: under {WEEK} days with a rate")
        last = last_session[m] if m >= FIRST_SESSION_MONTH else days.index[-1]
        week = rates.iloc[:int(rates.index.searchsorted(last))].iloc[-WEEK:]
        if len(week) < WEEK or week.index[0] < last - pd.Timedelta(days=14):
            raise DataStopped(f"{m}: the last week has a hole")
        out[m] = float(week.mean())
    return pd.Series(out)


# --- S4. Signal and count --------------------------------------------------------------------------------
def spreads(table: pd.DataFrame, rates: pd.Series, sessions: pd.DatetimeIndex) -> pd.Series:
    index, bills = checked_index(table), bill_yields(rates, sessions)
    return pd.Series({m: 100 * index["earnings"][quarter_known(m)] / index["price"][m] - bills[m] for m in bills.index})


def held(spread: pd.Series) -> pd.Series:
    """For each month that is traded: True if all the money is in SPY, by the spread of the month before."""
    out = {}
    for m in months(FIRST_DECISION, LAST_DECISION):
        known = spread[spread.index <= m]
        out[m + 1] = bool(spread[m] > np.percentile(known, PERCENTILE, method="linear"))
    return pd.Series(out)


def count_changes(position: pd.Series) -> Count:
    before = np.concatenate([[False], position.to_numpy()[:-1]])
    n = int((position.to_numpy() != before).sum())
    return Count(n, n >= MIN_CHANGES, str(position.index[0]), str(position.index[-1]), len(position))


# --- Files -----------------------------------------------------------------------------------------------
def read_shiller(sheet: pd.DataFrame) -> pd.DataFrame:
    """The sheet "Data" of ``ie_data.xls``, read without a header. Its date 1871.1 is October and 1871.01 is January.
    Nothing after ``LAST_DECISION`` is checked or given back."""
    head = [i for i in range(min(30, len(sheet))) if [str(x).strip() for x in sheet.iloc[i, :4]] == ["Date", "P", "D", "E"]]
    if len(head) != 1:
        raise DataStopped("the header Date, P, D, E was not found in the sheet")
    rows = sheet.iloc[head[0] + 1:, [0, 1, 3]].copy()
    rows.columns = ["date", "price", "earnings"]
    rows = rows.apply(pd.to_numeric, errors="coerce").dropna(subset=["date"])
    rows = rows[rows["date"] < LAST_DECISION.year + LAST_DECISION.month / 100 + 0.005]      # the cut, before any check
    year = np.floor(rows["date"] + 1e-6).astype(int)
    month = np.round(100 * (rows["date"] - year)).astype(int)
    if not month.between(1, 12).all():
        raise DataStopped("a date of the file is not a month")
    rows.index = pd.PeriodIndex([pd.Period(year=y, month=m, freq="M") for y, m in zip(year, month)])
    return rows[["price", "earnings"]]


def read_board(file, series: str = BILLS, last: pd.Period = LAST_DECISION) -> pd.Series:
    """One daily rate (that of the 3-month bill, if no other is named) from the XML (SDMX) of the release H.15 with all its series, until the end of
    ``last``. Days without a rate are left out."""
    found, out = 0, {}
    for event, node in ElementTree.iterparse(file, events=("start", "end")):
        tag = node.tag.rsplit("}", 1)[-1]
        if event == "start" and tag == "Series":
            wanted = node.get("SERIES_NAME") == series
            found += wanted
        elif event == "end" and tag == "Obs":
            day, state = node.get("TIME_PERIOD"), node.get("OBS_STATUS")
            if wanted and day <= f"{last.end_time:%Y-%m-%d}" and state not in NO_RATE:      # a later day is not even converted
                try:
                    rate = float(node.get("OBS_VALUE"))
                except (TypeError, ValueError):
                    rate = np.nan                                                # and the message does not show it
                if state != "A" or day in out or not np.isfinite(rate):
                    raise DataStopped(f"{day}: the day is repeated, its state is not known or its rate is not a number")
                out[day] = rate
        elif event == "end" and tag == "Series":
            node.clear()
    if found != 1 or not out:
        raise DataStopped(f"the series of the bills is {found} times in the file of the Board, with {len(out)} rates")
    return pd.Series(list(out.values()), index=pd.to_datetime(list(out))).sort_index()


def cut_index(table: pd.DataFrame) -> pd.DataFrame:
    return table[table.index <= LAST_DECISION]


def cut_bills(rates: pd.Series) -> pd.Series:
    return rates[rates.index <= LAST_DECISION.end_time.normalize()]
