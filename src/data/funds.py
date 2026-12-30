"""Requests to Tiingo, Yahoo and FRED for the seven funds and the 3-month rate (Phase 8, M1).

Rules: ``experiments/phase-8-m1-audit-rules.md`` (A1 to A3) and its addenda 1 (B1, B3), 2 (D1) and 3 (E1).
Nothing here prints, logs or writes a file.

- **Dates.** Every request carries both dates, 2006-01-01 and 2025-11-30 (A2.1); idea 2-7 of Phase 9 asks from an earlier ``start``. Any row, dividend or split after the last
  date raises ``LateData`` (A2.2). The dates of an answer are looked at before anything else in it (D1.2), so a late one is
  never hidden by another error.
- **Key.** It travels only in the ``Authorization`` header, and only to Tiingo. No message contains it.
- **Errors.** ``FundsError`` says the source, the fund and the type of error or the HTTP code. It never carries the
  answer, a value, or the original exception, because some exceptions keep the whole answer inside.
- **Yahoo (A2.6).** Its answer always brings the current price of the fund, which belongs to the holdout dates.
  ``strip_yahoo`` copies only the allowed fields into a new object, and the answer itself never leaves ``fetch_yahoo``.
- **Tiingo.** Its adjusted close is dropped inside ``fetch_tiingo_prices``. Only ``scaled_adjusted_close`` leaves (E1.1).

Dates of Yahoo are Unix seconds. They are turned into the date of New York and stored at 00:00 UTC of that date (PF2).
"""

from __future__ import annotations

import io
import re
import traceback
from pathlib import Path

import pandas as pd

from src.fund_audit import END, PRICES, START, complete_days, iso, scaled_adjusted_close
from src.validation import assert_no_holdout

TIINGO_PRICES = "https://api.tiingo.com/tiingo/daily/{fund}/prices"
TIINGO_META = "https://api.tiingo.com/tiingo/daily/{fund}"
YAHOO_CHART = "https://query1.finance.yahoo.com/v8/finance/chart/{fund}"
FRED_CSV = "https://fred.stlouisfed.org/graph/fredgraph.csv"
RATE_SERIES = "DGS3MO"
KEY_NAME = "TIINGO_API_KEY"
REPO_ROOT = Path(__file__).resolve().parents[2]
TIMEOUT_S = 60
NEW_YORK = "America/New_York"
# Only Yahoo gets it. FRED and Tiingo get the normal identification of requests, which names neither the owner nor the
# project. Test of the owner (2026-12-24, FRED, UNRATE): Mozilla/5.0, no answer in 20 s, 2 of 2; requests, HTTP 200, 2 of 2.
YAHOO_HEADERS = {"User-Agent": "Mozilla/5.0"}


class FundsError(RuntimeError):
    """A technical failure. Its message is safe to print and to log."""


class NoRows(FundsError):
    """A well-formed answer without any row: the extreme case of an incomplete answer (B1)."""


class LateData(RuntimeError):
    """Something dated after 2025-11-30 arrived (A2.2). Its message has dates only."""


# --- key ----------------------------------------------------------------------------------------------

def read_env_key(path: Path, name: str = KEY_NAME) -> str:
    """The value of ``name`` in a ``.env`` file (lines ``NAME=value``). No error shows any content of the file."""
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as error:
        problem = type(error).__name__
    else:
        problem = None
    if problem:
        raise FundsError(f"the .env file cannot be read ({problem})")
    values = []
    for line in text.splitlines():
        left, eq, right = line.strip().removeprefix("export ").partition("=")
        if eq and left.strip() == name:
            values.append(right.strip().strip("\"'"))
    if len(values) != 1 or not re.fullmatch(r"[A-Za-z0-9_\-]+", values[0]):
        raise FundsError(f"{name} must appear once in the .env file, with a value of letters, digits, - or _")
    return values[0]


# --- requests -----------------------------------------------------------------------------------------

