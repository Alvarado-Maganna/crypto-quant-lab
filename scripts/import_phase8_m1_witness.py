"""Receives the files of the third witness of Phase 8, M1, that the owner downloads by hand. It never uses the network.

Rules: ``experiments/phase-8-m1-audit-rules-addendum-5.md`` (H1). The owner runs it and it guides them, fund by fund: it
shows an address, waits, and takes the ``HistoricalPrices*.csv`` that appeared in the Downloads folder after that. If there is
none, or more than one, it says so and asks again. It never guesses.

- **Each file** has the six expected columns, dates inside the window and not repeated, and at least 95 % of the sessions
  that were asked for. If the site cut the answer, the file is not saved and the same dates are asked for in parts.
- **Another fund.** A file whose prices are those of another fund already received is refused. A wrong fund that has not been
  received yet cannot be seen here: the control days of the audit find it (H2).
- **It can be interrupted.** What was received waits in ``data/phase8_m1_witness_incoming/``, and the next run goes on.
- **All or nothing.** The seven funds become ``data/phase8_m1_witness/`` together, and a complete set is never replaced. Then
  it writes ``experiments/phase-8-m1-audit/witness.json`` and deletes from Downloads the copies that it used.
- **No price** is shown or written in ``witness.json``: only names, sha256, rows, dates and UTC times. The files that were
  refused are written there too, with the reason.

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
from src.fund_audit import FUNDS, START, WITNESS_END, day, expected_sessions, iso  # noqa: E402

FOLDER = "phase8_m1_witness"
INCOMING = "phase8_m1_witness_incoming"
STATE = "manifest.json"
RECORD = "witness.json"
PATTERN = "HistoricalPrices*.csv"
RULES = "experiments/phase-8-m1-audit-rules-addendum-5.md"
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
                          "copies": {}}
        self.tables = {f: [] for f in FUNDS}
        for name, facts in self.state["files"].items():
            file = self.folder / name
            if not file.exists() or sha256(blob := file.read_bytes()) != facts["sha256"]:
                raise dl.Refused(f"{name}, received before, is missing or changed in {INCOMING}. The owner decides")
            self.tables[facts["fund"]].append(wt.read_witness(blob))

    def save(self) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        write_json(self.folder / STATE, self.state)

    def check(self, fund: str, table: pd.DataFrame) -> None:
        for other in FUNDS:
            if other != fund and any(wt.same_prices(table, t) for t in self.tables[other]):
                raise wt.WitnessError(f"it has the prices of {other}, which was already received")
        wt.join([*self.tables[fund], table])

    def accept(self, fund: str, table: pd.DataFrame, blob: bytes, source: Path) -> str:
        name = f"{fund}_{1 + sum(f['fund'] == fund for f in self.state['files'].values())}.csv"
        self.folder.mkdir(parents=True, exist_ok=True)
        (self.folder / name).write_bytes(blob)
        self.state["files"][name] = {"fund": fund, "sha256": sha256(blob), "rows": len(table), "first": iso(table.index[0]),
                                     "last": iso(table.index[-1]), "received_utc": dl.utc_now(), "commit": self.commit}
        self.state["copies"][source.name] = sha256(blob)
        self.state["pending"][fund].pop(0)
        self.tables[fund].append(table)
        self.save()
        return name

    def refuse(self, fund: str, blob: bytes, why: str) -> None:
        """H1: a download that must be repeated is written down."""
        self.state["refused"].append({"fund": fund, "utc": dl.utc_now(), "sha256": sha256(blob), "why": why})
        self.save()


def seen(downloads: Path) -> dict:
    """``{name: (time, size)}`` of the files of the site that are in Downloads."""
    return {p.name: (p.stat().st_mtime_ns, p.stat().st_size) for p in downloads.glob(PATTERN) if p.is_file()}


def take_new(downloads: Path, before: dict, ask) -> Path:
    """The only file that appeared, or changed, since ``before``. While there is not exactly one, it asks again."""
    ask("  Press Enter when the file is in Downloads: ")
    while True:
        new = sorted(n for n, facts in seen(downloads).items() if before.get(n) != facts)
        if len(new) == 1:
            return downloads / new[0]
        print("  There is no new file yet." if not new else
              f"  There are {len(new)} new files ({', '.join(new)}). Leave only the right one in Downloads.")
        ask("  Press Enter to look again: ")


def receive(reception: Reception, downloads: Path, ask) -> None:
    """Asks for everything that is pending."""
    pending = reception.state["pending"]
    for number, fund in enumerate(FUNDS, start=1):
        if not pending[fund]:
            print(f"[{number}/{len(FUNDS)}] {fund}: already received")
        while pending[fund]:
            first, last = (day(d) for d in pending[fund][0])
            print(f"\n[{number}/{len(FUNDS)}] {fund}, from {iso(first)} to {iso(last)}. Open this address in your browser:")
            before = seen(downloads)
            print(f"  {ADDRESS.format(fund=fund, first=first, last=last)}")
            source = take_new(downloads, before, ask)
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
                name = reception.accept(fund, table, blob, source)
                print(f"  Received as {name}: {len(table)} rows, {iso(table.index[0])} to {iso(table.index[-1])}, "
                      f"{found} of {expected} sessions")
                continue
            why = f"it has {found} of the {expected} sessions from {iso(first)} to {iso(last)}"
            reception.refuse(fund, blob, why)
            print(f"  NOT SAVED: {source.name}: {why}.")
            if ask("  If the address was not the one above, write 'again'. If it was, press Enter to ask in parts: "
                   ).strip().lower() == "again":
                continue
            parts = split_range(first, last, found)
            if not parts:
                raise dl.Refused(f"{fund}: the site does not give enough sessions even for a short period. The owner decides")
            pending[fund][:1] = [[iso(a), iso(b)] for a, b in parts]
            reception.save()
            print(f"  These dates will be asked for in {len(parts)} parts, one file for each.")


def finish(folder: Path, downloads: Path, out: Path) -> None:
    """``witness.json`` and the copies of Downloads. It can be repeated if it was interrupted."""
    raw = (folder / STATE).read_bytes()
    state = json.loads(raw)
    public = {k: state[k] for k in ("rules", "commit", "started_utc", "finished_utc", "window", "files", "refused")}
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
            receive(reception, downloads, ask)
            reception.state["finished_utc"] = dl.utc_now()
            reception.save()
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
