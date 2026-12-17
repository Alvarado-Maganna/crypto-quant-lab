"""The seal check of a preflight: are the cards, the code, the rules and the notebook still the sealed ones?

Rules AM14 and AM15 of ``experiments/phase-6-amendment-3.md``. ``check_seal`` finds the **seal commit K** in the
history and compares the sealed files in three places: the seal commit, HEAD and the disk. It returns the seal, or
raises ``SealError`` with a message that names everything that does not match. It reads Git and files, never data.

**The seal.** The Status line of a sealed card is exactly ``- **Status:** sealed YYYY-MM-DD (seal K)``. The current K is
the one in HEAD. Its seal commit is the **first** commit of the history in which every card carries that date and that K,
so later commits never move it. It is refused if:

- an earlier commit already had a card with that K (the cards were sealed in different commits, or K was used twice);
- a commit of the history has a larger K (a seal cannot go back), or a seal between 1 and K - 1 is missing.

**What is compared** (AM14.3), in the seal commit, in HEAD and on disk:

- every file of ``code`` (``src/``, ``tests/``, ``requirements.txt``), by path and content; a file on disk that is not
  in HEAD, tracked or not, ignored or not, is a difference (only ``__pycache__`` is skipped);
- the notebook, which must also have no outputs: a preflight is one estimation and is not run twice (AM15);
- the governing documents listed in section 0 of the cards, against the sha256 written there; every card must list the
  same ones;
- each card from its first byte to the line before ``## 6. Variants log``, Status included. Sections 6-9 are free.

**Line endings.** Git may write a file on disk with CRLF and store it with LF (``core.autocrlf``). A file on disk is equal
to its Git blob if its bytes are, as they are or after CRLF -> LF. No other difference is accepted.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import NamedTuple

CODE = ("src", "tests", "requirements.txt")
STATUS_PREFIX = "- **Status:**"
SEALED = re.compile(r"- \*\*Status:\*\* sealed (\d{4}-\d{2}-\d{2}) \(seal ([1-9]\d*)\)")
END_OF_SEALED_PART = b"## 6. Variants log"
DOCUMENT_OR_HASH = re.compile(r"`(?:([\w./-]+\.md)|([0-9a-f]{64}))`")


class SealError(RuntimeError):
    """The cards are not sealed, or something sealed has changed. The message names it."""


class Seal(NamedTuple):
    """``k`` and ``date`` as written in the Status lines; ``commit``: full hash of the seal commit; ``documents``:
    ``{path: sha256}`` of the governing documents."""
    k: int
    date: str
    commit: str
    documents: dict


def _git(repo, *args) -> bytes:
    done = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=repo, capture_output=True)
    if done.returncode:
        raise SealError(f"git {' '.join(args)} failed: {done.stderr.decode('utf-8', 'replace').strip()}")
    return done.stdout


def _tree(repo, commit, paths) -> dict:
    """``{path: blob hash}`` of every file under ``paths`` in a commit."""
    out = {}
    for entry in _git(repo, "ls-tree", "-r", "-z", commit, "--", *paths).decode("utf-8").split("\0")[:-1]:
        meta, path = entry.split("\t", 1)
        out[path] = meta.split()[2]
    return out


def _blob(repo, commit, path):
    """The bytes of a file in a commit, or None if it is not there."""
    done = subprocess.run(["git", "cat-file", "blob", f"{commit}:{path}"], cwd=repo, capture_output=True)
    return done.stdout if done.returncode == 0 else None


def _unix(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def _same_on_disk(path: Path, blob_hash: str) -> bool:
    """Is the file on disk the Git blob ``blob_hash``, as it is or after CRLF -> LF?"""
    data = path.read_bytes()
    return any(hashlib.sha1(b"blob %d\0" % len(d) + d).hexdigest() == blob_hash for d in (data, _unix(data)))


# --- what a card says -----------------------------------------------------------------------------

def read_status(card: bytes):
    """``(date, K)`` of a card whose Status line is exactly the sealed one (AM14.1); None for anything else."""
    lines = [x for x in _unix(card).decode("utf-8").split("\n") if x.startswith(STATUS_PREFIX)]
    found = SEALED.fullmatch(lines[0]) if len(lines) == 1 else None
    if found is None:
        return None
    try:
        dt.date.fromisoformat(found[1])
    except ValueError:
        return None
    return found[1], int(found[2])


def sealed_part(card: bytes, name: str) -> bytes:
    """The card from its first byte to the line before ``## 6. Variants log`` (sections 0-5)."""
    lines = card.split(b"\n")
    ends = [i for i, x in enumerate(lines) if x == END_OF_SEALED_PART]
    if len(ends) != 1:
        raise SealError(f"{name}: {len(ends)} lines '{END_OF_SEALED_PART.decode()}', expected one")
    return b"\n".join(lines[:ends[0]])


def governing_documents(card: bytes, name: str) -> dict:
    """``{path: sha256}`` of the documents listed under "Governed by" in section 0 of a card."""
    text = _unix(card).decode("utf-8")
    block = re.search(r"^## 0\. .*?^- \*\*Governed by\*\*(.*?)^## ", text, re.S | re.M)
    tokens = DOCUMENT_OR_HASH.findall(block[1]) if block else []
    paths, hashes = [p for p, _ in tokens[::2]], [h for _, h in tokens[1::2]]
    if not tokens or len(paths) != len(hashes) or not all(paths) or not all(hashes) or len(set(paths)) != len(paths):
        raise SealError(f"{name}: section 0 must list each governing document once, followed by its sha256")
    return dict(zip(paths, hashes))


# --- the seal commit ------------------------------------------------------------------------------

