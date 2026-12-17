"""F8.1 ridge regression on four candle features (card ``experiments/26_f81_regression.md`` sections 4-5;
code decisions E1-E17 of ``experiments/f81-run-decisions-f5.md``).

- ``f81_features``: x1 ``dist_ma200``, x2 ``sigma30``, x3 ``drawdown200``, x4 ``dist_high20`` at the close of
  each bar (card section 4; every window counts rows, as pandas ``rolling``).
- ``f81_label``: y_t = ln(open_{t+1+h} / open_{t+1}), row shifts (card section 4, h = 30).
- ``ridge_fit``: ridge with an unpenalized intercept, ``np.linalg.solve`` (E6).
- ``weekly_signal``: the Sunday decision, carried through the week (E7-E9), on 1d bars.
- ``make_ridge_rule`` / ``make_benchmark_rule``: ``make_rule(train_bars) -> rule`` for ``search.Variant``
  (E5, E10): everything is fitted on the purged training bars only; the rule recomputes the features on
  the bars it receives.
- ``benchmark_oos``: B1-B5 refitted per fold, out-of-sample at costs × 1 and × 2 (E11).
- ``criterion_iv``: criterion (iv) of card section 5 as a ``verdict.Criterion`` (E12).

Bar size (Phase 6, M3; ``experiments/cards-decisions-f6.md`` section 4, S13, S14): ``make_ridge_rule``,
``make_benchmark_rule`` and ``benchmark_oos`` take the keyword ``bar_size`` (default ``"1d"``, the results of
card 26 unchanged). ``"1d"`` decides with ``weekly_signal``. ``"4h"`` (card 32) decides with
``intraday.signal_at_decision_points(pred, intraday.cadence_decision_points(pred.index))``: Sunday 00:00 UTC
and every 28 h after it, by open time (decision C11; a missing decision bar makes no decision and the
position is held, S9). ``"1h"`` raises ``ValueError``: its cadence is not fixed. On 4h every window and the
label count existing bars (S12; label h = 30 bars, S10), and the training rows are every existing bar with
the four features and the label defined (S11); only the decisions follow the cadence.

The windows are keyword arguments whose defaults are the card's values (E4). Any other definition (another
feature, lag, label, scaler, λ or decision day) is another trial (card section 4, "Code"). The engine
(``backtest``, ``search``, ``report``, ``verdict``) is used through its public functions and not changed (E2).
Synthetic data only in the tests. Times in UTC.
"""

from __future__ import annotations

import numbers

import numpy as np
import pandas as pd

from src import intraday, report, search, verdict
from src.backtest import daily_returns

FEATURES = ("dist_ma200", "sigma30", "drawdown200", "dist_high20")       # x1-x4, card section 4
WINDOWS = {"ma": 200, "sd": 30, "dd": 200, "hi": 20}                     # card section 4 (E4)
LABEL_H = 30                                                             # card section 4: 30 bars held (30 days on 1d, 5 days on 4h)
SIGMA_DDOF = 1                                                           # card section 4: x2 with ddof 1
SUNDAY = 6                                                               # pandas day_of_week of Sunday (E7)
BAR_SIZES = ("1d", "4h")                                                 # cards-decisions-f6 section 4: "1h" raises
BENCHMARK_KINDS = {"x1": "dist_ma200", "x2": "sigma30", "x3": "drawdown200", "x4": "dist_high20",
                   "equal": None}                                        # B1-B4 one feature; B5 equal weights


def _check_int(value, name, minimum=1):
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)) or value < minimum:
        raise ValueError(f"{name} must be an integer ≥ {minimum}")
    return int(value)


def _check_bar_size(bar_size) -> str:
    """``bar_size`` if F8.1 has a decision cadence for it (``"1d"`` weekly, ``"4h"`` 28 h; cards-decisions-f6
    section 4), else ``ValueError``: ``"1h"`` is a valid bar size of the engine but its F8.1 cadence is not fixed."""
    intraday.check_bar_size(bar_size)
    if bar_size not in BAR_SIZES:
        raise ValueError(f"F8.1 has no decision cadence for {bar_size!r} bars: only {list(BAR_SIZES)} "
                         "(cards-decisions-f6 section 4)")
    return bar_size


def _check_bars(bars, columns):
    if not isinstance(bars, pd.DataFrame):
        raise ValueError("bars must be a pd.DataFrame")
    missing = [c for c in columns if c not in bars.columns]
    if missing:
        raise ValueError(f"bars has no column(s) {missing}")


