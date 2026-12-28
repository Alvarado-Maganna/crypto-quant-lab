"""Runner of Phase 9, M1: the team study (``experiments/phase-9-m1-design.md``). Synthetic data only, one run.

    .venv\\Scripts\\python.exe -X utf8 scripts/run_team_bar.py --smoke
    .venv\\Scripts\\python.exe -X utf8 scripts/run_team_bar.py --expected-head <40-character hash>

``--smoke``: 200 worlds per case with root seed 1; prints only the times. Never reported as a result.
Full run: needs a clean tree at that commit and no output folder yet. Writes ``results.json``, ``tables.md`` and ``run.json``.
The result does not depend on ``--workers``.
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (REPO_ROOT, REPO_ROOT / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import run_power_map as rpm  # noqa: E402
from run_portfolio_bar import write_strict_json  # noqa: E402
from src import team_bar as tb  # noqa: E402

OUT = REPO_ROOT / "experiments" / "phase-9-m1-team-bar"
SMOKE_ROOT, SMOKE_WORLDS = 1, 200


def task(args: tuple) -> dict:
    return tb.run_cell(*args)


def run_all(n_worlds: int, root: int, workers: int, progress=None) -> list[dict]:
    todo = [(i, n_worlds, root) for i in range(len(tb.cells()))]
    if workers == 1:
        return [task(t) for t in todo]
    rows = []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for i, row in enumerate(ex.map(task, todo, chunksize=4), 1):      # map keeps the order
            rows.append(row)
            if progress and i % 100 == 0:
                progress(f"cases done: {i} / {len(todo)}")
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--smoke", action="store_true")
    mode.add_argument("--expected-head")
    ap.add_argument("--workers", type=int, default=4, choices=range(1, 9))
    args = ap.parse_args(argv)
    t0 = time.perf_counter()
    if args.smoke:
        run_all(SMOKE_WORLDS, SMOKE_ROOT, args.workers)
        s = time.perf_counter() - t0
        print(f"smoke: {s:.0f} s; full run, estimated: {s * tb.N_WORLDS / SMOKE_WORLDS / 60:.0f} min at most")
        return 0
    commit = rpm.check_repo(REPO_ROOT, args.expected_head)
    if OUT.exists():
        raise rpm.RunRefused(f"{OUT} exists: the study runs only once")
    start = rpm.utc_now()
    rows = run_all(tb.N_WORLDS, tb.ROOT_SEED, args.workers, print)
    OUT.mkdir(parents=True)
    write_strict_json(OUT / "results.json", {
        "limits": "Synthetic data only: 0 trials, no verdict, not evidence of an edge in any market.",
        "design": "experiments/phase-9-m1-design.md", "root_seed": tb.ROOT_SEED, "candidates": tb.CANDIDATES,
        "trials": {str(k): v for k, v in tb.TRIALS.items()}, "choice": tb.choose(rows), "cases": rows})
    (OUT / "tables.md").write_text(tb.tables(rows), encoding="utf-8", newline="\n")
    write_strict_json(OUT / "run.json", {"commit": commit, "started_utc": start, "finished_utc": rpm.utc_now(),
                                         "workers": args.workers, "seconds": time.perf_counter() - t0, "versions": rpm.versions()})
    print(f"written: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