def find_seal(repo, cards) -> tuple:
    """``(K, date, commit)`` of the current seal (AM14.2); ``SealError`` if there is no valid one."""
    if _git(repo, "rev-parse", "--is-shallow-repository").strip() != b"false":
        raise SealError("the history is incomplete (shallow clone): the seal commit cannot be found")

    def states(commit):
        return [None if (card := _blob(repo, commit, c)) is None else read_status(card) for c in cards]

    now = states("HEAD")
    for card, state in zip(cards, now):
        if state is None:
            raise SealError(f"{card} is not sealed in HEAD: its Status line must be exactly "
                            f"'{STATUS_PREFIX} sealed YYYY-MM-DD (seal K)'")
    if len(set(now)) != 1:
        raise SealError("the cards do not carry the same seal in HEAD: "
                        + ", ".join(f"{c}: {d} (seal {k})" for c, (d, k) in zip(cards, now)))
    (date, k), everyone = now[0], now

    # every commit that changed a card, oldest first
    log = _git(repo, "log", "--full-history", "--topo-order", "--reverse", "--format=%H", "HEAD", "--", *cards)
    history = [(commit, states(commit)) for commit in log.decode().split()]
    first = next(i for i, (_, s) in enumerate(history) if s == everyone)
    commit = history[first][0]
    for earlier, state in history[:first]:
        for card, s in zip(cards, state):
            if s is not None and s[1] == k:
                raise SealError(f"{card} already carried seal {k} in {earlier}, before the seal commit {commit}: the "
                                "cards must be sealed together, in one commit, and a new seal needs a new K")
    for other, state in history:
        if any(s is not None and s[1] > k for s in state):
            raise SealError(f"the cards carry seal {k}, but {other} has a later seal: a seal does not go back")
    complete = {s[0][1] for _, s in history[:first] if s[0] is not None and len(set(s)) == 1}
    missing = [j for j in range(1, k) if j not in complete]
    if missing:
        raise SealError(f"the cards carry seal {k}, but the history has no seal {missing}: seals are 1, 2, 3...")
    return k, date, commit


# --- the check ------------------------------------------------------------------------------------

def _differences(repo, commit, paths) -> list:
    """What differs under ``paths`` between the seal commit and HEAD, and between HEAD and the disk."""
    seal, head = _tree(repo, commit, paths), _tree(repo, "HEAD", paths)
    out = [f"{p}: missing in HEAD" for p in paths if not any(f == p or f.startswith(p + "/") for f in head)]
    out += [f"{f}: HEAD differs from the seal" for f in sorted({*seal, *head}) if seal.get(f) != head.get(f)]
    for f, blob_hash in head.items():
        path = repo / f
        if not path.is_file():
            out.append(f"{f}: in HEAD but not on disk")
        elif not _same_on_disk(path, blob_hash):
            out.append(f"{f}: the disk differs from HEAD")
    for p in paths:
        found = (repo / p).rglob("*") if (repo / p).is_dir() else []
        names = sorted(x.relative_to(repo).as_posix() for x in found if x.is_file() and "__pycache__" not in x.parts)
        out += [f"{f}: on disk but not in HEAD" for f in names if f not in head]
    return out


def _has_outputs(notebook: bytes, name: str) -> bool:
    try:
        cells = json.loads(notebook.decode("utf-8"))["cells"]
    except (ValueError, KeyError, TypeError) as exc:
        raise SealError(f"{name} is not a readable notebook: {exc}") from None
    return any(c.get("outputs") or c.get("execution_count") is not None for c in cells if c["cell_type"] == "code")


def check_seal(repo, *, cards, notebook, code=CODE) -> Seal:
    """Find the seal of ``cards`` and check everything it covers (module docstring); return it or raise ``SealError``.

    ``repo``: root of the Git repository. ``cards``, ``notebook`` and ``code``: paths relative to it, with "/"."""
    repo, cards = Path(repo), list(cards)
    if not cards or len(set(cards)) != len(cards):
        raise ValueError("give at least one card, each one once")
    k, date, commit = find_seal(repo, cards)
    problems = []

    if (repo / notebook).is_file() and _has_outputs((repo / notebook).read_bytes(), notebook):
        problems.append(f"{notebook}: it has outputs: it was already run, and it is not run twice (AM15)")
    problems += _differences(repo, commit, [*code, notebook])

    documents = []
    for card in cards:
        sealed = _blob(repo, commit, card)
        part = sealed_part(sealed, card)
        if sealed_part(_blob(repo, "HEAD", card), card) != part:
            problems.append(f"{card}: sections 0-5 in HEAD differ from the seal")
        path = repo / card
        disk = path.read_bytes() if path.is_file() else None
        if disk is None:
            problems.append(f"{card}: in HEAD but not on disk")
        elif part not in (sealed_part(d, card) for d in (_unix(disk), *([disk] if b"\r" in sealed else []))):
            problems.append(f"{card}: sections 0-5 on disk differ from the seal")
        documents.append(governing_documents(sealed, card))

    if any(d != documents[0] for d in documents):
        problems.append("the cards do not list the same governing documents with the same sha256")
    for path, written in documents[0].items():
        for where, data in (("the seal", _blob(repo, commit, path)), ("HEAD", _blob(repo, "HEAD", path))):
            if data is None or hashlib.sha256(data).hexdigest() != written:
                problems.append(f"{path}: its sha256 in {where} is not the one written in the cards")
        data = (repo / path).read_bytes() if (repo / path).is_file() else b""
        if written not in (hashlib.sha256(d).hexdigest() for d in (data, _unix(data))):
            problems.append(f"{path}: its sha256 on disk is not the one written in the cards")

    if problems:
        raise SealError(f"not the files of seal {k} ({commit}):\n- " + "\n- ".join(problems))
    return Seal(k, date, commit, documents[0])
