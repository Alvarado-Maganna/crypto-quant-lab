"""Phase 9: the 3-month rate of PF3, from the H.15 release of the Federal Reserve Board (``experiments/phase-9-2-7-audit-rules.md``, D7).

    .venv\\Scripts\\python.exe -X utf8 scripts/download_phase9_rate.py --launch --expected-head <40-character hash>

It needs the yes of the owner for this download. Without ``--launch`` it only shows the plan. The ZIP with all the series stays in memory, only the series of
PF3 is read, and it is cut at November 2025 before anything is checked, shown or saved. ``data/phase9_rate`` keeps the cut table and its record. All or
nothing, and once. It prints the number of days, never a rate.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import shutil
import sys
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (REPO_ROOT, REPO_ROOT / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import pandas as pd  # noqa: E402

import run_power_map as rpm  # noqa: E402
from download_phase9_612 import BOARD, get  # noqa: E402
from src import value_signal as vs  # noqa: E402

DATA = REPO_ROOT / "data" / "phase9_rate"
SERIES = "RIFLGFCM03_N.B"                                # 3-month constant maturity, investment basis, daily; FRED shows it as DGS3MO
LAST = pd.Period("2025-11", "M")
FILE = "rate_to_2025_11.csv"


def rate_table(raw: bytes) -> pd.Series:
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = [n for n in z.namelist() if n.lower().endswith("_data.xml")]
        if len(names) != 1:
            raise vs.DataStopped(f"the ZIP of the Board has {len(names)} files of data, not one")
        with z.open(names[0]) as file:
            rate = vs.read_board(file, SERIES, LAST)
    rate = rate[rate.index <= LAST.end_time.normalize()]                 # a second cut, as in 6-12
    if not rate.between(-1, 20).all():
        raise vs.DataStopped("a rate is not between -1 and 20 %")
    return rate


def read_rate(folder: Path) -> tuple[pd.Series, dict]:
    record, raw = json.loads((folder / "download.json").read_text(encoding="utf-8")), (folder / FILE).read_bytes()
    if hashlib.sha256(raw).hexdigest() != record["sha256_cut"]:
        raise vs.DataStopped(f"{FILE}: its sha256 is not that of its record")
    table = pd.read_csv(io.BytesIO(raw), index_col="day", float_precision="round_trip")
    return pd.Series(table["rate"].to_numpy(), index=pd.DatetimeIndex(pd.to_datetime(table.index, utc=True)), name="rate"), record


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--launch", action="store_true")
    ap.add_argument("--expected-head")
    args = ap.parse_args(argv)
    if not args.launch:
        print(f"plan: {SERIES} from {BOARD}, cut at {LAST} before saving. Nothing was opened.")
        return 0
    commit = rpm.check_repo(REPO_ROOT, args.expected_head)
    if DATA.exists():
        raise rpm.RunRefused("data/phase9_rate exists: the download is done once")
    raw = get(BOARD)
    record = {"commit": commit, "url": BOARD, "series": SERIES, "utc": rpm.utc_now(), "bytes": len(raw), "sha256_original": hashlib.sha256(raw).hexdigest()}
    rate = rate_table(raw)
    text = rate.rename("rate").rename_axis("day").to_csv(lineterminator="\n", date_format="%Y-%m-%d").encode()
    record |= {"days": len(rate), "first": f"{rate.index[0]:%Y-%m-%d}", "last": f"{rate.index[-1]:%Y-%m-%d}", "sha256_cut": hashlib.sha256(text).hexdigest()}
    part = DATA.with_name(DATA.name + ".partial")
    shutil.rmtree(part, ignore_errors=True)
    try:
        part.mkdir(parents=True)
        (part / FILE).write_bytes(text)
        (part / "download.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
        part.rename(DATA)
    finally:
        shutil.rmtree(part, ignore_errors=True)
    print(f"saved: {record['days']} days, {record['first']} to {record['last']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
