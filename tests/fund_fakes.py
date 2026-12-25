"""Invented funds for the tests of the Phase 8 M1 audit. Random numbers only: no real price is used or imitated.

``make_fund`` builds one consistent fund (Tiingo table, Yahoo table, events, adjusted close). The adjusted close is
computed here with a plain loop, not with the code under test. ``NoNetwork`` makes a test fail if anything connects.
"""
import socket

import numpy as np
import pandas as pd

from src import fund_audit as fa

SESSIONS = fa.expected_sessions()
NAMES = {"SPY": "SPDR S&P 500 ETF Trust", "EFA": "iShares MSCI EAFE ETF", "EEM": "iShares MSCI Emerging Markets ETF",
         "VNQ": "Vanguard Real Estate ETF", "IEF": "iShares 7-10 Year Treasury Bond ETF", "GLD": "SPDR Gold Shares",
         "DBC": "Invesco DB Commodity Index Tracking Fund"}
SPLIT_DAY = pd.Timestamp("2010-06-01", tz="UTC")        # invented 2-for-1 split of SPY
DBC_START = pd.Timestamp("2006-02-06", tz="UTC")
LATE_PRICE = 987654.321                                 # the "current price" inside every invented answer of Yahoo


def ts(text):
    return pd.Timestamp(text, tz="UTC")


def loop_adjusted(close, events, convention="previous close"):
    """Adjusted close by walking back one day at a time (independent of ``adjustment_factors``), with either of the two
    conventions of D2.4."""
    days, raw = list(close.index), list(close)
    out, factor = [0.0] * len(raw), 1.0
    for i in range(len(raw) - 1, -1, -1):
        out[i] = raw[i] * factor
        dividend, split = events.get(days[i], (0.0, 1.0))
        if i and convention == "close of the ex-date":
            factor *= raw[i] / (raw[i] + dividend) / split
        elif i and (dividend or split != 1.0):
            factor *= (raw[i - 1] - dividend * split) / raw[i - 1] / split
    return pd.Series(out, index=close.index)


def make_fund(fund):
    days = SESSIONS[SESSIONS >= DBC_START] if fund == "DBC" else SESSIONS
    rng = np.random.default_rng(1000 + fa.FUNDS.index(fund))
    n = len(days)
    log = np.zeros(n)
    for i in range(1, n):
        log[i] = 0.998 * log[i - 1] + 0.01 * rng.standard_normal()
    units = np.where(days < SPLIT_DAY, 2.0, 1.0) if fund == "SPY" else np.ones(n)
    close = np.round(100 * np.exp(log) * units, 2)
    open_ = np.round(close * np.exp(0.004 * rng.standard_normal(n)), 2)
    top, bottom = np.maximum(open_, close), np.minimum(open_, close)
    high = np.round(top * (1 + 0.004 * rng.random(n)) + 0.01, 2)
    low = np.round(bottom * (1 - 0.004 * rng.random(n)) - 0.01, 2)
    volume = rng.integers(1_000_000, 90_000_000, n).astype(float)
    events = {SPLIT_DAY: (0.0, 2.0)} if fund == "SPY" else {}
    months = {"GLD": (), "DBC": (12,)}.get(fund, (3, 6, 9, 12))
    for year in range(2006, 2026):
        for month in months:
            later = days[days >= ts(f"{year}-{month:02d}-15")]
            if len(later):
                i = days.get_loc(later[0])
                events[days[i]] = (round(0.0051 * close[i], 3), 1.0)
    tiingo = pd.DataFrame({"open": open_, "high": high, "low": low, "close": close, "volume": volume,
                           "dividend": [events.get(d, (0.0, 1.0))[0] for d in days],
                           "split": [events.get(d, (0.0, 1.0))[1] for d in days]}, index=days.rename("date"))
    yahoo = tiingo[["open", "high", "low", "close"]].div(units, axis=0).astype("float32").astype(float)
    yahoo["volume"] = volume * units
    at = dict(zip(days, units))
    yahoo_events = {d: (v / at[d], s) for d, (v, s) in events.items()}
    adjusted = 0.97 * loop_adjusted(tiingo["close"], events)     # 0.97: dividends paid after the window
    return {"tiingo": tiingo, "yahoo": yahoo, "yahoo_events": yahoo_events, "adjusted": adjusted, "events": events}


def issuer_entry(fund, year, events):
    pay = [{"date": fa.iso(d), "amount": v} for d, (v, _) in sorted(events.items()) if v > 0 and d.year == year]
    # N4: GLD closes its fiscal year on September 30
    fiscal = {"fiscal_years": [[f"{y - 1}-10-01", f"{y}-09-30"] for y in (year, year + 1)]} if fund == "GLD" else {}
    return {"fund": fund, "year": year, "payments": pay} | fiscal | WHO


def agreeing_record(fund, tiingo, resolved=()):
    """An issuer that says what Tiingo sent, or what was resolved, in every year (N1). For tests about another rule."""
    events = fa.table_events(tiingo[~tiingo.index.duplicated()])[0] | {ts(e["date"]): (e["dividend"], e["split"]) for e in resolved}
    return [issuer_entry(fund, y, events) for y in (fa.issuer_years(fund) if fund == "GLD" else range(2006, 2026))]


WHO = {"decided_on": "2026-12-24", "by": "issuer", "reason": "invented", "source": "invented record"}
OWNER = WHO | {"by": "owner"}
NO_RECORD = OWNER | {"reason": "The issuer has no record of that day"}


def make_volatile_fund(convention):
    """Moves of about 4 % a day and quarterly dividends of 2 %, adjusted by the source with ``convention``."""
    rng = np.random.default_rng(7)
    n = len(SESSIONS)
    log = np.zeros(n)
    for i in range(1, n):
        log[i] = 0.99 * log[i - 1] + 0.04 * rng.standard_normal()
    close = np.round(100 * np.exp(log), 2)
    events = {SESSIONS[i]: (round(0.02 * close[i], 3), 1.0) for i in range(40, n, 63)}
    table = pd.DataFrame({"open": close, "high": close, "low": close, "close": close, "volume": np.arange(1.0, n + 1),
                          "dividend": [events.get(d, (0.0, 1.0))[0] for d in SESSIONS], "split": 1.0},
                         index=SESSIONS.rename("date"))
    return {"tiingo": table, "yahoo": table.drop(columns=["dividend", "split"]), "yahoo_events": dict(events),
            "adjusted": 0.9 * loop_adjusted(table["close"], events, convention), "events": events}


def make_rate():
    days = pd.date_range("2006-01-02", "2025-11-28", freq="B", tz="UTC", name="date")
    rate = pd.Series(2.5 + 2 * np.sin(np.arange(len(days)) / 300), index=days).round(2)
    rate[~days.isin(SESSIONS)] = np.nan
    return rate


class NoNetwork:
    """Replaces the ways out of ``socket``. A test that tries one fails, even if the code hides the error."""

    def __init__(self, monkeypatch):
        self.tries = []

        def refuse(*args, **kwargs):
            self.tries.append("connection")
            raise OSError("the tests do not use the network")
        for name in ("create_connection", "getaddrinfo"):
            monkeypatch.setattr(socket, name, refuse)
        for name in ("connect", "connect_ex"):
            monkeypatch.setattr(socket.socket, name, refuse)
