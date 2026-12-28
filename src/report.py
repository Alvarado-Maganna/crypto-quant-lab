"""Protocol report (Phase 4, M3): every number ``docs/evaluation-protocol.md`` asks of one
experiment, always with the same rows.

The module adds the rules that the protocol marks "no function yet" (drawdown in USDT, hit rate,
max of N random, random benchmark with non-binary positions, walk-forward optimism, DSR in USDT)
and puts everything into one report (``build_report``) with a Markdown view (``to_markdown``).

Definitions B1-B9 were drafts under protocol v1.0 and are rules of protocol v1.1; each docstring
says **Definition Bx (protocol v1.1, section ...)**. Definitions used here:

- B1 (3.2): hit rate per round trip, net, with the forced exit at the end counted as a round trip.
- B2 (6): the random-benchmark row of the metrics table is the median of each column, separately.
- B3 (6, provisional): non-binary random benchmark = shuffle 20-day blocks of the position.
- B4 (6): percentile = share of the sample strictly below; threshold value = ``np.quantile`` (numpy's
  default method).
- B5 (3.2, 9.e): drawdowns as positive magnitudes (USDT and %), with the running peak starting at the initial
  balance; the USDT drawdown is the same fall as the deepest % drawdown, from its peak.
- B6 (5.3.f): one fixed variant: effective N = 1; the cumulative counter is used unadjusted.
- B7 (4.3.a): walk-forward optimism = mean in-sample Sharpe of the chosen variants - joined out-of-sample
  Sharpe; not applicable without selection.
- B8 (4.3.b): minimum sample (N5) in calendar days: 2 years = 2 × 365 = 730 days; the test days are the
  calendar days the window covers, missing days included.
- B9 (3.1.g): Sharpe of simple daily returns including the days out of the market (notebooks 17-19).

Phase 5, code A: ``build_search_report`` grades a search over several variants (5.3.h) with a
walk-forward selection (``src/search.py``), V (a), the two-variance DSR (``dsr_two_variances``),
the effective N and the walk-forward optimism.

Phase 5, code B (``experiments/code-b-decisions-f5.md``): every block (costs × 1 and × 2) adds two
informative lines, the Sharpe without the best year (``sharpe_ex_best_year``, B11) and the kill switch
(``src/kill_switch.py``, B15, a sensitivity with no verdict, DSR or label). The verdict itself lives in
``src/verdict.py``, which this module does not import (B1, B2).

Phase 6, M2 (protocol v1.2 section 12; decisions C1-C20 of ``experiments/intraday-code-decisions-f6.md``):
``build_report`` and ``build_search_report`` take ``bar_size`` (``"1d"`` by default: nothing changes for 1d)
and, for ``"4h"`` / ``"1h"``, the audited native 1d bars ``daily_bars`` for benchmarks 1-2 (C7). Every
Sharpe, SE, CI, DSR, ``n_obs``, bootstrap, best year and in-sample selection reads the calendar-day rows of
the run (I3, ``backtest.daily_returns``); exposure, round trips and the spells of benchmarks 3-4 read the
per-bar table (``result.bars``; C8). Intraday reports add costs × 3 (C15, informative) and the fall inside
the day (C19, informative). ``PROTOCOL_VERSION`` is "2.1" for every new report (1.2 in Phase 6, C18; 1.3 in
Phase 7; 2.0 in Phase 8). A basket (protocol, section 13) does not use this module: see ``src/basket_grade.py``.

No real data: the functions take bars and rules; tests use synthetic prices only. Money in USDT,
times in UTC.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from statistics import NormalDist

import numpy as np
import pandas as pd

from src import backtest, intraday, kill_switch, search
from src.backtest import BacktestResult, daily_returns, run, run_positions
from src.long_flat import shuffle_spells, sma_signal
from src.metrics import (annualize_sharpe, bootstrap_ci, cagr, calmar, deflated_sharpe,
                         drawdown_series, effective_n_trials, expected_max_sharpe, moments, psr,
                         sharpe, sharpe_standard_error, sortino)
from src.metrics import _sharpe_se_from_moments

DAYS_PER_YEAR = 365                  # protocol 3.1.c (Sharpe) and 3.1.e (CAGR)
INITIAL_USDT = 1_000.0               # protocol 3.1.f and 9.a
SMA_BENCHMARK_WINDOW = 20            # protocol 6, benchmark 2 (N8)
BOOT_BLOCK, BOOT_N, BOOT_LEVEL = 20, 5_000, 0.95     # protocol 3.3.b, as written
Z95 = 1.96                           # protocol 3.3.b, 5.4.a
MIN_TEST_YEARS, MIN_ROUND_TRIPS = 2, 30              # protocol 4.3.b (N5)
MIN_TEST_DAYS = MIN_TEST_YEARS * DAYS_PER_YEAR     # 730 calendar days (3.1.e; B8, 4.3.b)
RANDOM_BLOCK = 20                    # protocol 6, benchmark 3, non-binary position

MEASURED, ASSUMED, DERIVED = "MEASURED", "ASSUMED", "DERIVED"     # protocol 9.b, verbatim
PROTOCOL_VERSION = "2.1"             # docs/evaluation-protocol.md version these rules implement (5.5; C18)
X3_LABEL = "informative (protocol I8, C15): never an input of the label"
FALL_LABEL = "informative (C19, not requested by the plan): never changes the label"
AGREEMENT_NOT_APPLICABLE = ("not applicable (the strategy runs on {bar_size} bars and the SMA(20) on 1d bars, "
                            "protocol I6)")

TABLE_COLUMNS = ("Final balance (USDT)", "CAGR (%)", "Max drawdown (%)", "Max drawdown (USDT)",
                 "Peak → recovery", "Sharpe ± SE", "Sortino", "Calmar", "Round trips",
                 "Costs (USDT)", "Hit rate (%)", "Exposure (%)")

NOT_APPLICABLE = {
    "walk-forward optimism (4.3.a)": "not applicable (no selection: fixed rule, N = 1)",
    "rolling walk-forward, 2 years (4.1.d)": "not applicable (fixed rule: nothing is re-chosen)",
    "V (a) of the DSR (5.3.e)": "not applicable (single variant)",
    "random benchmark with non-binary position (6)": "not applicable (binary position)",
    "funding (2.2)": "not applicable (spot: no funding)",
}

_NORMAL = NormalDist()


# --- 1. Drawdown ----------------------------------------------------------------------------

def drawdown_stats(equity: pd.Series, initial: float, *, initial_time=None) -> dict:
    """Deepest drawdown in % and in USDT, with peak, trough and recovery (protocol 3.2, 3.2.a, 9.e).

    Definition B5 (protocol v1.1, 3.2 and 9.e). Positive magnitudes; the running peak starts at
    ``initial`` (the initial balance is the first point, before the first row). ``max_dd_pct`` is
    the deepest fall as a fraction of its peak (0.20 = 20%); ``max_dd_usdt`` is **the same fall** in
    USDT, measured from that peak balance (3.2, 9.e), so both share ``*_peak_time`` and
    ``*_trough_time``. A peak time of None means the peak is the initial balance. Extra, not a table
    column: ``largest_usdt_fall`` (with its peak and trough times), the largest fall in USDT of any
    episode, which can differ from the deepest % fall. ``recovered``, ``peak_to_recovery_days`` and
    ``open_days_at_end`` describe the deepest episode in %: recovery = the first point back at or
    above the peak; if never, ``open_days_at_end`` counts the days from the peak to the last point
    (a lower bound, "not recovered, ≥ X days"). Days are calendar days between timestamps; the
    initial balance is placed one day before the first row (daily rows). Without any drawdown both
    depths are 0, ``recovered`` is True and the day counts are None. ``initial_time`` (keyword, default
    None = one day before the first row, unchanged for 1d): the time the initial balance is measured, used
    only for the day counts (``fall_inside_day`` passes the first bar open; R2 finding H6).
    """
    if not isinstance(equity, pd.Series) or len(equity) == 0:
        raise ValueError("equity must be a non-empty pd.Series")
    if not np.isfinite(initial) or initial <= 0:
        raise ValueError("initial must be a finite number > 0")
    times = [None, *equity.index]
    t0 = equity.index[0] - pd.Timedelta(days=1) if initial_time is None else pd.Timestamp(initial_time)
    clock = [t0, *equity.index]
    v = np.r_[float(initial), equity.to_numpy(dtype=float)]
    dd = np.asarray(drawdown_series(v), dtype=float)              # equity / running max - 1
    run_max = np.maximum.accumulate(v)
    dd_usdt = run_max - v

    def peak_of(trough):
        return int(np.flatnonzero(v[:trough + 1] == run_max[trough])[-1])

    out = {"max_dd_usdt": 0.0, "max_dd_usdt_peak_time": None, "max_dd_usdt_trough_time": None,
           "max_dd_pct": 0.0, "max_dd_pct_peak_time": None, "max_dd_pct_trough_time": None,
           "recovered": True, "peak_to_recovery_days": None, "open_days_at_end": None,
           "largest_usdt_fall": 0.0, "largest_usdt_fall_peak_time": None,
           "largest_usdt_fall_trough_time": None}
    if dd_usdt.max() > 0:
        tu = int(np.argmax(dd_usdt))
        out.update(largest_usdt_fall=float(dd_usdt[tu]), largest_usdt_fall_peak_time=times[peak_of(tu)],
                   largest_usdt_fall_trough_time=times[tu])
    if dd.min() < 0:
        tp = int(np.argmin(dd))
        p = peak_of(tp)
        out.update(max_dd_pct=float(-dd[tp]), max_dd_pct_peak_time=times[p],
                   max_dd_pct_trough_time=times[tp], max_dd_usdt=float(v[p] - v[tp]),
                   max_dd_usdt_peak_time=times[p], max_dd_usdt_trough_time=times[tp])
        back = np.flatnonzero(v[tp:] >= v[p])
        if back.size:
            r = tp + int(back[0])
            out.update(recovered=True, peak_to_recovery_days=int((clock[r] - clock[p]).days))
        else:
            out.update(recovered=False, open_days_at_end=int((clock[-1] - clock[p]).days))
    return out


def recovery_text(stats: dict) -> str:
    """The "Peak → recovery" cell of the table (protocol 3.2, 3.2.a)."""
    if stats["max_dd_pct"] == 0:
        return "no drawdown"
    if stats["recovered"]:
        return f"{stats['peak_to_recovery_days']} days"
    return f"not recovered, ≥ {stats['open_days_at_end']} days"


# --- 2. Round trips and hit rate --------------------------------------------------------------

def round_trips(result: BacktestResult) -> pd.DataFrame:
    """One row per round trip of a backtest: entry, exit and net account return (protocol 3.2).

    ``long_flat.round_trips`` needs the internal ``Run``, which ``BacktestResult`` does not keep, so
    the same quantities are rebuilt from ``trades`` and ``daily``: ``net_ret`` = equity right after
    the sell (net of its costs) / equity right before the buy - 1 (the same definition; a test checks
    equality). ``forced_exit`` is True for the sale of ``close_at_end`` at the end of the window,
    which counts as a round trip (4.3.b). Columns: entry_time, entry_price, exit_time, exit_price,
    gross_ret, net_ret, forced_exit.

    A pooled result (``pooled.PooledResult``, with ``sleeves``) gives the round trips of every sleeve one after the
    other, with a first column ``coin``; each ``net_ret`` is the return of that sleeve.
    """
    sleeves = getattr(result, "sleeves", None)
    if sleeves is not None:
        parts = [round_trips(s).assign(coin=c) for c, s in sleeves.items()]
        parts = [p for p in parts if len(p)] or parts[:1]
        out = pd.concat(parts, ignore_index=True)
        return out[["coin", *[c for c in out.columns if c != "coin"]]]
    d, t = result.bars, result.trades           # per-bar table (on 1d the same as daily)
    eq, idx = d["equity_usdt"].astype(float), d.index
    buys = t[t["side"] == "buy"].reset_index(drop=True)
    sells = t[t["side"] == "sell"].reset_index(drop=True)
    if len(sells) != len(buys):
        raise ValueError("every buy needs its sell (close_at_end should have closed the last one)")
    rows = []
    for b, s in zip(buys.itertuples(), sells.itertuples()):
        pos = idx.get_loc(b.time)
        before = result.meta["initial"] if pos == 0 else float(eq.iloc[pos - 1])
        forced = s.time not in idx
        after = float(eq.iloc[-1]) if forced else float(eq.loc[s.time])
        rows.append({"entry_time": b.time, "entry_price": float(b.price), "exit_time": s.time,
                     "exit_price": float(s.price), "gross_ret": float(s.price / b.price - 1),
                     "net_ret": after / before - 1, "forced_exit": bool(forced)})
    cols = ["entry_time", "entry_price", "exit_time", "exit_price", "gross_ret", "net_ret", "forced_exit"]
    return pd.DataFrame(rows, columns=cols)


def hit_rate(net_ret: pd.Series) -> float:
    """Share of round trips with a net return strictly above 0 (protocol 3.2, "Hit rate").

    Definition B1 (protocol v1.1, section 3.2): per round trip, net of costs, the forced exit at the
    end included. No round trip -> NaN (the report writes "not applicable (no round trips)").
    """
    x = np.asarray(net_ret, dtype=float)
    return float(np.mean(x > 0)) if x.size else float("nan")


# --- 3. Percentile and max of N random --------------------------------------------------------

def percentile_below(value, sample) -> float:
    """100 × the share of ``sample`` strictly below ``value`` (protocol 6, "Percentile").

    Definition B4 (protocol v1.1, section 6): strict ``<``, as notebook 18 computed it.
    """
    s = np.asarray(sample, dtype=float).ravel()
    if s.size == 0:
        raise ValueError("empty sample")
    return float(100 * np.mean(s < value))


def threshold_value(sample, percentile) -> float:
    """The value at ``percentile`` of ``sample``: ``np.quantile`` with numpy's default (linear)
    method (protocol 6, benchmark 4: "the Sharpe value at the threshold").

    Definition B4 (protocol v1.1, section 6).
    """
    return float(np.quantile(np.asarray(sample, dtype=float).ravel(), percentile / 100))


def _check_seed(seed):
    """A declared seed is an int (protocol 6): None or another type would make the run irreproducible."""
    if isinstance(seed, bool) or not isinstance(seed, (int, np.integer)):
        raise ValueError(f"seed must be an int, got {seed!r}")


def _target_from_exposure(bars, end, days, exposure):
    """Target position (decided at each close) that makes ``exposure`` the executed position on
    ``days``: the position of day d is decided at the close of the bar before d."""
    hist = bars.loc[:backtest._check_end(end)].index
    pos = hist.get_indexer(days)
    if (pos < 1).any():
        raise ValueError("every active day needs a previous bar")
    target = pd.Series(np.nan, index=hist)
    target.iloc[pos - 1] = np.asarray(exposure, dtype=float)
    return target


def random_exposures(exposure, *, n_strategies, n_reps, seed):
    """Yield ``(rep, j, path)``: random long/flat paths with the same spells as ``exposure``
    (``long_flat.shuffle_spells``), from one ``np.random.default_rng(seed)``, repetition by
    repetition and, inside each, strategy by strategy (protocol 6, benchmarks 3 and 4)."""
    _check_seed(seed)
    rng = np.random.default_rng(seed)
    x = np.asarray(exposure, dtype=float)
    for i in range(n_reps):
        for j in range(n_strategies):
            yield i, j, shuffle_spells(x, rng)


def _random_results(bars, exposure, start, end, *, n_strategies, n_reps, seed, cost_scale, bar_size="1d"):
    days = exposure.index                       # the bars of the run (C8: spells measured in existing bars)
    for i, j, path in random_exposures(exposure, n_strategies=n_strategies, n_reps=n_reps, seed=seed):
        target = _target_from_exposure(bars, end, days, path)
        yield i, j, run_positions(bars, {"spot": target}, start, end, initial=INITIAL_USDT,
                                  cost_scale=cost_scale, bar_size=bar_size)


def annual_sharpe(result: BacktestResult) -> float:
    """Net annual Sharpe of a backtest: simple daily returns of ``backtest.daily_returns``, rf = 0,
    ddof = 1, × √365, days out of the market included (protocol 3.1.a-d).

    Definition B9 (protocol v1.1, section 3.1.g) for the days out of the market (kept, as in
    notebooks 17-19).
    """
    return sharpe(daily_returns(result).to_numpy(), DAYS_PER_YEAR)


def log_sharpe(result: BacktestResult) -> float:
    """Annual Sharpe of the daily LOG returns ``ln(1 + r)`` of a backtest (sensitivity, protocol 3.1.a)."""
    return sharpe(np.log1p(daily_returns(result).to_numpy()), DAYS_PER_YEAR)


def sharpe_pairs(runs, *, n_strategies, n_reps):
    """Simple and log annual Sharpes of the random runs ``runs`` (an iterable of ``(rep, j, result)``), each of
    shape (n_reps, n_strategies)."""
    simple, log = np.empty((n_reps, n_strategies)), np.empty((n_reps, n_strategies))
    for i, j, res in runs:
        simple[i, j], log[i, j] = annual_sharpe(res), log_sharpe(res)
    return simple, log


def random_sharpes(bars, exposure, start, end, *, n_strategies, n_reps=1_000, seed, cost_scale=1.0,
                   bar_size="1d"):
    """Net annual Sharpe of random strategies with the same spells as ``exposure``, shape
    ``(n_reps, n_strategies)`` (protocol 6, benchmarks 3 and 4).

    ``exposure`` is the executed position of the strategy (a Series on its active days, e.g.
    ``result.daily["executed_position"]``). One ``rng = np.random.default_rng(seed)``; for each
    repetition, in order, ``n_strategies`` paths of ``long_flat.shuffle_spells(exposure, rng)``,
    each run with ``backtest.run_positions`` on the same window and costs (``cost_scale``).
    ``seed`` is required (declared, protocol 6). Benchmark 3 = ``n_strategies=1``.

    Intraday (C8): ``exposure`` is the per-bar executed position (``result.bars["executed_position"]``);
    the spells are shuffled in existing bars, each path runs in the engine on ``bar_size`` with the same
    costs, and its Sharpe is computed on its calendar-day rows (I3).
    """
    out = np.empty((n_reps, n_strategies))
    for i, j, res in _random_results(bars, exposure, start, end, n_strategies=n_strategies,
                                     n_reps=n_reps, seed=seed, cost_scale=cost_scale, bar_size=bar_size):
        out[i, j] = annual_sharpe(res)
    return out


def max_of_n(sharpes) -> np.ndarray:
    """Best Sharpe of each repetition (row): the "maximum of N random" (protocol 6, benchmark 4)."""
    a = np.asarray(sharpes, dtype=float)
    if a.ndim != 2:
        raise ValueError("sharpes must be 2-D: (n_reps, n_strategies)")
    return a.max(axis=1)


# --- 4. Random benchmark row ------------------------------------------------------------------

def random_benchmark_row(rows) -> pd.Series:
    """The random benchmark's row of the metrics table: the median of each column, separately, over
    the simulations (protocol 3.2 and 6, benchmark 3).

    Definition B2 (protocol v1.1, section 6): the medians of different columns can come from
    different simulations, so the row is not one simulated account. Labelled "median of n_reps".
    """
    df = rows if isinstance(rows, pd.DataFrame) else pd.DataFrame(np.asarray(rows, dtype=float))
    return df.astype(float).median(axis=0).rename(f"median of {len(df)}")


# --- 5. Non-binary position -------------------------------------------------------------------

def shuffle_blocks(position: pd.Series, rng, block: int = RANDOM_BLOCK) -> pd.Series:
    """Random benchmark for a non-binary position: shuffle consecutive blocks of ``block`` days
    (protocol 6, benchmark 3, "If the position is not binary").

    Definition B3 (protocol v1.1, section 6; provisional): non-overlapping blocks from the first day; the last,
    shorter block also enters the permutation; the order of the blocks is permuted with ``rng``;
    each block is kept intact. Same index as the input.
    """
    if int(block) != block or block < 1:
        raise ValueError("block must be a positive integer")
    v = position.to_numpy()
    pieces = [v[i:i + block] for i in range(0, len(v), block)]
    order = rng.permutation(len(pieces))
    out = np.concatenate([pieces[k] for k in order]) if pieces else v
    return pd.Series(out, index=position.index, name=position.name)


# --- 6. Walk-forward optimism -----------------------------------------------------------------

def walk_forward_optimism(in_sample_sharpes, oos_sharpe) -> float:
    """Mean in-sample Sharpe of the variant chosen in each fold - Sharpe of the joined
    out-of-sample test folds (protocol 4.3.a).

    Definition B7 (protocol v1.1, section 4.3.a). With no selection (one fixed rule) the report writes
    "not applicable (no selection: fixed rule, N = 1)".
    """
    s = np.asarray(in_sample_sharpes, dtype=float)
    if s.size == 0:
        raise ValueError("need at least one fold")
    return float(s.mean() - oos_sharpe)


# --- 7. DSR in USDT ---------------------------------------------------------------------------

def dsr_usdt_decomposition(mean_daily, sigma_daily, sharpe_se_daily, n_trials, sharpe_variance,
                           initial=INITIAL_USDT) -> dict:
    """Split the mean daily return × 365, uncompounded, in USDT on ``initial`` (protocol 5.4.a).

    Definition B6 (protocol v1.1, section 5.3.f) for the inputs of a single variant. Label: DERIVED.
    - total = mean_daily × 365 × initial;
    - explained (by the search) = SR0 × sigma_daily × 365 × initial, SR0 =
      ``metrics.expected_max_sharpe(n_trials, sharpe_variance)`` (daily);
    - rest = total - explained, ± se, se = sharpe_se_daily × sigma_daily × 365 × initial;
    - low95 / high95 = rest ∓ 1.96 × se.
    """
    sr0 = expected_max_sharpe(n_trials, sharpe_variance)
    k = DAYS_PER_YEAR * initial
    total = mean_daily * k
    explained = sr0 * sigma_daily * k
    rest = total - explained
    se = sharpe_se_daily * sigma_daily * k
    return {"sr0_daily": float(sr0), "total": float(total), "explained": float(explained),
            "rest": float(rest), "se": float(se), "low95": float(rest - Z95 * se),
            "high95": float(rest + Z95 * se), "label": DERIVED}


# --- 8. Margins and "mixed" -------------------------------------------------------------------

def sharpe_margin_se(sharpe_value, threshold, se_annual) -> dict:
    """Distance to a Sharpe threshold in annual SEs (protocol 8.3.a, point 2): ``(sharpe -
    threshold) / se_annual``; firm margin if |margin| ≥ 1. Gives the margin, not the verdict."""
    if not se_annual > 0:
        raise ValueError("se_annual must be > 0")
    m = (sharpe_value - threshold) / se_annual
    return {"margin_se": float(m), "firm_margin": bool(abs(m) >= 1)}


def probability_margin(value, threshold) -> float:
    """Distance between two probabilities (DSR, PSR) in SE units: |Φ⁻¹(value) - Φ⁻¹(threshold)|
    (protocol 8.3.a, point 2). A value of exactly 0 or 1 gives infinity."""
    for p in (value, threshold):
        if not 0 <= p <= 1:
            raise ValueError("probabilities must be in [0, 1]")
    if value in (0, 1):
        return float("inf")
    return float(abs(_NORMAL.inv_cdf(value) - _NORMAL.inv_cdf(threshold)))


def is_mixed(sharpe_s, sharpe_b, balance_s, balance_b) -> bool:
    """True if the Sharpe difference and the final-balance difference (strategy - benchmark) have
    opposite signs: the conclusion is then marked "mixed" (protocol 8.4.b). A zero difference has no
    sign and is not mixed."""
    return bool(np.sign(sharpe_s - sharpe_b) * np.sign(balance_s - balance_b) < 0)


# --- 9. Minimum sample (N5) -------------------------------------------------------------------

def min_sample_check(n_test_days, n_round_trips) -> dict:
    """Minimum out-of-sample sample for strategies (protocol 4.3.b, 8.2.b): ≥ 2 years of test days
    and ≥ 30 round trips, the forced exit included. If either fails, ``inconclusive_forced`` is True.
    Not applied to benchmarks.

    Definition B8 (protocol v1.1, section 4.3.b): 2 years = 2 × 365 = 730 calendar days (3.1.e);
    ``n_test_days`` counts calendar days, missing days included (see ``test_days``).
    """
    days_ok = n_test_days >= MIN_TEST_DAYS
    rt_ok = n_round_trips >= MIN_ROUND_TRIPS
    return {"n_test_days": int(n_test_days), "n_round_trips": int(n_round_trips),
            "days_ok": bool(days_ok), "round_trips_ok": bool(rt_ok),
            "inconclusive_forced": bool(not (days_ok and rt_ok))}


def test_days(result: BacktestResult) -> int:
    """Calendar days covered by the active window: from the open of the first day to the exit open
    of the last one, missing days included (definition B8, protocol v1.1). Equals (last day − first day) + 1
    when the last row spans one day."""
    return int((result.meta["end"] - result.meta["start"]).days)


# --- 10. Position agreement -------------------------------------------------------------------

def position_agreement(a: pd.Series, b: pd.Series) -> float:
    """% of days with the same position (catalog decision D2.e). The indexes must be equal."""
    if not a.index.equals(b.index):
        raise ValueError("the two positions must have the same index")
    if len(a) == 0:
        raise ValueError("empty positions")
    return float(100 * np.mean(a.to_numpy(dtype=float) == b.to_numpy(dtype=float)))


# --- 11. Report -------------------------------------------------------------------------------

def check_same_dates(results: dict) -> pd.DatetimeIndex:
    """Raise ``ValueError`` unless every equity curve has exactly the same dates (protocol 7.a)."""
    items = list(results.items())
    ref_name, ref = items[0]
    for name, res in items[1:]:
        if not res.daily.index.equals(ref.daily.index) or res.meta["end"] != ref.meta["end"]:
            raise ValueError(f"{name!r} and {ref_name!r} do not have the same dates (protocol 7.a)")
    return ref.daily.index


def metrics_row(result: BacktestResult) -> dict:
    """Numbers of one row of the required metrics table (protocol 3.2), before formatting.

    CAGR with years = calendar days / 365 (3.1.e); Sharpe and its SE annual (3.1.c, 3.3.a); Calmar =
    CAGR / max drawdown (%), both over the full window; exposure = % of the time with an executed
    position > 0, weighted by each row's duration (as ``long_flat.metrics["time in market (%)"]``;
    a row spanning a missing day weighs 2 days).
    """
    eq = result.daily["equity_usdt"].astype(float)
    initial = result.meta["initial"]
    r = daily_returns(result).to_numpy()
    dd = drawdown_stats(eq, initial)
    years = (result.meta["end"] - result.meta["start"]).days / DAYS_PER_YEAR
    g = cagr(np.r_[initial, eq.to_numpy()], years)
    rt = round_trips(result)
    return {
        "final_balance": float(eq.iloc[-1]),
        "cagr": float(g),
        "max_dd_pct": dd["max_dd_pct"],
        "max_dd_usdt": dd["max_dd_usdt"],
        "recovered": float(dd["recovered"]),
        "recovery_days": float(dd["peak_to_recovery_days"] if dd["recovered"] and dd["max_dd_pct"] > 0
                               else dd["open_days_at_end"] if not dd["recovered"] else 0),
        "sharpe": annual_sharpe(result),
        "sharpe_se": annualize_sharpe(sharpe_standard_error(r, "psr"), DAYS_PER_YEAR),
        "sortino": sortino(r, DAYS_PER_YEAR),
        "calmar": calmar(g, dd["max_dd_pct"]) if dd["max_dd_pct"] > 0 else float("nan"),
        "round_trips": float(len(rt)),
        "costs_usdt": float(result.daily["cost_usdt"].sum()),
        "hit_rate": hit_rate(rt["net_ret"]),
        "exposure": _exposure_pct(result),
        "_dd": dd,
    }


def _exposure_pct(result: BacktestResult) -> float:
    idx = result.bars.index                     # per-bar table (on 1d the same as daily)
    last = result.meta.get("last_mark_time", result.meta["end"])
    edges = idx.append(pd.DatetimeIndex([last]))
    dur = np.diff(edges.asi8).astype(float)
    inside = result.bars["executed_position"].to_numpy(dtype=float) > 0
    return float(100 * dur[inside].sum() / dur.sum())


def yearly_returns(result: BacktestResult) -> pd.Series:
    """Net return per calendar year (UTC) of the equity curve: last equity of the year / last equity
    of the year before (the initial balance for the first year) − 1. Informative only (catalog: "the
    gain comes from one episode / period")."""
    eq = result.daily["equity_usdt"].astype(float)
    last = eq.groupby(eq.index.year).last()
    prev = last.shift(1)
    prev.iloc[0] = result.meta["initial"]
    return (last / prev - 1).rename("net return")


EX_BEST_YEAR_NOT_APPLICABLE = "not applicable (fewer than 2 calendar years)"


def sharpe_ex_best_year(result: BacktestResult) -> dict:
    """Net annual Sharpe without the strategy's best calendar year (phase 5 plan D10; decision B11).

    Best year = the calendar year (UTC, by the year of the daily index) with the highest net return in
    ``yearly_returns``; partial years included; a tie goes to the earliest year. Its days are dropped
    from ``backtest.daily_returns`` and the annual Sharpe (rf = 0, ddof = 1, × √365) of the rest is
    computed; NaN if the rest has σ = 0. Fewer than 2 calendar years → ``ValueError`` (the report writes
    "not applicable (fewer than 2 calendar years)"). Informative: an input of ``verdict.phase_label``.
    Returns ``best_year``, ``best_year_return``, ``sharpe_ex_best_year``, ``n_days_ex`` and ``yearly``.
    """
    yearly = yearly_returns(result)
    if len(yearly) < 2:
        raise ValueError("Sharpe without the best year needs at least 2 calendar years")
    best = int(yearly.idxmax())                        # first occurrence: the earliest year on a tie
    r = daily_returns(result)
    rest = r[r.index.year != best].to_numpy(dtype=float)
    sr = (sharpe(rest, DAYS_PER_YEAR) if rest.size >= 2 and np.std(rest, ddof=1) > 0 else float("nan"))
    return {"best_year": best, "best_year_return": float(yearly.loc[best]), "sharpe_ex_best_year": float(sr),
            "n_days_ex": int(rest.size), "yearly": yearly}


def _fmt(x, nd=2):
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:,.{nd}f}"


