"""Time the search report on synthetic prices (phase 5 plan, D7 code A: "measure run time with
synthetic N = 4 and N = 34").

Synthetic data only: GBM candles with a declared seed, 3,028 days from 2017-08-17 (last day
2025-11-30). Nothing is read from data/. Writes a text file with the results and the hardware.

Measured (labels as protocol 9.b):
1. one backtest: median of 200 calls to ``backtest.run_positions`` on the out-of-sample window (MEASURED);
2. ``report.random_sharpes`` with N = 4 and N = 34 strategies, each with n_reps = 50 and 100 (MEASURED);
3. ``report.build_search_report`` end to end: 4 fixed SMA variants (10, 20, 40, 80),
   ``n_trials_after=34``, ``counter_is_floor=True``, seeds [1, 2, 3, 4, 5], n_reps = 50 and 100 (MEASURED).
For 2 and 3 a line ``time = a + b * n_reps`` through the two points is extrapolated to n_reps = 1,000
(DERIVED, two-point line).

Usage: python scripts/time_search_report.py --out <path outside the repo>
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

from src import backtest, report, search  # noqa: E402
from src.long_flat import sma_signal  # noqa: E402

SEED = 20261210                        # declared seed of the synthetic prices
N_DAYS = 3_028                         # 2017-08-17 -> 2025-11-30
FIRST_DAY = "2017-08-17"
TRAIN_START = "2018-01-01"
TEST_PERIODS = [(f"{y}-01-01", f"{y + 1}-01-01") for y in range(2020, 2025)] + [("2025-01-01", "2025-12-01")]
WINDOWS = (10, 20, 40, 80)
SEEDS = [1, 2, 3, 4, 5]
N_TRIALS_AFTER = 34
N_BACKTEST_CALLS = 200
REPS = (50, 100)
TARGET_REPS = 1_000


def synthetic_bars(seed=SEED, n=N_DAYS, sigma=0.035):
    rng = np.random.default_rng(seed)
    idx = pd.date_range(FIRST_DAY, periods=n, freq="D", tz="UTC")
    close = 100 * np.exp(np.cumsum(rng.normal(0.0005, sigma, n)))
    open_ = np.r_[100.0, close[:-1]]
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close) * 1.01,
                         "low": np.minimum(open_, close) * 0.99, "close": close}, index=idx)


def sma_rule(window):
    def rule(bars):
        return sma_signal(bars["close"], window=window)
    rule.__name__ = f"sma{window}"
    return rule


def timed(fn):
    t0 = time.perf_counter()
    out = fn()
    return time.perf_counter() - t0, out


def line(points):
    """``(a, b)`` of ``time = a + b * n_reps`` through two points ``{n_reps: seconds}``."""
    (x1, y1), (x2, y2) = sorted(points.items())
    b = (y2 - y1) / (x2 - x1)
    return y1 - b * x1, b


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True, help="text file to write (keep it outside the repo)")
    args = ap.parse_args()

    bars = synthetic_bars()
    assert bars.index[-1] == backtest.DEV_END
    folds, end = search.check_folds(TEST_PERIODS)
    start = folds[0][0]
    lines = []

    def say(s=""):
        print(s, flush=True)
        lines.append(s)

    say(f"Run time of a search report — {pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC")
    say(f"Hardware: CPU {platform.processor() or platform.machine()}; logical cores {os.cpu_count()}; "
        f"{platform.platform()}")
    say(f"Python {platform.python_version()}; numpy {np.__version__}; pandas {pd.__version__}")
    say(f"Synthetic GBM bars: seed {SEED}, {len(bars):,} days {bars.index[0]:%Y-%m-%d} -> {bars.index[-1]:%Y-%m-%d}; "
        f"train_start {TRAIN_START}; out-of-sample {start:%Y-%m-%d} -> {end:%Y-%m-%d} "
        f"({len(folds)} annual folds); variants SMA {', '.join(map(str, WINDOWS))}")
    say()

    # 1. one backtest
    target = {"spot": sma_rule(20)(bars.loc[:end])}
    times = []
    for _ in range(N_BACKTEST_CALLS):
        t, res = timed(lambda: backtest.run_positions(bars, target, start, end))
        times.append(t)
    say(f"1. backtest.run_positions on the out-of-sample window ({res.meta['n_days']:,} days): median of "
        f"{N_BACKTEST_CALLS} calls = {1000 * np.median(times):.2f} ms (MEASURED)")
    expo = res.daily["executed_position"]

    # 2. random_sharpes
    say("2. report.random_sharpes (exposure of SMA(20), costs x 1):")
    for n_strat in (4, N_TRIALS_AFTER):
        pts = {}
        for reps in REPS:
            t, _ = timed(lambda: report.random_sharpes(bars, expo, start, end, n_strategies=n_strat,
                                                       n_reps=reps, seed=1))
            pts[reps] = t
            say(f"   N = {n_strat}, n_reps = {reps}: {t:.1f} s (MEASURED)")
        a, b = line(pts)
        say(f"   N = {n_strat}, n_reps = {TARGET_REPS:,}: {a + b * TARGET_REPS:.1f} s "
            f"(DERIVED: two-point line, a = {a:.2f} s, b = {b:.4f} s per rep)")

    # 3. build_search_report end to end
    variants = [search.Variant(f"SMA({w})", rule=sma_rule(w)) for w in WINDOWS]
    say(f"3. report.build_search_report, {len(variants)} variants, n_trials_after = {N_TRIALS_AFTER}, "
        f"counter_is_floor = True, seeds {SEEDS}:")
    pts = {}
    for reps in REPS:
        t, rep = timed(lambda: report.build_search_report(
            bars, variants, TEST_PERIODS, train_start=TRAIN_START, seeds=SEEDS, n_trials_after=N_TRIALS_AFTER,
            counter_is_floor=True, n_reps=reps, name="timing (synthetic)"))
        pts[reps] = t
        say(f"   n_reps = {reps}: {t:.1f} s (MEASURED)")
    a, b = line(pts)
    say(f"   n_reps = {TARGET_REPS:,}: {a + b * TARGET_REPS:.1f} s = {(a + b * TARGET_REPS) / 60:.1f} min "
        f"(DERIVED: two-point line, a = {a:.2f} s, b = {b:.4f} s per rep)")
    say(f"   (chosen variants per fold, last run: {[variants[c].name for c in rep.search['main']['run'].chosen]})")

    Path(args.out).expanduser().write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"written: {args.out}")


if __name__ == "__main__":
    main()
