"""Power map of Phase 7, M1: how often an invented market with a known edge would be labelled "indications".

Rules: ``experiments/phase-7-plan.md`` section 4 and the decisions MP1-MP20 of
``experiments/phase-7-m1-decisions.md``. Every price here is invented: no file in ``data/`` is read.

What lives here (each docstring names its decision):

- **Calibration** (MP2, MP5, MP13): ``calibrate`` turns the time in the market p and the target Sharpe into the
  daily means m1 / m0, the noise sigma and the mean spell lengths, and checks the three equations of MP2.
- **Seeds** (MP14): ``market_seeds``.
- **One market** (MP1, MP3-MP5): ``draw_position``, ``draw_returns``, ``make_bars``, ``draw_market``.
- **Fast random strategies** (MP8): ``draw_lengths``, ``fast_accounts``, ``fast_random_sharpes``. The only part
  not computed by the engine; tests compare it with ``report.random_sharpes`` and ``backtest.run_positions``.
- **Grading one market** (MP7, MP9-MP11, MP15): ``grade_market``, with the engine (``src/backtest.py``,
  ``src/report.py``) and ``verdict.phase_label`` itself; a near tie is decided by the engine (MP9).
- **Summary** (MP18, MP19): ``wilson``, ``budget``, ``summarize``, ``LIMITS``.
- **Timing helpers** of ``scripts/run_power_map.py --time``: ``peak_memory_mb``, ``grade_task_timed``.
- **Run specification**: ``MarketSpec``, ``Scenario``, ``RunSpec``, ``REFERENCE`` (S0-S4) and ``grade_task``
  (one scenario and one market, the unit of work of ``scripts/run_power_map.py``).

Times in UTC. Money in USDT.
"""

from __future__ import annotations

import math
import os
import time
from dataclasses import dataclass

import numpy as np
import pandas as pd

from src import backtest, report
from src import verdict as vd
from src.costs import SPOT, TAKER, per_side_parts

ROOT_SEED = 20261221                 # plan section 4; MP14
DAYS_PER_YEAR = report.DAYS_PER_YEAR  # 365 (protocol 3.1.c)
INITIAL = report.INITIAL_USDT        # 1,000 USDT (protocol 3.1.f)
LOSS_FLOOR = -0.99                   # MP4: a simple daily return below -99 % is set to -99 %
T_DF = 5                             # MP3: Student t with 5 degrees of freedom
TAILS = ("t5", "normal")
GROUP_PATHS = 3_000                  # paths of random strategies computed together (memory only, MP8)
NEAR_TIE = 1e-6                      # MP9: shift of every maximum
WILSON_Z = 1.959964                  # MP18
CALIBRATION_TOL = 1e-12              # the three equations of MP2 hold to this (absolute)
PLACEHOLDER = "placeholder (MP10): always fails"
CONDITIONS = ("n5_met", "dsr_min ≥ 0.80", "pct_max_N ≥ 90", "sharpe_costs_x2 > 0", "not mixed",
              "sharpe_ex_best_year > 0")   # rule 3 of D10, the names of verdict.phase_label
LIMITS = ("One rule without a search; daily positions, while the range card uses 4h bars; constant volatility, "
          "no skew, no memory in the returns. P describes this invented market, not BTC.")   # MP19, as written


# --- 1. Run specification --------------------------------------------------------------------------

@dataclass(frozen=True)
class MarketSpec:
    """The fixed inputs of every invented market (MP1, MP2; plan section 4, "Reference market").

    ``history_days``: daily bars before ``start`` (MP1: the map uses the minimum, 1, which the engine needs to
    decide the first position; tests that call ``report.build_report`` need 20 for its SMA(20) warm-up). They are
    flat at ``initial_price`` and draw no random numbers, so they never change the market."""
    start: str = "2020-01-01"
    end: str = "2025-11-30"
    bh_sharpe: float = 1.007
    vol: float = 0.61
    round_trips: int = 60
    cost: float = 0.0010
    initial_price: float = 100.0
    history_days: int = 1

    @property
    def start_ts(self) -> pd.Timestamp:
        return pd.Timestamp(self.start, tz="UTC")

    @property
    def end_ts(self) -> pd.Timestamp:
        return pd.Timestamp(self.end, tz="UTC")

    @property
    def n_days(self) -> int:
        """Daily returns of the window: ``end - start`` in days (MP1: 2,160)."""
        return int((self.end_ts - self.start_ts).days)


@dataclass(frozen=True)
class Scenario:
    """One scenario of MP12. ``sharpe`` None = no edge (MP13). ``n_trials``: the N of the DSR and of the maximum of
    N random, the first one is the main one. ``skip`` (MP15): do not simulate the random strategies when the label
    with a percentile of 100 is not "indications". ``index`` is the s of the seeds (MP14)."""
    name: str
    index: int
    p: float
    sharpe: float | None
    tails: str
    n_trials: tuple
    skip: bool


