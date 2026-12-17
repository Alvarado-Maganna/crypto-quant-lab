"""Run the three Phase 6 M4 notebooks (cards 31, 32, 33) one at a time, in order. A finished card is never run again.

What it does (``experiments/runs-decisions-f6.md`` T1, T6, T7, T9; ``experiments/runs-decisions-2-f6.md`` T13, T14,
which governs where the two differ):

1. Stops unless HEAD is the full commit given with ``--expected-head``.
2. Stops if the laptop runs on battery (a state that cannot be read gives a warning and the run goes on).
3. Stops if one of the three notebooks cannot be read, if the log has a line it does not understand or lines that do
   not fit together, or if there is no log but a notebook on disk has outputs. It never guesses and never repairs.
4. Stops on any uncommitted change to a tracked file. The only exception: one of the three notebooks, already run by
   this launcher (the log says so), whose cells are still those of HEAD (only outputs differ).
5. Decides which cards are finished (T13). A card is **finished** if the three hold:
   a. the log says it finished at a commit that is HEAD or an ancestor of HEAD;
   b. its cells (type and text) are the same at that commit, at HEAD and on disk;
   c. ``src/``, ``tests/`` and ``requirements.txt`` did not change between that commit and HEAD.
   A finished card is never run again, and its outputs are accepted uncommitted or committed. If the log says that a
   card finished but a, b or c no longer holds, or its outputs are no longer on disk, the launcher stops: the owner
   decides.
6. Starts at the first card that is not finished; if the three are finished, it says so and runs nothing. It stops if
   a card is not finished but a later one is (T13). ``--start-at`` is only a check: if it does not name the first
   card that is not finished, the launcher stops and says why.
7. Stops if a notebook that is going to run has outputs at HEAD (T1: committed without outputs).
8. Runs the notebooks with ``scripts/run_notebook.py`` (smoke test, then every cell; unchanged, imported). A technical
   failure stops the chain and names the notebook. The launcher never reads a result: it only reads whether
   ``run_notebook.run`` returned True and whether a first cell started.
9. At most 3 attempts per notebook (T7), counted in the log over every commit, only for the notebook that ran. What
   counts (T14): every start of the cells, and a start without an end (a hard cut). What does not count: a failure
   of the smoke test or any other failure before the first cell; the log calls it ``not started``.
10. Before a notebook runs again, a copy of it is saved in Downloads if it holds outputs of a failed attempt
    (``run_notebook.run`` writes the notebook even when a cell fails, times out, loses its kernel or is interrupted).
    The launcher never deletes or clears outputs by itself.
11. Keeps Windows awake while it runs (``SetThreadExecutionState``; released at the end, power settings unchanged).
12. Logs every attempt (start, end, notebook, attempt, commit, finished / failed / not started, error type; no result)
    on screen and in ``C:\\Users\\<user>\\Downloads\\fase6-M4-bitacora-corridas.txt``. The log is the launcher's only
    memory: do not edit, move or delete it while M4 lasts.

It makes no commit. Usage, from the repo root (the same command again after a cut, at the same commit):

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
PINNED = ("src", "tests", "requirements.txt")   # T13: unchanged since a card finished
MAX_ATTEMPTS = 3                              # T7: at most 3 attempts per card, counting T6 (T14: what counts)
FINISHED, FAILED, NOT_STARTED = "finished", "failed", "not started"   # status of an end line of the log
ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001


class LaunchStopped(RuntimeError):
    """A check failed: the launcher runs nothing more."""


def safe_print(text) -> None:
    """``print`` that no character can break: what the console cannot show (cp1252) is written as an escape."""
    try:
        print(text, flush=True)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "ascii"
        print(str(text).encode(enc, "backslashreplace").decode(enc), flush=True)


def now_utc() -> str:
    return f"{pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M:%S} UTC"


def git(repo: Path, *args) -> str:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True,
                          encoding="utf-8").stdout


def git_yes(repo: Path, *args) -> bool:
    """True if a git question (``merge-base --is-ancestor``, ``diff --quiet``) answers yes; an error is a no."""
    return subprocess.run(["git", *args], cwd=repo, capture_output=True).returncode == 0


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


def log_line(log_path: Path, text: str, out=safe_print) -> None:
    out(text)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(text + "\n")


LOG_LINE = re.compile(r"(?P<time>\d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC) \| (?P<event>start|end  ) "
                      r"\| (?P<notebook>\S+\.ipynb) \| attempt (?P<attempt>\d+) \| commit (?P<commit>[0-9a-f]{40})"
                      r"(?: \| (?P<status>finished|failed|not started)(?: \| \w+)?)?")


def read_log(log_path: Path) -> list[dict]:
    """The lines of the log (none if there is no file): one dict per line with ``event``, ``notebook``, ``attempt``,
    ``commit`` and, for an end line, ``status``.

    Raises ``LaunchStopped`` naming every line that is not understood or does not fit the lines before it (a lost line
    would change what the log proves): an end must follow its own start; a start has the next attempt number, its card
    has not finished and every earlier card has."""
    if not Path(log_path).exists():
        return []
    text = Path(log_path).read_bytes().decode("utf-8", errors="replace")
    rows, bad = [], []
    names = [Path(NOTEBOOKS[card]).name for card in ORDER]
    for n, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        m = LOG_LINE.fullmatch(line)
        row = m.groupdict() if m else None
        if row:
            row["event"], row["attempt"] = row["event"].strip(), int(row["attempt"])
        if row is None or row["notebook"] not in names or (row["event"] == "end") != (row["status"] is not None):
            bad.append(f"line {n} is not understood: {line[:200]!r}")
            continue
        if row["event"] == "start":
            k = names.index(row["notebook"])
            fits = (row["attempt"] == attempts_so_far(rows, names[k]) + 1 and not finished_commits(rows, names[k])
                    and all(finished_commits(rows, name) for name in names[:k]))
        else:
            last = rows[-1] if rows else {}
            fits = last.get("event") == "start" and all(last[k] == row[k] for k in ("notebook", "attempt", "commit"))
        if not fits and not bad:              # after a bad line the next ones cannot be judged
            bad.append(f"line {n} does not fit the lines before it (is a line missing?): {line[:200]!r}")
        rows.append(row)
    if text and not text.endswith("\n"):
        bad.append("the last line was cut (it has no line end)")
    if bad:
        raise LaunchStopped(f"the log {log_path} is damaged; the owner decides. " + "; ".join(bad))
    return rows


def attempts_so_far(rows, notebook_name: str) -> int:
    """Attempts that count (T14): every start, a start without an end included, minus the ones that ended
    ``not started`` (no cell ran)."""
    mine = [r for r in rows if r["notebook"] == notebook_name]
    return (sum(1 for r in mine if r["event"] == "start")
            - sum(1 for r in mine if r["event"] == "end" and r["status"] == NOT_STARTED))


def finished_commits(rows, notebook_name: str) -> list[str]:
    return [r["commit"] for r in rows if r["notebook"] == notebook_name and r["status"] == FINISHED]


# --- Notebooks -------------------------------------------------------------------------------------------------


def cells_of(nb) -> list:
    return [(c.cell_type, c.source) for c in nb.cells]


def has_outputs(nb) -> bool:
    return any(c.cell_type == "code" and (c.get("outputs") or c.get("execution_count") is not None) for c in nb.cells)


def keeps_outputs(nb) -> bool:
    """The outputs of a whole run are there: every code cell has its number, some have outputs and none an error."""
    code = [c for c in nb.cells if c.cell_type == "code"]
    outputs = [o for c in code for o in c.get("outputs", [])]
    return (bool(outputs) and all(c.get("execution_count") is not None for c in code)
            and not any(o.output_type == "error" for o in outputs))


def disk_notebook(repo: Path, rel: str):
    """The notebook on disk; ``LaunchStopped`` (never a traceback) if it cannot be read."""
    try:
        nb = nbformat.read(str(repo / rel), as_version=4)
        nbformat.validate(nb)
        return nb
    except Exception as exc:                     # noqa: BLE001 - any reason: the file is not a usable notebook
        raise LaunchStopped(f"{rel} cannot be read ({type(exc).__name__}): the file is missing or damaged. Nothing was "
                            "changed; keep a copy of the file before restoring it") from exc


def committed_notebook(repo: Path, rel: str, commit: str = "HEAD"):
    try:
        return nbformat.reads(git(repo, "show", f"{commit}:{rel}"), as_version=4)
    except Exception as exc:                     # noqa: BLE001 - as in disk_notebook
        raise LaunchStopped(f"{rel} at {commit} cannot be read ({type(exc).__name__})") from exc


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


def is_finished(repo: Path, rows, rel: str, on_disk) -> bool:
    """T13: True if the card of ``rel`` is finished, False if the log never says it finished.

    If the log says it finished but the rest of T13 no longer holds, or its outputs are gone, it raises
    ``LaunchStopped``: running it again would be a second look, so the owner decides."""
    name = Path(rel).name
    commits = finished_commits(rows, name)
    if not commits:
        return False
    why = []
    for commit in commits:
        if not git_yes(repo, "merge-base", "--is-ancestor", commit, "HEAD"):
            why.append(f"{commit} is not HEAD or an ancestor of HEAD")
        elif not git_yes(repo, "diff", "--quiet", commit, "HEAD", "--", *PINNED):
            why.append(f"{', '.join(PINNED)}: something changed between {commit} and HEAD")
        elif not (cells_of(committed_notebook(repo, rel, commit)) == cells_of(committed_notebook(repo, rel))
                  == cells_of(on_disk)):
            why.append(f"its cells are not the same at {commit}, at HEAD and on disk")
        elif not keeps_outputs(on_disk):
            why.append(f"the outputs of its run at {commit} are no longer complete on disk")
        else:
            return True
    raise LaunchStopped(f"{name} already finished, but it cannot be taken as finished now (T13): {'; '.join(why)}. "
                        "It is not run again and nothing is deleted: the owner decides")


def check_before(repo: Path, expected_head: str, start_at: int | None, log_path: Path, power=power_source,
                 out=safe_print) -> tuple[str, list[int]]:
    """Every check before the runs; returns HEAD and the cards to run, in order, or raises ``LaunchStopped``."""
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
    on_disk = {card: disk_notebook(repo, NOTEBOOKS[card]) for card in ORDER}
    rows = read_log(log_path)
    if not rows:
        with_outputs = [NOTEBOOKS[card] for card in ORDER if has_outputs(on_disk[card])]
        if with_outputs:
            raise LaunchStopped(f"there is no log ({log_path}) but these notebooks have outputs: "
                                f"{', '.join(with_outputs)}. Was the log moved or deleted? The owner decides")

    cards = {rel: card for card, rel in NOTEBOOKS.items()}
    for line in git(repo, "status", "--porcelain", "--untracked-files=no").splitlines():
        rel = line[3:].strip().strip('"')
        if rel not in cards or line[:2] not in (" M", "M ", "MM"):
            raise LaunchStopped(f"uncommitted change to a tracked file: {line.strip()}")
        if not attempts_so_far(rows, Path(rel).name):
            raise LaunchStopped(f"{rel} has uncommitted changes and the log does not say that this launcher ran it")
        if cells_of(on_disk[cards[rel]]) != cells_of(committed_notebook(repo, rel)):
            raise LaunchStopped(f"{rel}: its cells differ from the commit (only outputs may differ)")

    finished = [card for card in ORDER if is_finished(repo, rows, NOTEBOOKS[card], on_disk[card])]
    pending = [card for card in ORDER if card not in finished]
    for card in finished:
        out(f"card {card}: finished; it is not run again (T13)")
    if not pending:
        return head, []
    first = pending[0]
    later = [card for card in finished if card > first]
    if later:
        raise LaunchStopped(f"card {first} is not finished but card {later[0]} is (T13): the owner decides")
    if start_at is not None and start_at != first:
        why = (f"card {start_at} is finished and is never run again" if start_at in finished
               else f"card {first} goes before it and is not finished")
        raise LaunchStopped(f"--start-at {start_at}: the first card that is not finished is {first}; {why}")
    for card in pending:
        if has_outputs(committed_notebook(repo, NOTEBOOKS[card])):
            raise LaunchStopped(f"{NOTEBOOKS[card]} is not finished and has outputs at HEAD (T1: committed without "
                                "outputs)")
        if attempts_so_far(rows, Path(NOTEBOOKS[card]).name) >= MAX_ATTEMPTS:
            raise LaunchStopped(f"{Path(NOTEBOOKS[card]).name} already has {MAX_ATTEMPTS} attempts in the log (T7, "
                                "T14): the owner decides")
    return head, pending


# --- The runs --------------------------------------------------------------------------------------------------


def launch(expected_head: str, start_at: int | None = None, *, repo: Path = REPO, log_path: Path = LOG_PATH,
           copies_dir: Path = DOWNLOADS, runner=None, power=power_source, awake=(keep_awake, release_awake),
           out=safe_print) -> int:
    """Checks, then the runs from the first card that is not finished; 0 if the three are finished at the end, 1
    otherwise."""
    if start_at is not None and start_at not in ORDER:
        raise ValueError(f"start_at must be one of {ORDER}")
    try:
        head, pending = check_before(repo, expected_head, start_at, log_path, power=power, out=out)
    except LaunchStopped as exc:
        out(f"STOP before any run: {exc}")
        return 1
    if not pending:
        out("the three cards are finished: there is nothing to run")
        return 0
    out(f"starting at card {pending[0]}; to run: {', '.join(map(str, pending))}")
    runner = load_runner() if runner is None else runner
    hold, release = awake
    if hold():
        out("sleep prevented while the launcher runs (SetThreadExecutionState)")
    else:
        out("WARNING: could not ask Windows to stay awake; check the sleep settings while it runs")
    try:
        for card in pending:
            rel = NOTEBOOKS[card]
            path = repo / rel
            name = path.name
            try:
                attempt = attempts_so_far(read_log(log_path), name) + 1
                held = has_outputs(disk_notebook(repo, rel))
            except LaunchStopped as exc:
                out(f"STOP before {name}: {exc}")
                return 1
            if held:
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
            started = any(re.match(r"cell \d+ \[1\] started", line) for line in lines)
            status = FINISHED if ok else FAILED if started else NOT_STARTED
            log_line(log_path, f"{now_utc()} | end   | {name} | attempt {attempt} | commit {head} | {status}{err}", out)
            if not ok:
                out(f"STOP: {name} {status} (technical failure); the chain stops here. "
                    + ("No cell ran, so this attempt does not count (T14). " if status == NOT_STARTED else "")
                    + "Fix only the error in a new commit (T7), or launch again at the same commit after an external "
                    "cut (T6). Finished cards are not run again (T13).")
                return 1
    finally:
        release()
    out(f"the three cards are finished (this launch: {', '.join(map(str, pending))}, at commit {head}). Next (not done "
        "here): one run commit per notebook, in order (T9).")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Run the Phase 6 M4 notebooks 31, 32, 33 (runs-decisions-f6.md T9; "
                                             "runs-decisions-2-f6.md T13, T14).")
    ap.add_argument("--expected-head", required=True, help="the full commit hash the runs must start from")
    ap.add_argument("--start-at", type=int, choices=ORDER, default=None,
                    help="only a check: stop unless this is the first card that is not finished")
    args = ap.parse_args(argv)
    return launch(args.expected_head, args.start_at)


if __name__ == "__main__":
    sys.exit(main())
