"""Reads the payments of SPY, EFA, EEM and IEF in the files of their issuers, that the owner downloads by hand. It never uses
the network.

Rules: ``experiments/phase-8-m1-audit-rules-addendum-9.md`` (M1) and ``...-addendum-10.md`` (N1 to N3). The owner runs it and it
guides them, fund by fund: it shows an address, waits, and takes the file that appeared in the Downloads folder after that, only if
its name ends in ``.xls``, ``.xlsx``, ``.xml`` or ``.csv``. If there is none, or more than one, it says so and asks again.
**The owner does not open the files:** they may have prices, returns and later dates.

- **What is read** is in ``src/data/issuers.py``: only the table of distributions, and of it only the rows of the fund with an
  ex-date from 2006-01-01 to 2025-11-30. On the screen: how many payments each year has, and the first date.
- **What is not recognised** is not deleted. Only its type, its number of sheets and the headers of a closed list of
  usual words are shown. Everything else is ``(text)``.
- **What is saved:** ``experiments/phase-8-m1-audit/issuer-payments.json``, with the address, the sha256, the size and the UTC time of
  each file. It is written after each fund, and then the copy of Downloads is deleted.
- **It can be interrupted,** and a fund can be left for later with ``skip``. The next run goes on. A fund that was saved is never
  read again, and a complete record is not replaced.

Usage (repo root)::

    .venv\\Scripts\\python.exe -X utf8 scripts/import_phase8_m1_issuers.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (REPO_ROOT, REPO_ROOT / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import download_phase8_m1 as dl  # noqa: E402
from import_phase8_m1_witness import sha256, write_json  # noqa: E402
from src.data import issuers  # noqa: E402
from src.data.funds import error_place  # noqa: E402
from src.data.order_book import _retry_if_locked  # noqa: E402
from src.fund_audit import END, START, iso  # noqa: E402

RECORD = "issuer-payments.json"
RULES = ["experiments/phase-8-m1-audit-rules-addendum-9.md", "experiments/phase-8-m1-audit-rules-addendum-10.md"]
ISHARES = ("https://www.blackrock.com/varnish-api/blk-one01-product-data/product-data/api/v1/get-fund-document?appType=PRODUCT_PAGE"
           "&appSubType=ISHARES&targetSite=us-ishares&locale=en_US&portfolioId={}&component=fundDownload&userType=individual")
ADDRESSES = {
    "SPY": "https://www.ssga.com/library-content/products/fund-data/etfs/us/spdr-etf-historical-distributions.xlsx",
    "EFA": ISHARES.format(239623), "EEM": ISHARES.format(239637), "IEF": ISHARES.format(239456)}
UNFINISHED = (".crdownload", ".part", ".partial", ".tmp", ".download", ".opdownload")   # a browser is still writing it
TAKEN = (".xls", ".xlsx", ".xml", ".csv")                               # N2
SKIP = "or write 'skip' to leave this fund for later"


def seen(downloads: Path) -> dict:
    """``{name: (time, size)}`` of the files of Downloads. The names only: nothing is opened."""
    out = {}
    for p in downloads.iterdir():
        try:
            if p.is_file():
                out[p.name] = (p.stat().st_mtime_ns, p.stat().st_size)
        except OSError:                                                 # it went away, or another program holds it
            continue
    return out


def take_new(downloads: Path, before: dict, ask) -> Path | None:
    """The only file that appeared, or changed, since ``before``; None if the owner skips the fund."""
    text = f"  Press Enter when the file is in Downloads, {SKIP}: "
    while True:
        answer = ask(text).strip().lower()
        text = f"  Press Enter to look again, {SKIP}: "
        if answer == "skip":
            return None
        if answer:
            print("  That was not understood, and nothing was done.")
            continue
        every = [n for n, facts in seen(downloads).items() if before.get(n) != facts]
        new = sorted(n for n in every if n.lower().endswith(TAKEN))
        if any(n.lower().endswith(UNFINISHED) for n in every):
            print("  The browser has not finished yet.")
        elif len(new) == 1 and (downloads / new[0]).stat().st_size:
            return downloads / new[0]
        else:
            print("  There is no new file yet, or it is empty." if len(new) == 1 or not every else
                  f"  The new file is not taken: its name does not end in {', '.join(TAKEN)}." if not new else
                  f"  There are {len(new)} new files ({', '.join(new)}). Leave only the right one in Downloads.")


def delete_copies(downloads: Path, facts: list[dict]) -> int:
    """Deletes from Downloads the very files of ``facts``. Only files of those types and sizes are opened, to compare their sha256.
    Returns how many could not be deleted."""
    wanted, left = {(f["bytes"], f["sha256"]) for f in facts}, 0
    sizes = {size for size, _ in wanted}
    for name, (_, size) in seen(downloads).items():
        path = downloads / name
        try:
            if name.lower().endswith(TAKEN) and size in sizes and (size, sha256(path.read_bytes())) in wanted:
                _retry_if_locked(path.unlink)
        except OSError:
            left += 1
    return left


def show(fund: str, found: dict) -> None:
    years: dict = {}
    for p in found["payments"]:
        years[p["ex_date"][:4]] = years.get(p["ex_date"][:4], 0) + 1
    print(f"  Received: {fund}, {len(found['payments'])} payments. First ex-date: {found['payments'][0]['ex_date']}")
    print("  Payments of each year: " + ", ".join(f"{y}: {n}" for y, n in sorted(years.items())))


def receive(state: dict, path: Path, downloads: Path, commit: str, ask) -> None:
    for number, fund in enumerate(issuers.ISSUERS, start=1):
        if fund in state["funds"]:
            print(f"[{number}/{len(issuers.ISSUERS)}] {fund}: already saved")
            continue
        while True:
            print(f"\n[{number}/{len(issuers.ISSUERS)}] {fund}. Open this address in your browser, and do not open the file:")
            before = seen(downloads)
            print(f"  {ADDRESSES[fund]}")
            source = take_new(downloads, before, ask)
            if source is None:
                print(f"  {fund} is left for later.")
                break
            facts = {"address": ADDRESSES[fund], "received_utc": dl.utc_now(), "commit": commit}
            try:
                blob = source.read_bytes()
            except OSError:
                print("  The file cannot be opened: another program may hold it. Download it again.")
                continue
            facts |= {"sha256": sha256(blob), "bytes": len(blob)}
            try:
                found = issuers.read_payments(blob, fund)
            except Exception as error:                                  # noqa: BLE001 (its text may hold prices)
                known = isinstance(error, issuers.IssuerError)
                why = str(error) if known else f"it cannot be read ({error_place(error)})"
                state["refused"].append({"fund": fund} | facts | {"why": why})
                write_json(path, state)
                print(f"  NOT SAVED: {why}.\n  The file stays in Downloads. Do not open it. What it has:")
                for line in error.structure if known else []:
                    print(f"    {line}")
                continue
            state["funds"][fund] = facts | found
            write_json(path, state)                                     # first the rows, and then the copy goes
            show(fund, found)
            if delete_copies(downloads, [facts]):
                print("  Its copy could not be deleted from Downloads. Delete it by hand, without opening it.")
            break


def main(*, out: Path | None = None, downloads: Path | None = None, ask=input) -> int:
    downloads = Path.home() / "Downloads" if downloads is None else downloads
    out = REPO_ROOT / "experiments" / "phase-8-m1-audit" if out is None else out
    path = out / RECORD
    try:
        commit = dl.code_commit()
        if not downloads.is_dir():
            raise dl.Refused("the Downloads folder was not found")
        state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {
            "rules": RULES, "started_utc": dl.utc_now(), "finished_utc": None, "window": [iso(START), iso(END)],
            "funds": {}, "refused": []}
        delete_copies(downloads, list(state["funds"].values()))         # those of a run that was interrupted
        if state["finished_utc"]:
            raise dl.Refused(f"{RECORD} is complete, and a complete record is not replaced (M1)")
        receive(state, path, downloads, commit, ask)
        missing = [f for f in issuers.ISSUERS if f not in state["funds"]]
        if missing:
            print(f"\nNot complete yet: {', '.join(missing)}. Run the same command again to go on.")
        else:
            state["finished_utc"] = dl.utc_now()
            write_json(path, state)
            print(f"\nComplete: the payments of {len(state['funds'])} funds are in {RECORD}. Commit it before the draft is used.")
        refused = {(f["bytes"], f["sha256"]) for f in state["refused"]}
        left = sum(1 for n, (_, size) in seen(downloads).items()
                   if size in {b for b, _ in refused} and (size, sha256((downloads / n).read_bytes())) in refused)
        if left:
            print(f"Files that were not recognised and are still in Downloads: {left}. They are never kept or committed (M1): delete "
                  "them by hand when they are no longer needed.")
        return 1 if missing else 0
    except dl.Refused as error:
        print(f"REFUSED: {error}")
        return 2
    except (KeyboardInterrupt, EOFError):
        print("\nInterrupted. What was saved is kept: run the same command again to go on.")
        return 1
    except Exception as error:                                          # noqa: BLE001 (its text may hold prices)
        print(f"STOPPED: {error_place(error)}. What was saved is kept.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
