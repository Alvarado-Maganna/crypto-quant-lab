"""The alarm of scripts/check_seals.py: the real repository is intact, and every kind of change is caught in a toy one."""
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check_seals", ROOT / "scripts" / "check_seals.py")
seals = importlib.util.module_from_spec(spec)
spec.loader.exec_module(seals)

PLAN, CARD, LOG = "experiments/plan.md", "experiments/90_card.md", "experiments/log.md"
CARD_TEXT = "# Card\nStatus: closed\n## 5. Plan\nrule A\n## 6. Variants log\nfree\n## 9. Conclusion\nfree\n"


def git(root, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=root, check=True,
                          capture_output=True).stdout.decode().strip()


def write(root, path, text):
    (root / path).write_text(text, encoding="utf-8", newline="\n")


def commit(root):
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "x")
    return git(root, "rev-parse", "HEAD")


@pytest.fixture
def toy(tmp_path):
    (tmp_path / "experiments").mkdir()
    git(tmp_path, "init", "-q")
    write(tmp_path, PLAN, "plan\n")
    write(tmp_path, CARD, CARD_TEXT)
    write(tmp_path, LOG, "one\ntwo\n")
    base = commit(tmp_path)
    write(tmp_path, seals.MANIFEST, json.dumps({"whole": {PLAN: ""}, "cards": {CARD: ""}, "append_only": {LOG: base}}))
    assert len(seals.problems(tmp_path)) == 2                      # an empty entry is a problem, not a pass
    assert seals.fill(tmp_path) == [PLAN, CARD]
    commit(tmp_path)
    assert seals.problems(tmp_path) == []
    return tmp_path


def test_nothing_sealed_changed_in_this_repository():
    assert seals.problems(ROOT) == []


@pytest.mark.parametrize("path, text", [
    (PLAN, "plan!\n"),
    (CARD, CARD_TEXT.replace("rule A", "rule B")),
    (CARD, CARD_TEXT.replace("Status: closed", "Status: open")),
    (CARD, CARD_TEXT.replace("## 6. Variants log", "## Variants log")),
    (LOG, "one\n2\n"),
    (LOG, "two\none\n"),
    (LOG, "two\n"),
])
def test_a_committed_change_is_caught(toy, path, text):
    write(toy, path, text)
    commit(toy)
    assert [p for p, _ in seals.problems(toy)] == [path]


@pytest.mark.parametrize("path, text", [
    (PLAN, "plan!\n"),
    (CARD, CARD_TEXT.replace("rule A", "rule B")),
    (LOG, "one\n2\n"),
])
def test_a_change_that_is_not_committed_is_caught(toy, path, text):
    write(toy, path, text)
    assert [p for p, _ in seals.problems(toy)] == [path]


@pytest.mark.parametrize("path", [PLAN, CARD, LOG])
def test_a_file_deleted_on_disk_is_caught(toy, path):
    (toy / path).unlink()
    assert [p for p, _ in seals.problems(toy)] == [path]


def test_allowed_changes_and_windows_line_endings_pass_before_the_commit(toy):
    (toy / CARD).write_bytes((CARD_TEXT + "a dated note\n").replace("\n", "\r\n").encode())
    (toy / LOG).write_bytes(b"one\r\ntwo\r\nnew note\r\n")
    assert seals.problems(toy) == []


@pytest.mark.parametrize("path", [PLAN, CARD, LOG])
def test_a_deleted_file_is_caught(toy, path):
    (toy / path).unlink()
    commit(toy)
    assert path in [p for p, _ in seals.problems(toy)]


@pytest.mark.parametrize("path, text", [
    (CARD, CARD_TEXT + "a dated note\n"),
    (LOG, "one\nnew row\ntwo\nnew note\n"),
])
def test_allowed_changes_pass(toy, path, text):
    write(toy, path, text)
    commit(toy)
    assert seals.problems(toy) == []


def test_fill_never_replaces_a_recorded_value(toy):
    write(toy, PLAN, "plan!\n")
    commit(toy)
    assert seals.fill(toy) == []
    assert [p for p, _ in seals.problems(toy)] == [PLAN]


def test_every_whole_file_is_locked_and_every_lock_names_a_real_file():
    """.claude/settings.json stops the editing tools on each `whole` file, and names no file that does not exist."""
    deny = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
    whole = seals.load(ROOT)["whole"]
    missing = [path for path in whole if f"Edit(/{path})" not in deny]
    assert missing == []
    assert "Edit(/experiments/sealed-files.json)" in deny
    outside = {"Edit(/data/**)", "Edit(./.env)", "Read(./.env)"}
    assert outside <= set(deny)
    unknown = [rule for rule in deny if rule not in outside
               and not (rule.startswith("Edit(/") and rule.endswith(")") and (ROOT / rule[6:-1]).is_file())]
    assert unknown == []


def test_an_empty_group_is_an_error(toy):
    write(toy, seals.MANIFEST, json.dumps({"whole": {}, "cards": {CARD: ""}, "append_only": {LOG: "HEAD"}}))
    with pytest.raises(ValueError):
        seals.problems(toy)
