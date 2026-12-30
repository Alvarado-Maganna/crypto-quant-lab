"""Phase 9, idea 6-12: the single download of its signal (``experiments/phase-9-6-12-signal-note.md``; amendment 6, F3).

    .venv\\Scripts\\python.exe -X utf8 scripts/download_phase9_612.py --launch --expected-head <40-character hash>

It needs the yes of the owner for this download. Without ``--launch`` it only shows the plan and opens no connection.

- Two files: ``ie_data.xls``, by the link of the page of Shiller, and the ZIP with all the series of H.15 of the Federal Reserve Board. Neither lets anybody ask
  for dates, so each one is kept in memory and cut at October 2025 **before** anything of it is checked, shown or saved (F3).
- ``data/phase9_612`` keeps only the cut tables (month, price, earnings; day, rate) and ``download.json``: address, hour, bytes and sha256 of each original,
  and sha256 of each cut table.
- All or nothing, and once: it refuses to start if the folder exists. A technical failure saves nothing, so it can be launched again.
- It prints counts of rows and whether the checks of S5 are met. No price, earnings or rate, also in an error.
- ``--index-file``: if the site gives the file only to a browser, the owner saves it without opening it and this program reads it. He deletes it afterwards.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import io
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path
from urllib.parse import urljoin

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (REPO_ROOT, REPO_ROOT / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import pandas as pd  # noqa: E402
import requests  # noqa: E402

import run_power_map as rpm  # noqa: E402
from src import fund_audit, value_signal as vs  # noqa: E402

DATA = REPO_ROOT / "data" / "phase9_612"
PAGE = "https://shillerdata.com/"
BOARD = "https://www.federalreserve.gov/datadownload/Output.aspx?rel=H15&filetype=zip"
TABLES = {"index": "index_to_2025_10.csv", "bills": "bills_to_2025_10.csv"}


def get(url: str) -> bytes:
    answer = requests.get(url, timeout=300, headers={"User-Agent": "Mozilla/5.0"})
    if answer.status_code != 200:
        raise rpm.RunRefused(f"{url.split('?')[0]}: HTTP {answer.status_code}")
    return answer.content


def index_link(page: str) -> str:
    links = {urljoin(PAGE, html.unescape(x)) for x in re.findall(r"""["']([^"'\s]*/ie_data\.xls(?:\?[^"'\s]*)?)["']""", page)}
    if len({x.split("?")[0] for x in links}) != 1:
        raise rpm.RunRefused(f"the page of Shiller has {len(links)} links to ie_data.xls, not one")
    return sorted(links)[0]


def index_table(raw: bytes) -> pd.DataFrame:
    return vs.cut_index(vs.read_shiller(pd.read_excel(io.BytesIO(raw), sheet_name="Data", header=None)))


def bills_table(raw: bytes) -> pd.Series:
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = [n for n in z.namelist() if n.lower().endswith("_data.xml")]
        if len(names) != 1:
            raise vs.DataStopped(f"the ZIP of the Board has {len(names)} files of data, not one")
        with z.open(names[0]) as file:
            return vs.cut_bills(vs.read_board(file))


def read_tables(folder: Path) -> tuple[pd.DataFrame, pd.Series, dict]:
    """The two cut tables and their record. Each one must have the sha256 of its record."""
    record, raw = json.loads((folder / "download.json").read_text(encoding="utf-8")), {}
    for name, file in TABLES.items():
        raw[name] = (folder / file).read_bytes()
        if hashlib.sha256(raw[name]).hexdigest() != record[name]["sha256_cut"]:
            raise vs.DataStopped(f"{file}: its sha256 is not that of its record")
    index = pd.read_csv(io.BytesIO(raw["index"]), index_col="month", float_precision="round_trip")
    index.index = pd.PeriodIndex(index.index, freq="M")
    bills = pd.read_csv(io.BytesIO(raw["bills"]), index_col="day", parse_dates=["day"], float_precision="round_trip")["rate"]
    return index, bills, record


def save(folder: Path, index: pd.DataFrame, bills: pd.Series, record: dict) -> None:
    part = folder.with_name(folder.name + ".partial")
    shutil.rmtree(part, ignore_errors=True)
    part.mkdir(parents=True)
    texts = {"index": index.rename_axis("month").to_csv(lineterminator="\n"),
             "bills": bills.rename("rate").rename_axis("day").to_csv(lineterminator="\n", date_format="%Y-%m-%d")}
    for name, text in texts.items():
        (part / TABLES[name]).write_bytes(text.encode())
        record[name] |= {"rows": text.count("\n") - 1, "sha256_cut": hashlib.sha256(text.encode()).hexdigest()}
    (part / "download.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    part.rename(folder)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--launch", action="store_true")
    ap.add_argument("--expected-head")
    ap.add_argument("--index-file", type=Path)
    args = ap.parse_args(argv)
    if not args.launch:
        print(f"plan: ie_data.xls by the link of {PAGE}; {BOARD}. Both cut at {vs.LAST_DECISION} before saving. Nothing was opened.")
        return 0
    commit = rpm.check_repo(REPO_ROOT, args.expected_head)
    if DATA.exists():
        raise rpm.RunRefused("data/phase9_612 exists: the download is done once")
    record, raw = {"commit": commit}, {}
    for name in TABLES:
        if name == "index" and args.index_file:
            url, raw[name] = "saved by the owner with a browser from " + PAGE, args.index_file.read_bytes()
        else:
            url = index_link(get(PAGE).decode("utf-8", "replace")) if name == "index" else BOARD
            raw[name] = get(url)
        record[name] = {"url": url, "utc": rpm.utc_now(), "bytes": len(raw[name]), "sha256_original": hashlib.sha256(raw[name]).hexdigest()}
    save(DATA, index_table(raw["index"]), bills_table(raw["bills"]), record)
    index, bills, record = read_tables(DATA)
    print(f"saved: {record['index']['rows']} months and {record['bills']['rows']} days, all to {vs.LAST_DECISION} or before")
    vs.checked_index(index)
    vs.bill_yields(bills, fund_audit.expected_sessions())
    print("the checks of S5 are met")
    return 0


if __name__ == "__main__":
    sys.exit(main())
