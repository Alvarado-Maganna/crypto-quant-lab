"""Tests of the launcher of card 39 (``scripts/run_phase8_m4.py``; EK8), with invented repositories, logs and results.

No notebook is executed and no price is read: a fake runner writes what ``run_notebook.run`` and the notebook would write.
GitHub is a second repository on this disk. The clock is invented too, and moves one second each time it is read.
"""
import ast
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO / "scripts"))

import run_phase8_m4 as R  # noqa: E402

SECRET = "0.98765"                                           # an invented result: it may never leave the notebook
CARD_TEXT = """# Card

- **Status:** draft

## 6. Variants log

**Count before the run:** pending.
"""


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True, encoding="utf-8").stdout.strip()


def commit(repo, message, push=True):
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", message)
    if push:
        git(repo, "push", "-q", "origin", f"HEAD:refs/heads/{R.BRANCH}")
    return git(repo, "rev-parse", "HEAD")


def edit(path, old, new):
    text = path.read_text(encoding="utf-8")
    assert text.count(old) == 1
    path.write_bytes(text.replace(old, new).encode("utf-8"))


def notebook_text(source="result()", outputs=()):
    cell = {"cell_type": "code", "execution_count": 1 if outputs else None, "id": "a", "metadata": {}, "outputs": list(outputs),
            "source": source}
    return json.dumps({"cells": [cell], "metadata": {}, "nbformat": 4, "nbformat_minor": 5}, indent=1) + "\n"


def counted(text="graded months: 225\nmonths with a change: 81\n", **more):
    """The count notebook after it ran."""
    return notebook_text("count()", [{"output_type": "stream", "name": "stdout", "text": text, **more}]).encode()


@pytest.fixture(scope="module")
def template(tmp_path_factory):
    """A repository with the card sealed and counted, its GitHub, and an empty home."""
    root = tmp_path_factory.mktemp("template")
    repo = root / "repo"
    for folder in ("experiments", "notebooks"):
        (repo / folder).mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "--bare", str(root / "github")], check=True)
    git(repo, "init", "-q")
    for key, value in (("user.name", "t"), ("user.email", "t@example.invalid"), ("core.autocrlf", "false")):
        git(repo, "config", key, value)
    git(repo, "remote", "add", "origin", "../github")
    (repo / R.CARD).write_bytes(CARD_TEXT.encode())
    (repo / R.NOTEBOOK).write_bytes(notebook_text().encode())
    (repo / R.COUNT_NOTEBOOK).write_bytes(notebook_text("count()").encode())
    commit(repo, "draft")
    edit(repo / R.CARD, "** draft", "** sealed 2026-12-26 (seal 1)")
    commit(repo, "seal")
    edit(repo / R.CARD, "pending.", "81 months with a change.")
    (repo / R.COUNT_NOTEBOOK).write_bytes(counted())
    commit(repo, "count")
    (root / "home" / "Downloads").mkdir(parents=True)
    return root