def _windows(windows) -> tuple:
    """The four feature windows and h from keyword arguments, defaults = the card's values (E4)."""
    unknown = set(windows) - {*WINDOWS, "h"}
    if unknown:
        raise ValueError(f"unknown window argument(s) {sorted(unknown)}")
    w = {k: _check_int(windows.get(k, v), k) for k, v in WINDOWS.items()}
    h = _check_int(windows.get("h", LABEL_H), "h")
    return w, h


# --- features and label ------------------------------------------------------------------------

def f81_features(bars, *, ma=200, sd=30, dd=200, hi=20) -> pd.DataFrame:
    """The four features at the close of each bar (card 26 section 4; decisions P11, E3).

    - x1 ``dist_ma200`` = close_t / mean(close over the last ``ma`` rows, t included) − 1;
    - x2 ``sigma30`` = standard deviation (ddof 1) of the last ``sd`` log returns ln(close_s / close_{s−1}) of the
      bars (daily returns on 1d bars, 4h returns on 4h bars);
    - x3 ``drawdown200`` = close_t / max(close over the last ``dd`` rows) − 1;
    - x4 ``dist_high20`` = close_t / max(high over the last ``hi`` rows) − 1.

    Every window counts rows (``rolling(n, min_periods=n)``), so a feature is NaN until its window is full; on
    4h bars a row is an existing bar (cards-decisions-f6 S12). Indexed like ``bars``; reads only ``close`` and
    ``high`` up to t (causal).
    """
    _check_bars(bars, ["close", "high"])
    ma, sd, dd, hi = (_check_int(v, n) for v, n in ((ma, "ma"), (sd, "sd"), (dd, "dd"), (hi, "hi")))
    close = bars["close"].astype(float)
    high = bars["high"].astype(float)
    log_ret = np.log(close / close.shift(1))
    return pd.DataFrame({
        "dist_ma200": close / close.rolling(ma, min_periods=ma).mean() - 1,
        "sigma30": log_ret.rolling(sd, min_periods=sd).std(ddof=SIGMA_DDOF),
        "drawdown200": close / close.rolling(dd, min_periods=dd).max() - 1,
        "dist_high20": close / high.rolling(hi, min_periods=hi).max() - 1,
    }, index=bars.index)


def f81_label(bars, *, h=30) -> pd.Series:
    """Label of row t: y_t = ln(open_{t+1+h} / open_{t+1}) (card 26 section 4; E3), row shifts.

    The position decided at the close of t is held from the open of t+1 for h rows (on 4h bars h = 30 bars,
    open t+1 to open t+31: a horizon of 31 bars = 6 days for the purge, cards-decisions-f6 S10). NaN on the
    last h + 1 rows. Training only: it reads the future by design and never enters a rule's signal.
    """
    _check_bars(bars, ["open"])
    h = _check_int(h, "h")
    op = bars["open"].astype(float)
    return np.log(op.shift(-(h + 1)) / op.shift(-1)).rename("label")


# --- fit ----------------------------------------------------------------------------------------

def ridge_fit(Z, y, lam) -> tuple:
    """Ridge with an unpenalized intercept (card 26 section 4; E6): ``(intercept, b)``.

    ``b = np.linalg.solve(ZᵀZ/n + λI, Zᵀ(y − ȳ)/n)``, intercept ȳ, n = rows; never an explicit inverse. Z must
    be centered (standardized on the same rows), so the intercept is ȳ. ``lam`` = 0 is OLS with an intercept.
    ``ValueError`` if λ is not a finite real ≥ 0, n < 2, the shapes disagree or any input is NaN.
    """
    if isinstance(lam, bool) or not isinstance(lam, numbers.Real) or not np.isfinite(lam) or lam < 0:
        raise ValueError("lam must be a finite real number ≥ 0")
    Z = np.asarray(Z, dtype=float)
    if Z.ndim == 1:
        Z = Z.reshape(-1, 1)
    y = np.asarray(y, dtype=float).ravel()
    if Z.ndim != 2 or Z.shape[0] != y.shape[0]:
        raise ValueError("Z must be 2-D with one row per element of y")
    n, p = Z.shape
    if n < 2:
        raise ValueError("ridge_fit needs at least 2 rows")
    if np.isnan(Z).any() or np.isnan(y).any():
        raise ValueError("ridge_fit: NaN in Z or y")
    ybar = float(y.mean())
    b = np.linalg.solve(Z.T @ Z / n + float(lam) * np.eye(p), Z.T @ (y - ybar) / n)
    return ybar, b


# --- weekly signal ------------------------------------------------------------------------------

def _long(pred):
    """The card's strict ``>`` (E9): a forecast of exactly 0 is flat."""
    return pred > 0


