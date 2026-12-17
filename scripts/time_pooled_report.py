"""Time the three pooled reports of plan B on synthetic data (Phase 6, M5).

Synthetic data only: two GBM coins with a shared part and declared seeds, 3,028 days from 2017-08-17 (last day
2025-11-30), and synthetic 8-hour funding. Nothing is read from data/. The variants, windows, seeds and N are those
of the plan B cards (``experiments/pooling-decisions-f6.md`` section 2, with the largest N each card can have).

For each report it runs ``pooled.build_pooled_report`` at two small numbers of repetitions (MEASURED) and
extrapolates ``time = fixed + per_rep * n_reps`` to 1,000 (ESTIMATED, two-point line). F8.1 also times B1-B5
(``pooled.benchmark_oos``), which have no repetitions. Real data can take longer or shorter: the time of a backtest
grows with the number of trades.

Usage: python scripts/time_pooled_report.py --out <path outside the repo> [--reps 4 12]
"""

from __future__ import annotations

import argparse
import os
import platform
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from src import f81_ridge, pooled  # noqa: E402
from src.features import daily_funding_signal, join_non_candle  # noqa: E402
from src.phase5_signals import f43_signal, f62_signal  # noqa: E402
from src.search import Variant  # noqa: E402

SEED = 20261216                        # declared seed of the synthetic data
N_DAYS, FIRST_DAY = 3_028, "2017-08-17"
TARGET_REPS = 1_000


def folds(first):
    return [(f"{y}-01-01", f"{y + 1}-01-01") for y in range(first, 2025)] + [("2025-01-01", "2025-12-01")]


def synthetic_bars():
    """Two coins with correlated returns, each with its own ``funding_day`` column."""
    rng = np.random.default_rng(SEED)
    idx = pd.date_range(FIRST_DAY, periods=N_DAYS, freq="D", tz="UTC")
    common = rng.normal(0.0006, 0.028, N_DAYS)
    out = {}
    for coin, sigma in (("BTC", 0.015), ("ETH", 0.03)):
        close = 100 * np.exp(np.cumsum(common + rng.normal(0, sigma, N_DAYS)))
        open_ = np.r_[100.0, close[:-1]]
        bars = pd.DataFrame({"open": open_, "high": np.maximum(open_, close) * 1.01,
                             "low": np.minimum(open_, close) * 0.99, "close": close}, index=idx)
        prints = pd.date_range("2019-11-28", "2025-11-30 16:00", freq="8h", tz="UTC")
        rates = pd.Series(rng.normal(1e-4, 1e-4, len(prints)), index=prints)
        out[coin] = join_non_candle(bars, daily_funding_signal(rates)["funding_day"], "funding_day")
    return out


def cards():
    """name -> (variants, test periods, options), as in section 2 of the pooling decisions."""
    f62 = [Variant(f"f62_h{h}", rule=lambda b, h=h: f62_signal(b, hold=h)) for h in (10, 30)]
    f81 = [Variant(f"ridge_l{x:g}", make_rule=f81_ridge.make_ridge_rule(x)) for x in (0.001, 0.01, 0.1, 1, 10)]
    f43 = [Variant(f"donchian_{a}_{b}", rule=lambda x, a=a, b=b: f43_signal(x, n_entry=a, n_exit=b))
           for a, b in ((20, 10), (55, 20))]
    return {"34 F6.2": (f62, folds(2021), dict(train_start="2020-06-01", purge_days=21, n_trials_after=56)),
            "35 F8.1": (f81, folds(2020), dict(train_start="2018-04-01", purge_days=31, label_horizon_days=31,
                                               n_trials_after=66)),
            "36 F4.3": (f43, folds(2020), dict(train_start="2018-01-01", purge_days=21, n_trials_after=68))}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True, help="text file to write (keep it outside the repo)")
    ap.add_argument("--reps", type=int, nargs=2, default=(4, 12))
    args = ap.parse_args()
    lines = []

    def say(s):
        print(s, flush=True)
        lines.append(s)
    say(f"Run time of the pooled reports — {pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC; "
        f"{platform.processor() or platform.machine()}, {os.cpu_count()} logical cores; Python {platform.python_version()}, "
        f"numpy {np.__version__}, pandas {pd.__version__}; synthetic seed {SEED}")
    bars, total = synthetic_bars(), 0.0
    for i, (name, (variants, periods, kw)) in enumerate(cards().items(), start=34):
        seconds = {}
        for reps in args.reps:
            t0 = time.perf_counter()
            rep = pooled.build_pooled_report(bars, variants, periods, seeds=[i + 100 * k for k in range(5)],
                                             counter_is_floor=True, n_reps=reps, name=name, **kw)
            seconds[reps] = time.perf_counter() - t0
        (r1, s1), (r2, s2) = sorted(seconds.items())
        per_rep = (s2 - s1) / (r2 - r1)
        fixed = s1 - per_rep * r1
        bench = 0.0
        if name.startswith("35"):
            t0 = time.perf_counter()
            pooled.benchmark_oos(bars, [Variant(k, make_rule=f81_ridge.make_benchmark_rule(k))
                                        for k in f81_ridge.BENCHMARK_KINDS], periods, train_start=kw["train_start"],
                                 purge_days=kw["purge_days"], label_horizon_days=kw["label_horizon_days"])
            bench = time.perf_counter() - t0
        estimate = fixed + per_rep * TARGET_REPS + bench
        total += estimate
        say(f"{name}: {rep.window['n_days']:,} test days, {len(variants)} variants, N = {kw['n_trials_after']}; "
            f"{r1} reps {s1:.1f} s, {r2} reps {s2:.1f} s" + (f", B1-B5 {bench:.1f} s" if bench else "") + " (MEASURED); "
            f"fixed {fixed + bench:.1f} s + {per_rep:.3f} s per rep -> {TARGET_REPS:,} reps {estimate / 60:.0f} min (ESTIMATED)")
    say(f"the three reports at {TARGET_REPS:,} reps: {total / 3600:.1f} h (ESTIMATED)")
    Path(args.out).expanduser().write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
