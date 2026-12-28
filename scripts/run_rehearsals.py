"""Runner of Phase 9, M5: the rehearsals (``experiments/phase-9-m5-rehearsal-note.md``). Synthetic data only.

    .venv\\Scripts\\python.exe -X utf8 scripts/run_rehearsals.py --smoke
    .venv\\Scripts\\python.exe -X utf8 scripts/run_rehearsals.py --expected-head <40-character hash>

``--smoke``: 1,000 worlds and root seed 1, for an invented example; prints only the time. Never reported as a result.
Full run: needs a clean tree at that commit and the committed file ``SETTINGS``. It rehearses every idea and team of that file
that has no output yet, and never one that has it (E6: one run for each). The result does not depend on ``--workers``.

``SETTINGS``: ``{"ideas": [{"number", "name", "months", "later", "markets": [[name, kind], ...], "weights",
"n_trials"}], "teams": [{"number", "name", "members", "shares", "months", "later", "n_trials"}]}``. No published result is
needed. ``n_trials``: the counter at the commit of the finalists, plus what the card adds (its reading and its run).
With more than 40 markets use ``--workers 1``: each worker needs about 1.5 GB.
"""
from __future__ import annotations

import argparse
import json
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
from src import rehearsal as rh  # noqa: E402

SETTINGS = REPO_ROOT / "experiments" / "phase-9-m5-settings.json"
OUT = REPO_ROOT / "experiments" / "phase-9-m5-rehearsals"
SMOKE_ROOT, SMOKE_WORLDS = 1, 1000
LIMITS = "Synthetic data only: 0 trials, no verdict, not evidence of an edge in any market. It orders the queue."


def idea_of(d: dict) -> rh.Idea:
    weights = None if d["weights"] is None else tuple(d["weights"])
    return rh.Idea(d["number"], d["months"], tuple(tuple(m) for m in d["markets"]), d["later"], weights)


def plan(settings: dict) -> list[tuple]:
    """Every rehearsal of the file, checked before the first one starts: ``(number, name, function, arguments)``."""
    ideas = {d["number"]: d for d in settings["ideas"]}
    teams = settings["teams"]
    if len(ideas) != len(settings["ideas"]) or len({t["number"] for t in teams}) != len(teams):
        raise rpm.RunRefused("a number appears twice")
    out = []
    for d in settings["ideas"]:
        rh.idea_case(idea_of(d))
        out.append((d["number"], d["name"], rh.rehearse_idea, (idea_of(d), d["n_trials"])))
    for t in teams:
        members = tuple(idea_of(ideas[n]) for n in t["members"])
        case = rh.team_case(t["number"], members, tuple(t["shares"]), t["months"], t["later"])
        out.append((t["number"], t["name"], rh.rehearse_team, (case, members, t["n_trials"])))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--smoke", action="store_true")
    mode.add_argument("--expected-head")
    ap.add_argument("--workers", type=int, default=4, choices=range(1, 9))
    args = ap.parse_args(argv)
    if args.smoke:
        t0, example = time.perf_counter(), rh.Idea(1, 360, tuple((str(i), "broad stocks") for i in range(10)), 248)
        with ProcessPoolExecutor(max_workers=args.workers) as ex:
            rh.rehearse_idea(example, 30, SMOKE_ROOT, SMOKE_WORLDS, SMOKE_WORLDS * args.workers, ex.map)
        print(f"smoke, ten markets and 30 years, {SMOKE_WORLDS * args.workers} worlds: {time.perf_counter() - t0:.0f} s")
        return 0
    commit = rpm.check_repo(REPO_ROOT, args.expected_head)
    todo = plan(json.loads(SETTINGS.read_text(encoding="utf-8")))
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        for number, name, function, arguments in todo:
            path = OUT / f"{number:03d}.json"
            if path.exists():
                print(f"{number:03d}: already rehearsed, not repeated")
                continue
            t0, start = time.perf_counter(), rpm.utc_now()
            result = function(*arguments, mapper=ex.map)
            write_strict_json(path, {
                "limits": LIMITS, "name": name, "root_seed": rh.ROOT_SEED, "result": result,
                "run": {"commit": commit, "started_utc": start, "finished_utc": rpm.utc_now(), "workers": args.workers,
                        "seconds": time.perf_counter() - t0, "versions": rpm.versions()}})
            print(f"{number:03d}: written in {time.perf_counter() - t0:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