class Place:
    def __init__(self, root, monkeypatch):
        self.root, self.repo, self.home = root, root / "repo", root / "home"
        self.down = self.home / "Downloads"
        self.nb, self.said, self.awake, self.runs = self.repo / R.NOTEBOOK, [], [], 0
        self.power, self.profile, self.second = "ac", self.home, 0
        monkeypatch.setenv("USERPROFILE", str(self.home))
        monkeypatch.setenv("HOME", str(self.home))
        monkeypatch.setattr(R.m4, "now_utc", self.now)

    def now(self):
        self.second += 1
        return f"2026-12-27 10:{self.second // 60:02d}:{self.second % 60:02d} UTC"

    @property
    def head(self):
        return git(self.repo, "rev-parse", "HEAD")

    def note(self, text, name=None):
        with open(self.down / (name or R.NOTEBOOK_LOG), "a", encoding="utf-8", newline="\n") as f:
            f.write(f"{self.now()} | {text}\n")

    def entries(self):
        path = self.down / R.NOTEBOOK_LOG
        return path.read_text(encoding="utf-8").count("| attempt ") - path.read_text(encoding="utf-8").count("shown") if path.exists() else 0

    def runner(self, how):
        """``how``: "smoke", "seal" (fails in the seal check), "checks" (before a result), "table" (after it), "good" or "cut"."""
        def run(path, log):
            self.runs += 1
            assert path == self.nb and not R.m4.has_outputs(R.m4.disk_notebook(self.repo, R.NOTEBOOK))
            if how == "smoke":
                log("STOP: smoke test failed on kernel 'cql-venv': x\nNo cell was run; the notebook was not changed.")
                return False
            log("cell 1 [1] started")
            if how != "seal":
                k = self.entries() + 1
                self.note(f"attempt {k} | HEAD {self.head} | seal 1 {'b' * 40}")
                if how in ("table", "good"):
                    self.note(f"result shown | attempt {k} | HEAD {self.head}")
            nb = json.loads(self.nb.read_text(encoding="utf-8"))
            nb["cells"][0].update(execution_count=1, outputs=[
                {"output_type": "stream", "name": "stdout", "text": f"DSR {SECRET} in run {self.runs}"}])
            self.nb.write_bytes(json.dumps(nb, indent=1).encode())
            if how == "cut":
                raise SystemExit("a hard cut: nothing after this line happens")
            if how != "good":
                log(f"ERROR: ValueError the value was {SECRET}")
            return how == "good"
        return run

    def launch(self, how="good", **changes):
        self.said = []
        args = {"repo": self.repo, "profile": lambda: self.profile, "runner": self.runner(how), "power": lambda: self.power,
                "awake": (lambda: self.awake.append("on") or True, lambda: self.awake.append("off")), "out": self.said.append}
        code = R.launch(changes.pop("head", self.head), **{**args, **changes})
        assert SECRET not in self.text
        return code

    @property
    def text(self):
        return "\n".join(map(str, self.said))

    def refused(self, *words):
        """The next launch stops before running, says why, and changes no file."""
        before, runs = self.files(), self.runs
        assert self.launch() == 1
        assert "STOP before any run" in self.text and all(w in self.text for w in words), self.text
        assert self.runs == runs and self.files() == before

    def files(self):
        return {p: p.read_bytes() for folder in (self.down, self.repo / "notebooks", self.repo / "experiments")
                for p in folder.iterdir() if p.is_file()}

    def copy(self, k, status):
        return self.down / f"fase8-M4-39_trend_seven_markets-attempt{k}-{status}.ipynb"

    def copies(self):
        return sorted(p.name.split("-attempt")[1] for p in self.down.glob("*.ipynb"))

    def log(self, name=R.LAUNCHER_LOG):
        return (self.down / name).read_text(encoding="utf-8").splitlines()


@pytest.fixture
def place(template, tmp_path, monkeypatch):
    shutil.copytree(template, tmp_path / "w")
    return Place(tmp_path / "w", monkeypatch)


# =========================================================================================================
# a) The good case and the attempts
# =========================================================================================================

def test_one_good_run(place):
    head = place.head
    assert place.launch() == 0 and place.runs == 1
    assert [re.sub(r"^\S+ \S+ UTC \| ", "", x) for x in place.log()] == [
        f"start | {R.NAME} | attempt 1 | commit {head}", f"end   | {R.NAME} | attempt 1 | commit {head} | finished"]
    assert place.copies() == ["1-finished.ipynb"] and place.copy(1, "finished").read_bytes() == place.nb.read_bytes()
    assert place.awake == ["on", "off"] and place.head == head       # it made no commit
    place.refused("already showed a result", "The owner decides")


