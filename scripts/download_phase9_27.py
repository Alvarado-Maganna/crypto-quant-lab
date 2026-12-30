"""Phase 9, idea 2-7: the single download of its 16 funds (``experiments/phase-9-2-7-signal-note.md``, W1; amendment 7).

    .venv\\Scripts\\python.exe -X utf8 scripts/download_phase9_27.py --launch --expected-head <40-character hash>

It needs the yes of the owner for this download. Without ``--launch`` it only shows the plan.

- The requests are those of Phase 8 (``src/data/funds.py``): both dates in every one, a date after 2025-11-30 stops everything, the current price
  that Yahoo adds never leaves its function, and no message carries a price or the key.
- ``data/phase9_27`` keeps, for each fund, the rows of Tiingo, those of Yahoo and the events of Yahoo, with ``download.json``: rows, first and last
  day, name of the fund and sha256.
- An incomplete answer is a technical failure (B1 of Phase 8): a table with a close in fewer than 95 % of the sessions since 1996-03-12, or without
  any dividend.
- All or nothing, and once: it refuses to start if the folder exists. A technical failure saves nothing, so it can be launched again.
- It prints counts and dates.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import shutil
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (REPO_ROOT, REPO_ROOT / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import pandas as pd  # noqa: E402
import requests  # noqa: E402

import run_power_map as rpm  # noqa: E402
from src import weak_signal as ws  # noqa: E402
from src.data import funds as fd  # noqa: E402
from src.fund_audit import END, expected_sessions, iso, low_coverage, no_payment  # noqa: E402

DATA = REPO_ROOT / "data" / "phase9_27"
ENV = REPO_ROOT / ".env"
PAUSE_S = 1.0
FIRST_DAY = pd.Timestamp("1996-03-12", tz="UTC")                        # the 15 country funds began that day


def new_session() -> requests.Session:
    session = requests.Session()
    session.trust_env = False                   # a .netrc file could replace the Authorization header
    return session


def incomplete(name: str, fund: str, table: pd.DataFrame, dividends) -> list[str]:
    """What is missing in one table, in words without values. Only closes are asked for, because the count uses nothing else."""
    closes = table.index[(table["close"] > 0) & (table["close"] < float("inf"))]
    cases = (low_coverage(closes, "few sessions", fund, expected_sessions(FIRST_DAY, END)), no_payment(fund, dividends))
    return [f"{name}: {c['case']} ({c['found']} of {c['expected']})" for c in cases if c]


def collect(session, key: str) -> tuple[dict, dict]:
    """``(tables by file name, names of the funds)``, in memory."""
    tables, names, missing = {}, {}, []
    for fund in ws.FUNDS:
        card = fd.fetch_tiingo_meta(session, fund, key)
        if card["ticker"].upper() != fund:
            raise fd.FundsError(f"Tiingo {fund}: the ticker is not the one asked for")
        names[fund] = card["name"]
        time.sleep(PAUSE_S)
        tables[f"tiingo_{fund}"] = fd.fetch_tiingo_prices(session, fund, key, ws.START)[0]
        time.sleep(PAUSE_S)
        missing += incomplete(f"Tiingo {fund}", fund, tables[f"tiingo_{fund}"], tables[f"tiingo_{fund}"]["dividend"])
        table, events, _ = fd.fetch_yahoo(session, fund, ws.START)
        tables[f"yahoo_{fund}"] = table
        missing += incomplete(f"Yahoo {fund}", fund, table, [d for d, _ in events.values()])
        tables[f"yahoo_events_{fund}"] = pd.DataFrame([events[d] for d in sorted(events)], columns=["dividend", "split"], dtype=float,
                                                      index=pd.DatetimeIndex(pd.to_datetime(sorted(events), utc=True), name="date"))
        time.sleep(PAUSE_S)
    if missing:                                                          # after asking for all, so one attempt shows every problem
        raise fd.FundsError("incomplete answer: " + "; ".join(missing))
    return tables, names


def save(folder: Path, tables: dict, record: dict) -> None:
    part = folder.with_name(folder.name + ".partial")
    shutil.rmtree(part, ignore_errors=True)
    part.mkdir(parents=True)
    record["files"] = {}
    try:
        for name, table in tables.items():
            fd.check_dates(name, table.index, ws.START)                     # last look before the disk
            raw = table.rename_axis("date").to_csv(lineterminator="\n", date_format="%Y-%m-%d").encode()
            (part / f"{name}.csv").write_bytes(raw)
            record["files"][name] = {"rows": len(table), "first": iso(table.index[0]) if len(table) else None,
                                     "last": iso(table.index[-1]) if len(table) else None, "sha256": hashlib.sha256(raw).hexdigest()}
        (part / "download.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
        part.rename(folder)
    finally:
        shutil.rmtree(part, ignore_errors=True)


def read_tables(folder: Path) -> tuple[dict, dict]:
    """``(tables, record)``. Each file must have the sha256 of its record."""
    record, tables = json.loads((folder / "download.json").read_text(encoding="utf-8")), {}
    if set(record["files"]) != {f"{kind}_{fund}" for kind in ("tiingo", "yahoo", "yahoo_events") for fund in ws.FUNDS}:
        raise ws.DataStopped("the files of the download are not those of the 16 funds")
    for name, facts in record["files"].items():
        raw = (folder / f"{name}.csv").read_bytes()
        if hashlib.sha256(raw).hexdigest() != facts["sha256"]:
            raise ws.DataStopped(f"{name}: its sha256 is not that of its record")
        table = pd.read_csv(io.BytesIO(raw), index_col="date", float_precision="round_trip")
        table.index = pd.DatetimeIndex(pd.to_datetime(table.index, utc=True), name="date")
        tables[name] = table
    return tables, record


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--launch", action="store_true")
    ap.add_argument("--expected-head")
    args = ap.parse_args(argv)
    if not args.launch:
        print(f"plan: {', '.join(ws.FUNDS)}; Tiingo (32 requests) and Yahoo (16), {iso(ws.START)} to {iso(END)}. Nothing was opened.")
        return 0
    commit = rpm.check_repo(REPO_ROOT, args.expected_head)
    if DATA.exists():
        raise rpm.RunRefused("data/phase9_27 exists: the download is done once")
    record = {"commit": commit, "started_utc": rpm.utc_now()}
    try:
        tables, record["names"] = collect(new_session(), fd.read_env_key(ENV))
    except (fd.FundsError, fd.LateData) as error:                       # their messages are safe
        print(f"STOPPED, nothing was saved: {error}")
        return 1
    record["finished_utc"] = rpm.utc_now()
    save(DATA, tables, record)
    for name, x in record["files"].items():
        print(f"{name}: {x['rows']} rows, {x['first']} to {x['last']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
