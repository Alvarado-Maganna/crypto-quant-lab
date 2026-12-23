"""Alarm for sealed files: does anything the lab closed differ from what was recorded? It reads Git, never `data/`.

`experiments/sealed-files.json` has three groups:
- `whole`: path -> sha256 of the whole file.
- `cards`: path -> sha256 of a closed card from its first byte to the line before `## 6.` (what follows stays free).
- `append_only`: path -> commit. Every line of the file at that commit must still be there, in the same order.

The sha256 is taken from the bytes stored in Git at HEAD, so line endings on disk do not matter. The file on disk is checked
too, in the three groups, so a change is reported before it is committed. The list covers experiment 22 onward. A card
enters the list when it is closed; between its seal and its run, `src/seal_check.py` does this job. This is an alarm, not
a wall: it tells that a file changed, whatever changed it.

Usage: python -X utf8 scripts/check_seals.py [--fill]
`--fill` writes the sha256 of the entries that are empty (""). It never replaces a recorded one.
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "experiments/sealed-files.json"
GROUPS = ("whole", "cards", "append_only")


def _git(root, *args):
    done = subprocess.run(["git", *args], cwd=root, capture_output=True)
    if done.returncode:
        raise LookupError(done.stderr.decode("utf-8", "replace").strip())
    return done.stdout


def committed(root, path, commit="HEAD"):
    return _git(root, "show", f"{commit}:{path}")


def sealed_part(data):
    """Bytes of a card before the line that starts with `## 6.`."""
    found = re.search(rb"^## 6\.", data, re.M)
    if not found:
        raise LookupError("no line starts with '## 6.'")
    return data[:found.start()]


def on_disk(root, path):
    """The file on disk with the line endings that Git stores."""
    try:
        return (Path(root) / path).read_bytes().replace(b"\r\n", b"\n")
    except OSError as error:
        raise LookupError(f"not on disk: {error}") from error


def digest(root, group, path):
    data = committed(root, path)
    return hashlib.sha256(sealed_part(data) if group == "cards" else data).hexdigest()


def lost_line(old, new):
    """First line of ``old`` that is not in ``new`` in the same order, or None."""
    rest = iter(new)
    return next((line for line in old if line not in rest), None)


def load(root):
    manifest = json.loads((Path(root) / MANIFEST).read_text(encoding="utf-8"))
    if set(manifest) != set(GROUPS) or not all(manifest.values()):
        raise ValueError(f"{MANIFEST} must have exactly these groups, none of them empty: {GROUPS}")
    return manifest


def problems(root=ROOT):
    """List of (path, what is wrong). Empty = nothing sealed changed."""
    manifest, out = load(root), []
    for group in GROUPS:
        for path, expected in manifest[group].items():
            try:
                if group == "append_only":
                    old = committed(root, path, expected).splitlines()
                    for where, new in (("at HEAD", committed(root, path)), ("on disk, not committed", on_disk(root, path))):
                        line = lost_line(old, new.splitlines())
                        if line is not None:
                            text = ascii(line.decode("utf-8", "replace"))[:90]
                            out.append((path, f"append_only: a recorded line was changed or removed {where}: {text}"))
                            break
                    continue
                found = digest(root, group, path)
                if found != expected:
                    out.append((path, f"{group}: recorded {expected or '(empty)'}, found {found}"))
                if group == "whole" and _git(root, "status", "--porcelain", "--", path).strip():
                    out.append((path, "whole: it has changes that are not committed"))
                if group == "cards":
                    saved = committed(root, path).replace(b"\r\n", b"\n")
                    if sealed_part(on_disk(root, path)) != sealed_part(saved):
                        out.append((path, "cards: its sealed part has changes that are not committed"))
            except LookupError as error:
                out.append((path, f"{group}: cannot be read: {ascii(str(error))}"))
    return out


def fill(root=ROOT):
    """Write the sha256 of the empty entries only. Returns the paths filled."""
    manifest, done = load(root), []
    for group in ("whole", "cards"):
        for path, expected in manifest[group].items():
            if expected == "":
                manifest[group][path] = digest(root, group, path)
                done.append(path)
    text = json.dumps(manifest, indent=2, ensure_ascii=True) + "\n"
    (Path(root) / MANIFEST).write_text(text, encoding="utf-8", newline="\n")
    return done


def main(argv):
    if argv not in ([], ["--fill"]):
        print(__doc__)
        return 2
    if argv:
        for path in fill():
            print("filled:", path)
    found = problems()
    for path, what in found:
        print(f"CHANGED {path}: {what}")
    total = sum(len(group) for group in load(ROOT).values())
    print(f"{total} sealed entries checked, {len(found)} problem(s).")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
