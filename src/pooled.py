"""Two coins in one account (Phase 6, plan B; protocol v1.2 section 12.2, PC1-PC4).

Decisions U1-U21 of ``experiments/pooling-decisions-f6.md``. The account is two **sleeves** of 500 USDT, one per
coin. Each sleeve runs alone through the existing engine (``backtest.run_positions``) and the **pooled account** is
the sum of their balances: nothing is ever moved between them (U16). Only 1d bars (plan D10).

This module adds what one coin does not need and reuses everything else:

- ``pool``: the sum of two sleeves as a result that ``src/report.py`` can grade (``PooledResult``). Daily returns
  come from the sum, never from an average of the sleeves' returns (that would be a rebalanced account).
- ``effective_round_trips``: how many round trips count for N5 (PC2, U17).
- ``run_search``: one common variant per fold, chosen with the Sharpe of the pooled account (U1); every refitted
  variant is fitted per coin, on that coin's own purged training bars.
- ``shuffle_union``: the random benchmark that moves the two coins together (U2).
- ``build_pooled_report``: ``report._search_report`` (the body of ``build_search_report``) on the pooled account.
- ``phase_label_inputs`` and ``benchmark_oos``: the pooled versions of those of ``verdict`` and ``f81_ridge``.
- ``preflight``, ``preflight_f81`` and ``route``: gates (b) and (c) of the plan B cards, from positions only (U7, U8).

Every function takes the two coins as a dict ``{"BTC": ..., "ETH": ...}``. **BTC is always the first coin of PC2**
(``COINS``), whatever the order of the dict. Each coin's rule receives only that coin's bars (with its own funding
column), so one coin can never read the other.

Synthetic data only in the tests. Money in USDT, times in UTC.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

from src import backtest, f81_ridge, kill_switch, phase6_preflight, report, search, verdict
from src.backtest import BacktestResult
from src.long_flat import shuffle_spells
from src.phase5_signals import preflight_counts
from src.validation import assert_no_holdout

COINS = ("BTC", "ETH")                        # PC2: the order is fixed here, BTC first
FIRST = COINS[0]
SLEEVE_USDT = report.INITIAL_USDT / len(COINS)     # 500 + 500 (PC1, U16)

RUN_ROUTE = "M6"                              # plan B routes: there is no redesign and no 1h bars (U15)
OUT_ROUTE = "out of plan B"


def by_coin(values, what="values") -> dict:
    """``values`` as a dict in the order of ``COINS``; ``ValueError`` unless it has exactly those coins."""
    if not isinstance(values, dict) or set(values) != set(COINS):
        have = sorted(values) if isinstance(values, dict) else type(values).__name__
        raise ValueError(f"{what} must be a dict with exactly the coins {list(COINS)}, got {have}")
    return {c: values[c] for c in COINS}


# --- 1. The pooled account (U16, U18) -------------------------------------------------------------

@dataclass(frozen=True)
class PooledResult(BacktestResult):
    """The sum of two sleeves, in the format ``report`` reads.

    - ``daily`` (= ``bars``): one row per day on which **any** sleeve has a bar; ``equity_usdt`` and ``cost_usdt``
      are sums; ``target_position`` / ``executed_position`` are those of the **union** (1 if at least one coin is
      long); ``executed_<coin>`` and ``equity_<coin>`` keep each sleeve. No price columns: there are two prices.
    - ``trades``: the trades of both sleeves in time order, with the column ``coin``.
    - ``sleeves``: ``{coin: BacktestResult}``. ``report.round_trips`` reads them one by one.
    """
    sleeves: dict | None = None


def _known_at(times, values, when, before) -> np.ndarray:
    """The last of ``values`` known at each time of ``when`` (``times`` ≤ it), or ``before`` if there is none."""
    return np.r_[before, np.asarray(values, dtype=float)][times.searchsorted(when, side="right")]


def pool(sleeves) -> PooledResult:
    """Add two sleeves into one account (U16).

    The equity of a day is the sum of the sleeves' equity **at the same moment** (the next open). If a coin has no
    bar at that moment, its last known equity is repeated and its position is held (U18): its gain is booked when its
    next bar gives a price, not before. The initial balance is the sum of the sleeves' initial balances.
    """
    sleeves = by_coin(sleeves, "sleeves")
    metas = [s.meta for s in sleeves.values()]
    if any("bar_size" in m for m in metas):
        raise ValueError("pooled accounts are defined on 1d bars only (plan D10)")
    if len({m["cost_scale"] for m in metas}) != 1:
        raise ValueError("the sleeves must have the same cost_scale")
    rows = None
    for s in sleeves.values():
        rows = s.daily.index if rows is None else rows.union(s.daily.index)
    end = max(m["end"] for m in metas)
    marks = rows[1:].append(pd.DatetimeIndex([end]))            # row k is valued at the open of row k + 1
    out = {"target_position": np.zeros(len(rows)), "executed_position": np.zeros(len(rows)),
           "cost_usdt": np.zeros(len(rows)), "equity_usdt": np.zeros(len(rows))}
    trades = []
    for coin, s in sleeves.items():
        d = s.daily
        own_marks = d.index[1:].append(pd.DatetimeIndex([s.meta["end"]]))
        equity = _known_at(own_marks, d["equity_usdt"], marks, s.meta["initial"])
        executed = _known_at(d.index, d["executed_position"], rows, 0.0)
        out["equity_usdt"] = out["equity_usdt"] + equity
        out["cost_usdt"][rows.get_indexer(d.index)] += d["cost_usdt"].to_numpy(dtype=float)
        out["executed_position"] = np.maximum(out["executed_position"], executed)
        out["target_position"] = np.maximum(out["target_position"], _known_at(d.index, d["target_position"], rows, 0.0))
        out[f"executed_{coin}"], out[f"equity_{coin}"] = executed, equity
        trades.append(s.trades.assign(coin=coin))
    daily = pd.DataFrame(out, index=rows)
    daily.index.name = "time"
    trades = [t for t in trades if len(t)] or trades[:1]
    span = np.asarray((marks - rows).days)
    meta = {**metas[0], "start": rows[0], "end": end, "initial": float(sum(m["initial"] for m in metas)),
            "n_days": int(len(rows)), "gap_rows": int((span > 1).sum()), "gap_days": int((span - 1).sum())}
    return PooledResult(daily=daily, trades=pd.concat(trades).sort_values("time", kind="stable", ignore_index=True),
                        meta=meta, sleeves=sleeves)


def run_positions(bars, targets, start, end, *, cost_scale=1.0) -> PooledResult:
    """Run one target position per coin, each on its own 500 USDT, and add them. ``bars`` and ``targets``: one per
    coin (the target of ``backtest.run_positions``, decided at each close). An undefined position inside the window
    raises in the engine (U18)."""
    bars, targets = by_coin(bars, "bars"), by_coin(targets, "targets")
    return pool({c: backtest.run_positions(bars[c], {"spot": targets[c]}, start, end, initial=SLEEVE_USDT,
                                           cost_scale=cost_scale) for c in COINS})


def run_rule(bars, rule, start, end, *, cost_scale=1.0) -> PooledResult:
    """The same rule on each coin's own bars, 500 USDT each (used for the benchmarks, U10)."""
    bars = by_coin(bars, "bars")
    return pool({c: backtest.run(bars[c], rule, start, end, initial=SLEEVE_USDT, cost_scale=cost_scale)
                 for c in COINS})