@pytest.mark.parametrize("how", ["seal", "checks"])
def test_a_failure_before_a_result_is_copied_restored_and_tried_again(place, how):
    assert place.launch(how) == 1
    assert "Attempts left: 2" in place.text and "ERROR: ValueError (its message is in the copy" in place.text
    failed = place.nb.read_bytes()
    assert place.copy(1, "failed").read_bytes() == failed and SECRET.encode() in failed
    assert place.launch() == 0 and "restored from HEAD" in place.text        # the fake runner refuses a notebook with outputs
    assert place.copies() == ["1-failed.ipynb", "2-finished.ipynb"] and place.copy(1, "failed").read_bytes() == failed


def test_an_attempt_that_fails_in_the_seal_check_is_only_in_the_log_of_the_launcher(place):
    place.launch("seal")
    assert not (place.down / R.NOTEBOOK_LOG).exists()
    place.launch("checks")
    assert len(place.log(R.NOTEBOOK_LOG)) == 1 and "attempt 1 |" in place.log(R.NOTEBOOK_LOG)[0]
    assert place.launch() == 0 and len(place.log()) == 6


def test_a_failure_after_a_result_is_never_tried_again(place):
    assert place.launch("table") == 1
    assert "failed after a result was shown" in place.text and place.copies() == ["1-failed.ipynb"]
    place.refused("already showed a result")
    git(place.repo, "restore", R.NOTEBOOK)                           # not even with a clean notebook
    place.refused("already showed a result")


def test_three_attempts_at_most(place):
    for left in (2, 1, 0):
        assert place.launch("checks") == 1 and f"Attempts left: {left}" in place.text
    assert place.copies() == ["1-failed.ipynb", "2-failed.ipynb", "3-failed.ipynb"]
    place.refused("already 3 attempts")


def test_the_third_attempt_can_finish(place):
    place.launch("seal"), place.launch("checks")
    assert place.launch() == 0 and place.copies()[-1] == "3-finished.ipynb"


def test_a_failed_smoke_test_does_not_count(place):
    for _ in range(4):
        assert place.launch("smoke") == 1 and "does not count" in place.text
    assert place.copies() == [] and place.launch() == 0 and place.copies() == ["1-finished.ipynb"]


@pytest.mark.parametrize("error", [KeyboardInterrupt, RuntimeError])
def test_an_error_of_the_runner_is_logged_by_its_type(place, error):
    def runner(path, log):
        log("cell 1 [1] started")
        raise error(SECRET)
    assert place.launch(runner=runner) == 1 and place.awake == ["on", "off"]
    assert place.log()[-1].endswith(f"| failed | {error.__name__}")


def cut(place, written=True):
    """The computer goes off: the log has no end and there is no copy."""
    clean = place.nb.read_bytes()
    with pytest.raises(SystemExit):
        place.launch("cut")
    if not written:                                                  # run_notebook writes the file only at the end
        place.nb.write_bytes(clean)
    assert len(place.log()) == 1 and place.copies() == []


def test_after_a_hard_cut_the_outputs_are_copied_before_restoring(place):
    cut(place)
    outputs = place.nb.read_bytes()
    assert place.launch() == 0
    assert place.copies() == ["1-cut.ipynb", "2-finished.ipynb"] and place.copy(1, "cut").read_bytes() == outputs


def test_after_a_hard_cut_without_outputs_there_is_nothing_to_copy(place):
    cut(place, written=False)
    assert place.launch() == 0 and place.copies() == ["2-finished.ipynb"]


def test_a_hard_cut_counts(place):
    place.launch("checks"), place.launch("checks")
    with pytest.raises(SystemExit):
        place.launch("cut")
    place.refused("already 3 attempts")


# =========================================================================================================
# b) Every reason to stop before running
# =========================================================================================================

def test_another_head(place):
    old = git(place.repo, "rev-parse", "HEAD~1")
    for head, words in ((old, "not the expected"), (place.head[:12], "full 40-character"), ("", "full 40-character")):
        assert place.launch(head=head) == 1 and words in place.text and place.runs == 0