def weekly_signal(pred) -> pd.Series:
    """Sunday decisions carried through the week (card 26 section 4 "Signal"; E7-E9).

    At each Sunday close (``index.day_of_week == 6``, UTC) the signal is 1 if the forecast is > 0 else 0 (a tie
    0.0 is flat). A Sunday with a NaN forecast makes no decision: the previous position carries (E8). Other
    days take the value of the most recent decision (forward fill); their own forecasts are ignored. NaN before
    the first Sunday with a defined forecast. Named ``"signal"``, indexed like ``pred``.

    Daily bars only (R2 review, finding H3): more than one bar on the same day raises ``ValueError``. On 4h
    bars ``day_of_week == 6`` would decide at all 6 Sunday bars instead of following the 28 h cadence of
    decision C11; the rules of ``make_ridge_rule`` / ``make_benchmark_rule`` with ``bar_size="4h"`` use
    ``intraday.signal_at_decision_points(pred, intraday.cadence_decision_points(pred.index))`` instead
    (``_decide``; M3, cards-decisions-f6 section 4).
    """
    if not isinstance(pred, pd.Series) or not isinstance(pred.index, pd.DatetimeIndex):
        raise ValueError("pred must be a pd.Series on a DatetimeIndex")
    if pred.index.tz is None:
        raise ValueError("the index has no time zone: every timestamp in this repo must be UTC")
    day = pred.index.tz_convert("UTC").normalize()
    if day.has_duplicates:
        raise ValueError(f"weekly_signal decides on daily bars only: more than one bar on {day[day.duplicated()][0]:%Y-%m-%d}. "
                         "On intraday bars use the 28 h cadence of decision C11: intraday.signal_at_decision_points("
                         "pred, intraday.cadence_decision_points(pred.index))")
    p = pred.astype(float)
    sunday = p.index.tz_convert("UTC").day_of_week == SUNDAY
    decided = sunday & p.notna().to_numpy()
    out = pd.Series(np.nan, index=p.index, name="signal")
    out[decided] = np.where(_long(p[decided].to_numpy()), 1.0, 0.0)
    return out.ffill().rename("signal")


# --- make_rule ----------------------------------------------------------------------------------

def _decide(pred, bar_size) -> pd.Series:
    """The decision of a forecast series: ``weekly_signal`` on 1d; on 4h the 28 h cadence of C11 (S13), with the
    same strict ``> 0`` and the same carry of a NaN or missing decision bar (S9)."""
    if bar_size == intraday.DAILY:
        return weekly_signal(pred)
    return intraday.signal_at_decision_points(pred, intraday.cadence_decision_points(pred.index))


def _training_rows(train_bars, w, h) -> tuple:
    """Rows (bars) of ``train_bars`` with x1-x4 and the label defined (E5; on 4h every existing bar, S11):
    ``(X, y)``."""
    X = f81_features(train_bars, **w)
    y = f81_label(train_bars, h=h)
    keep = X.notna().all(axis=1) & y.notna()
    if int(keep.sum()) < 2:
        raise ValueError("fewer than 2 training rows with every feature and the label defined")
    return X.loc[keep], y.loc[keep]


def _equal_weights_fit(Z, y) -> dict:
    """B5 (E10): ρ_j = Pearson correlation of z_j with y; w_j = sign(ρ_j) (sign(0) = 0); s = mean_j w_j·z_j;
    OLS of y on s with an intercept (``ridge_fit`` λ = 0). s with σ = 0 → ``ValueError``."""
    Zv = np.asarray(Z, dtype=float)
    yv = np.asarray(y, dtype=float)
    rho = np.array([np.corrcoef(Zv[:, j], yv)[0, 1] for j in range(Zv.shape[1])])
    if not np.isfinite(rho).all():
        raise ValueError(f"B5: undefined training correlation {rho}")
    weights = np.sign(rho)
    s = Zv @ weights / Zv.shape[1]
    if not np.std(s, ddof=1) > 0:
        raise ValueError("B5: the equal-weight combination s has standard deviation 0")
    a, b = ridge_fit(s, yv, 0.0)
    return {"rho": rho, "weights": weights, "intercept": a, "coef": b}


def _make_rule(fit, w, predict_z, bar_size):
    """The prediction rule: features on the bars it receives, ŷ only on rows with x1-x4 defined, then the
    decision of ``bar_size`` (``_decide``: weekly on 1d, the 28 h cadence on 4h)."""
    params = fit["standardizer"]

    def predict(bars):
        X = f81_features(bars, **w)
        defined = X.notna().all(axis=1)
        pred = pd.Series(np.nan, index=bars.index, name="prediction")
        if defined.any():
            Zp = search.apply_standardizer(X.loc[defined], params)
            pred.loc[defined] = predict_z(Zp.to_numpy(dtype=float))
        return pred

    def rule(bars):
        return _decide(predict(bars), bar_size)

    rule.fit = fit
    rule.predict = predict              # the forecast ŷ before the decision (tests; post-inspection)
    rule.bar_size = bar_size
    return rule