def error_place(error: BaseException) -> str:
    """Type of an error and the line of this repository where it happened. Never its text, which may hold data."""
    place = ""
    for frame in traceback.extract_tb(error.__traceback__):
        if Path(frame.filename).is_relative_to(REPO_ROOT / "src") or Path(frame.filename).parent == REPO_ROOT / "scripts":
            place = f" at {Path(frame.filename).name}:{frame.lineno}"
    return type(error).__name__ + place


def guarded(what: str, work):
    """Run ``work()``. Any error becomes a ``FundsError`` that has only its type and its place in our code.

    The new error is raised outside the ``except`` block, so the original one is not attached to it.
    """
    try:
        return work()
    except (FundsError, LateData) as error:
        safe = error
    except Exception as error:                                          # noqa: BLE001 (its text may hold data)
        safe = FundsError(f"{what}: {error_place(error)}")
    safe.__context__ = safe.__cause__ = None
    safe.__traceback__ = None
    raise safe


def _get(session, what: str, url: str, params: dict, headers: dict):
    """GET without following redirects (the key must not travel elsewhere). Only the HTTP code is reported.

    ``headers``: what the source adds to the ones of ``requests``; nothing is added here.
    """
    response = session.get(url, params=params, headers=headers, timeout=TIMEOUT_S, allow_redirects=False)
    if response.status_code != 200:
        raise FundsError(f"{what}: HTTP {int(response.status_code)}")
    return response


def _tiingo_get(session, what, url, key, start=START):
    params = {"startDate": iso(start), "endDate": iso(END), "format": "json"}
    return _get(session, what, url, params, {"Authorization": f"Token {key}"}).json()


# --- checks on dates ----------------------------------------------------------------------------------

def check_dates(what: str, index: pd.DatetimeIndex, start: pd.Timestamp = START) -> None:
    """Every date must be inside the window that was asked for."""
    if len(index) and index.max() > END:
        raise LateData(f"{what}: {int((index > END).sum())} date(s) after {iso(END)}")
    assert_no_holdout(index, require_dev=True)
    if len(index) and index.min() < start:
        raise FundsError(f"{what}: date(s) before {iso(start)}")


def _refuse_late(what: str, late: int, unreadable: int = 0) -> None:
    """D1.2: a late date wins over anything else; then, a date that cannot be read is a technical failure."""
    if late:
        raise LateData(f"{what}: {late} date(s) after {iso(END)}")
    if unreadable:
        raise FundsError(f"{what}: {unreadable} date(s) cannot be read")


def look_for_late_days(what: str, values) -> None:
    """D1.2 for dates written as text (Tiingo and FRED). An hour in the date does not matter here."""
    days = pd.to_datetime(pd.Series(list(values), dtype=object), utc=True, errors="coerce", format="ISO8601")
    _refuse_late(what, int((days.dt.normalize() > END).sum()), int(days.isna().sum()))


def look_for_late_seconds(what: str, answer: dict) -> None:
    """D1.2 for a whole answer of Yahoo: its rows and its events of any kind, before the symbol or anything else.

    The descriptive block is not looked at: its times always belong to today (A2.6).
    """
    late_from = (pd.Timestamp(iso(END), tz=NEW_YORK) + pd.Timedelta(days=1)).timestamp()
    late = unreadable = 0
    for result in answer["chart"]["result"] or []:
        groups = [result.get("timestamp") or []]
        for events in (result.get("events") or {}).values():
            events = events.values() if isinstance(events, dict) else events or []
            groups.append([e.get("date") if isinstance(e, dict) else None for e in events])
        for value in (v for group in groups for v in group):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value:
                unreadable += 1
            elif value >= late_from:
                late += 1
    _refuse_late(what, late, unreadable)


def _utc_days(values) -> pd.DatetimeIndex:
    index = pd.DatetimeIndex(pd.to_datetime(list(values), utc=True), name="date").as_unit("ns")
    if index.hasnans or not (index == index.normalize()).all():
        raise FundsError("a date is empty or has an hour")
    return index


