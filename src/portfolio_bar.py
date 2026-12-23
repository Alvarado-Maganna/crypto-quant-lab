"""Phase 8, M0a: the portfolio bar study (``experiments/phase-8-m0a-decisions.md``, P1-P12).

Synthetic data only: invented markets of 7 assets, no real price, return or funding series. 0 trials, no verdict.

What is here, item by item:

- P1 ``draw_world``: daily excess returns (cash earns 0), 238 months of 21 days, Student t(5) noise scaled to
  variance 1 and multiplied by the Cholesky factor of ``CORR``; every return below -99 % is set to -99 % right
  after it is drawn (addendum 1, A3, ``floor_returns``).
- P2 ``WORLDS`` and ``monthly_sharpe`` / ``regime_multiplier``: the 8 kinds of world, numbered 0-7 in that order.
- P3 ``rule_weights``: 12-month log-sum signal at each month end, base weight 1/7, volatility cap at 10 %.
- P4 ``monthly_costs`` / ``daily_returns``: 0.29 % of every absolute change of weight, on the month's first day.
- P5 ``basket_weights``: 1/7 each, always held, same cost rule.
- P6 ``switch_months``: months in which the set of held assets changes.
- P7 ``evaluate_world``: the five common conditions (sample, DSR, circular shifts, costs x 2, best year).
- P8 ``evaluate_world``: form (a), form (b) (circular block bootstrap of months), and the two informative forms.
- P9 ``choose_form``: the mechanical choice, in whole worlds (addendum 1, A1).
- P10 ``world_rng`` / ``N_WORLDS``: sizes and seeds.
- P11 ``alarm_table``.
- P12 ``summarize``.

Readings of the decisions that the text does not fix by itself are listed in ``OPEN_POINTS``. All of them are
confirmed by addendum 1 (A4); none of them was chosen after seeing a result (no result exists).
"""

from __future__ import annotations

import math

import numpy as np

from src.metrics import (deflated_sharpe, max_drawdown, moments, resample_indices, sharpe,
                         sharpe_standard_error)
from src.power_map import wilson
from src.report import percentile_below

# --- P1. Invented market ---------------------------------------------------------------------------------

N_ASSETS = 7
DAYS_PER_MONTH = 21
DAYS_PER_YEAR = 252
N_MONTHS = 238                       # 12 of warm-up + 226 graded
WARMUP = 12
T_GRADED = N_MONTHS - WARMUP         # T = 226
VOLS = np.array([18, 19, 23, 24, 7, 17, 18], dtype=float) / 100     # annual, ASSUMED


def _corr() -> np.ndarray:
    c = np.eye(N_ASSETS)
    equity = range(4)
    for i in equity:
        for j in equity:
            if i != j:
                c[i, j] = 0.75
        c[i, 4] = c[4, i] = -0.20
        c[i, 5] = c[5, i] = 0.10
        c[i, 6] = c[6, i] = 0.35
    c[4, 5] = c[5, 4] = 0.20
    c[4, 6] = c[6, 4] = -0.15
    c[5, 6] = c[6, 5] = 0.35
    return c


CORR = _corr()                       # ASSUMED
CHOL = np.linalg.cholesky(CORR)      # lower triangular: CHOL @ CHOL.T == CORR
T_DOF = 5
T_SCALE = math.sqrt((T_DOF - 2) / T_DOF)     # Student t(5) has variance 5/3; this scales it to 1

# --- P2. Worlds ------------------------------------------------------------------------------------------

WORLDS = {                           # mean annual Sharpe per asset, drift amplitude, volatility regimes
    "N1": {"mean": 0.0, "amp": 0.0, "regimes": False},
    "N2": {"mean": 0.3, "amp": 0.0, "regimes": False},
    "N3": {"mean": 0.6, "amp": 0.0, "regimes": False},
    "N4": {"mean": 0.3, "amp": 0.0, "regimes": True},
    "S1": {"mean": 0.3, "amp": 0.3, "regimes": False},
    "S2": {"mean": 0.3, "amp": 0.5, "regimes": False},
    "S3": {"mean": 0.3, "amp": 0.7, "regimes": False},
    "S4": {"mean": 0.3, "amp": 1.0, "regimes": False},
}
WORLD_TYPES = tuple(WORLDS)          # type number = position in this tuple (P10)
NO_SKILL = ("N1", "N2", "N3", "N4")
REFERENCE = "S3"
P_REDRAW = 1 / 18                    # S worlds: each month the sign is drawn again with this probability
TURBULENT, CALM = 1.6, 0.7
REGIME_NORM = math.sqrt(0.25 * TURBULENT ** 2 + 0.75 * CALM ** 2)
P_TURB_TO_CALM, P_CALM_TO_TURB, P_FIRST_TURB = 1 / 6, 1 / 18, 1 / 4

