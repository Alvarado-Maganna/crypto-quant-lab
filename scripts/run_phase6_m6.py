"""Run the Phase 6 M6 notebook of card 35 once. A finished card is never run again.

What it does (``experiments/run-card-35-decisions-f6.md`` W5, W6; ``experiments/run-card-35-decisions-2-f6.md`` W15;
``experiments/run-card-35-decisions-3-f6.md`` W16, W19, which govern where they differ; ``experiments/runs-decisions-f6.md``
T6, T7, T9; ``experiments/runs-decisions-2-f6.md`` T13, T14). It is ``scripts/run_phase6_m4.py`` for **one card**: the
generic parts are imported from that file, which is not changed.

0. Stops unless its log and the stamp of W5 are at their fixed paths (W19): ``USERPROFILE`` cannot move them.
1. Prints the paths of its log and of the stamp of W5. Stops unless HEAD is the full commit given with
   ``--expected-head``.
2. Stops if the laptop runs on battery (a state that cannot be read gives a warning and the run goes on).
3. Stops if the notebook cannot be read, if the log has a line it does not understand or lines that do not fit
   together, or if there is no log but the notebook on disk has outputs. It never guesses and never repairs.
4. Stops if the stamp of W5 exists and the log has no attempt (W6): the main computation would have started outside
   this launcher. Stops if any line of the stamp cannot be read, or has an attempt that is not an integer, is not a
   start in the log, or appears twice (W16 c).
5. Stops on any uncommitted change to a tracked file. The only exception: the notebook, already run by this launcher
   (the log says so), whose cells are still those of HEAD (only outputs differ).
6. T13: if the card is finished (the log says it finished at HEAD or an ancestor, its cells are the same there, at HEAD
   and on disk, and ``src/``, ``tests/`` and ``requirements.txt`` did not change since), it runs nothing. If the log says
   it finished but that no longer holds, it stops: the owner decides.
7. Stops if the notebook has outputs at HEAD (T1: committed without outputs), or if it already has 3 attempts (T7, T14).
8. Puts the attempt number in the environment variable ``PHASE6_M6_ATTEMPT`` (W15) and the expected HEAD in
   ``PHASE6_M6_HEAD`` (W16 b; the notebook stops without them), then runs the notebook with
   ``scripts/run_notebook.py`` (smoke test, then every cell; unchanged, imported). The launcher never reads a result:
   it only reads whether ``run_notebook.run`` returned True and whether a first cell started.
9. Attempts (T14): every start of the cells, and a start without an end; a failure before the first cell is
   ``not started`` and does not count. Before another attempt, a copy of a notebook that holds outputs is saved in
   Downloads. Keeps Windows awake while it runs. Logs every attempt (start, end, attempt, commit, finished / failed /
   not started, error type; no result) on screen and in ``C:\\Users\\Ivan Alejandro\\Downloads\\fase6-M6-bitacora-corrida-35.txt``.

It makes no commit. Usage, from the repo root (the same command again after a cut, at the same commit):

    .venv\\Scripts\\python.exe scripts\\run_phase6_m6.py --expected-head <full commit hash>

The command line has no option that changes the log or the stamp path (W16 d). The rehearsal and its tests change them
only through the arguments of ``launch()``.
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
import shutil
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]


def _load_m4():
    """``scripts/run_phase6_m4.py``, imported unchanged (its generic parts)."""
    spec = importlib.util.spec_from_file_location("run_phase6_m4", REPO / "scripts" / "run_phase6_m4.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


m4 = _load_m4()
LaunchStopped = m4.LaunchStopped
FINISHED, FAILED, NOT_STARTED = m4.FINISHED, m4.FAILED, m4.NOT_STARTED
MAX_ATTEMPTS = m4.MAX_ATTEMPTS                               # T7: at most 3 attempts (T14: what counts)

CARD = 35
NOTEBOOK = "notebooks/35_f81_regression_pooled.ipynb"
DOWNLOADS = Path.home() / "Downloads"
LOG_PATH = DOWNLOADS / "fase6-M6-bitacora-corrida-35.txt"          # W6
STAMP_PATH = DOWNLOADS / "fase6-M6-inicio-calculo-35.txt"          # W5 (written by the notebook, never here)
FIXED_LOG_PATH = Path(r"C:\Users\Ivan Alejandro\Downloads\fase6-M6-bitacora-corrida-35.txt")    # W19
FIXED_STAMP_PATH = Path(r"C:\Users\Ivan Alejandro\Downloads\fase6-M6-inicio-calculo-35.txt")    # W19, W5
ATTEMPT_VARIABLE = "PHASE6_M6_ATTEMPT"                             # W15
HEAD_VARIABLE = "PHASE6_M6_HEAD"                                   # W16 (b)
STAMP_LINE = re.compile(r"(?P<time>\d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC) \| HEAD (?P<head>[0-9a-f]{40}) \| "
                        r"attempt (?P<attempt>\S+) \| card 35: main computation starts \(pooled\.build_pooled_report\)")
safe_print = m4.safe_print


def read_log(log_path: Path) -> list[dict]:
    """The lines of the log (none if there is no file), as ``run_phase6_m4.read_log`` but for one notebook.

    Raises ``LaunchStopped`` naming every line that is not understood or does not fit the lines before it: an end must
    follow its own start; a start has the next attempt number and comes before any finished end."""
    if not Path(log_path).exists():
        return []
    text = Path(log_path).read_bytes().decode("utf-8", errors="replace")
    name = Path(NOTEBOOK).name
    rows, bad = [], []
    for n, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        m = m4.LOG_LINE.fullmatch(line)
        row = m.groupdict() if m else None
        if row:
            row["event"], row["attempt"] = row["event"].strip(), int(row["attempt"])
        if row is None or row["notebook"] != name or (row["event"] == "end") != (row["status"] is not None):
            bad.append(f"line {n} is not understood: {line[:200]!r}")
            continue
        if row["event"] == "start":
            fits = row["attempt"] == m4.attempts_so_far(rows, name) + 1 and not m4.finished_commits(rows, name)
        else:
            last = rows[-1] if rows else {}
            fits = last.get("event") == "start" and all(last[k] == row[k] for k in ("notebook", "attempt", "commit"))
        if not fits and not bad:
            bad.append(f"line {n} does not fit the lines before it (is a line missing?): {line[:200]!r}")
        rows.append(row)
    if text and not text.endswith("\n"):
        bad.append("the last line was cut (it has no line end)")
    if bad:
        raise LaunchStopped(f"the log {log_path} is damaged; the owner decides. " + "; ".join(bad))
    return rows


def check_fixed_paths() -> None:
    """W19: the log and the stamp of W5 are at their fixed paths; ``USERPROFILE`` cannot move them."""
    for what, path, fixed in (("log", LOG_PATH, FIXED_LOG_PATH), ("stamp of W5", STAMP_PATH, FIXED_STAMP_PATH)):
        if path != fixed:
            raise LaunchStopped(f"the {what} path is {path}, not the fixed path {fixed} (W19): is USERPROFILE changed?")


def check_stamp(stamp_path: Path, rows: list[dict]) -> None:
    """W16 (c): every line of the stamp has an integer attempt that is a start in the log, and no attempt twice."""
    if not Path(stamp_path).exists():
        return
    text = Path(stamp_path).read_bytes().decode("utf-8", errors="replace")
    starts = {r["attempt"] for r in rows if r["event"] == "start" and r["notebook"] == Path(NOTEBOOK).name}
    seen, bad = set(), []
    for n, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        m = STAMP_LINE.fullmatch(line)
        if m is None:
            bad.append(f"line {n} is not understood: {line[:200]!r}")
        elif not re.fullmatch(r"[1-9][0-9]*", m["attempt"]):
            bad.append(f"line {n}: attempt {m['attempt']!r} is not an integer")
        elif int(m["attempt"]) not in starts:
            bad.append(f"line {n}: attempt {m['attempt']} is not a start in the log")
        elif int(m["attempt"]) in seen:
            bad.append(f"line {n}: attempt {m['attempt']} appears twice")
        else:
            seen.add(int(m["attempt"]))
    if bad:
        raise LaunchStopped(f"the stamp of W5 ({stamp_path}) does not fit the log (W16 c); the owner decides. "
                            + "; ".join(bad))


def check_before(repo: Path, expected_head: str, log_path: Path, stamp_path: Path, power=m4.power_source,
                 out=safe_print) -> tuple[str, bool]:
    """Every check before the run; returns ``(HEAD, True if the card must run)`` or raises ``LaunchStopped``."""
    if not re.fullmatch(r"[0-9a-f]{40}", expected_head or ""):
        raise LaunchStopped("--expected-head must be a full 40-character commit hash")
    head = m4.git(repo, "rev-parse", "HEAD").strip()
    if head != expected_head:
        raise LaunchStopped(f"HEAD is {head}, not the expected {expected_head}")
    src = power()
    if src == "battery":
        raise LaunchStopped("the laptop is on battery: plug it in and launch again")
    if src != "ac":
        out("WARNING: the power source could not be read; the run goes on. Keep the laptop plugged in.")
    on_disk = m4.disk_notebook(repo, NOTEBOOK)
    rows = read_log(log_path)
    name = Path(NOTEBOOK).name
    if not rows and m4.has_outputs(on_disk):
        raise LaunchStopped(f"there is no log ({log_path}) but {NOTEBOOK} has outputs. Was the log moved or deleted? "
                            "The owner decides")
    if Path(stamp_path).exists() and not m4.attempts_so_far(rows, name):
        raise LaunchStopped(f"the stamp of W5 exists ({stamp_path}) but the log has no attempt: the main computation "
                            "started outside this launcher (W6). The owner decides")
    check_stamp(stamp_path, rows)

    for line in m4.git(repo, "status", "--porcelain", "--untracked-files=no").splitlines():
        rel = line[3:].strip().strip('"')
        if rel != NOTEBOOK or line[:2] not in (" M", "M ", "MM"):
            raise LaunchStopped(f"uncommitted change to a tracked file: {line.strip()}")
        if not m4.attempts_so_far(rows, name):
            raise LaunchStopped(f"{rel} has uncommitted changes and the log does not say that this launcher ran it")
        if m4.cells_of(on_disk) != m4.cells_of(m4.committed_notebook(repo, rel)):
            raise LaunchStopped(f"{rel}: its cells differ from the commit (only outputs may differ)")

    if m4.is_finished(repo, rows, NOTEBOOK, on_disk):
        out(f"card {CARD}: finished; it is not run again (T13)")
        return head, False
    if m4.has_outputs(m4.committed_notebook(repo, NOTEBOOK)):
        raise LaunchStopped(f"{NOTEBOOK} is not finished and has outputs at HEAD (T1: committed without outputs)")
    if m4.attempts_so_far(rows, name) >= MAX_ATTEMPTS:
        raise LaunchStopped(f"{name} already has {MAX_ATTEMPTS} attempts in the log (T7, T14): the owner decides")
    return head, True


def launch(expected_head: str, *, repo: Path = REPO, log_path: Path = LOG_PATH, stamp_path: Path = STAMP_PATH,
           copies_dir: Path = DOWNLOADS, runner=None, power=m4.power_source, awake=(m4.keep_awake, m4.release_awake),
           out=safe_print) -> int:
    """Checks, then the run; 0 if the card is finished at the end, 1 otherwise."""
    out(f"log: {log_path}")
    out(f"stamp of W5 (checked here, written only by the notebook): {stamp_path}")
    try:
        check_fixed_paths()
        head, pending = check_before(repo, expected_head, log_path, stamp_path, power=power, out=out)
    except LaunchStopped as exc:
        out(f"STOP before any run: {exc}")
        return 1
    if not pending:
        out(f"card {CARD} is finished: there is nothing to run")
        return 0
    runner = m4.load_runner() if runner is None else runner
    hold, release = awake
    if hold():
        out("sleep prevented while the launcher runs (SetThreadExecutionState)")
    else:
        out("WARNING: could not ask Windows to stay awake; check the sleep settings while it runs")
    path = repo / NOTEBOOK
    name = path.name
    try:
        try:
            attempt = m4.attempts_so_far(read_log(log_path), name) + 1
            held = m4.has_outputs(m4.disk_notebook(repo, NOTEBOOK))
        except LaunchStopped as exc:
            out(f"STOP before {name}: {exc}")
            return 1
        if held:
            stamp = pd.Timestamp.now(tz="UTC").strftime("%Y%m%dT%H%M%SZ")
            copy = Path(copies_dir) / f"fase6-M6-{path.stem}-before-attempt{attempt}-{stamp}.ipynb"
            shutil.copy2(path, copy)
            out(f"{name} held outputs of an earlier attempt: copied to {copy}")
        os.environ[ATTEMPT_VARIABLE] = str(attempt)                 # W15, W16 (a): read by the notebook for the stamp
        os.environ[HEAD_VARIABLE] = head                            # W16 (b): the notebook asserts HEAD equals it
        m4.log_line(log_path, f"{m4.now_utc()} | start | {name} | attempt {attempt} | commit {head}", out)
        lines = []

        def collect(text, lines=lines):
            lines.append(str(text))
            out(text)
        try:
            ok = runner(path, log=collect)
            err = "" if ok else f" | {m4.error_type(lines)}"
        except KeyboardInterrupt:
            ok, err = False, " | KeyboardInterrupt"
        except Exception as exc:             # noqa: BLE001 - logged by type and the run stops
            ok, err = False, f" | {type(exc).__name__}"
        started = any(re.match(r"cell \d+ \[1\] started", line) for line in lines)
        status = FINISHED if ok else FAILED if started else NOT_STARTED
        m4.log_line(log_path, f"{m4.now_utc()} | end   | {name} | attempt {attempt} | commit {head} | {status}{err}", out)
        if not ok:
            out(f"STOP: {name} {status} (technical failure). "
                + ("No cell ran, so this attempt does not count (T14). " if status == NOT_STARTED else "")
                + "Nothing is fixed, rerun or committed until the owner is back (W6); then T6, T7 and T14.")
            return 1
    finally:
        release()
    out(f"card {CARD} finished at commit {head}. Next (not done here): the run commit (T9, W9).")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Run the Phase 6 M6 notebook of card 35 (run-card-35-decisions-f6.md "
                                             "W6; run-card-35-decisions-3-f6.md W16, W19; runs-decisions T9, T13, T14).",
                                 allow_abbrev=False)
    ap.add_argument("--expected-head", required=True, help="the full commit hash the run must start from")
    args = ap.parse_args(argv)                  # W16 (d): no option changes the log or the stamp path
    return launch(args.expected_head)


if __name__ == "__main__":
    sys.exit(main())