def _table_row(m: dict, *, median_of=None) -> dict:
    if median_of is None:
        rec = recovery_text(m["_dd"])
    else:
        rec = f"{m['recovery_days']:.0f} days (median; open episodes counted to the end)"
    hit = ("not applicable (no round trips)" if np.isnan(m["hit_rate"]) else _fmt(100 * m["hit_rate"], 1))
    return {"Final balance (USDT)": _fmt(m["final_balance"]), "CAGR (%)": _fmt(100 * m["cagr"]),
            "Max drawdown (%)": _fmt(100 * m["max_dd_pct"]), "Max drawdown (USDT)": _fmt(m["max_dd_usdt"]),
            "Peak → recovery": rec, "Sharpe ± SE": f"{m['sharpe']:.3f} ± {m['sharpe_se']:.3f}",
            "Sortino": _fmt(m["sortino"], 3), "Calmar": _fmt(m["calmar"], 3),
            "Round trips": _fmt(m["round_trips"], 0 if median_of is None else 1),
            "Costs (USDT)": _fmt(m["costs_usdt"]), "Hit rate (%)": hit, "Exposure (%)": _fmt(m["exposure"], 1)}


def _boot_sharpe(x):
    """Annual Sharpe of one bootstrap resample; NaN if the resample has σ = 0 (e.g. only flat days),
    so the CI comes out NaN instead of the run stopping."""
    return sharpe(x, DAYS_PER_YEAR) if np.std(x) > 0 else float("nan")


