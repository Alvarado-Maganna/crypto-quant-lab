"""The single download of Phase 8, M1: seven funds from Tiingo and Yahoo, and DGS3MO from FRED.

Rules: ``experiments/phase-8-m1-audit-rules.md`` (A1 to A3). Without ``--launch`` it only shows the plan: it opens no
connection, reads no key and writes nothing. The owner launches it.

- **All or nothing.** Everything is kept in memory until the last answer has passed its checks. Then it is written to
  ``data/phase8_m1.partial``, which is renamed to ``data/phase8_m1`` at the end.
- **Once.** It refuses to start if a complete download or an audit result exists (A2.5), or if the last attempt stopped for a
  reason that is not technical: the rules do not allow repeating that one, so the owner decides.
- **Log.** Each attempt leaves its UTC time and outcome in ``data/phase8_m1_attempts.jsonl``.
- **Nothing sensitive on the screen.** It prints counts and dates. Errors show their type or their HTTP code, never an
  answer, a price or the key.

Usage (repo root)::

    .venv\\Scripts\\python.exe -X utf8 scripts/download_phase8_m1.py
    .venv\\Scripts\\python.exe -X utf8 scripts/download_phase8_m1.py --launch
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (REPO_ROOT, REPO_ROOT / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import pandas as pd  # noqa: E402
import requests  # noqa: E402

import run_power_map as rpm  # noqa: E402  (repository helpers)
from src.data import funds as fd  # noqa: E402
from src.fund_audit import END, FUNDS, START, expected_sessions, iso  # noqa: E402

DATA = REPO_ROOT / "data"
FOLDER = "phase8_m1"
LOG = "phase8_m1_attempts.jsonl"
AUDIT_RESULT = REPO_ROOT / "experiments" / "phase-8-m1-audit" / "results.json"
PAUSE_S = 1.0
TECHNICAL, LATE, STARTED, COMPLETE = "technical failure", "late data", "started", "complete"


class Refused(RuntimeError):
    """The download may not start."""


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def show_plan(data: Path) -> None:
    print("Phase 8, M1: single download (plan)")
    print(f"  funds:  {', '.join(FUNDS)}")
    print(f"  dates:  {iso(START)} to {iso(END)}, both in every request")
    print("  Tiingo: prices, dividends, splits, and the name of each fund (14 requests)")
    print("  Yahoo:  prices, dividends and splits, as witness (7 requests)")
    print(f"  FRED:   {fd.RATE_SERIES} (1 request)")
    print(f"  folder: {data / FOLDER}")
    print(f"  log:    {data / LOG}")


def read_log(data: Path) -> list[dict]:
    path = data / LOG
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def write_log(data: Path, outcome: str, detail: str = "") -> None:
    data.mkdir(parents=True, exist_ok=True)
    with (data / LOG).open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"utc": utc_now(), "outcome": outcome, "detail": detail}) + "\n")


def check_may_start(data: Path, audit_result: Path) -> None:
    if (data / FOLDER).exists():
        raise Refused(f"{data / FOLDER} exists: there is one download (A2.5)")
    if audit_result.exists():
        raise Refused("the audit has already been read: the download cannot be repeated (A2.5)")
    log = read_log(data)
    if any(e["outcome"] == COMPLETE for e in log):
        raise Refused("the log has a complete download: there is one download (A2.5)")
    if log and log[-1]["outcome"] == LATE:
        raise Refused("the last attempt received data after the window. That is not a technical failure: the owner decides")


def code_commit(repo: Path = REPO_ROOT) -> str:
    """HEAD, only if ``src/`` and ``scripts/`` are exactly the ones of that commit."""
    if rpm.git(repo, "status", "--porcelain", "--untracked-files=all", "--", "src", "scripts").strip():
        raise Refused("src/ or scripts/ have changes that are not committed")
    return rpm.git(repo, "rev-parse", "HEAD").strip()


def new_session() -> requests.Session:
    session = requests.Session()
    session.trust_env = False                   # a .netrc file could replace the Authorization header
    return session


def collect(session, key: str, sleep=time.sleep) -> tuple[dict, dict]:
    """``(tables, facts)`` in memory. The sources that need no key go first."""
    tables, facts = {}, {f: {} for f in FUNDS}

    def got(name, table):
        index = table.index
        print(f"  {name}: {len(table)} rows, {iso(index[0])} to {iso(index[-1])}")
        tables[name] = table
        sleep(PAUSE_S)

    got(f"fred_{fd.RATE_SERIES}", fd.fetch_fred(session).to_frame("rate"))
    for f in FUNDS:
        table, events, facts[f]["yahoo"] = fd.fetch_yahoo(session, f)
        got(f"yahoo_{f}", table)
        tables[f"yahoo_events_{f}"] = pd.DataFrame(
            [events[d] for d in sorted(events)], columns=["dividend", "split"], dtype=float,
            index=pd.DatetimeIndex(pd.to_datetime(sorted(events), utc=True), name="date"))
    for f in FUNDS:
        table, facts[f]["adjusted_close_check"] = fd.fetch_tiingo_prices(session, f, key)
        got(f"tiingo_{f}", table)
        facts[f]["tiingo"] = fd.fetch_tiingo_meta(session, f, key)
        sleep(PAUSE_S)
    return tables, facts


def edges(tables: dict) -> dict:
    """First and last row of each price table against the calendar. It is not documented whether Tiingo includes the
    final date, so this is looked at and written down. What it means is decided by the audit (A6)."""
    sessions = expected_sessions()
    out = {}
    for name, t in tables.items():
        if name.startswith(("tiingo_", "yahoo_")) and "events" not in name:
            out[name] = {"first_is_first_session": bool(t.index[0] == sessions[0]),
                         "last_is_last_session": bool(t.index[-1] == sessions[-1])}
    return out


def save(tables: dict, manifest: dict, data: Path) -> None:
    """Write everything in a side folder and rename it at the end."""
    partial = data / f"{FOLDER}.partial"
    if partial.exists():
        shutil.rmtree(partial)
    partial.mkdir(parents=True)
    try:
        for name, table in tables.items():
            fd.check_dates(name, table.index)                           # last look before the disk
            path = partial / f"{name}.parquet"
            table.to_parquet(path)
            manifest["files"][path.name] = {
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "rows": len(table),
                "first": iso(table.index[0]) if len(table) else None, "last": iso(table.index[-1]) if len(table) else None}
        (partial / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8", newline="\n")
        os.replace(partial, data / FOLDER)
    finally:
        shutil.rmtree(partial, ignore_errors=True)


def launch(data: Path, env_file: Path, *, commit: str, session=None, sleep=time.sleep) -> int:
    """One attempt. Whatever happens, it leaves a line in the log, and no traceback that could hold data."""
    write_log(data, STARTED)
    start = utc_now()
    try:
        key = fd.read_env_key(env_file)
        tables, facts = collect(session or new_session(), key, sleep)
        del key
        manifest = {"rules": "experiments/phase-8-m1-audit-rules.md", "commit": commit, "started_utc": start,
                    "finished_utc": utc_now(), "window": [iso(START), iso(END)], "funds": facts,
                    "edges": edges(tables), "files": {}}
        save(tables, manifest, data)
        outcome, detail = COMPLETE, ""
    except fd.LateData as error:
        outcome, detail = LATE, str(error)
    except fd.FundsError as error:
        outcome, detail = TECHNICAL, str(error)
    except BaseException as error:                                      # noqa: BLE001 (its text may hold data)
        outcome, detail = TECHNICAL, fd.error_place(error)
    write_log(data, outcome, detail)
    if outcome == COMPLETE:
        odd = [f"{n} ({k.split('_')[0]})" for n, e in manifest["edges"].items() for k, ok in e.items() if not ok]
        print(f"Complete: {len(manifest['files'])} files in {data / FOLDER}")
        print(f"Tables whose first or last row is not the one of the calendar: {', '.join(odd) or 'none'}")
        return 0
    print(f"STOPPED, nothing was saved. {outcome}: {detail}")
    if outcome == LATE:
        print("Do not launch it again: the owner decides (A2.2).")
    return 1


def main(argv=None, *, data: Path = DATA, env_file: Path = REPO_ROOT / ".env", audit_result: Path = AUDIT_RESULT,
         session=None, sleep=time.sleep) -> int:
    ap = argparse.ArgumentParser(description="Single download of Phase 8, M1")
    ap.add_argument("--launch", action="store_true", help="really download; without it, only the plan is shown")
    args = ap.parse_args(argv)
    show_plan(data)
    if not args.launch:
        print("Nothing was done. Add --launch to download.")
        return 0
    try:
        check_may_start(data, audit_result)
        commit = code_commit()
    except Refused as error:
        print(f"REFUSED: {error}")
        return 2
    return launch(data, env_file, commit=commit, session=session, sleep=sleep)


if __name__ == "__main__":
    sys.exit(main())
