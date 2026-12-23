"""Run the Phase 7 M3 notebook of card 38 once. A finished card is never run again.

What it does (``experiments/phase-7-m3-decisions.md`` RB15-RB17 and RB20; ``experiments/phase-7-m3-decisions-2.md``
RB28 d, RB29 and RB31). It is ``scripts/run_phase6_m6.py`` for card 38: the generic parts are imported from
``scripts/run_phase6_m4.py``, which is not changed.

0. Stops unless its log and the stamp of RB16 are at their fixed paths: ``USERPROFILE`` cannot move them.
1. Prints the paths of its log and of the stamp of RB16. Stops unless HEAD is the full commit given with
   ``--expected-head``. RB28 d: stops unless the notebook's cells at HEAD (type and code, without outputs) have the
   sha256 ``CELLS_SHA256`` written here, the one of the reviewed notebook.
2. Stops if the laptop runs on battery (a state that cannot be read gives a warning and the run goes on).
3. Stops if the notebook cannot be read, if the log has a line it does not understand or lines that do not fit
   together, or if there is no log but the notebook on disk has outputs. It never guesses and never repairs.
4. Stops if the stamp of RB16 exists and the log has no attempt: the main computation would have started outside this
   launcher. Stops if any line of the stamp cannot be read, or has an attempt that is not an integer, is not a start in
   the log, or appears twice. RB29: stops if Downloads has a copy of this notebook that the log does not explain (a
   copy after attempt k with status s needs the end of attempt k with status s; a copy before attempt k needs the
   start of attempt k - 1; any other name is unknown).
5. RB31: stops on any uncommitted change or untracked file (``git status --porcelain --untracked-files=all``). The only
   exception: the notebook, already run by this launcher (the log says so), whose cells are still those of HEAD (only
   outputs differ).
6. RB17: if the card is finished (the log says it finished at HEAD or an ancestor, its cells are the same there, at HEAD
   and on disk, and ``src/``, ``tests/`` and ``requirements.txt`` did not change since), it runs nothing. If the log says
   it finished but that no longer holds, it stops: the owner decides.
7. Stops if the notebook has outputs at HEAD (RB14: committed without outputs), or if it already has 3 attempts (RB17).
8. Puts the attempt number in the environment variable ``PHASE7_M3_ATTEMPT`` and the expected HEAD in ``PHASE7_M3_HEAD``
   (RB15; the notebook stops without them), then runs the notebook with ``scripts/run_notebook.py`` (smoke test, then
   every cell; unchanged, imported). The launcher never reads a result: it only reads whether ``run_notebook.run``
   returned True and whether a first cell started.
9. Attempts (RB17): every start of the cells, and a start without an end; a failure before the first cell (the smoke
   test) is ``not started`` and does not count. RB29: right after every attempt whose cells started, finished or
   failed, the notebook is copied to Downloads as ``fase7-M3-38_range_4h-attempt<k>-<status>.ipynb``. Before another
   attempt, a notebook that holds outputs is copied as ``...-before-attempt<k>-<time>.ipynb`` only if those outputs are
   not already in the copy after attempt k - 1 (for example after a hard cut, which leaves no copy). A copy is never
   overwritten: an existing name stops the launcher. Keeps Windows awake while it runs. Logs every attempt (start, end, attempt, commit, finished / failed /
   not started, error type; no result) on screen and in
   ``C:\\Users\\Ivan Alejandro\\Downloads\\fase7-M3-bitacora-corrida-38.txt``.

It makes no commit. Usage, from the repo root, plugged in and with the lid open (the same command again after a cut, at
the same commit):

    .venv\\Scripts\\python.exe scripts\\run_phase7_m3.py --expected-head <full commit hash>

The command line has no option that changes the log or the stamp path. The rehearsal and its tests change them only
through the arguments of ``launch()``.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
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
MAX_ATTEMPTS = m4.MAX_ATTEMPTS                               # RB17: at most 3 attempts
assert MAX_ATTEMPTS == 3, "RB17 allows at most 3 attempts"

CARD = 38
NOTEBOOK = "notebooks/38_range_4h.ipynb"
DOWNLOADS = Path.home() / "Downloads"
LOG_PATH = DOWNLOADS / "fase7-M3-bitacora-corrida-38.txt"          # RB20
STAMP_PATH = DOWNLOADS / "fase7-M3-inicio-calculo-38.txt"          # RB16 (written by the notebook, never here)
FIXED_LOG_PATH = Path(r"C:\Users\Ivan Alejandro\Downloads\fase7-M3-bitacora-corrida-38.txt")
FIXED_STAMP_PATH = Path(r"C:\Users\Ivan Alejandro\Downloads\fase7-M3-inicio-calculo-38.txt")
ATTEMPT_VARIABLE = "PHASE7_M3_ATTEMPT"                             # RB15, RB16
HEAD_VARIABLE = "PHASE7_M3_HEAD"                                   # RB15
STAMP_LINE = re.compile(r"(?P<time>\d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC) \| HEAD (?P<head>[0-9a-f]{40}) \| "
                        r"attempt (?P<attempt>\S+) \| card 38: main computation starts \(report\.build_search_report\)")
safe_print = m4.safe_print
# RB28 d: sha256 of the notebook's cells at HEAD (``cells_sha256``), written once the notebook no longer changes
CELLS_SHA256 = "bdbcce701da316ceeade8f605c60f64d2074eb3abd506458ab4be709518da07b"
COPY_NAME = re.compile(r"fase7-M3-38_range_4h-(?:attempt(?P<after>[1-9][0-9]*)-(?P<status>finished|failed)"
                       r"|before-attempt(?P<before>[1-9][0-9]*)-\d{8}T\d{6}Z)\.ipynb")       # RB29


def cells_sha256(nb) -> str:
    """RB28 d: sha256 of the cells of a notebook, type and code only (no outputs, no execution counts, no ids)."""
    cells = [[kind, source] for kind, source in m4.cells_of(nb)]
    return hashlib.sha256(json.dumps(cells, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def copy_path(copies_dir: Path, attempt: int, status: str) -> Path:
    """RB29: the copy of the notebook after an attempt whose cells started."""
    return Path(copies_dir) / f"fase7-M3-{Path(NOTEBOOK).stem}-attempt{attempt}-{status}.ipynb"


def save_copy(source: Path, copy: Path) -> None:
    """RB29: copies the bytes of ``source`` to ``copy``; never overwrites (an existing name raises
    ``LaunchStopped``)."""
    try:
        with open(copy, "xb") as f:
            f.write(Path(source).read_bytes())
    except FileExistsError:
        raise LaunchStopped(f"the copy {copy} already exists: it is never overwritten (RB29). The owner decides") from None
    except OSError as exc:
        raise LaunchStopped(f"the copy {copy} could not be written ({type(exc).__name__}): keep the notebook as it is; "
                            "the owner decides") from exc


def check_copies(copies_dir: Path, rows: list[dict]) -> None:
    """RB29: every copy of this notebook in ``copies_dir`` is explained by the log, else ``LaunchStopped``."""
    name = Path(NOTEBOOK).name
    ends = {(r["attempt"], r["status"]) for r in rows if r["notebook"] == name and r["event"] == "end"}
    starts = {r["attempt"] for r in rows if r["notebook"] == name and r["event"] == "start"}
    bad = []
    for path in sorted(Path(copies_dir).glob(f"fase7-M3-{Path(NOTEBOOK).stem}-*")):
        m = COPY_NAME.fullmatch(path.name)
        if m is None:
            bad.append(f"{path.name}: not a name this launcher writes")
        elif m["after"] and (int(m["after"]), m["status"]) not in ends:
            bad.append(f"{path.name}: the log has no end of attempt {m['after']} with status {m['status']}")
        elif m["before"] and int(m["before"]) - 1 not in starts:
            bad.append(f"{path.name}: the log has no start of attempt {int(m['before']) - 1}")
    if bad:
        raise LaunchStopped(f"Downloads ({copies_dir}) has copies of {name} that the log does not explain (RB29); the owner "
                            "decides. " + "; ".join(bad))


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
    """The log and the stamp of RB16 are at their fixed paths; ``USERPROFILE`` cannot move them."""
    for what, path, fixed in (("log", LOG_PATH, FIXED_LOG_PATH), ("stamp of RB16", STAMP_PATH, FIXED_STAMP_PATH)):
        if path != fixed:
            raise LaunchStopped(f"the {what} path is {path}, not the fixed path {fixed}: is USERPROFILE changed?")


def check_stamp(stamp_path: Path, rows: list[dict]) -> None:
    """Every line of the stamp has an integer attempt that is a start in the log, and no attempt twice."""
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
    if text and not text.endswith("\n"):
        bad.append("the last line was cut (it has no line end)")
    if bad:
        raise LaunchStopped(f"the stamp of RB16 ({stamp_path}) does not fit the log; the owner decides. "
                            + "; ".join(bad))


def check_before(repo: Path, expected_head: str, log_path: Path, stamp_path: Path, power=m4.power_source,
                 out=safe_print, copies_dir: Path = DOWNLOADS) -> tuple[str, bool]:
    """Every check before the run; returns ``(HEAD, True if the card must run)`` or raises ``LaunchStopped``."""
    if not re.fullmatch(r"[0-9a-f]{40}", expected_head or ""):
        raise LaunchStopped("--expected-head must be a full 40-character commit hash")
    head = m4.git(repo, "rev-parse", "HEAD").strip()
    if head != expected_head:
        raise LaunchStopped(f"HEAD is {head}, not the expected {expected_head}")
    digest = cells_sha256(m4.committed_notebook(repo, NOTEBOOK))
    if digest != CELLS_SHA256:
        raise LaunchStopped(f"the cells of {NOTEBOOK} at HEAD have sha256 {digest}, not the reviewed {CELLS_SHA256} "
                            "(RB28 d): a code error (RB17); the owner decides")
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
        raise LaunchStopped(f"the stamp of RB16 exists ({stamp_path}) but the log has no attempt: the main computation "
                            "started outside this launcher. The owner decides")
    check_stamp(stamp_path, rows)
    check_copies(copies_dir, rows)

    for line in m4.git(repo, "status", "--porcelain", "--untracked-files=all").splitlines():      # RB31
        rel = line[3:].strip().strip('"')
        if line[:2] == "??":
            raise LaunchStopped(f"untracked file (RB31): {rel}")
        if rel != NOTEBOOK or line[:2] not in (" M", "M ", "MM"):
            raise LaunchStopped(f"uncommitted change to a tracked file: {line.strip()}")
        if not m4.attempts_so_far(rows, name):
            raise LaunchStopped(f"{rel} has uncommitted changes and the log does not say that this launcher ran it")
        if m4.cells_of(on_disk) != m4.cells_of(m4.committed_notebook(repo, rel)):
            raise LaunchStopped(f"{rel}: its cells differ from the commit (only outputs may differ)")

    if m4.is_finished(repo, rows, NOTEBOOK, on_disk):
        out(f"card {CARD}: finished; it is not run again (RB17)")
        return head, False
    if m4.has_outputs(m4.committed_notebook(repo, NOTEBOOK)):
        raise LaunchStopped(f"{NOTEBOOK} is not finished and has outputs at HEAD (RB14: committed without outputs)")
    if m4.attempts_so_far(rows, name) >= MAX_ATTEMPTS:
        raise LaunchStopped(f"{name} already has {MAX_ATTEMPTS} attempts in the log (RB17): stop, \"not evaluable — "
                            "technical\"; the trials count if the stamp of RB16 exists. The owner decides")
    return head, True


def launch(expected_head: str, *, repo: Path = REPO, log_path: Path = LOG_PATH, stamp_path: Path = STAMP_PATH,
           copies_dir: Path = DOWNLOADS, runner=None, power=m4.power_source, awake=(m4.keep_awake, m4.release_awake),
           out=safe_print) -> int:
    """Checks, then the run; 0 if the card is finished at the end, 1 otherwise."""
    out(f"log: {log_path}")
    out(f"stamp of RB16 (checked here, written only by the notebook): {stamp_path}")
    try:
        check_fixed_paths()
        head, pending = check_before(repo, expected_head, log_path, stamp_path, power=power, out=out,
                                     copies_dir=copies_dir)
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
            if held:                                                # RB29: kept only if still needed
                saved = [p for p in (copy_path(copies_dir, attempt - 1, s) for s in (FINISHED, FAILED)) if p.exists()]
                same = [p for p in saved if p.read_bytes() == path.read_bytes()]
                if same:
                    out(f"{name} holds the outputs of attempt {attempt - 1}, already saved in {same[0]}: no new copy")
                else:
                    stamp = pd.Timestamp.now(tz="UTC").strftime("%Y%m%dT%H%M%SZ")
                    copy = Path(copies_dir) / f"fase7-M3-{path.stem}-before-attempt{attempt}-{stamp}.ipynb"
                    save_copy(path, copy)
                    out(f"{name} held outputs that no copy has: copied to {copy}")
        except LaunchStopped as exc:
            out(f"STOP before {name}: {exc}")
            return 1
        os.environ[ATTEMPT_VARIABLE] = str(attempt)                 # RB15, RB16: read by the notebook for the stamp
        os.environ[HEAD_VARIABLE] = head                            # RB15: the notebook asserts HEAD equals it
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
        if status != NOT_STARTED:                                   # RB29: right after every attempt that started
            copy = copy_path(copies_dir, attempt, status)
            try:
                save_copy(path, copy)
            except LaunchStopped as exc:
                out(f"STOP after {name}: {exc}")
                return 1
            out(f"{name} after attempt {attempt} ({status}) copied to {copy}")
        if not ok:
            out(f"STOP: {name} {status} (technical failure). "
                + ("No cell ran, so this attempt does not count (RB17). " if status == NOT_STARTED else "")
                + "Nothing is fixed, rerun or committed until the owner is back; then RB17.")
            return 1
    finally:
        release()
    out(f"card {CARD} finished at commit {head}. Next (not done here): the run commit (RB23).")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Run the Phase 7 M3 notebook of card 38 (phase-7-m3-decisions.md RB15-RB17, "
                                             "RB20).", allow_abbrev=False)
    ap.add_argument("--expected-head", required=True, help="the full commit hash the run must start from")
    args = ap.parse_args(argv)                  # no option changes the log or the stamp path
    return launch(args.expected_head)


if __name__ == "__main__":
    sys.exit(main())