# --- P3. Rule, P4. Costs ---------------------------------------------------------------------------------

LOOKBACK_MONTHS = 12
VOL_MONTHS = 3
VOL_CAP = 0.10
COST_RATE = 0.0029

# --- P6-P8. Conditions and forms -------------------------------------------------------------------------

MIN_YEARS = 10
MIN_SWITCH_MONTHS = 30
DSR_MIN = 0.80
DSR_N_TRIALS = 13
PERCENTILE_MIN = 90.0
SHIFTS = tuple(range(12, T_GRADED - 13 + 1))      # 12, 13, ..., T - 13: 202 shifts
YEAR_BLOCKS = 18                                  # blocks of 12 months; the last 10 months are left out
BOOT_BLOCK_MONTHS = 3
BOOT_N = 500
BOOT_SHARE_MIN = 0.80

FORMS = ("a", "b")                                # compared (P8)
INFO_FORMS = ("none", "not_mixed")                # for information only (P8)
CONDITIONS = ("p6", "dsr", "percentile", "costs_x2", "ex_best_year")

# --- P9, P10 ---------------------------------------------------------------------------------------------

FALSE_PASS_MAX_PCT = 5                            # 100 * k <= 5 * n (addendum 1, A1)
TIE_MARGIN_PCT = 1                                # tie if 100 * |k_a - k_b| < 1 * n (addendum 1, A1)
ROOT_SEED = 20261224
N_WORLDS = {"N1": 10_000, "N2": 10_000, "N3": 10_000, "N4": 10_000,
            "S1": 4_000, "S2": 4_000, "S3": 4_000, "S4": 4_000}

# --- P11 -------------------------------------------------------------------------------------------------

ALARM_VOLS = (0.08, 0.10, 0.12, 0.15, 0.20)
ALARM_SHARPES = (0.3, 0.5, 0.8)
ALARM_NOISES = ("normal", "t5")                   # noise type number = position in this tuple
ALARM_ACCOUNTS = 20_000
ALARM_DAYS = 10 * DAYS_PER_YEAR
ALARM_DRAWDOWN = 0.30
ALARM_SEED_TAG = 100

RETURN_FLOOR = -0.99                              # addendum 1, A3

OPEN_POINTS = {                                   # every entry: confirmed, addendum 1 (A4)
    "O1": "Confirmed, addendum 1. P7.3 direction of the shift: the weights of month m are applied at month (m + s) "
          "mod T (np.roll by +s). The set 12..T-13 is not symmetric, so the other direction is a different set.",
    "O2": "Confirmed, addendum 1. P7.3 'every shift pays the total cost of the original table': each month's cost "
          "moves with its weights (the cost vector is rolled by the same s). The total is the original one.",
    "O3": "Confirmed, addendum 1. P7.5 'best year': the block of 12 months with the highest compounded return "
          "(prod(1 + r) - 1), as report.sharpe_ex_best_year does; a tie goes to the earliest block.",
    "O4": "Confirmed, addendum 1. P6 the first graded month is compared with an all-cash month before it (as P4's "
          "'first purchase included'), so holding any asset in it counts as a change.",
    "O5": "Confirmed, addendum 1. P7.2 sharpe_variance of the DSR: V (b) = (daily SE of the strategy's Sharpe)^2, "
          "the protocol's rule for a single variant (5.3.e); skewness and RAW kurtosis of metrics.moments.",
    "O6": "Confirmed, addendum 1. P8 'not mixed' (informative): opposite signs of (Sharpe strategy - Sharpe basket) "
          "and of (final balance strategy - final balance basket), balances compounded from the excess returns, "
          "basket not mixed with cash. A zero difference is not a sign.",
    "O7": "Confirmed, addendum 1. P12 'share of time in the market': share of graded months with at least one asset "
          "held; the mean total weight (mean over graded months of the sum of the 7 weights) is reported next to it.",
    "O8": "Confirmed, addendum 1. P4 no cost is charged for leaving at the end of the graded period; the cost is "
          "subtracted from the first day's return of the month.",
    "O9": "Confirmed, addendum 1. P10 order of draws in a world's stream: the sign or regime path (S worlds, N4), "
          "then the noise (Student t, shape days x assets), then the 500 bootstrap samples "
          "(metrics.resample_indices).",
    "O10": "Confirmed, addendum 1. P2 S worlds: the signs of month 1 are drawn at random; the redraw with "
           "probability 1/18 is checked from month 2 on. N4: the first month is turbulent with probability 1/4, then"
           " transitions.",
    "O11": "Confirmed, addendum 1. P8 (b): a bootstrap sample in which the strategy or the basket has sigma 0 counts"
           " as 'difference not > 0'. P7: a strategy with an undefined Sharpe (sigma 0) is not accepted: it fails "
           "every condition that needs its Sharpe. An undefined shift Sharpe counts as 'not below' the strategy and "
           "stays in the denominator. The number of undefined Sharpe values, of the strategy and of the shifts, is "
           "reported per world type.",
    "O12": "Confirmed, addendum 1. P11: 'touch' is drawdown <= -30 %; noise types numbered 0 normal, 1 t5; equity "
           "compounds simple daily returns from 1.",
    "percentile": "Confirmed, addendum 1. P7.3 percentile: share of shift Sharpes strictly below the strategy's "
                  "(protocol, section 6; report.percentile_below).",
}


