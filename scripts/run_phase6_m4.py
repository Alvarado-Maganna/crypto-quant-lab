"""Run the three Phase 6 M4 notebooks (cards 31, 32, 33) one at a time, in order, from one commit.

What it does (``experiments/runs-decisions-f6.md`` T6, T7, T9):

1. Stops unless HEAD is the full commit given with ``--expected-head``.
2. Stops if the laptop runs on battery (a state that cannot be read gives a warning and the run goes on).
3. Stops on any uncommitted change to a tracked file. The only exception: one of the three notebooks, already run
   by this launcher at this commit (the log says so), whose cells are still those of the commit (only outputs
   differ).
4. Stops if a notebook at HEAD has outputs (T1: they are committed without outputs).
5. With ``--start-at 32`` or ``33``: stops unless every earlier notebook finished at this same commit (log).
6. Runs 31 → 32 → 33 with ``scripts/run_notebook.py`` (smoke test, then every cell; unchanged, imported).
   A technical failure stops the chain and names the notebook. The launcher never reads a result: it only reads
   whether ``run_notebook.run`` returned True.
7. At most 3 attempts per notebook (T7, counting T6), counted in the log over every commit.
8. Before a notebook runs again, a copy of it is saved in Downloads if it holds outputs of an earlier attempt
   (``run_notebook.run`` writes the notebook even when a cell fails, times out, loses its kernel or is interrupted).
9. Keeps Windows awake while it runs (``SetThreadExecutionState``; released at the end, power settings unchanged).
10. Logs every attempt (start, end, notebook, attempt, commit, finished / failed, error type; no result) on screen
    and in ``C:\\Users\\<user>\\Downloads\\fase6-M4-bitacora-corridas.txt``.

It makes no commit. Usage, from the repo root:

    .venv\\Scripts\\python.exe scripts\\run_phase6_m4.py --expected-head <full commit hash> [--start-at 31|32|33]
"""
from __future__ import annotations

import argparse
import ctypes
import importlib.util
import re
import shutil
import subprocess
import sys
from pathlib import Path

import nbformat
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
ORDER = (31, 32, 33)
NOTEBOOKS = {31: "notebooks/31_f62_extreme_funding_4h.ipynb",
             32: "notebooks/32_f81_regression_4h.ipynb",
             33: "notebooks/33_f43_breakouts_4h.ipynb"}
DOWNLOADS = Path.home() / "Downloads"
LOG_PATH = DOWNLOADS / "fase6-M4-bitacora-corridas.txt"
MAX_ATTEMPTS = 3                              # T7: at most 3 attempts per card, counting T6
ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001


class LaunchStopped(RuntimeError):
    """A check before the runs failed; nothing was run."""


def now_utc() -> str:
    return f"{pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M:%S} UTC"


def git(repo: Path, *args) -> str:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True,
                          encoding="utf-8").stdout


def load_runner():
    """``run`` of ``scripts/run_notebook.py``, imported unchanged."""
    spec = importlib.util.spec_from_file_location("run_notebook", REPO / "scripts" / "run_notebook.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.run


# --- Power -----------------------------------------------------------------------------------------------------


def power_source() -> str:
    """"ac", "battery" or "unknown" (Windows ``GetSystemPowerStatus``)."""
    if sys.platform != "win32":
        return "unknown"

    class SystemPowerStatus(ctypes.Structure):
        _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                    ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                    ("BatteryLifeTime", ctypes.c_ulong), ("BatteryFullLifeTime", ctypes.c_ulong)]
    status = SystemPowerStatus()
    try:
        ok = ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status))
    except (AttributeError, OSError):
        return "unknown"
    if not ok:
        return "unknown"
    return {0: "battery", 1: "ac"}.get(status.ACLineStatus, "unknown")


def keep_awake() -> bool:
    """Ask Windows not to sleep while this thread runs; True if the request was accepted."""
    if sys.platform != "win32":
        return False
    return bool(ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED))


def release_awake() -> None:
    """Withdraw the request of ``keep_awake`` (the power settings were never changed)."""
    if sys.platform == "win32":
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS)