# --- 2. Effective round trips (PC2, U17) ----------------------------------------------------------

def holding_intervals(result) -> dict:
    """``{coin: [(entry open, exit open), ...]}`` of a ``PooledResult``, from its trades. The forced exit at the end
    is an exit."""
    out = {}
    for coin, sleeve in by_coin(result.sleeves, "sleeves").items():
        rt = report.round_trips(sleeve)
        out[coin] = list(zip(rt["entry_time"], rt["exit_time"]))
    return out


def signal_intervals(signal, start, end) -> list:
    """The holding intervals of a signal on ``[start, end)``, before any run (preflight): ``[(entry open, exit open)]``.

    The conventions of ``phase5_signals.preflight_counts``: the position of day d is the signal at the previous bar; a
    signal that is long at the close before ``start`` enters on the first active day; a position still open on the
    last active day exits at the next bar, at ``end`` at the latest. Positions only, never prices.
    """
    start, end = backtest._date(start, "start"), backtest._date(end, "end")
    idx = signal.index
    executed = signal.astype(float).shift(1).to_numpy()
    active = np.flatnonzero((idx >= start) & (idx < end))
    out, entry = [], None
    for i in active:
        if executed[i] == 1.0 and entry is None:
            entry = idx[i]
        elif executed[i] != 1.0 and entry is not None:
            out.append((entry, idx[i]))
            entry = None
    if entry is not None:
        after = idx[active[-1] + 1] if active[-1] + 1 < len(idx) else end
        out.append((entry, min(after, end)))
    return out