def _bootstrap(r, seed):
    """(low, high, number of NaN resamples) of the block-bootstrap 95% CI of the annual Sharpe."""
    nan = [0]

    def stat(x):
        v = _boot_sharpe(x)
        nan[0] += int(np.isnan(v))
        return v
    _, lo, hi = bootstrap_ci(r, stat=stat, n_boot=BOOT_N, level=BOOT_LEVEL, block_len=BOOT_BLOCK, seed=seed)
    return lo, hi, nan[0] - int(np.isnan(_boot_sharpe(r)))      # the estimate on the data is not a resample


def sharpe_uncertainty(result: BacktestResult, seeds) -> dict:
    """Sharpe ± SE (analytic), the two 95% CIs and the PSR (protocol 3.3), all annual except the
    PSR; Sharpe and PSR of log returns as a sensitivity (3.1.a). Bootstrap exactly as 3.3.b:
    ``bootstrap_ci(returns, stat=<annual Sharpe>, n_boot=5_000, level=0.95, block_len=20, seed)``,
    once per declared seed (8.3.a); the first seed is the main one. A resample with σ = 0 gives NaN,
    so that seed's CI is NaN; the number of NaN resamples is reported. Label: DERIVED."""
    seeds = list(seeds)
    r = daily_returns(result).to_numpy()
    sr = sharpe(r, DAYS_PER_YEAR)
    se = annualize_sharpe(sharpe_standard_error(r, "psr"), DAYS_PER_YEAR)
    boot = {sd: _bootstrap(r, sd) for sd in seeds}
    lo, hi, _ = boot[seeds[0]]
    return {"sharpe": sr, "se": se, "ci_analytic": (sr - Z95 * se, sr + Z95 * se),
            "ci_bootstrap": (lo, hi), "ci_bootstrap_by_seed": boot,
            "bootstrap_lower_above_0": {sd: bool(b[0] > 0) for sd, b in boot.items()},
            "psr": psr(r, sr_star=0.0), "sharpe_log": sharpe(np.log1p(r), DAYS_PER_YEAR),
            "psr_log": psr(np.log1p(r), sr_star=0.0), "bootstrap_seed": seeds[0], "label": DERIVED}


def dsr_block(result: BacktestResult, *, n_trials_after, counter_is_floor, log=False) -> dict:
    """DSR of a single variant (protocol 5.3): daily Sharpe, n_obs = days, skewness and RAW kurtosis
    of ``metrics.moments``, N = the counter after this experiment, V (b) = (daily SE)². V (a) is not
    applicable with one variant; the effective N is 1 (definition B6, protocol v1.1, 5.3.f).
    With a floor counter the text is "DSR ≤ x" (5.3.g). ``log=True``: the same on daily log returns
    (sensitivity, 3.1.a). Label: DERIVED."""
    r = daily_returns(result).to_numpy()
    if log:
        r = np.log1p(r)
    m = moments(r)
    sr_d = sharpe(r)
    se_d = sharpe_standard_error(r, "psr")
    vb = se_d ** 2
    dsr = deflated_sharpe(sr_d, m["n"], m["skewness"], m["raw kurtosis"], n_trials_after, vb)
    sign = "≤" if counter_is_floor else "="
    return {"sharpe_daily": sr_d, "se_daily": se_d, "n_obs": m["n"], "skewness": m["skewness"],
            "raw_kurtosis": m["raw kurtosis"], "n_trials": n_trials_after, "V_b": vb,
            "sr0_daily": expected_max_sharpe(n_trials_after, vb), "dsr": dsr, "dsr_min": dsr,
            "V_a": NOT_APPLICABLE["V (a) of the DSR (5.3.e)"], "effective_n": 1.0,
            "counter_is_floor": counter_is_floor, "text": f"DSR {sign} {dsr:.3f}",
            "mean_daily": m["mean"], "sigma_daily": m["sigma"], "label": DERIVED}