@dataclass(frozen=True)
class RunSpec:
    """Everything a run needs: the market, the scenarios (the reference one first), the number of markets and of
    repetitions, the root seed and the reference (scenario, N) that gives P."""
    market: MarketSpec
    scenarios: tuple
    n_markets: int
    n_reps: int
    root_seed: int
    reference: tuple                  # (scenario name, N)
    group: int = GROUP_PATHS


SCENARIOS = (
    Scenario("S0", 0, 0.50, 1.5, "t5", (69, 65, 80), skip=False),      # reference (gives P); N 65 and 80 informative
    Scenario("S1", 1, 0.50, None, "t5", (69,), skip=True),             # no edge (MP13)
    Scenario("S2", 2, 0.25, 1.5, "t5", (69,), skip=True),
    Scenario("S3", 3, 0.75, 1.5, "t5", (69,), skip=True),
    Scenario("S4", 4, 0.50, 1.5, "normal", (69,), skip=True),
)
REFERENCE = RunSpec(MarketSpec(), SCENARIOS, n_markets=2_000, n_reps=1_000, root_seed=ROOT_SEED,
                    reference=("S0", 69))


# --- 2. Calibration (MP2, MP5, MP13) ---------------------------------------------------------------

@dataclass(frozen=True)
class Calibration:
    """Daily inputs of a market: means m1 (in the market) and m0 (out), noise sigma, mean spell lengths ``mean_in``
    = p·C and ``mean_out`` = (1 - p)·C with C = (T - 1) / (round trips - p) (MP5), and the true annual Sharpe of
    buy and hold (before costs) and of the rule (after the flat cost k of MP2)."""
    p: float
    m1: float
    m0: float
    sigma: float
    mean_in: float
    mean_out: float
    bh_sharpe: float
    bh_vol: float
    rule_sharpe: float


def _rule_sharpe(p, m1, sigma, k):
    """MP2, equation 3: (p·m1 - k) / sqrt(p(σ² + m1²) - (p·m1)²) × √365."""
    return (p * m1 - k) / math.sqrt(p * (sigma ** 2 + m1 ** 2) - (p * m1) ** 2) * math.sqrt(DAYS_PER_YEAR)


def calibrate(p, sharpe, market: MarketSpec = MarketSpec()) -> Calibration:
    """m1, m0, sigma and the spell lengths of MP2 and MP5 (MP13 when ``sharpe`` is None).

    With T = ``market.n_days``, S = vol / √365, μ = bh_sharpe × vol / 365 and k = 2 × round trips × cost / T, the
    unknowns solve (1) p·m1 + (1 - p)·m0 = μ, (2) σ² + p(1 - p)(m1 - m0)² = S² and (3) the rule's Sharpe of
    ``_rule_sharpe`` = ``sharpe``. Writing d = m1 - m0, (1) gives m1 = μ + (1 - p)d and m0 = μ - p·d, (2) gives σ²,
    and (3) squared is a quadratic in d; the root kept has d > 0, σ² > 0 and p·m1 - k > 0 (the square adds the
    other sign). No edge (MP13): m1 = m0 = μ and σ = S. Every equation is checked to ``CALIBRATION_TOL``
    (absolute), and a root that is not unique raises ``ValueError``."""
    if not 0 < p < 1:
        raise ValueError("p must be between 0 and 1")
    t, n_rt = market.n_days, market.round_trips
    s = market.vol / math.sqrt(DAYS_PER_YEAR)
    mu = market.bh_sharpe * market.vol / DAYS_PER_YEAR
    k = 2 * n_rt * market.cost / t
    c = (t - 1) / (n_rt - p)
    mean_in, mean_out = p * c, (1 - p) * c
    if mean_in < 1 or mean_out < 1:
        raise ValueError("a mean spell length below 1 day: geometric lengths need a mean of at least 1")
    if sharpe is None:                                                  # MP13
        m1 = m0 = mu
        sigma = s
    else:
        h, q, a0 = float(sharpe), p * (1 - p), p * mu - k
        qa = DAYS_PER_YEAR * q ** 2 - h ** 2 * p * (1 - p) * ((1 - p) ** 2 - p)
        qb = 2 * DAYS_PER_YEAR * a0 * q - 2 * h ** 2 * p * mu * (1 - p) ** 2
        qc = DAYS_PER_YEAR * a0 ** 2 - h ** 2 * p * (s ** 2 + (1 - p) * mu ** 2)
        roots = np.roots([qa, qb, qc])
        ok = []
        for d in roots:
            if abs(d.imag) > 0:
                continue
            d = float(d.real)
            m1, m0 = mu + (1 - p) * d, mu - p * d
            var = s ** 2 - q * d ** 2
            if d > 0 and var > 0 and p * m1 - k > 0:
                ok.append(d)
        if len(ok) != 1:
            raise ValueError(f"MP2 has {len(ok)} admissible roots for p = {p}, Sharpe = {sharpe}")
        d = ok[0]
        for _ in range(3):                                              # Newton polish of equation 3
            def f(x):
                return _rule_sharpe(p, mu + (1 - p) * x, math.sqrt(s ** 2 - q * x ** 2), k) - h
            eps = 1e-9 * d
            d -= f(d) / ((f(d + eps) - f(d - eps)) / (2 * eps))
        m1, m0 = mu + (1 - p) * d, mu - p * d
        sigma = math.sqrt(s ** 2 - q * d ** 2)
    rule = _rule_sharpe(p, m1, sigma, k)
    residuals = [p * m1 + (1 - p) * m0 - mu, sigma ** 2 + p * (1 - p) * (m1 - m0) ** 2 - s ** 2]
    if sharpe is not None:
        residuals.append(rule - sharpe)
    if max(abs(x) for x in residuals) > CALIBRATION_TOL:
        raise ValueError(f"MP2 equations do not hold to {CALIBRATION_TOL}: residuals {residuals}")
    bh = mu / s * math.sqrt(DAYS_PER_YEAR)
    return Calibration(p=p, m1=m1, m0=m0, sigma=sigma, mean_in=mean_in, mean_out=mean_out, bh_sharpe=bh,
                       bh_vol=s * math.sqrt(DAYS_PER_YEAR), rule_sharpe=rule)


