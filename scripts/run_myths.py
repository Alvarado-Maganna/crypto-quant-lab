"""Launcher of the Phase 7 myth kitchen (M2; decisions MK1, MK12-MK14 of ``experiments/phase-7-m2-decisions.md``).

Two modes:

- ``--time``: toy markets only (root seed 4242, not the run's seed). Times one block of markets with one process
  and one block per process with ``--workers`` processes, and prints only seconds, the estimated total and the peak
  memory. No result of any account is printed.
- ``--run --commit <hash> --out <folder outside the repo>`` (MK13): checks a clean tree at that commit and that the
  installed numpy and pandas are the versions pinned in ``requirements.txt``; runs 2,000 markets of each kind in
  blocks of 100 (``myths.run_block``). Each block is saved as soon as it is done (written to a temporary file and
  then renamed); launching again with the same ``--out`` continues with the missing blocks (every market has its own
  seed, MK1, so the result is the same). A folder started at another commit, with another specification or with
  another Python, numpy or pandas is refused, and so is a block that is missing, extra, or does not match its name.
  At the end: the checks of MK12, ``summarize``, ``apply_filter``, ``per_market.npz`` (stays outside the repo) and
  ``results.json`` (MK14). It prints only the progress by blocks, ``checks: PASS`` or ``checks: FAIL``, and the path.

``--workers`` (default 4) processes. Windows: the work runs under ``if __name__ == "__main__"``.

Usage (repo root)::

    .venv\\Scripts\\python.exe scripts/run_myths.py --time
    .venv\\Scripts\\python.exe scripts/run_myths.py --run --commit <40-character hash> --out <folder>
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (REPO_ROOT, REPO_ROOT / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import numpy as np  # noqa: E402

import run_power_map as rpm  # noqa: E402  (the pieces that serve as they are)
from src import myths as M  # noqa: E402
from src.power_map import peak_memory_mb  # noqa: E402

RunRefused = rpm.RunRefused
check_repo, check_out_dir, write_json = rpm.check_repo, rpm.check_out_dir, rpm.write_json
versions, environment, check_requirements, utc_now = rpm.versions, rpm.environment, rpm.check_requirements, rpm.utc_now

DEFAULT_WORKERS = 4
TOY_ROOT = 4242
START_MESSAGE = ("Myth kitchen run (MK13): keep the laptop plugged in, do not let it sleep, and do not touch the "
                 "repository until it ends. Prints only how many blocks are done.")
IDENTITY_MARKETS = 50                                    # MK12 (a): the first 50 markets of each kind
IDENTITY_TOL = 1e-9
MEAN_Z = 4.0                                             # MK12 (b): within 4 standard errors of 0
METRICS = ("final", "sharpe", "mean_daily", "max_dd", "bust", "kill", "liquidated", "round_trips", "resizes",
           "annual_cost", "gross_exposure")
LIMITS = ("One set of parameters per myth; constant volatility; no funding, borrowing cost, spread or basis; orders "
          "checked every 4 hours; memories chosen by us. It describes invented markets, not BTC. Synthetic data "
          "only: 0 trials, no verdict, no phase label. No myth enters this season's sealed list. No result "
          "authorizes real money.")


def reference_spec() -> dict:
    """MK1: 2,000 markets of each kind, blocks of 100, 12,960 steps, root seed 20261222."""
    return {"root": M.ROOT_SEED, "n_markets": 2_000, "block": 100, "n_steps": M.N_STEPS, "kinds": list(M.MARKETS),
            "accounts": list(M.ACCOUNTS), "cost_scales": list(M.COST_SCALES)}


def n_blocks(spec) -> int:
    return math.ceil(spec["n_markets"] / spec["block"])


def block_path(out: Path, kind: str, b: int) -> Path:
    return Path(out) / "blocks" / kind / f"{b:03d}.npz"


# --- one block (runs in a worker) --------------------------------------------------------------------

PAIRS = [(f"long_short_{h:.2f}", f"long_short_{h:.2f}_twin") for h in M.H] + [("rescue", "rescue_twin")]


def identity_check(kind, indices, root, n_steps) -> float:
    """MK12 (a): largest relative difference, on every bar and before costs, between long + short and rescue and
    their twins, over ``indices``."""
    price, coins, _ = M.draw_prices(kind, indices, root=root, n_steps=n_steps)
    worst = 0.0
    for a, b in PAIRS:
        pa = M.simulate(M.ACCOUNTS[a][0], price, coins, cost_scale=0.0, record=True, **M.ACCOUNTS[a][1])["path"]
        pb = M.simulate(M.ACCOUNTS[b][0], price, coins, cost_scale=0.0, record=True, **M.ACCOUNTS[b][1])["path"]
        worst = max(worst, float(np.max(np.abs(pa - pb) / np.abs(pb))))
    return worst


def block_task(task) -> dict:
    """``(spec, kind, block)`` → flat dict of arrays: ``"account|scale|metric"``, ``"floored"``, ``"identity"``."""
    spec, kind, b = task
    lo = b * spec["block"]
    indices = list(range(lo, min(lo + spec["block"], spec["n_markets"])))
    res = M.run_block(kind, indices, root=spec["root"], n_steps=spec["n_steps"])
    arrays = {f"{a}|{s:g}|{m}": np.asarray(res[(a, s)][m]) for a in M.ACCOUNTS for s in M.COST_SCALES
              for m in METRICS}
    arrays["floored"] = np.asarray(res["floored"])
    first = [i for i in indices if i < IDENTITY_MARKETS]
    arrays["identity"] = np.asarray(identity_check(kind, first, spec["root"], spec["n_steps"]) if first else np.nan)
    arrays["markets"] = np.asarray(indices)
    return arrays


def save_block(path: Path, arrays: dict, meta: dict) -> None:
    """Through a temporary file and a rename, so that a cut never leaves half a block."""
    path.parent.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    np.savez(buf, meta=np.asarray(json.dumps(meta, sort_keys=True)), **arrays)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(buf.getvalue())
    os.replace(tmp, path)


def load_block(path: Path) -> tuple[dict, dict]:
    with np.load(path, allow_pickle=False) as z:
        arrays = {k: z[k] for k in z.files if k != "meta"}
        meta = json.loads(str(z["meta"]))
    return meta, arrays


# --- the run (MK13) ----------------------------------------------------------------------------------

def run_myths(out: Path, spec: dict, *, commit: str, workers: int = DEFAULT_WORKERS, progress=print,
              stop_after=None) -> tuple[Path, bool] | None:
    """Run every (kind, block) of ``spec`` that has no file in ``out`` yet, then finish. ``progress`` receives only
    "blocks done: k / total". ``stop_after`` (tests only): stop after that many new blocks, as a cut would. Returns
    ``(path of results.json, checks passed)``, or None if stopped."""
    v = versions()
    check_requirements(v)
    env = environment(v)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = out / "run.json"
    want = {"commit": commit, "spec": spec, "environment": env}
    if manifest.exists():
        have = json.loads(manifest.read_text(encoding="utf-8"))
        if have.get("commit") != commit:
            raise RunRefused(f"{out} was started at commit {have.get('commit')}, not {commit}")
        if have.get("spec") != spec:
            raise RunRefused(f"{out} was started with another specification")
        if have.get("environment") != env:
            raise RunRefused(f"{out} was started with {have.get('environment')}, this is {env}")
        write_json(manifest, {**have, "launches_utc": [*have.get("launches_utc", []), utc_now()]})
    else:
        write_json(manifest, {**want, "platform": v["platform"], "launches_utc": [utc_now()]})
    all_tasks = [(k, b) for k in spec["kinds"] for b in range(n_blocks(spec))]
    todo = [t for t in all_tasks if not block_path(out, *t).exists()]
    total, done = len(all_tasks), len(all_tasks) - len(todo)
    progress(f"blocks done: {done} / {total}")
    new = 0

    def save(task, arrays):
        nonlocal done, new
        save_block(block_path(out, *task), arrays, {"commit": commit, "environment": env, "kind": task[0],
                                                    "block": task[1]})
        done += 1
        new += 1
        progress(f"blocks done: {done} / {total}")

    if todo:
        if workers <= 1:
            for task in todo:
                save(task, block_task((spec, *task)))
                if stop_after is not None and new >= stop_after:
                    return None
        else:
            with ProcessPoolExecutor(max_workers=workers) as ex:
                futures = {ex.submit(block_task, (spec, *t)): t for t in todo}
                try:
                    for f in as_completed(futures):
                        save(futures[f], f.result())          # an error in any block stops everything
                        if stop_after is not None and new >= stop_after:
                            for g in futures:
                                g.cancel()
                            return None
                except BaseException:
                    for g in futures:
                        g.cancel()
                    raise
    return finish(out, spec, commit=commit)


def gather(out: Path, spec: dict, *, commit: str, env: dict) -> tuple[dict, dict, dict]:
    """Read every block: ``(results[kind][(account, scale)][metric], floored[kind], identity[kind])``."""
    expected = {block_path(out, k, b).resolve() for k in spec["kinds"] for b in range(n_blocks(spec))}
    found = {p.resolve() for p in (out / "blocks").rglob("*") if p.is_file()} if (out / "blocks").exists() else set()
    extra = sorted(str(p) for p in found - expected)
    if extra:
        raise RunRefused(f"block files that are not in the specification: {extra[:5]}")
    results, floored, identity = {}, {}, {}
    for k in spec["kinds"]:
        parts, fl, ids = [], [], []
        for b in range(n_blocks(spec)):
            path = block_path(out, k, b)
            if not path.exists():
                raise RunRefused(f"block {k}/{b} is missing")
            meta, arrays = load_block(path)
            if meta.get("commit") != commit:
                raise RunRefused(f"block {k}/{b} was made at commit {meta.get('commit')}, not {commit}")
            if meta.get("environment") != env:
                raise RunRefused(f"block {k}/{b} was made with {meta.get('environment')}, this is {env}")
            lo = b * spec["block"]
            want = list(range(lo, min(lo + spec["block"], spec["n_markets"])))
            if meta.get("kind") != k or meta.get("block") != b or arrays["markets"].tolist() != want:
                raise RunRefused(f"block {path.name} in {k} does not match its name or the specification")
            parts.append(arrays)
            fl.append(arrays["floored"])
            ids.append(float(arrays["identity"]))
        results[k] = {(a, s): {m: np.concatenate([p[f"{a}|{s:g}|{m}"] for p in parts]) for m in METRICS}
                      for a in spec["accounts"] for s in spec["cost_scales"]}
        floored[k] = np.concatenate(fl)
        identity[k] = [x for x in ids if not math.isnan(x)]
    return results, floored, identity


def checks(results, identity) -> dict:
    """MK12: (a) identities before costs on the first 50 markets of each kind; (b) fair market, costs x0: the mean
    daily return of every 1x account within 4 standard errors of 0. A failure is a bug to find before reading any
    result."""
    worst = max(max(v) for v in identity.values() if v)
    a = {"max_rel_diff": worst, "tolerance": IDENTITY_TOL, "pass": bool(worst <= IDENTITY_TOL)}
    rows = {}
    for name, (cls, kw) in M.ACCOUNTS.items():
        if cls(1, 0.0, **kw).leveraged:
            continue
        ci = M.mean_ci(results["fair"][(name, 0.0)]["mean_daily"])
        rows[name] = {"mean": ci["mean"], "se": ci["se"], "pass": bool(abs(ci["mean"]) <= MEAN_Z * ci["se"])}
    b = {"accounts": rows, "z_limit": MEAN_Z, "pass": all(r["pass"] for r in rows.values())}
    return {"mk12a": a, "mk12b": b, "pass": a["pass"] and b["pass"]}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def finish(out: Path, spec: dict, *, commit: str) -> tuple[Path, bool]:
    """Read every block, run the checks, summarize, filter, and write ``per_market.npz`` and ``results.json``."""
    out = Path(out)
    manifest = json.loads((out / "run.json").read_text(encoding="utf-8"))
    v = versions()
    env = environment(v)
    if manifest.get("environment") != env:
        raise RunRefused(f"{out} was started with {manifest.get('environment')}, this is {env}")
    results, floored, identity = gather(out, spec, commit=commit, env=env)
    ck = checks(results, identity)
    summary = M.summarize(results)
    filt = M.apply_filter(summary)
    flat = {f"{k}|{a}|x{s:g}|{m}": v for k, res in results.items() for (a, s), ms in res.items()
            for m, v in ms.items()}
    flat.update({f"{k}|floored": v for k, v in floored.items()})
    npz = out / "per_market.npz"
    buf = io.BytesIO()
    np.savez(buf, **flat)
    tmp = npz.with_name(npz.name + ".tmp")
    tmp.write_bytes(buf.getvalue())
    os.replace(tmp, npz)
    res = {"summary": summary, "filter": filt, "checks": ck,
           "seed": {"root": spec["root"], "stream": "SeedSequence(root, spawn_key=(kind index, market)) split in "
                                                    "three: noise, memory, entry coins",
                    "kinds": spec["kinds"]},
           "floored": {k: {"steps": int(v.sum()), "markets": int((v > 0).sum())} for k, v in floored.items()},
           "limits": LIMITS,
           "per_market_npz": {"file": "per_market.npz", "sha256": sha256(npz), "kept": "outside the repository"},
           "commit": commit, "spec": spec, "versions": v, "environment": env,
           "launches_utc": manifest.get("launches_utc"), "finished_utc": utc_now()}
    path = out / "results.json"
    write_json(path, res)
    return path, ck["pass"]


# --- timing ------------------------------------------------------------------------------------------

def time_myths(workers: int = DEFAULT_WORKERS, out=print, spec=None) -> dict:
    """Seconds per block of toy markets (root 4242) with one process and with ``workers`` processes, the estimated
    total of the reference run, and the peak memory per process. Prints only seconds, minutes and MB."""
    ref = reference_spec()
    spec = dict(spec or ref, root=TOY_ROOT)
    t = time.perf_counter()
    block_task((spec, "rebound", 0))                         # one process; block 0 also runs MK12 (a)
    one = time.perf_counter() - t
    with ProcessPoolExecutor(max_workers=workers) as ex:
        list(ex.map(peak_memory_mb, range(2 * workers)))     # start the processes first (not timed)
        tasks = [(spec, M.MARKETS[i % 3], 1 + i // 3) for i in range(workers)]
        t = time.perf_counter()
        list(ex.map(block_task, tasks))
        wall = time.perf_counter() - t
        peaks = list(ex.map(peak_memory_mb, range(workers)))
    total_blocks = len(ref["kinds"]) * n_blocks(ref)
    total_w = math.ceil(total_blocks / workers) * wall
    known = [p for p in peaks + [peak_memory_mb()] if p is not None]
    out(f"Toy markets (root {TOY_ROOT}), blocks of {spec['block']} markets x {spec['n_steps']:,} steps.")
    out(f"1 process: {one:.0f} s per block")
    out(f"{workers} processes: {wall:.0f} s for {workers} blocks at the same time")
    out(f"Estimated total ({total_blocks} blocks): {total_blocks * one / 60:.0f} min with 1 process; "
        f"{total_w / 60:.0f} min with {workers} processes")
    out(f"Peak memory: {max(known):.0f} MB per process (largest of the main process and the workers)"
        if known else "Peak memory: not measurable on this system")
    return {"one": one, "wall": wall, "total_1": total_blocks * one, f"total_{workers}": total_w,
            "peak_mb": max(known) if known else None}


# --- main -------------------------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--time", action="store_true", help="time toy markets only")
    mode.add_argument("--run", action="store_true", help="run the myth kitchen (MK13)")
    ap.add_argument("--commit", help="full commit hash that HEAD must be (--run)")
    ap.add_argument("--out", help="folder outside the repository for blocks and results (--run)")
    ap.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    args = ap.parse_args(argv)
    if args.time:
        time_myths(args.workers)
        return 0
    if not args.commit or not args.out:
        ap.error("--run needs --commit and --out")
    commit = check_repo(REPO_ROOT, args.commit)
    out = check_out_dir(Path(args.out))
    print(START_MESSAGE)
    path, ok = run_myths(out, reference_spec(), commit=commit, workers=args.workers)
    print("checks: PASS" if ok else "checks: FAIL")
    print(f"written: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