def dsr_two_variances(sr_daily, n_obs, skew, raw_kurtosis, variant_sharpes_daily, n_trials,
                      counter_is_floor) -> dict:
    """DSR of a search with both variances (protocol 5.3.b, 5.3.e, 5.3.g). Everything DAILY.

    - V (a) = variance (ddof = 1) of the variants' daily Sharpe ratios (5.3.e (a));
    - V (b) = (daily SE of the chosen Sharpe)², SE from ``sr_daily``, ``n_obs``, ``skew`` and the RAW
      kurtosis (normal = 3, 5.3.c), as ``metrics.sharpe_standard_error(r, "psr")`` (5.3.e (b)). It calls
      ``metrics._sharpe_se_from_moments``, the formula behind ``sharpe_standard_error``, because this
      function takes the moments, not the series *[post-inspection]*;
    - SR0 = ``expected_max_sharpe(n_trials, V)`` and DSR = ``deflated_sharpe`` with each V (5.3.d);
    - ``dsr_min`` = the minimum of the two, with N = the counter after the experiment (5.3.g);
      ``text`` is "DSR ≤ x" when the counter is a floor, "DSR = x" otherwise (x = ``dsr_min``, 3 decimals).
    Label: DERIVED.
    """
    v = np.asarray(variant_sharpes_daily, dtype=float).ravel()
    if v.size < 2 or np.isnan(v).any():
        raise ValueError("V (a) needs the daily Sharpe of at least 2 variants, none undefined")
    va = float(np.var(v, ddof=1))
    vb = float(_sharpe_se_from_moments(sr_daily, n_obs, skew, raw_kurtosis) ** 2)
    sr0_a, sr0_b = expected_max_sharpe(n_trials, va), expected_max_sharpe(n_trials, vb)
    dsr_a = deflated_sharpe(sr_daily, n_obs, skew, raw_kurtosis, n_trials, va)
    dsr_b = deflated_sharpe(sr_daily, n_obs, skew, raw_kurtosis, n_trials, vb)
    dsr_min = min(dsr_a, dsr_b)
    sign = "≤" if counter_is_floor else "="
    return {"V_a": va, "V_b": vb, "sr0_a": float(sr0_a), "sr0_b": float(sr0_b), "dsr_a": float(dsr_a),
            "dsr_b": float(dsr_b), "dsr_min": float(dsr_min), "n_trials": n_trials,
            "counter_is_floor": counter_is_floor, "text": f"DSR {sign} {dsr_min:.3f}", "label": DERIVED}


FLAT_VARIANT_NOTE = "flat out of sample: Sharpe taken as 0 for V (a)"
EFFECTIVE_N_TOO_FEW = "not applicable (fewer than 2 non-flat variants)"


def search_dsr_block(result: BacktestResult, variant_returns: pd.DataFrame, *, n_trials_after,
                     counter_is_floor, log=False) -> dict:
    """``dsr_block`` for a search (protocol 5.3): the same keys, with V (a) from the variants' daily
    out-of-sample returns (one column per variant, same days as the strategy) and the DSR of
    ``dsr_two_variances``. As in ``dsr_block``, ``dsr`` is the DSR that decides: ``dsr = dsr_min``, the
    minimum of the two (5.3.g); ``dsr_a`` / ``dsr_b`` keep both, and ``sr0_daily`` is the SR0 of the
    variance that gives the minimum *[post-inspection]*. ``log=True``: both V recomputed on daily log
    returns (sensitivity, 3.1.a).

    A variant whose out-of-sample series has σ = 0 (flat: never exposed) has its daily Sharpe taken as
    0.0 for V (a) (no exposure, no return above zero) and is listed in ``flat_variants`` with the note
    "flat out of sample: Sharpe taken as 0 for V (a)". The effective N (``metrics.effective_n_trials``,
    5.3.f) uses the non-flat variants only (a constant column has no correlation); with fewer than 2 it
    is "not applicable (fewer than 2 non-flat variants)". It is informative only: the DSR uses the counter
    (5.3.g). A flat strategy (σ = 0) still raises: there is nothing to grade. Label: DERIVED."""
    out = dsr_block(result, n_trials_after=n_trials_after, counter_is_floor=counter_is_floor, log=log)
    vr = variant_returns.astype(float)
    if log:
        vr = np.log1p(vr)
    flat = [c for c in vr.columns if np.std(vr[c].to_numpy(), ddof=1) == 0]
    variant_sr = [0.0 if c in flat else sharpe(vr[c].to_numpy()) for c in vr.columns]
    two = dsr_two_variances(out["sharpe_daily"], out["n_obs"], out["skewness"], out["raw_kurtosis"],
                            variant_sr, n_trials_after, counter_is_floor)
    out.update(two)
    moving = [c for c in vr.columns if c not in flat]
    eff = effective_n_trials(returns=vr[moving]) if len(moving) >= 2 else EFFECTIVE_N_TOO_FEW
    out.update({"dsr": two["dsr_min"],
                "sr0_daily": two["sr0_a"] if two["dsr_a"] <= two["dsr_b"] else two["sr0_b"],
                "effective_n": eff, "flat_variants": flat,
                "variant_sharpes_daily": dict(zip(vr.columns, variant_sr))})
    return out


def _fmt_effective_n(x) -> str:
    return f"{x:.2f}" if isinstance(x, float) else str(x)


def _bh_rule(bars):
    return pd.Series(1.0, index=bars.index)


def _sma20_rule(bars):
    return sma_signal(bars["close"], window=SMA_BENCHMARK_WINDOW)


def _warmup(rule, bars, end):
    sig = rule(bars.loc[:end])
    first = sig.first_valid_index()
    if first is None:
        raise ValueError("the rule never gives a signal")
    return int(bars.loc[:end].index.get_loc(first)) + 1


@dataclass
class ProtocolReport:
    """Everything ``build_report`` computed; ``to_markdown`` writes it with fixed rows."""
    name: str
    run_time_utc: pd.Timestamp
    window: dict
    labels: dict
    base: dict                      # cost_scale 1
    x2: dict                        # cost_scale 2 (protocol 2.3.a)
    n5: dict
    position_agreement_sma20: float
    not_applicable: dict
    settings: dict
    notes: list = field(default_factory=list)
    search: dict | None = None      # build_search_report only (Phase 5, code A); None for one variant
    x3: dict | None = None          # costs × 3, intraday only (protocol I8, C15); None on 1d
    pooled: dict | None = None      # pooled.build_pooled_report only (two coins); None for one coin

    def to_markdown(self) -> str:
        """The whole report as one Markdown string, with the same fixed rows for every experiment."""
        return _to_markdown(self)


def _strategy_result(bars, rule, start, end, *, cost_scale, target, bar_size):
    if target is None:
        return run(bars, rule, start, end, initial=INITIAL_USDT, cost_scale=cost_scale, bar_size=bar_size)
    return run_positions(bars, {"spot": target}, start, end, initial=INITIAL_USDT, cost_scale=cost_scale,
                         bar_size=bar_size)


def fall_inside_day(result: BacktestResult) -> dict:
    """Largest fall of the equity measured at bar opens, in % and USDT (decision C19; intraday runs).

    The deepest % drawdown of the per-bar equity (``drawdown_stats`` with the running peak starting at the
    initial balance) and the same fall in USDT. The daily rows (I3) can hide a fall that recovers before
    00:00 UTC; this line shows it. Informative only: **not requested by the plan**, never changes the
    label.

    Times (R2 finding H6): each value is placed at the time it was measured. The equity of a bar row is valued
    at the next existing open (the last row at ``meta["last_mark_time"]``), and the initial balance at the
    first open, so ``peak_time`` / ``trough_time`` are those opens (a peak at the initial balance gives the
    first open, not None)."""
    bars = result.bars
    marked_at = bars.index[1:].append(pd.DatetimeIndex([result.meta["last_mark_time"]]))
    equity = pd.Series(bars["equity_usdt"].to_numpy(dtype=float), index=marked_at)
    first_open = bars.index[0]
    dd = drawdown_stats(equity, result.meta["initial"], initial_time=first_open)
    peak = dd["max_dd_pct_peak_time"]
    return {"pct": dd["max_dd_pct"], "usdt": dd["max_dd_usdt"],
            "peak_time": first_open if peak is None and dd["max_dd_pct"] > 0 else peak,
            "trough_time": dd["max_dd_pct_trough_time"], "label": FALL_LABEL}


@dataclass
class _SingleAccount:
    """One coin: how ``_evaluate`` runs the strategy, its benchmarks and the kill switch. ``target`` (a search): the
    strategy is that stitched target position, run with ``run_positions``. Intraday: benchmarks 1-2 run on
    ``daily_bars`` (1d, C7) and are compared on the same daily dates. ``pooled.PooledAccount`` has the same methods
    for two coins."""
    bars: pd.DataFrame
    rule: object
    start: pd.Timestamp
    end: pd.Timestamp
    target: pd.Series | None = None
    bar_size: str = "1d"
    daily_bars: pd.DataFrame | None = None

    @property
    def intra(self) -> bool:
        return self.bar_size != intraday.DAILY

    def results(self, cost_scale) -> dict:
        """The strategy, buy & hold and the fixed SMA(20) on the window, at ``cost_scale``."""
        bench = self.daily_bars if self.intra else self.bars
        kw = dict(initial=INITIAL_USDT, cost_scale=cost_scale)
        return {"strategy": _strategy_result(self.bars, self.rule, self.start, self.end, cost_scale=cost_scale,
                                             target=self.target, bar_size=self.bar_size),
                "buy & hold": run(bench, _bh_rule, self.start, self.end, **kw),
                "SMA(20) fixed": run(bench, _sma20_rule, self.start, self.end, **kw)}

    def agreement(self, strat, other) -> float:
        """% of days with the same position (6.a); NaN when the bar sizes differ (I6)."""
        if self.intra:
            return float("nan")
        return position_agreement(strat.daily["executed_position"], other.daily["executed_position"])

    def random_results(self, strat, *, n_strategies, n_reps, seed, cost_scale):
        """The random runs of benchmarks 3 and 4: ``(rep, j, result)`` (``_random_results``)."""
        return _random_results(self.bars, strat.bars["executed_position"], self.start, self.end,
                               n_strategies=n_strategies, n_reps=n_reps, seed=seed, cost_scale=cost_scale,
                               bar_size=self.bar_size)

    def kill_switch(self, cost_scale) -> dict:
        strat_target = self.rule(self.bars.loc[:self.end]) if self.target is None else self.target
        return kill_switch.kill_switch_curve(self.bars, strat_target, self.start, self.end, initial=INITIAL_USDT,
                                             cost_scale=cost_scale, bar_size=self.bar_size)

    def round_trips_n5(self, strat) -> int:
        """The round trips N5 reads (4.3.b): with one coin, all of them."""
        return len(round_trips(strat))


