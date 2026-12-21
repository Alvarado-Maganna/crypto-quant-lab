"""Launcher of the Phase 7 power map (M1; decisions MP16-MP18 of ``experiments/phase-7-m1-decisions.md``).

Two modes:

- ``--time``: toy markets only (other parameters and another root seed than S0-S4, MP16). Prints only seconds per
  market (1 process and ``--workers`` processes), the estimated total for S0-S4 without skipping work (S0 with
  N = 65, 69 and 80) and the peak memory. No label, percentile or acceptance is printed.
- ``--run --expected-head <hash> --out <folder outside the repo>`` (MP17): checks a clean tree and the expected
  commit, and that the installed numpy and pandas are the versions pinned in ``requirements.txt``; runs S0-S4
  (S0 first) and prints only how many markets are done. Each market is saved as one part file as soon as it is
  graded; if the run stops, launching it again with the same ``--out`` continues with the missing markets (every
  market has its own seed, MP14, so the result is the same). A folder started at another commit, with another
  specification or with another Python, numpy or pandas is refused, and so is a part that is missing, extra, or
  does not match its file name. ``run.json`` logs the UTC time of every launch. At the end it writes
  ``results.json`` (summary of MP18 with the limits of MP19, versions, commit, UTC times) and ``markets.csv`` (one
  row per scenario, N and market) and prints only the path.

``--workers`` (default 4) processes. Windows: the work runs under ``if __name__ == "__main__"``.

Usage (repo root)::

    .venv\\Scripts\\python.exe scripts/run_power_map.py --time
    .venv\\Scripts\\python.exe scripts/run_power_map.py --run --expected-head <40-character hash> --out <folder>
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import platform
import re
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from src import power_map as pm  # noqa: E402

DEFAULT_WORKERS = 4
REQUIREMENTS = REPO_ROOT / "requirements.txt"
PINNED = ("numpy", "pandas")                              # MP17: must match requirements.txt
ENVIRONMENT = ("python", "numpy", "pandas")               # MP17: must not change during a run
START_MESSAGE = ("Power map run (MP17): keep the laptop plugged in, do not let it sleep, and do not touch the "
                 "repository until it ends. Prints only how many markets are done.")
TOY_ROOT = 4242                                          # MP16: another root seed
TOY_MARKET = pm.MarketSpec(bh_sharpe=0.4, vol=0.30)        # MP16: other parameters
TOY_TIME = pm.RunSpec(
    market=TOY_MARKET,
    scenarios=(pm.Scenario("T0", 90, 0.40, 0.6, "t5", (65, 69, 80), skip=False),   # the work of S0
               pm.Scenario("T1", 91, 0.40, 0.6, "t5", (69,), skip=False)),        # the work of S1-S4, no skipping
    n_markets=8, n_reps=1_000, root_seed=TOY_ROOT, reference=("T0", 69))
TIME_MARKETS_1, TIME_MARKETS_N = 2, 8                     # markets timed with 1 process and with --workers


class RunRefused(Exception):
    """The run cannot start, continue or finish (dirty tree, other commit, other environment, folder of another
    run, a part missing, extra or not matching its name)."""


# --- checks -----------------------------------------------------------------------------------------

def git(repo: Path, *args) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


def check_repo(repo: Path, expected_head: str) -> str:
    """MP17: a clean tree (nothing modified, staged or untracked) and HEAD equal to ``expected_head``."""
    if not re.fullmatch(r"[0-9a-f]{40}", expected_head or ""):
        raise RunRefused("--expected-head must be a full 40-character commit hash")
    if git(repo, "status", "--porcelain", "--untracked-files=all").strip():
        raise RunRefused("the working tree is not clean")
    head = git(repo, "rev-parse", "HEAD").strip()
    if head != expected_head:
        raise RunRefused(f"HEAD is {head}, not the expected {expected_head}")
    return head


def check_out_dir(out: Path, repo: Path = REPO_ROOT) -> Path:
    out = Path(out).expanduser().resolve()
    if out == repo.resolve() or repo.resolve() in out.parents:
        raise RunRefused(f"--out must be outside the repository: {out}")
    return out


# --- files ------------------------------------------------------------------------------------------

def _json_default(x):
    if isinstance(x, (np.bool_,)):
        return bool(x)
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.floating):
        return float(x)
    raise TypeError(f"not JSON serializable: {type(x)}")


def write_json(path: Path, obj) -> None:
    """Write through a temporary file and rename it, so that a cut never leaves half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=_json_default), encoding="utf-8")
    os.replace(tmp, path)


def part_path(out: Path, scenario: str, market: int) -> Path:
    return out / "parts" / scenario / f"{market:05d}.json"


def spec_dict(spec: pm.RunSpec) -> dict:
    return json.loads(json.dumps(dataclasses.asdict(spec), default=_json_default))


def versions() -> dict:
    return {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
            "platform": platform.platform()}


def environment(v: dict) -> dict:
    """The part of ``versions()`` that must not change during a run (MP17): Python, numpy and pandas."""
    return {k: v[k] for k in ENVIRONMENT}