# --- Log -------------------------------------------------------------------------------------------------------


def log_line(log_path: Path, text: str, out=print) -> None:
    out(text)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(text + "\n")


def read_log(log_path: Path) -> list[dict]:
    """The attempts written in the log: one dict per line ``event``, ``notebook``, ``attempt``, ``commit`` and, for
    an end line, ``status`` (finished / failed)."""
    if not Path(log_path).exists():
        return []
    rows = []
    pattern = re.compile(r"^(?P<time>.+? UTC) \| (?P<event>start|end) +\| (?P<notebook>\S+) "
                         r"\| attempt (?P<attempt>\d+) \| commit (?P<commit>[0-9a-f]{40})"
                         r"(?: \| (?P<status>finished|failed)(?: \| .*)?)?$")
    for line in Path(log_path).read_text(encoding="utf-8").splitlines():
        m = pattern.match(line.strip())
        if m:
            rows.append(m.groupdict())
    return rows


def attempts_so_far(rows, notebook_name: str) -> int:
    return sum(1 for r in rows if r["event"] == "start" and r["notebook"] == notebook_name)


def finished_at(rows, notebook_name: str, commit: str) -> bool:
    return any(r["event"] == "end" and r["notebook"] == notebook_name and r["commit"] == commit
               and r["status"] == "finished" for r in rows)


def ran_at(rows, notebook_name: str, commit: str) -> bool:
    return any(r["event"] == "start" and r["notebook"] == notebook_name and r["commit"] == commit for r in rows)


# --- Notebooks -------------------------------------------------------------------------------------------------


def cells_of(nb) -> list:
    return [(c.cell_type, c.source) for c in nb.cells]


def has_outputs(nb) -> bool:
    return any(c.cell_type == "code" and (c.get("outputs") or c.get("execution_count") is not None) for c in nb.cells)


def committed_notebook(repo: Path, rel: str):
    return nbformat.reads(git(repo, "show", f"HEAD:{rel}"), as_version=4)


def error_type(lines: list[str]) -> str:
    """The error type named by ``run_notebook.run``'s log lines (never its message)."""
    for line in lines:
        m = re.match(r"STOP: cell \d+ \[\d+\] (\w+):", line)
        if m:
            return m.group(1)
        m = re.match(r"ERROR: (\w+)", line)
        if m:
            return m.group(1)
        if line.startswith("STOP:"):
            return "SmokeTestFailed"
    return "unknown"


# --- Checks before the runs ------------------------------------------------------------------------------------


def check_before(repo: Path, expected_head: str, start_at: int, log_path: Path, power=power_source, out=print) -> str:
    """Every check before the runs; returns HEAD or raises ``LaunchStopped``."""
    if not re.fullmatch(r"[0-9a-f]{40}", expected_head or ""):
        raise LaunchStopped("--expected-head must be a full 40-character commit hash")
    head = git(repo, "rev-parse", "HEAD").strip()
    if head != expected_head:
        raise LaunchStopped(f"HEAD is {head}, not the expected {expected_head}")
    src = power()
    if src == "battery":
        raise LaunchStopped("the laptop is on battery: plug it in and launch again")
    if src != "ac":
        out("WARNING: the power source could not be read; the run goes on. Keep the laptop plugged in.")
    rows = read_log(log_path)
    names = {Path(rel).as_posix(): rel for rel in NOTEBOOKS.values()}
    for line in git(repo, "status", "--porcelain", "--untracked-files=no").splitlines():
        path = line[3:].strip().strip('"')
        rel = names.get(path)
        if rel is None or line[:2] not in (" M", "M ", "MM"):
            raise LaunchStopped(f"uncommitted change to a tracked file: {line.strip()}")
        if not ran_at(rows, Path(rel).name, head):
            raise LaunchStopped(f"{rel} has uncommitted changes and this launcher did not run it at {head}")
        current = nbformat.read(str(repo / rel), as_version=4)
        if cells_of(current) != cells_of(committed_notebook(repo, rel)):
            raise LaunchStopped(f"{rel}: its cells differ from the commit (only outputs may differ)")
    for card in ORDER:
        if has_outputs(committed_notebook(repo, NOTEBOOKS[card])):
            raise LaunchStopped(f"{NOTEBOOKS[card]} has outputs at HEAD (T1: committed without outputs)")
    for card in ORDER[:ORDER.index(start_at)]:
        name = Path(NOTEBOOKS[card]).name
        if not finished_at(rows, name, head):
            raise LaunchStopped(f"--start-at {start_at}: {name} has not finished at commit {head}")
    return head


