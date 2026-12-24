"""Runner of Phase 8, M0a: the portfolio bar study (``experiments/phase-8-m0a-decisions.md``, P1-P12).

Synthetic data only. Two modes:

- ``--smoke``: root seed 1, 50 worlds of each kind, P11 at full size with root seed 1. Writes to a new temporary
  folder outside the repository, deletes that folder when it ends, and prints only the times and the estimated
  time of the full run. A smoke run is never reported as a result (P10).
- full run: ``--expected-head <40-character hash>``. Needs a clean tree at that commit and no output folder yet.
  10,000 worlds of each N kind and 4,000 of each S kind (P10), then P11, then ``results.json`` and ``tables.md`` in
  ``experiments/phase-8-m0a-portfolio-bar/`` and the times in ``run.json`` next to them. Prints only the progress
  by blocks and the folder.

``--workers`` (default 4) processes. Every world has its own stream (P10) and the blocks are put back in order, so
``results.json`` does not depend on the number of processes. The JSON files are strict (``allow_nan=False``): an
undefined value is written as ``null``. Memory: each process holds one block; P11 runs in
the main process after the pool is closed (about 1.3 GB at most).

Usage (repo root)::

    .venv\\Scripts\\python.exe -X utf8 scripts/run_portfolio_bar.py --smoke
    .venv\\Scripts\\python.exe -X utf8 scripts/run_portfolio_bar.py --expected-head <hash>
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (REPO_ROOT, REPO_ROOT / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import numpy as np  # noqa: E402

import run_power_map as rpm  # noqa: E402  (repository and file helpers)
from src import portfolio_bar as pb  # noqa: E402

RunRefused = rpm.RunRefused
OUT = REPO_ROOT / "experiments" / "phase-8-m0a-portfolio-bar"
DEFAULT_WORKERS = 4
MAX_WORKERS = 8                      # 8 x about 150 MB, plus P11 alone afterwards: well under 5 GB
BLOCK = 250
SMOKE_ROOT = 1
SMOKE_WORLDS = 50
SMOKE_BLOCK = 25


def strict(x):
    """A copy of ``x`` for strict JSON: every float or numpy number that is NaN or infinite becomes ``None``."""
    if isinstance(x, dict):
        return {k: strict(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [strict(v) for v in x]
    if isinstance(x, np.ndarray):
        return [strict(v) for v in x.tolist()]
    if isinstance(x, np.bool_):
        return bool(x)
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return float(x) if math.isfinite(x) else None
    return x


def write_strict_json(path: Path, obj) -> None:
    """Strict JSON (``allow_nan=False``) through a temporary file and a rename, so a cut never leaves half a file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(strict(obj), indent=1, allow_nan=False), encoding="utf-8")
    os.replace(tmp, path)


def full_spec() -> dict:
    return {"root": pb.ROOT_SEED, "n_worlds": dict(pb.N_WORLDS), "block": BLOCK,
            "alarm_accounts": pb.ALARM_ACCOUNTS}


def smoke_spec() -> dict:
    return {"root": SMOKE_ROOT, "n_worlds": {k: SMOKE_WORLDS for k in pb.WORLD_TYPES}, "block": SMOKE_BLOCK,
            "alarm_accounts": pb.ALARM_ACCOUNTS}


def tasks(spec: dict) -> list[tuple]:
    """``(kind, first, last + 1, root)`` in the order of P2, then by world index."""
    out = []
    for kind in pb.WORLD_TYPES:
        n = spec["n_worlds"][kind]
        out += [(kind, a, min(a + spec["block"], n), spec["root"]) for a in range(0, n, spec["block"])]
    return out


def block_task(task: tuple) -> dict:
    kind, a, b, root = task
    return pb.run_block(kind, range(a, b), root=root)


def run_worlds(spec: dict, workers: int, progress=print) -> dict:
    """Every block, put back in the order of ``tasks`` whatever the order in which they finish."""
    todo = tasks(spec)
    done = [None] * len(todo)
    if workers <= 1:
        for i, t in enumerate(todo):
            done[i] = block_task(t)
            progress(f"blocks done: {i + 1} / {len(todo)}")
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            for i, res in enumerate(ex.map(block_task, todo)):      # map keeps the order of the tasks
                done[i] = res
                progress(f"blocks done: {i + 1} / {len(todo)}")
    results = {}
    for kind in pb.WORLD_TYPES:
        parts = [r for t, r in zip(todo, done) if t[0] == kind]
        results[kind] = {f: np.concatenate([p[f] for p in parts]) for f in pb.FIELDS}
    return results


def run_study(spec: dict, out: Path, workers: int = DEFAULT_WORKERS, progress=print) -> dict:
    """Run, write ``results.json`` and ``tables.md`` in ``out`` (which must not exist), return the times."""
    if not 1 <= workers <= MAX_WORKERS:
        raise RunRefused(f"--workers must be between 1 and {MAX_WORKERS}")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    t0 = time.perf_counter()
    results = run_worlds(spec, workers, progress)
    t1 = time.perf_counter()
    alarm = pb.alarm_table(root=spec["root"], n_accounts=spec["alarm_accounts"])
    t2 = time.perf_counter()
    summary = pb.summarize(results)
    doc = {"summary": summary, "alarm_p11": alarm, "spec": spec, "open_points": pb.OPEN_POINTS,
           "decisions": "experiments/phase-8-m0a-decisions.md",
           "limits": "Synthetic data only: 0 trials, no verdict, not evidence of an edge (decisions, intro)."}
    write_strict_json(out / "results.json", doc)
    (out / "tables.md").write_text(pb.tables_markdown(summary, alarm) + "\n", encoding="utf-8", newline="\n")
    return {"worlds_s": t1 - t0, "alarm_s": t2 - t1, "n_worlds": sum(spec["n_worlds"].values())}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--smoke", action="store_true", help="root seed 1, 50 worlds per kind, outside the repo")
    mode.add_argument("--expected-head", help="full commit hash that HEAD must be (full run)")
    ap.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    args = ap.parse_args(argv)
    if args.smoke:
        tmp = Path(tempfile.mkdtemp(prefix="portfolio_bar_smoke_"))
        try:
            out = rpm.check_out_dir(tmp / "out")
            t = run_study(smoke_spec(), out, args.workers, progress=lambda s: None)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)      # the smoke's outputs are never kept (P10)
        full_worlds = sum(pb.N_WORLDS.values())
        est = t["worlds_s"] * full_worlds / t["n_worlds"] + t["alarm_s"]
        print(f"Smoke (root {SMOKE_ROOT}, {SMOKE_WORLDS} worlds per kind, {args.workers} processes): "
              f"worlds {t['worlds_s']:.1f} s, P11 {t['alarm_s']:.1f} s")
        print(f"Estimated full run ({full_worlds:,} worlds): {est / 60:.0f} min with {args.workers} processes")
        return 0
    commit = rpm.check_repo(REPO_ROOT, args.expected_head)
    if OUT.exists():
        raise RunRefused(f"{OUT} exists: the study runs only once")
    start = rpm.utc_now()
    t = run_study(full_spec(), OUT, args.workers)
    write_strict_json(OUT / "run.json", {"commit": commit, "started_utc": start, "finished_utc": rpm.utc_now(),
                                         "workers": args.workers, "seconds": t, "versions": rpm.versions()})
    print(f"written: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