# --- 3. Seeds (MP14) ----------------------------------------------------------------------------------

def market_seeds(scenario_index, market_index, root=ROOT_SEED):
    """``(market rng, integer seed of the random strategies)`` of scenario s and market i (MP14).

    ``SeedSequence(root, spawn_key=(s, i))`` split in two with ``spawn(2)``: the first child is the market's own
    stream (``np.random.default_rng``), the second gives one 64-bit integer (``generate_state(1, np.uint64)``),
    the declared seed passed to the random strategies (as ``report.random_exposures``). A scenario or a market
    never changes the numbers of another."""
    ss = np.random.SeedSequence(root, spawn_key=(int(scenario_index), int(market_index)))
    market_ss, strat_ss = ss.spawn(2)
    return np.random.default_rng(market_ss), int(strat_ss.generate_state(1, np.uint64)[0])


# --- 4. One market (MP1, MP3-MP5) -------------------------------------------------------------------

def draw_position(rng, cal: Calibration, n_days) -> np.ndarray:
    """The position of every day, 0 or 1 (MP5), drawn before the returns.

    A two-state chain: the first day is in the market with probability p (``rng.random() < p``); then spells
    alternate, each length ``rng.geometric(1 / mean)`` (at least 1 day), mean ``cal.mean_in`` in the market and
    ``cal.mean_out`` out; the last spell is cut at ``n_days``."""
    out = np.empty(n_days)
    state = 1.0 if rng.random() < cal.p else 0.0
    filled = 0
    while filled < n_days:
        length = int(rng.geometric(1.0 / (cal.mean_in if state == 1.0 else cal.mean_out)))
        out[filled:filled + length] = state
        filled += length
        state = 1.0 - state
    return out


def draw_returns(rng, cal: Calibration, position, tails) -> tuple[np.ndarray, int]:
    """Simple daily returns of the price (MP2-MP4): m1 or m0 by the day's position plus σ × noise, the noise a
    Student t₅ scaled by √(5/3) to variance 1 (``rng.standard_t(5, T)``) or a standard normal
    (``rng.standard_normal(T)``), independent every day. Returns below -99 % are set to -99 % (MP4) and counted:
    ``(returns, n_floored)``."""
    if tails not in TAILS:
        raise ValueError(f"tails must be one of {TAILS}")
    n = len(position)
    if tails == "t5":
        noise = rng.standard_t(T_DF, n) / math.sqrt(T_DF / (T_DF - 2))
    else:
        noise = rng.standard_normal(n)
    r = np.where(np.asarray(position) == 1.0, cal.m1, cal.m0) + cal.sigma * noise
    low = r < LOSS_FLOOR
    return np.where(low, LOSS_FLOOR, r), int(low.sum())


