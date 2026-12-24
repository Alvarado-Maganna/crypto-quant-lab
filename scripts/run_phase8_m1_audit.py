"""The audit of Phase 8, M1: reads ``data/phase8_m1/``, applies the rules and writes the report. No network.

Rules: ``experiments/phase-8-m1-audit-rules.md`` (A3 to A10) and its addenda 1 (B2, B3) and 2 (D2, D3).
Output in ``experiments/phase-8-m1-audit/``:

- ``results.json`` and ``report.md``: counts, dates, pass or fail, and differences between sources without sign;
- ``run.json``: pass or fail, commit, times, sha256 of the data files and of the resolutions, and the log of the download.

Only if the whole M1 passes, the final prices are saved in ``data/phase8_m1_audited/`` (never committed), all or nothing:
``<fund>.parquet`` (raw open and close, their source, and the factor) and ``events_<fund>.parquet``. Their sha256 go to
``run.json``. A saved set is never overwritten: if an audit gives another one, the program refuses and writes nothing. If a
later audit does not pass, the set stays and the report says first that it must not be used (D3.2). Later steps may use it
only with a ``run.json`` that has ``"passes": true``, and to trade only the opens marked ``open_trades`` (D3.1).

``resolutions.json``, in the same folder, holds what the issuer or the owner decided (format: ``src/fund_audit.py``). This
program reads it and never writes it. While a decision is missing, its case stays "doubtful" and the fund does not pass.
The audit can be run again after adding decisions; the download cannot.

Usage (repo root)::

    .venv\\Scripts\\python.exe -X utf8 scripts/run_phase8_m1_audit.py
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (REPO_ROOT, REPO_ROOT / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import pandas as pd  # noqa: E402

import download_phase8_m1 as dl  # noqa: E402
from src import fund_audit as fa  # noqa: E402
from src.data.funds import error_place  # noqa: E402
from src.validation import assert_no_holdout  # noqa: E402

OUT = REPO_ROOT / "experiments" / "phase-8-m1-audit"
RESOLUTIONS = "resolutions.json"
AUDITED = "phase8_m1_audited"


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
                    "ratio": tables[f"tiingo_ratio_{f}"]["ratio"], "other_events": facts["yahoo"]["other_events"]}
    return funds, tables["fred_DGS3MO"]["rate"], manifest


def same_set(blobs: dict, folder: Path) -> bool:
    """Is the saved set the one of this audit? It compares contents, not bytes, and shows nothing."""
    if {p.name for p in folder.iterdir()} != set(blobs):
        return False
    try:
        return all(pd.read_parquet(io.BytesIO(b)).equals(pd.read_parquet(folder / n)) for n, b in blobs.items())
    except Exception:                                                   # noqa: BLE001 (a damaged file)
        return False


def save_audited(final: dict, folder: Path) -> str:
    """Save the final prices of an audit that passes: all or nothing, and never over another set (B2)."""
    blobs = {}
    for f in fa.FUNDS:
        for name, table in ((f, final[f]["prices"]), (f"events_{f}", final[f]["events"])):
            assert_no_holdout(table, require_dev=True)
            blobs[f"{name}.parquet"] = table.to_parquet()
    if folder.exists():
        if not same_set(blobs, folder):
            raise dl.Refused(f"{folder} has another set of audited prices, and it is never overwritten: the owner decides")
        return "the audited prices were already saved, and they are the same"
    partial = folder.with_name(folder.name + ".partial")
    shutil.rmtree(partial, ignore_errors=True)
    try:
        partial.mkdir(parents=True)
        for name, blob in blobs.items():
            (partial / name).write_bytes(blob)
        os.replace(partial, folder)
    finally:
        shutil.rmtree(partial, ignore_errors=True)
    return f"audited prices saved: {len(blobs)} files in {folder}"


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
        report, final = fa.audit_all(funds, rate, raw)
        audited = data / AUDITED
        if report["passes"]:
            note = save_audited(final, audited)
        elif audited.exists():
            report["saved_prices_must_not_be_used"] = True
            note = "WARNING: an earlier audit saved prices and this one does not pass. DO NOT USE THEM (D3.2)"
        else:
            note = "audited prices not saved: M1 does not pass"
    except json.JSONDecodeError:
        print("REFUSED: a JSON file is not well written (resolutions.json or the manifest)")
        return 2
    except (dl.Refused, fa.ResolutionError) as error:
        print(f"REFUSED: {error}")
        return 2
    except Exception as error:                                          # noqa: BLE001 (its text may hold prices)
        print(f"STOPPED, no report was written: {error_place(error)}")
        return 1
    out.mkdir(parents=True, exist_ok=True)
    run = {"passes": report["passes"], "commit": commit, "audited_utc": dl.utc_now(), "download": {k: manifest[k] for k in (
               "commit", "started_utc", "finished_utc", "window", "edges", "files")},
           "download_log": dl.read_log(data), "resolutions_sha256": sha256(path) if path.exists() else None,
           "audited_files": {p.name: sha256(p) for p in sorted(audited.glob("*.parquet"))}}
    write_text(out / "run.json", json.dumps(run, indent=1, allow_nan=False) + "\n")
    write_text(out / "report.md", fa.report_markdown(report))
    write_text(out / "results.json", json.dumps(report, indent=1, allow_nan=False) + "\n")
    for f, r in report["funds"].items():
        print(f"  {f}: {'passes' if r['passes'] else 'DOES NOT PASS'} "
              f"({len(r['failures'])} failures, {len(r['doubtful'])} doubtful)")
    print(f"  {note}")
    print(f"M1 {'passes' if report['passes'] else 'STOPS'}. Report: {out / 'report.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
