"""Tests of ``src/seal_check.py`` (AM14 and AM15 of ``experiments/phase-6-amendment-3.md``).

Every test builds a small Git repository with invented files in a temporary folder. The numbered comments are the cases
asked for after review R5 (``experiments/review-pooled-cards-f6.md``); case 2 is the attack of its finding 1. No file of
this repository is read and no market data is used.
"""

import hashlib
import json
import re
import shutil
import subprocess

import pytest

from src import seal_check as sc

CARDS = ["experiments/34_a.md", "experiments/35_b.md", "experiments/36_c.md"]
RULES = ["docs/protocol.md", "experiments/amendment.md"]
NOTEBOOK = "notebooks/preflight.ipynb"
DRAFT, SEAL_1, SEAL_2 = "draft", "sealed 2026-12-18 (seal 1)", "sealed 2026-12-19 (seal 2)"


def git(repo, *args):
    done = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def write(repo, path, text):
    (repo / path).parent.mkdir(parents=True, exist_ok=True)
    (repo / path).write_bytes(text.encode("utf-8"))


def edit(repo, path, old, new):
    text = (repo / path).read_bytes().decode("utf-8")
    assert old in text
    write(repo, path, text.replace(old, new, 1))


def commit(repo, message="change"):
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def status(repo, text, cards=CARDS):
    for card in cards:
        old = re.search(r"- \*\*Status:\*\*.*", (repo / card).read_bytes().decode("utf-8"))[0]
        edit(repo, card, old, f"- **Status:** {text}")


def check(repo, **kw):
    return sc.check_seal(repo, **{"cards": CARDS, "notebook": NOTEBOOK, **kw})


def fails(repo, *words):
    with pytest.raises(sc.SealError) as err:
        check(repo)
    for word in words:
        assert word in str(err.value), str(err.value)
    return str(err.value)


def notebook(source="count()", outputs=(), count=None):
    cells = [{"cell_type": "markdown", "source": ["# Preflight"]},
             {"cell_type": "code", "source": [source], "outputs": list(outputs), "execution_count": count}]
    return json.dumps({"cells": cells, "metadata": {}, "nbformat": 4, "nbformat_minor": 5}, indent=1) + "\n"


def card_text(number, hashes):
    rules = "\n".join(f"  - `{path}`, its rules\n    (`{digest}`)" for path, digest in hashes.items())
    return (f"# Experiment {number} · invented → text\n\n## 0. Header\n\n- **Status:** {DRAFT}\n"
            f"- **Governed by** (`git show HEAD:<file> | sha256sum`):\n{rules}\n\n  They win.\n\n"
            "## 1. Hypothesis\n\nclaim\n\n## 5. Criteria\n\nminimum 30\n\n"
            "## 6. Variants log\n\npending\n\n## 8. Deviations\n\nnone\n")


@pytest.fixture(scope="module")
def template(tmp_path_factory):
    """A repository with draft cards: two commits, nothing sealed."""
    repo = tmp_path_factory.mktemp("template")
    git(repo, "init", "-q", "-b", "main")
    for key, value in (("user.name", "Test"), ("user.email", "test@example.com"), ("core.autocrlf", "false"),
                       ("commit.gpgsign", "false"), ("core.hooksPath", ".git/no-hooks")):
        git(repo, "config", key, value)
    write(repo, "src/gates.py", "MINIMUM = 30\n")
    write(repo, "src/data/load.py", "x = 1\n")
    write(repo, "tests/test_gates.py", "def test():\n    pass\n")
    write(repo, "requirements.txt", "numpy==2.5.4\n")
    write(repo, ".gitignore", "*.tmp.py\n__pycache__/\n")
    write(repo, NOTEBOOK, notebook())
    for path in RULES:
        write(repo, path, f"rules of {path}\n")
    commit(repo, "code and rules")
    hashes = {p: hashlib.sha256((repo / p).read_bytes()).hexdigest() for p in RULES}
    for number, card in zip((34, 35, 36), CARDS):
        write(repo, card, card_text(number, hashes))
    commit(repo, "draft cards")
    return repo