def effective_round_trips(intervals) -> dict:
    """How many round trips count for N5 (protocol PC2; U17). ``intervals``: ``{coin: [(entry, exit), ...]}``,
    half-open ``[entry, exit)``, in time order.

    Every BTC round trip counts 1. An ETH round trip counts 1 only if it shares no moment with a round trip already
    counted: one common day is enough to count 0, and two intervals that only touch (one ends where the other starts)
    do not overlap. Returns ``gross`` ({coin: number}), ``effective`` and ``not_counted`` ({coin: [intervals]}, the
    ones that count 0; always empty for BTC).
    """
    intervals = by_coin(intervals, "intervals")
    counted, not_counted = [], {}
    for coin in COINS:                                         # BTC first: its trips meet an empty list
        trips = [tuple(t) for t in intervals[coin]]
        for (entry, exit_), following in zip(trips, trips[1:] + [None]):
            if not entry < exit_ or (following is not None and following[0] < exit_):
                raise ValueError(f"{coin}: the holding intervals must be non-empty, in order and not overlap")
        zero = [(entry, exit_) for entry, exit_ in trips
                if any(entry < other_exit and other_entry < exit_ for other_entry, other_exit in counted)]
        counted += [t for t in trips if t not in zero]
        not_counted[coin] = zero
    return {"gross": {c: len(intervals[c]) for c in COINS}, "effective": len(counted), "not_counted": not_counted}


# --- 3. Search with a common variant (U1) ---------------------------------------------------------

@dataclass
class PooledSearchRun:
    """One walk-forward on the pooled account. ``in_sample_sharpes`` (folds × variants) are those of the sum of the
    sleeves and ``chosen`` is the common variant of each fold. ``sleeves``: one ``search.SearchRun`` per coin with the
    same choice and that coin's own rules, training dates and stitched target."""
    mode: str
    folds: list
    end: pd.Timestamp
    in_sample_sharpes: np.ndarray
    chosen: list
    train: list
    sleeves: dict

    @property
    def target(self) -> dict:
        return {c: s.target for c, s in self.sleeves.items()}


def run_search(bars, variants, folds, end, *, train_start, mode="expanding", rolling_years=None,
               purge_days=search.MIN_PURGE_DAYS, label_horizon_days=None, check_causal=True) -> PooledSearchRun:
    """Choose **one variant per fold for both coins** (U1), then stitch it coin by coin.

    In each fold every variant runs on each coin's training window with 500 USDT (``search.in_sample_run``, the step
    of ``search.run_search``: same dates, same purge, same causality check, costs × 1). The two accounts are added and
    the variant with the highest annual Sharpe **of the sum** wins (``search.select_best``: an exact tie goes to the
    first one; σ = 0 is not eligible). A refitted variant (``make_rule``) is fitted once per coin and only receives
    that coin's purged training bars; what is common is the variant (for F8.1, λ).
    """
    bars = by_coin(bars, "bars")
    variants = search.check_variants(variants, label_horizon_days)
    purge = search.check_purge(purge_days, label_horizon_days)
    train_start = backtest._date(train_start, "train_start")
    end = backtest._check_end(end)
    for c in COINS:
        search.check_bars_cover(bars[c], end)
    sharpes = np.full((len(folds), len(variants)), np.nan)
    rules = {c: [] for c in COINS}
    train = {c: [] for c in COINS}
    warm_checked = {c: set() for c in COINS}
    for k, (a, b) in enumerate(folds):
        lo = search.train_start_of(a, train_start, mode, rolling_years)
        for c in COINS:
            rules[c].append([])
            train[c].append({"train_start": lo, "last_read": {}, "last_received": {}})
        for j, v in enumerate(variants):
            in_sample = {}
            for c in COINS:
                rule, in_sample[c], read, received = search.in_sample_run(
                    bars[c], v, (a, b), lo, end, purge=purge, label_horizon_days=label_horizon_days,
                    check_causal=check_causal, warm_checked=warm_checked[c], number=k + 1, initial=SLEEVE_USDT)
                rules[c][k].append(rule)
                train[c][k]["last_read"][v.name] = read
                if received is not None:
                    train[c][k]["last_received"][v.name] = received
            sharpes[k, j] = search._annual_sharpe_or_nan(pool(in_sample))
    chosen = search.select_best(sharpes)
    sleeves = {c: search.SearchRun(
        mode=mode, folds=list(folds), end=end, in_sample_sharpes=sharpes, chosen=chosen, fold_rules=rules[c],
        train=train[c], target=search.stitch_target(bars[c], folds, [rules[c][k][j] for k, j in enumerate(chosen)], end))
        for c in COINS}
    return PooledSearchRun(mode=mode, folds=list(folds), end=end, in_sample_sharpes=sharpes, chosen=chosen,
                           train=train[FIRST], sleeves=sleeves)