def make_ridge_rule(lam, *, bar_size="1d", **windows):
    """``make_rule(train_bars) -> rule`` of a ridge variant (card 26 section 4; E3, E5, E6).

    ``make_rule`` computes the features and the label from ``train_bars`` only, keeps the rows with all four
    features and the label defined, fits ``search.fit_standardizer`` on those rows, standardizes them with
    ``search.apply_standardizer`` and fits ``ridge_fit(Z, y, lam)``. The returned ``rule(bars)`` computes the
    features on the bars it receives, predicts ŷ = intercept + z·b only on rows with all four features defined
    (NaN elsewhere) and returns ``weekly_signal(ŷ)`` on 1d, or the 28 h cadence decision on 4h (``bar_size``,
    see the module docstring). ``rule.fit`` = {"standardizer", "intercept", "coef", "n_rows"}. Windows and h:
    keyword arguments, defaults = the card's (E4), counted in bars.
    """
    if isinstance(lam, bool) or not isinstance(lam, numbers.Real) or not np.isfinite(lam) or lam < 0:
        raise ValueError("lam must be a finite real number ≥ 0")
    bar_size = _check_bar_size(bar_size)
    w, h = _windows(windows)

    def make_rule(train_bars):
        X, y = _training_rows(train_bars, w, h)
        params = search.fit_standardizer(X)
        Z = search.apply_standardizer(X, params)
        a, b = ridge_fit(Z, y, lam)
        fit = {"standardizer": params, "intercept": a, "coef": b, "n_rows": len(X)}
        return _make_rule(fit, w, lambda z: a + z @ b, bar_size)

    return make_rule


def make_benchmark_rule(kind, *, bar_size="1d", **windows):
    """``make_rule(train_bars) -> rule`` of a refutation benchmark (card 26 sections 4-5; decisions P12, E10).

    Same training rows and standardizer as ``make_ridge_rule`` (all four features and the label defined).
    ``kind`` "x1"-"x4" (B1-B4): OLS with an intercept on that one standardized feature (``ridge_fit`` λ = 0).
    ``kind`` "equal" (B5): see ``_equal_weights_fit``; ``rule.fit`` also holds ``rho`` and ``weights``.
    Predicts only on rows with all four features defined; the same decision as the variants (weekly on 1d,
    the 28 h cadence on 4h: ``bar_size``).
    """
    if kind not in BENCHMARK_KINDS:
        raise ValueError(f"kind must be one of {list(BENCHMARK_KINDS)}, got {kind!r}")
    bar_size = _check_bar_size(bar_size)
    w, h = _windows(windows)
    col = BENCHMARK_KINDS[kind]

    def make_rule(train_bars):
        X, y = _training_rows(train_bars, w, h)
        params = search.fit_standardizer(X)
        Z = search.apply_standardizer(X, params)
        fit = {"standardizer": params, "n_rows": len(X)}
        if col is not None:
            j = list(FEATURES).index(col)
            a, b = ridge_fit(Z[[col]], y, 0.0)
            fit.update(intercept=a, coef=b)
            return _make_rule(fit, w, lambda z: a + z[:, [j]] @ b, bar_size)
        eq = _equal_weights_fit(Z, y)
        fit.update(eq)
        a, b, wts = eq["intercept"], eq["coef"], eq["weights"]
        return _make_rule(fit, w, lambda z: a + (z @ wts / z.shape[1]).reshape(-1, 1) @ b, bar_size)

    return make_rule


# --- benchmarks out of sample and criterion (iv) ------------------------------------------------

def _sharpe_or_zero(result, fn) -> tuple:
    """``fn(result)``, or 0 when the daily returns have σ = 0 (a benchmark flat out of sample, card 26 §5)."""
    r = daily_returns(result).to_numpy(dtype=float)
    if r.size >= 2 and np.std(r, ddof=1) == 0:
        return 0.0, True
    return float(fn(result)), False