def test_a_commit_that_github_does_not_have(place):
    (place.repo / "x.md").write_text("x")
    head = commit(place.repo, "not pushed", push=False)
    place.refused(f"{head} is not in origin/{R.BRANCH}")
    git(place.repo, "update-ref", f"refs/remotes/origin/{R.BRANCH}", head)   # the local note says yes; GitHub says no
    place.refused("push it before the run")
    git(place.repo, "push", "-q", "origin", f"HEAD:refs/heads/{R.BRANCH}")
    assert place.launch() == 0


def test_a_commit_in_another_branch_of_github(place):
    (place.repo / "x.md").write_text("x")
    commit(place.repo, "elsewhere", push=False)
    git(place.repo, "push", "-q", "origin", "HEAD:refs/heads/other")
    place.refused("push it before the run")


def test_github_does_not_answer(place):
    (place.root / "github").rename(place.root / "gone")
    place.refused("could not be read from GitHub")


@pytest.mark.parametrize("change", ["tracked", "staged", "untracked", "notebook cells", "notebook outputs"])
def test_changes_without_commit(place, change):
    if change in ("tracked", "staged"):
        edit(place.repo / R.CARD, "# Card", "# Other")
        if change == "staged":
            git(place.repo, "add", "-A")
    elif change == "untracked":
        (place.repo / "experiments" / "new.md").write_text("x")
    elif change == "notebook cells":
        place.nb.write_bytes(notebook_text("other()").encode())
    else:
        place.nb.write_bytes(notebook_text().replace('"execution_count": null', '"execution_count": 7').encode())
    place.refused("the log has no attempt" if "notebook" in change else "uncommitted change or untracked file")


def test_changes_without_commit_after_an_attempt(place):
    place.launch("checks")
    good = place.nb.read_bytes()
    edit(place.nb, "result()", "other()")
    place.refused("its cells differ from HEAD")
    place.nb.write_bytes(good)
    (place.repo / "new.py").write_text("x")
    place.refused("uncommitted change or untracked file")


@pytest.mark.parametrize("old, new, words", [
    ("sealed 2026-12-26 (seal 1)", "draft", "not sealed in HEAD"),
    ("sealed 2026-12-26 (seal 1)", "sealed 2026-12-26 (seal 3)", "has no seal"),
    ("81 months with a change.", "pending.", "exactly one line")])
def test_a_card_that_is_not_ready(place, old, new, words):
    edit(place.repo / R.CARD, old, new)
    commit(place.repo, "card")
    place.refused("the card is not ready", words)


@pytest.mark.parametrize("wrong", [80, 82])
def test_a_count_that_is_not_the_one_of_the_notebook(place, wrong):
    edit(place.repo / R.CARD, "81 months", f"{wrong} months")
    commit(place.repo, "a typing error")
    place.refused(f"the card says {wrong} months with a change and the count notebook shows 81")
    assert not (place.down / R.LAUNCHER_LOG).exists()                # no attempt was used, so it can be corrected
    edit(place.repo / R.CARD, f"{wrong} months", "81 months")
    commit(place.repo, "corrected")
    assert place.launch() == 0


ERROR = {"output_type": "error", "ename": "E", "evalue": "", "traceback": []}


@pytest.mark.parametrize("saved", [
    notebook_text("count()").encode(), counted("graded months: 225\n"), counted("months with a change: 81\n" * 2),
    counted("about months with a change: 81\n"), counted(name="stderr"),
    notebook_text("count()", [{"output_type": "stream", "name": "stdout", "text": "months with a change: 81\n"}, ERROR]).encode()],
    ids=["no outputs", "no line", "two lines", "another line", "not printed", "an error"])
def test_a_count_notebook_that_does_not_show_its_count(place, saved):
    (place.repo / R.COUNT_NOTEBOOK).write_bytes(saved)
    commit(place.repo, "count notebook")
    place.refused("does not show its count")
    assert not (place.down / R.LAUNCHER_LOG).exists()