def variant_results(bars, variants, search_run, *, cost_scale=1.0) -> dict:
    """Each variant's pooled out-of-sample account without selection (``search.variant_oos_results`` per coin, then the
    sum): ``{variant name: PooledResult}``."""
    bars = by_coin(bars, "bars")
    own = {c: search.variant_oos_results(bars[c], variants, search_run.sleeves[c], initial=SLEEVE_USDT,
                                         cost_scale=cost_scale) for c in COINS}
    return {v.name: pool({c: own[c][v.name] for c in COINS}) for v in variants}


# --- 4. Random benchmark (U2) ---------------------------------------------------------------------

def _spells(union):
    """Edges (first row of each spell, and the total) and state of the spells of a 0/1 path."""
    edges = np.r_[0, np.flatnonzero(np.diff(union) != 0) + 1, len(union)]
    return edges, union[edges[:-1]]


def union_spells(exposures) -> dict:
    """Number of in-market and out-of-market spells of the union (at least one coin long)."""
    union = np.maximum.reduce([np.asarray(e, dtype=float) for e in by_coin(exposures, "exposures").values()])
    _, states = _spells(union)
    return {"in_market": int((states == 1).sum()), "out_of_market": int((states == 0).sum())}


def shuffle_union(exposures, rng) -> dict:
    """Random positions that move **both coins together** (U2).

    ``exposures``: ``{coin: 0/1 array}`` on the same days. The history is cut into the spells of the union: in-market
    (at least one coin long) and out-of-market (both flat). The in-market spells are shuffled among themselves and the
    out-of-market ones among themselves, then laid out alternately from the same first state, exactly as
    ``long_flat.shuffle_spells`` does with one coin, and with the same draws of ``rng`` (so the union of the result is
    ``shuffle_spells(union, rng)``). An in-market spell moves as a block, with what each coin does on each of its days.

    It keeps each coin's days long and round trips, the days both are long and the effective round trips: in-market
    spells are always separated by at least one flat day, so no round trip is cut, joined or moved against another.
    """
    paths = np.column_stack([np.asarray(e, dtype=float) for e in by_coin(exposures, "exposures").values()])
    edges, states = _spells(paths.max(axis=1))
    order = np.empty(len(states), dtype=np.int64)
    for state in (1.0, 0.0):                                   # the order of the draws of long_flat.shuffle_spells
        which = np.flatnonzero(states == state)
        rng.shuffle(which)
        order[states == state] = which
    rows = np.concatenate([np.arange(edges[s], edges[s + 1]) for s in order])
    return {c: paths[rows, i] for i, c in enumerate(COINS)}


def shuffle_each_coin(exposures, rng) -> dict:
    """Each coin's own spells shuffled alone (``long_flat.shuffle_spells``), BTC first. Informative only (U2): the luck
    of one coin offsets the luck of the other, so the random results are too narrow."""
    return {c: shuffle_spells(e, rng) for c, e in by_coin(exposures, "exposures").items()}


def random_results(bars, result, start, end, *, n_strategies, n_reps, seed, cost_scale=1.0, shuffle=shuffle_union):
    """Yield ``(rep, j, PooledResult)``: random accounts with the positions of ``result`` shuffled by ``shuffle``, on
    the same window and costs, from one ``np.random.default_rng(seed)`` (the order of ``report.random_exposures``).
    If a coin has no bar on a day, a change that falls there waits for its next bar (U18)."""
    report._check_seed(seed)
    bars = by_coin(bars, "bars")
    rng = np.random.default_rng(seed)
    exposures = {c: result.daily[f"executed_{c}"].to_numpy(dtype=float) for c in COINS}
    days = {c: result.sleeves[c].daily.index for c in COINS}
    where = {c: result.daily.index.get_indexer(days[c]) for c in COINS}
    for i in range(n_reps):
        for j in range(n_strategies):
            paths = shuffle(exposures, rng)
            targets = {c: report._target_from_exposure(bars[c], end, days[c], paths[c][where[c]]) for c in COINS}
            yield i, j, run_positions(bars, targets, start, end, cost_scale=cost_scale)


# --- 5. Kill switch on the pooled account (U10, sensitivity) --------------------------------------