# =========================================================================================================
# P1, P2, P10: one world
# =========================================================================================================

def world_rng(type_index: int, world_index: int, root: int = ROOT_SEED) -> np.random.Generator:
    """P10: the world's own stream, ``SeedSequence([root, world type, world index])``."""
    return np.random.default_rng(np.random.SeedSequence([root, int(type_index), int(world_index)]))


def monthly_sharpe(kind: str, rng: np.random.Generator, n_months: int = N_MONTHS) -> np.ndarray:
    """P2: annual Sharpe of each asset in each month, shape ``(n_months, 7)``. N worlds: constant (no timing
    skill). S worlds: mean + amplitude or mean - amplitude, sign random at start and redrawn with p = 1/18."""
    w = WORLDS[kind]
    if w["amp"] == 0:
        return np.full((n_months, N_ASSETS), w["mean"])
    sign = np.empty((n_months, N_ASSETS))
    sign[0] = np.where(rng.random(N_ASSETS) < 0.5, 1.0, -1.0)
    redraw = rng.random((n_months - 1, N_ASSETS)) < P_REDRAW
    new = np.where(rng.random((n_months - 1, N_ASSETS)) < 0.5, 1.0, -1.0)
    for m in range(1, n_months):
        sign[m] = np.where(redraw[m - 1], new[m - 1], sign[m - 1])
    return w["mean"] + w["amp"] * sign


def regime_multiplier(kind: str, rng: np.random.Generator, n_months: int = N_MONTHS) -> np.ndarray:
    """P2: noise multiplier of each month, common to all assets, shape ``(n_months,)``. 1 without regimes."""
    if not WORLDS[kind]["regimes"]:
        return np.ones(n_months)
    u = rng.random(n_months)
    turb = np.empty(n_months, dtype=bool)
    turb[0] = u[0] < P_FIRST_TURB
    for m in range(1, n_months):
        turb[m] = (u[m] >= P_TURB_TO_CALM) if turb[m - 1] else (u[m] < P_CALM_TO_TURB)
    return np.where(turb, TURBULENT, CALM) / REGIME_NORM


def floor_returns(r: np.ndarray) -> tuple[np.ndarray, int]:
    """Addendum 1, A3: every daily asset return below -99 % set to -99 %; returns ``(floored, number changed)``."""
    r = np.asarray(r, dtype=float)
    low = r < RETURN_FLOOR
    return np.where(low, RETURN_FLOOR, r), int(low.sum())


def draw_world(kind: str, rng: np.random.Generator, n_months: int = N_MONTHS) -> tuple[np.ndarray, int]:
    """P1: ``(daily excess returns, number of asset-days floored)``, returns of shape ``(n_months * 21, 7)``.

    drift of asset k in month m = Sharpe[m, k] x vol[k] / 252 per day; noise = t(5) x sqrt(3/5) (variance 1),
    correlated with the Cholesky factor, x vol[k] / sqrt(252), x the month's regime multiplier. Right after the
    draw, before any other use, returns below -99 % are set to -99 % (addendum 1, A3)."""
    sr = monthly_sharpe(kind, rng, n_months)
    mult = regime_multiplier(kind, rng, n_months)
    n_days = n_months * DAYS_PER_MONTH
    z = rng.standard_t(T_DOF, size=(n_days, N_ASSETS)) * T_SCALE
    noise = z @ CHOL.T
    drift = np.repeat(sr * VOLS / DAYS_PER_YEAR, DAYS_PER_MONTH, axis=0)
    scale = np.repeat(mult, DAYS_PER_MONTH)[:, None] * (VOLS / math.sqrt(DAYS_PER_YEAR))
    return floor_returns(drift + noise * scale)


# =========================================================================================================
# P3-P6: rule, basket, costs, daily returns
# =========================================================================================================

