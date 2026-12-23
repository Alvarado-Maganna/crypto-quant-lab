"""Single run of Phase 7, M4 (``experiments/phase-7-m4-decisions.md``, VT12). Invented prices only.

``--rehearse`` uses the toy seed 4242 and 20 markets, writes to a temporary folder and prints no result.
"""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import vol_target as vt  # noqa: E402

OUT = ROOT / "experiments" / "phase-7-m4-vol-target"
BLOCK = 250


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def write_json(path, data):
    path.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--rehearse", action="store_true")
    toy = ap.parse_args(argv).rehearse
    out, seed, n = OUT, vt.ROOT_SEED, vt.N_MARKETS
    if toy:
        out, seed, n = Path(tempfile.mkdtemp()) / "out", 4242, 20
    else:
        if out.exists():
            sys.exit(f"{out} exists: the run is done only once")
        if git("status", "--porcelain"):
            sys.exit("uncommitted changes: commit before the run")
    out.mkdir(parents=True)
    start, clock = datetime.now(timezone.utc), time.perf_counter()
    results, floored = {}, {}
    for kind in vt.MARKETS:
        blocks = [vt.run_block(kind, range(a, min(a + BLOCK, n)), root=seed) for a in range(0, n, BLOCK)]
        floored[kind] = int(sum(b.pop("floored").sum() for b in blocks))
        results[kind] = {k: {m: np.concatenate([b[k][m] for b in blocks]) for m in blocks[0][k]} for k in blocks[0]}
    summary = vt.summarize(results)
    write_json(out / "results.json", {"summary": summary, "reading": vt.reading(summary), "floored_returns": floored})
    np.savez_compressed(out / "per_market.npz", **{f"{k}|{a}|x{s:g}|{m}": v for k, r in results.items()
                                                   for (a, s), d in r.items() for m, v in d.items()})
    # market 0 of "storms_flat", fixed before the run (VT12): an illustration, not evidence
    ex = vt.run_block("storms_flat", [0], root=seed, record=True)
    cols = {"price": ex["price"][0], "buy_hold": ex["buy_hold", 1.0]["path"][0, 0], "main": ex["main", 1.0]["path"][0, 0],
            "main_size": ex["main", 1.0]["path"][1, 0], "twin": ex["main_twin", 1.0]["path"][0, 0]}
    rows = [",".join(["day", *cols])] + [f"{t}," + ",".join(f"{v[t]:.6f}" for v in cols.values())
                                         for t in range(vt.N_DAYS + 1)]
    (out / "example_market.csv").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    write_json(out / "run.json", {"commit": None if toy else git("rev-parse", "HEAD"), "seed": seed, "markets": n,
                                  "start_utc": start.isoformat(timespec="seconds"),
                                  "seconds": round(time.perf_counter() - clock, 1), "numpy": np.__version__,
                                  "python": platform.python_version()})
    print("rehearsal OK" if toy else "run saved", out)


if __name__ == "__main__":
    main()
