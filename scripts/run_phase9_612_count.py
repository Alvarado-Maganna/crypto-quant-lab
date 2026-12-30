"""Phase 9, idea 6-12: count of the months with a change, and nothing else (amendment 6, F1).

    .venv\\Scripts\\python.exe -X utf8 scripts/run_phase9_612_count.py --expected-head <40-character hash>

It needs the yes of the owner for this count. It reads the two tables, already cut at October 2025, that ``scripts/download_phase9_612.py`` left in
``data/phase9_612``. It opens no price of SPY. It prints and saves the number of months with a change, the first and the last month of the window and
the checks of the data: not the months in which the signal changes.
"""

from __future__ import annotations

import argparse
import dataclasses
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (REPO_ROOT, REPO_ROOT / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import run_power_map as rpm  # noqa: E402
from download_phase9_612 import read_tables  # noqa: E402
from run_portfolio_bar import write_strict_json  # noqa: E402
from src import fund_audit, value_signal as vs  # noqa: E402

DATA = REPO_ROOT / "data" / "phase9_612"
OUT = REPO_ROOT / "experiments" / "phase-9-6-12-count"


def work(folder: Path) -> tuple[vs.Count, dict]:
    index, bills, record = read_tables(folder)
    return vs.count_changes(vs.held(vs.spreads(index, bills, fund_audit.expected_sessions()))), record


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--expected-head", required=True)
    args = ap.parse_args(argv)
    commit = rpm.check_repo(REPO_ROOT, args.expected_head)
    if OUT.exists():
        raise rpm.RunRefused(f"{OUT} exists: the count is done once before the card")
    start = rpm.utc_now()
    count, record, stopped = None, None, None
    try:
        result, record = work(DATA)
        count = dataclasses.asdict(result)
    except vs.DataStopped as error:
        stopped = str(error)
    OUT.mkdir(parents=True)
    write_strict_json(OUT / "count.json", {"idea": "6-12", "what": "months with a change (PF8), from the signal alone; no price of SPY, no return",
                                           "commit": commit, "started_utc": start, "finished_utc": rpm.utc_now(), "files": record,
                                           "stopped": stopped, "count": count, "versions": rpm.versions()})
    print(f"stopped: {ascii(stopped)}" if stopped else f"months with a change: {count['months_with_a_change']} of {count['months']}; 30 or more: {count['reaches_30']}")
    return 1 if stopped else 0


if __name__ == "__main__":
    sys.exit(main())