@pytest.fixture
def draft(template, tmp_path):
    return shutil.copytree(template, tmp_path / "repo")


@pytest.fixture
def sealed(draft):
    status(draft, SEAL_1)
    commit(draft, "seal 1")
    return draft


def head(repo):
    return git(repo, "rev-parse", "HEAD")


# --- 1. A correct seal ----------------------------------------------------------------------------

def test_a_correct_seal_passes_and_names_its_commit(sealed):                      # case 1
    seal = check(sealed)
    assert (seal.k, seal.date, seal.commit) == (1, "2026-12-18", head(sealed))
    assert list(seal.documents) == RULES


def test_commits_that_touch_nothing_sealed_do_not_move_the_seal(sealed):
    first = head(sealed)
    write(sealed, "README.md", "news\n")
    commit(sealed)
    write(sealed, "experiments/other.md", "not committed\n")
    (sealed / "src/__pycache__").mkdir()
    write(sealed, "src/__pycache__/gates.cpython-313.pyc", "cache")
    assert check(sealed).commit == first


# --- 2. Code --------------------------------------------------------------------------------------

def test_the_attack_of_review_r5_is_refused(sealed):                              # case 2
    edit(sealed, "src/gates.py", "30", "10")
    commit(sealed, "lower the minimum")
    for card in CARDS:
        edit(sealed, card, "none\n", "none\none more line\n")
    commit(sealed, "touch the three cards")
    fails(sealed, "src/gates.py: HEAD differs from the seal")


@pytest.mark.parametrize("path", ["src/gates.py", "src/data/load.py", "tests/test_gates.py", "requirements.txt"])
@pytest.mark.parametrize("committed", [True, False])
def test_changed_code_is_refused(sealed, path, committed):
    write(sealed, path, "changed\n")
    if committed:
        commit(sealed)
    fails(sealed, f"{path}: " + ("HEAD differs from the seal" if committed else "the disk differs from HEAD"))


@pytest.mark.parametrize("committed", [True, False])
def test_deleted_code_is_refused(sealed, committed):
    (sealed / "src/data/load.py").unlink()
    if committed:
        commit(sealed)
    fails(sealed, "src/data/load.py: " + ("HEAD differs from the seal" if committed else "in HEAD but not on disk"))


@pytest.mark.parametrize("path", ["src/new.py", "tests/test_new.py", "src/ignored.tmp.py"])
def test_a_new_file_in_src_or_tests_is_refused(sealed, path):                     # case 10
    write(sealed, path, "x = 1\n")
    fails(sealed, f"{path}: on disk but not in HEAD")
    git(sealed, "add", "-f", path)                                               # staged is not committed
    fails(sealed, f"{path}: on disk but not in HEAD")
    git(sealed, "commit", "-q", "-m", "new file")
    fails(sealed, f"{path}: HEAD differs from the seal")


def test_a_change_that_git_was_told_to_ignore_is_refused(sealed):
    git(sealed, "update-index", "--assume-unchanged", "src/gates.py")
    edit(sealed, "src/gates.py", "30", "10")
    assert git(sealed, "status", "--porcelain") == ""
    fails(sealed, "src/gates.py: the disk differs from HEAD")


# --- 3. Cards -------------------------------------------------------------------------------------

@pytest.mark.parametrize("cards", [CARDS[1:2], CARDS])
@pytest.mark.parametrize("committed", [True, False])
def test_a_change_in_sections_0_to_5_is_refused(sealed, cards, committed):        # case 3
    for card in cards:
        edit(sealed, card, "minimum 30", "minimum 10")
    if committed:
        commit(sealed)
    message = fails(sealed)
    for card in CARDS:
        assert (f"{card}: sections 0-5" in message) == (card in cards)


@pytest.mark.parametrize("cards", [CARDS[:1], CARDS])
@pytest.mark.parametrize("committed", [True, False])
def test_a_note_in_section_8_keeps_the_seal(sealed, cards, committed):            # case 4
    first = head(sealed)
    for card in cards:
        edit(sealed, card, "none\n", "a set-up error was fixed\n")
    if committed:
        commit(sealed)
    assert check(sealed).commit == first