def kill_switch_curve(bars, targets, start, end, *, cost_scale=1.0) -> dict:
    """``kill_switch.kill_switch_curve`` on the sum of the sleeves: the trigger reads the pooled equity and closes both
    coins. Same output, plus ``exits_by_coin``: for each coin its first sale after the trigger (``time``, ``price``,
    ``caused_by_switch``; None if nothing was sold). ``exit_time`` is the last of those sales, when the account is out
    of the market, and ``exit_price`` is None (two prices)."""
    bars, targets = by_coin(bars, "bars"), by_coin(targets, "targets")

    def run_with(trigger):
        legs = targets if trigger is None else {
            c: t.astype(float).where(t.index <= trigger, 0.0) for c, t in targets.items()}
        return run_positions(bars, legs, start, end, cost_scale=cost_scale)
    out = kill_switch.curve_from_runs(run_with, initial=report.INITIAL_USDT)
    if not out["triggered"] or out["exit_reason"] == kill_switch.EXIT_LAST_ROW:
        return out

    def sales(result, coin):
        t = result.sleeves[coin].trades
        return t[t["side"] == "sell"]
    exits = {}
    for c in COINS:
        after = sales(out["result"], c)
        after = after[after["time"] > out["trigger_time"]]
        own = set(sales(out["result_without"], c)["time"])
        exits[c] = ({"time": None, "price": None, "caused_by_switch": False} if after.empty else
                    {"time": after["time"].iloc[0], "price": float(after["price"].iloc[0]),
                     "caused_by_switch": after["time"].iloc[0] not in own})
    times = [e["time"] for e in exits.values() if e["time"] is not None]
    out.update(exits_by_coin=exits, exit_time=max(times) if times else None, exit_price=None,
               exit_caused_by_switch=any(e["caused_by_switch"] for e in exits.values()))
    return out


# --- 6. The report --------------------------------------------------------------------------------

@dataclass
class PooledAccount:
    """The pooled account ``report._evaluate`` grades (the methods of ``report._SingleAccount``)."""
    bars: dict
    targets: dict
    start: pd.Timestamp
    end: pd.Timestamp
    intra = False

    def results(self, cost_scale) -> dict:
        """The strategy; 500 + 500 bought and held; the fixed SMA(20) on each sleeve (U10)."""
        return {"strategy": run_positions(self.bars, self.targets, self.start, self.end, cost_scale=cost_scale),
                "buy & hold": run_rule(self.bars, report._bh_rule, self.start, self.end, cost_scale=cost_scale),
                "SMA(20) fixed": run_rule(self.bars, report._sma20_rule, self.start, self.end, cost_scale=cost_scale)}

    def agreement(self, strat, other) -> float:
        """% of days on which **every** coin has the same position in both accounts (6.a, informative)."""
        cols = [f"executed_{c}" for c in COINS]
        return float(100 * np.mean((strat.daily[cols].to_numpy() == other.daily[cols].to_numpy()).all(axis=1)))

    def random_results(self, strat, *, n_strategies, n_reps, seed, cost_scale):
        return random_results(self.bars, strat, self.start, self.end, n_strategies=n_strategies, n_reps=n_reps,
                              seed=seed, cost_scale=cost_scale)

    def kill_switch(self, cost_scale) -> dict:
        return kill_switch_curve(self.bars, self.targets, self.start, self.end, cost_scale=cost_scale)

    def round_trips_n5(self, strat) -> int:
        """N5 reads the **effective** round trips (PC2)."""
        return effective_round_trips(holding_intervals(strat))["effective"]


@dataclass
class PooledSearch:
    """What ``report._search_report`` needs from two coins (the methods of ``report._SingleSearch``)."""
    bars: dict
    bar_size = "1d"
    intra = False

    def check_inputs(self) -> None:
        for c in COINS:
            backtest._check_bars(self.bars[c])

    def check_cover(self, end) -> None:
        for c in COINS:
            search.check_bars_cover(self.bars[c], end)

    def warmups(self, variants, end) -> tuple:
        """Per coin, as one coin; the first common day is the later of the two."""
        warm, longest, first_ok = {}, 0, None
        for c in COINS:
            w, n, first = report._SingleSearch(self.bars[c]).warmups(variants, end)
            warm.update({f"{c} {name}": value for name, value in w.items()})
            longest, first_ok = max(longest, n), first if first_ok is None else max(first_ok, first)
        return warm, longest, first_ok

    def run_search(self, variants, folds, end, **kw) -> PooledSearchRun:
        return run_search(self.bars, variants, folds, end, **kw)

    def variant_results(self, variants, search_run, *, cost_scale) -> dict:
        return variant_results(self.bars, variants, search_run, cost_scale=cost_scale)

    def run_target(self, targets, start, end, *, cost_scale) -> PooledResult:
        return run_positions(self.bars, targets, start, end, cost_scale=cost_scale)

    def account(self, targets, start, end) -> PooledAccount:
        return PooledAccount(self.bars, targets, start, end)

    def window(self, strat, warm, longest) -> dict:
        days = self.bars[COINS[0]].index.union(self.bars[COINS[1]].index)
        return report._window(strat, pd.DataFrame(index=days), warm, longest)


