"""Search over variants (Phase 5, code A): walk-forward selection with refit, purge and causal scaling.

``report.build_search_report`` uses this module to grade an experiment with **more than one variant**
(``docs/evaluation-protocol.md`` v1.1, 5.3.h). What it does, per section of the protocol:

- **Folds (4.1.a-c).** ``test_periods`` are contiguous ``(start, end)`` pairs, end excluded (the
  convention of ``validation.walk_forward_splits``), all inside the development block. Every
  out-of-sample day belongs to exactly one fold by its date: ``a_k <= day < b_k`` (``fold_of``).
- **Selection (4.3.a).** In each fold every variant is backtested in sample with ``backtest.run``
  (costs × 1), from ``train_start`` (expanding, 4.1.a) or from ``a_k - rolling_years`` (rolling
  sensitivity, 4.1.d; never before ``train_start``). The variant with the highest in-sample annual
  Sharpe wins; an exact tie goes to the first variant in the declared order; an undefined Sharpe
  (σ = 0) is not eligible (``select_best``).
- **Causality of the in-sample backtest.** A fixed rule's backtest reads bars dated before
  ``a_k - 1 day`` only (strictly causal: it never needs the open of ``a_k``); a refitted rule's
  backtest reads bars dated before ``a_k - purge_days`` only.
- **Refit with purge (4.2.b).** A variant with ``make_rule`` is refitted in every fold:
  ``make_rule(train_bars)`` receives only the bars dated in ``[lo_k, a_k - purge_days)``
  (``purged_train_bars``), with ``purge_days >= 21`` and ``>= label_horizon_days``. No other path
  gives ``make_rule`` any data.
- **Embargo.** Not applied: the walk-forward always trains before it tests, so no training day comes
  after a test day (the embargo of 4.2 is for the purged k-fold, which is not touched here).
- **Stitching (4.3.a).** The strategy being graded is one account on one target position: on an
  out-of-sample day d of fold k, the executed position is the signal, at the close of the bar before d,
  of the rule chosen for fold k (``stitch_target``). Switching variants between folds costs trades.
- **Causal scaling.** ``fit_standardizer`` / ``apply_standardizer`` for rules that scale features
  (F8.1): fit inside ``make_rule``, which only sees the purged training bars.

Phase 6, M2 (intraday bars; protocol v1.2 section 12, decisions C9, C10): ``run_search`` takes
``bar_size``. The in-sample cuts are the same calendar dates as on 1d and the purge stays in calendar days,
at least max(21, label horizon converted to days with ``intraday.bars_to_days``) (C9, I5). The
``assert_causal`` dates of each fold are first / middle / last, plus one decision point of the variant's
declared cadence (``Variant.decision_points``) and, on intraday bars, one bar that does not open at 00:00
UTC, unless a date already chosen is one (C10, I10). On intraday bars every variant declares its cadence
(or ``intraday.EVERY_BAR``); a variant without one raises (R2 finding H4). Every Sharpe that selects reads
calendar-day rows (I3).

Synthetic prices only in the tests. Times in UTC.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
import pandas as pd

from src import backtest, intraday
from src.backtest import daily_returns
from src.metrics import sharpe
from src.validation import DEV_END

MIN_PURGE_DAYS = 21                  # phase 5 plan, D7 (code A): purge >= 21 days
DAYS_PER_YEAR = 365                  # protocol 3.1.c (same constant as report.DAYS_PER_YEAR)
N_CAUSAL_DATES = 3                   # assert_causal on at least 3 dates of each fold (plan D7-A)
MODES = ("expanding", "rolling")


# --- variants ---------------------------------------------------------------------------------

@dataclass(frozen=True)
class Variant:
    """One variant of a search (protocol 5.1: each one is a trial).

    Exactly one of:
    - ``rule``: a fixed rule, ``rule(bars) -> signal`` at each close (the convention of ``backtest.run``);
    - ``make_rule``: a refitted rule, ``make_rule(train_bars) -> rule``, called once per fold with the
      purged training bars only (``purged_train_bars``).

    ``decision_points`` (Phase 6 C10): the variant's decision cadence, a function ``index ->`` boolean array
    (e.g. ``intraday.cadence_decision_points`` or a Sunday test), or ``intraday.EVERY_BAR`` (the rule decides
    at every bar); the ``assert_causal`` dates of each fold then include one of its decision points (protocol
    I10). Optional on 1d; **required on intraday bars** (``run_search`` raises without it; R2 finding H4).
    """
    name: str
    rule: Callable | None = None
    make_rule: Callable | None = None
    decision_points: Callable | str | None = None

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("a variant needs a non-empty name")
        if (self.rule is None) == (self.make_rule is None):
            raise ValueError(f"variant {self.name!r}: give exactly one of rule or make_rule")
        fn = self.rule if self.rule is not None else self.make_rule
        if not callable(fn):
            raise ValueError(f"variant {self.name!r}: rule / make_rule must be callable")
        intraday.check_decision_points(self.decision_points, intraday.DAILY, f"variant {self.name!r}")

    @property
    def refit(self) -> bool:
        return self.make_rule is not None


def check_variants(variants, label_horizon_days=None) -> list:
    """The variants as a list, validated: at least 2 (with 1 use ``report.build_report``), all
    ``Variant``, unique names; ``label_horizon_days`` is required if any variant is refitted (4.2.b)."""
    vs = list(variants)
    if len(vs) < 2:
        raise ValueError("a search needs at least 2 variants (one fixed rule: use report.build_report)")
    if not all(isinstance(v, Variant) for v in vs):
        raise ValueError("every variant must be a search.Variant")
    names = [v.name for v in vs]
    if len(set(names)) != len(names):
        raise ValueError(f"variant names must be unique: {names}")
    if any(v.refit for v in vs) and label_horizon_days is None:
        raise ValueError("a refitted variant (make_rule) needs label_horizon_days (protocol 4.2.b)")
    return vs


# --- folds and purge --------------------------------------------------------------------------

def check_folds(test_periods):
    """``(folds, end)``: the test periods as UTC dates and the ``end`` of the out-of-sample backtest.

    Each period is ``(start, end)`` with end excluded (``validation.walk_forward_splits``). They must
    be in order and contiguous (each start = the previous end) and lie inside the development block
    (4.1.c): the last end minus one day must be on or before ``DEV_END``. The out-of-sample window
    ends at ``min(last end - 1 day, DEV_END)`` with the ``end`` convention of ``backtest.run`` (the
    account is valued at the open of that day). Otherwise ``ValueError``.
    """
    periods = list(test_periods)
    if not periods:
        raise ValueError("need at least one test period")
    folds = []
    for a, b in periods:
        a, b = backtest._date(a, "test start"), backtest._date(b, "test end")
        if not a < b:
            raise ValueError(f"empty test period {a:%Y-%m-%d} -> {b:%Y-%m-%d}")
        if folds and a != folds[-1][1]:
            raise ValueError(f"test periods must be contiguous: {a:%Y-%m-%d} does not start at the "
                             f"previous end {folds[-1][1]:%Y-%m-%d}")
        folds.append((a, b))
    last = folds[-1][1] - pd.Timedelta(days=1)
    if last > DEV_END:
        raise ValueError(f"the test periods pass DEV_END ({DEV_END:%Y-%m-%d}): last end "
                         f"{folds[-1][1]:%Y-%m-%d} (protocol 4.1.c)")
    return folds, min(last, DEV_END)


def fold_of(dates, folds) -> np.ndarray:
    """Fold number (0-based) of each date: ``a_k <= date < b_k``; -1 if the date is in no fold."""
    d = pd.DatetimeIndex(dates)
    out = np.full(len(d), -1, dtype=int)
    for k, (a, b) in enumerate(folds):
        inside = (d >= a) & (d < b)
        if (out[inside] != -1).any():
            raise ValueError("overlapping folds")
        out[inside] = k
    return out


def label_horizon_in_days(label_horizon_days=None, label_horizon_bars=None, bar_size="1d"):
    """The label horizon in calendar days for the purge (protocol I5, C9): ``label_horizon_days`` as given,
    or ``label_horizon_bars`` converted with ``intraday.bars_to_days`` (30 bars of 4h = 5 days). Giving both
    raises ``ValueError``; neither gives None."""
    if label_horizon_days is not None and label_horizon_bars is not None:
        raise ValueError("give the label horizon in days or in bars, not both")
    if label_horizon_bars is not None:
        return intraday.bars_to_days(label_horizon_bars, bar_size)
    return label_horizon_days


def check_purge(purge_days, label_horizon_days=None) -> int:
    """Purge in days (protocol 4.2.b; phase 5 plan D7): an integer >= 21 and >= the label horizon."""
    if isinstance(purge_days, bool) or int(purge_days) != purge_days:
        raise ValueError("purge_days must be an integer")
    if purge_days < MIN_PURGE_DAYS:
        raise ValueError(f"purge_days = {purge_days} < {MIN_PURGE_DAYS} (phase 5 plan, D7)")
    if label_horizon_days is not None and purge_days < label_horizon_days:
        raise ValueError(f"purge_days = {purge_days} < label_horizon_days = {label_horizon_days} "
                         "(protocol 4.2.b: purge = the label horizon)")
    return int(purge_days)


def check_bars_cover(bars, end) -> None:
    """``ValueError`` unless the bars reach ``end``, the day the out-of-sample account is valued
    (protocol 4.1.c: every fold, train and test, inside the data of the development block)."""
    if len(bars) == 0 or bars.index[-1] < end:
        last = "none" if len(bars) == 0 else f"{bars.index[-1]:%Y-%m-%d}"
        raise ValueError(f"the bars end on {last}, before the end of the out-of-sample window "
                         f"{end:%Y-%m-%d} (protocol 4.1.c)")


def train_start_of(test_start, train_start, mode, rolling_years=None) -> pd.Timestamp:
    """First training date of a fold: ``train_start`` (expanding, 4.1.a) or ``test_start -
    rolling_years`` years, never before ``train_start`` (rolling, 4.1.d), as ``walk_forward_splits``."""
    if mode == "expanding":
        return train_start
    if mode == "rolling":
        if rolling_years is None or rolling_years <= 0:
            raise ValueError("rolling mode needs rolling_years > 0")
        return max(train_start, test_start - pd.DateOffset(years=rolling_years))
    raise ValueError(f"mode must be one of {MODES}")


def purged_train_bars(bars, train_lo, test_start, *, purge_days, label_horizon_days=None) -> pd.DataFrame:
    """The only data a ``make_rule`` receives: bars dated in ``[train_lo, test_start - purge_days)``.

    Protocol 4.2.b (purge = label horizon; here at least 21 days, phase 5 plan D7). With a test fold
    from 2021-01-01 and ``purge_days = 21`` the last date is 2020-12-10.
    """
    purge = check_purge(purge_days, label_horizon_days)
    cut = backtest._date(test_start, "test start") - pd.Timedelta(days=purge)
    lo = backtest._date(train_lo, "train start")
    out = bars.loc[(bars.index >= lo) & (bars.index < cut)]
    if out.empty:
        raise ValueError(f"empty training set [{lo:%Y-%m-%d}, {cut:%Y-%m-%d})")
    return out


# --- causal scaling ---------------------------------------------------------------------------

def fit_standardizer(train_df: pd.DataFrame) -> dict:
    """Mean and standard deviation (ddof = 1) of each column of ``train_df`` only.

    Call it **inside** ``make_rule``, which only sees the purged training bars, so the scaling never
    uses the test fold or the purge gap (no look-ahead, protocol 2.1.e). A column with standard
    deviation 0, a NaN or fewer than 2 rows raises ``ValueError``.
    """
    df = train_df.to_frame() if isinstance(train_df, pd.Series) else train_df
    if not isinstance(df, pd.DataFrame) or len(df) < 2:
        raise ValueError("train_df must be a DataFrame with at least 2 rows")
    x = df.astype(float)
    if x.isna().any().any():
        raise ValueError("train_df has NaN: drop the warm-up rows first")
    mean, std = x.mean(), x.std(ddof=1)
    zero = list(std.index[std == 0])
    if zero:
        raise ValueError(f"standard deviation 0 in {zero}: cannot scale")
    return {"columns": list(x.columns), "mean": mean, "std": std}


def apply_standardizer(df: pd.DataFrame, params: dict) -> pd.DataFrame:
    """``(df - mean) / std`` with the parameters of ``fit_standardizer`` (same columns, same order)."""
    d = df.to_frame() if isinstance(df, pd.Series) else df
    missing = [c for c in params["columns"] if c not in d.columns]
    if missing:
        raise ValueError(f"missing columns {missing}")
    cols = params["columns"]
    return (d[cols].astype(float) - params["mean"][cols]) / params["std"][cols]


# --- selection and stitching ------------------------------------------------------------------

def select_best(in_sample_sharpes) -> list:
    """Index of the chosen variant in each fold (row) of a folds × variants matrix of in-sample
    Sharpes (protocol 4.3.a): the highest wins; an exact tie goes to the first in the declared order;
    NaN (σ = 0, undefined Sharpe) is not eligible; a fold with no eligible variant raises ``ValueError``."""
    s = np.asarray(in_sample_sharpes, dtype=float)
    if s.ndim != 2:
        raise ValueError("in_sample_sharpes must be 2-D: (folds, variants)")
    out = []
    for k, row in enumerate(s):
        if np.isnan(row).all():
            raise ValueError(f"fold {k + 1}: no eligible variant (every in-sample Sharpe is undefined)")
        out.append(int(np.nanargmax(row)))          # first index of the maximum
    return out


def _annual_sharpe_or_nan(result) -> float:
    """``report.annual_sharpe`` (protocol 3.1.a-d), NaN when it is undefined (σ = 0 or < 2 days)."""
    try:
        return sharpe(daily_returns(result).to_numpy(), DAYS_PER_YEAR)
    except ValueError:
        return float("nan")


def stitch_target(bars, folds, fold_rules, end) -> pd.Series:
    """One target position for the whole out-of-sample window, fold by fold (protocol 4.3.a).

    ``fold_rules[k]`` is the rule chosen for fold k. The position executed on an active day d of fold k
    is ``fold_rules[k](bars.loc[:end])`` at the close of the bar before d (causal rules only depend on
    data up to that close). The result is indexed like ``bars.loc[:end]`` (NaN where no active day
    uses it), ready for ``backtest.run_positions(bars, {"spot": target}, folds[0][0], end)``.
    """
    end = backtest._check_end(end)
    hist = bars.loc[:end]
    idx = hist.index
    target = pd.Series(np.nan, index=idx)
    cache = {}
    for (a, b), rule in zip(folds, fold_rules, strict=True):
        if id(rule) not in cache:
            sig = rule(hist)
            if not isinstance(sig, pd.Series) or not sig.index.equals(idx):
                raise ValueError("a rule must return a pd.Series with the index of the bars it received")
            cache[id(rule)] = sig.astype(float)
        sig = cache[id(rule)]
        days = idx[(idx >= a) & (idx < b) & (idx < end)]   # active days: every bar except the last
        pos = idx.get_indexer(days)
        if (pos < 1).any():
            raise ValueError("every active day needs a previous bar")
        target.iloc[pos - 1] = sig.iloc[pos - 1].to_numpy()
    return target


@dataclass
class SearchRun:
    """One walk-forward over the variants (expanding or rolling).

    ``in_sample_sharpes``: folds × variants (annual, costs × 1; NaN = not eligible); ``chosen``: the
    variant index per fold; ``fold_rules``: folds × variants of the rules used (the fixed rule, or the
    refitted ``rule_k``); ``train``: per fold, the first training date and, per variant, the last date
    its in-sample backtest read (and, for refitted variants, the last date ``make_rule`` received);
    ``target``: the stitched target position (see ``stitch_target``).
    """
    mode: str
    folds: list
    end: pd.Timestamp
    in_sample_sharpes: np.ndarray
    chosen: list
    fold_rules: list
    train: list
    target: pd.Series
    bar_size: str = "1d"


def _fold_check_dates(idx, a, b, end, n=N_CAUSAL_DATES, *, bar_size="1d", decision_points=None):
    """``n`` candles of fold [a, b), spread over it (first, middle, last), never the last bar.

    Protocol I10 (C10): with ``decision_points`` (a function ``index ->`` booleans) the dates include one
    decision point of that cadence in the fold, and on intraday bars one bar that does not open at 00:00
    UTC; each is added (the middle one of the fold's candidates) only if no date already chosen is one. A
    fold without such a bar raises ``ValueError``."""
    in_fold = (idx >= a) & (idx < b) & (idx < end)
    days = idx[in_fold]
    if len(days) == 0:
        raise ValueError(f"fold {a:%Y-%m-%d}: no active day")
    take = np.unique(np.linspace(0, len(days) - 1, num=min(n, len(days))).round().astype(int))
    picks = list(days[take])
    extra = []
    if decision_points is not None:
        points = days[intraday.decision_mask(decision_points, idx)[in_fold]]
        if len(points) == 0:
            raise ValueError(f"fold {a:%Y-%m-%d}: no decision point of the declared cadence (protocol I10)")
        if not points.isin(picks).any():
            extra.append(points[len(points) // 2])
    if bar_size != intraday.DAILY and not intraday.not_midnight(pd.DatetimeIndex(picks + extra)).any():
        late = days[intraday.not_midnight(days)]
        if len(late) == 0:
            raise ValueError(f"fold {a:%Y-%m-%d}: no bar that does not open at 00:00 UTC (protocol I10)")
        extra.append(late[len(late) // 2])
    return sorted(picks + extra) if extra else picks


def first_valid_position(rule, bars, end) -> int:
    """Number of bars before the rule can hold a position (its warm-up + the one-day shift), as
    ``report._warmup``: the position of the first non-NaN signal + 1."""
    hist = bars.loc[:end]
    sig = rule(hist)
    first = sig.first_valid_index()
    if first is None:
        raise ValueError("the rule never gives a signal")
    return int(hist.index.get_loc(first)) + 1


def _check_start_after_warmup(rule, bars, end, start, what):
    k = first_valid_position(rule, bars, end)
    hist = bars.loc[:end]
    if k >= len(hist) or start < hist.index[k]:
        first_ok = hist.index[k] if k < len(hist) else None
        raise ValueError(f"{what}: start {start:%Y-%m-%d} is inside the warm-up ({k} bars); first "
                         f"possible day {first_ok}")


def in_sample_run(bars, variant, fold, lo, end, *, purge, label_horizon_days=None, check_causal=True, bar_size="1d",
                  warm_checked=None, number=1, initial=1_000.0):
    """One variant on the training window of one fold: ``(rule, result, last_read, last_received)``.

    The step of ``run_search`` (also used, coin by coin, by ``pooled.run_search``). ``fold`` = (a_k, b_k), ``lo`` the
    first training date, ``number`` the fold number of the error messages. A refitted variant is fitted here on
    ``purged_train_bars`` (``last_received`` = its last bar; None for a fixed rule). Then the warm-up check (once
    per rule and ``lo`` through ``warm_checked``), ``backtest.assert_causal`` on the dates of the fold, and the
    in-sample backtest at costs × 1 from ``initial`` USDT, which reads nothing after ``last_read``.
    """
    a, b = fold
    v, one_day = variant, pd.Timedelta(days=1)
    received = None
    if v.refit:
        tb = purged_train_bars(bars, lo, a, purge_days=purge, label_horizon_days=label_horizon_days)
        received = tb.index[-1]
        rule = v.make_rule(tb)
        if not callable(rule):
            raise ValueError(f"variant {v.name!r}: make_rule must return a rule")
        is_end = a - pd.Timedelta(days=purge) - one_day
    else:
        rule = v.rule
        is_end = a - 2 * one_day
    warm_checked = set() if warm_checked is None else warm_checked
    if (id(rule), lo) not in warm_checked:
        _check_start_after_warmup(rule, bars, end, lo, f"variant {v.name!r}, fold {number}")
        warm_checked.add((id(rule), lo))
    if check_causal:
        dates = _fold_check_dates(bars.index, a, b, end, bar_size=bar_size, decision_points=v.decision_points)
        backtest.assert_causal(rule, bars, dates, bar_size=bar_size, decision_points=v.decision_points)
    res = backtest.run(bars, rule, lo, is_end, initial=initial, cost_scale=1.0, bar_size=bar_size)
    return rule, res, bars.loc[:is_end].index[-1], received


def run_search(bars, variants, folds, end, *, train_start, mode="expanding", rolling_years=None,
               purge_days=MIN_PURGE_DAYS, label_horizon_days=None, check_causal=True, bar_size="1d") -> SearchRun:
    """Choose a variant in each fold on its in-sample data, then stitch the chosen rules (4.1, 4.3.a).

    For fold k with test ``[a_k, b_k)`` and first training date ``lo_k`` (``train_start_of``):

    - fixed variant: ``backtest.run(bars, rule, lo_k, a_k - 2 days)`` (bars dated before
      ``a_k - 1 day``);
    - refitted variant: ``rule_k = make_rule(purged_train_bars(bars, lo_k, a_k, purge_days))``, then
      ``backtest.run(bars, rule_k, lo_k, a_k - purge_days - 1 day)`` (bars dated before ``a_k - purge_days``).

    Costs × 1. The in-sample annual Sharpe decides (``select_best``). Each rule's warm-up must be over
    at ``lo_k`` (else ``ValueError``). With ``check_causal`` every rule used (fixed and each
    ``rule_k``) goes through ``backtest.assert_causal`` on 3 dates of its fold (plus, under I10, a decision
    point of the variant's cadence and, on intraday bars, a bar that does not open at 00:00 UTC; C10).
    ``bar_size``: the bars' size (C4); the in-sample cuts are the same calendar dates for every size (C9).
    On intraday bars every variant must declare ``decision_points`` (a cadence or ``intraday.EVERY_BAR``),
    checked before any rule runs (I10; R2 finding H4).
    """
    variants = check_variants(variants, label_horizon_days)
    for v in variants:
        intraday.check_decision_points(v.decision_points, bar_size, f"variant {v.name!r}")
    purge = check_purge(purge_days, label_horizon_days)
    train_start = backtest._date(train_start, "train_start")
    end = backtest._check_end(end)
    check_bars_cover(bars, end)
    sharpes = np.full((len(folds), len(variants)), np.nan)
    fold_rules, train = [], []
    warm_checked = set()
    for k, (a, b) in enumerate(folds):
        lo = train_start_of(a, train_start, mode, rolling_years)
        rules, info = [], {"train_start": lo, "last_read": {}, "last_received": {}}
        for j, v in enumerate(variants):
            rule, res, read, received = in_sample_run(
                bars, v, (a, b), lo, end, purge=purge, label_horizon_days=label_horizon_days,
                check_causal=check_causal, bar_size=bar_size, warm_checked=warm_checked, number=k + 1)
            if received is not None:
                info["last_received"][v.name] = received
            info["last_read"][v.name] = read
            sharpes[k, j] = _annual_sharpe_or_nan(res)
            rules.append(rule)
        fold_rules.append(rules)
        train.append(info)
    chosen = select_best(sharpes)
    target = stitch_target(bars, folds, [fold_rules[k][c] for k, c in enumerate(chosen)], end)
    return SearchRun(mode=mode, folds=list(folds), end=end, in_sample_sharpes=sharpes, chosen=chosen,
                     fold_rules=fold_rules, train=train, target=target, bar_size=bar_size)


def variant_oos_results(bars, variants, search_run: SearchRun, *, initial=1_000.0, cost_scale=1.0) -> dict:
    """Each variant's out-of-sample account **without selection**, on the same window as the stitched
    strategy (protocol 5.3.e, V (a)): a fixed variant is its rule alone; a refitted variant is its own
    ``rule_k`` stitched fold by fold. ``{name: BacktestResult}``, costs × ``cost_scale``."""
    sr = search_run
    start = sr.folds[0][0]
    out = {}
    for j, v in enumerate(variants):
        target = stitch_target(bars, sr.folds, [sr.fold_rules[k][j] for k in range(len(sr.folds))], sr.end)
        out[v.name] = backtest.run_positions(bars, {"spot": target}, start, sr.end, initial=initial,
                                             cost_scale=cost_scale, bar_size=sr.bar_size)
    return out