def test_a_status_changed_only_on_disk_is_refused(sealed):
    status(sealed, "sealed 2026-12-18 (seal 2)")
    fails(sealed, "sections 0-5 on disk differ from the seal")


def test_a_card_without_the_line_of_section_6_is_refused(sealed):
    edit(sealed, CARDS[0], "## 6. Variants log", "## 6. Log")
    commit(sealed)
    fails(sealed, CARDS[0], "## 6. Variants log")


# --- 4. Rules and notebook ------------------------------------------------------------------------

@pytest.mark.parametrize("path", RULES)
@pytest.mark.parametrize("committed", [True, False])
def test_a_changed_rule_is_refused(sealed, path, committed):                      # case 5
    write(sealed, path, "another rule\n")
    if committed:
        commit(sealed)
    fails(sealed, f"{path}: its sha256 " + ("in HEAD" if committed else "on disk"))


def test_a_rule_already_different_when_it_was_sealed_is_refused(draft):
    write(draft, RULES[1], "another rule\n")
    status(draft, SEAL_1)
    commit(draft)
    fails(draft, f"{RULES[1]}: its sha256 in the seal")


def test_the_three_cards_must_list_the_same_rules(draft):
    text = (draft / CARDS[2]).read_bytes().decode("utf-8")
    digest = sc.governing_documents(text.encode("utf-8"), "card")[RULES[1]]
    edit(draft, CARDS[2], f"  - `{RULES[1]}`, its rules\n    (`{digest}`)\n", "")
    status(draft, SEAL_1)
    commit(draft)
    fails(draft, "do not list the same governing documents")


@pytest.mark.parametrize("old, new", [(f"`{RULES[1]}`, its rules", "its rules"), ("- **Governed by**", "- **Rules**")])
def test_a_card_must_list_each_rule_with_its_hash(draft, old, new):
    edit(draft, CARDS[0], old, new)
    status(draft, SEAL_1)
    commit(draft)
    fails(draft, CARDS[0], "section 0 must list each governing document")


@pytest.mark.parametrize("committed", [True, False])
def test_a_changed_notebook_is_refused(sealed, committed):                        # case 6
    write(sealed, NOTEBOOK, notebook("count_again()"))
    if committed:
        commit(sealed)
    fails(sealed, f"{NOTEBOOK}: " + ("HEAD differs from the seal" if committed else "the disk differs from HEAD"))


@pytest.mark.parametrize("outputs, count", [([{"output_type": "stream", "name": "stdout", "text": "28"}], 1), ([], 1)])
@pytest.mark.parametrize("when", ["on disk", "committed", "before the seal"])
def test_a_notebook_that_was_run_is_not_run_again(draft, outputs, count, when):   # case 11
    def run_it():
        write(draft, NOTEBOOK, notebook(outputs=outputs, count=count))
    if when == "before the seal":
        run_it()
    status(draft, SEAL_1)
    commit(draft)
    if when != "before the seal":
        run_it()
    if when == "committed":
        commit(draft)
    fails(draft, f"{NOTEBOOK}: it has outputs", "not run twice")


# --- 5. What counts as a seal ---------------------------------------------------------------------

@pytest.mark.parametrize("text", [                                                 # case 7
    "draft", "draft — pending review and seal", "to be sealed 2026-12-18 (seal 1)", "draft, sealed 2026-12-18 (seal 1)",
    "sealed 2026-12-18", "sealed 2026-12-18 (seal K)", "sealed 2026-12-18 (seal 0)", "sealed 2026-12-18 (seal 1) ",
    "sealed 2026-12-18 (seal 1), not yet", "Sealed 2026-12-18 (seal 1)", "sealed 2026-13-18 (seal 1)",
    "sealed YYYY-MM-DD (seal 1)"])
def test_any_other_status_is_not_a_seal(draft, text):
    status(draft, text)
    write(draft, "README.md", "x\n")
    commit(draft)
    fails(draft, CARDS[0], "is not sealed in HEAD")