def build_pooled_report(bars, variants, test_periods, *, train_start, seeds, n_trials_after, counter_is_floor,
                        purge_days=21, label_horizon_days=None, rolling_years=2, sharpe_threshold=None,
                        dsr_threshold=0.95, percentile_threshold=95, n_reps=1_000, name="pooled search",
                        now=None) -> report.ProtocolReport:
    """``report.build_search_report`` on the pooled account of BTC and ETH (protocol 12.2; U1, U2, U10, U16, U17).

    Same arguments and same output, with ``bars`` = ``{"BTC": bars, "ETH": bars}`` (1d; each coin with its own extra
    columns). Both run the same code (``report._search_report``), so every metric, the costs × 2, V (a), V (b), the
    DSR, the effective N, the optimism, the rolling sensitivity, the percentiles, "mixed", the best year and the kill
    switch are those of the **sum of the two sleeves**. What differs: the variant is chosen on the sum (``run_search``),
    the random benchmarks move both coins together (``shuffle_union``), the benchmarks are 500 + 500, and N5 reads the
    effective round trips (the table's "Round trips" column is gross: both coins). ``exposure`` is the share of the
    time with at least one coin long.

    ``report.pooled`` adds: ``round_trips`` (``effective_round_trips`` of the run), ``union_spells``,
    ``random_each_coin`` (informative: each coin shuffled alone, N = the variants, main seed, costs × 1),
    ``per_coin`` (informative, U11) and ``markdown``. Criteria, verdict and label: ``verdict.criteria_from_report`` and
    ``verdict.verdict`` as with one coin, and ``phase_label_inputs`` of this module.
    """
    bars = by_coin(bars, "bars")
    rep = report._search_report(
        PooledSearch(bars), variants, test_periods, train_start=train_start, seeds=seeds, n_trials_after=n_trials_after,
        counter_is_floor=counter_is_floor, purge_days=purge_days, label_horizon_days=label_horizon_days,
        rolling_years=rolling_years, sharpe_threshold=sharpe_threshold, dsr_threshold=dsr_threshold,
        percentile_threshold=percentile_threshold, n_reps=n_reps, initial=report.INITIAL_USDT, name=name, now=now)
    strat, st = rep.base["results"]["strategy"], rep.settings
    sims, _ = report.sharpe_pairs(
        random_results(bars, strat, rep.window["start"], rep.window["end"], n_strategies=st["n_variants"],
                       n_reps=n_reps, seed=st["main seed"], shuffle=shuffle_each_coin),
        n_strategies=st["n_variants"], n_reps=n_reps)
    best, sr = report.max_of_n(sims), rep.base["rows"]["strategy"]["sharpe"]
    rep.pooled = {
        "coins": COINS, "sleeve_usdt": SLEEVE_USDT,
        "round_trips": effective_round_trips(holding_intervals(strat)),
        "union_spells": union_spells({c: strat.daily[f"executed_{c}"] for c in COINS}),
        "random_each_coin": {"N": st["n_variants"], "n_reps": n_reps, "seed": st["main seed"],
                             "percentile": report.percentile_below(sr, best),
                             "threshold_sharpe": report.threshold_value(best, percentile_threshold)},
        "per_coin": pd.DataFrame({c: {"round trips": len(report.round_trips(s)),
                                      "exposure (%)": report._exposure_pct(s),
                                      "final balance (USDT, from 500)": float(s.daily["equity_usdt"].iloc[-1]),
                                      "missing days": s.meta["gap_days"]}
                                  for c, s in strat.sleeves.items()}).T.rename_axis("coin")}
    rep.pooled["markdown"] = _markdown(rep.pooled)
    rep.settings.update({"coins (PC2 order)": ", ".join(COINS), "sleeves": f"{SLEEVE_USDT:g} USDT each, never rebalanced"})
    rep.notes += ["Pooled account (12.2): every number is computed on the sum of the two sleeves; returns come from the "
                  "sum, not from an average of the sleeves' returns (U16).",
                  "The table's round trips are gross (both coins); its exposure is the time with at least one coin long."]
    return rep