def make_bars(returns, market: MarketSpec = MarketSpec()) -> pd.DataFrame:
    """Daily candles for the engine (MP1): ``history_days`` flat bars before ``start``, then T + 1 opens from
    ``start`` to ``end`` with open[t + 1] = open[t] × (1 + r[t]). The close of a day is the next open (the last
    bar, at ``end``, only gives the last price: close = open); high and low are the larger and the smaller of open
    and close. Index: 00:00 UTC."""
    r = np.asarray(returns, dtype=float)
    if len(r) != market.n_days:
        raise ValueError(f"need {market.n_days} returns, got {len(r)}")
    if market.history_days < 1:
        raise ValueError("the engine needs at least one bar before start (history_days >= 1)")
    opens = market.initial_price * np.r_[np.ones(market.history_days), np.cumprod(np.r_[1.0, 1.0 + r])]
    idx = pd.date_range(market.start_ts - pd.Timedelta(days=market.history_days), market.end_ts, freq="D")
    close = np.r_[opens[1:], opens[-1]]
    return pd.DataFrame({"open": opens, "high": np.maximum(opens, close), "low": np.minimum(opens, close),
                         "close": close}, index=idx)


def target_from_position(bars, position, market: MarketSpec = MarketSpec()) -> pd.Series:
    """The target decided at each close that makes ``position`` the executed position of the window: the target of
    the bar before day d is the position of d (protocol 2.1.e); 0 on every other bar."""
    target = pd.Series(0.0, index=bars.index)
    first = bars.index.get_loc(market.start_ts) - 1
    target.iloc[first:first + len(position)] = np.asarray(position, dtype=float)
    return target


@dataclass(frozen=True)
class Market:
    """One invented market: candles, the target and executed position, the returns of the window, the number of
    days floored at -99 % (MP4) and the integer seed of its random strategies (MP14)."""
    bars: pd.DataFrame
    target: pd.Series
    position: np.ndarray
    returns: np.ndarray
    n_floored: int
    strategy_seed: int


def draw_market(scenario: Scenario, market_index, *, market: MarketSpec = MarketSpec(), root=ROOT_SEED) -> Market:
    """Market i of a scenario (MP1, MP3-MP5, MP14): position first, then returns, from the market's own stream."""
    rng, seed = market_seeds(scenario.index, market_index, root)
    cal = calibrate(scenario.p, scenario.sharpe, market)
    pos = draw_position(rng, cal, market.n_days)
    r, n_floor = draw_returns(rng, cal, pos, scenario.tails)
    bars = make_bars(r, market)
    return Market(bars=bars, target=target_from_position(bars, pos, market), position=pos, returns=r,
                  n_floored=n_floor, strategy_seed=seed)


# --- 5. Fast random strategies (MP8) -----------------------------------------------------------------

def spell_structure(position) -> tuple[np.ndarray, np.ndarray]:
    """``(lengths, states)`` of the spells of a 0/1 position, as ``long_flat.shuffle_spells`` splits it."""
    x = np.asarray(position, dtype=float)
    edges = np.r_[0, np.flatnonzero(np.diff(x) != 0) + 1, len(x)]
    return np.diff(edges), x[edges[:-1]]


def draw_lengths(ones, zeros, states, n_paths, rng) -> np.ndarray:
    """Spell lengths of ``n_paths`` random paths, shape (n_paths, spells): the same ``rng.shuffle`` calls, in the
    same order, as ``long_flat.shuffle_spells`` (long lengths, then flat lengths), one path after another (MP8)."""
    a, b = np.tile(ones, (n_paths, 1)), np.tile(zeros, (n_paths, 1))
    for x, y in zip(a, b):
        rng.shuffle(x)
        rng.shuffle(y)
    out = np.empty((n_paths, len(states)), np.int64)
    out[:, states == 1], out[:, states == 0] = a, b
    return out


def side_cost(notional, cost_scale=1.0) -> np.ndarray:
    """Cost of one side as a fraction of the notional, for an array of notionals: the engine's model
    (``costs.per_side_parts(notional, SPOT, TAKER)``, fee + spread and impact + stress), every part times
    ``cost_scale`` and summed in the same order as ``backtest._make_cost`` and ``long_flat.run_long_flat``."""
    parts = per_side_parts(np.asarray(notional, dtype=float), SPOT, TAKER)
    total = 0.0
    for v in parts.values():
        total = total + np.asarray(v) * cost_scale
    return total