def benchmark_table(results_x1, results_x2) -> pd.DataFrame:
    """The table of ``benchmark_oos`` from the accounts of each benchmark at costs × 1 and × 2 (one coin, or the
    pooled accounts of ``pooled.benchmark_oos``). A series with σ = 0 gets Sharpe 0 and ``flat`` True."""
    rows = {}
    for name in results_x1:
        s1, flat = _sharpe_or_zero(results_x1[name], report.annual_sharpe)
        s2, _ = _sharpe_or_zero(results_x2[name], report.annual_sharpe)
        sl, _ = _sharpe_or_zero(results_x1[name], report.log_sharpe)
        rows[name] = {"sharpe_x1": s1, "sharpe_x2": s2, "log_sharpe_x1": sl,
                      "final_usdt_x1": float(results_x1[name].daily["equity_usdt"].iloc[-1]), "flat": flat}
    return pd.DataFrame(rows).T.rename_axis("benchmark")


def benchmark_oos(bars, benchmarks, test_periods, *, train_start, purge_days, label_horizon_days,
                  bar_size="1d") -> dict:
    """B1-B5 out of sample (card 26 sections 4-5; E11).

    ``search.run_search(bars, benchmarks, folds, end, mode="expanding", ...)`` refits every benchmark per fold
    on the purged training bars and runs ``backtest.assert_causal`` on every ``rule_k``; its ``chosen`` is
    ignored (benchmarks are not eligible). Each benchmark's out-of-sample account is its own fold rules
    stitched (``search.variant_oos_results``) at costs × 1 and × 2. Returns ``results_x1``, ``results_x2``
    ({name: BacktestResult}), ``table`` (per benchmark: ``sharpe_x1``, ``sharpe_x2``, ``log_sharpe_x1``,
    ``final_usdt_x1``, ``flat``; a series with σ = 0 gets Sharpe 0 and ``flat`` True) and ``run``.

    ``bar_size`` (M3) is passed to ``search.run_search`` (the only ``search`` function here that takes it;
    ``variant_oos_results`` reads it from the run). On 4h every benchmark ``Variant`` declares its
    ``decision_points`` (``intraday.cadence_decision_points``, S13), ``label_horizon_days`` is the label horizon
    in days (31 bars of 4h = 6 days, ``intraday.bars_to_days``), the purge stays in calendar days, and every
    Sharpe reads the calendar-day rows of the accounts (I3; ``backtest.daily_returns``). ``final_usdt_x1`` is
    the last calendar-day row's equity. ``"1h"`` raises ``ValueError`` before anything runs.
    """
    bar_size = _check_bar_size(bar_size)
    folds, end = search.check_folds(test_periods)
    run = search.run_search(bars, benchmarks, folds, end, mode="expanding", train_start=train_start,
                            purge_days=purge_days, label_horizon_days=label_horizon_days, bar_size=bar_size)
    res1 = search.variant_oos_results(bars, benchmarks, run, cost_scale=1.0)
    res2 = search.variant_oos_results(bars, benchmarks, run, cost_scale=2.0)
    return {"results_x1": res1, "results_x2": res2, "table": benchmark_table(res1, res2), "run": run}


CRITERION_IV = "beats every benchmark (catalog refutation)"


def criterion_iv(rep, bench) -> verdict.Criterion:
    """Criterion (iv) of card 26 section 5 (E12): the strategy's net annual Sharpe > the highest of B1-B5.

    sr = ``rep.base["rows"]["strategy"]["sharpe"]``, se its annual SE; margin |sr − max_b| / se;
    sensitivities "costs x2" (sr at costs × 2 > max_b at costs × 2) and "log returns" (log-return Sharpe >
    max_b on log returns); ``upper_bound_only`` False. The benchmarks' dates must equal the strategy's
    (``report.check_same_dates``) at both cost levels.
    """
    report.check_same_dates({"strategy": rep.base["results"]["strategy"], **bench["results_x1"]})
    report.check_same_dates({"strategy": rep.x2["results"]["strategy"], **bench["results_x2"]})
    t = bench["table"]
    sr = float(rep.base["rows"]["strategy"]["sharpe"])
    se = float(rep.base["rows"]["strategy"]["sharpe_se"])
    if not se > 0:
        raise ValueError("the strategy's annual SE must be > 0")
    sr_x2 = float(rep.x2["rows"]["strategy"]["sharpe"])
    sr_log = float(rep.base["uncertainty"]["strategy"]["sharpe_log"])
    max_b = float(t["sharpe_x1"].astype(float).max())
    max_b_x2 = float(t["sharpe_x2"].astype(float).max())
    max_b_log = float(t["log_sharpe_x1"].astype(float).max())
    return verdict.Criterion(name=CRITERION_IV, passed=bool(sr > max_b), margin_se=abs(sr - max_b) / se,
                             sensitivities={"costs x2": bool(sr_x2 > max_b_x2), "log returns": bool(sr_log > max_b_log)},
                             upper_bound_only=False)
