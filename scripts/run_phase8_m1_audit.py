"""The audit of Phase 8, M1: reads ``data/phase8_m1/``, applies the rules and writes the report. No network.

Rules: ``experiments/phase-8-m1-audit-rules.md`` (A3 to A10) and its addenda 1 (B2, B3), 2 (D2, D3),
3 (E2), 4 (F1 to F4), 5 (H2 to H4, H6), 6 (J1 to J4, J7), 7 (K1 to K3),
8 (L1), 9 (M2, M4), 10 (N1, N4, N5, N7) and 11 (P1, P2, P4). Output in ``experiments/phase-8-m1-audit/``:

- ``results.json`` and ``report.md``: counts, dates, pass or fail, and differences between sources without sign;
- ``run.json``: pass or fail, commit, times, sha256 of the data files and of the resolutions, and the log of the download.

**Which data it audits.** Only the files whose sha256 are in the last commit, in ``download.json`` of the same folder, which
was written before the audit. This program never writes in ``data/phase8_m1/``.

**The third witness (addenda 5 to 7).** It is used only if ``witness.json`` of the same folder is in the last commit. Then the files
of ``data/phase8_m1_witness/`` must be exactly those, and their sha256 are checked before any is opened. Without that commit,
the audit is the one of addenda 1 to 4, with the years of the issuer of K3.

**Saving the final prices** is another order, ``--save``, that the owner gives after reading and committing the report (E2.3).
It works only if the whole M1 passes, ``resolutions.json`` is the one of the last commit (F4, R4) and the committed report
comes out again from the same data and resolutions. It writes no new report. The prices go to
``data/phase8_m1_audited/`` (never committed), all or nothing:
``<fund>.parquet`` (raw open and close, their source, and the factor) and ``events_<fund>.parquet``. Their sha256 go to
``run.json``. A saved set is never overwritten: if an audit gives another one, the program refuses and writes nothing. If a
later audit does not pass, the set stays and the report says first that it must not be used (D3.2). Later steps may use it
only with a ``run.json`` that has ``"passes": true``, and to trade only the opens marked ``open_trades`` (D3.1).

``resolutions.json``, in the same folder, holds what the issuer or the owner decided (format: ``src/fund_audit.py``). This
program reads it and never writes it. It must be the one of the last commit, and so must ``issuer-payments.json`` if it exists: if
not, the audit stops before any file of data is opened (N7). It also stops there if both files do not say the same of SPY, EFA, EEM
or IEF (P4). While a decision is missing, its case stays "doubtful" and the fund
does not pass.
The audit can be run again after adding decisions; the download cannot.

Usage (repo root)::

    .venv\\Scripts\\python.exe -X utf8 scripts/run_phase8_m1_audit.py
    .venv\\Scripts\\python.exe -X utf8 scripts/run_phase8_m1_audit.py --save
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (REPO_ROOT, REPO_ROOT / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import pandas as pd  # noqa: E402

import download_phase8_m1 as dl  # noqa: E402
import run_power_map as rpm  # noqa: E402  (repository helpers)
from src import fund_audit as fa  # noqa: E402
from src.data import witness as wt  # noqa: E402
from src.data.funds import error_place  # noqa: E402
from src.data.order_book import _retry_if_locked  # noqa: E402  (Windows: a folder that another program holds for a moment)
from src.validation import assert_no_holdout  # noqa: E402

OUT = REPO_ROOT / "experiments" / "phase-8-m1-audit"
RESOLUTIONS = "resolutions.json"
ISSUER_PAYMENTS = "issuer-payments.json"
DOWNLOAD = "download.json"
AUDITED = "phase8_m1_audited"
WITNESS = "witness.json"
WITNESS_FOLDER = "phase8_m1_witness"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def committed(path: Path, repo: Path) -> bytes | None:
    """The bytes of a file in the last commit; None if it is not there."""
    done = subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{path.relative_to(repo).as_posix()}"], capture_output=True)
    return done.stdout if done.returncode == 0 else None


def as_committed(path: Path, repo: Path) -> bytes | None:
    """N7: the bytes of a file of decisions or records, which must be the ones of the last commit; None if it is in neither."""
    raw = path.read_bytes() if path.exists() else None
    if raw != committed(path, repo):
        raise dl.Refused(f"{path.name} is not the one of the last commit: commit it first (N7)")
    return raw


def check_download(folder: Path, record: bytes | None, name: str = DOWNLOAD) -> None:
    """The files of ``folder`` are exactly those of the committed ``name``. Nothing is opened before."""
    if record is None:
        raise dl.Refused(f"{name} is not committed: it says which data are audited")
    facts = json.loads(record)
    expected = {n: f["sha256"] for n, f in facts["files"].items()} | {"manifest.json": facts["manifest_sha256"]}
    found = {p.name: sha256(p) for p in folder.iterdir()}
    wrong = sorted(n for n in expected.keys() | found.keys() if expected.get(n) != found.get(n))
    if wrong:
        raise dl.Refused(f"the data are not the ones of the committed {name}: {', '.join(wrong)}")


def load(folder: Path, record: bytes | None) -> tuple[dict, pd.Series, dict]:
    """``(funds, rate, manifest)``. Every file must have the sha256 written by the download, and the one of ``record``
    (the committed ``download.json``)."""
    path = folder / "manifest.json"
    if not path.exists():
        raise dl.Refused(f"there is no complete download in {folder}")
    check_download(folder, record)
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
                    "adjusted": tables[f"tiingo_adjusted_{f}"]["adjusted"], "other_events": facts["yahoo"]["other_events"]}
    return funds, tables["fred_DGS3MO"]["rate"], manifest


def load_witness(folder: Path, record: bytes | None) -> tuple[dict | None, dict | None]:
    """``{fund: rows of the third witness}`` and ``{fund: {file: rows}}``; None if ``witness.json`` (``record``) is not in the
    last commit."""
    if record is None:
        return None, None
    if not folder.exists():
        raise dl.Refused(f"{WITNESS} is committed and there is no {folder}")
    check_download(folder, record, WITNESS)
    pieces: dict = {f: {} for f in fa.FUNDS}
    for name, facts in json.loads(record)["files"].items():
        pieces[facts["fund"]][name] = wt.read_witness((folder / name).read_bytes())
    if not all(pieces.values()):
        raise dl.Refused(f"{WITNESS} does not have the seven funds")
    return {f: wt.join(list(p.values())) for f, p in pieces.items()}, pieces


def as_files(final: dict) -> dict:
    """``{file name: bytes}`` of the final prices and events."""
    blobs = {}
    for f in fa.FUNDS:
        for name, table in ((f, final[f]["prices"]), (f"events_{f}", final[f]["events"])):
            assert_no_holdout(table, require_dev=True)
            blobs[f"{name}.parquet"] = table.to_parquet()
    return blobs


def refuse_another_set(blobs: dict, folder: Path) -> None:
    """A saved set is never overwritten: if there is one, it must be the one of this audit. It compares contents, not
    bytes, and shows nothing."""
    if not folder.exists():
        return
    same = {p.name for p in folder.iterdir()} == set(blobs)
    try:
        same = same and all(pd.read_parquet(io.BytesIO(b)).equals(pd.read_parquet(folder / n)) for n, b in blobs.items())
    except Exception:                                                   # noqa: BLE001 (a damaged file)
        same = False
    if not same:
        raise dl.Refused(f"{folder} has another set of audited prices, and it is never overwritten: the owner decides")


def save_audited(blobs: dict, folder: Path, sleep=time.sleep) -> None:
    """All or nothing. If Windows does not allow the folder to be renamed, it tries again for some seconds."""
    partial = folder.with_name(folder.name + ".partial")
    shutil.rmtree(partial, ignore_errors=True)
    try:
        partial.mkdir(parents=True)
        for name, blob in blobs.items():
            (partial / name).write_bytes(blob)
        _retry_if_locked(lambda: os.replace(partial, folder), sleep=sleep)
    finally:
        shutil.rmtree(partial, ignore_errors=True)


def committed_run(texts: dict, facts: dict, out: Path, repo: Path) -> dict:
    """``run.json`` of the last commit, if the committed report is ``texts`` and its data and resolutions are ``facts``."""
    try:
        old = {n: rpm.git(repo, "show", f"HEAD:{(out / n).relative_to(repo).as_posix()}") for n in [*texts, "run.json"]}
    except subprocess.CalledProcessError:
        raise dl.Refused("the report is not committed: read it and commit it first (E2.3)") from None
    run = json.loads(old.pop("run.json"))
    if any(run.get(k) != facts.get(k) for k in {*facts, "witness"}):
        raise dl.Refused("the data or the resolutions are not the ones of the committed report: audit again (E2.3)")
    if old != texts:
        raise dl.Refused("this audit does not give the committed report again (E2.3)")
    return run


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def main(argv=None, *, data: Path = dl.DATA, out: Path = OUT, repo: Path = REPO_ROOT, sleep=time.sleep) -> int:
    ap = argparse.ArgumentParser(description="Audit of Phase 8, M1")
    ap.add_argument("--save", action="store_true", help="save the final prices of the report that is already committed")
    save = ap.parse_args(argv or []).save
    path, audited = out / RESOLUTIONS, data / AUDITED
    try:
        commit = dl.code_commit()
        raw = as_committed(path, repo) or b"{}"
        payments = as_committed(out / ISSUER_PAYMENTS, repo)
        fa.check_the_two_records(fa.read_resolutions(json.loads(raw)), json.loads(payments) if payments else None)              # P4
        funds, rate, manifest = load(data / dl.FOLDER, committed(out / DOWNLOAD, repo))
        record = committed(out / WITNESS, repo)
        witnesses, witness_files = load_witness(data / WITNESS_FOLDER, record)
        if record is None and ((out / WITNESS).exists() or (data / WITNESS_FOLDER).exists()):
            print(f"  NOTE: {WITNESS} is not committed, so the third witness is not used (H1)")
        report, final = fa.audit_all(funds, rate, json.loads(raw), witnesses, witness_files)
        blobs = as_files(final) if report["passes"] else {}
        if report["passes"]:
            refuse_another_set(blobs, audited)
        elif audited.exists():
            report["saved_prices_must_not_be_used"] = True              # D3.2
        texts = {"report.md": fa.report_markdown(report), "results.json": json.dumps(report, indent=1, allow_nan=False) + "\n"}
        facts = {"download": {k: manifest[k] for k in ("commit", "started_utc", "finished_utc", "window", "edges", "files")},
                 "resolutions_sha256": hashlib.sha256(raw).hexdigest()}
        if record is not None:
            facts["witness"] = {"record_sha256": hashlib.sha256(record).hexdigest(), "files": json.loads(record)["files"]}
        if save:
            if not report["passes"]:
                raise dl.Refused("M1 does not pass: its prices are not saved (E2.3)")
            run = committed_run(texts, facts, out, repo)                # F4, R4: as_committed already checked the resolutions
            if not audited.exists():
                save_audited(blobs, audited, sleep)
            run |= {"saved_utc": dl.utc_now(), "saved_with_commit": commit}
        else:
            run = {"passes": report["passes"], "commit": commit, "audited_utc": dl.utc_now(), **facts,
                   "download_log": dl.read_log(data)}
        saved = report["passes"] and audited.exists()
        run["audited_files"] = {n: sha256(audited / n) for n in sorted(blobs)} if saved else {}
    except json.JSONDecodeError:
        print("REFUSED: a JSON file is not well written (resolutions.json, issuer-payments.json, download.json, the "
              "manifest or run.json, witness.json)")
        return 2
    except (dl.Refused, fa.ResolutionError, wt.WitnessError) as error:
        print(f"REFUSED: {error}")
        return 2
    except Exception as error:                                          # noqa: BLE001 (its text may hold prices)
        print(f"STOPPED, nothing was written in {out.name}: {error_place(error)}")
        return 1
    write_text(out / "run.json", json.dumps(run, indent=1, allow_nan=False) + "\n")
    if save:
        print(f"Audited prices saved: {len(blobs)} files in {audited}. Their sha256 are in run.json: commit it.")
        return 0
    for name, text in texts.items():
        write_text(out / name, text)
    for f, r in report["funds"].items():
        print(f"  {f}: {'passes' if r['passes'] else 'DOES NOT PASS'} "
              f"({len(r['failures'])} failures, {len(r['doubtful'])} doubtful)")
    if report.get("saved_prices_must_not_be_used"):
        print("  WARNING: an earlier audit saved prices and this one does not pass. DO NOT USE THEM (D3.2)")
    print(f"M1 {'passes' if report['passes'] else 'STOPS'}. This order saves no prices. Report: {out / 'report.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