def fast_accounts(price, lengths, states, *, cost_scale=1.0, initial=INITIAL) -> tuple[np.ndarray, np.ndarray]:
    """Annual Sharpe and final balance of many long/flat accounts at once, spell by spell (MP8).

    ``price``: the T + 1 opens of the window; ``lengths``: (paths, spells) spell lengths summing to T; ``states``:
    the state of each spell (the same for every path). The accounting is the engine's (``long_flat.run_long_flat``
    and ``close_at_end``): a buy at open[a] with equity E has notional N = min(E, E / (1 + c(E))), pays N·c(N) and
    keeps the cash E - N - N·c(N); a sale at open[b] pays c on its proceeds; the last spell, if long, is sold at the
    last open and charged on the last day. Daily return = equity / previous equity - 1, flat days 0; Sharpe =
    mean / std (ddof 1) × √365 over the T days.

    Days inside a spell (not the day of the buy, not the last day of a forced exit) are summed with cumulative sums.
    Their exact return is r_j / (1 + u_j), u_j = h / p_j, h = cash / quantity (the cash left after the buy, fixed
    for the spell); it is expanded to second order in u, so the error is O(u³). u is small because the cash left is
    a difference of two costs, but it grows as 1 / price inside a spell (h is fixed, p_j moves). Dropping the u
    terms (u = 0) leaves a gap of about 1e-8 in Sharpe when the balance is between 10,000 and 1,000,000 USDT; the
    first-order term closes it. The u² terms are below double precision on every case tried, so no test can check
    them."""
    price = np.asarray(price, dtype=float)
    lengths = np.asarray(lengths, dtype=np.int64)
    states = np.asarray(states, dtype=float)
    r = price[1:] / price[:-1] - 1
    t = len(r)
    if lengths.ndim != 2 or lengths.shape[1] != len(states) or (lengths.sum(axis=1) != t).any():
        raise ValueError("lengths must be (paths, spells) and every path must cover the T days")
    pj = price[:-1]

    def cs(x):
        return np.r_[0.0, np.cumsum(x)]
    c1, c2 = cs(r), cs(r * r)
    g1, g2 = cs(r / pj), cs(r / pj ** 2)
    h1, h2 = cs(r * r / pj), cs(r * r / pj ** 2)
    ends = np.cumsum(lengths, axis=1)
    starts = ends - lengths
    n, k_last = lengths.shape[0], lengths.shape[1] - 1
    eq, s1, s2 = np.full(n, float(initial)), np.zeros(n), np.zeros(n)
    for k in np.flatnonzero(states == 1):
        a, b = starts[:, k], ends[:, k]
        notional = np.minimum(eq, eq / (1 + side_cost(eq, cost_scale)))
        cash = eq - notional - notional * side_cost(notional, cost_scale)
        qty = notional / price[a]
        hh = cash / qty
        forced = k == k_last
        lo = a + 1
        hi = np.maximum(b - 1 if forced else b, lo)                  # inside days: [a + 1, hi)
        mid1 = (c1[hi] - c1[lo]) - hh * (g1[hi] - g1[lo]) + hh ** 2 * (g2[hi] - g2[lo])
        mid2 = (c2[hi] - c2[lo]) - 2 * hh * (h1[hi] - h1[lo]) + 3 * hh ** 2 * (h2[hi] - h2[lo])
        first = (cash + qty * price[np.minimum(a + 1, t)]) / eq - 1   # the day of the buy (unused: 1-day forced)
        value = qty * price[b]
        before = cash + value
        after = before - value * side_cost(value, cost_scale)
        if not forced:                                                # sold at the open of day b, a flat day
            out = after / before - 1
            s1 += first + mid1 + out
            s2 += first ** 2 + mid2 + out ** 2
        else:                                                         # forced exit, charged on the last day
            one = (b - a) == 1
            prev = np.where(one, eq, cash + qty * price[np.maximum(b - 1, a)])
            last = after / prev - 1
            s1 += np.where(one, last, first + mid1 + last)
            s2 += np.where(one, last ** 2, first ** 2 + mid2 + last ** 2)
        eq = after
    mean = s1 / t
    var = (s2 - t * mean ** 2) / (t - 1)
    return mean / np.sqrt(var) * math.sqrt(DAYS_PER_YEAR), eq


def fast_random_sharpes(price, position, *, n_strategies, n_reps, seed, cost_scale=1.0,
                        group=GROUP_PATHS) -> tuple[np.ndarray, np.ndarray]:
    """Annual Sharpe and final balance of ``n_reps`` × ``n_strategies`` random strategies with the spells of
    ``position``, shape (n_reps, n_strategies): the numbers of ``report.random_sharpes`` (MP8).

    One ``np.random.default_rng(seed)``; paths in the order of ``report.random_exposures`` (repetition by repetition,
    strategy by strategy), computed ``group`` paths at a time (memory only: the paths do not change with it)."""
    if isinstance(seed, bool) or not isinstance(seed, (int, np.integer)):
        raise ValueError(f"seed must be an int, got {seed!r}")
    if int(group) < 1:
        raise ValueError("group must be >= 1")
    rng = np.random.default_rng(seed)
    lengths, states = spell_structure(position)
    ones, zeros = lengths[states == 1].copy(), lengths[states == 0].copy()
    total = int(n_reps) * int(n_strategies)
    sr, eq = np.empty(total), np.empty(total)
    for g0 in range(0, total, int(group)):
        g1 = min(total, g0 + int(group))
        paths = draw_lengths(ones, zeros, states, g1 - g0, rng)
        sr[g0:g1], eq[g0:g1] = fast_accounts(price, paths, states, cost_scale=cost_scale)
    return sr.reshape(n_reps, n_strategies), eq.reshape(n_reps, n_strategies)


