"""Run a notebook top to bottom on the kernel ``cql-venv`` and write its outputs back into the file.

Phase 6, M2 (decision C20 of ``experiments/intraday-code-decisions-f6.md``; plan route M2 / M4). Before the
first cell a **smoke test** runs in the same kernel and checks that:

- the kernel's Python is the repo's ``.venv`` interpreter (``.venv\\Scripts\\python.exe`` on Windows);
- numpy and pandas have exactly the versions pinned in ``requirements.txt`` (read from the file, not copied
  here).

If the kernel ``cql-venv`` does not exist, or the smoke test fails, the script stops: **no cell runs and
the notebook file is not touched** (byte for byte). Otherwise every code cell runs in order on that new
kernel, so the saved outputs have no hidden state; the run stops at the first error, which is saved too.
The notebook is read, validated and written with ``nbformat`` (pinned in ``requirements.txt``);
``jupyter_client`` comes with ``ipykernel``. ``jupyter`` and ``nbconvert`` are not needed.

The kernel is chosen by name, so the script can be launched with the ``.venv`` Python or with another one
that has ``nbformat`` and ``jupyter_client``: the cells always run on ``cql-venv``, and the smoke test
checks it.

Usage (repo root)::

    .venv\\Scripts\\python.exe scripts/run_notebook.py notebooks/<NN>_<name>.ipynb
    .venv\\Scripts\\python.exe scripts/run_notebook.py --smoke-only        # only the smoke test

Create the kernel once (``docs/backtester.md`` section 11)::

    .venv\\Scripts\\python.exe -m ipykernel install --user --name cql-venv --display-name "crypto-quant-lab .venv"
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

try:
    import nbformat
    from jupyter_client.kernelspec import NoSuchKernel
except ImportError as exc:                      # a Python without the notebook packages
    sys.exit(f"run_notebook.py needs nbformat and jupyter_client ({exc}). Launch it with the repo's .venv: "
             r".venv\Scripts\python.exe scripts/run_notebook.py <notebook>")

REPO = Path(__file__).resolve().parents[1]
KERNEL_NAME = "cql-venv"
REQUIREMENTS = REPO / "requirements.txt"
SMOKE_PACKAGES = ("numpy", "pandas")
SMOKE_TAG = "CQL-SMOKE "
SMOKE_CODE = ("import json, sys, numpy, pandas\n"
              f"print({SMOKE_TAG!r} + json.dumps({{'executable': sys.executable, "
              "'numpy': numpy.__version__, 'pandas': pandas.__version__}))")
CREATE_KERNEL = (r'.venv\Scripts\python.exe -m ipykernel install --user --name cql-venv '
                 r'--display-name "crypto-quant-lab .venv"')


class SmokeTestFailed(RuntimeError):
    """The kernel is missing or is not the repo's .venv with the pinned numpy / pandas."""


