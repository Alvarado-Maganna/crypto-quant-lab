"""The single download of Phase 8, M1: seven funds from Tiingo and Yahoo, and DGS3MO from FRED.

Rules: ``experiments/phase-8-m1-audit-rules.md`` (A1 to A3) and its addenda 1 (B1, B3), 2 (D1) and 3
(E1). Without ``--launch`` it only shows the plan: it opens no connection, reads no key and writes nothing. The owner
launches it.

- **All or nothing.** Everything is kept in memory until the last answer has passed its checks. Then it is written to
  ``data/phase8_m1.partial``, which is renamed to ``data/phase8_m1`` at the end.
- **Complete.** An answer that is clearly incomplete (B1) counts as a technical failure: nothing is saved. The second
  time that the same case happens with the same table, the program stops and refuses another launch.
- **Once.** It refuses to start if a complete download or an audit result exists (A2.5), or after a stop that is not
  technical (late data, or the same incomplete case twice).
- **Lifting a stop (D1.3).** Each new attempt after such a stop needs its own entry in
  ``experiments/phase-8-m1-audit/launch-decisions.json``, written by the owner and committed. An entry has ``stop_utc`` (the
  ``utc`` of the stop in the log), ``decided_on`` (YYYY-MM-DD), ``cause``, ``changed`` (or "nothing") and ``read_by``. The
  attempt writes in the log which entry it used, and that entry is not valid again.
- **Log.** Each attempt leaves its UTC time, the commit of the code (E1.3), its outcome and its incomplete tables
  (counts only) in ``data/phase8_m1_attempts.jsonl``.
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
from src.fund_audit import END, FUNDS, START, complete_days, day, expected_sessions, iso, low_coverage, no_payment  # noqa: E402

DATA = REPO_ROOT / "data"
FOLDER = "phase8_m1"
LOG = "phase8_m1_attempts.jsonl"
AUDIT_RESULT = REPO_ROOT / "experiments" / "phase-8-m1-audit" / "results.json"
PAUSE_S = 1.0
TECHNICAL, LATE, STARTED, COMPLETE = "technical failure", "late data", "started", "complete"
REPEATED = "same incomplete answer twice"               # B1: no longer a technical failure
RULES = ["experiments/phase-8-m1-audit-rules.md", "experiments/phase-8-m1-audit-rules-addendum-1.md",
         "experiments/phase-8-m1-audit-rules-addendum-2.md", "experiments/phase-8-m1-audit-rules-addendum-3.md"]
DECISIONS = "experiments/phase-8-m1-audit/launch-decisions.json"        # D1.3
DECISION_FIELDS = {"stop_utc", "decided_on", "cause", "changed", "read_by"}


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


def write_log(data: Path, outcome: str, detail: str = "", incomplete=(), **more) -> None:
    data.mkdir(parents=True, exist_ok=True)
    with (data / LOG).open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"utc": utc_now(), "outcome": outcome, "detail": detail, "incomplete": list(incomplete)} | more) + "\n")


def committed_decisions(repo: Path) -> list[dict]:
    """The entries of ``launch-decisions.json`` in the last commit: what is only on the disk does not count (D1.3)."""
    if not rpm.git(repo, "ls-tree", "--name-only", "HEAD", "--", DECISIONS).strip():
        return []
    try:
        raw = json.loads(rpm.git(repo, "show", f"HEAD:{DECISIONS}"))
        entries = raw["decisions"]
        for e in entries:
            if set(e) != DECISION_FIELDS or not all(isinstance(v, str) and v.strip() for v in e.values()):
                raise ValueError
            day(e["decided_on"])
    except (ValueError, KeyError, TypeError):
        raise Refused(f"{DECISIONS} has an entry that is incomplete or not well written") from None
    return entries


def fingerprint(entry: dict) -> str:
    return hashlib.sha256(json.dumps(entry, sort_keys=True).encode()).hexdigest()


def decision_for(log: list[dict], repo: Path) -> str | None:
    """None if no stop is in force. If there is one, the fingerprint of an entry for the LAST stop that no attempt has
    used. Without it, the launch is refused."""
    stops = [e for e in log if e["outcome"] in (LATE, REPEATED)]
    if not stops:
        return None
    used = {e.get("decision") for e in log}
    for entry in committed_decisions(repo):
        if entry["stop_utc"] == stops[-1]["utc"] and fingerprint(entry) not in used:
            return fingerprint(entry)
    raise Refused(f"the attempt that ended at {stops[-1]['utc']} stopped with '{stops[-1]['outcome']}', which is not a "
                  f"technical failure. A new attempt needs an unused and committed entry of the owner in {DECISIONS} (D1.3)")


def check_may_start(data: Path, audit_result: Path, repo: Path) -> str | None:
    """It raises ``Refused``, or returns the decision that allows this attempt (None if none is needed)."""
    if (data / FOLDER).exists():
        raise Refused(f"{data / FOLDER} exists: there is one download (A2.5)")
    if audit_result.exists():
        raise Refused("the audit has already been read: the download cannot be repeated (A2.5)")
    log = read_log(data)
    if any(e["outcome"] == COMPLETE for e in log):
        raise Refused("the log has a complete download: there is one download (A2.5)")
    return decision_for(log, repo)


def code_commit(repo: Path = REPO_ROOT) -> str:
    """HEAD, only if ``src/`` and ``scripts/`` are exactly the ones of that commit."""
    if rpm.git(repo, "status", "--porcelain", "--untracked-files=all", "--", "src", "scripts").strip():
        raise Refused("src/ or scripts/ have changes that are not committed")
    return rpm.git(repo, "rev-parse", "HEAD").strip()


def new_session() -> requests.Session:
    session = requests.Session()
    session.trust_env = False                   # a .netrc file could replace the Authorization header
    return session


def collect(session, key: str, incomplete: list, sleep=time.sleep) -> tuple[dict, dict]:
    """``(tables, facts)`` in memory. The sources that need no key go first.

    Each table found incomplete (B1) is added to ``incomplete`` at once, and the others are still asked for: one attempt
    shows every problem, and the caller knows them even if a later request fails. If the list is not empty at the end,
    nothing may be saved.
    """
    tables, facts = {}, {f: {} for f in FUNDS}

    def note(name, *cases):
        incomplete.extend({"table": name} | c for c in cases if c)

    def ask(name, case, fetch, fund=None):
        try:
            return fetch()
        except fd.NoRows:
            note(name, low_coverage(pd.DatetimeIndex([], tz="UTC"), case, fund))
            print(f"  {name}: no rows")
            return None
        finally:
            sleep(PAUSE_S)

    def got(name, table):
        index = table.index
        print(f"  {name}: {len(table)} rows, {iso(index[0])} to {iso(index[-1])}")
        tables[name] = table

    name = f"fred_{fd.RATE_SERIES}"
    rate = ask(name, "few values", lambda: fd.fetch_fred(session))
    if rate is not None:
        got(name, rate.to_frame("rate"))
        note(name, low_coverage(rate.dropna().index, "few values"))
    # D1.1 and E1.2: only the complete sessions of a price table count, and in Tiingo they need an adjusted close too
    for f in FUNDS:
        name = f"yahoo_{f}"
        answer = ask(name, "few sessions", lambda: fd.fetch_yahoo(session, f), f)
        if answer is not None:
            table, events, facts[f]["yahoo"] = answer
            got(name, table)
            for kind, days in facts[f]["yahoo"]["other_events"].items():                # D1.5
                print(f"  {name}: {len(days)} event(s) of another kind ({kind}), saved apart and not used")
            note(name, low_coverage(complete_days(table), "few sessions", f), no_payment(f, [d for d, _ in events.values()]))
            tables[f"yahoo_events_{f}"] = pd.DataFrame(
                [events[d] for d in sorted(events)], columns=["dividend", "split"], dtype=float,
                index=pd.DatetimeIndex(pd.to_datetime(sorted(events), utc=True), name="date"))
    for f in FUNDS:
        name = f"tiingo_{f}"
        answer = ask(name, "few sessions", lambda: fd.fetch_tiingo_prices(session, f, key), f)
        if answer is not None:
            table, scaled, complete = answer
            got(name, table)
            tables[f"tiingo_adjusted_{f}"] = scaled.to_frame()          # E1.1
            note(name, low_coverage(complete, "few sessions", f), no_payment(f, table["dividend"]))
        facts[f]["tiingo"] = fd.fetch_tiingo_meta(session, f, key)
        sleep(PAUSE_S)
    return tables, facts


def describe(incomplete: list[dict]) -> str:
    return "; ".join(f"{c['table']}: {c['case']} ({c['found']} of {c['expected']})" for c in incomplete)


def edges(tables: dict) -> dict:
    """First and last row of each price table against the calendar. It is not documented whether Tiingo includes the
    final date, so this is looked at and written down. What it means is decided by the audit (A6)."""
    sessions = expected_sessions()
    out = {}
    for name, t in tables.items():
        if name.startswith(("tiingo_", "yahoo_")) and "events" not in name \
                and "adjusted" not in name:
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


def launch(data: Path, env_file: Path, *, commit: str, decision: str | None = None, session=None, sleep=time.sleep) -> int:
    """One attempt. Whatever happens, it leaves a line in the log, and no traceback that could hold data."""
    seen = {(c["table"], c["case"]) for e in read_log(data) for c in e.get("incomplete", [])}
    write_log(data, STARTED, commit=commit, **({"decision": decision} if decision else {}))
    start, incomplete = utc_now(), []
    try:
        key = fd.read_env_key(env_file)
        tables, facts = collect(session or new_session(), key, incomplete, sleep)
        del key
        if incomplete:                                                  # B1: before anything is saved
            raise fd.FundsError(f"incomplete answer: {describe(incomplete)}")
        manifest = {"rules": RULES, "commit": commit, "started_utc": start,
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
    if outcome != COMPLETE and (data / FOLDER).exists():                # interrupted after the rename, which is the last step
        outcome, detail = COMPLETE, f"interrupted after everything was saved ({detail})"
    twice = [c for c in incomplete if (c["table"], c["case"]) in seen]
    if twice and outcome != LATE:
        outcome, detail = REPEATED, describe(twice)
    write_log(data, outcome, detail, incomplete)
    if outcome == COMPLETE:
        odd = [f"{n} ({k.split('_')[0]})" for n, e in manifest["edges"].items() for k, ok in e.items() if not ok]
        print(f"Complete: {len(manifest['files'])} files in {data / FOLDER}")
        print(f"Tables whose first or last row is not the one of the calendar: {', '.join(odd) or 'none'}")
        return 0
    print(f"STOPPED, nothing was saved. {outcome}: {detail}")
    if incomplete and describe(incomplete) not in detail:
        print(f"Incomplete tables: {describe(incomplete)}")
    if outcome in (LATE, REPEATED):
        print(f"Do not launch it again: the owner decides, in {DECISIONS} (A2.2, B1 and D1.3).")
    return 1


def main(argv=None, *, data: Path = DATA, env_file: Path = REPO_ROOT / ".env", audit_result: Path = AUDIT_RESULT,
         repo: Path = REPO_ROOT, session=None, sleep=time.sleep) -> int:
    ap = argparse.ArgumentParser(description="Single download of Phase 8, M1")
    ap.add_argument("--launch", action="store_true", help="really download; without it, only the plan is shown")
    args = ap.parse_args(argv)
    show_plan(data)
    if not args.launch:
        print("Nothing was done. Add --launch to download.")
        return 0
    try:
        decision = check_may_start(data, audit_result, repo)
        commit = code_commit()
    except Refused as error:
        print(f"REFUSED: {error}")
        return 2
    return launch(data, env_file, commit=commit, decision=decision, session=session, sleep=sleep)


if __name__ == "__main__":
    sys.exit(main())