# --- 6. Grading (MP7, MP9-MP11, MP15) ----------------------------------------------------------------

def placeholder_verdict(n5, mixed) -> vd.Verdict:
    """The verdict ``phase_label`` needs (MP10): one placeholder criterion that always fails, so the outcome is
    "refuted" (or "inconclusive" by N5) and rule 2 ("pass") is impossible."""
    crit = vd.Criterion(PLACEHOLDER, False, 0.0, {}, no_sensitivities=True)
    return vd.verdict([crit], n5=n5, mixed=bool(mixed))


def label_of(*, n5, mixed, n_final, dsr_min, pct_max_n, sharpe_costs_x2, sharpe_ex_best_year) -> dict:
    """``verdict.phase_label`` on the placeholder verdict (MP10): "indications" exactly when the six numeric
    conditions of rule 3 hold; "not evaluable" when N5 is not met. The study is closed, so it asks for the rule of protocol
    v1.3 by name (BK15 of ``experiments/phase-8-m2-decisions.md``): 8.4.c does not apply and its results stay the same."""
    return vd.phase_label(run_status=vd.RUN, verdict=placeholder_verdict(n5, mixed),
                          n5_met=not n5["inconclusive_forced"], n_final=n_final, dsr_min=dsr_min,
                          pct_max_n=pct_max_n, sharpe_costs_x2=sharpe_costs_x2,
                          sharpe_ex_best_year=sharpe_ex_best_year, rule="1.3")


def percentile_decision(sharpe, maxima, threshold=vd.INDICATIONS_PCT, shift=NEAR_TIE) -> dict:
    """Percentile of ``sharpe`` against the maxima (``report.percentile_below``) and the near tie of MP9: True if
    moving every maximum by ± ``shift`` changes whether the percentile reaches ``threshold``."""
    m = np.asarray(maxima, dtype=float)
    pct = report.percentile_below(sharpe, m)
    up, down = report.percentile_below(sharpe, m + shift), report.percentile_below(sharpe, m - shift)
    return {"pct": pct, "pct_maxima_up": up, "pct_maxima_down": down,
            "near_tie": bool((up >= threshold) != (down >= threshold))}


def _finite(name, x):
    """MP11: an error or a NaN stops the run; it is never a rejection."""
    a = np.asarray(x, dtype=float)
    if not np.isfinite(a).all():
        raise FloatingPointError(f"{name} is not finite (MP11: the run stops)")


