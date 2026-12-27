"""Run the notebook of card 39 once (Phase 8 M4; ``experiments/phase-8-m4-decisions.md``, EK6 and EK8).

It starts from ``scripts/run_phase7_m3.py``, and imports its generic parts and those of ``scripts/run_phase6_m4.py`` unchanged.

Two logs in Downloads, which only this file and the notebook write:

- the launcher's, ``fase8-M4-bitacora-lanzador-39.txt``: start and end of every attempt;
- the notebook's, ``fase8-M4-bitacora-corrida-39.txt``: one line after its seal check passes, and "result shown" just before
  the first result. An attempt that fails in the seal check is only in the launcher's log: that is no contradiction.

**It stops before running if** (nothing is changed then):

1. the profile folder of the environment is not the one Windows has for this user (the logs would be somewhere else);
2. HEAD is not the commit of ``--expected-head``, or GitHub does not have it in ``origin/feat/phase-8-m4-e1`` (asked now, with
   ``git fetch``), so that GitHub shows that the code is older than the run;
3. the laptop is on battery;
4. a log is damaged, or the two contradict each other (``check_logs``);
5. the notebook's log says "result shown": a result is never seen twice. The owner decides;
6. there are already 3 attempts, or an earlier attempt used another commit (EK8);
7. there is any uncommitted change or untracked file. The only exception is the notebook, with the outputs of the last attempt
   of this launcher and the same cells;
8. the card at HEAD is not sealed, or the count of its section 6 is not the one that the count notebook shows at HEAD (a typing
   error would use up an attempt, and correcting it needs another commit); or the notebook has outputs at HEAD;
9. the copies in Downloads are not those that the log explains.

**Attempts.** An attempt counts if a first cell started, or if its end is missing (a hard cut). A failed smoke test does not
count. Right after an attempt that counts, the notebook is copied to Downloads as
``fase8-M4-39_trend_seven_markets-attempt<k>-<finished|failed|cut>.ipynb``; no copy is ever overwritten. Before another attempt, that
copy is compared with the notebook, byte by byte, and only then the notebook is restored from HEAD: its seal check refuses outputs.

It never reads or prints a result: of an error it shows the type, and the message stays in the copy. It makes no commit, and keeps
Windows awake while it runs. Usage, from the repo root, plugged in and with the lid open:

    .venv\\Scripts\\python.exe -X utf8 scripts\\run_phase8_m4.py --expected-head <full commit hash>

No option changes a path. The tests and the rehearsal do it with the arguments of ``launch``.
"""
from __future__ import annotations

import argparse
import ctypes
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from src import seal_check  # noqa: E402
from src.trend_card import recorded_count  # noqa: E402


