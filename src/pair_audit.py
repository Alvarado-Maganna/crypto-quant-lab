"""Phase 9, idea 2-7: audit of its prices with two sources (``experiments/phase-9-2-7-audit-rules.md``, D1-D8).

Each source ends as a whole set of adjusted prices, so that the card can be graded once with each one. Pure functions over tables already read. Nothing here
ranks, weighs or averages markets, and nothing compares one fund with another. What is meant to be shown (``Report``) has counts, dates and differences between
the two sources without their sign: no price and no return.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from src import weak_signal as ws
from src.fund_audit import END, adjustment_factors, expected_sessions, iso, table_events, usable_closes

FIRST_CLOSE = pd.Timestamp("2003-08-29", tz="UTC")                       # D1: the close before the first graded month
FIRST_TRADE = pd.Timestamp("2003-09-01", tz="UTC")
MORE_CLOSINGS = ("2004-06-11",)                                          # D1: not in the calendar of Phase 8, which starts in 2006
FIRST_BASE = pd.Period("1996-03", "M")                                   # D3
MAX_FILLED = 5                                                           # D2: sessions of a fund in a source
MAX_OPENS = 13                                                           # D2: 5 % of the 267 opens that trade
RANGE_TOL = 0.01                                                         # D2, USD
LISTED, GROSS = 0.005, 0.05                                              # D4: difference between the returns of the sources
BIG_MOVE = 0.25                                                          # D5: return of a day in both sources
TAKEN_MOVE = 0.05                                                        # D2: return taken from the other source, which nobody confirms
PAYMENT_TOL = (0.001, 0.005)                                             # D5: USD, and share of the payment
NAMES = ("Tiingo", "Yahoo")


@dataclass
class Report:
    stops: list = field(default_factory=list)            # the audit does not pass
    gross: list = field(default_factory=list)            # D4: to be settled with documents before the card
    big_moves: list = field(default_factory=list)        # D5: the same
    filled: list = field(default_factory=list)
    counts: dict = field(default_factory=dict)           # by fund
    no_payment_years: list = field(default_factory=list)

    @property
    def passes(self) -> bool:
        return not (self.stops or self.gross or self.big_moves)


def sessions() -> pd.DatetimeIndex:
    days = expected_sessions(FIRST_CLOSE, END)
    return days[~days.isin(pd.to_datetime(list(MORE_CLOSINGS), utc=True))]


def trades(days: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """First session of each graded month: the only opens that trade."""
    later = days[days >= FIRST_TRADE]
    return pd.DatetimeIndex(pd.Series(later, index=later).groupby(later.strftime("%Y-%m")).min())


def adjusted(table: pd.DataFrame, events: dict) -> pd.DataFrame:
    """``close`` and ``open`` with the factor of the day (A3 of Phase 8), and ``open_ok``. Only the rows with a valid close."""
    close, moved = usable_closes(table["close"], events)
    factor, row = adjustment_factors(close, moved), table.loc[close.index]
    o, h, lo = (row[c].to_numpy(dtype=float) for c in ("open", "high", "low"))
    ok = np.isfinite(o) & (o > 0) & (o >= lo - RANGE_TOL) & (o <= h + RANGE_TOL)
    return pd.DataFrame({"close": close * factor, "open": row["open"].astype(float) * factor, "open_ok": ok, "gap": o / close.to_numpy()}, index=close.index)


def _look_at_what_is_taken(ratio: float, what: str, report: Report) -> None:
    if abs(ratio - 1) > TAKEN_MOVE:
        report.gross.append(f"{what}, taken from the other source, moves over {100 * TAKEN_MOVE:g} points")


def fill_closes(own: pd.DataFrame, other: pd.DataFrame, days: pd.DatetimeIndex, name: str, report: Report) -> pd.Series:
    """D2: a session without a close takes the return of that day of the other source. Never two in a row, nor over ``MAX_FILLED``."""
    close, theirs = own["close"].reindex(days), other["close"].reindex(days)
    missing = np.flatnonzero(close.isna())
    if len(missing) > MAX_FILLED:
        report.stops.append(f"{name}: {len(missing)} sessions without a close, over {MAX_FILLED}; the first, {iso(days[missing[0]])}")
        return close
    for i in missing:
        if i == 0 or i - 1 in missing or theirs.iloc[[i - 1, i]].isna().any():
            report.stops.append(f"{name}: the close of {iso(days[i])} cannot be taken from the other source")
        else:
            close.iloc[i] = close.iloc[i - 1] * theirs.iloc[i] / theirs.iloc[i - 1]
            report.filled.append(f"{name}: close of {iso(days[i])}")
            _look_at_what_is_taken(theirs.iloc[i] / theirs.iloc[i - 1], f"{name}: close of {iso(days[i])}", report)
    return close


def fill_opens(own: pd.DataFrame, other: pd.DataFrame, close: pd.Series, when: pd.DatetimeIndex, name: str, report: Report) -> pd.Series:
    """D2: an open that is not valid takes the ratio of the open to the close of that day of the other source."""
    good, theirs = own["open"].where(own["open_ok"]).reindex(when), other["gap"].where(other["open_ok"]).reindex(when)
    missing = when[good.isna()]
    if len(missing) > MAX_OPENS:
        report.stops.append(f"{name}: {len(missing)} opens that trade are not valid, over {MAX_OPENS}")
        return good
    for day in missing:
        if np.isnan(theirs[day]):
            report.stops.append(f"{name}: the open of {iso(day)} is not valid in either source")
        else:
            good[day] = close[day] * theirs[day]
            report.filled.append(f"{name}: open of {iso(day)}")
            _look_at_what_is_taken(theirs[day], f"{name}: open of {iso(day)}", report)
    return good


def first_base(own: pd.Series, other_table: pd.DataFrame, other_events: dict, name: str, report: Report) -> pd.Series:
    """D3: value at the end of March 1996, with the return of April 1996 of the other source if this one has no close."""
    march = [d for d in expected_sessions(ws.START, END) if (d.year, d.month) == (1996, 3)]
    other = adjusted(other_table, other_events)["close"]
    before = other[(other.index >= march[-1 - ws.LATE_CLOSE]) & (other.index <= march[-1])]
    if not len(before):
        report.stops.append(f"{name}: no source has the close of March 1996")
        return own
    april = other[(other.index > march[-1]) & (other.index < pd.Timestamp("1996-05-01", tz="UTC"))]
    report.filled.append(f"{name}: close of March 1996")
    _look_at_what_is_taken(april.iloc[0] / before.iloc[-1], f"{name}: close of March 1996", report)
    return pd.concat([pd.Series({FIRST_BASE: own[ws.BASE] * before.iloc[-1] / april.iloc[-1]}), own])


def own_base(table: pd.DataFrame, events: dict) -> float | None:
    march = [d for d in expected_sessions(ws.START, END) if (d.year, d.month) == (1996, 3)]
    close = adjusted(table, events)["close"]
    close = close[(close.index >= march[-1 - ws.LATE_CLOSE]) & (close.index <= march[-1])]
    return float(close.iloc[-1]) if len(close) else None


def payments(events: dict, splits: dict) -> dict:
    """Dividends in the units of today."""
    out = {}
    for day, (dividend, _) in events.items():
        if dividend > 0:
            later = np.prod([s for d, (_, s) in splits.items() if d > day] or [1.0])
            out[day] = dividend / later
    return out


def compare_payments(a: dict, b: dict) -> int:
    """How many dates have a payment in one source that the other does not have, or has with another amount."""
    return sum(1 for d in a.keys() | b.keys() if d not in a or d not in b or abs(a[d] - b[d]) > max(PAYMENT_TOL[0], PAYMENT_TOL[1] * a[d]))


def audit_fund(fund: str, tiingo: pd.DataFrame, yahoo: pd.DataFrame, yahoo_events: dict, report: Report) -> dict:
    """The adjusted prices of one fund in both sources: ``{source: (closes, opens, month values)}``. What is found goes to ``report``."""
    days = sessions()
    when = trades(days)
    events, invalid = table_events(tiingo)
    if invalid:
        report.stops.append(f"Tiingo {fund}: {len(invalid)} dividends or splits are not valid")
        return {}
    raw = {"Tiingo": (tiingo, events), "Yahoo": (yahoo, {d: (x, 1.0) for d, (x, _) in yahoo_events.items() if x})}
    counts = report.counts[fund] = {}
    for name, (table, _) in raw.items():
        if not (table.index.is_unique and table.index.is_monotonic_increasing):
            report.stops.append(f"{name} {fund}: the days are repeated or not in order")
            return {}
    for name, (table, _) in raw.items():
        odd = table.index[(table.index >= FIRST_CLOSE) & ~table.index.isin(days)]
        counts[f"rows on closed days, {name}"] = len(odd)
        table = table.drop(odd)
        raw[name], prices = (table, raw[name][1]), table[["open", "high", "low", "close", "volume"]].astype(float)
        counts[f"copied rows, {name}"] = int((prices == prices.shift()).all(axis=1).sum())
        counts[f"closes out of their range, {name}"] = int(((prices["close"] < prices["low"] - RANGE_TOL) | (prices["close"] > prices["high"] + RANGE_TOL)).sum())
    try:
        both = {name: adjusted(*x) for name, x in raw.items()}
        months = {name: ws.month_values(x[0]["close"], x[1], f"{name} {fund}") for name, x in raw.items()}
    except ValueError as error:                                          # ``DataStopped``, or a dividend that is not possible
        report.stops.append(str(error) if isinstance(error, ws.DataStopped) else f"{fund}: a dividend is not possible with the close before it")
        return {}
    out, before = {}, len(report.stops)
    for name, other in (NAMES, NAMES[::-1]):
        label = f"{name} {fund}"
        close = fill_closes(both[name], both[other], days, label, report)
        if len(report.stops) > before:
            continue
        base = own_base(*raw[name])
        value = (pd.concat([pd.Series({FIRST_BASE: base}), months[name]]) if base is not None
                 else first_base(months[name], *raw[other], label, report))
        ends = pd.Series(days, index=days.tz_localize(None).to_period("M")).groupby(level=0).last().loc[:ws.LAST_DECISION]
        value[ends.index] = close[ends].to_numpy()                       # D2: in the window, the end of a month is the close of its last session
        out[name] = (close, fill_opens(both[name], both[other], close, when, label, report), value)
    if len(report.stops) > before:
        return {}
    a, b = (out[name][0].pct_change().iloc[1:] for name in NAMES)
    ga, gb = (out[name][1] / out[name][0].loc[when] for name in NAMES)
    for what, far in (("day", (a - b).abs()), ("open", (ga - gb).abs())):
        counts[f"{what}s that differ"] = int((far > LISTED).sum())
        report.gross += [f"{fund}: {what} {iso(d)}, {100 * x:.1f} points" for d, x in far.items() if x > GROSS]
    common = both["Tiingo"].index.intersection(both["Yahoo"].index)      # D5: from the first close of the fund, not only in the window
    moves = [both[name]["close"].loc[common].pct_change().abs() for name in NAMES]
    report.big_moves += [f"{fund}: {iso(d)}" for d in common[1:] if min(moves[0][d], moves[1][d]) > BIG_MOVE]
    m = (out["Tiingo"][2].pct_change() - out["Yahoo"][2].pct_change()).iloc[1:].abs()
    counts["months that differ"] = int((m > LISTED).sum())
    counts["largest difference of a month, points"] = round(100 * float(m.max()), 1)
    report.gross += [f"{fund}: month {p}, {100 * x:.1f} points" for p, x in m.items() if x > GROSS and p < pd.Period("2003-09", "M")]
    paid = [payments(events, events), {d: x for d, (x, _) in yahoo_events.items() if x > 0}]
    counts["payments that differ"], counts["payments"] = compare_payments(*paid), len(paid[0])
    for year in range(1997, 2025):
        if not any(d.year == year for p in paid for d in p):
            report.no_payment_years.append(f"{fund} {year}")
    return out
