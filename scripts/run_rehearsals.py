"""Runner of Phase 9, M5: the rehearsals (``experiments/phase-9-m5-rehearsal-note.md``). Synthetic data only.

    .venv\\Scripts\\python.exe -X utf8 scripts/run_rehearsals.py --smoke
    .venv\\Scripts\\python.exe -X utf8 scripts/run_rehearsals.py --expected-head <40-character hash>
    .venv\\Scripts\\python.exe -X utf8 scripts/run_rehearsals.py --queue

``--smoke``: 1,000 worlds and root seed 1, for an invented example; prints only the time. Never reported as a result.
Full run: needs a clean tree at that commit and the committed file ``SETTINGS``. It rehearses every idea and team of that file
that has no output yet, and never one that has it (E6: one run for each). The result does not depend on ``--workers``.
Each output keeps its entry of ``SETTINGS``; if the file now says something else for it, nothing starts. After a cut, the
finished outputs make the tree dirty: commit them first, and start again with the new commit.

``--queue``: once every entry of ``SETTINGS`` has its output, writes ``queue.json`` and ``queue.md`` with the order of A6.

``SETTINGS``: ``{"ideas": [{"number", "name", "months", "later", "markets": [[name, kind], ...], "weights",
"n_trials"}], "teams": [{"number", "name", "members", "shares", "months", "later", "n_trials"}]}``. No published result is
needed. ``n_trials`` (amendment 4, G2): the counter at the commit of the finalists, plus 2 for an idea alone (its reading
and its run) or 2k + 1 for a team of k.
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
MIN_N = 29                                             # the counter after G7 of amendment 4 (27), plus the reading and the run
REACHES = 0.50
LIMITS = "Synthetic data only: 0 trials, no verdict, not evidence of an edge in any market. It orders the queue."


def idea_of(d: dict) -> rh.Idea:
    weights = None if d["weights"] is None else tuple(d["weights"])
    return rh.Idea(d["number"], d["months"], tuple(tuple(m) for m in d["markets"]), d["later"], weights)


def plan(settings: dict) -> list[tuple]:
    """Every rehearsal of the file, checked before the first one starts: ``(number, name, function, arguments, entry)``.
    The entry is what the output keeps: the settings of the idea, or those of the team with those of its members."""
    ideas = {d["number"]: d for d in settings["ideas"]}
    teams = settings["teams"]
    if len(ideas) != len(settings["ideas"]) or len({t["number"] for t in teams}) != len(teams):
        raise rpm.RunRefused("a number appears twice")
    if any(type(d[k]) is not int for d in settings["ideas"] + teams for k in ("number", "months", "n_trials")):
        raise rpm.RunRefused("number, months and n_trials are whole numbers")
    if any(d["later"] is not None and type(d["later"]) is not int for d in settings["ideas"] + teams):
        raise rpm.RunRefused("later is a whole number or null")
    trials = {d["n_trials"] for d in settings["ideas"]}
    if len(trials) != 1 or min(trials) < MIN_N:
        raise rpm.RunRefused(f"every idea has the same N, {MIN_N} or more (G2)")
    if any(t["n_trials"] != min(trials) - 2 + 2 * len(t["members"]) + 1 for t in teams):
        raise rpm.RunRefused("a team of k adds 2k + 1 (G2)")
    out = []
    for d in settings["ideas"]:
        rh.idea_case(idea_of(d))
        out.append((d["number"], d["name"], rh.rehearse_idea, (idea_of(d), d["n_trials"]), {"idea": d}))
    for t in teams:
        members = tuple(idea_of(ideas[n]) for n in t["members"])
        case = rh.team_case(t["number"], members, tuple(t["shares"]), t["months"], t["later"])
        out.append((t["number"], t["name"], rh.rehearse_team, (case, members, t["n_trials"]),
                    {"team": t, "members": [ideas[n] for n in t["members"]]}))
    return out


def read_outputs(todo: list[tuple]) -> dict:
    """``{number: saved output}``. Refuses an output of other settings, or one that the file does not name."""
    entries, saved = {x[0]: x[4] for x in todo}, {}
    for path in sorted(OUT.glob("[0-9]*.json")):
        number, content = int(path.stem), json.loads(path.read_text(encoding="utf-8"))
        if number not in entries:
            raise rpm.RunRefused(f"{path.name}: not in the settings")
        if content["settings"] != entries[number] or content["result"]["number"] != number:
            raise rpm.RunRefused(f"{path.name}: rehearsed with other settings")
        saved[number] = content
    return saved


def write_queue(todo: list[tuple]) -> list[dict]:
    """The order of A6, by ``rehearsal.queue``. "Reaches 50 %" uses the share without rounding (amendment 4, G2)."""
    saved = read_outputs(todo)
    missing = [x[0] for x in todo if x[0] not in saved]
    if missing or not todo:
        raise rpm.RunRefused(f"no queue yet, without output: {missing}")
    rows = []
    for place, number in enumerate(rh.queue([c["result"] for c in saved.values()]), start=1):
        r = saved[number]["result"]
        today = next(g["today"] for g in r["grid"] if g["advantage"] == r["value"])
        rows.append({"place": place, "number": number, "name": saved[number]["name"], "team": "members" in r,
                     "months": r["months"], "n_trials": r["n_trials"], "open": r["share"], "today": today,
                     "reaches_50": r["share"] >= REACHES})
    alone = [r for r in rows if not r["team"]]
    under = sum(not r["reaches_50"] for r in alone)
    write_strict_json(OUT / "queue.json", {"limits": LIMITS, "advantage": rh.COMMON_VALUE, "ideas": len(alone),
                                           "ideas_under_50": under, "queue": rows})
    lines = ["# Phase 9, M5: the queue", "", LIMITS, "",
             f"Share of invented worlds recognized when the advantage is {rh.COMMON_VALUE:.2f} for all (amendment 4, G2). Order of A6: "
             "whole percent by the open door, then more months, then the order of the list.", "",
             "| Place | No. | Name | Months | N | Open door | Today's grade | Reaches 50 % |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        now = "not possible" if r["today"] is None else f"{100 * r['today']:.2f} %"
        lines.append(f"| {r['place']} | {r['number']} | {r['name']} | {r['months']} | {r['n_trials']} | {100 * r['open']:.2f} % | "
                     f"{now} | {'yes' if r['reaches_50'] else 'no'} |")
    lines += ["", f"Ideas alone that do not reach 50 %: {under} of {len(alone)} (signal \"Search\" of R4: more than half).", ""]
    (OUT / "queue.md").write_bytes("\n".join(lines).encode("utf-8"))
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--smoke", action="store_true")
    mode.add_argument("--expected-head")
    mode.add_argument("--queue", action="store_true")
    ap.add_argument("--workers", type=int, default=4, choices=range(1, 9))
    args = ap.parse_args(argv)
    if args.smoke:
        t0, example = time.perf_counter(), rh.Idea(1, 360, tuple((str(i), "broad stocks") for i in range(10)), 248)
        with ProcessPoolExecutor(max_workers=args.workers) as ex:
            rh.rehearse_idea(example, 30, SMOKE_ROOT, SMOKE_WORLDS, SMOKE_WORLDS * args.workers, ex.map)
        print(f"smoke, ten markets and 30 years, {SMOKE_WORLDS * args.workers} worlds: {time.perf_counter() - t0:.0f} s")
        return 0
    commit = None if args.queue else rpm.check_repo(REPO_ROOT, args.expected_head)
    todo = plan(json.loads(SETTINGS.read_text(encoding="utf-8")))
    if args.queue:
        print(f"queue written, {len(write_queue(todo))} rehearsals")
        return 0
    saved = read_outputs(todo)
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        for number, name, function, arguments, entry in todo:
            path = OUT / f"{number:03d}.json"
            if number in saved or path.exists():
                print(f"{number:03d}: already rehearsed, not repeated")
                continue
            t0, start = time.perf_counter(), rpm.utc_now()
            result = function(*arguments, mapper=ex.map)
            write_strict_json(path, {
                "limits": LIMITS, "name": name, "root_seed": rh.ROOT_SEED, "settings": entry, "result": result,
                "run": {"commit": commit, "started_utc": start, "finished_utc": rpm.utc_now(), "workers": args.workers,
                        "seconds": time.perf_counter() - t0, "versions": rpm.versions()}})
            print(f"{number:03d}: written in {time.perf_counter() - t0:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