def grade_market(mk: Market, *, n_trials, n_reps, skip=False, market: MarketSpec = MarketSpec(),
                 group=GROUP_PATHS) -> list:
    """Grade one market (MP7, MP9-MP11, MP15): one dict per N of ``n_trials``.

    Engine: the strategy at costs × 1 and × 2 (``backtest.run_positions``) and buy and hold (``backtest.run`` with
    the report's rule), on the same window; annual Sharpe (``report.annual_sharpe``), "mixed" against buy and hold
    (``report.is_mixed``, plan TC9), Sharpe without the best year (``report.sharpe_ex_best_year``), N5
    (``report.min_sample_check``) and the DSR (``report.dsr_block``, N = each N, a floor counter). The only fast
    part is the maximum of N random (``fast_random_sharpes``, seed ``mk.strategy_seed``, costs × 1). Near tie
    (MP9): the maxima of that N are computed again by the engine (``report.random_sharpes`` on the same candles,
    executed position, window, N, repetitions and seed, costs × 1: the same paths), and that percentile decides.
    The row keeps ``near_tie``, the fast percentile (``pct_fast``) and the deciding one (``pct``). Accepted = the
    label of ``label_of`` is "indications" (MP10). ``skip`` (MP15): when even a percentile of 100 does not give
    "indications", the random strategies are not simulated and the market is not accepted."""
    start, end = market.start_ts, market.end_ts
    target = {"spot": mk.target}
    strat = backtest.run_positions(mk.bars, target, start, end, initial=INITIAL)
    strat_x2 = backtest.run_positions(mk.bars, target, start, end, initial=INITIAL, cost_scale=2.0)
    bh = backtest.run(mk.bars, report._bh_rule, start, end, initial=INITIAL)
    expo = strat.bars["executed_position"].to_numpy(dtype=float)
    if not np.array_equal(expo, mk.position):
        raise AssertionError("the engine's executed position is not the market's position")
    sr, sr_x2, sr_bh = report.annual_sharpe(strat), report.annual_sharpe(strat_x2), report.annual_sharpe(bh)
    final, final_bh = float(strat.daily["equity_usdt"].iloc[-1]), float(bh.daily["equity_usdt"].iloc[-1])
    mixed = report.is_mixed(sr, sr_bh, final, final_bh)
    ex = report.sharpe_ex_best_year(strat)
    n5 = report.min_sample_check(report.test_days(strat), len(report.round_trips(strat)))
    for name, x in (("sharpe", sr), ("sharpe_costs_x2", sr_x2), ("sharpe_bh", sr_bh), ("final", final),
                    ("final_bh", final_bh), ("sharpe_ex_best_year", ex["sharpe_ex_best_year"])):
        _finite(name, x)
    price = mk.bars.loc[start:end, "open"].to_numpy(dtype=float)
    rows = []
    for n in n_trials:
        dsr = float(report.dsr_block(strat, n_trials_after=int(n), counter_is_floor=True)["dsr_min"])
        _finite("dsr_min", dsr)
        common = dict(n5=n5, mixed=mixed, n_final=int(n), dsr_min=dsr, sharpe_costs_x2=sr_x2,
                      sharpe_ex_best_year=ex["sharpe_ex_best_year"])
        best = label_of(pct_max_n=100.0, **common)["label"]
        row = {"n_trials": int(n), "strategy_seed": mk.strategy_seed, "sharpe": sr, "sharpe_costs_x2": sr_x2,
               "sharpe_bh": sr_bh, "final_usdt": final, "final_bh_usdt": final_bh, "mixed": bool(mixed),
               "sharpe_ex_best_year": float(ex["sharpe_ex_best_year"]), "best_year": int(ex["best_year"]),
               "n_test_days": n5["n_test_days"], "n_round_trips": n5["n_round_trips"],
               "n5_met": not n5["inconclusive_forced"], "dsr_min": dsr, "time_in_market": float(mk.position.mean()),
               "n_floored": mk.n_floored}
        if skip and best != "indications":
            row.update(skipped=True, pct=None, pct_fast=None, pct_maxima_up=None, pct_maxima_down=None,
                       near_tie=False, label=best, accepted=False)
        else:
            seed = mk.strategy_seed
            sims, _ = fast_random_sharpes(price, mk.position, n_strategies=int(n), n_reps=n_reps, seed=seed,
                                          cost_scale=1.0, group=group)
            maxima = report.max_of_n(sims)
            _finite("maxima of N random", maxima)
            dec = percentile_decision(sr, maxima)
            pct = dec["pct"]
            if dec["near_tie"]:                                         # MP9: the engine decides
                engine = report.random_sharpes(mk.bars, strat.bars["executed_position"], start, end,
                                               n_strategies=int(n), n_reps=n_reps, seed=seed, cost_scale=1.0)
                engine_maxima = report.max_of_n(engine)
                _finite("maxima of N random (engine)", engine_maxima)
                pct = report.percentile_below(sr, engine_maxima)
            label = label_of(pct_max_n=pct, **common)["label"]
            row.update(skipped=False, strategy_seed=seed, pct=pct, pct_fast=dec["pct"],
                       pct_maxima_up=dec["pct_maxima_up"], pct_maxima_down=dec["pct_maxima_down"],
                       near_tie=dec["near_tie"], label=label, accepted=bool(label == "indications"))
        row.update(conditions(row))
        rows.append(row)
    return rows


def conditions(row) -> dict:
    """The six conditions of rule 3 for the table of MP18 (None when the percentile was not simulated, MP15)."""
    pct = row.get("pct")
    return {CONDITIONS[0]: bool(row["n5_met"]), CONDITIONS[1]: bool(row["dsr_min"] >= vd.INDICATIONS_DSR),
            CONDITIONS[2]: None if pct is None else bool(pct >= vd.INDICATIONS_PCT),
            CONDITIONS[3]: bool(row["sharpe_costs_x2"] > 0), CONDITIONS[4]: not row["mixed"],
            CONDITIONS[5]: bool(row["sharpe_ex_best_year"] > 0)}


def grade_task(task) -> list:
    """One unit of work of the launcher: ``(spec, scenario name, market index)`` → the rows of that market, each with
    ``scenario`` and ``market``. A module-level function, so that worker processes can import it (Windows)."""
    spec, name, i = task
    sc = next(s for s in spec.scenarios if s.name == name)
    mk = draw_market(sc, i, market=spec.market, root=spec.root_seed)
    rows = grade_market(mk, n_trials=sc.n_trials, n_reps=spec.n_reps, skip=sc.skip, market=spec.market,
                        group=spec.group)
    return [{"scenario": name, "market": int(i), **row} for row in rows]


