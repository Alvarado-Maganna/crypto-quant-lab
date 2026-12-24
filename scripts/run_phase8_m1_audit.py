"""The audit of Phase 8, M1: reads ``data/phase8_m1/``, applies the rules and writes the report. No network.

Rules: ``experiments/phase-8-m1-audit-rules.md`` (A3 to A10). Output in ``experiments/phase-8-m1-audit/``:

- ``results.json`` and ``report.md``: counts, dates, pass or fail, and differences between sources without sign;
- ``run.json``: commit, times, sha256 of the data files and of the resolutions, and the log of the download.

``resolutions.json``, in the same folder, holds what the issuer or the owner decided (format: ``src/fund_audit.py``). This
program reads it and never writes it. While a decision is missing, its case stays "doubtful" and the fund does not pass.
The audit can be run again after adding decisions; the download cannot.

Usage (repo root)::

    .venv\\Scripts\\python.exe -X utf8 scripts/run_phase8_m1_audit.py
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (REPO_ROOT, REPO_ROOT / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import pandas as pd  # noqa: E402

import download_phase8_m1 as dl  # noqa: E402
from src import fund_audit as fa  # noqa: E402
from src.validation import assert_no_holdout  # noqa: E402

OUT = REPO_ROOT / "experiments" / "phase-8-m1-audit"
RESOLUTIONS = "resolutions.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(folder: Path) -> tuple[dict, pd.Series, dict]:
    """``(funds, rate, manifest)``. Every file must have the sha256 written by the download."""
    path = folder / "manifest.json"
    if not path.exists():
        raise dl.Refused(f"there is no complete download in {folder}")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    tables = {}
    for name, facts in manifest["files"].items():
        if sha256(folder / name) != facts["sha256"]:
            raise dl.Refused(f"{name} is not the file that was downloaded")
        table = pd.read_parquet(folder / name)
        assert_no_holdout(table, require_dev=True)
        tables[name.removesuffix(".parquet")] = table
    funds = {}
    for f in fa.FUNDS:
        facts, events = manifest["funds"][f], tables[f"yahoo_events_{f}"]
        funds[f] = {"tiingo": tables[f"tiingo_{f}"], "yahoo": tables[f"yahoo_{f}"],
                    "yahoo_events": {d: (a, b) for d, a, b in zip(events.index, events["dividend"], events["split"])},
                    "ticker": facts["tiingo"]["ticker"], "name": facts["tiingo"]["name"],
                    "adj_check": facts["adjusted_close_check"]}
    return funds, tables["fred_DGS3MO"]["rate"], manifest


def write_text(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")


def main(argv=None, *, data: Path = dl.DATA, out: Path = OUT) -> int:
    if argv:
        print("This program takes no options.")
        return 2
    try:
        commit = dl.code_commit()
        funds, rate, manifest = load(data / dl.FOLDER)
        path = out / RESOLUTIONS
        raw = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        report, _ = fa.audit_all(funds, rate, raw)
    except json.JSONDecodeError:
        print("REFUSED: a JSON file is not well written (resolutions.json or the manifest)")
        return 2
    except (dl.Refused, fa.ResolutionError) as error:
        print(f"REFUSED: {error}")
        return 2
    out.mkdir(parents=True, exist_ok=True)
    run = {"commit": commit, "audited_utc": dl.utc_now(), "download": {k: manifest[k] for k in (
               "commit", "started_utc", "finished_utc", "window", "edges", "files")},
           "download_log": dl.read_log(data), "resolutions_sha256": sha256(path) if path.exists() else None}
    write_text(out / "run.json", json.dumps(run, indent=1, allow_nan=False) + "\n")
    write_text(out / "report.md", fa.report_markdown(report))
    write_text(out / "results.json", json.dumps(report, indent=1, allow_nan=False) + "\n")
    for f, r in report["funds"].items():
        print(f"  {f}: {'passes' if r['passes'] else 'DOES NOT PASS'} "
              f"({len(r['failures'])} failures, {len(r['doubtful'])} doubtful)")
    print(f"M1 {'passes' if report['passes'] else 'STOPS'}. Report: {out / 'report.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