def by_month(r_daily: np.ndarray) -> np.ndarray:
    """Daily ``(n_months * 21, k)`` -> ``(n_months, 21, k)``."""
    return np.asarray(r_daily, dtype=float).reshape(-1, DAYS_PER_MONTH, r_daily.shape[-1])


def rule_weights(r_daily: np.ndarray, warmup: int = WARMUP) -> tuple[np.ndarray, np.ndarray]:
    """P3: ``(weights, held)`` of the graded months, shapes ``(n_months - warmup, 7)``.

    The weights of month m are decided at the end of month m - 1 with months m - 12 .. m - 1 only: held if the
    sum of log(1 + r) over those 12 months is > 0; base weight 1/7; then all weights x min(1, 10 % / vol), vol =
    std (ddof 0) x sqrt(252) of the daily returns of the base weights over months m - 3 .. m - 1 (factor 1 if
    vol is 0)."""
    rm = by_month(r_daily)
    n_months = rm.shape[0]
    if warmup < LOOKBACK_MONTHS:
        raise ValueError("the warm-up must cover the 12-month signal")
    log_month = np.log1p(rm).sum(axis=1)                     # (n_months, 7)
    n = n_months - warmup
    weights, held = np.zeros((n, N_ASSETS)), np.zeros((n, N_ASSETS), dtype=bool)
    for g, m in enumerate(range(warmup, n_months)):
        h = log_month[m - LOOKBACK_MONTHS:m].sum(axis=0) > 0
        base = h / N_ASSETS
        past = rm[m - VOL_MONTHS:m].reshape(-1, N_ASSETS) @ base
        vol = float(past.std(ddof=0)) * math.sqrt(DAYS_PER_YEAR)
        factor = 1.0 if vol == 0 else min(1.0, VOL_CAP / vol)
        weights[g], held[g] = base * factor, h
    return weights, held


def basket_weights(n: int = T_GRADED) -> np.ndarray:
    """P5: 1/7 each, always held."""
    return np.full((n, N_ASSETS), 1 / N_ASSETS)


def monthly_costs(weights: np.ndarray, rate: float = COST_RATE) -> np.ndarray:
    """P4: ``rate`` x sum of |change of weight| per month; the month before the first is all cash."""
    w = np.asarray(weights, dtype=float)
    prev = np.vstack([np.zeros((1, w.shape[1])), w[:-1]])
    return rate * np.abs(w - prev).sum(axis=1)


def daily_returns(weights: np.ndarray, r_graded: np.ndarray, costs: np.ndarray) -> np.ndarray:
    """Daily excess return of a weight table: weights constant within the month (drift ignored), the rest in
    cash at 0, the month's cost subtracted on its first day. Shape ``(n * 21,)``."""
    rm = by_month(r_graded)
    out = np.einsum("mdk,mk->md", rm, weights)
    out[:, 0] -= costs
    return out.ravel()


def switch_months(held: np.ndarray) -> int:
    """P6: number of months in which some asset enters or leaves (several in one month count once; a change of
    the cap does not count: only the held set is read). The month before the first is all cash."""
    h = np.asarray(held, dtype=bool)
    prev = np.vstack([np.zeros((1, h.shape[1]), dtype=bool), h[:-1]])
    return int(np.any(h != prev, axis=1).sum())


# =========================================================================================================
# Sharpe from monthly sums (exact algebra, used for the shifts and the bootstrap)
# =========================================================================================================

