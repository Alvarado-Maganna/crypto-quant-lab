"""Protocol report (Phase 4, M3): every number ``docs/evaluation-protocol.md`` v1.1 asks of one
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

No real data: the functions take bars and rules; tests use synthetic prices only. Money in USDT,
times in UTC.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from statistics import NormalDist

import numpy as np
import pandas as pd

from src import backtest
from src.backtest import BacktestResult, daily_returns, run, run_positions
from src.long_flat import shuffle_spells, sma_signal
from src.metrics import (annualize_sharpe, bootstrap_ci, cagr, calmar, deflated_sharpe,
                         drawdown_series, expected_max_sharpe, moments, psr, sharpe,
                         sharpe_standard_error, sortino)

DAYS_PER_YEAR = 365                  # protocol 3.1.c (Sharpe) and 3.1.e (CAGR)
INITIAL_USDT = 1_000.0               # protocol 3.1.f and 9.a
SMA_BENCHMARK_WINDOW = 20            # protocol 6, benchmark 2 (N8)
BOOT_BLOCK, BOOT_N, BOOT_LEVEL = 20, 5_000, 0.95     # protocol 3.3.b, as written
Z95 = 1.96                           # protocol 3.3.b, 5.4.a
MIN_TEST_YEARS, MIN_ROUND_TRIPS = 2, 30              # protocol 4.3.b (N5)
MIN_TEST_DAYS = MIN_TEST_YEARS * DAYS_PER_YEAR     # 730 calendar days (3.1.e; B8, 4.3.b)
RANDOM_BLOCK = 20                    # protocol 6, benchmark 3, non-binary position

MEASURED, ASSUMED, DERIVED = "MEASURED", "ASSUMED", "DERIVED"     # protocol 9.b, verbatim
PROTOCOL_VERSION = "1.1"             # docs/evaluation-protocol.md version these rules implement (5.5)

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

def drawdown_stats(equity: pd.Series, initial: float) -> dict:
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
    depths are 0, ``recovered`` is True and the day counts are None.
    """
    if not isinstance(equity, pd.Series) or len(equity) == 0:
        raise ValueError("equity must be a non-empty pd.Series")
    if not np.isfinite(initial) or initial <= 0:
        raise ValueError("initial must be a finite number > 0")
    times = [None, *equity.index]
    t0 = equity.index[0] - pd.Timedelta(days=1)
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
    """
    d, t = result.daily, result.trades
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


def _random_results(bars, exposure, start, end, *, n_strategies, n_reps, seed, cost_scale):
    days = exposure.index
    for i, j, path in random_exposures(exposure, n_strategies=n_strategies, n_reps=n_reps, seed=seed):
        target = _target_from_exposure(bars, end, days, path)
        yield i, j, run_positions(bars, {"spot": target}, start, end, initial=INITIAL_USDT,
                                  cost_scale=cost_scale)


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


def _random_sharpe_pair(bars, exposure, start, end, *, n_strategies, n_reps, seed, cost_scale):
    """Simple and log annual Sharpes of the same random runs, each of shape (n_reps, n_strategies)."""
    simple, log = np.empty((n_reps, n_strategies)), np.empty((n_reps, n_strategies))
    for i, j, res in _random_results(bars, exposure, start, end, n_strategies=n_strategies,
                                     n_reps=n_reps, seed=seed, cost_scale=cost_scale):
        simple[i, j], log[i, j] = annual_sharpe(res), log_sharpe(res)
    return simple, log


def random_sharpes(bars, exposure, start, end, *, n_strategies, n_reps=1_000, seed, cost_scale=1.0):
    """Net annual Sharpe of random strategies with the same spells as ``exposure``, shape
    ``(n_reps, n_strategies)`` (protocol 6, benchmarks 3 and 4).

    ``exposure`` is the executed position of the strategy (a Series on its active days, e.g.
    ``result.daily["executed_position"]``). One ``rng = np.random.default_rng(seed)``; for each
    repetition, in order, ``n_strategies`` paths of ``long_flat.shuffle_spells(exposure, rng)``,
    each run with ``backtest.run_positions`` on the same window and costs (``cost_scale``).
    ``seed`` is required (declared, protocol 6). Benchmark 3 = ``n_strategies=1``.
    """
    out = np.empty((n_reps, n_strategies))
    for i, j, res in _random_results(bars, exposure, start, end, n_strategies=n_strategies,
                                     n_reps=n_reps, seed=seed, cost_scale=cost_scale):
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
    idx = result.daily.index
    edges = idx.append(pd.DatetimeIndex([result.meta["end"]]))
    dur = np.diff(edges.asi8).astype(float)
    inside = result.daily["executed_position"].to_numpy(dtype=float) > 0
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

    def to_markdown(self) -> str:
        """The whole report as one Markdown string, with the same fixed rows for every experiment."""
        return _to_markdown(self)


def _evaluate(bars, rule, start, end, *, cost_scale, seeds, n_reps, n_variants, n_trials_after,
              counter_is_floor, sharpe_threshold, dsr_threshold, percentile_threshold):
    res = {"strategy": run(bars, rule, start, end, initial=INITIAL_USDT, cost_scale=cost_scale),
           "buy & hold": run(bars, _bh_rule, start, end, initial=INITIAL_USDT, cost_scale=cost_scale),
           "SMA(20) fixed": run(bars, _sma20_rule, start, end, initial=INITIAL_USDT, cost_scale=cost_scale)}
    check_same_dates(res)
    strat = res["strategy"]
    expo = strat.daily["executed_position"]
    same_as_sma = position_agreement(expo, res["SMA(20) fixed"].daily["executed_position"]) == 100.0
    main = seeds[0]

    rows = {k: metrics_row(v) for k, v in res.items()}
    # benchmark 3: random with the same exposure (main seed), one account per repetition
    rand_rows, b3, b3_log = [], np.empty((n_reps, 1)), np.empty((n_reps, 1))
    for i, _, r in _random_results(bars, expo, start, end, n_strategies=1, n_reps=n_reps, seed=main,
                                   cost_scale=cost_scale):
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
            sh, sh_log = _random_sharpe_pair(bars, expo, start, end, n_strategies=n_variants, n_reps=n_reps,
                                             seed=sd, cost_scale=cost_scale)
        by_seed[sd] = cell(max_of_n(sh), max_of_n(sh_log))
    random["max of N, main (N = variants)"] = {"N": n_variants, "n_reps": n_reps, "by_seed": by_seed}
    if n_trials_after == n_variants == 1:
        sens, sens_log = b3, b3_log
    else:
        sens, sens_log = _random_sharpe_pair(bars, expo, start, end, n_strategies=n_trials_after,
                                             n_reps=n_reps, seed=main, cost_scale=cost_scale)
    random["max of N, sensitivity (N = counter after)"] = {
        "N": n_trials_after, "n_reps": n_reps, "seed": main, **cell(max_of_n(sens), max_of_n(sens_log))}
    random["label"] = DERIVED

    unc = {k: sharpe_uncertainty(v, seeds) for k, v in res.items()}
    dsr = dsr_block(strat, n_trials_after=n_trials_after, counter_is_floor=counter_is_floor)
    dsr_log = dsr_block(strat, n_trials_after=n_trials_after, counter_is_floor=counter_is_floor, log=True)
    decomposition = {"V (b)": dsr_usdt_decomposition(dsr["mean_daily"], dsr["sigma_daily"], dsr["se_daily"],
                                                     n_trials_after, dsr["V_b"]),
                     "V (a)": NOT_APPLICABLE["V (a) of the DSR (5.3.e)"]}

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
    return {"results": res, "rows": rows, "table": table, "random": random, "uncertainty": unc,
            "dsr": dsr, "dsr_log": dsr_log, "decomposition": decomposition, "margins": margins,
            "mixed": mixed, "yearly": yearly, "same_as_sma20": same_as_sma, "cost_scale": cost_scale}


def build_report(bars, rule, start, end=backtest.DEV_END, *, seeds, n_trials_after, counter_is_floor,
                 n_variants=1, sharpe_threshold=None, dsr_threshold=0.95, percentile_threshold=95,
                 n_reps=1_000, initial=INITIAL_USDT, name="strategy", now=None) -> ProtocolReport:
    """Run one experiment through ``docs/evaluation-protocol.md`` v1.1 and collect every number it asks.

    ``rule(bars) -> signal`` at each close (the convention of ``backtest.run``). The strategy, buy &
    hold (2.1.d), the fixed SMA(20) (6, benchmark 2) and the random benchmarks (6, benchmarks 3 and 4)
    run on the same window (7.a, checked), first with the base costs and then with costs × 2 (2.3.a,
    every part of ``per_side_parts`` doubled; no funding on spot). ``seeds`` are declared (the first
    is the main one; ints only): the percentile against the max of N with N = ``n_variants`` and the
    bootstrap use every seed; the sensitivity with N = ``n_trials_after`` uses the main seed. At × 2
    only the main seed is used. The bars are validated (UTC, holdout, daily) before the rule is
    called. Thresholds come from the card (8.1); this function gives margins and flags,
    never the verdict. ``n_variants`` > 1 (a search) is not supported yet: V (a), the effective N
    and the walk-forward optimism need the variants' data.
    """
    if n_variants != 1:
        raise NotImplementedError("n_variants > 1 (a search) needs V (a), effective N and the optimism: "
                                  "not in this report yet")
    if initial != INITIAL_USDT:
        raise ValueError("every amount is stated on 1,000 USDT (protocol 9.a): initial must be 1000")
    backtest._check_bars(bars)                    # before the rule sees any data (protocol 1.2.a)
    seeds = list(seeds)
    if not seeds:
        raise ValueError("declare at least one seed (protocol 6)")
    for sd in seeds:
        _check_seed(sd)
    if n_trials_after < n_variants:
        raise ValueError("the counter after this experiment cannot be below its own variants")
    end_ts = backtest._check_end(end)
    start_ts = backtest._check_start(start, end_ts)
    warm = {"strategy": _warmup(rule, bars, end_ts), "SMA(20) fixed": _warmup(_sma20_rule, bars, end_ts),
            "buy & hold": _warmup(_bh_rule, bars, end_ts)}
    longest = max(warm.values())
    first_ok = bars.loc[:end_ts].index[longest]
    if start_ts < first_ok:
        raise ValueError(f"start {start_ts:%Y-%m-%d} is inside the longest warm-up ({longest} bars): "
                         f"the first common day is {first_ok:%Y-%m-%d} (protocol 7.a)")
    kw = dict(n_reps=n_reps, n_variants=n_variants, n_trials_after=n_trials_after,
              counter_is_floor=counter_is_floor, sharpe_threshold=sharpe_threshold,
              dsr_threshold=dsr_threshold, percentile_threshold=percentile_threshold)
    base = _evaluate(bars, rule, start_ts, end_ts, cost_scale=1.0, seeds=seeds, **kw)
    x2 = _evaluate(bars, rule, start_ts, end_ts, cost_scale=2.0, seeds=seeds[:1], **kw)
    strat = base["results"]["strategy"]
    meta = strat.meta
    first_day = strat.daily.index[0]
    window = {"start": meta["start"], "end": meta["end"], "n_days": meta["n_days"],
              "calendar days (B8)": test_days(strat),
              "warm-up (bars)": warm, "longest warm-up (bars)": longest,
              "gap_days": meta["gap_days"], "gap_rows": meta["gap_rows"],
              "signal at the close before the start": (bars.index[bars.index.get_loc(first_day) - 1],
                                                       float(strat.daily["target_position"].iloc[0]))}
    n5 = min_sample_check(test_days(strat), len(round_trips(strat)))
    agree = position_agreement(strat.daily["executed_position"],
                               base["results"]["SMA(20) fixed"].daily["executed_position"])
    labels = {"backtest results (table, costs, balances)": MEASURED,
              "SE, CIs, PSR, DSR, USDT decomposition": DERIVED,
              "random benchmarks (simulated; 9.b has no separate label)": DERIVED,
              "fees (Binance VIP 0, costs.FEE_SOURCE)": ASSUMED,
              "additional slippage beyond the spread + impact model: 0": ASSUMED}
    notes = ["Fixed rule: the whole window counts as the out-of-sample test days for N5 (4.3.b), in "
             "calendar days (B8).",
             "Costs × 2 uses only the main seed for the random benchmarks.",
             "CAGR uses years = calendar days / 365 (3.1.e)."]
    return ProtocolReport(
        name=name, run_time_utc=(pd.Timestamp.now(tz="UTC") if now is None else pd.Timestamp(now)),
        window=window, labels=labels, base=base, x2=x2, n5=n5, position_agreement_sma20=agree,
        not_applicable=dict(NOT_APPLICABLE),
        settings={"protocol version": PROTOCOL_VERSION,
                  "seeds": seeds, "main seed": seeds[0], "n_reps": n_reps, "n_variants": n_variants,
                  "n_trials_after": n_trials_after, "counter_is_floor": counter_is_floor,
                  "sharpe_threshold": sharpe_threshold, "dsr_threshold": dsr_threshold,
                  "percentile_threshold": percentile_threshold, "initial (USDT)": initial,
                  "bootstrap": f"block {BOOT_BLOCK}, {BOOT_N:,} resamples, level {BOOT_LEVEL}"},
        notes=notes)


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
    out.append(f"- {d['text']} (N = {d['n_trials']}, V (b) = {d['V_b']:.3g}, SR0 daily = {d['sr0_daily']:.4f}, "
               f"raw kurtosis {d['raw_kurtosis']:.2f}, skewness {d['skewness']:.2f}, effective N = "
               f"{d['effective_n']:.0f}; V (a): {d['V_a']}) ({d['label']})")
    out.append(f"- Log returns (sensitivity): {ev['dsr_log']['text']} (N = {ev['dsr_log']['n_trials']}) (DERIVED)")
    dec = ev["decomposition"]["V (b)"]
    out.append(f"- USDT on 1,000, mean daily return × 365, uncompounded, V (b): total {dec['total']:.2f}; "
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
    yr = ev["yearly"].map(lambda x: f"{100 * x:.1f}")
    out += ["", "Net return per calendar year, % (informative):", "", _md_table(yr.rename_axis("year")), ""]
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
           f"- Missing calendar days inside the window: {w['gap_days']} (rows spanning > 1 day: {w['gap_rows']})", "",
           "### Labels (9.b)", ""]
    out += [f"- {k}: {v}" for k, v in rep.labels.items()]
    out += [""]
    out += _md_eval(rep.base, "Base costs")
    out += _md_eval(rep.x2, "Costs × 2 (2.3.a)")
    n5 = rep.n5
    out += ["### Minimum sample (4.3.b)", "",
            f"- Test days {n5['n_test_days']:,} (calendar, B8; ≥ 730 needed: {'yes' if n5['days_ok'] else 'no'}); round trips "
            f"{n5['n_round_trips']} (≥ 30 needed: {'yes' if n5['round_trips_ok'] else 'no'}); verdict forced to "
            f"inconclusive: {'yes' if n5['inconclusive_forced'] else 'no'}",
            f"- Position agreement with the fixed SMA(20) (D2.e): {rep.position_agreement_sma20:.1f}% of days", "",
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