def _evaluate(account, *, cost_scale, seeds, n_reps, n_variants, n_trials_after, counter_is_floor, sharpe_threshold,
              dsr_threshold, percentile_threshold, variant_returns=None):
    """Every number of one cost level of ``account`` (``_SingleAccount`` or ``pooled.PooledAccount``).
    ``variant_returns`` (a search): the DSR uses both variances."""
    res = account.results(cost_scale)
    check_same_dates(res)
    strat = res["strategy"]
    same_as_sma = account.agreement(strat, res["SMA(20) fixed"]) == 100.0         # NaN (intraday) is False
    main = seeds[0]

    def sharpe_pair(n_strategies, seed):
        return sharpe_pairs(account.random_results(strat, n_strategies=n_strategies, n_reps=n_reps, seed=seed,
                                                   cost_scale=cost_scale),
                            n_strategies=n_strategies, n_reps=n_reps)

    rows = {k: metrics_row(v) for k, v in res.items()}
    # benchmark 3: random with the same exposure (main seed), one account per repetition
    rand_rows, b3, b3_log = [], np.empty((n_reps, 1)), np.empty((n_reps, 1))
    for i, _, r in account.random_results(strat, n_strategies=1, n_reps=n_reps, seed=main, cost_scale=cost_scale):
        check_same_dates({"strategy": strat, "random": r})
        m = metrics_row(r)
        b3[i, 0], b3_log[i, 0] = m["sharpe"], log_sharpe(r)
        rand_rows.append({k: v for k, v in m.items() if k != "_dd"})
    rand_med = random_benchmark_row(pd.DataFrame(rand_rows))

    table = {k: _table_row(m) for k, m in rows.items()}
    if same_as_sma:
        table["SMA(20) fixed"] = {c: "= strategy" for c in TABLE_COLUMNS}
    table[f"random, same exposure ({rand_med.name})"] = _table_row(rand_med.to_dict(), median_of=n_reps)
    table = pd.DataFrame(table).T[list(TABLE_COLUMNS)]
    table["label"] = [MEASURED] * (len(table) - 1) + [DERIVED]

    sr_s = rows["strategy"]["sharpe"]
    se_s = rows["strategy"]["sharpe_se"]
    random = {"benchmark 3": {"seed": main, "n_reps": n_reps, "percentile": percentile_below(sr_s, b3),
                              "threshold_sharpe": threshold_value(b3, percentile_threshold),
                              "median_sharpe": float(np.median(b3))}}
    sr_log = log_sharpe(strat)

    def cell(sample, sample_log):
        return {"percentile": percentile_below(sr_s, sample),
                "threshold_sharpe": threshold_value(sample, percentile_threshold),
                "percentile_log": percentile_below(sr_log, sample_log),
                "threshold_sharpe_log": threshold_value(sample_log, percentile_threshold)}

    random["benchmark 3"].update({k: v for k, v in cell(b3, b3_log).items() if k.endswith("_log")})
    by_seed = {}
    for sd in seeds:
        if n_variants == 1 and sd == main:
            sh, sh_log = b3, b3_log
        else:
            sh, sh_log = sharpe_pair(n_variants, sd)
        by_seed[sd] = cell(max_of_n(sh), max_of_n(sh_log))
    random["max of N, main (N = variants)"] = {"N": n_variants, "n_reps": n_reps, "by_seed": by_seed}
    if n_trials_after == n_variants == 1:
        sens, sens_log = b3, b3_log
    else:
        sens, sens_log = sharpe_pair(n_trials_after, main)
    random["max of N, sensitivity (N = counter after)"] = {
        "N": n_trials_after, "n_reps": n_reps, "seed": main, **cell(max_of_n(sens), max_of_n(sens_log))}
    random["label"] = DERIVED

    unc = {k: sharpe_uncertainty(v, seeds) for k, v in res.items()}
    if variant_returns is None:
        dsr = dsr_block(strat, n_trials_after=n_trials_after, counter_is_floor=counter_is_floor)
        dsr_log = dsr_block(strat, n_trials_after=n_trials_after, counter_is_floor=counter_is_floor, log=True)
    else:
        kw_dsr = dict(n_trials_after=n_trials_after, counter_is_floor=counter_is_floor)
        dsr = search_dsr_block(strat, variant_returns, **kw_dsr)
        dsr_log = search_dsr_block(strat, variant_returns, log=True, **kw_dsr)
    decomposition = {"V (b)": dsr_usdt_decomposition(dsr["mean_daily"], dsr["sigma_daily"], dsr["se_daily"],
                                                     n_trials_after, dsr["V_b"]),
                     "V (a)": NOT_APPLICABLE["V (a) of the DSR (5.3.e)"] if variant_returns is None else
                     dsr_usdt_decomposition(dsr["mean_daily"], dsr["sigma_daily"], dsr["se_daily"],
                                            n_trials_after, dsr["V_a"])}

    thr4 = by_seed[main]["threshold_sharpe"]
    margins = {"Sharpe vs max-of-N threshold (main N, main seed)": {
        "threshold": thr4, **sharpe_margin_se(sr_s, thr4, se_s)}}
    if sharpe_threshold is not None:
        margins["Sharpe vs card threshold"] = {"threshold": sharpe_threshold,
                                               **sharpe_margin_se(sr_s, sharpe_threshold, se_s)}
    margins["DSR vs threshold"] = {"threshold": dsr_threshold,
                                   "margin_se": probability_margin(dsr["dsr_min"], dsr_threshold)}
    margins["DSR vs threshold"]["firm_margin"] = bool(margins["DSR vs threshold"]["margin_se"] >= 1)
    # with a floor counter the DSR is an upper bound: at or above the threshold it cannot show a firm pass
    margins["DSR vs threshold"]["upper_bound_only"] = bool(counter_is_floor and dsr["dsr_min"] >= dsr_threshold)
    bh = rows["buy & hold"]
    mixed = {"benchmark": "buy & hold", "sharpe_diff": sr_s - bh["sharpe"],
             "balance_diff": rows["strategy"]["final_balance"] - bh["final_balance"],
             "mixed": is_mixed(sr_s, bh["sharpe"], rows["strategy"]["final_balance"], bh["final_balance"])}
    yearly = pd.DataFrame({"strategy": yearly_returns(strat), "buy & hold": yearly_returns(res["buy & hold"])})
    try:
        ex_best = sharpe_ex_best_year(strat)
    except ValueError:
        ex_best = EX_BEST_YEAR_NOT_APPLICABLE
    # kill switch (plan D9, B15): a sensitivity on the strategy's target position, same costs as the block
    kill = account.kill_switch(cost_scale)
    out = {"results": res, "rows": rows, "table": table, "random": random, "uncertainty": unc,
           "dsr": dsr, "dsr_log": dsr_log, "decomposition": decomposition, "margins": margins,
           "mixed": mixed, "yearly": yearly, "same_as_sma20": same_as_sma, "cost_scale": cost_scale,
           "ex_best_year": ex_best, "kill_switch": kill}
    if account.intra:
        out["fall_inside_day"] = fall_inside_day(strat)            # C19
    return out


def _check_bar_inputs(bars, bar_size, daily_bars):
    """Bars checked before any rule sees them (1.2.a), with ``daily_bars`` required for intraday (C7)."""
    backtest._check_bars(bars, bar_size)
    if bar_size == intraday.DAILY:
        if daily_bars is not None:
            raise ValueError("daily_bars is only for intraday bar sizes: on 1d the benchmarks use bars")
        return
    if daily_bars is None:
        raise ValueError(f"a {bar_size} report needs daily_bars: benchmarks 1-2 run on audited native 1d bars "
                         "(protocol I6, C7)")
    backtest._check_bars(daily_bars)


def _first_common_day(warm_bars, bars, bench_warm, bench, end):
    """First day after the longest warm-up of everything compared (7.a); warm-ups counted in the bars of
    each series (the strategy in its own bars, benchmarks 1-2 in ``bench``)."""
    hist, bhist = bars.loc[:end].index, bench.loc[:end].index
    return max(hist[warm_bars], *(bhist[w] for w in bench_warm))


def costs_x3(result_x3: BacktestResult) -> dict:
    """Costs × 3 (protocol I8, C15): annual Sharpe and final equity of the strategy only, informative; no
    random benchmarks; never an input of the label."""
    return {"sharpe": annual_sharpe(result_x3), "final_usdt": float(result_x3.daily["equity_usdt"].iloc[-1]),
            "cost_scale": 3.0, "label": X3_LABEL, "result": result_x3}


def _window(strat, bars, warm, longest):
    meta = strat.meta
    first_bar = strat.bars.index[0]
    w = {"start": meta["start"], "end": meta["end"], "n_days": meta["n_days"],
         "calendar days (B8)": test_days(strat),
         "warm-up (bars)": warm, "longest warm-up (bars)": longest,
         "gap_days": meta["gap_days"], "gap_rows": meta["gap_rows"],
         "signal at the close before the start": (bars.index[bars.index.get_loc(first_bar) - 1],
                                                  float(strat.bars["target_position"].iloc[0]))}
    if meta.get("bar_size", intraday.DAILY) != intraday.DAILY:
        w.update({k: meta[k] for k in ("bar_size", "n_bars", "missing_bars", "late_marks", "empty_days",
                                        "end_mark_early", "last_mark_time")})
    return w


def build_report(bars, rule, start, end=backtest.DEV_END, *, seeds, n_trials_after, counter_is_floor,
                 n_variants=1, sharpe_threshold=None, dsr_threshold=0.95, percentile_threshold=95,
                 n_reps=1_000, initial=INITIAL_USDT, name="strategy", now=None, bar_size="1d",
                 daily_bars=None, decision_points=None) -> ProtocolReport:
    """Run one experiment through ``docs/evaluation-protocol.md`` and collect every number it asks.

    ``rule(bars) -> signal`` at each close (the convention of ``backtest.run``). The strategy, buy &
    hold (2.1.d), the fixed SMA(20) (6, benchmark 2) and the random benchmarks (6, benchmarks 3 and 4)
    run on the same window (7.a, checked), first with the base costs and then with costs × 2 (2.3.a,
    every part of ``per_side_parts`` doubled; no funding on spot). ``seeds`` are declared (the first
    is the main one; ints only): the percentile against the max of N with N = ``n_variants`` and the
    bootstrap use every seed; the sensitivity with N = ``n_trials_after`` uses the main seed. At × 2
    only the main seed is used. The bars are validated (UTC, holdout, daily) before the rule is
    called. Thresholds come from the card (8.1); this function gives margins and flags,
    never the verdict. One fixed variant only: a search over several variants (V (a), effective N,
    walk-forward optimism; 5.3.h) goes through ``build_search_report``.

    Intraday (``bar_size`` "4h" / "1h", protocol v1.2 section 12): ``daily_bars`` (audited native 1d bars)
    are required for benchmarks 1-2 (C7); metrics on calendar-day rows (I3); benchmarks 3-4 shuffle the
    strategy's spells in its own bars (C8); costs × 3 (C15) and the fall inside the day (C19) are added as
    informative lines. ``decision_points`` (required on intraday bars; R2 finding H4): the rule's decision
    cadence, a function ``index -> booleans`` (e.g. ``intraday.cadence_decision_points``) or
    ``intraday.EVERY_BAR``; checked before the rule sees any data. The report then runs the causality check of
    I10 itself: ``backtest.assert_causal`` on the bars up to ``end``, on the dates of C10 for the window
    ``[start, end)`` taken as one fold (first, middle and last bar, one decision point of the cadence and one
    bar that does not open at 00:00 UTC). On 1d ``decision_points`` is refused and nothing changes.
    """
    if n_variants != 1:
        raise ValueError("n_variants != 1 is a search: use build_search_report (protocol 5.3.h)")
    if initial != INITIAL_USDT:
        raise ValueError("every amount is stated on 1,000 USDT (protocol 9.a): initial must be 1000")
    _check_bar_inputs(bars, bar_size, daily_bars)  # before the rule sees any data (protocol 1.2.a)
    if bar_size == intraday.DAILY and decision_points is not None:
        raise ValueError("decision_points is only for intraday bar sizes (1d reports are unchanged)")
    decision_points = intraday.check_decision_points(decision_points, bar_size, "build_report")   # I10, H4
    seeds = list(seeds)
    if not seeds:
        raise ValueError("declare at least one seed (protocol 6)")
    for sd in seeds:
        _check_seed(sd)
    if n_trials_after < n_variants:
        raise ValueError("the counter after this experiment cannot be below its own variants")
    end_ts = backtest._check_end(end)
    start_ts = backtest._check_start(start, end_ts)
    intra = bar_size != intraday.DAILY
    bench = daily_bars if intra else bars
    warm = {"strategy": _warmup(rule, bars, end_ts), "SMA(20) fixed": _warmup(_sma20_rule, bench, end_ts),
            "buy & hold": _warmup(_bh_rule, bench, end_ts)}
    if intra:
        longest = (f"strategy {warm['strategy']} {bar_size} bars; benchmarks 1-2 "
                   f"{max(warm['SMA(20) fixed'], warm['buy & hold'])} 1d bars")
        first_ok = _first_common_day(warm["strategy"], bars, (warm["SMA(20) fixed"], warm["buy & hold"]),
                                     bench, end_ts)
    else:
        longest = max(warm.values())
        first_ok = bars.loc[:end_ts].index[longest]
    if start_ts < first_ok:
        raise ValueError(f"start {start_ts:%Y-%m-%d} is inside the longest warm-up ({longest}{'' if intra else ' bars'}): "
                         f"the first common day is {first_ok:%Y-%m-%d} (protocol 7.a)")
    if intra:                          # I10 (C10): the window [start, end) as one fold; R2 finding H4
        hist = bars.loc[:end_ts]
        dates = search._fold_check_dates(hist.index, start_ts, end_ts, end_ts, bar_size=bar_size,
                                         decision_points=decision_points)
        backtest.assert_causal(rule, hist, dates, bar_size=bar_size, decision_points=decision_points)
    kw = dict(n_reps=n_reps, n_variants=n_variants, n_trials_after=n_trials_after,
              counter_is_floor=counter_is_floor, sharpe_threshold=sharpe_threshold,
              dsr_threshold=dsr_threshold, percentile_threshold=percentile_threshold)
    account = _SingleAccount(bars, rule, start_ts, end_ts, bar_size=bar_size, daily_bars=daily_bars)
    base = _evaluate(account, cost_scale=1.0, seeds=seeds, **kw)
    x2 = _evaluate(account, cost_scale=2.0, seeds=seeds[:1], **kw)
    strat = base["results"]["strategy"]
    window = _window(strat, bars, warm, longest)
    n5 = min_sample_check(test_days(strat), account.round_trips_n5(strat))
    agree = account.agreement(strat, base["results"]["SMA(20) fixed"])     # NaN on intraday: see not_applicable (I6)
    labels = {"backtest results (table, costs, balances)": MEASURED,
              "SE, CIs, PSR, DSR, USDT decomposition": DERIVED,
              "random benchmarks (simulated; 9.b has no separate label)": DERIVED,
              "fees (Binance VIP 0, costs.FEE_SOURCE)": ASSUMED,
              "additional slippage beyond the spread + impact model: 0": ASSUMED}
    notes = ["Fixed rule: the whole window counts as the out-of-sample test days for N5 (4.3.b), in "
             "calendar days (B8).",
             "Costs × 2 uses only the main seed for the random benchmarks.",
             "CAGR uses years = calendar days / 365 (3.1.e)."]
    not_applicable = dict(NOT_APPLICABLE)
    x3 = None
    if intra:
        notes += _intraday_notes(bar_size)
        not_applicable["position agreement with the SMA(20) (6.a)"] = AGREEMENT_NOT_APPLICABLE.format(bar_size=bar_size)
        x3 = costs_x3(_strategy_result(bars, rule, start_ts, end_ts, cost_scale=3.0, target=None, bar_size=bar_size))
    settings = {"protocol version": PROTOCOL_VERSION,
                "seeds": seeds, "main seed": seeds[0], "n_reps": n_reps, "n_variants": n_variants,
                "n_trials_after": n_trials_after, "counter_is_floor": counter_is_floor,
                "sharpe_threshold": sharpe_threshold, "dsr_threshold": dsr_threshold,
                "percentile_threshold": percentile_threshold, "initial (USDT)": initial,
                "bootstrap": f"block {BOOT_BLOCK}, {BOOT_N:,} resamples, level {BOOT_LEVEL}",
                "bar_size": bar_size}
    if intra:
        settings["benchmarks 1-2"] = "native 1d bars (daily_bars), compared on the same daily dates (I6, C7)"
        settings["decision points (I10)"] = (decision_points if isinstance(decision_points, str) else
                                             getattr(decision_points, "__name__", repr(decision_points)))
    return ProtocolReport(
        name=name, run_time_utc=(pd.Timestamp.now(tz="UTC") if now is None else pd.Timestamp(now)),
        window=window, labels=labels, base=base, x2=x2, n5=n5, position_agreement_sma20=agree,
        not_applicable=not_applicable, settings=settings, notes=notes, x3=x3)


