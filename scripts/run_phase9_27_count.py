"""Phase 9, idea 2-7: count of the months with a change, and nothing else (amendments 6, 7 and 8).

    .venv\\Scripts\\python.exe -X utf8 scripts/run_phase9_27_count.py --expected-head <40-character hash>

It needs the yes of the owner for this count. It reads ``data/phase9_27``. It prints and saves the count with each source, the first and the last
month of the window and the checks of the data: no return, no rank, no market of any month and no month in which the signal changes.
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

import pandas as pd  # noqa: E402

import run_power_map as rpm  # noqa: E402
from download_phase9_27 import DATA, read_tables  # noqa: E402
from run_portfolio_bar import write_strict_json  # noqa: E402
from src import weak_signal as ws  # noqa: E402

OUT = REPO_ROOT / "experiments" / "phase-9-2-7-count-2"                # the first one stopped before counting


def work(tables: dict) -> ws.Result:
    main, witness, stops = {}, {}, []
    for fund in ws.FUNDS:
        events = {when: (float(d), float(s)) for when, d, s in tables[f"yahoo_events_{fund}"].itertuples()}
        for side, value in ((main, lambda: ws.from_tiingo(tables[f"tiingo_{fund}"], fund)), (witness, lambda: ws.from_yahoo(tables[f"yahoo_{fund}"], events, fund))):
            try:
                side[fund] = value()
            except ws.DataStopped as error:
                stops.append(str(error))
    if stops:                                                            # all of them, so one count shows every problem
        raise ws.DataStopped("; ".join(stops))
    return ws.run(pd.DataFrame(main), pd.DataFrame(witness))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--expected-head", required=True)
    args = ap.parse_args(argv)
    commit = rpm.check_repo(REPO_ROOT, args.expected_head)
    if OUT.exists():
        raise rpm.RunRefused(f"{OUT.name} exists: the count is done once before the card")
    start, result, record, stopped = rpm.utc_now(), None, None, None
    try:
        tables, record = read_tables(DATA)
        result = dataclasses.asdict(work(tables))
    except ws.DataStopped as error:
        stopped = str(error)
    OUT.mkdir(parents=True)
    write_strict_json(OUT / "count.json", {"idea": "2-7", "what": "months with a change (PF8), from the signal alone; no return, no rank, no market",
                                           "commit": commit, "started_utc": start, "finished_utc": rpm.utc_now(), "download": record,
                                           "stopped": stopped, "count": result, "versions": rpm.versions()})
    if stopped:
        print(f"stopped: {ascii(stopped)}")
        return 1
    print(f"months with a change, of {result['months']}: Tiingo {' or '.join(map(str, result['main']))}, Yahoo {' or '.join(map(str, result['witness']))}; {result['outcome']}")
    print(f"monthly returns that differ by more than {100 * ws.RETURN_TOL:g} points: {result['months_that_differ']} of {result['months_compared']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
