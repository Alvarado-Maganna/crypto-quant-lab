"""Phase 8, M2: the grade of a basket (``experiments/phase-8-m2-decisions.md``, BK11-BK13; protocol 13, PF7-PF11).

It takes the accounts of ``src/basket.py`` and answers one question: does the rule beat the same basket, always held?

- ``grade_basket``: everything measured, in one object. It writes no report.
- ``label_and_verdict``: PF9 alone. A pure function: it receives the conditions already measured and says which ones are met.
- ``label_not_run``: the label when the count made before the run falls short (then nothing is graded).
- The pieces, each one usable alone: ``deflated``, ``mean_without_best_year``, ``bootstrap_share``, ``equal_risk``,
  ``alarm_dates``, ``drawdown_range`` and ``metrics_row``.

Every Sharpe ratio uses daily returns minus the cash return and 252 days. An undefined one is NaN (BK12): it stops
nothing, and every condition that needs it fails, because no comparison with NaN is true.
Nothing here reads a file. The seeds and the N of the DSR have no default: the card gives them.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from src import basket as bk
from src.metrics import (annualize_sharpe, bootstrap_ci, cagr, calmar, deflated_sharpe, max_drawdown, moments, psr,
                         resample_indices, sharpe, sharpe_standard_error, sortino)
from src.report import drawdown_stats, percentile_below, recovery_text
from src.verdict import NOT_RUN_N5, RUN

# PF9: thresholds. The minimums of PF8 (10 years, 30 months) are MIN_YEARS and MIN_CHANGE_MONTHS of src/basket.py.
INDICATIONS_DSR = 0.80
INDICATIONS_PERCENTILE = 90
PASS_DSR = 0.95
PASS_SHARE = 0.95
# PF7: shifts s = 12, ..., T - 13
FIRST_SHIFT = 12
LAST_SHIFT_FROM_END = 13
# PF9: the best block of 12 months, and the bootstrap of "pass"
YEAR_MONTHS = 12
BOOT_BLOCK_MONTHS = 3
BOOT_SAMPLES = 500
# PF0 and PF10
LATER_MIN_YEARS = 10
ALARM_DRAWDOWN = 0.30
ALARM_TOLERANCE = 1e-12             # rounding allowed, so that a fall of exactly 30 % always sounds
# grade_basket: largest difference between the weights received and those of the cap
WEIGHTS_TOLERANCE = 1e-12
# PF11
RANGE_BLOCK_MONTHS = 3
RANGE_SAMPLES = 1_000
RANGE_PERCENTILE = 95
# Protocol 3.3
Z_95 = 1.96
INTERVAL_SAMPLES = 5_000
INTERVAL_BLOCK_DAYS = 20

NO_HIT_RATE = "not applicable"       # the basket is rebalanced every month: a partial round trip has no defined gain
UNDEFINED = float("nan")


# --- What the grade returns -----------------------------------------------------------------------------

@dataclass(frozen=True)
class Measured:
    """The numbers that PF9 reads, and ``mixed``, which is shown and decides nothing. NaN = undefined."""
    change_months: int
    years: float
    dsr: float                       # with the N of the card
    percentile: float                # against the shifts, 0 to 100
    sharpe_x2: float                 # the rule at costs x 2
    mean_without_best_year: float    # daily
    sharpe_rule: float
    sharpe_basket: float
    sharpe_rule_later: float
    sharpe_basket_later: float
    bootstrap_share: float           # 0 to 1
    mixed: bool | None               # None if a Sharpe ratio is undefined


@dataclass(frozen=True)
class Label:
    run_status: str
    label: str                       # "pass", "indications", "nothing" or "not evaluable"
    verdict: str | None              # "confirmed", "refuted" or "inconclusive"; None if it was not run
    text: str
    indications: dict | None         # condition -> met or not; None if it was not run
    passes: dict | None              # the conditions that "pass" adds
    mixed: bool | None


@dataclass(frozen=True)
class YearCheck:
    """The condition "without the best 12 months"."""
    mean: float                      # mean daily excess return of the blocks that stay
    best: int                        # position of the block taken out
    blocks: int
    months_left_over: int            # at the end, out of this condition


@dataclass(frozen=True)
class EqualRisk:
    """Both accounts at the same volatility in one window; each final balance starts from 1,000 USD in that window."""
    mixed_with_cash: str | None      # "rule" or "basket", the more volatile one; None if they are equal
    k: float                         # share of its excess return that the mixed account keeps
    final_rule: float
    final_basket: float


@dataclass(frozen=True)
class DrawdownRange:
    """Worst drawdowns (positive) of the reordered monthly returns."""
    median: float
    p95: float
    real_order: float                # the same measure in the real order; the daily one is deeper
    depths: np.ndarray               # one per reordering
    blocks: int


@dataclass(frozen=True)
class Grade:
    label: Label
    measured: Measured
    accounts: dict                   # "rule", "rule_x2", "basket" and "capped_basket" -> basket.Account
    metrics: dict                    # "rule", "basket" and "capped_basket" -> the row of metrics_row
    n_trials: int
    dsr_by_n: dict                   # N -> DSR; the first one decides, the others are for information
    shift_sharpes: pd.Series         # shift -> Sharpe ratio
    undefined_shifts: int
    year_check: YearCheck
    later_start: pd.Timestamp        # first session of the later window
    later_years: float
    equal_risk: dict                 # "whole" and "later" -> EqualRisk
    alarm: list                      # first date of each episode of the rule
    drawdown_range: DrawdownRange    # of the rule
    # What it was run with
    rate: float                      # cost per side at x 1
    seed_pass: int
    seed_interval: int
    seed_range: int
    first_month: pd.Period           # first graded month
    last_month: pd.Period            # last graded month
    weights_are_capped: bool         # the weights received are those that volatility_cap gives for the markets held


# --- Label and verdict (PF9) ----------------------------------------------------------------------------

def _dsr_text(label: str, dsr: float, n_trials: int) -> str:
    bound = "undefined" if np.isnan(dsr) else f"≤ {dsr:.3f}"                # the counter is a floor (5.3.g)
    return f"{label} (DSR {bound}, N = {n_trials})"


def stricter(percentile: int, least: int) -> int:
    """A percentile that a card asks for: a whole number from ``least``, that of the protocol, to 99. It never loosens a condition."""
    if isinstance(percentile, bool) or not isinstance(percentile, int) or not least <= percentile <= 99:
        raise ValueError(f"the percentile of a card is a whole number from {least} to 99")
    return percentile


def label_and_verdict(m: Measured, *, n_trials: int, percentile: int = INDICATIONS_PERCENTILE) -> Label:
    """Label and verdict of a basket that was run. It measures nothing. ``percentile``: that of the card, if it is stricter (amendment 5)."""
    percentile = stricter(percentile, INDICATIONS_PERCENTILE)
    enough = {f"change months >= {bk.MIN_CHANGE_MONTHS}": m.change_months >= bk.MIN_CHANGE_MONTHS,
              f"years >= {bk.MIN_YEARS}": m.years >= bk.MIN_YEARS}
    indications = {name: bool(met) for name, met in {
        **enough,
        f"DSR >= {INDICATIONS_DSR:.2f}": m.dsr >= INDICATIONS_DSR,
        f"percentile >= {percentile}": m.percentile >= percentile,
        "Sharpe with costs x 2 > 0": m.sharpe_x2 > 0,
        "mean without the best 12 months > 0": m.mean_without_best_year > 0,
        "Sharpe above the basket, whole window": m.sharpe_rule > m.sharpe_basket,
        "Sharpe above the basket, later window": m.sharpe_rule_later > m.sharpe_basket_later}.items()}
    passes = {f"DSR >= {PASS_DSR:.2f}": bool(m.dsr >= PASS_DSR),
              f"bootstrap share >= {PASS_SHARE:.2f}": bool(m.bootstrap_share >= PASS_SHARE)}
    if not all(enough.values()):
        verdict, label = "inconclusive", "not evaluable"
    elif not all(indications.values()):
        verdict, label = "refuted", "nothing"
    else:
        verdict, label = "confirmed", "pass" if all(passes.values()) else "indications"
    return Label(run_status=RUN, label=label, verdict=verdict, text=_dsr_text(label, m.dsr, n_trials),
                 indications=indications, passes=passes, mixed=m.mixed)


def label_not_run(count: bk.Count) -> Label:
    """The label when the count made before the run is below the minimums of PF8. There is no grade."""
    if count.enough:
        raise ValueError("the count meets the minimums of PF8: the card is run, not labelled here")
    return Label(run_status=NOT_RUN_N5, label="not evaluable", verdict=None, text=f"not evaluable ({NOT_RUN_N5})",
                 indications=None, passes=None, mixed=None)


# --- Pieces ---------------------------------------------------------------------------------------------

def _or_nan(function, *args) -> float:
    """``function(*args)``, or NaN if that metric is undefined."""
    try:
        return function(*args)
    except ValueError:
        return UNDEFINED


def _sharpe(excess: np.ndarray) -> float:
    """Annual Sharpe ratio, NaN if undefined. Missing values are refused by ``run_account``, not hidden here."""
    return _or_nan(bk.excess_sharpe, excess)


def _by_month(values: pd.Series, months: pd.DatetimeIndex) -> list[np.ndarray]:
    """The daily values of each graded month, whatever its number of sessions."""
    return np.split(values.to_numpy(), values.index.searchsorted(months)[1:])


def deflated(excess: pd.Series, n_trials: int) -> float:
    """DSR of the daily excess returns: daily Sharpe, raw kurtosis and V (b), the daily standard error squared."""
    if np.isnan(_sharpe(excess)):
        return UNDEFINED
    m = moments(excess)

    def value():
        variance = sharpe_standard_error(excess, "psr") ** 2
        return deflated_sharpe(sharpe(excess), m["n"], m["skewness"], m["raw kurtosis"], n_trials, variance)
    return _or_nan(value)


def mean_without_best_year(excess: pd.Series, months: pd.DatetimeIndex) -> YearCheck:
    """Mean daily excess return without the block of 12 months with the highest compounded excess return.

    The blocks start at the first graded month; the first one wins a tie; the months left over at the end are not used.
    """
    by_month = _by_month(excess, months)
    n = len(by_month) // YEAR_MONTHS
    if n < 2:
        raise ValueError("at least two blocks of 12 months are needed")
    blocks = [np.concatenate(by_month[b * YEAR_MONTHS:(b + 1) * YEAR_MONTHS]) for b in range(n)]
    best = int(np.argmax([np.prod(1 + block) for block in blocks]))         # argmax takes the first of a tie
    rest = np.concatenate(blocks[:best] + blocks[best + 1:])
    return YearCheck(mean=float(rest.mean()), best=best, blocks=n, months_left_over=len(by_month) - n * YEAR_MONTHS)


def bootstrap_share(rule: pd.Series, basket: pd.Series, months: pd.DatetimeIndex, seed: int) -> float:
    """Share of the samples of months in which the Sharpe ratio of the rule is above that of the basket.

    Circular blocks of 3 months, the same months for both. Months differ in length, so each sample joins all the
    sessions of its months. A sample without a defined Sharpe ratio counts as "not above".
    """
    rng = np.random.default_rng(seed)
    positions = np.split(np.arange(len(rule)), rule.index.searchsorted(months)[1:])
    r, b = rule.to_numpy(), basket.to_numpy()
    above = 0
    for _ in range(BOOT_SAMPLES):
        days = np.concatenate([positions[m] for m in resample_indices(len(months), BOOT_BLOCK_MONTHS, rng)])
        above += _sharpe(r[days]) > _sharpe(b[days])
    return above / BOOT_SAMPLES


def equal_risk(rule: pd.Series, basket: pd.Series, cash: pd.Series) -> EqualRisk:
    """Mix the more volatile account with cash, r = c + k (r - c), until both have the same volatility.

    ``rule`` and ``basket`` are the daily excess returns of one window, and ``cash`` the cash returns of the same days.
    """
    excess = {"rule": rule.to_numpy(), "basket": basket.to_numpy()}
    c = cash.to_numpy()
    sd = {name: x.std(ddof=1) for name, x in excess.items()}
    k, mixed = 1.0, None
    if sd["rule"] != sd["basket"] and max(sd.values()) >= bk.SIGMA_ZERO:
        mixed = max(sd, key=sd.get)
        k = float(min(sd.values()) / sd[mixed])
        excess[mixed] = k * excess[mixed]
    final = {name: float(bk.INITIAL * np.prod(1 + c + x)) for name, x in excess.items()}
    return EqualRisk(mixed_with_cash=mixed, k=k, final_rule=final["rule"], final_basket=final["basket"])


def alarm_dates(balances: pd.Series) -> list[pd.Timestamp]:
    """First close of each episode with a drawdown of 30 % or more (PF10). The first balance is the first peak.

    An episode ends with a close strictly above every earlier one. The alarm does not stop the account. The comparison has
    a tolerance of 1e-12, because rounding can turn a fall of exactly 30 % into 0.2999999....
    """
    dates, peak, sounding = [], -np.inf, False
    for day, balance in balances.items():
        if balance > peak:
            peak, sounding = balance, False
        elif not sounding and balance / peak - 1 <= -ALARM_DRAWDOWN + ALARM_TOLERANCE:
            dates.append(day)
            sounding = True
    return dates


def monthly_returns(balances: pd.Series, months: pd.DatetimeIndex) -> np.ndarray:
    """Return of the full account in each graded month, from month-end close to month-end close.

    ``balances`` starts at the close before the first graded month.
    """
    starts = balances.index.searchsorted(months)                              # balance at i - 1 = the month end before
    ends = np.append(starts[1:], len(balances)) - 1
    values = balances.to_numpy()
    return values[ends] / values[starts - 1] - 1


def _monthly_drawdown(returns: np.ndarray) -> float:
    return -max_drawdown(np.cumprod(np.append(1.0, 1 + returns)))             # 1: the starting balance


def drawdown_range(returns: np.ndarray, seed: int) -> DrawdownRange:
    """Worst drawdown over 1,000 reorderings of the monthly returns (PF11).

    Blocks of 3 months from the first one, and a shorter one with the months left over. The blocks are permuted, so
    every reordering has the same months and ends with the same balance.
    """
    blocks = np.split(returns, range(RANGE_BLOCK_MONTHS, len(returns), RANGE_BLOCK_MONTHS))
    rng = np.random.default_rng(seed)
    depths = np.array([_monthly_drawdown(np.concatenate([blocks[b] for b in rng.permutation(len(blocks))]))
                       for _ in range(RANGE_SAMPLES)])
    return DrawdownRange(median=float(np.median(depths)), p95=float(np.percentile(depths, RANGE_PERCENTILE)),
                         real_order=_monthly_drawdown(returns), depths=depths, blocks=len(blocks))


def metrics_row(account: bk.Account, weights: pd.DataFrame, held: pd.DataFrame, seed: int) -> dict:
    """The metrics of protocol 3.2 and 3.3 over the whole window. Undefined ones are NaN.

    Balance, CAGR, drawdown and Calmar use the full account; Sharpe, its errors, PSR and Sortino use excess returns.
    ``seed`` is that of the bootstrap interval.
    """
    graded, excess = account.returns.index, account.excess.to_numpy()
    growth = cagr(account.balances, bk.years_covered(graded))
    fall = drawdown_stats(account.balances.iloc[1:], bk.INITIAL, initial_time=account.balances.index[0])
    ratio = _sharpe(excess)
    if np.isnan(ratio):                                                       # rounding noise must not give a number
        error = probability = down_ratio = low = high = UNDEFINED
    else:
        error = _or_nan(lambda: annualize_sharpe(sharpe_standard_error(excess, "psr"), bk.SESSIONS_PER_YEAR))
        probability = _or_nan(psr, excess, 0.0)
        down_ratio = _or_nan(sortino, excess, bk.SESSIONS_PER_YEAR)
        _, low, high = bootstrap_ci(excess, stat=_sharpe, n_boot=INTERVAL_SAMPLES, level=0.95,
                                    block_len=INTERVAL_BLOCK_DAYS, seed=seed)
    total = weights.sum(axis=1).to_numpy()
    lengths = np.diff(np.append(graded.searchsorted(weights.index), len(graded)))
    return {
        "final_balance": float(account.balances.iloc[-1]),
        "cagr": growth,
        "max_drawdown": fall["max_dd_pct"],                                   # positive, as in 3.2.b
        "max_drawdown_usd": fall["max_dd_usdt"],                              # the same fall
        "peak_to_recovery": recovery_text(fall),
        "recovered": fall["recovered"],
        "sharpe": ratio,
        "sharpe_se": error,
        "ci_analytic": (ratio - Z_95 * error, ratio + Z_95 * error),
        "ci_bootstrap": (low, high),
        "psr": probability,
        "sortino": down_ratio,
        "calmar": _or_nan(calmar, growth, fall["max_dd_pct"]),
        "costs_usd": float(account.costs.sum()),
        "change_months": bk.count_changes(held, graded).change_months,        # instead of round trips
        "hit_rate": NO_HIT_RATE,
        "mean_total_weight": float(total.mean()),                             # target weights, mean over the months
        "sessions_invested": float(lengths[total > 0].sum() / len(graded)),
    }


# --- The grade ------------------------------------------------------------------------------------------

def _whole(value, name: str, minimum: int) -> int:
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)) or value < minimum:
        raise ValueError(f"{name} must be a whole number of at least {minimum}, got {value!r}")
    return int(value)


def _later_position(graded: pd.DatetimeIndex, months: pd.DatetimeIndex, later: pd.Period) -> int:
    """Position, in ``graded``, of the first session of the later window (PF0)."""
    names = months.tz_localize(None).to_period("M")
    if later <= names[0]:
        raise ValueError(f"the later window must start after the first graded month, {names[0]}")
    if later > names[-1]:
        raise ValueError(f"the later window starts after the last graded month, {names[-1]}")
    start = int(graded.searchsorted(months[names.get_loc(later)]))
    years = bk.years_covered(graded[start:])
    if years < LATER_MIN_YEARS:
        raise ValueError(f"the later window lasts {years:.2f} years, less than {LATER_MIN_YEARS}")
    return start


def _is_mixed(rule: bk.Account, basket: bk.Account, sharpe_rule: float, sharpe_basket: float) -> bool | None:
    """Opposite signs of the difference in Sharpe ratio and in final balance (8.4.b), without matching the risk."""
    if np.isnan(sharpe_rule) or np.isnan(sharpe_basket):
        return None
    money = rule.balances.iloc[-1] - basket.balances.iloc[-1]
    return bool(np.sign(sharpe_rule - sharpe_basket) * np.sign(money) < 0)


def grade_basket(closes: pd.DataFrame, opens: pd.DataFrame, cash: pd.Series, sessions: pd.DatetimeIndex,
                 held: pd.DataFrame, weights: pd.DataFrame, *, later: str | pd.Period, rate: float, n_trials: int,
                 other_n: tuple[int, ...], seed_pass: int, seed_interval: int, seed_range: int,
                 percentile: int = INDICATIONS_PERCENTILE) -> Grade:
    """Grade one fixed rule against the same basket, always held.

    The tables are those of ``basket.run_account``, ``basket.trend_signal`` (``held``) and ``basket.volatility_cap``
    (``weights``). ``later`` is the first month of the later window ("2013-01"), ``rate`` the cost per side at x 1,
    ``n_trials`` the N of the DSR that decides and ``other_n`` those shown for information. The seeds are those of the
    bootstrap of "pass", of the bootstrap interval of 3.3 and of the range of PF11.
    ``percentile`` is that of the label, if the card asks for a stricter one (amendment 5).

    Other weights than those of the cap are accepted, and so are any cost that ``run_account`` accepts and any window that is
    long enough. The result shows them: it keeps the cost, the three seeds and the first and last graded month, and
    ``weights_are_capped`` says whether ``weights`` is what ``volatility_cap`` gives for ``held`` (each weight within
    1e-12). The card must check them.
    """
    n_trials = _whole(n_trials, "n_trials", 1)
    percentile = stricter(percentile, INDICATIONS_PERCENTILE)              # before any work
    all_n = [n_trials, *(_whole(n, "other_n", 1) for n in other_n)]
    seeds = {"seed_pass": seed_pass, "seed_interval": seed_interval, "seed_range": seed_range}
    seeds = {name: _whole(seed, name, 0) for name, seed in seeds.items()}

    # 1. The accounts
    def account(table, **payment):
        return bk.run_account(closes, opens, cash, table, sessions, **payment)
    rule = account(weights, rate=rate)
    graded, months = rule.returns.index, weights.index
    count = bk.count_changes(held, graded)
    if not (held.columns.equals(weights.columns) and ((weights > 0).to_numpy() == held.to_numpy()).all()):
        raise ValueError("held and weights do not describe the same markets")
    start = _later_position(graded, months, pd.Period(later, freq="M"))
    always = pd.DataFrame(True, index=months, columns=closes.columns)
    base = always / closes.shape[1]
    capped = bk.volatility_cap(closes, cash, sessions, always).weights
    of_the_cap = bk.volatility_cap(closes, cash, sessions, held).weights
    names = months.tz_localize(None).to_period("M")
    accounts = {"rule": rule, "rule_x2": account(weights, rate=2 * rate),
                "basket": account(base, rate=rate), "capped_basket": account(capped, rate=rate)}
    basket = accounts["basket"]

    # 2. Random timing: weights and fractions paid move forward by the same s
    shifts = range(FIRST_SHIFT, len(months) - LAST_SHIFT_FROM_END + 1)
    shifted = [account(pd.DataFrame(np.roll(weights.to_numpy(), s, axis=0), index=months, columns=weights.columns),
                       fractions=pd.Series(np.roll(rule.paid.to_numpy(), s), index=months)).excess for s in shifts]
    shift_sharpes = pd.Series([_sharpe(x) for x in shifted], index=list(shifts), dtype=float)

    # 3. The conditions
    ratio = {name: _sharpe(a.excess) for name, a in accounts.items()}
    year = mean_without_best_year(rule.excess, months)
    dsr = {n: deflated(rule.excess, n) for n in all_n}
    measured = Measured(
        change_months=count.change_months, years=count.years, dsr=dsr[n_trials],
        percentile=UNDEFINED if np.isnan(ratio["rule"]) else percentile_below(ratio["rule"], shift_sharpes),
        sharpe_x2=ratio["rule_x2"], mean_without_best_year=year.mean,
        sharpe_rule=ratio["rule"], sharpe_basket=ratio["basket"],
        sharpe_rule_later=_sharpe(rule.excess.iloc[start:]), sharpe_basket_later=_sharpe(basket.excess.iloc[start:]),
        bootstrap_share=bootstrap_share(rule.excess, basket.excess, months, seeds["seed_pass"]),
        mixed=_is_mixed(rule, basket, ratio["rule"], ratio["basket"]))

    # 4. For information
    interest = cash.loc[graded]
    risk = {name: equal_risk(rule.excess.iloc[i:], basket.excess.iloc[i:], interest.iloc[i:])
            for name, i in (("whole", 0), ("later", start))}
    tables = {"rule": (weights, held), "basket": (base, always), "capped_basket": (capped, always)}
    return Grade(
        label=label_and_verdict(measured, n_trials=n_trials, percentile=percentile), measured=measured, accounts=accounts,
        metrics={name: metrics_row(accounts[name], *pair, seeds["seed_interval"]) for name, pair in tables.items()},
        n_trials=n_trials, dsr_by_n=dsr, shift_sharpes=shift_sharpes,
        undefined_shifts=int(shift_sharpes.isna().sum()), year_check=year, later_start=graded[start],
        later_years=bk.years_covered(graded[start:]), equal_risk=risk, alarm=alarm_dates(rule.balances),
        drawdown_range=drawdown_range(monthly_returns(rule.balances, months), seeds["seed_range"]),
        rate=float(rate), **seeds, first_month=names[0], last_month=names[-1],
        weights_are_capped=bool((np.abs(weights.to_numpy() - of_the_cap.to_numpy()) <= WEIGHTS_TOLERANCE).all()))