def peak_memory_mb(_=None) -> float | None:
    """Peak memory of this process in MB, with the standard library only: ``PeakWorkingSetSize`` of
    ``GetProcessMemoryInfo`` on Windows, ``ru_maxrss`` elsewhere; None if neither works. The argument is ignored
    (so that ``ProcessPoolExecutor.map`` can call it to start the worker processes)."""
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes

            class Counters(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                            ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                            ("PeakPagefileUsage", ctypes.c_size_t)]
            c = Counters()
            c.cb = ctypes.sizeof(c)
            kernel32, psapi = ctypes.windll.kernel32, ctypes.windll.psapi
            kernel32.GetCurrentProcess.restype = wintypes.HANDLE       # a 64-bit pseudo-handle, not an int
            psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
            if not psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(c), c.cb):
                return None
            return c.PeakWorkingSetSize / 2 ** 20
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 10
    except Exception:                                   # timing only: never stops anything
        return None


def grade_task_timed(task) -> tuple[list, float, float | None]:
    """``grade_task`` with its wall time in seconds and the process's peak memory (``--time`` of the launcher)."""
    t = time.perf_counter()
    rows = grade_task(task)
    return rows, time.perf_counter() - t, peak_memory_mb()


# --- 7. Summary (MP18) ----------------------------------------------------------------------------

def wilson(k, n, z=WILSON_Z) -> tuple[float, float, float]:
    """``(P, low, high)``: the share k / n and its Wilson score interval, z = 1.959964 (95 %)."""
    if n < 1 or not 0 <= k <= n:
        raise ValueError("need 0 <= k <= n and n >= 1")
    p = k / n
    den = 1 + z ** 2 / n
    centre = (p + z ** 2 / (2 * n)) / den
    half = z / den * math.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2))
    return p, max(0.0, centre - half), min(1.0, centre + half)


def budget(p, low, high) -> int:
    """Attempts allowed (plan section 4): 4 if P ≥ 50 %, 2 if 20 % ≤ P < 50 %, 1 if P < 20 %. If the interval
    contains 50 % or 20 % (an end that touches it counts, MP18), the smaller of the two budgets on each side
    applies."""
    out = 4 if p >= 0.5 else 2 if p >= 0.2 else 1
    if low <= 0.5 <= high:
        out = min(out, 2)
    if low <= 0.2 <= high:
        out = min(out, 1)
    return out


def summarize(rows, spec: RunSpec) -> dict:
    """The summary of MP18 from the rows of every market: per scenario and N, the accepted share with its Wilson
    interval, near ties (MP9), skipped markets (MP15), floored days (MP4) and the pass rate of each condition of
    rule 3; for the reference (scenario, N), P, its interval and the budget; and the limits of MP19.

    Every (scenario, N) of ``spec`` must have exactly ``spec.n_markets`` rows, for the distinct markets
    0 … n_markets - 1, and there must be no other (scenario, N): a missing, repeated or unknown market raises
    ``ValueError``."""
    df = pd.DataFrame(rows)
    want = {(sc.name, int(n)) for sc in spec.scenarios for n in sc.n_trials}
    have = set(zip(df["scenario"], df["n_trials"].astype(int))) if len(df) else set()
    if have != want:
        raise ValueError(f"(scenario, N) groups {sorted(have)} are not those of the specification {sorted(want)}")
    for (name, n), g in df.groupby(["scenario", "n_trials"], sort=False):
        if len(g) != spec.n_markets or sorted(g["market"].astype(int)) != list(range(spec.n_markets)):
            raise ValueError(f"{name} N={int(n)}: the markets are not exactly 0 … {spec.n_markets - 1}")
    out = {}
    for (name, n), g in df.groupby(["scenario", "n_trials"], sort=False):
        k, m = int(g["accepted"].sum()), len(g)
        p, lo, hi = wilson(k, m)
        cond = {}
        for c in CONDITIONS:
            vals = g[c].dropna().astype(bool)
            cond[c] = {"pass": int(vals.sum()), "of": int(len(vals))}
        out[f"{name} N={int(n)}"] = {
            "scenario": name, "n_trials": int(n), "markets": m, "accepted": k, "share": p,
            "wilson_95": [lo, hi], "near_ties": int(g["near_tie"].sum()), "skipped": int(g["skipped"].sum()),
            "labels": {str(a): int(b) for a, b in g["label"].value_counts().items()},
            "floored_days": int(g.drop_duplicates("market")["n_floored"].sum()), "conditions": cond}
    ref = out[f"{spec.reference[0]} N={spec.reference[1]}"]
    p, (lo, hi) = ref["share"], ref["wilson_95"]
    return {"P": p, "P_wilson_95": [lo, hi], "budget": budget(p, lo, hi), "reference": list(spec.reference),
            "wilson_z": WILSON_Z, "by_scenario": out, "limits": LIMITS}
