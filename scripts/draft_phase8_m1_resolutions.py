"""Writes a draft of the resolutions of Phase 8, M1, from the records of the issuers. No network, no price, no amount of Tiingo
or Yahoo.

Rules: addendum 9 (M2 to M6), addendum 10 (N1, N4 and N6), addendum 11 (P2) and A8 of the rules. It reads two
files of ``experiments/phase-8-m1-audit/``:

- ``results.json``, of the last audit: only the cases that wait for an issuer (``doubtful``) and
  the years already checked;
- ``issuer-payments.json``: the payments of SPY, EFA, EEM and IEF (``scripts/import_phase8_m1_issuers.py``).

It writes ``resolutions-draft.json`` in the same folder, in the format that the audit asks for (``src/fund_audit.py``), with only what
has a record:

- every year of those four funds, from 2006 to 2025 (N1), and their gaps, if the table of the issuer covers all the dates. A gap
  with a payment inside is not confirmed: the draft says it and adds nothing;
- every year of DBC from 2006 to 2022 (P2), with how many decimals its document gives for each amount;
- the pending cases of DBC, GLD and VNQ and the split of EEM, whose records are written here with their source. Claude read them
  in a chat with the owner, and this program does not open them.

The screen says where the payments of the issuer are in each gap, on an edge or inside, and which cases stay without a record.
Nothing is completed or guessed. ``resolutions.json`` is not touched: the owner reads the draft, adds what is missing and commits it
(M6). A draft that was changed by hand is not overwritten.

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
WRITTEN = "2026-12-24"                                                  # the day of addendum 9 and of its records
WRITTEN_10 = "2026-12-25"                                               # the day of addenda 10 and 11 and of their records
GAP = re.compile(r"long gap without payments since (\d{4}-\d{2}-\d{2})")

SPLIT_SOURCE = ("Factor: letter of iShares, Inc. to the SEC, 2008-10-27, "
                "https://sec.gov/Archives/edgar/data/930667/000119312508216881/0001193125-08-216881.txt. "
                "Day: notice 08-158 of CME Clearing")
SEC = "https://www.sec.gov/Archives/edgar/data/"
DBC_2008 = f"10-K of 2008, {SEC}1328237/000119312509035871/d10k.htm"
DBC_2010 = f"10-K of 2010, {SEC}1328237/000119312511049988/d10k.htm"
DBC_2013 = f"10-K of 2013, {SEC}1328237/000119312514080467/d643148d10k.htm"
DBC_2018 = f"10-K of 2018, {SEC}1328237/000156459019005072/dbc-10k_20181231.htm"
DBC_2020 = f"10-K of 2020, {SEC}1328237/000156459021009012/dbc-10k_20201231.htm"
DBC_2022 = f"10-K of 2022, {SEC}1328237/000156459023002358/dbc-10k_20221231.htm"

# P2. The years of DBC with a payment: {year: (amount, with the decimals of the document; record date; source)}
DBC_PAID = {2006: ("0.61", "2006-12-20", DBC_2008), 2007: ("0.76", "2007-12-19", DBC_2008), 2008: ("0.34", "2008-12-17", DBC_2008),
            2018: ("0.18853", "2018-12-26", DBC_2018), 2019: ("0.25383", "2019-12-24", DBC_2020),
            2022: ("0.14467", "2022-12-20", DBC_2022)}
# P2. The years for which its reports say that nothing was paid: {year: source}
DBC_NOTHING = ({y: DBC_2010 for y in (2009, 2010)} | {y: DBC_2013 for y in (2011, 2012, 2013)}
               | {y: DBC_2018 for y in (2014, 2015, 2016, 2017)} | {2020: DBC_2020, 2021: DBC_2022})
DBC_ONLY_ONE = "The report of 2022 describes one distribution that year, and it does not say expressly that it was the only one"

# The two long gaps of DBC: {(from, to): (record dates that give an edge, what the records say, source)}
DBC_GAPS = {
    ("2008-12-15", "2018-12-24"): (
        {"2018-12-24": "2018-12-26"},
        "The records show no distribution from 2009 to 2017. The one of 2018 has the record date 2018-12-26, which gives the ex-date "
        "2018-12-24 (M3)",
        f"{DBC_2010}; {DBC_2013}; {DBC_2018}"),
    ("2019-12-23", "2022-12-19"): (
        {"2019-12-23": "2019-12-24", "2022-12-19": "2022-12-20"},
        "The records show no distribution in 2020 and 2021. The one of 2019 has the record date 2019-12-24 and the one of 2022 has "
        f"2022-12-20, which give the ex-dates 2019-12-23 and 2022-12-19 (M3). {DBC_ONLY_ONE}",
        f"{DBC_2020}; {DBC_2022}"),
}
# M5 and N4: {year: (fiscal years read, source)}
GLD_YEARS = {
    "2008": ([["2007-10-01", "2008-09-30"], ["2008-10-01", "2009-09-30"]],
             f"10-K of 2009, {SEC}1222333/000095012309066100/y02316e10vk.htm"),
    "2020": ([["2019-10-01", "2020-09-30"], ["2020-10-01", "2021-09-30"]],
             f"10-K of 2020, {SEC}1222333/000119312520301561/d74464d10k.htm; "
             f"10-K of 2021, {SEC}1222333/000119312521340496/d121499d10k.htm"),
}
# M4: {year: (totals of its fiscal years in USD per ETF share, source)}
VNQ_TOTALS = {
    "2008": ([("2007-02-01", "2008-01-31", 3.111), ("2008-02-01", "2009-01-31", 3.000)],
             f'N-CSR of January 2012, "ETF Shares", {SEC}734383/000093247112004007/specialized_final.htm'),
    "2020": ([("2019-02-01", "2020-01-31", 3.144), ("2020-02-01", "2021-01-31", 3.334)],
             f'N-CSR of January 2022, "ETF Shares", {SEC}734383/000110465922040752/tm228084d2_ncsr.htm'),
}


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


def new_years(results: dict) -> list[dict]:
    """N1 and P2: the years of the four funds and of DBC that no audit asked for yet, as cases. Not the ones that are already checked."""
    asked = {(c["fund"], c["date"]) for c in pending(results)}
    return [{"fund": f, "date": str(y), "what": "issuer", "why": fa.NOT_CHECKED} for f in (*fa.EVERY_YEAR_FUNDS, fa.ROUNDED_FUND)
            if f in results["funds"]
            for y in fa.issuer_years(f) if (f, str(y)) not in asked and y not in results["funds"][f].get("issuer_years_checked", [])]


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

    def covers_year(self, year: int) -> bool:
        """2025 is complete with the payments until 2025-11-30 (N1). The table must have one of that year."""
        end = min(fa.day(f"{year}-12-31"), fa.END)
        return self.covers(fa.day(f"{year}-01-01"), end) or year == fa.END.year == self.last.year

    def between(self, a, b) -> list:
        """Payments strictly between two dates, as the audit looks at a gap (E2.6)."""
        return [d for d, _ in self.payments if a < d < b]


def issuer(reason: str, source: str, decided_on: str = WRITTEN) -> dict:
    return {"decided_on": decided_on, "by": "issuer", "reason": reason, "source": source}


def resolve(case: dict, table: Table | None) -> tuple[str, list[dict]] | str:
    """``(list, entries)`` of a case, or why it stays without a record."""
    fund, date, why = case["fund"], case["date"], case["why"]
    if case["what"] == "issuer" and why == fa.NOT_CHECKED:
        year = {"fund": fund, "year": int(date)}
        if fund == fa.ROUNDED_FUND and int(date) in DBC_PAID:           # P2
            amount, record, source = DBC_PAID[int(date)]
            paid = {"date": ex_date(record), "amount": float(amount), "decimals": len(amount.split(".")[1])}
            return "issuer_years", [year | {"payments": [paid]} | issuer(
                f"The record gives the record date, {record}. The ex-date is derived from it (M3)"
                + (f". {DBC_ONLY_ONE}" if date == "2022" else ""), source, WRITTEN_10)]
        if fund == fa.ROUNDED_FUND and int(date) in DBC_NOTHING:
            return "issuer_years", [year | {"payments": []} | issuer(
                f"The record says that nothing was distributed in {date}", DBC_NOTHING[int(date)], WRITTEN_10)]
        if fund == fa.NO_PAYMENT_FUND and date in GLD_YEARS:
            fiscal, source = GLD_YEARS[date]
            return "issuer_years", [year | {"payments": [], "fiscal_years": fiscal} | issuer(
                f"No payment in the fiscal years ended {' and '.join(b for _, b in fiscal)} (M5)", source, WRITTEN_10)]
        if fund == fa.TOTALS_FUND and date in VNQ_TOTALS:
            totals, source = VNQ_TOTALS[date]
            return "issuer_totals", [{"fund": fund, "from": a, "to": b, "total": total} | issuer(
                "Total distributed by one ETF share in the fiscal year (M4)", source, WRITTEN_10) for a, b, total in totals]
        if table is None:
            return "no record"
        if not table.covers_year(int(date)):
            return "the table of the issuer does not cover the whole year"
        paid = [{"date": fa.iso(d), "amount": v} for d, v in table.payments if d.year == int(date)]
        units = (" The amounts are as the table shows them: the audit decides their units before the split (M2 and P1)"
                 if fund == fa.UNITS_FUND else "")
        until = f" until {fa.iso(fa.END)}" if int(date) == fa.END.year else ""
        return "issuer_years", [year | {"payments": paid} | issuer(
            f"All the payments of that year{until} in the table of distributions of the issuer.{units}", table.source, table.decided_on)]
    if case["what"] == "event" and (gap := GAP.fullmatch(why)):
        a, b = fa.day(gap.group(1)), fa.day(date)
        if fund == "DBC" and (gap.group(1), date) in DBC_GAPS:
            edges, reason, source = DBC_GAPS[gap.group(1), date]
            if any(ex_date(record) != edge for edge, record in edges.items()):
                raise DraftError("a record date of DBC does not give the edge of its gap")
            return "gaps", [{"fund": fund, "from": gap.group(1), "to": date} | issuer(reason, source, WRITTEN_10)]
        if table is None:
            return "no record"
        if not table.covers(a, b):
            return "the table of the issuer does not cover those dates"
        if inside := table.between(a, b):
            return f"the issuer has {len(inside)} payment(s) inside: {', '.join(map(fa.iso, inside))}. It is not an empty gap (A8)"
        return "gaps", [{"fund": fund, "from": fa.iso(a), "to": date} | issuer(
            "The table of distributions of the issuer covers those dates and has no payment between them", table.source, table.decided_on)]
    if (fund, date, why) == (fa.UNITS_FUND, fa.iso(fa.UNITS_SPLIT_DAY), "the splits differ"):
        if table is None:                                               # N6: an event needs a dividend, and not even a 0 is written
            return "the file of the issuer is missing, so nothing is said about its dividend that day (N6)"
        if not table.covers(fa.UNITS_SPLIT_DAY, fa.UNITS_SPLIT_DAY):
            return "the table of the issuer does not cover that day"
        if any(d == fa.UNITS_SPLIT_DAY for d, _ in table.payments):
            return "the issuer has a payment on the day of the split"
        return "events", [{"fund": fund, "date": date, "dividend": 0, "split": fa.UNITS_FACTOR, "cause": "sources differ"} | issuer(
            "Split of 3 for 1. The issuer gives the factor and the month. The day comes from the notice of CME Clearing and is the one of "
            "both sources (N6). The table of distributions of the issuer has no payment that day",
            f"{SPLIT_SOURCE}. Dividend: {table.source}", WRITTEN_10)]
    return "this draft has no record for it"


def look_at_the_gap(case: dict, table: Table | None) -> str | None:
    """N1: where the payments of the issuer are in a long gap. None if the case is not a gap or there is no table."""
    if table is None or not (gap := GAP.fullmatch(case["why"])):
        return None
    a, b = fa.day(gap.group(1)), fa.day(case["date"])
    paid, first = {d for d, _ in table.payments}, fa.expected_sessions()[0]
    some = lambda days: ", ".join(map(fa.iso, days)) or "none"          # noqa: E731
    lacks = [d for d in (a, b) if d not in paid and d != first]         # nobody expects a payment on the first session
    return (f"{case['fund']}, gap from {fa.iso(a)} to {fa.iso(b)}: payments of the issuer on an edge: "
            f"{some([d for d in (a, b) if d in paid])}; inside: {some(table.between(a, b))}"
            + (f". WARNING: the issuer has no payment on the edge {some(lacks)}" if lacks else ""))


def make_draft(results: dict, payments: dict) -> tuple[dict, list[str], list[str]]:
    """``(draft, cases without a record, where the payments are in each gap)``."""
    tables = {f: Table(x) for f, x in payments["funds"].items()}
    draft: dict = {k: [] for k in fa.RESOLUTION_KEYS}
    left, gaps = [], []
    for case in pending(results) + new_years(results):
        table = tables.get(case["fund"])
        gaps += [line] if (line := look_at_the_gap(case, table)) else []
        found = resolve(case, table)
        if isinstance(found, str):
            left.append(f"{case['fund']} {case['date']}, {case['why']}: {found}")
        else:
            draft[found[0]].extend(found[1])
    fa.read_resolutions(draft)                                          # the format that the audit asks for
    return draft, left, gaps


def main(*, folder: Path = FOLDER) -> int:
    try:
        for name in (RESULTS, PAYMENTS):
            if not (folder / name).exists():
                raise DraftError(f"there is no {name}")
        results, payments = (json.loads((folder / n).read_text(encoding="utf-8")) for n in (RESULTS, PAYMENTS))
        draft, left, gaps = make_draft(results, payments)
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
    print(f"Draft written in {DRAFT}. It has the pending cases and the years of N1 and P2, not what resolutions.json already has.")
    for kind, entries in draft.items():
        for e in entries:
            print(f"  {kind}: {e['fund']} {e.get('year') or e.get('date') or e['from'] + ' to ' + e['to']}")
    print(f"\nLong gaps in the tables of the issuers: {len(gaps)}")
    for line in gaps:
        print(f"  {line}")
    print(f"\nCases that stay without a record: {len(left)}")
    for line in left:
        print(f"  {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
