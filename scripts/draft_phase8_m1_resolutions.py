"""Writes a draft of the resolutions of Phase 8, M1, from the records of the issuers. No network, no price, no amount of Tiingo
or Yahoo.

Rules: addendum 9 (M2, M3 and M6) and A8 of the rules. It reads two files of ``experiments/phase-8-m1-audit/``:

- ``results.json``, of the last audit: only the cases that wait for an issuer (``doubtful``);
- ``issuer-payments.json``: the payments of SPY, EFA, EEM and IEF (``scripts/import_phase8_m1_issuers.py``).

It writes ``resolutions-draft.json`` in the same folder, in the format that the audit asks for (``src/fund_audit.py``), with only the
pending cases that have a record:

- a year, or a gap, of those four funds, if the table of the issuer covers all its dates. A gap with a payment inside is not
  confirmed: the draft says it and adds nothing;
- the split of EEM and the two years of DBC, whose records are written here with their source.

The screen says which pending cases stay without a record. Nothing is completed or guessed. ``resolutions.json`` is not touched: the
owner reads the draft, adds what is missing and commits it (M6). A draft that was changed by hand is not overwritten.

Usage (repo root)::

    .venv\\Scripts\\python.exe -X utf8 scripts/draft_phase8_m1_resolutions.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src import fund_audit as fa  # noqa: E402
from src.data.funds import error_place  # noqa: E402

FOLDER = REPO_ROOT / "experiments" / "phase-8-m1-audit"
PAYMENTS, RESULTS, DRAFT = "issuer-payments.json", "results.json", "resolutions-draft.json"
WRITTEN = "2026-12-24"                                                  # the day of addendum 9 and of the records below
GAP = re.compile(r"long gap without payments since (\d{4}-\d{2}-\d{2})")

SPLIT_SOURCE = ("Factor: letter of iShares, Inc. to the SEC, 2008-10-27, "
                "https://sec.gov/Archives/edgar/data/930667/000119312508216881/0001193125-08-216881.txt. "
                "Day: notice 08-158 of CME Clearing")
DBC_2008_RECORD_DATE = "2008-12-17"
DBC_2008 = "10-K of 2008, https://www.sec.gov/Archives/edgar/data/1328237/000119312509035871/d10k.htm"
DBC_2020 = "10-K of 2020, https://www.sec.gov/Archives/edgar/data/1328237/000156459021009012/dbc-10k_20201231.htm"


class DraftError(ValueError):
    """The draft cannot be written. Its text has no amount."""


def ex_date(record: str) -> str:
    """M3: the ex-date derived from the record date, in sessions before it: two until 2017-09-04, one until 2024-05-27, and
    none from 2024-05-28."""
    when, sessions = fa.day(record), fa.expected_sessions()
    if when not in sessions:
        raise DraftError("the record date is not a session")
    back = 2 if when <= fa.day("2017-09-04") else 1 if when <= fa.day("2024-05-27") else 0
    return fa.iso(sessions[sessions.get_loc(when) - back])


def pending(results: dict) -> list[dict]:
    """The cases that wait for an issuer. The prices and the names are of others (D2.1)."""
    return [{"fund": f} | d for f, r in results["funds"].items() for d in r["doubtful"] if d["what"] in ("event", "issuer")]


class Table:
    """The payments of one fund in the table of its issuer, and the dates that the table covers."""

    def __init__(self, facts: dict):
        self.payments = [(fa.day(p["ex_date"]), float(p["amount"])) for p in facts["payments"]]
        dates = [d for d, _ in self.payments]
        self.first = fa.START if facts["rows_before_2006"] else min(dates)
        self.last = max(dates)                                          # after it, nobody knows if the table goes on
        self.source = f"{facts['address']} (file of {facts['received_utc']}, sha256 {facts['sha256']})"
        self.decided_on = facts["received_utc"][:10]

    def covers(self, a, b) -> bool:
        return self.first <= a and b <= self.last

    def between(self, a, b) -> list:
        """Payments strictly between two dates, as the audit looks at a gap (E2.6)."""
        return [d for d, _ in self.payments if a < d < b]


def issuer(reason: str, source: str, decided_on: str = WRITTEN) -> dict:
    return {"decided_on": decided_on, "by": "issuer", "reason": reason, "source": source}


def resolve(case: dict, table: Table | None) -> tuple[str, dict] | str:
    """``(list, entry)`` of a pending case, or why it stays without a record."""
    fund, date, why = case["fund"], case["date"], case["why"]
    if case["what"] == "issuer" and why == fa.NOT_CHECKED:
        year = {"fund": fund, "year": int(date)}
        if (fund, date) == ("DBC", "2008"):
            when = ex_date(DBC_2008_RECORD_DATE)
            return "issuer_years", year | {"payments": [{"date": when, "amount": 0.34}]} | issuer(
                f"The record gives the record date, {DBC_2008_RECORD_DATE}. The ex-date is derived from it (M3)", DBC_2008)
        if (fund, date) == ("DBC", "2020"):
            return "issuer_years", year | {"payments": []} | issuer("The record says that nothing was distributed in 2020", DBC_2020)
        if table is None:
            return "no record"
        if not table.covers(fa.day(f"{date}-01-01"), fa.day(f"{date}-12-31")):
            return "the table of the issuer does not cover the whole year"
        paid = [{"date": fa.iso(d), "amount": v} for d, v in table.payments if d.year == int(date)]
        units = " The amounts are as the table shows them: the audit decides their units before the split (M2)" if fund == "EEM" else ""
        return "issuer_years", year | {"payments": paid} | issuer(
            f"All the payments of that year in the table of distributions of the issuer.{units}", table.source, table.decided_on)
    if case["what"] == "event" and (gap := GAP.fullmatch(why)):
        a, b = fa.day(gap.group(1)), fa.day(date)
        if table is None:
            return "no record"
        if not table.covers(a, b):
            return "the table of the issuer does not cover those dates"
        if inside := table.between(a, b):
            return f"the issuer has {len(inside)} payment(s) inside: {', '.join(map(fa.iso, inside))}. It is not an empty gap (A8)"
        return "gaps", {"fund": fund, "from": fa.iso(a), "to": date} | issuer(
            "The table of distributions of the issuer covers those dates and has no payment between them", table.source, table.decided_on)
    if (fund, date, why) == (fa.UNITS_FUND, fa.iso(fa.UNITS_SPLIT_DAY), "the splits differ"):
        if table is not None and any(d == fa.UNITS_SPLIT_DAY for d, _ in table.payments):
            return "the issuer has a payment on the day of the split"
        # "the splits differ" is the only reason, so neither source has a dividend that day: the 0 is not in dispute
        return "events", {"fund": fund, "date": date, "dividend": 0, "split": fa.UNITS_FACTOR, "cause": "sources differ"} | issuer(
            "Split of 3 for 1. No dividend is in dispute that day", SPLIT_SOURCE)
    return "this draft has no record for it"


def make_draft(results: dict, payments: dict) -> tuple[dict, list[str]]:
    """``(draft, cases without a record)``."""
    tables = {f: Table(x) for f, x in payments["funds"].items()}
    draft: dict = {k: [] for k in fa.RESOLUTION_KEYS}
    left = []
    for case in pending(results):
        found = resolve(case, tables.get(case["fund"]))
        if isinstance(found, str):
            left.append(f"{case['fund']} {case['date']}, {case['why']}: {found}")
        else:
            draft[found[0]].append(found[1])
    fa.read_resolutions(draft)                                          # the format that the audit asks for
    return draft, left


def main(*, folder: Path = FOLDER) -> int:
    try:
        for name in (RESULTS, PAYMENTS):
            if not (folder / name).exists():
                raise DraftError(f"there is no {name}")
        results, payments = (json.loads((folder / n).read_text(encoding="utf-8")) for n in (RESULTS, PAYMENTS))
        draft, left = make_draft(results, payments)
        text, path = json.dumps(draft, indent=1, allow_nan=False) + "\n", folder / DRAFT
        if path.exists() and path.read_text(encoding="utf-8") != text:
            raise DraftError(f"{DRAFT} exists and is another one: it may have changes made by hand. Move it away first")
        path.write_text(text, encoding="utf-8", newline="\n")
    except (DraftError, fa.ResolutionError) as error:
        print(f"REFUSED: {error}")
        return 2
    except Exception as error:                                          # noqa: BLE001 (a damaged file)
        print(f"STOPPED, nothing was written: {error_place(error)}")
        return 1
    print(f"Draft written in {DRAFT}. It has only pending cases, not what resolutions.json already has.")
    for kind, entries in draft.items():
        for e in entries:
            print(f"  {kind}: {e['fund']} {e.get('year') or e.get('date') or e['from'] + ' to ' + e['to']}")
    print(f"\nPending cases that stay without a record: {len(left)}")
    for line in left:
        print(f"  {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
