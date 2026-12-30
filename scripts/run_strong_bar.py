"""Runner of the study of rules that follow what rose (``experiments/phase-9-strong-design.md``). Synthetic data only, one run.

    .venv\\Scripts\\python.exe -X utf8 scripts/run_strong_bar.py --smoke
    .venv\\Scripts\\python.exe -X utf8 scripts/run_strong_bar.py --expected-head <40-character hash>

``--smoke``: one world of every 100, with root seed 1; prints only the time. Full run: a clean tree at that commit and no output yet.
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

import scipy  # noqa: E402

import run_power_map as rpm  # noqa: E402
from run_portfolio_bar import write_strict_json  # noqa: E402
from src import strong_bar as sb  # noqa: E402

OUT = REPO_ROOT / "experiments" / "phase-9-strong-bar"
SMOKE_ROOT, SMOKE_PART = 1, 100


def task(args: tuple) -> dict:
    return sb.run_cell(*args)


def run_all(n_worlds: int, n_measure: int, root: int, workers: int) -> list[dict]:
    todo = [(i, n_worlds, root, n_measure) for i in range(len(sb.cells()))]
    if workers == 1:
        return [task(t) for t in todo]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(task, todo))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--smoke", action="store_true")
    mode.add_argument("--expected-head")
    ap.add_argument("--workers", type=int, default=4, choices=range(1, 9))
    args = ap.parse_args(argv)
    t0 = time.perf_counter()
    if args.smoke:
        run_all(sb.N_WORLDS // SMOKE_PART, sb.N_MEASURE // SMOKE_PART, SMOKE_ROOT, args.workers)
        s = time.perf_counter() - t0
        print(f"smoke: {s:.0f} s; full run, estimated: {s * SMOKE_PART / 60:.0f} min at most")
        return 0
    commit = rpm.check_repo(REPO_ROOT, args.expected_head)
    if OUT.exists():
        raise rpm.RunRefused(f"{OUT} exists: the study runs only once")
    start = rpm.utc_now()
    rows = run_all(sb.N_WORLDS, sb.N_MEASURE, sb.ROOT_SEED, args.workers)
    OUT.mkdir(parents=True)
    limits = "Synthetic data only: 0 trials, no verdict, not evidence of an edge in any market."
    # the cases first: if the decision or the tables failed, the only run would not be lost
    write_strict_json(OUT / "cases.json", {"limits": limits, "design": "experiments/phase-9-strong-design.md", "root_seed": sb.ROOT_SEED, "cases": rows})
    write_strict_json(OUT / "run.json", {"commit": commit, "started_utc": start, "finished_utc": rpm.utc_now(), "workers": args.workers,
                                         "seconds": time.perf_counter() - t0, "versions": {**rpm.versions(), "scipy": scipy.__version__}})
    write_strict_json(OUT / "decision.json", {"limits": limits, "ladder": sb.LADDER, "limit": sb.LIMIT, "choice": sb.choose(rows),
                                              "do_not_decide": sb.too_few(rows),
                                              "for_information": {"limit_10": sb.choose(rows, limit=0.10), "margin": sb.choose(rows, sb.MARGIN), "every_world": sb.choose(rows, None)}})
    (OUT / "tables.md").write_text(sb.tables(rows), encoding="utf-8", newline="\n")
    print(f"written: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