def venv_python(repo: Path = REPO) -> Path:
    """The ``.venv`` interpreter of the repo."""
    return repo / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def expected_versions(requirements: Path = REQUIREMENTS, packages=SMOKE_PACKAGES) -> dict:
    """``{package: version}`` pinned with ``==`` in ``requirements.txt``; a package not pinned raises."""
    found = {}
    for line in Path(requirements).read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\s*([A-Za-z0-9_.\-]+)\s*==\s*([^\s#]+)", line)
        if m and m.group(1).lower() in packages:
            found[m.group(1).lower()] = m.group(2)
    missing = [p for p in packages if p not in found]
    if missing:
        raise ValueError(f"{missing} not pinned with == in {requirements}")
    return found


def _same_file(a, b) -> bool:
    return os.path.normcase(os.path.realpath(str(a))) == os.path.normcase(os.path.realpath(str(b)))


def check_smoke(found: dict, expected: dict, python: Path) -> list:
    """The problems of a smoke-test result (an empty list means it passed)."""
    problems = []
    if not _same_file(found.get("executable", ""), python):
        problems.append(f"kernel Python is {found.get('executable')!r}, expected the repo .venv {str(python)!r}")
    for pkg, version in expected.items():
        if found.get(pkg) != version:
            problems.append(f"{pkg} {found.get(pkg)!r} in the kernel, requirements.txt pins {version!r}")
    return problems


def start_kernel(kernel_name: str, cwd: Path):
    """``(kernel manager, client)`` of a new kernel; ``SmokeTestFailed`` if the kernelspec does not exist."""
    from jupyter_client.manager import start_new_kernel
    try:
        return start_new_kernel(kernel_name=kernel_name, cwd=str(cwd))
    except NoSuchKernel as exc:
        raise SmokeTestFailed(f"kernel {kernel_name!r} not found. Create it once, from the repo root:\n    "
                              f"{CREATE_KERNEL}") from exc


def _execute(kc, code: str, timeout_s: float, *, store_history=True):
    """Run ``code``; return ``(outputs, error content or None)`` as nbformat outputs."""
    msg_id = kc.execute(code, store_history=store_history)
    outputs, error = [], None
    while True:
        msg = kc.get_iopub_msg(timeout=timeout_s)
        if msg["parent_header"].get("msg_id") != msg_id:
            continue
        kind, content = msg["msg_type"], msg["content"]
        if kind == "status" and content["execution_state"] == "idle":
            break
        if kind not in ("stream", "display_data", "execute_result", "error"):
            continue
        if kind == "stream" and outputs and outputs[-1].output_type == "stream" \
                and outputs[-1].name == content["name"]:
            outputs[-1].text += content["text"]
            continue
        outputs.append(nbformat.v4.output_from_msg(msg))
        if kind == "error":
            error = content
    return outputs, error


def smoke_test(kc, *, expected: dict, python: Path, timeout_s: float = 120) -> dict:
    """Run the smoke test in the kernel; return what it found or raise ``SmokeTestFailed``."""
    outputs, error = _execute(kc, SMOKE_CODE, timeout_s, store_history=False)
    if error:
        raise SmokeTestFailed(f"smoke test raised {error['ename']}: {error['evalue']}")
    text = "".join(o.get("text", "") for o in outputs if o.output_type == "stream")
    line = next((x for x in text.splitlines() if x.startswith(SMOKE_TAG)), None)
    if line is None:
        raise SmokeTestFailed(f"smoke test printed nothing usable: {text!r}")
    found = json.loads(line[len(SMOKE_TAG):])
    problems = check_smoke(found, expected, python)
    if problems:
        raise SmokeTestFailed("; ".join(problems))
    return found


def run(path, *, kernel_name=KERNEL_NAME, smoke_only=False, timeout_s=3600, starter=start_kernel,
        python=None, requirements=REQUIREMENTS, log=print) -> bool:
    """Smoke test, then every code cell of ``path`` in order; True if the smoke test passed and no cell raised.

    On a failed smoke test (or a missing kernel) no cell runs and ``path`` is not written. ``starter`` and
    ``python`` exist for the tests (a fake kernel; no ``cql-venv`` needed)."""
    path = None if path is None else Path(path)
    nb = None
    if not smoke_only:
        nb = nbformat.read(str(path), as_version=4)
        nbformat.validate(nb)
    expected = expected_versions(requirements)
    python = venv_python() if python is None else Path(python)
    try:
        km, kc = starter(kernel_name, path.parent if path is not None else REPO)
    except SmokeTestFailed as exc:
        log(f"STOP: {exc}\nNo cell was run; the notebook was not changed.")
        return False
    ran, ok = False, True
    try:
        try:
            found = smoke_test(kc, expected=expected, python=python)
        except SmokeTestFailed as exc:
            log(f"STOP: smoke test failed on kernel {kernel_name!r}: {exc}\nNo cell was run; the notebook was "
                "not changed.")
            return False
        log(f"smoke test OK on kernel {kernel_name!r}: {found['executable']}; "
            + ", ".join(f"{p} {found[p]}" for p in expected))
        if smoke_only:
            return True
        ran = True
        count = 0
        for i, cell in enumerate(nb.cells):
            if cell.cell_type != "code":
                continue
            count += 1
            t0 = time.time()
            outputs, error = _execute(kc, cell.source, timeout_s)
            for o in outputs:
                if o.output_type == "execute_result":
                    o.execution_count = count
            cell.outputs, cell.execution_count = outputs, count
            log(f"cell {i} [{count}] {time.time() - t0:7.1f} s")
            if error:
                log(f"ERROR: {error['ename']} {error['evalue']}")
                ok = False
                break
    finally:
        kc.stop_channels()
        km.shutdown_kernel(now=True)
        if ran:
            nbformat.validate(nb)
            nbformat.write(nb, str(path))
    return ok


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Run a notebook on the kernel cql-venv after a smoke test.")
    ap.add_argument("notebook", nargs="?", help="path of the .ipynb to run (omit with --smoke-only)")
    ap.add_argument("--smoke-only", action="store_true", help="run only the smoke test and stop")
    ap.add_argument("--kernel", default=KERNEL_NAME, help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    if args.notebook is None and not args.smoke_only:
        ap.error("give a notebook, or --smoke-only")
    ok = run(args.notebook, kernel_name=args.kernel, smoke_only=args.smoke_only)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