def pinned_versions(path: Path | None = None) -> dict:
    """``{"numpy": ..., "pandas": ...}`` as pinned (``name==version``) in ``requirements.txt``."""
    text = Path(path or REQUIREMENTS).read_text(encoding="utf-8")
    out = {}
    for line in text.splitlines():
        m = re.match(r"\s*([A-Za-z0-9_.-]+)\s*==\s*([^\s#;]+)", line)
        if m and m.group(1).lower() in PINNED:
            out[m.group(1).lower()] = m.group(2)
    return out


def check_requirements(v: dict, path: Path | None = None) -> None:
    """MP17: the installed numpy and pandas are the versions pinned in ``requirements.txt``."""
    pins = pinned_versions(path)
    for name in PINNED:
        if pins.get(name) != v[name]:
            raise RunRefused(f"{name} {v[name]} is installed, requirements.txt pins {pins.get(name)}")


def utc_now() -> str:
    return pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ")


# --- the run (MP17) ---------------------------------------------------------------------------------

def run_map(out: Path, spec: pm.RunSpec, *, commit: str, workers: int = DEFAULT_WORKERS, progress=print,
            stop_after=None) -> Path | None:
    """Grade every (scenario, market) of ``spec`` that has no part file in ``out`` yet, then write the results.

    ``commit``: the commit of the code (checked by the caller). Before anything, the installed numpy and pandas
    must be the pins of ``requirements.txt``. The folder's ``run.json`` keeps the commit, the specification, the
    environment (Python, numpy, pandas) and the UTC time of every launch (``launches_utc``); a folder started with
    another commit, specification or environment raises ``RunRefused``. Scenarios in their order (the reference
    first), markets in order. ``progress`` receives only "markets done: k / total". ``stop_after`` (tests only):
    stop after that many new markets, as a cut would. An error in any market stops the run (MP11): nothing is
    written for it. Returns the path of ``results.json``, or None if stopped."""
    v = versions()
    check_requirements(v)
    env = environment(v)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = out / "run.json"
    want = {"commit": commit, "spec": spec_dict(spec), "environment": env}
    if manifest.exists():
        have = json.loads(manifest.read_text(encoding="utf-8"))
        if have.get("commit") != commit:
            raise RunRefused(f"{out} was started at commit {have.get('commit')}, not {commit}")
        if have.get("spec") != want["spec"]:
            raise RunRefused(f"{out} was started with another specification")
        if have.get("environment") != env:
            raise RunRefused(f"{out} was started with {have.get('environment')}, this is {env}")
        write_json(manifest, {**have, "launches_utc": [*have.get("launches_utc", []), utc_now()]})
    else:
        write_json(manifest, {**want, "platform": v["platform"], "launches_utc": [utc_now()]})
    all_tasks = [(sc.name, i) for sc in spec.scenarios for i in range(spec.n_markets)]
    todo = [t for t in all_tasks if not part_path(out, *t).exists()]
    total, done = len(all_tasks), len(all_tasks) - len(todo)
    every = max(1, total // 200)
    progress(f"markets done: {done} / {total}")
    new = 0

    def save(task, rows):
        nonlocal done, new
        write_json(part_path(out, *task), {"commit": commit, "environment": env, "scenario": task[0],
                                           "market": task[1], "rows": rows})
        done += 1
        new += 1
        if done % every == 0 or done == total:
            progress(f"markets done: {done} / {total}")

    if todo:
        if workers <= 1:
            for task in todo:
                save(task, pm.grade_task((spec, *task)))
                if stop_after is not None and new >= stop_after:
                    return None
        else:
            with ProcessPoolExecutor(max_workers=workers) as ex:
                futures = {ex.submit(pm.grade_task, (spec, *t)): t for t in todo}
                try:
                    for f in as_completed(futures):
                        save(futures[f], f.result())          # an exception here stops everything (MP11)
                        if stop_after is not None and new >= stop_after:
                            for g in futures:
                                g.cancel()
                            return None
                except BaseException:
                    for g in futures:
                        g.cancel()
                    raise
    return finish(out, spec, commit=commit)


def finish(out: Path, spec: pm.RunSpec, *, commit: str) -> Path:
    """Read every part, write ``markets.csv`` and ``results.json``; return the path.

    Refused (``RunRefused``) if this process's environment is not the one of ``run.json``, if a part file is
    missing or is not one of the specification (an extra scenario or market), or if a part was made at another
    commit or environment, or its scenario, market, rows or set of N do not match its file name and the
    specification."""
    manifest = json.loads((out / "run.json").read_text(encoding="utf-8"))
    v = versions()
    env = environment(v)
    if manifest.get("environment") != env:
        raise RunRefused(f"{out} was started with {manifest.get('environment')}, this is {env}")
    expected = {part_path(out, sc.name, i).resolve() for sc in spec.scenarios for i in range(spec.n_markets)}
    found = {p.resolve() for p in (out / "parts").rglob("*")} if (out / "parts").exists() else set()
    extra = sorted(str(p) for p in found - expected if not p.is_dir())
    if extra:
        raise RunRefused(f"part files that are not in the specification: {extra[:5]}")
    rows = []
    for sc in spec.scenarios:
        n_set = sorted(int(n) for n in sc.n_trials)
        for i in range(spec.n_markets):
            path = part_path(out, sc.name, i)
            if not path.exists():
                raise RunRefused(f"part {sc.name}/{i} is missing")
            part = json.loads(path.read_text(encoding="utf-8"))
            if part.get("commit") != commit:
                raise RunRefused(f"part {sc.name}/{i} was made at commit {part.get('commit')}, not {commit}")
            if part.get("environment") != env:
                raise RunRefused(f"part {sc.name}/{i} was made with {part.get('environment')}, this is {env}")
            prs = part.get("rows", [])
            if (part.get("scenario") != sc.name or part.get("market") != i
                    or any(r.get("scenario") != sc.name or r.get("market") != i for r in prs)
                    or sorted(int(r.get("n_trials", -1)) for r in prs) != n_set):
                raise RunRefused(f"part {path.name} in {sc.name} does not match its name or the specification")
            rows.extend(prs)
    df = pd.DataFrame(rows)
    df.to_csv(out / "markets.csv", index=False, lineterminator="\n")
    results = {"summary": pm.summarize(rows, spec), "commit": commit, "spec": spec_dict(spec),
               "versions": v, "environment": env, "launches_utc": manifest.get("launches_utc"),
               "finished_utc": utc_now(), "markets_csv": "markets.csv"}
    path = out / "results.json"
    write_json(path, results)
    return path


# --- timing (MP16) ----------------------------------------------------------------------------------

def time_map(workers: int = DEFAULT_WORKERS, out=print) -> dict:
    """Seconds per toy market with 1 process and with ``workers``, and the estimated total for the reference run
    (n_markets × (one S0 market + four S1-S4 markets), no skipping), divided by nothing else. Peak memory in MB of
    the processes, where it can be measured. Prints only seconds and MB."""
    spec = TOY_TIME
    t0name, t1name = spec.scenarios[0].name, spec.scenarios[1].name
    res = {}
    peaks = []
    for name in (t0name, t1name):                              # one process
        secs = []
        for i in range(TIME_MARKETS_1):
            _, s, peak = pm.grade_task_timed((spec, name, i))
            secs.append(s)
            peaks.append(peak)
        res[f"{name} 1 process"] = float(np.mean(secs))
    with ProcessPoolExecutor(max_workers=workers) as ex:       # several processes: wall time / markets
        list(ex.map(pm.peak_memory_mb, range(4 * workers)))    # start the processes first (not timed)
        for name in (t0name, t1name):
            t = time.perf_counter()
            for _, _, peak in ex.map(pm.grade_task_timed, [(spec, name, i) for i in range(TIME_MARKETS_N)]):
                peaks.append(peak)
            res[f"{name} {workers} processes"] = (time.perf_counter() - t) / TIME_MARKETS_N
    n_ref = pm.REFERENCE.n_markets
    total_1 = n_ref * (res[f"{t0name} 1 process"] + 4 * res[f"{t1name} 1 process"])
    total_w = n_ref * (res[f"{t0name} {workers} processes"] + 4 * res[f"{t1name} {workers} processes"])
    peak_main = pm.peak_memory_mb()
    out(f"Toy markets (MP16), {spec.n_reps:,} repetitions; S0 work = N 65 + 69 + 80, S1-S4 work = N 69 each.")
    out(f"1 process: {res[f'{t0name} 1 process']:.1f} s per market with the S0 work, "
        f"{res[f'{t1name} 1 process']:.1f} s with the work of one of S1-S4 ({TIME_MARKETS_1} markets each)")
    out(f"{workers} processes: {res[f'{t0name} {workers} processes']:.1f} s per market with the S0 work, "
        f"{res[f'{t1name} {workers} processes']:.1f} s with the work of one of S1-S4 "
        f"(wall time / {TIME_MARKETS_N} markets)")
    out(f"Estimated total for S0-S4 ({n_ref:,} markets each, no skipping): {total_1:,.0f} s with 1 process; "
        f"{total_w:,.0f} s with {workers} processes")
    known = [p for p in peaks + [peak_main] if p is not None]
    out(f"Peak memory: {max(known):.0f} MB per process (largest of the main process and the workers)"
        if known else "Peak memory: not measurable on this system")
    return {**res, "total_1": total_1, f"total_{workers}": total_w,
            "peak_mb": max(known) if known else None}


# --- main -------------------------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--time", action="store_true", help="time toy markets only (MP16)")
    mode.add_argument("--run", action="store_true", help="run the power map (MP17)")
    ap.add_argument("--expected-head", help="full commit hash that HEAD must be (--run)")
    ap.add_argument("--out", help="folder outside the repository for parts and results (--run)")
    ap.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    args = ap.parse_args(argv)
    if args.time:
        time_map(args.workers)
        return 0
    if not args.expected_head or not args.out:
        ap.error("--run needs --expected-head and --out")
    commit = check_repo(REPO_ROOT, args.expected_head)
    out = check_out_dir(Path(args.out))
    print(START_MESSAGE)
    path = run_map(out, pm.REFERENCE, commit=commit, workers=args.workers)
    print(f"written: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