def new_york_days(seconds) -> pd.DatetimeIndex:
    """Unix seconds to the date of New York, stored at 00:00 UTC of that date."""
    local = pd.DatetimeIndex(pd.to_datetime(list(seconds), unit="s", utc=True)).tz_convert(NEW_YORK)
    return pd.DatetimeIndex(local.tz_localize(None).normalize().tz_localize("UTC"), name="date").as_unit("ns")


# --- Tiingo -------------------------------------------------------------------------------------------

def parse_tiingo(rows: list, start: pd.Timestamp = START) -> tuple[pd.DataFrame, pd.Series, pd.DatetimeIndex]:
    """``(table, scaled, complete)``: raw rows with dividends and splits; ``scaled_adjusted_close``; and the days that count
    in B1, which need a valid adjusted close too (D1.1)."""
    if not isinstance(rows, list):
        raise FundsError("Tiingo rows: the answer is not a list")
    if not rows:
        raise NoRows("no rows")
    look_for_late_days("Tiingo rows", [r.get("date") if isinstance(r, dict) else None for r in rows])
    raw = pd.DataFrame(rows)
    index = _utc_days(raw["date"])
    check_dates("Tiingo rows", index, start)
    names = {**{c: c for c in PRICES}, "volume": "volume", "divCash": "dividend", "splitFactor": "split"}
    table = pd.DataFrame({new: pd.to_numeric(raw[old]).to_numpy(dtype=float) for old, new in names.items()}, index=index)
    adjusted = pd.Series(pd.to_numeric(raw["adjClose"]).to_numpy(dtype=float), index=index)
    order = index.argsort(kind="stable")
    table, adjusted = table.iloc[order], adjusted.iloc[order]
    scaled = scaled_adjusted_close(adjusted)
    return table, scaled, complete_days(table).intersection(scaled.dropna().index)


def fetch_tiingo_prices(session, fund: str, key: str, start: pd.Timestamp = START) -> tuple[pd.DataFrame, pd.Series, pd.DatetimeIndex]:
    what = f"Tiingo prices {fund}"
    return guarded(what, lambda: parse_tiingo(_tiingo_get(session, what, TIINGO_PRICES.format(fund=fund), key, start), start))


def fetch_tiingo_meta(session, fund: str, key: str) -> dict:
    """Ticker and name (check C1). The rest of the card, which has later dates, is dropped."""
    what = f"Tiingo fund card {fund}"

    def work():
        card = _tiingo_get(session, what, TIINGO_META.format(fund=fund), key)
        return {"ticker": str(card["ticker"]), "name": str(card["name"])}
    return guarded(what, work)


# --- Yahoo --------------------------------------------------------------------------------------------

def strip_yahoo(answer: dict) -> dict:
    """A new object with the allowed fields only (A2.6): symbol and currency, dates, the four raw series and the volume,
    and the dividends and splits. Of any other kind of event, only the dates (D1.5). The rest of the descriptive block and
    the adjusted close are not even read."""
    (result,) = answer["chart"]["result"]
    if not result.get("timestamp"):                                     # Yahoo leaves the list out if it has no rows
        raise NoRows("no rows")
    (quote,) = result["indicators"]["quote"]
    events = result.get("events") or {}
    return {
        "symbol": str(result["meta"]["symbol"]), "currency": str(result["meta"]["currency"]),
        "timestamp": list(result["timestamp"]), **{c: list(quote[c]) for c in PRICES + ["volume"]},
        "dividends": [(e["date"], e["amount"]) for e in (events.get("dividends") or {}).values()],
        "splits": [(e["date"], e["numerator"], e["denominator"]) for e in (events.get("splits") or {}).values()],
        "other": {re.sub(r"[^A-Za-z]", "", str(kind))[:40] or "unnamed": [e["date"] for e in found.values()]
                  for kind, found in events.items() if kind not in ("dividends", "splits") and found},
    }