def test_two_status_lines_are_not_a_seal(sealed):
    edit(sealed, CARDS[0], "## 1. Hypothesis", f"- **Status:** {SEAL_1}\n\n## 1. Hypothesis")
    commit(sealed)
    fails(sealed, CARDS[0], "is not sealed in HEAD")


def test_cards_sealed_in_different_commits_are_refused(draft):                     # case 8
    status(draft, SEAL_1, CARDS[:1])
    early = commit(draft)
    fails(draft, CARDS[1], "is not sealed in HEAD")
    status(draft, SEAL_1, CARDS[1:])
    commit(draft)
    fails(draft, CARDS[0], early, "sealed together")


def test_different_dates_or_numbers_are_refused(sealed):
    status(sealed, "sealed 2026-12-19 (seal 1)", CARDS[:1])
    commit(sealed)
    fails(sealed, "do not carry the same seal")


def test_a_new_seal_after_a_fix_passes(sealed):                                    # case 9
    edit(sealed, "src/gates.py", "\n", "  # fixed\n")
    commit(sealed, "fix")
    fails(sealed, "src/gates.py")
    status(sealed, SEAL_2)
    second = commit(sealed, "seal 2")
    write(sealed, "README.md", "later\n")
    commit(sealed)
    seal = check(sealed)
    assert (seal.k, seal.date, seal.commit) == (2, "2026-12-19", second)


@pytest.mark.parametrize("through_draft", [True, False])
def test_the_same_number_cannot_be_used_for_a_second_seal(sealed, through_draft):
    edit(sealed, "src/gates.py", "30", "10")
    if through_draft:
        status(sealed, DRAFT)
        commit(sealed)
    status(sealed, "sealed 2026-12-19 (seal 1)")
    commit(sealed)
    fails(sealed, "already carried seal 1")


def test_a_number_cannot_be_skipped_or_go_back(sealed):
    status(sealed, "sealed 2026-12-19 (seal 3)")
    commit(sealed)
    fails(sealed, "no seal [2]")
    status(sealed, SEAL_1)
    commit(sealed)
    fails(sealed, "does not go back")


# --- 6. Line endings and the history --------------------------------------------------------------

def test_crlf_on_disk_is_not_a_change_but_a_change_with_crlf_is(sealed):
    git(sealed, "config", "core.autocrlf", "true")
    paths = [*CARDS, *RULES, NOTEBOOK, "src/gates.py", "requirements.txt"]
    for path in paths:
        (sealed / path).unlink()
    git(sealed, "checkout", "--", ".")
    assert all(b"\r\n" in (sealed / p).read_bytes() for p in paths)
    assert git(sealed, "status", "--porcelain") == ""
    assert check(sealed).k == 1
    edit(sealed, "src/gates.py", "30", "10")
    edit(sealed, CARDS[0], "minimum 30", "minimum 10")
    edit(sealed, RULES[0], "rules", "other rules")
    fails(sealed, "src/gates.py: the disk", f"{CARDS[0]}: sections 0-5 on disk", f"{RULES[0]}: its sha256 on disk")


def test_a_shallow_clone_is_refused(sealed, tmp_path):
    git(tmp_path, "clone", "-q", "--depth", "1", sealed.as_uri(), "shallow")
    fails(tmp_path / "shallow", "shallow")


def test_the_message_names_everything_that_differs(sealed):
    write(sealed, "src/gates.py", "a\n")
    write(sealed, RULES[0], "b\n")
    write(sealed, NOTEBOOK, notebook("c()"))
    fails(sealed, "src/gates.py", RULES[0], NOTEBOOK, "seal 1")


def test_paths_are_validated(sealed):
    for cards in ([], [CARDS[0], CARDS[0]]):
        with pytest.raises(ValueError):
            check(sealed, cards=cards)
    with pytest.raises(sc.SealError, match="notebooks/none.ipynb: missing in HEAD"):
        check(sealed, notebook="notebooks/none.ipynb")