# --- The runs --------------------------------------------------------------------------------------------------


def launch(expected_head: str, start_at: int = 31, *, repo: Path = REPO, log_path: Path = LOG_PATH,
           copies_dir: Path = DOWNLOADS, runner=None, power=power_source, awake=(keep_awake, release_awake),
           out=print) -> int:
    """Checks, then the runs from ``start_at``; 0 if every notebook run finished, 1 otherwise."""
    if start_at not in ORDER:
        raise ValueError(f"start_at must be one of {ORDER}")
    try:
        head = check_before(repo, expected_head, start_at, log_path, power=power, out=out)
    except LaunchStopped as exc:
        out(f"STOP before any run: {exc}")
        return 1
    rows = read_log(log_path)
    for card in ORDER[ORDER.index(start_at):]:
        name = Path(NOTEBOOKS[card]).name
        if attempts_so_far(rows, name) >= MAX_ATTEMPTS:
            out(f"STOP: {name} already has {MAX_ATTEMPTS} attempts in the log (T7): the owner decides")
            return 1
    runner = load_runner() if runner is None else runner
    hold, release = awake
    if hold():
        out("sleep prevented while the launcher runs (SetThreadExecutionState)")
    else:
        out("WARNING: could not ask Windows to stay awake; check the sleep settings while it runs")
    try:
        for card in ORDER[ORDER.index(start_at):]:
            rel = NOTEBOOKS[card]
            path = repo / rel
            name = path.name
            attempt = attempts_so_far(read_log(log_path), name) + 1
            if has_outputs(nbformat.read(str(path), as_version=4)):
                stamp = pd.Timestamp.now(tz="UTC").strftime("%Y%m%dT%H%M%SZ")
                copy = Path(copies_dir) / f"fase6-M4-{path.stem}-before-attempt{attempt}-{stamp}.ipynb"
                shutil.copy2(path, copy)
                out(f"{name} held outputs of an earlier attempt: copied to {copy}")
            log_line(log_path, f"{now_utc()} | start | {name} | attempt {attempt} | commit {head}", out)
            lines = []

            def collect(text, lines=lines):
                lines.append(str(text))
                out(text)
            try:
                ok = runner(path, log=collect)
                err = "" if ok else f" | {error_type(lines)}"
            except KeyboardInterrupt:
                ok, err = False, " | KeyboardInterrupt"
            except Exception as exc:             # noqa: BLE001 - logged by type and the chain stops
                ok, err = False, f" | {type(exc).__name__}"
            status = "finished" if ok else "failed"
            log_line(log_path, f"{now_utc()} | end   | {name} | attempt {attempt} | commit {head} | {status}{err}", out)
            if not ok:
                out(f"STOP: {name} failed (technical failure); the chain stops here. Fix only the error in a new "
                    "commit (T7) or rerun at the same commit after an external cut (T6).")
                return 1
    finally:
        release()
    out(f"every notebook from {start_at} finished at commit {head}. Next (not done here): one run commit per "
        "notebook, in order (T9).")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Run the Phase 6 M4 notebooks 31 → 32 → 33 (runs-decisions-f6.md T9).")
    ap.add_argument("--expected-head", required=True, help="the full commit hash the runs must start from")
    ap.add_argument("--start-at", type=int, choices=ORDER, default=31,
                    help="first notebook to run; the earlier ones must have finished at the same commit")
    args = ap.parse_args(argv)
    return launch(args.expected_head, args.start_at)


if __name__ == "__main__":
    sys.exit(main())