def _intraday_notes(bar_size) -> list:
    return [f"{bar_size} bars: every metric, the DSR, the bootstrap, the benchmark comparison and the in-sample "
            "selection use one row per calendar day, valued at 00:00 UTC (protocol I3, C1); √365 and n_obs = days.",
            "Exposure, round trips and the spells of benchmarks 3-4 are measured on the bars (C8); benchmarks 1-2 "
            "run on native 1d bars (C7).",
            "End of the window (C2): the bar that opens at `end` gives only the last price; the bars after it on "
            "that day are not used."]


SEARCH_NOT_APPLICABLE_REMOVED = ("walk-forward optimism (4.3.a)", "rolling walk-forward, 2 years (4.1.d)",
                                 "V (a) of the DSR (5.3.e)")
EFFECTIVE_N_NOTE = "informative only; the DSR uses the counter (5.3.g)"


def _sharpe_or_nan(r) -> float:
    """Annual Sharpe of daily returns ``r`` (3.1.a-d); NaN when undefined (σ = 0 or < 2 days)."""
    try:
        return sharpe(np.asarray(r, dtype=float), DAYS_PER_YEAR)
    except ValueError:
        return float("nan")


def _fold_table(sr, variants, folds, result) -> pd.DataFrame:
    """One row per fold (protocol 4.3.a, B7): training window, chosen variant, its in-sample annual
    Sharpe and the annual Sharpe of the stitched strategy on that fold's days (informative)."""
    r = daily_returns(result)
    which = search.fold_of(r.index, folds)
    rows = []
    for k, (a, b) in enumerate(folds):
        c = sr.chosen[k]
        v = variants[c]
        rows.append({"fold": k + 1,
                     "test": f"{a:%Y-%m-%d} → {b - pd.Timedelta(days=1):%Y-%m-%d}",
                     "training window": f"{sr.train[k]['train_start']:%Y-%m-%d} → "
                                        f"{sr.train[k]['last_read'][v.name]:%Y-%m-%d}",
                     "chosen variant": v.name,
                     "Sharpe in sample (annual)": float(sr.in_sample_sharpes[k, c]),
                     "Sharpe OOS of the fold (annual, informative)": _sharpe_or_nan(r[which == k])})
    return pd.DataFrame(rows).set_index("fold")


@dataclass
class _SingleSearch:
    """One coin: what ``_search_report`` needs to know about the bars. ``pooled.PooledSearch`` has the same methods
    for two coins."""
    bars: pd.DataFrame
    bar_size: str = "1d"
    daily_bars: pd.DataFrame | None = None

    @property
    def intra(self) -> bool:
        return self.bar_size != intraday.DAILY

    def check_inputs(self) -> None:
        """Bars checked before any rule sees them (protocol 1.2.a)."""
        _check_bar_inputs(self.bars, self.bar_size, self.daily_bars)

    def check_cover(self, end) -> None:
        search.check_bars_cover(self.bars, end)

    def warmups(self, variants, end) -> tuple:
        """``(warm, longest, first_ok)``: the warm-up of each fixed rule and benchmark, the longest one and the first
        day after it (7.a)."""
        bars, bench = self.bars, self.daily_bars if self.intra else self.bars
        warm = {v.name: search.first_valid_position(v.rule, bars, end) for v in variants if not v.refit}
        warm.update({"SMA(20) fixed": _warmup(_sma20_rule, bench, end), "buy & hold": _warmup(_bh_rule, bench, end)})
        if self.intra:
            own = max([warm[v.name] for v in variants if not v.refit], default=0)
            longest = (f"variants {own} {self.bar_size} bars; benchmarks 1-2 "
                       f"{max(warm['SMA(20) fixed'], warm['buy & hold'])} 1d bars")
            return warm, longest, _first_common_day(own, bars, (warm["SMA(20) fixed"], warm["buy & hold"]), bench, end)
        longest = max(warm.values())
        return warm, longest, bars.loc[:end].index[longest]

    def run_search(self, variants, folds, end, **kw):
        return search.run_search(self.bars, variants, folds, end, bar_size=self.bar_size, **kw)

    def variant_results(self, variants, search_run, *, cost_scale) -> dict:
        return search.variant_oos_results(self.bars, variants, search_run, initial=INITIAL_USDT, cost_scale=cost_scale)

    def run_target(self, target, start, end, *, cost_scale) -> BacktestResult:
        return run_positions(self.bars, {"spot": target}, start, end, initial=INITIAL_USDT, cost_scale=cost_scale,
                             bar_size=self.bar_size)

    def account(self, target, start, end) -> _SingleAccount:
        return _SingleAccount(self.bars, None, start, end, target=target, bar_size=self.bar_size,
                              daily_bars=self.daily_bars)

    def window(self, strat, warm, longest) -> dict:
        return _window(strat, self.bars, warm, longest)


def build_search_report(bars, variants, test_periods, *, train_start, seeds, n_trials_after, counter_is_floor,
                        purge_days=21, label_horizon_days=None, rolling_years=2, sharpe_threshold=None,
                        dsr_threshold=0.95, percentile_threshold=95, n_reps=1_000, initial=INITIAL_USDT,
                        name="search", now=None, bar_size="1d", daily_bars=None,
                        label_horizon_bars=None) -> ProtocolReport:
    """Grade a search over several variants (protocol v1.1, 5.3.h; phase 5 plan D7, code A).

    ``variants``: an ordered list of ``search.Variant`` (at least 2; unique names). ``test_periods``:
    contiguous ``(start, end)`` pairs, end excluded, inside the development block (4.1.b-c); the
    out-of-sample window runs from the first start to ``min(last end - 1 day, DEV_END)``.

    - **Main walk-forward: expanding from ``train_start``** (4.1.a). In each fold the variant with the
      best in-sample annual Sharpe (costs × 1) is chosen; the chosen rules are stitched into one target
      position and run as one account (``src/search.py``), so switching between variants pays costs.
      Everything ``build_report`` computes (benchmarks 1-4, costs × 2, uncertainty, margins, N5) is
      computed on that account. The max of N random uses N = the variants (main, every seed) and N =
      ``n_trials_after`` (sensitivity, main seed) (6, benchmark 4).
    - **Rolling walk-forward of ``rolling_years`` years** (4.1.d): sensitivity, only its stitched
      out-of-sample Sharpe and its optimism, without random benchmarks.
    - **V (a), two-variance DSR** (5.3.e, 5.3.g): V (a) from each variant's out-of-sample series without
      selection (costs × 1 in the base block; in the costs × 2 block the same positions re-run at costs
      × 2, so V (a) is recomputed there, 2.3.a); ``dsr_two_variances``; "DSR ≤ x" with a floor counter;
      also on log returns and in USDT (5.4) with each V. The selection per fold always uses costs × 1.
    - **Effective N** (5.3.f): ``metrics.effective_n_trials`` of the variants' daily returns (of each cost
      block), informative only (the DSR uses the counter, 5.3.g).
    - **Optimism** (4.3.a, B7): ``walk_forward_optimism`` of the chosen in-sample Sharpes against the
      stitched out-of-sample Sharpe, with a per-fold table.
    - **Refit and purge** (4.2.b): a ``make_rule`` variant is refitted in each fold on bars dated in
      ``[lo_k, a_k - purge_days)`` only; ``purge_days >= 21`` and ``>= label_horizon_days``
      (required with a refitted variant).
    - **Embargo: not implemented** in the walk-forward. It always trains before it tests, so no training
      day comes after a test day; the embargo (4.2) belongs to the purged k-fold, which this does not use.

    ``train_start`` must be after the warm-up of every fixed rule and of the benchmarks (as ``start``
    in ``build_report``); each refitted ``rule_k`` is checked at its own training start. Gives margins
    and flags, never the verdict.

    Intraday (``bar_size`` "4h" / "1h"; protocol v1.2 section 12): as in ``build_report`` (``daily_bars``
    required for benchmarks 1-2, C7; daily rows for every metric and for the selection, I3; spells in bars,
    C8; costs × 3, C15; fall inside the day, C19). The label horizon may be given in bars
    (``label_horizon_bars``), converted to days for the purge with ``intraday.bars_to_days`` (I5, C9).
    """
    return _search_report(
        _SingleSearch(bars, bar_size, daily_bars), variants, test_periods, train_start=train_start, seeds=seeds,
        n_trials_after=n_trials_after, counter_is_floor=counter_is_floor, purge_days=purge_days,
        label_horizon_days=label_horizon_days, rolling_years=rolling_years, sharpe_threshold=sharpe_threshold,
        dsr_threshold=dsr_threshold, percentile_threshold=percentile_threshold, n_reps=n_reps, initial=initial,
        name=name, now=now, label_horizon_bars=label_horizon_bars)