def test_the_line_of_the_count_is_the_one_that_the_module_writes(place):
    from src import trend_card as tc
    lines = tc.count_lines(tc.CountShown(225, 4719, 18.76, 57, True))
    (place.repo / R.COUNT_NOTEBOOK).write_bytes(counted("\n".join(lines) + "\n"))
    commit(place.repo, "count notebook")
    assert R.counted_months(place.repo) == 57


def test_a_notebook_committed_with_outputs(place):
    place.nb.write_bytes(notebook_text().replace('"execution_count": null', '"execution_count": 7').encode())
    commit(place.repo, "outputs")
    place.refused("has outputs at HEAD")


def test_the_battery(place):
    place.power = "battery"
    place.refused("on battery")
    place.power = "unknown"
    assert place.launch() == 0 and "WARNING: the power source" in place.text


def test_the_paths_cannot_be_moved(place, monkeypatch):
    place.profile = place.root / "another"
    place.refused("is USERPROFILE changed?")
    monkeypatch.undo()
    if sys.platform == "win32":
        assert R.windows_profile() == Path.home()                    # the check that the real launch makes
        monkeypatch.setenv("USERPROFILE", str(place.home))
        assert R.windows_profile() != Path.home()
        with pytest.raises(R.LaunchStopped, match="is USERPROFILE changed"):
            R.check_paths()


def test_the_command_has_no_other_option(monkeypatch):
    monkeypatch.setattr(R, "launch", lambda head, **kw: (head, kw))
    assert R.main(["--expected-head", "x"]) == ("x", {})
    for extra in (["--log", "x"], ["--repo", "x"], []):
        with pytest.raises(SystemExit):
            R.main((["--expected-head", "x"] if extra else []) + extra)


def test_an_attempt_with_another_commit(place):
    place.launch("checks")
    git(place.repo, "restore", R.NOTEBOOK)
    (place.repo / "x.md").write_text("x")
    commit(place.repo, "later")
    place.refused("an earlier attempt used another commit")


# =========================================================================================================
# c) The logs and the copies
# =========================================================================================================

def rewrite(place, name, change):
    path = place.down / name
    path.write_bytes(change(path.read_bytes()))


DAMAGE = {
    "a line that is not understood": lambda b: b + b"hello\n",
    "the last line cut": lambda b: b[:-1],
    "an empty file": lambda b: b"",
    "an empty line": lambda b: b + b"\n",
    "the first line lost": lambda b: b.split(b"\n", 1)[1],
    "the first line twice": lambda b: b.split(b"\n", 1)[0] + b"\n" + b,
    "another number": lambda b: b.replace(b"attempt 1 ", b"attempt 2 "),
    "the lines in another order": lambda b: b"\n".join(b.rstrip(b"\n").split(b"\n")[::-1]) + b"\n",
}


@pytest.mark.parametrize("name", [R.LAUNCHER_LOG, R.NOTEBOOK_LOG])
@pytest.mark.parametrize("damage", DAMAGE)
def test_a_damaged_log(place, name, damage):
    place.launch("checks"), place.launch("checks")
    rewrite(place, name, DAMAGE[damage])
    place.refused("is damaged")


def test_logs_that_contradict_each_other(place):
    head = place.head
    place.note(f"attempt 1 | HEAD {head} | seal 1 {'b' * 40}")       # the notebook ran without the launcher
    place.refused("contradict", "attempt 1 of the notebook is not inside")


def test_a_log_of_the_launcher_that_was_deleted(place):
    place.launch("table")
    (place.down / R.LAUNCHER_LOG).unlink()
    place.refused("contradict")