class MonthSums:
    """Per graded month: sum of daily returns of each asset ``s1`` (T, 7), sum of products ``s2`` (T, 7, 7) and
    the first day's returns ``first`` (T, 7). With them, any weight table with any monthly cost gives the sum and
    the sum of squares of its daily returns without building the series."""

    def __init__(self, r_graded: np.ndarray):
        rm = by_month(r_graded)
        self.s1 = rm.sum(axis=1)
        self.s2 = np.einsum("mdk,mdl->mkl", rm, rm)
        self.first = rm[:, 0, :]

    def month_stats(self, weights: np.ndarray, costs: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """``(sum, sum of squares)`` of each month's daily returns; ``weights`` (..., T, 7), ``costs`` (..., T)."""
        s = np.einsum("...mk,mk->...m", weights, self.s1) - costs
        q = (np.einsum("...mk,mkl,...ml->...m", weights, self.s2, weights)
             - 2 * costs * np.einsum("...mk,mk->...m", weights, self.first) + costs ** 2)
        return s, q


def sharpe_from_sums(total, total_sq, n_days) -> np.ndarray:
    """Annual Sharpe (ddof 1, x sqrt(252)) from the sum and the sum of squares of ``n_days`` daily returns; NaN
    when sigma is 0."""
    total, total_sq = np.asarray(total, dtype=float), np.asarray(total_sq, dtype=float)
    var = (total_sq - total ** 2 / n_days) / (n_days - 1)
    with np.errstate(invalid="ignore", divide="ignore"):
        sr = (total / n_days) / np.sqrt(var) * math.sqrt(DAYS_PER_YEAR)
    return np.where(var > 0, sr, np.nan)


def shifted_tables(weights: np.ndarray, costs: np.ndarray, shifts=SHIFTS) -> tuple[np.ndarray, np.ndarray]:
    """P7.3: the whole table moved in a circle by each shift, the 7 columns together (O1), with its costs (O2).
    Shapes ``(len(shifts), T, 7)`` and ``(len(shifts), T)``."""
    w = np.stack([np.roll(weights, s, axis=0) for s in shifts])
    c = np.stack([np.roll(costs, s) for s in shifts])
    return w, c


def safe_sharpe(r: np.ndarray) -> float:
    """``metrics.sharpe`` at 252 days a year; NaN when sigma is 0."""
    try:
        return sharpe(r, DAYS_PER_YEAR)
    except ValueError:
        return float("nan")


def safe_dsr(r: np.ndarray, n_trials: int = DSR_N_TRIALS) -> float:
    """P7.2 with ``src/metrics.py``: daily Sharpe, n = days, skewness and RAW kurtosis, V (b) (O5). NaN if
    undefined (sigma 0 or a negative variance term)."""
    try:
        m = moments(r)
        sr_d = sharpe(r)
        se_d = sharpe_standard_error(r, "psr")
        return deflated_sharpe(sr_d, m["n"], m["skewness"], m["raw kurtosis"], n_trials, se_d ** 2)
    except ValueError:
        return float("nan")


def mean_ex_best_year(r_daily: np.ndarray) -> float:
    """P7.5: mean daily return of the 18 blocks of 12 months without the best one (O3); the last months beyond
    the 18 blocks are left out of this check."""
    days = YEAR_BLOCKS * 12 * DAYS_PER_MONTH
    blocks = np.asarray(r_daily[:days], dtype=float).reshape(YEAR_BLOCKS, -1)
    best = int(np.argmax(np.prod(1 + blocks, axis=1) - 1))     # first occurrence on a tie
    return float(np.delete(blocks, best, axis=0).mean())


def bootstrap_share(sums: MonthSums, w_s, c_s, w_b, c_b, rng, n_boot: int = BOOT_N,
                    block: int = BOOT_BLOCK_MONTHS) -> float:
    """P8 (b): share of ``n_boot`` samples of months (circular blocks of 3, ``metrics.resample_indices``) in which
    Sharpe(strategy) - Sharpe(basket) > 0. Both use the same months in each sample. Undefined counts as not > 0."""
    s_s, q_s = sums.month_stats(w_s, c_s)
    s_b, q_b = sums.month_stats(w_b, c_b)
    n = s_s.size
    idx = np.stack([resample_indices(n, block, rng) for _ in range(n_boot)])
    n_days = n * DAYS_PER_MONTH
    diff = (sharpe_from_sums(s_s[idx].sum(1), q_s[idx].sum(1), n_days)
            - sharpe_from_sums(s_b[idx].sum(1), q_b[idx].sum(1), n_days))
    return float(np.mean(np.nan_to_num(diff, nan=-1.0) > 0))


# =========================================================================================================
# P7, P8: one world, all forms
# =========================================================================================================

def evaluate_returns(r_daily: np.ndarray, rng: np.random.Generator) -> dict:
    """Every number of P6-P8 and P12 for one world's daily returns (warm-up included). ``rng`` is the world's
    stream after the returns (P10), used only by the bootstrap."""
    r_graded = r_daily[WARMUP * DAYS_PER_MONTH:]
    n_months = r_graded.shape[0] // DAYS_PER_MONTH
    w_s, held = rule_weights(r_daily)
    c_s = monthly_costs(w_s)
    w_b = basket_weights(n_months)
    c_b = monthly_costs(w_b)
    r_s = daily_returns(w_s, r_graded, c_s)
    r_b = daily_returns(w_b, r_graded, c_b)
    r_s2 = daily_returns(w_s, r_graded, 2 * c_s)
    sr_s, sr_b, sr_s2 = safe_sharpe(r_s), safe_sharpe(r_b), safe_sharpe(r_s2)
    sums = MonthSums(r_graded)
    ws, cs = shifted_tables(w_s, c_s)
    sh = sharpe_from_sums(*[x.sum(axis=-1) for x in sums.month_stats(ws, cs)], n_months * DAYS_PER_MONTH)
    undefined_shifts = int(np.isnan(sh).sum())            # O11: counted as "not below", reported
    pct = percentile_below(sr_s, sh) if not np.isnan(sr_s) else float("nan")
    switches = switch_months(held)
    dsr = safe_dsr(r_s)
    ex_best = mean_ex_best_year(r_s)
    boot = bootstrap_share(sums, w_s, c_s, w_b, c_b, rng)
    final_s, final_b = float(np.prod(1 + r_s)), float(np.prod(1 + r_b))
    years = n_months / 12
    cond = {
        "p6": years >= MIN_YEARS and switches >= MIN_SWITCH_MONTHS,
        "dsr": bool(dsr >= DSR_MIN),
        "percentile": bool(pct >= PERCENTILE_MIN),
        "costs_x2": bool(sr_s2 > 0),
        "ex_best_year": bool(ex_best > 0),
    }
    common = all(cond.values())
    mixed = bool(np.sign(sr_s - sr_b) * np.sign(final_s - final_b) < 0)
    form = {"a": bool(sr_s > sr_b), "b": bool(boot >= BOOT_SHARE_MIN)}
    label = {"a": common and form["a"], "b": common and form["b"], "none": common,
             "not_mixed": common and not mixed}
    return {
        "sharpe_s": sr_s, "sharpe_b": sr_b, "sharpe_s_x2": sr_s2, "dsr": dsr, "percentile": pct,
        "switch_months": switches, "years": years, "mean_ex_best": ex_best, "boot_share": boot,
        "final_s": final_s, "final_b": final_b, "mixed": mixed,
        "vol_s": float(np.std(r_s, ddof=1) * math.sqrt(DAYS_PER_YEAR)),
        "vol_b": float(np.std(r_b, ddof=1) * math.sqrt(DAYS_PER_YEAR)),
        "mdd_s": max_drawdown(np.concatenate([[1.0], np.cumprod(1 + r_s)])),
        "mdd_b": max_drawdown(np.concatenate([[1.0], np.cumprod(1 + r_b)])),
        "time_in_market": float(held.any(axis=1).mean()),
        "mean_total_weight": float(w_s.sum(axis=1).mean()),          # O7
        "undefined_shift_sharpes": undefined_shifts,                 # O11
        **{f"cond_{k}": v for k, v in cond.items()},
        **{f"form_{k}": v for k, v in form.items()},
        **{f"label_{k}": v for k, v in label.items()},
    }


FIELDS = ("sharpe_s", "sharpe_b", "sharpe_s_x2", "dsr", "percentile", "switch_months", "years", "mean_ex_best",
          "boot_share", "final_s", "final_b", "mixed", "vol_s", "vol_b", "mdd_s", "mdd_b", "time_in_market",
          "mean_total_weight", "undefined_shift_sharpes", "floored_asset_days",
          *(f"cond_{k}" for k in CONDITIONS), *(f"form_{k}" for k in FORMS),
          *(f"label_{k}" for k in (*FORMS, *INFO_FORMS)))


def evaluate_world(kind: str, world_index: int, root: int = ROOT_SEED) -> dict:
    """P10: draw world ``world_index`` of ``kind`` from its own stream and evaluate it."""
    rng = world_rng(WORLD_TYPES.index(kind), world_index, root)
    r, floored = draw_world(kind, rng)
    return evaluate_returns(r, rng) | {"floored_asset_days": floored}       # A3


def run_block(kind: str, indices, root: int = ROOT_SEED) -> dict:
    """``{field: array over indices}`` for worlds ``indices`` of ``kind``."""
    rows = [evaluate_world(kind, i, root) for i in indices]
    return {f: np.array([row[f] for row in rows]) for f in FIELDS}


# =========================================================================================================
# P9, P11, P12
# =========================================================================================================

def _counts(x) -> tuple[int, int]:
    k, n = x["k"], x["n"]
    if not (isinstance(k, (int, np.integer)) and isinstance(n, (int, np.integer))) or n < 1 or not 0 <= k <= n:
        raise ValueError("P9 needs whole counts 0 <= k <= n, n >= 1")
    return int(k), int(n)


def choose_form(acceptance: dict) -> dict:
    """P9, mechanical, in whole worlds (addendum 1, A1). ``acceptance[form][world]`` = ``{"k": worlds labelled
    "indications", "n": worlds}``, for forms "a" and "b" and worlds N1-N4 and S3. A form qualifies if
    ``100 * k <= 5 * n`` in all four N worlds; the forms are tied if ``100 * |k_a - k_b| < n`` in S3."""
    counts = {f: {w: _counts(acceptance[f][w]) for w in (*NO_SKILL, REFERENCE)} for f in FORMS}
    false_pass = {f: {w: counts[f][w][0] / counts[f][w][1] for w in NO_SKILL} for f in FORMS}
    qualify = [f for f in FORMS if all(100 * k <= FALSE_PASS_MAX_PCT * n
                                       for k, n in (counts[f][w] for w in NO_SKILL))]
    s3 = {f: counts[f][REFERENCE][0] / counts[f][REFERENCE][1] for f in FORMS}
    (k_a, n_a), (k_b, n_b) = counts["a"][REFERENCE], counts["b"][REFERENCE]
    if n_a != n_b:
        raise ValueError("P9: both forms are graded on the same S3 worlds")
    if not qualify:
        chosen, reason = None, "neither form has a false-pass rate <= 5 % in all four N worlds: the owner decides"
    elif len(qualify) == 1:
        chosen, reason = qualify[0], f"only form ({qualify[0]}) qualifies"
    elif 100 * abs(k_a - k_b) < TIE_MARGIN_PCT * n_a:
        chosen, reason = "b", "both qualify and their S3 acceptance differs by less than 1 percentage point"
    else:
        chosen = "a" if k_a > k_b else "b"
        reason = f"both qualify and form ({chosen}) accepts more worlds of S3"
    return {"false_pass": false_pass, "qualify": qualify, "s3_acceptance": s3,
            "counts": {f: {w: {"k": k, "n": n} for w, (k, n) in counts[f].items()} for f in FORMS},
            "chosen": chosen, "reason": reason}


def alarm_noise(noise: str, root: int = ROOT_SEED, n_accounts: int = ALARM_ACCOUNTS,
                n_days: int = ALARM_DAYS) -> np.ndarray:
    """P11: the noise of one type, variance 1, shape ``(n_accounts, n_days)``, stream [root, 100, noise type]."""
    rng = np.random.default_rng(np.random.SeedSequence([root, ALARM_SEED_TAG, ALARM_NOISES.index(noise)]))
    if noise == "normal":
        return rng.standard_normal((n_accounts, n_days))
    return rng.standard_t(T_DOF, size=(n_accounts, n_days)) * T_SCALE


def touches_drawdown(z: np.ndarray, vol: float, sr: float, limit: float = ALARM_DRAWDOWN,
                     chunk: int = 2_000) -> np.ndarray:
    """P11: for each account (row of ``z``), whether its equity, from 1 with daily returns sr x vol / 252 +
    vol / sqrt(252) x z, falls to 1 - ``limit`` of its running peak (start included) or below."""
    mu, sd = sr * vol / DAYS_PER_YEAR, vol / math.sqrt(DAYS_PER_YEAR)
    out = np.empty(z.shape[0], dtype=bool)
    for a in range(0, z.shape[0], chunk):
        eq = np.cumprod(1 + mu + sd * z[a:a + chunk], axis=1)
        peak = np.maximum(np.maximum.accumulate(eq, axis=1), 1.0)
        out[a:a + chunk] = (eq / peak - 1 <= -limit).any(axis=1)
    return out


def alarm_table(root: int = ROOT_SEED, n_accounts: int = ALARM_ACCOUNTS, n_days: int = ALARM_DAYS) -> dict:
    """P11: ``{noise: {"vol|sharpe": share of accounts that touch -30 %}}``; the same noise for every cell."""
    table = {}
    for noise in ALARM_NOISES:
        z = alarm_noise(noise, root, n_accounts, n_days)
        table[noise] = {f"{v:g}|{s:g}": float(touches_drawdown(z, v, s).mean())
                        for v in ALARM_VOLS for s in ALARM_SHARPES}
        del z
    return table


def _ci(flags) -> dict:
    flags = np.asarray(flags, dtype=bool)
    p, lo, hi = wilson(int(flags.sum()), flags.size)
    return {"share": p, "low": lo, "high": hi, "k": int(flags.sum()), "n": int(flags.size)}


def summarize(results: dict) -> dict:
    """P12: per world, the tables; then P9 on forms (a) and (b). ``results[kind][field]`` = array over worlds."""
    per_world = {}
    for kind, r in results.items():
        per_world[kind] = {
            "n_worlds": int(len(r["sharpe_s"])),
            "acceptance": {f: _ci(r[f"label_{f}"]) for f in (*FORMS, *INFO_FORMS)},
            "conditions": {c: float(np.mean(r[f"cond_{c}"])) for c in CONDITIONS}
            | {f"form_{f}": float(np.mean(r[f"form_{f}"])) for f in FORMS},
            "mean_sharpe_strategy": float(np.nanmean(r["sharpe_s"])),
            "mean_sharpe_basket": float(np.nanmean(r["sharpe_b"])),
            "switch_months_median": float(np.median(r["switch_months"])),
            "switch_months_p5": float(np.percentile(r["switch_months"], 5)),
            "mean_vol_strategy": float(np.mean(r["vol_s"])),
            "mean_vol_basket": float(np.mean(r["vol_b"])),
            "median_worst_dd_strategy": float(np.median(r["mdd_s"])),
            "median_worst_dd_basket": float(np.median(r["mdd_b"])),
            "mean_time_in_market": float(np.mean(r["time_in_market"])),
            "mean_total_weight": float(np.mean(r["mean_total_weight"])),              # O7
            "undefined_sharpe_strategy": int(np.isnan(r["sharpe_s"]).sum()),          # O11
            "undefined_shift_sharpes": int(np.sum(r["undefined_shift_sharpes"])),     # O11
            "floored_asset_days": int(np.sum(r["floored_asset_days"])),               # A3
        }
    choice = None
    if all(k in per_world for k in (*NO_SKILL, REFERENCE)):
        acc = {f: {k: {x: per_world[k]["acceptance"][f][x] for x in ("k", "n")} for k in per_world} for f in FORMS}
        choice = choose_form(acc)
    return {"per_world": per_world, "p9": choice}


def tables_markdown(summary: dict, alarm: dict) -> str:
    """P12 as Markdown tables, no interpretation."""
    pw = summary["per_world"]
    lines = ["# Phase 8 M0a: portfolio bar, tables (synthetic data, 0 trials)", "",
             "## Acceptance by form (share and Wilson 95 % interval, %)", "",
             "| World | n | (a) | (b) | none (info) | not mixed (info) |", "|---|---|---|---|---|---|"]
    for k, v in pw.items():
        cells = [f"{100 * a['share']:.2f} [{100 * a['low']:.2f}, {100 * a['high']:.2f}]"
                 for a in (v["acceptance"][f] for f in (*FORMS, *INFO_FORMS))]
        lines.append(f"| {k} | {v['n_worlds']} | " + " | ".join(cells) + " |")
    lines += ["", "## Share meeting each condition (%)", "",
              "| World | P6 | DSR | percentile | costs x2 | ex best year | form (a) | form (b) |",
              "|---|---|---|---|---|---|---|---|"]
    for k, v in pw.items():
        c = v["conditions"]
        lines.append(f"| {k} | " + " | ".join(f"{100 * c[x]:.2f}" for x in (*CONDITIONS, "form_a", "form_b"))
                     + " |")
    lines += ["", "## Strategy and basket", "",
              "| World | mean Sharpe strategy | mean Sharpe basket | P6 months median | P6 months p5 | mean vol "
              "strategy | mean vol basket | median worst DD strategy | median worst DD basket | mean time in "
              "market | mean total weight |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, v in pw.items():
        lines.append(f"| {k} | {v['mean_sharpe_strategy']:.3f} | {v['mean_sharpe_basket']:.3f} | "
                     f"{v['switch_months_median']:.1f} | {v['switch_months_p5']:.1f} | "
                     f"{100 * v['mean_vol_strategy']:.2f} % | {100 * v['mean_vol_basket']:.2f} % | "
                     f"{100 * v['median_worst_dd_strategy']:.2f} % | {100 * v['median_worst_dd_basket']:.2f} % | "
                     f"{100 * v['mean_time_in_market']:.2f} % | {100 * v['mean_total_weight']:.2f} % |")
    lines += ["", "## Counts (addendum 1: A3, O11)", "",
              "| World | asset-days floored at -99 % | undefined Sharpe, strategy | undefined Sharpe, shifts |",
              "|---|---|---|---|"]
    for k, v in pw.items():
        lines.append(f"| {k} | {v['floored_asset_days']} | {v['undefined_sharpe_strategy']} | "
                     f"{v['undefined_shift_sharpes']} |")
    p9 = summary["p9"]
    lines += ["", "## P9 (mechanical)", ""]
    if p9 is None:
        lines.append("Not computed: N1-N4 and S3 are not all present.")
    else:
        lines += [f"- Forms that qualify: {', '.join(p9['qualify']) or 'none'}",
                  f"- Chosen: {p9['chosen'] or 'nothing (the owner decides)'}", f"- Rule applied: {p9['reason']}"]
    lines += ["", "## P11: share of accounts that touch a 30 % drawdown within 10 years (%)", ""]
    for noise, cells in alarm.items():
        lines += [f"Noise: {noise}", "", "| vol | " + " | ".join(f"Sharpe {s:g}" for s in ALARM_SHARPES) + " |",
                  "|---|" + "---|" * len(ALARM_SHARPES)]
        for v in ALARM_VOLS:
            lines.append(f"| {100 * v:g} % | " + " | ".join(f"{100 * cells[f'{v:g}|{s:g}']:.2f}"
                                                         for s in ALARM_SHARPES) + " |")
        lines.append("")
    return "\n".join(lines)