def _search_report(engine, variants, test_periods, *, train_start, seeds, n_trials_after, counter_is_floor, purge_days,
                   label_horizon_days, rolling_years, sharpe_threshold, dsr_threshold, percentile_threshold, n_reps,
                   initial, name, now, label_horizon_bars=None) -> ProtocolReport:
    """The body of ``build_search_report`` for any ``engine`` (``_SingleSearch``: one coin; ``pooled.PooledSearch``:
    the sum of two sleeves), so that both grade with exactly the same code."""
    bar_size = engine.bar_size
    if initial != INITIAL_USDT:
        raise ValueError("every amount is stated on 1,000 USDT (protocol 9.a): initial must be 1000")
    engine.check_inputs()                           # before any rule sees any data (protocol 1.2.a)
    seeds = list(seeds)
    if not seeds:
        raise ValueError("declare at least one seed (protocol 6)")
    for sd in seeds:
        _check_seed(sd)
    label_horizon_days = search.label_horizon_in_days(label_horizon_days, label_horizon_bars, bar_size)
    variants = search.check_variants(variants, label_horizon_days)
    purge = search.check_purge(purge_days, label_horizon_days)
    folds, end_ts = search.check_folds(test_periods)
    engine.check_cover(end_ts)
    n_variants = len(variants)
    if n_trials_after < n_variants:
        raise ValueError("the counter after this experiment cannot be below its own variants")
    train_ts = backtest._date(train_start, "train_start")
    start_ts = folds[0][0]
    if train_ts >= start_ts:
        raise ValueError("train_start must be before the first test period")
    intra = engine.intra
    warm, longest, first_ok = engine.warmups(variants, end_ts)
    if train_ts < first_ok:
        raise ValueError(f"train_start {train_ts:%Y-%m-%d} is inside the longest warm-up ({longest}{'' if intra else ' bars'}): "
                         f"the first possible day is {first_ok:%Y-%m-%d} (protocol 7.a)")

    kw_s = dict(train_start=train_ts, purge_days=purge, label_horizon_days=label_horizon_days)
    main = engine.run_search(variants, folds, end_ts, mode="expanding", **kw_s)
    roll = engine.run_search(variants, folds, end_ts, mode="rolling", rolling_years=rolling_years, **kw_s)
    var_res = engine.variant_results(variants, main, cost_scale=1.0)
    variant_returns = pd.DataFrame({k: daily_returns(r) for k, r in var_res.items()})
    # costs × 2 (2.3.a): the same variant positions, only the costs change, so V (a) is recomputed
    var_res_x2 = engine.variant_results(variants, main, cost_scale=2.0)
    variant_returns_x2 = pd.DataFrame({k: daily_returns(r) for k, r in var_res_x2.items()})

    kw = dict(n_reps=n_reps, n_variants=n_variants, n_trials_after=n_trials_after,
              counter_is_floor=counter_is_floor, sharpe_threshold=sharpe_threshold,
              dsr_threshold=dsr_threshold, percentile_threshold=percentile_threshold)
    account = engine.account(main.target, start_ts, end_ts)
    base = _evaluate(account, cost_scale=1.0, seeds=seeds, variant_returns=variant_returns, **kw)
    x2 = _evaluate(account, cost_scale=2.0, seeds=seeds[:1], variant_returns=variant_returns_x2, **kw)
    strat = base["results"]["strategy"]
    check_same_dates({"strategy": strat, **var_res})
    check_same_dates({"strategy": strat, **var_res_x2})
    if (search.fold_of(strat.daily.index, folds) < 0).any():
        raise AssertionError("an out-of-sample row belongs to no fold")

    oos_main = annual_sharpe(strat)
    roll_res = engine.run_target(roll.target, start_ts, end_ts, cost_scale=1.0)
    oos_roll = _sharpe_or_nan(daily_returns(roll_res))
    is_main = [float(main.in_sample_sharpes[k, c]) for k, c in enumerate(main.chosen)]
    is_roll = [float(roll.in_sample_sharpes[k, c]) for k, c in enumerate(roll.chosen)]
    d = base["dsr"]
    variants_table = pd.DataFrame({
        "Sharpe OOS (annual)": {c: _sharpe_or_nan(variant_returns[c]) for c in variant_returns.columns},
        "Sharpe OOS (daily)": d["variant_sharpes_daily"]}).rename_axis("variant")
    search_out = {
        "variants": [v.name for v in variants], "refit": {v.name: v.refit for v in variants},
        "folds": folds, "purge_days": purge, "label_horizon_days": label_horizon_days,
        "rolling_years": rolling_years, "train_start": train_ts,
        "main": {"mode": "expanding", "fold_table": _fold_table(main, variants, folds, strat),
                 "in_sample_sharpes": is_main, "oos_sharpe": oos_main,
                 "optimism": walk_forward_optimism(is_main, oos_main), "run": main},
        "rolling": {"mode": f"rolling, {rolling_years} years", "fold_table": _fold_table(roll, variants, folds, roll_res),
                    "in_sample_sharpes": is_roll, "oos_sharpe": oos_roll,
                    "optimism": walk_forward_optimism(is_roll, oos_roll), "run": roll, "result": roll_res},
        "variants_table": variants_table, "variant_returns": variant_returns, "variant_results": var_res,
        "variant_returns_x2": variant_returns_x2, "variant_results_x2": var_res_x2,
        "dsr": {k: d[k] for k in ("V_a", "V_b", "sr0_a", "sr0_b", "dsr_a", "dsr_b", "dsr_min", "n_trials",
                                  "text")},
        "effective_n": d["effective_n"], "flat_variants": d["flat_variants"], "n_trials_after": n_trials_after,
        "effective_n_note": EFFECTIVE_N_NOTE, "label": DERIVED}

    window = engine.window(strat, warm, longest)
    n5 = min_sample_check(test_days(strat), account.round_trips_n5(strat))
    agree = account.agreement(strat, base["results"]["SMA(20) fixed"])     # NaN on intraday: see not_applicable (I6)
    labels = {"backtest results (table, costs, balances)": MEASURED,
              "SE, CIs, PSR, DSR, USDT decomposition, effective N, optimism": DERIVED,
              "random benchmarks (simulated; 9.b has no separate label)": DERIVED,
              "fees (Binance VIP 0, costs.FEE_SOURCE)": ASSUMED,
              "additional slippage beyond the spread + impact model: 0": ASSUMED}
    notes = ["Search: the out-of-sample days are the joined test folds of the expanding walk-forward; the "
             "strategy is one account on the stitched positions (4.3.a). N5 counts them in calendar days (B8).",
             "Selection uses costs × 1; costs × 2 runs the same stitched positions (2.3.a).",
             "V (a) comes from the variants' out-of-sample series without selection at the costs of each block "
             "(× 1 and × 2, same positions) (5.3.e, 2.3.a).",
             "Embargo: not applied in the walk-forward (training always precedes testing); purge "
             f"{purge} days for refitted variants (4.2.b).",
             "Costs × 2 uses only the main seed for the random benchmarks.",
             "CAGR uses years = calendar days / 365 (3.1.e)."]
    not_applicable = {k: v for k, v in NOT_APPLICABLE.items() if k not in SEARCH_NOT_APPLICABLE_REMOVED}
    settings = {"protocol version": PROTOCOL_VERSION,
                "seeds": seeds, "main seed": seeds[0], "n_reps": n_reps, "n_variants": n_variants,
                "n_trials_after": n_trials_after, "counter_is_floor": counter_is_floor,
                "sharpe_threshold": sharpe_threshold, "dsr_threshold": dsr_threshold,
                "percentile_threshold": percentile_threshold, "initial (USDT)": initial,
                "train_start": f"{train_ts:%Y-%m-%d}", "purge_days": purge,
                "label_horizon_days": label_horizon_days, "rolling_years": rolling_years,
                "bootstrap": f"block {BOOT_BLOCK}, {BOOT_N:,} resamples, level {BOOT_LEVEL}",
                "bar_size": bar_size}
    x3 = None
    if intra:
        notes += _intraday_notes(bar_size)
        not_applicable["position agreement with the SMA(20) (6.a)"] = AGREEMENT_NOT_APPLICABLE.format(bar_size=bar_size)
        settings["benchmarks 1-2"] = "native 1d bars (daily_bars), compared on the same daily dates (I6, C7)"
        if label_horizon_bars is not None:
            settings["label_horizon_bars"] = label_horizon_bars
        x3 = costs_x3(engine.run_target(main.target, start_ts, end_ts, cost_scale=3.0))
    return ProtocolReport(
        name=name, run_time_utc=(pd.Timestamp.now(tz="UTC") if now is None else pd.Timestamp(now)),
        window=window, labels=labels, base=base, x2=x2, n5=n5, position_agreement_sma20=agree,
        not_applicable=not_applicable, settings=settings, notes=notes, search=search_out, x3=x3)


# --- Markdown and plots -----------------------------------------------------------------------

def _md_table(df: pd.DataFrame) -> str:
    cols = [df.index.name or "", *map(str, df.columns)]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for idx, row in df.iterrows():
        lines.append("| " + " | ".join([str(idx), *map(str, row.to_list())]) + " |")
    return "\n".join(lines)


def _md_eval(ev: dict, title: str) -> list:
    out = [f"### {title}", "", _md_table(ev["table"].rename_axis("row")), ""]
    unc = pd.DataFrame({k: {"Sharpe (annual)": f"{u['sharpe']:.3f}", "± 1 SE (annual)": f"{u['se']:.3f}",
                            "95% CI analytic": f"[{u['ci_analytic'][0]:.3f}, {u['ci_analytic'][1]:.3f}]",
                            "95% CI block bootstrap (main seed)":
                                f"[{u['ci_bootstrap'][0]:.3f}, {u['ci_bootstrap'][1]:.3f}]",
                            "PSR (SR* = 0)": f"{u['psr']:.3f}", "Sharpe, log returns": f"{u['sharpe_log']:.3f}",
                            "PSR, log returns": f"{u['psr_log']:.3f}",
                            "label": u["label"]} for k, u in ev["uncertainty"].items()}).T
    out += ["Sharpe uncertainty (3.3):", "", _md_table(unc.rename_axis("row")), ""]
    us = ev["uncertainty"]["strategy"]
    for sd, (lo, hi, n_nan) in us["ci_bootstrap_by_seed"].items():
        out.append(f"- Strategy, block bootstrap seed {sd}: 95% CI [{lo:.3f}, {hi:.3f}]; NaN resamples "
                   f"{n_nan:,} of {BOOT_N:,}; lower bound > 0: {'yes' if lo > 0 else 'no'} (DERIVED)")
    rnd = ev["random"]
    b3 = rnd["benchmark 3"]
    def logpart(v):
        return (f"; log returns: percentile {v['percentile_log']:.1f}, Sharpe at the threshold "
                f"{v['threshold_sharpe_log']:.3f}")
    out.append(f"- Random, same exposure (benchmark 3, seed {b3['seed']}, {b3['n_reps']:,} runs): percentile "
               f"{b3['percentile']:.1f}; Sharpe at the threshold {b3['threshold_sharpe']:.3f}; median "
               f"{b3['median_sharpe']:.3f}{logpart(b3)} ({rnd['label']})")
    mn = rnd["max of N, main (N = variants)"]
    for sd, v in mn["by_seed"].items():
        out.append(f"- Max of N random, N = {mn['N']} (main), seed {sd}: percentile {v['percentile']:.1f}; "
                   f"Sharpe at the threshold {v['threshold_sharpe']:.3f}{logpart(v)} ({rnd['label']})")
    ss = rnd["max of N, sensitivity (N = counter after)"]
    out.append(f"- Max of N random, N = {ss['N']} (sensitivity: counter after), seed {ss['seed']}: percentile "
               f"{ss['percentile']:.1f}; Sharpe at the threshold {ss['threshold_sharpe']:.3f}{logpart(ss)} "
               f"({rnd['label']})")
    d = ev["dsr"]
    if "dsr_a" in d:                               # a search: both variances (5.3.e, 5.3.g)
        out.append(f"- {d['text']} (minimum of V (a) and V (b); N = {d['n_trials']}; V (a) = {d['V_a']:.3g}, "
                   f"SR0 daily {d['sr0_a']:.4f}, DSR {d['dsr_a']:.3f}; V (b) = {d['V_b']:.3g}, SR0 daily "
                   f"{d['sr0_b']:.4f}, DSR {d['dsr_b']:.3f}; raw kurtosis {d['raw_kurtosis']:.2f}, skewness "
                   f"{d['skewness']:.2f}; effective N = {_fmt_effective_n(d['effective_n'])}, {EFFECTIVE_N_NOTE}) "
                   f"({d['label']})")
        for name in d["flat_variants"]:
            out.append(f"- {name}: {FLAT_VARIANT_NOTE}; left out of the effective N")
        dl = ev["dsr_log"]
        out.append(f"- Log returns (sensitivity): {dl['text']} (N = {dl['n_trials']}; DSR with V (a) "
                   f"{dl['dsr_a']:.3f}, with V (b) {dl['dsr_b']:.3f}) (DERIVED)")
    else:
        out.append(f"- {d['text']} (N = {d['n_trials']}, V (b) = {d['V_b']:.3g}, SR0 daily = {d['sr0_daily']:.4f}, "
                   f"raw kurtosis {d['raw_kurtosis']:.2f}, skewness {d['skewness']:.2f}, effective N = "
                   f"{d['effective_n']:.0f}; V (a): {d['V_a']}) ({d['label']})")
        out.append(f"- Log returns (sensitivity): {ev['dsr_log']['text']} (N = {ev['dsr_log']['n_trials']}) (DERIVED)")
    for vk in ("V (b)", "V (a)"):
        dec = ev["decomposition"][vk]
        if not isinstance(dec, dict):
            continue
        out.append(f"- USDT on 1,000, mean daily return × 365, uncompounded, {vk}: total {dec['total']:.2f}; "
                   f"explained by the search {dec['explained']:.2f}; rest {dec['rest']:.2f} ± {dec['se']:.2f} "
                   f"(95%: {dec['low95']:.2f} to {dec['high95']:.2f}) ({dec['label']})")
    for k, m in ev["margins"].items():
        if k == "DSR vs threshold":                # an absolute distance (8.3.a): no sign
            side = "above" if d["dsr_min"] > m["threshold"] else "below"
            dist = f"{m['margin_se']:.3f} SE, DSR {side} the threshold"
        else:
            dist = f"{m['margin_se']:+.3f} SE"
        note = ("; the counter is a floor, so this DSR is an upper bound: the margin cannot show a firm pass"
                if m.get("upper_bound_only") else "")
        out.append(f"- Margin, {k}: {dist} (threshold {m['threshold']:.3f}); "
                   f"≥ 1 SE: {'yes' if m['firm_margin'] else 'no'}{note}")
    mx = ev["mixed"]
    out.append(f"- Against {mx['benchmark']}: Sharpe difference {mx['sharpe_diff']:+.3f}, final-balance difference "
               f"{mx['balance_diff']:+,.2f} USDT; mixed: {'yes' if mx['mixed'] else 'no'}")
    out += [_md_ex_best_year(ev["ex_best_year"]), _md_kill_switch(ev["kill_switch"])]
    if "fall_inside_day" in ev:
        f = ev["fall_inside_day"]
        out.append(f"- Largest fall measured at bar opens (inside the day): {100 * f['pct']:.2f}% = "
                   f"{f['usdt']:,.2f} USDT ({f['label']})")
    yr = ev["yearly"].map(lambda x: f"{100 * x:.1f}")
    out += ["", "Net return per calendar year, % (informative):", "", _md_table(yr.rename_axis("year")), ""]
    return out