def test_a_log_of_the_notebook_that_was_deleted(place):
    place.launch("good")
    (place.down / R.NOTEBOOK_LOG).unlink()
    git(place.repo, "restore", R.NOTEBOOK)
    place.refused("contradict", 'did not write "result shown"')


def test_a_result_line_that_was_deleted(place):
    place.launch("good")
    rewrite(place, R.NOTEBOOK_LOG, lambda b: b.split(b"\n")[0] + b"\n")
    place.refused("contradict")


@pytest.mark.parametrize("case", ["another commit", "after the end", "two in one attempt", "no cell ran"])
def test_an_attempt_of_the_notebook_that_does_not_fit(place, case):
    if case == "no cell ran":
        place.launch("smoke")
        place.note(f"attempt 1 | HEAD {place.head} | seal 1 {'b' * 40}")
    else:
        place.launch("checks")
        if case == "another commit":
            rewrite(place, R.NOTEBOOK_LOG, lambda b: b.replace(place.head.encode(), b"c" * 40))
        elif case == "after the end":
            place.note(f"attempt 2 | HEAD {place.head} | seal 1 {'b' * 40}")
        else:
            rewrite(place, R.NOTEBOOK_LOG, lambda b: b + b.replace(b"attempt 1", b"attempt 2"))
    place.refused("contradict")


def test_a_copy_is_never_overwritten(place):
    place.copy(1, "finished").write_bytes(b"mine")
    place.refused("Not explained: ['fase8-M4-39_trend_seven_markets-attempt1-finished.ipynb']")
    assert place.copy(1, "finished").read_bytes() == b"mine"


def test_a_copy_that_appears_during_the_run_is_not_overwritten(place):
    good = place.runner("good")

    def runner(path, log):
        place.copy(1, "finished").write_bytes(b"mine")
        return good(path, log)
    assert place.launch(runner=runner) == 1 and "already exists" in place.text and "STOP after the run" in place.text
    assert place.copy(1, "finished").read_bytes() == b"mine" and SECRET in place.nb.read_text(encoding="utf-8")


def test_a_copy_that_is_missing_or_different_stops_and_nothing_is_restored(place):
    place.launch("checks")
    good = place.copy(1, "failed").read_bytes()
    place.copy(1, "failed").write_bytes(good + b" ")
    place.refused("is not the same as its copy")
    assert SECRET in place.nb.read_text(encoding="utf-8")            # the only good outputs are still there
    place.copy(1, "failed").unlink()
    place.refused("missing: ['fase8-M4-39_trend_seven_markets-attempt1-failed.ipynb']")
    place.copy(1, "failed").write_bytes(good)
    assert place.launch() == 0


# =========================================================================================================
# d) What the launcher may not do
# =========================================================================================================

def test_the_launcher_names_no_loader_and_makes_no_commit():
    source = (REPO / "scripts" / "run_phase8_m4.py").read_text(encoding="utf-8")
    assert "basket" not in source and source.isascii()
    orders = {ast.unparse(n.args[1]) for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Call)
              and ast.unparse(n.func) in ("m4.git", "m4.git_yes")}
    assert orders == {"'rev-parse'", "'fetch'", "'merge-base'", "'status'", "'show'", "'restore'"}
    assert "subprocess.run" not in source and "Popen" not in source and "os.system" not in source


def test_it_runs_the_notebook_of_the_card_and_reads_the_log_that_it_writes():
    first, *_ = ["".join(c["source"]) for c in json.loads((REPO / R.NOTEBOOK).read_text(encoding="utf-8"))["cells"]
                 if c["cell_type"] == "code"]
    assert f'NOTEBOOK = "{R.NOTEBOOK}"' in first and f'CARD = "{R.CARD}"' in first
    assert f'LOG = Path.home() / "Downloads" / "{R.NOTEBOOK_LOG}"' in first and R.LAUNCHER_LOG != R.NOTEBOOK_LOG
    assert R.MAX_ATTEMPTS == 3 and (REPO / R.CARD).is_file()
