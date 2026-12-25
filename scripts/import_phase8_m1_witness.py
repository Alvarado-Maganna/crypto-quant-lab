"""Receives the files of the third witness of Phase 8, M1, that the owner downloads by hand. It never uses the network.

Rules: ``experiments/phase-8-m1-audit-rules-addendum-5.md`` (H1) and ``...-addendum-6.md``
(J1, J2 and J7). The owner runs it and it guides them, fund by fund: it
shows an address, waits, and takes the ``HistoricalPrices*.csv`` that appeared in the Downloads folder after that. If there is
none, or more than one, it says so and asks again. It never guesses.

- **Each file** has the six expected columns, dates inside the window and not repeated, and at least 95 % of the sessions
  that were asked for. If the site cut the answer, the file is not saved and the same dates are asked for in parts.
- **Another fund.** A file whose prices are those of another fund already received is refused. A wrong fund that has not been
  received yet cannot be seen here: the control days of the audit find it (H2).
- **Discarding (J2.1).** At any question the owner can write the name of a fund (``SPY``) or of one of its files (``SPY_2``) that
  is incomplete or of another fund. It is written down, with the reason, and its dates are asked for again. Its copy in
  Downloads is not deleted.
- **Closing (J1).** With the seven funds it shows, for each one, which sessions have no close or no open. Nothing is closed until
  the owner writes ``close``. After that no file can be discarded.
- **It can be interrupted.** What was received waits in ``data/phase8_m1_witness_incoming/``, and the next run goes on.
- **All or nothing.** The seven funds become ``data/phase8_m1_witness/`` together, and a complete set is never replaced. Then
  it writes ``experiments/phase-8-m1-audit/witness.json`` and deletes from Downloads the copies that it used.
- **No price** is shown or written in ``witness.json``: only names, sha256, rows, dates and UTC times. The files that were
  refused or discarded are written there too, with the reason.

Usage (repo root)::

    .venv\\Scripts\\python.exe -X utf8 scripts/import_phase8_m1_witness.py
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (REPO_ROOT, REPO_ROOT / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import pandas as pd  # noqa: E402

import download_phase8_m1 as dl  # noqa: E402
from src.data import witness as wt  # noqa: E402
from src.data.funds import error_place  # noqa: E402
from src.data.order_book import _retry_if_locked  # noqa: E402
from src.fund_audit import FUNDS, START, WITNESS_COVERAGE, WITNESS_END, day, expected_sessions, iso, runs  # noqa: E402

FOLDER = "phase8_m1_witness"
INCOMING = "phase8_m1_witness_incoming"
STATE = "manifest.json"
RECORD = "witness.json"
PATTERN = "HistoricalPrices*.csv"
RULES = ["experiments/phase-8-m1-audit-rules-addendum-5.md", "experiments/phase-8-m1-audit-rules-addendum-6.md"]
REASONS = {"1": "incomplete", "2": "of another fund"}                   # J2.1
DISCARD = "or write a fund (SPY) or a file (SPY_2) to discard it"
ADDRESS = ("https://www.wsj.com/market-data/quotes/etf/{fund}/historical-prices/download"
           "?num_rows=5000&range_days=5000&startDate={first:%m/%d/%Y}&endDate={last:%m/%d/%Y}")
MIN_PART = 20                               # sessions: if a part this short is still cut, the owner decides


def sha256(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def write_json(path: Path, content: dict) -> None:
    """The old file or the new one, never half of it."""
    side = path.with_name(path.name + ".tmp")
    side.write_text(json.dumps(content, indent=1) + "\n", encoding="utf-8", newline="\n")
    _retry_if_locked(lambda: os.replace(side, path))


def split_range(first: pd.Timestamp, last: pd.Timestamp, rows: int) -> list[tuple]:
    """The same dates in parts of the same number of sessions, each one shorter than the ``rows`` that came."""
    sessions = expected_sessions(first, last)
    if len(sessions) <= MIN_PART:
        return []
    parts = min(max(math.ceil(len(sessions) / max(0.9 * rows, 1)), 2), math.ceil(len(sessions) / MIN_PART))
    starts = [first] + [sessions[len(sessions) * k // parts] for k in range(1, parts)]
    return [(a, b - pd.Timedelta(days=1)) for a, b in zip(starts, starts[1:])] + [(starts[-1], last)]


class Reception:
    """What was received so far. It lives in the incoming folder, so it survives an interruption."""

    def __init__(self, data: Path, commit: str):
        self.folder, self.commit = data / INCOMING, commit
        path = self.folder / STATE
        if path.exists():
            self.state = json.loads(path.read_text(encoding="utf-8"))
        else:
            self.state = {"rules": RULES, "commit": commit, "started_utc": dl.utc_now(),
                          "window": [iso(START), iso(WITNESS_END)],
                          "pending": {f: [[iso(START), iso(WITNESS_END)]] for f in FUNDS}, "files": {}, "refused": [],
                          "discarded": [], "copies": {}, "numbers": dict.fromkeys(FUNDS, 0)}
        for gone in self.state["discarded"]:                            # interrupted after it was written down
            _retry_if_locked(lambda: (self.folder / gone["file"]).unlink(missing_ok=True))
        self.tables: dict = {f: {} for f in FUNDS}
        for name, facts in self.state["files"].items():
            file = self.folder / name
            if not file.exists() or sha256(blob := file.read_bytes()) != facts["sha256"]:
                raise dl.Refused(f"{name}, received before, is missing or changed in {INCOMING}. The owner decides")
            self.tables[facts["fund"]][name] = wt.read_witness(blob)

    def save(self) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        write_json(self.folder / STATE, self.state)

    def check(self, fund: str, table: pd.DataFrame) -> None:
        for other in FUNDS:
            if other != fund and any(wt.same_prices(table, t) for t in self.tables[other].values()):
                raise wt.WitnessError(f"it has the prices of {other}, which was already received. If the wrong one is that, "
                                      f"write {other} to discard it")
        wt.join([*self.tables[fund].values(), table])

    def accept(self, fund: str, table: pd.DataFrame, blob: bytes, source: Path, asked: list) -> str:
        self.state["numbers"][fund] += 1                                # never used twice, also after a discard
        name = f"{fund}_{self.state['numbers'][fund]}.csv"
        self.folder.mkdir(parents=True, exist_ok=True)
        (self.folder / name).write_bytes(blob)
        self.state["files"][name] = {"fund": fund, "sha256": sha256(blob), "rows": len(table), "first": iso(table.index[0]),
                                     "last": iso(table.index[-1]), "asked": asked, "received_utc": dl.utc_now(), "commit": self.commit}
        self.state["copies"][source.name] = sha256(blob)
        self.state["pending"][fund].remove(asked)
        self.tables[fund][name] = table
        self.save()
        return name

    def refuse(self, fund: str, blob: bytes, why: str) -> None:
        """H1: a download that must be repeated is written down."""
        self.state["refused"].append({"fund": fund, "utc": dl.utc_now(), "sha256": sha256(blob), "why": why})
        self.save()


    def named(self, text: str) -> list[str] | None:
        """The received files that ``text`` names: those of a fund, or one. None if it is not a name of either."""
        text = text.strip().upper().removesuffix(".CSV")
        fund = text.split("_")[0]
        if fund not in FUNDS or text != fund and not text.removeprefix(f"{fund}_").isdigit():
            return None
        return [n for n, f in self.state["files"].items() if f["fund"] == fund and text in (fund, n.removesuffix(".csv"))]

    def discard(self, name: str, why: str) -> None:
        """J2.1. It is written down before the file goes, so an interruption leaves no file without a record."""
        facts = self.state["files"].pop(name)
        fund = facts["fund"]
        self.state["discarded"].append({"file": name, "discarded_utc": dl.utc_now(), "why": why} | facts)
        self.state["pending"][fund] = sorted([*self.state["pending"][fund], facts["asked"]])
        self.state["copies"] = {n: s for n, s in self.state["copies"].items() if s != facts["sha256"]}
        del self.tables[fund][name]
        self.save()
        _retry_if_locked(lambda: (self.folder / name).unlink(missing_ok=True))

    def check_folder(self) -> None:
        """Just before the set is closed: the folder has the files that are written down, unchanged, and nothing else."""
        found = {p.name: sha256(p.read_bytes()) for p in self.folder.iterdir() if p.name != STATE}
        if found != {n: f["sha256"] for n, f in self.state["files"].items()}:
            raise dl.Refused(f"{INCOMING} does not have exactly the files that were received. The owner decides")


def question(reception: Reception, ask, text: str, *words: str) -> str:
    """The answer, in lower case: empty, or one of ``words``. The name of a fund or of a file discards it, and then the same
    question comes again, or ``discarded`` is the answer if it is one of ``words``."""
    while True:
        answer = ask(text).strip().lower()
        if answer in words or not answer and "close" not in words:
            return answer
        names = reception.named(answer)
        if names is None:
            print("  That was not understood, and nothing was done.")
            continue
        if not names:
            print("  It was not received, so there is nothing to discard.")
            continue
        why = REASONS.get(ask(f"  Discard {', '.join(names)}? Write 1 if incomplete, 2 if of another fund, or press Enter to keep: "
                              ).strip())
        if why is None:
            print("  Nothing was discarded.")
            continue
        for name in names:
            reception.discard(name, why)
        print(f"  Discarded and written down: {', '.join(names)}. Those dates will be asked for again.")
        if "discarded" in words:
            return "discarded"


def show_missing(reception: Reception) -> None:
    """J1: what each fund has and lacks, before the set is closed. Dates and counts only."""
    print("\nThe seven funds were received. What each one has (DBC counts from 2006-02-28):")
    for fund in FUNDS:
        pieces = reception.tables[fund]
        table = wt.join(list(pieces.values()))
        print(f"\n{fund}: {len(table)} rows in {', '.join(pieces)}")
        for field in ("close", "open"):
            found, expected = wt.coverage(table, fund, field=field)
            days = wt.missing(table, fund, field)
            print(f"  {field + 's:':7} {found} of {expected} sessions. Missing: {len(days)}")
            for a, b in runs(days, wt.sessions_of(fund)):
                print(f"    {iso(a)}" + (f" to {iso(b)}" if b != a else ""))
            if not wt.enough(found, expected):
                print(f"  WARNING: fewer than {WITNESS_COVERAGE:.0%} of the {field}s. It will not be valid for them (J1).")


def seen(downloads: Path) -> dict:
    """``{name: (time, size)}`` of the files of the site that are in Downloads."""
    return {p.name: (p.stat().st_mtime_ns, p.stat().st_size) for p in downloads.glob(PATTERN) if p.is_file()}


def take_new(reception: Reception, downloads: Path, before: dict, ask) -> Path:
    """The only file that appeared, or changed, since ``before``. While there is not exactly one, it asks again."""
    question(reception, ask, f"  Press Enter when the file is in Downloads, {DISCARD}: ")
    while True:
        new = sorted(n for n, facts in seen(downloads).items() if before.get(n) != facts)
        if len(new) == 1:
            return downloads / new[0]
        print("  There is no new file yet." if not new else
              f"  There are {len(new)} new files ({', '.join(new)}). Leave only the right one in Downloads.")
        question(reception, ask, f"  Press Enter to look again, {DISCARD}: ")


def receive(reception: Reception, downloads: Path, ask) -> None:
    """Asks for everything that is pending, also what is discarded on the way."""
    pending = reception.state["pending"]
    for number, fund in enumerate(FUNDS, start=1):
        if not pending[fund]:
            print(f"[{number}/{len(FUNDS)}] {fund}: already received")
    while any(pending.values()):
        number, fund = next((n, f) for n, f in enumerate(FUNDS, start=1) if pending[f])
        while pending[fund]:
            asked = pending[fund][0]
            first, last = (day(d) for d in asked)
            print(f"\n[{number}/{len(FUNDS)}] {fund}, from {iso(first)} to {iso(last)}. Open this address in your browser:")
            before = seen(downloads)
            print(f"  {ADDRESS.format(fund=fund, first=first, last=last)}")
            source = take_new(reception, downloads, before, ask)
            blob = source.read_bytes()
            try:
                table = wt.read_witness(blob)
                reception.check(fund, table)
            except wt.WitnessError as error:
                reception.refuse(fund, blob, str(error))
                print(f"  NOT SAVED: {source.name}: {error}. Check the address and download it again.")
                continue
            found, expected = wt.coverage(table, fund, first, last)
            if wt.enough(found, expected):
                name = reception.accept(fund, table, blob, source, asked)
                print(f"  Received as {name}: {len(table)} rows, {iso(table.index[0])} to {iso(table.index[-1])}, "
                      f"{found} of {expected} sessions")
                continue
            why = f"it has {found} of the {expected} sessions from {iso(first)} to {iso(last)}"
            reception.refuse(fund, blob, why)
            print(f"  NOT SAVED: {source.name}: {why}.")
            if question(reception, ask, "  If the address was not the one above, write 'again'. If it was, press Enter to ask in "
                        "parts: ", "again") == "again":
                continue
            parts = split_range(first, last, found)
            if not parts:
                raise dl.Refused(f"{fund}: the site does not give enough sessions even for a short period. The owner decides")
            pending[fund].remove(asked)
            pending[fund] = sorted(pending[fund] + [[iso(a), iso(b)] for a, b in parts])
            reception.save()
            print(f"  These dates will be asked for in {len(parts)} parts, one file for each.")


def finish(folder: Path, downloads: Path, out: Path) -> None:
    """``witness.json`` and the copies of Downloads. It can be repeated if it was interrupted."""
    raw = (folder / STATE).read_bytes()
    state = json.loads(raw)
    public = {k: state[k] for k in ("rules", "commit", "started_utc", "finished_utc", "window", "files", "refused",
                                       "discarded")}
    out.mkdir(parents=True, exist_ok=True)
    write_json(out / RECORD, public | {"manifest_sha256": sha256(raw)})
    left = []
    for name, digest in state["copies"].items():
        copy = downloads / name
        try:
            if copy.exists() and sha256(copy.read_bytes()) == digest:   # only the very file that was received
                _retry_if_locked(copy.unlink)
        except OSError:
            left.append(name)
    print(f"\nComplete: {len(state['files'])} files of {len(FUNDS)} funds in {folder}")
    if left:
        print(f"These copies could not be deleted from Downloads: {', '.join(left)}. Delete them by hand.")
    print(f"Commit {RECORD} BEFORE the audit is run (H1).")


def main(*, data: Path = dl.DATA, downloads: Path | None = None, out: Path | None = None, ask=input, sleep=time.sleep) -> int:
    downloads = Path.home() / "Downloads" if downloads is None else downloads
    out = REPO_ROOT / "experiments" / "phase-8-m1-audit" if out is None else out
    final, incoming = data / FOLDER, data / INCOMING
    try:
        commit = dl.code_commit()
        if final.exists() and (out / RECORD).exists():
            raise dl.Refused(f"{final} is complete, and a complete set is not replaced (H1)")
        if not final.exists():
            if (out / RECORD).exists():
                raise dl.Refused(f"{RECORD} exists and {final} does not. The owner decides")
            if not downloads.is_dir():
                raise dl.Refused("the Downloads folder was not found")
            reception = Reception(data, commit)
            while True:
                receive(reception, downloads, ask)
                show_missing(reception)
                if question(reception, ask, f"\nWrite 'close' to close the set for ever, {DISCARD}: ", "close",
                            "discarded") == "close":
                    break
            reception.state["finished_utc"] = dl.utc_now()
            reception.save()                                            # it also replaces a half-written side file
            reception.check_folder()
            _retry_if_locked(lambda: os.replace(incoming, final), sleep=sleep)
        finish(final, downloads, out)
        return 0
    except (dl.Refused, wt.WitnessError) as error:
        print(f"REFUSED: {error}")
        return 2
    except (KeyboardInterrupt, EOFError):
        print("\nInterrupted. What was received is kept: run the same command again to go on.")
        return 1
    except Exception as error:                                          # noqa: BLE001 (its text may hold prices)
        print(f"STOPPED: {error_place(error)}. What was received is kept.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