def _md_ex_best_year(eb) -> str:
    """The informative line of the Sharpe without the best year (plan D10, B11)."""
    head = "- Sharpe without the best year (informative; plan D10, B11): "
    if isinstance(eb, str):
        return head + eb
    return (head + f"{_fmt(eb['sharpe_ex_best_year'], 3)} (best year {eb['best_year']}, net return "
            f"{100 * eb['best_year_return']:.1f}%, dropped; {eb['n_days_ex']:,} days left) (DERIVED)")


def _md_kill_switch(ks: dict) -> str:
    """The informative line of the kill switch (plan D9, B15)."""
    head = f"- Kill switch at {100 * ks['drawdown']:.0f}% below the running peak, {ks['label']}: "
    if not ks["triggered"]:
        return head + f"not triggered (final {ks['final_usdt']:,.2f} USDT)"
    peak = "the initial balance" if ks["peak_time"] is None else f"{ks['peak_time']:%Y-%m-%d}"
    if ks.get("exits_by_coin") is not None:         # a pooled account: one exit per coin (src/pooled.py)
        exit_ = "; ".join(f"{c}: " + (f"exit {e['time']:%Y-%m-%d} at {e['price']:,.2f} ("
                                      + ("caused by the switch" if e["caused_by_switch"] else
                                         "a sale the strategy makes anyway") + ")"
                                      if e["time"] is not None else "no exit after the trigger")
                          for c, e in ks["exits_by_coin"].items())
    elif ks["exit_time"] is None:                     # "triggered on the last row" or "already flat at the trigger"
        exit_ = f"no exit ({ks['exit_reason']})"
    else:
        cause = ("caused by the switch" if ks["exit_caused_by_switch"]
                 else "a sale the strategy makes anyway, not caused by the switch")
        exit_ = f"exit {ks['exit_time']:%Y-%m-%d} at {ks['exit_price']:,.2f} ({ks['exit_reason']}, {cause})"
    return (head + f"triggered on {ks['trigger_time']:%Y-%m-%d} (equity {ks['trigger_equity_usdt']:,.2f} USDT, "
            f"peak {ks['peak_usdt']:,.2f} USDT at {peak}); {exit_}; final {ks['final_usdt']:,.2f} USDT against "
            f"{ks['final_usdt_without']:,.2f} USDT without the kill switch")


def _md_search(s: dict) -> list:
    """The "Search (4.3.a, 5.3)" section of a search report."""
    def fmt_table(df):
        return df.map(lambda x: f"{x:.3f}" if isinstance(x, float) else x)
    out = ["### Search (4.3.a, 5.3)", "",
           f"- Variants (in declared order): {', '.join(s['variants'])}; refitted: "
           f"{', '.join(k for k, v in s['refit'].items() if v) or 'none'}; purge {s['purge_days']} days "
           f"(label horizon {s['label_horizon_days']}); no embargo in the walk-forward", ""]
    for key, title in (("main", "Main walk-forward (expanding, 4.1.a)"),
                       ("rolling", f"Sensitivity: rolling walk-forward, {s['rolling_years']} years (4.1.d)")):
        w = s[key]
        out += [f"{title}:", "", _md_table(fmt_table(w["fold_table"])), "",
                f"- Optimism (4.3.a, B7) = mean in-sample Sharpe of the chosen variants "
                f"{np.mean(w['in_sample_sharpes']):.3f} − stitched out-of-sample Sharpe {w['oos_sharpe']:.3f} = "
                f"{w['optimism']:.3f} (DERIVED)", ""]
    out += ["Variants, out-of-sample without selection (costs × 1):", "",
            _md_table(fmt_table(s["variants_table"]).map(str)), ""]
    d = s["dsr"]
    out += [f"- V (a) = {d['V_a']:.6g} (variance of the variants' daily Sharpe); V (b) = {d['V_b']:.6g} "
            f"(squared daily SE of the strategy's Sharpe) (DERIVED)",
            f"- SR0 daily with V (a) = {d['sr0_a']:.4f}, with V (b) = {d['sr0_b']:.4f} (N = {d['n_trials']})",
            f"- DSR with V (a) = {d['dsr_a']:.3f}, with V (b) = {d['dsr_b']:.3f}; minimum: {d['text']}",
            *[f"- {name}: {FLAT_VARIANT_NOTE}; left out of the effective N" for name in s["flat_variants"]],
            f"- Effective N = {_fmt_effective_n(s['effective_n'])} against the counter N = {s['n_trials_after']} "
            f"({s['effective_n_note']})", ""]
    return out


def _to_markdown(rep: ProtocolReport) -> str:
    w = rep.window
    out = [f"## Protocol report: {rep.name}", "",
           f"Run time: {rep.run_time_utc:%Y-%m-%d %H:%M:%S} UTC · protocol v{PROTOCOL_VERSION} · every amount on 1,000 USDT", "",
           "### Window (1.3.a)", "",
           f"- Start {w['start']:%Y-%m-%d %H:%M} UTC → end {w['end']:%Y-%m-%d %H:%M} UTC; {w['n_days']:,} days "
           f"(rows); {w['calendar days (B8)']:,} calendar days",
           f"- Signal at the close before the start ({w['signal at the close before the start'][0]:%Y-%m-%d}): "
           f"{w['signal at the close before the start'][1]:g}",
           f"- Warm-up (bars): {w['warm-up (bars)']}; longest {w['longest warm-up (bars)']}",
           f"- Missing calendar days inside the window: {w['gap_days']} (rows spanning > 1 day: {w['gap_rows']})"
           if "bar_size" not in w else
           f"- {w['bar_size']} bars: {w['n_bars']:,} bars; missing bars {w['missing_bars']} (bar rows spanning > 1 "
           f"bar: {w['gap_rows']}); days with no bar {w['empty_days']}; days whose first bar is not at 00:00 "
           f"{w['late_marks']}; last price at {w['last_mark_time']:%Y-%m-%d %H:%M} UTC (bar at the end missing: "
           f"{'yes' if w['end_mark_early'] else 'no'}). Rows are calendar days valued at 00:00 UTC (I3, C1)", "",
           "### Labels (9.b)", ""]
    out += [f"- {k}: {v}" for k, v in rep.labels.items()]
    out += [""]
    out += _md_eval(rep.base, "Base costs")
    out += _md_eval(rep.x2, "Costs × 2 (2.3.a)")
    if rep.x3 is not None:
        out += ["### Costs × 3 (I8)", "",
                f"- Strategy at costs × 3: annual Sharpe {rep.x3['sharpe']:.3f}; final balance "
                f"{rep.x3['final_usdt']:,.2f} USDT ({rep.x3['label']})", ""]
    if rep.search is not None:
        out += _md_search(rep.search)
    if rep.pooled is not None:
        out += rep.pooled["markdown"]
    n5 = rep.n5
    rt_kind = "round trips" if rep.pooled is None else "effective round trips (12, PC2)"
    out += ["### Minimum sample (4.3.b)", "",
            f"- Test days {n5['n_test_days']:,} (calendar, B8; ≥ 730 needed: {'yes' if n5['days_ok'] else 'no'}); {rt_kind} "
            f"{n5['n_round_trips']} (≥ 30 needed: {'yes' if n5['round_trips_ok'] else 'no'}); verdict forced to "
            f"inconclusive: {'yes' if n5['inconclusive_forced'] else 'no'}",
            (f"- Position agreement with the fixed SMA(20) (D2.e): {rep.position_agreement_sma20:.1f}% of days"
             if not np.isnan(rep.position_agreement_sma20) else
             "- Position agreement with the fixed SMA(20) (D2.e): see Not applicable"), "",
            "### Not applicable", ""]
    out += [f"- {k}: {v}" for k, v in rep.not_applicable.items()]
    out += ["", "### Settings", ""] + [f"- {k}: {v}" for k, v in rep.settings.items()]
    out += ["", "### Notes", ""] + [f"- {n}" for n in rep.notes]
    return "\n".join(out) + "\n"


def plot_equity_drawdown(report: ProtocolReport):
    """Equity curves and drawdowns (%) of the strategy and the deterministic benchmarks, base costs
    (protocol 11, "Path plots"). Returns the matplotlib figure."""
    import matplotlib.pyplot as plt

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
    for name, res in report.base["results"].items():
        eq = res.daily["equity_usdt"]
        ax1.plot(eq.index, eq.to_numpy(), lw=1.2, label=name)
        dd = drawdown_series(np.r_[res.meta["initial"], eq.to_numpy()])[1:]
        ax2.plot(eq.index, 100 * dd, lw=1.0, label=name)
    ax1.set_ylabel("equity (USDT, from 1,000)")
    ax2.set_ylabel("drawdown from peak (%)")
    ax1.legend(fontsize=8)
    fig.suptitle(f"{report.name}: net equity and drawdown (simulated, run {report.run_time_utc:%Y-%m-%d %H:%M} UTC)",
                 fontsize=10)
    return fig