def _markdown(p) -> list:
    rt, sp, rnd = p["round_trips"], p["union_spells"], p["random_each_coin"]
    gross = " + ".join(f"{n} {c}" for c, n in rt["gross"].items())
    table = p["per_coin"].map(lambda x: f"{x:,.2f}".removesuffix(".00"))
    return ["### Pooled account (12.2)", "",
            f"- Round trips: gross {gross}; effective {rt['effective']} (PC2: the ones N5 reads); ETH round trips that "
            f"count 0: {len(rt['not_counted']['ETH'])}",
            f"- In-market spells of the union (at least one coin long): {sp['in_market']}; out-of-market spells: "
            f"{sp['out_of_market']}. The random benchmarks shuffle these spells; with few of them the percentile says little (U2)",
            f"- Informative, each coin shuffled alone (max of N random, N = {rnd['N']}, seed {rnd['seed']}, "
            f"{rnd['n_reps']:,} runs): percentile {rnd['percentile']:.1f}; Sharpe at the threshold "
            f"{rnd['threshold_sharpe']:.3f}. Never an input of the label (U2)", "",
            "Per coin, informative only (U11):", "", report._md_table(table), ""]


# --- 7. Phase label and criterion (iv) ------------------------------------------------------------

def _pct_max_n(rep, bars, n, *, n_reps=None) -> float:
    """``verdict._pct_max_n`` with the union shuffled: the strategy's percentile against the max of ``n``."""
    st = rep.settings
    reps = st["n_reps"] if n_reps is None else n_reps
    sims, _ = report.sharpe_pairs(
        random_results(bars, rep.base["results"]["strategy"], rep.window["start"], rep.window["end"],
                       n_strategies=int(n), n_reps=reps, seed=st["seeds"][0]), n_strategies=int(n), n_reps=reps)
    return report.percentile_below(rep.base["rows"]["strategy"]["sharpe"], report.max_of_n(sims))


def phase_label_inputs(rep, bars, *, n_final, n_reps=None, benchmark=verdict.BUY_AND_HOLD) -> dict:
    """``verdict.phase_label_inputs`` of a pooled report: with ``n_final`` above the report's counter, the DSR and the
    percentile are recomputed on the pooled account, the percentile with both coins moving together. ``benchmark``: the row of
    the report that 8.4.c compares with, also a pooled account."""
    if rep.pooled is None:
        raise ValueError("not a pooled report: use verdict.phase_label_inputs")
    return verdict.phase_label_inputs(rep, by_coin(bars, "bars"), n_final=n_final, n_reps=n_reps, pct_max_n=_pct_max_n,
                                      benchmark=benchmark)


def benchmark_oos(bars, benchmarks, test_periods, *, train_start, purge_days, label_horizon_days) -> dict:
    """``f81_ridge.benchmark_oos`` on the pooled account: B1-B5 refitted per fold **and per coin**, out of sample at
    costs × 1 and × 2. Same output, ready for ``f81_ridge.criterion_iv(report, benchmarks)`` (U9, U10)."""
    bars = by_coin(bars, "bars")
    folds, end = search.check_folds(test_periods)
    run = run_search(bars, benchmarks, folds, end, train_start=train_start, purge_days=purge_days,
                     label_horizon_days=label_horizon_days)
    res1 = variant_results(bars, benchmarks, run, cost_scale=1.0)
    res2 = variant_results(bars, benchmarks, run, cost_scale=2.0)
    return {"results_x1": res1, "results_x2": res2, "table": f81_ridge.benchmark_table(res1, res2), "run": run}


# --- 8. Preflight: positions only (U7, U8, U18) ---------------------------------------------------

def _gates(gross, estimate, days) -> dict:
    """Gates (b) and (c) of one variant. ``gross``: round trips per coin, all of them (they all pay costs, U8);
    ``estimate``: the effective number gate (b) reads."""
    c_coin = {c: phase6_preflight.gate_c(gross[c], days) for c in COINS}
    return {"oos_days": days, **{f"gross_{c}": float(gross[c]) for c in COINS}, "effective": math.floor(estimate),
            "b": phase6_preflight.gate_b(estimate, days),
            **{f"cost_pct_{c}": phase6_preflight.annual_cost_pct(gross[c], days) for c in COINS},
            **{f"c_{c}": ok for c, ok in c_coin.items()}, "c": all(c_coin.values())}