def _load_m7():
    """``scripts/run_phase7_m3.py``, imported unchanged (its generic parts, and through it those of Phase 6)."""
    spec = importlib.util.spec_from_file_location("run_phase7_m3", REPO / "scripts" / "run_phase7_m3.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


m7 = _load_m7()
m4 = m7.m4
LaunchStopped, safe_print = m4.LaunchStopped, m4.safe_print
FINISHED, FAILED, NOT_STARTED = m4.FINISHED, m4.FAILED, m4.NOT_STARTED
CUT = "cut"                                                  # the copy of an attempt whose end is missing
MAX_ATTEMPTS = 3                                             # EK8

CARD = "experiments/39_trend_seven_markets.md"
NOTEBOOK = "notebooks/39_trend_seven_markets.ipynb"
COUNT_NOTEBOOK = "notebooks/39_trend_count.ipynb"             # saved with its outputs after the count
NAME = Path(NOTEBOOK).name
BRANCH = "feat/phase-8-m4-e1"
LAUNCHER_LOG = "fase8-M4-bitacora-lanzador-39.txt"
NOTEBOOK_LOG = "fase8-M4-bitacora-corrida-39.txt"            # the name the notebook writes; never written here
COPY = f"fase8-M4-{Path(NOTEBOOK).stem}-attempt"             # + <k>-<status>.ipynb

TIME = r"(?P<time>\d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC)"
ATTEMPT_LINE = re.compile(TIME + r" \| attempt (?P<attempt>[1-9]\d*) \| HEAD (?P<commit>[0-9a-f]{40}) \| seal [1-9]\d* [0-9a-f]{40}")
SHOWN_LINE = re.compile(TIME + r" \| result shown \| attempt (?P<attempt>[1-9]\d*) \| HEAD (?P<commit>[0-9a-f]{40})")


# --- Paths ----------------------------------------------------------------------------------------------

def windows_profile() -> Path:
    """The profile folder that Windows has for the user of this process, whatever ``USERPROFILE`` says."""
    try:
        advapi, kernel, userenv = (ctypes.WinDLL(x) for x in ("advapi32", "kernel32", "userenv"))
        handle, dword = ctypes.c_void_p, ctypes.c_ulong
        kernel.GetCurrentProcess.restype = handle
        kernel.CloseHandle.argtypes = [handle]
        advapi.OpenProcessToken.argtypes = [handle, dword, ctypes.POINTER(handle)]
        userenv.GetUserProfileDirectoryW.argtypes = [handle, ctypes.c_wchar_p, ctypes.POINTER(dword)]
        token, size, text = handle(), dword(1024), ctypes.create_unicode_buffer(1024)
        token_query = 8
        if not advapi.OpenProcessToken(kernel.GetCurrentProcess(), token_query, ctypes.byref(token)):
            raise OSError("no token")
        try:
            if not userenv.GetUserProfileDirectoryW(token, text, ctypes.byref(size)):
                raise OSError("no profile")
        finally:
            kernel.CloseHandle(token)
        return Path(text.value)
    except (AttributeError, OSError) as exc:
        raise LaunchStopped("Windows did not say which is the profile folder of this user: the paths of the logs cannot be "
                            "checked") from exc


def check_paths(profile=windows_profile) -> Path:
    """The Downloads folder where both logs are. The notebook takes it from the environment, so both must agree."""
    fixed, here = profile() / "Downloads", Path.home() / "Downloads"
    if here != fixed:
        raise LaunchStopped(f"the logs would be in {here}, not in the fixed folder {fixed}: is USERPROFILE changed?")
    if not fixed.is_dir():
        raise LaunchStopped(f"{fixed} does not exist")
    return fixed


# --- The two logs ---------------------------------------------------------------------------------------

def _lines(path: Path) -> list[str]:
    if not path.exists():
        return []
    text = path.read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n")
    if not text.endswith("\n"):
        raise LaunchStopped(f"the log {path} is damaged (it is empty or its last line was cut); the owner decides")
    return text[:-1].split("\n")


def _damaged(path: Path, n: int, line: str, why: str) -> LaunchStopped:
    return LaunchStopped(f"the log {path} is damaged; the owner decides. Line {n} {why}: {line[:200]!r}")


def read_launcher_log(path: Path) -> list[dict]:
    """One dict per start: ``attempt``, ``commit``, ``start``, ``end`` and ``status`` (the last two None if the end is missing)."""
    runs = []
    for n, line in enumerate(_lines(path), start=1):
        m = m4.LOG_LINE.fullmatch(line)
        if m is None or m["notebook"] != NAME or (m["event"] == "start") != (m["status"] is None):
            raise _damaged(path, n, line, "is not understood")
        k, last = int(m["attempt"]), runs[-1] if runs else None
        if last and m["time"] < (last["end"] or last["start"]):
            raise _damaged(path, n, line, "is older than the one before")
        if m["event"] == "start":
            fits = k == len(counted(runs)) + 1 and not any(r["status"] == FINISHED for r in runs)
            runs.append({"attempt": k, "commit": m["commit"], "start": m["time"], "end": None, "status": None})
        else:
            fits = last is not None and last["end"] is None and (last["attempt"], last["commit"]) == (k, m["commit"])
            if fits:
                last["end"], last["status"] = m["time"], m["status"]
        if not fits:
            raise _damaged(path, n, line, "does not fit the lines before it (is a line missing?)")
    return runs


def counted(runs: list[dict]) -> list[dict]:
    """The attempts that count: a first cell started, or the end is missing."""
    return [r for r in runs if r["status"] != NOT_STARTED]


def read_notebook_log(path: Path) -> list[dict]:
    """One dict per attempt that passed the seal check: ``commit``, ``time`` and ``shown`` (time of "result shown", or None)."""
    entries = []
    for n, line in enumerate(_lines(path), start=1):
        attempt, shown = ATTEMPT_LINE.fullmatch(line), SHOWN_LINE.fullmatch(line)
        m, last = attempt or shown, entries[-1] if entries else None
        if m is None:
            raise _damaged(path, n, line, "is not understood")
        if last and m["time"] < (last["shown"] or last["time"]):
            raise _damaged(path, n, line, "is older than the one before")
        if attempt:
            fits = int(m["attempt"]) == len(entries) + 1 and not any(e["shown"] for e in entries)
            entries.append({"commit": m["commit"], "time": m["time"], "shown": None})
        else:
            fits = last is not None and last["shown"] is None and (len(entries), last["commit"]) == (int(m["attempt"]), m["commit"])
            if fits:
                last["shown"] = m["time"]
        if not fits:
            raise _damaged(path, n, line, "does not fit the lines before it (is a line missing?)")
    return entries


def check_logs(runs: list[dict], entries: list[dict]) -> None:
    """The two logs tell the same story, or ``LaunchStopped``.

    Every attempt of the notebook happened, with the same commit, between the start and the end of one attempt of the
    launcher whose cells started, and no two in the same one. A launcher attempt that finished has its "result shown". An
    attempt of the launcher without one of the notebook is accepted: it failed before the end of the seal check.
    """
    bad, used = [], []
    for j, e in enumerate(entries, start=1):
        inside = []
        for i, r in enumerate(runs):
            until = r["end"] or (runs[i + 1]["start"] if i + 1 < len(runs) else "9999")
            if r in counted(runs) and i not in used and r["commit"] == e["commit"] and (
                    r["start"] <= e["time"] <= (e["shown"] or e["time"]) <= until):
                inside.append(i)
        if not inside:
            bad.append(f"attempt {j} of the notebook is not inside an attempt of the launcher")
        else:
            used.append(inside[0])
            runs[inside[0]]["entry"] = e
    for r in runs:
        if r["status"] == FINISHED and not r.get("entry", {}).get("shown"):
            bad.append(f"attempt {r['attempt']} of the launcher finished, but the notebook did not write \"result shown\"")
    if bad:
        raise LaunchStopped("the two logs contradict each other; the owner decides. " + "; ".join(bad))


# --- Copies and restoring -------------------------------------------------------------------------------

def copy_path(downloads: Path, attempt: int, status: str) -> Path:
    return downloads / f"{COPY}{attempt}-{status}.ipynb"


def check_copies(downloads: Path, runs: list[dict]) -> None:
    """Every copy is explained by the log, and every attempt with an end has its copy. The next name is free."""
    expected = {copy_path(downloads, r["attempt"], r["status"] or CUT).name: r["status"] for r in counted(runs)}
    found = {p.name for p in downloads.glob(f"{COPY}*")}
    missing = {name for name, status in expected.items() if status} - found                  # a cut may leave none yet
    if found - set(expected) or missing:
        raise LaunchStopped(f"the copies of {NAME} in {downloads} are not those of the log; the owner decides. Not explained: "
                            f"{sorted(found - set(expected))}; missing: {sorted(missing)}")


def restore(repo: Path, downloads: Path, last: dict, out=safe_print) -> None:
    """Before another attempt: the outputs of the last one are safe in its copy, and then the notebook goes back to HEAD."""
    path, copy = repo / NOTEBOOK, copy_path(downloads, last["attempt"], last["status"] or CUT)
    if not m4.git(repo, "status", "--porcelain", "--", NOTEBOOK).strip():
        return                                                           # already as in HEAD
    if last["status"] is None and not copy.exists():
        m7.save_copy(path, copy)                                         # a hard cut leaves no copy: it is made now
        out(f"outputs of the attempt that was cut copied to {copy}")
    if not copy.is_file() or copy.read_bytes() != path.read_bytes():
        raise LaunchStopped(f"{NOTEBOOK} is not the same as its copy {copy}: it is not restored. The owner decides")
    m4.git(repo, "restore", "--source=HEAD", "--staged", "--worktree", "--", NOTEBOOK)
    if m4.git(repo, "status", "--porcelain", "--untracked-files=all").strip() or m4.has_outputs(m4.disk_notebook(repo, NOTEBOOK)):
        raise LaunchStopped(f"{NOTEBOOK} could not be restored from HEAD")
    out(f"{NAME} restored from HEAD; its outputs are in {copy}")


# --- Checks before the run ------------------------------------------------------------------------------

def check_head(repo: Path, expected_head: str) -> str:
    if not re.fullmatch(r"[0-9a-f]{40}", expected_head or ""):
        raise LaunchStopped("--expected-head must be a full 40-character commit hash")
    head = m4.git(repo, "rev-parse", "HEAD").strip()
    if head != expected_head:
        raise LaunchStopped(f"HEAD is {head}, not the expected {expected_head}")
    return head


def check_pushed(repo: Path, head: str) -> None:
    """The commit is in the branch of GitHub, asked now: the local note of that branch could be old or changed by hand."""
    remote = f"refs/remotes/origin/{BRANCH}"
    if not m4.git_yes(repo, "fetch", "--quiet", "origin", f"+refs/heads/{BRANCH}:{remote}"):
        raise LaunchStopped(f"origin/{BRANCH} could not be read from GitHub (is there a connection?)")
    if not m4.git_yes(repo, "merge-base", "--is-ancestor", head, remote):
        raise LaunchStopped(f"{head} is not in origin/{BRANCH}: push it before the run")


def check_clean(repo: Path, runs: list[dict]) -> None:
    """No change and no untracked file, but the notebook with outputs of the last attempt and the cells of HEAD."""
    for line in m4.git(repo, "status", "--porcelain", "--untracked-files=all").splitlines():
        if line[3:].strip().strip('"') != NOTEBOOK or line[:2] not in (" M", "M ", "MM"):
            raise LaunchStopped(f"uncommitted change or untracked file: {line.strip()}")
        if not counted(runs):
            raise LaunchStopped(f"{NOTEBOOK} has changes and the log has no attempt of this launcher")
        if m4.cells_of(m4.disk_notebook(repo, NOTEBOOK)) != m4.cells_of(m4.committed_notebook(repo, NOTEBOOK)):
            raise LaunchStopped(f"{NOTEBOOK}: its cells differ from HEAD (only outputs may differ)")


def counted_months(repo: Path) -> int:
    """The months with a change that the count notebook shows at HEAD, in the line of ``trend_card.count_lines``."""
    outputs = [o for c in m4.committed_notebook(repo, COUNT_NOTEBOOK).cells for o in c.get("outputs", [])]
    text = "\n".join(o["text"] for o in outputs if o.get("name") == "stdout")
    found = re.findall(r"^months with a change: (\d+)$", text, re.M)
    if len(found) != 1 or any(o["output_type"] == "error" for o in outputs):
        raise LaunchStopped(f"{COUNT_NOTEBOOK} at HEAD does not show its count: the count is made and saved before the run")
    return int(found[0])


def check_card(repo: Path) -> None:
    """The card at HEAD is sealed and has the count of the count notebook. The run notebook checks all that the seal covers."""
    try:
        seal_check.find_seal(repo, [CARD])
        written = recorded_count(m4.git(repo, "show", f"HEAD:{CARD}"))
    except (seal_check.SealError, ValueError) as exc:
        raise LaunchStopped(f"the card is not ready: {exc}") from None
    shown = counted_months(repo)
    if written != shown:
        raise LaunchStopped(f"the card says {written} months with a change and the count notebook shows {shown}")
    if m4.has_outputs(m4.committed_notebook(repo, NOTEBOOK)):
        raise LaunchStopped(f"{NOTEBOOK} has outputs at HEAD: it is committed without them")


def check_before(repo: Path, expected_head: str, downloads: Path, power=m4.power_source,
                 out=safe_print) -> tuple[str, list[dict]]:
    """Every check before the run; ``(HEAD, attempts so far)`` or ``LaunchStopped``. It changes nothing in the repository."""
    head = check_head(repo, expected_head)
    check_pushed(repo, head)
    source = power()
    if source == "battery":
        raise LaunchStopped("the laptop is on battery: plug it in and launch again")
    if source != "ac":
        out("WARNING: the power source could not be read; the run goes on. Keep the laptop plugged in.")
    runs, entries = read_launcher_log(downloads / LAUNCHER_LOG), read_notebook_log(downloads / NOTEBOOK_LOG)
    check_logs(runs, entries)
    if any(e["shown"] for e in entries):
        raise LaunchStopped("the notebook already showed a result: it is not run again (EK8). The owner decides")
    if len(counted(runs)) >= MAX_ATTEMPTS:
        raise LaunchStopped(f"there are already {MAX_ATTEMPTS} attempts (EK8): \"not evaluable - technical\". The owner decides")
    if any(r["commit"] != head for r in counted(runs)):
        raise LaunchStopped("an earlier attempt used another commit (EK8). The owner decides")
    check_clean(repo, runs)
    check_card(repo)
    check_copies(downloads, runs)
    return head, runs


# --- The run --------------------------------------------------------------------------------------------

def _without_message(line: str) -> str:
    """The message of an error could hold a number, so only its type is shown."""
    m = re.match(r"ERROR: (\w+)", line)
    return f"ERROR: {m[1]} (its message is in the copy of the notebook)" if m else line


def launch(expected_head: str, *, repo: Path = REPO, profile=windows_profile, runner=None, power=m4.power_source,
           awake=(m4.keep_awake, m4.release_awake), out=safe_print) -> int:
    """Checks, then one attempt; 0 if the notebook finished, 1 otherwise."""
    try:
        downloads = check_paths(profile)
        log_path = downloads / LAUNCHER_LOG
        out(f"log of the launcher: {log_path}\nlog of the notebook: {downloads / NOTEBOOK_LOG}")
        head, runs = check_before(repo, expected_head, downloads, power=power, out=out)
        if counted(runs):
            restore(repo, downloads, counted(runs)[-1], out)
    except LaunchStopped as exc:
        out(f"STOP before any run: {exc}")
        return 1
    except subprocess.CalledProcessError as exc:
        out(f"STOP before any run: git {exc.cmd[1]} failed")
        return 1
    runner = m4.load_runner() if runner is None else runner
    attempt, path, lines = len(counted(runs)) + 1, repo / NOTEBOOK, []

    def collect(text):
        lines.append(str(text))
        out(_without_message(str(text)))
    hold, release = awake
    if hold():
        out("sleep prevented while the launcher runs (SetThreadExecutionState)")
    else:
        out("WARNING: could not ask Windows to stay awake; check the sleep settings while it runs")
    try:
        m4.log_line(log_path, f"{m4.now_utc()} | start | {NAME} | attempt {attempt} | commit {head}", out)
        try:
            ok = runner(path, log=collect)
            err = "" if ok else f" | {m4.error_type(lines)}"
        except KeyboardInterrupt:
            ok, err = False, " | KeyboardInterrupt"
        except Exception as exc:             # noqa: BLE001 - logged by type and the run stops
            ok, err = False, f" | {type(exc).__name__}"
        started = any(re.match(r"cell \d+ \[1\] started", line) for line in lines)
        status = FINISHED if ok else FAILED if started else NOT_STARTED
        m4.log_line(log_path, f"{m4.now_utc()} | end   | {NAME} | attempt {attempt} | commit {head} | {status}{err}", out)
        if status != NOT_STARTED:
            copy = copy_path(downloads, attempt, status)
            m7.save_copy(path, copy)
            out(f"notebook copied to {copy}")
        entries = read_notebook_log(downloads / NOTEBOOK_LOG)
        check_logs(read_launcher_log(log_path), entries)
    except LaunchStopped as exc:
        out(f"STOP after the run: {exc}")
        return 1
    finally:
        release()
    if ok:
        out(f"card 39 finished at commit {head}. Next (not done here): the run commit")
        return 0
    if any(e["shown"] for e in entries):
        out("STOP: it failed after a result was shown. It is not run again (EK8): the owner decides")
    elif status == NOT_STARTED:
        out("STOP: no cell ran, so this attempt does not count. The same command can be used again")
    else:
        left = MAX_ATTEMPTS - attempt
        out(f"STOP: attempt {attempt} failed before any result was shown. Attempts left: {left}")
    return 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Run the notebook of card 39 once (Phase 8 M4, EK8).", allow_abbrev=False)
    ap.add_argument("--expected-head", required=True, help="the full commit hash the run must start from")
    return launch(ap.parse_args(argv).expected_head)                # no option changes a path


if __name__ == "__main__":
    sys.exit(main())