def parse_yahoo(clean: dict, fund: str, start: pd.Timestamp = START) -> tuple[pd.DataFrame, dict]:
    """``(table, events)`` from the output of ``strip_yahoo``, in the units of today (Yahoo undoes nothing)."""
    if clean["symbol"].upper() != fund or clean["currency"] != "USD":
        raise FundsError("the symbol or the currency is not the expected one")
    index = new_york_days(clean["timestamp"])
    check_dates("Yahoo rows", index, start)
    table = pd.DataFrame({c: pd.to_numeric(pd.Series(clean[c], dtype=object)).to_numpy(dtype=float)
                          for c in PRICES + ["volume"]}, index=index).sort_index(kind="stable")
    events: dict = {}
    for kind in ("dividends", "splits"):
        days = new_york_days([e[0] for e in clean[kind]]) if clean[kind] else []
        if len(days):
            check_dates(f"Yahoo {kind}", days, start)
        for when, e in zip(days, clean[kind]):
            dividend, split = events.get(when, (0.0, 1.0))
            if kind == "dividends":
                dividend += float(e[1])
            else:
                split *= float(e[1]) / float(e[2])
            if not (0 <= dividend < float("inf") and 0 < split < float("inf")):
                raise FundsError("a dividend or a split is not a valid number")
            events[when] = (dividend, split)
    return table, events


def fetch_yahoo(session, fund: str, start: pd.Timestamp = START) -> tuple[pd.DataFrame, dict, dict]:
    """``(table, events, facts)``. ``facts``: symbol, currency and ``other_events``, ``{kind: [dates]}`` (D1.5).
    The whole answer lives only in ``work``."""
    what = f"Yahoo {fund}"
    params = {"period1": int(start.timestamp()), "period2": int(END.timestamp()), "interval": "1d",
              "events": "div,splits", "includePrePost": "false"}

    def work():
        answer = _get(session, what, YAHOO_CHART.format(fund=fund), params, YAHOO_HEADERS).json()
        look_for_late_seconds(what, answer)
        clean = strip_yahoo(answer)
        del answer
        table, events = parse_yahoo(clean, fund, start)
        other = {}
        for kind, seconds in clean["other"].items():
            days = new_york_days(seconds)
            check_dates(f"{what}, other events", days, start)
            other[kind] = sorted(iso(d) for d in days)
        return table, events, {"symbol": clean["symbol"], "currency": clean["currency"], "other_events": other}
    return guarded(what, work)


# --- FRED ---------------------------------------------------------------------------------------------

def parse_fred(text: str) -> pd.Series:
    """DGS3MO in percent. An empty value or a dot is a day without publication and stays empty (A9)."""
    first_column = [line.split(",")[0].strip().strip('"') for line in text.splitlines() if line.strip()]
    look_for_late_days("FRED rows", [x for x in first_column if re.match(r"\d", x)])      # before the header (D1.2)
    raw = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)
    if raw.shape[1] != 2 or raw.columns[1] != RATE_SERIES:
        raise FundsError("the table is not the expected one")
    if raw.empty:
        raise NoRows("no rows")
    index = _utc_days(raw.iloc[:, 0])
    check_dates("FRED rows", index)
    if not (index.is_unique and index.is_monotonic_increasing):
        raise FundsError("the dates are repeated or not sorted")
    values = raw[RATE_SERIES].str.strip().replace({"": None, ".": None})
    return pd.Series(pd.to_numeric(values).to_numpy(dtype=float), index=index, name=RATE_SERIES)


def fetch_fred(session) -> pd.Series:
    what = f"FRED {RATE_SERIES}"
    params = {"id": RATE_SERIES, "cosd": iso(START), "coed": iso(END)}
    return guarded(what, lambda: parse_fred(_get(session, what, FRED_CSV, params, {}).text))