def preflight(signals, start, end) -> pd.DataFrame:
    """Gates (b) and (c) of every variant from its signals on ``[start, end)``: one row per variant, both always
    computed. Positions only, never prices or returns.

    ``signals``: ``{variant: {"BTC": signal, "ETH": signal}}`` in the card's order. Columns: ``oos_days``,
    ``gross_<coin>``, ``effective`` (PC2), ``eth_count_0`` (ETH round trips that count 0), ``b`` (≥ 730 days and ≥ 30
    effective), ``cost_pct_<coin>`` and ``c_<coin>`` (annual cost ≤ 25 %, with **all** the round trips of that coin),
    ``c`` (both coins pass). An undefined position inside the window raises before anything is returned (U18).
    """
    if not isinstance(signals, dict) or not signals:
        raise ValueError("signals must be a non-empty dict {variant: {coin: signal}}")
    signals = {name: by_coin(s, f"variant {name!r}") for name, s in signals.items()}
    counts = {}
    for name, pair in signals.items():
        for c, s in pair.items():
            assert_no_holdout(s, require_dev=True)
            counts[name, c] = preflight_counts(s, start, end)
            if counts[name, c]["nan_days"]:
                raise ValueError(f"variant {name!r}, {c}: undefined position inside the test window: a set-up error, "
                                 "nothing is counted (U18)")
    rows = {}
    for name, pair in signals.items():
        trips = effective_round_trips({c: signal_intervals(s, start, end) for c, s in pair.items()})
        if trips["gross"] != {c: counts[name, c]["round_trips"] for c in COINS}:
            raise AssertionError(f"variant {name!r}: two ways of counting the round trips disagree")
        row = _gates(trips["gross"], trips["effective"], counts[name, FIRST]["oos_days"])
        rows[name] = {**row, "eth_count_0": len(trips["not_counted"]["ETH"])}
    return pd.DataFrame(rows).T.rename_axis("variant")


def weekly_decisions(index, start, end) -> int:
    """F8.1 decisions on 1d bars whose position is executed in ``[start, end)``: Sunday bars that exist, executed at the
    open of the next existing bar (308 in 2020-01-01 → 2025-11-30, card 26). Dates only."""
    idx = pd.DatetimeIndex(index)
    assert_no_holdout(idx, require_dev=True)
    start, end = backtest._date(start, "start"), backtest._date(end, "end")
    sunday = idx[:-1].day_of_week == f81_ridge.SUNDAY
    return int((sunday & (idx[1:] >= start) & (idx[1:] < end)).sum())


def preflight_f81(indexes, variants, start, end) -> pd.DataFrame:
    """The table of ``preflight`` for F8.1, from the ASSUMED switching rate 0.25 (plan D14): the same for every variant.

    Round trips of a coin = decisions × 0.25 / 2, unrounded for the cost gate. Gate (b) uses **the BTC estimate alone**
    (ETH adds 0): there are no intervals to compare, and this is the least PC2 can give (U7). ``eth_count_0`` is NaN.
    ``indexes``: ``{coin: the index of its bars}``; ``variants``: names.
    """
    indexes = by_coin(indexes, "indexes")
    start, end = backtest._date(start, "start"), backtest._date(end, "end")
    gross = {c: phase6_preflight.proxy_round_trips(weekly_decisions(indexes[c], start, end)) for c in COINS}
    row = {**_gates(gross, gross[FIRST], int((end - start).days)), "eth_count_0": np.nan}
    return pd.DataFrame({name: row for name in variants}).T.rename_axis("variant")


def route(table, *, data_gate=True) -> dict:
    """The status and route of a plan B card from its preflight ``table``: decided per card, no variant is dropped.

    Every variant passes (b) and (c) → "run", "M6". Any (c) fails → "not run — cost gate"; otherwise any (b) fails →
    "not run — N5 by design" (the order of ``phase6_preflight.card_route``). Both are "out of plan B": no redesign and
    no 1h bars (U15). ``data_gate=False`` (the ETH funding gate failed; card 34 only) → "not run — data gate", whatever
    the table says; the table may then be None.
    """
    if not data_gate:
        return {"run_status": verdict.NOT_RUN_DATA, "route": OUT_ROUTE, "failed_b": [], "failed_c": []}
    out = phase6_preflight.card_route({name: (bool(r["b"]), bool(r["c"])) for name, r in table.iterrows()})
    return {**out, "route": RUN_ROUTE if out["run_status"] == verdict.RUN else OUT_ROUTE}
