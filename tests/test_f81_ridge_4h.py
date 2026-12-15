"""Tests of F8.1 on 4h bars (Phase 6, M3; ``experiments/cards-decisions-f6.md`` sections 4 and 5.6, S9-S14).

Synthetic data only: no file in data/ is read and no date of the seen block or the holdout is used.
Values marked HAND come from ``experiments/cards-decisions-f6.md`` section 5.6 (computed outside the repo by two
independent paths): numbers with atol 1e-9, signals exactly (NaN equals NaN).
"""

import inspect

import numpy as np
import pandas as pd
import pytest

from src import backtest, intraday, report, search
from src import f81_ridge as f81
from src.search import Variant

NAN = np.nan
ATOL = 1e-9


def ts(s):
    return pd.Timestamp(s, tz="UTC")


def assert_same(series, expected):
    np.testing.assert_array_equal(np.asarray(series, dtype=float), np.asarray(expected, dtype=float))


def close_to(a, b):
    return np.allclose(np.asarray(a, dtype=float), np.asarray(b, dtype=float), rtol=0, atol=ATOL, equal_nan=True)


# --- the 58-bar 4h fixture (HAND 5.6) --------------------------------------------------------------------

CLOSE = [100.0, 98.69, 97.78, 99.23, 101.32, 100.32, 101.25, 100.53, 99.69, 98.99, 96.27, 96.86, 100.06, 103.18,
         105.41, 107.71, 110.37, 110.24, 109.25, 108.81, 108.03, 109.38, 110.71, 112.08, 113.11, 113.95, 113.01,
         109.82, 106.14, 102.19, 97.55, 92.51, 88.75, 85.41, 84.47, 84.96, 85.2, 86.52, 85.19, 82.07, 80.69, 79.43,
         78.92, 78.3, 77.31, 77.62, 76.81, 77.88, 79.92, 80.6, 81.07, 82.54, 82.92, 82.19, 82.06, 81.76, 82.18,
         83.31]                                                                                         # HAND
MISSING = ["2024-01-08 12:00", "2024-01-10 12:00"]                    # HAND: the second one is a decision bar
WIN_H = dict(ma=3, sd=2, dd=3, hi=2, h=3)                             # HAND windows
DECISION_ROWS = [5, 12, 19, 25, 38, 45, 52]                           # HAND
HAND_INTERCEPT = -0.0131818582                                        # HAND
HAND_FEATURES = {                                                     # HAND, x1-x4
    2: [-0.0105575606, 0.0027739762, -0.0222000000, -0.0318811881],
    21: [0.0058855987, 0.0138687450, 0.0000000000, -0.0090596122],
    32: [-0.0450485994, 0.0081706202, -0.0902101486, -0.0994419077],
    33: [-0.0391495106, 0.0022154221, -0.0767484596, -0.0866217517],
    57: [0.0108392315, 0.0060335933, 0.0000000000, -0.0118609892],
}
HAND_MEAN = [-0.0045146206, 0.0079885614, -0.0215516623, -0.0308632486]                               # HAND
HAND_STD = [0.0216532493, 0.0071731203, 0.0297296790, 0.0295971571]                                   # HAND
HAND_CORR = [0.5595964446, 0.2105659579, 0.5184336320, 0.5077886894]                                  # HAND
HAND_MODELS = {   # name: (slopes, predictions at the 7 decision rows, signal per block)                  HAND
    "ridge 0.1": ([0.0257493149, 0.0116291549, 0.0058835841, 0.0006301781],
                  [0.0174090440, 0.0425550523, -0.0199327697, -0.0045200224, 0.0097299014, -0.0007240863,
                   0.0099955860], [1, 1, 0, 0, 1, 0, 1]),
    "ridge 10": ([0.0026513939, 0.0011227272, 0.0023848555, 0.0023224950],
                 [-0.0086130380, -0.0046647944, -0.0126291585, -0.0092393607, -0.0102735238, -0.0104308974,
                  -0.0080757052], [0, 0, 0, 0, 0, 0, 0]),
    "x1": ([0.0343427329], [-0.0055470947, 0.0317913553, -0.0150555785, 0.0066521317, -0.0142940052,
                            -0.0085376352, 0.0083250014], [0, 1, 0, 1, 0, 0, 1]),
    "x2": ([0.0129225454], [0.0116135712, 0.0060484052, -0.0212227145, -0.0253455244, 0.0117454509,
                            -0.0062665677, -0.0105331646], [1, 1, 0, 0, 1, 0, 0]),
    "x3": ([0.0318165491], [-0.0006799035, 0.0098826196, -0.0039996248, 0.0098826196, -0.0065685956,
                            0.0005884626, 0.0098826196], [0, 1, 0, 1, 0, 1, 1]),
    "x4": ([0.0311632632], [-0.0012663161, 0.0088957881, -0.0036860595, 0.0101547335, -0.0087166999,
                            -0.0029918857, 0.0067678501], [0, 1, 0, 1, 0, 0, 1]),
    "equal": ([0.0444226014], [0.0192064506, 0.0338064820, -0.0141089974, -0.0008542939, 0.0117806821,
                               0.0027009521, 0.0112094493], [1, 1, 0, 0, 1, 1, 1]),
}


def fixture_bars():
    idx = pd.date_range("2024-01-05", periods=60, freq="4h", tz="UTC")
    idx = idx[~idx.isin(pd.DatetimeIndex(MISSING, tz="UTC"))]
    close = np.array(CLOSE)
    open_ = np.r_[100.0, close[:-1]]
    return pd.DataFrame({"open": open_, "high": np.round(np.maximum(open_, close) + 1, 2),
                         "low": np.round(np.minimum(open_, close) - 1, 2), "close": close}, index=idx)


def make_model(name, bar_size="4h"):
    if name.startswith("ridge"):
        return f81.make_ridge_rule(float(name.split()[1]), bar_size=bar_size, **WIN_H)
    return f81.make_benchmark_rule(name, bar_size=bar_size, **WIN_H)


def fitted(name):
    bars = fixture_bars()
    return bars, make_model(name)(bars.iloc[:40])


def block_signal(blocks):
    """The 58 rows: NaN on 0-4, then one value per decision block 5-11 / 12-18 / 19-24 / 25-37 / 38-44 / 45-51 /
    52-57 (HAND table)."""
    edges = DECISION_ROWS + [58]
    out = [NAN] * 5
    for v, a, b in zip(blocks, edges[:-1], edges[1:]):
        out += [v] * (b - a)
    return out


def test_fixture_shape_and_decision_rows():                                                   # HAND
    bars = fixture_bars()
    assert len(bars) == 58
    assert list(np.flatnonzero(intraday.cadence_decision_points(bars.index))) == DECISION_ROWS
    assert ts("2024-01-10 12:00") not in bars.index                                           # a decision bar


def test_features_hand():                                                                     # HAND
    X = f81.f81_features(fixture_bars(), **{k: v for k, v in WIN_H.items() if k != "h"})
    for row, vals in HAND_FEATURES.items():
        assert close_to(X.iloc[row].to_numpy(), vals), (row, X.iloc[row].to_numpy())


def test_training_rows_mean_std_corr_hand():                                                  # HAND: rows 2-35
    train = fixture_bars().iloc[:40]
    X, y = f81._training_rows(train, {k: v for k, v in WIN_H.items() if k != "h"}, 3)
    assert list(train.index.get_indexer(X.index)) == list(range(2, 36))
    assert close_to(X.mean().to_numpy(), HAND_MEAN)
    assert close_to(X.std(ddof=1).to_numpy(), HAND_STD)
    assert close_to([np.corrcoef(X[c], y)[0, 1] for c in f81.FEATURES], HAND_CORR)


@pytest.mark.parametrize("name", list(HAND_MODELS))
def test_model_fit_hand(name):                                                                # HAND
    bars, rule = fitted(name)
    slopes, preds, blocks = HAND_MODELS[name]
    assert rule.fit["n_rows"] == 34
    assert close_to(rule.fit["standardizer"]["mean"].to_numpy(), HAND_MEAN)
    assert close_to(rule.fit["standardizer"]["std"].to_numpy(), HAND_STD)
    assert abs(rule.fit["intercept"] - HAND_INTERCEPT) <= ATOL
    assert close_to(rule.fit["coef"], slopes)
    assert close_to(rule.predict(bars).iloc[DECISION_ROWS].to_numpy(), preds)
    out = rule(bars)
    assert_same(out, block_signal(blocks))
    assert out.index.equals(bars.index) and out.name == "signal"
    assert rule.bar_size == "4h"


# --- ties, a missing decision bar, bar sizes ---------------------------------------------------------------

def test_tie_prediction_exactly_zero_is_flat():                                               # HAND tie
    bars = fixture_bars()
    pred = pd.Series(1.0, index=bars.index)
    pred.iloc[DECISION_ROWS] = 0.0                                                             # every decision is 0.0
    assert_same(f81._decide(pred, "4h"), [NAN] * 5 + [0.0] * 53)
    pred.iloc[DECISION_ROWS[1]] = 1e-300                                                       # > 0: long
    assert_same(f81._decide(pred, "4h"), [NAN] * 5 + [0.0] * 7 + [1.0] * 7 + [0.0] * 39)


def test_rule_decides_with_the_28h_cadence():
    bars, rule = fitted("ridge 0.1")
    assert_same(rule(bars), f81._decide(rule.predict(bars), "4h"))
    assert_same(rule(bars), intraday.signal_at_decision_points(rule.predict(bars),
                                                               intraday.cadence_decision_points(bars.index)))


def test_missing_decision_bar_holds_and_the_next_bar_does_not_decide():                      # S9
    bars = fixture_bars()
    after_missing = bars.index.get_loc(ts("2024-01-10 16:00"))                                 # the bar after it
    assert after_missing == 32 and not intraday.cadence_decision_points(bars.index)[after_missing]
    pred = pd.Series(-1.0, index=bars.index)
    pred.iloc[26:38] = 1.0                                                                     # non-decision bars, incl. 32
    pred.iloc[38:] = 1.0                                                                       # next existing decision: long
    out = f81._decide(pred, "4h")
    assert_same(out.iloc[25:38], [0.0] * 13)                                                   # held from row 25
    assert_same(out.iloc[38:], [1.0] * 20)


def test_bar_size_1h_raises():
    with pytest.raises(ValueError, match="1h"):
        f81.make_ridge_rule(0.1, bar_size="1h")
    with pytest.raises(ValueError, match="1h"):
        f81.make_benchmark_rule("x1", bar_size="1h")
    with pytest.raises(ValueError):
        f81.make_ridge_rule(0.1, bar_size="2h")
    with pytest.raises(ValueError, match="1h"):
        f81.benchmark_oos(fixture_bars(), [], [("2024-01-06", "2024-01-07")], train_start="2024-01-05",
                          purge_days=21, label_horizon_days=1, bar_size="1h")


def test_bar_size_is_keyword_only_and_defaults_to_1d():
    for fn in (f81.make_ridge_rule, f81.make_benchmark_rule, f81.benchmark_oos):
        p = inspect.signature(fn).parameters["bar_size"]
        assert p.default == "1d" and p.kind is inspect.Parameter.KEYWORD_ONLY


@pytest.mark.parametrize("name", ["ridge 0.1", "ridge 10", "x1", "x2", "x3", "x4", "equal"])
def test_1d_explicit_equals_the_default(name):
    idx = pd.date_range("2024-01-01", periods=40, freq="D", tz="UTC")
    b4 = fixture_bars().iloc[:40]
    bars = pd.DataFrame(b4.to_numpy(), index=idx, columns=b4.columns)
    w = dict(WIN_H)
    if name.startswith("ridge"):
        a, b = f81.make_ridge_rule(float(name.split()[1]), **w), f81.make_ridge_rule(float(name.split()[1]),
                                                                                       bar_size="1d", **w)
    else:
        a, b = f81.make_benchmark_rule(name, **w), f81.make_benchmark_rule(name, bar_size="1d", **w)
    ra, rb = a(bars.iloc[:30]), b(bars.iloc[:30])
    assert_same(ra(bars), rb(bars))
    assert_same(ra(bars), f81.weekly_signal(ra.predict(bars)))


def test_1d_rule_on_4h_bars_still_raises():
    bars = fixture_bars()
    rule = f81.make_ridge_rule(0.1, **WIN_H)(bars.iloc[:40])                                  # 1d by default
    with pytest.raises(ValueError, match="daily bars only"):
        rule(bars)


# --- synthetic 4h candles: causality, leak, benchmark_oos ---------------------------------------------------

def gbm4(seed, days=330, start="2019-01-01", sigma=0.01, drop=("2019-08-12 08:00", "2019-09-03 08:00")):
    """Synthetic 4h candles from 2019-01-01 with two missing bars: 2019-08-12 08:00, the bar after Monday's 04:00
    decision, and 2019-09-03 08:00, a decision bar (the Tuesday decision of the 28 h cadence)."""
    rng = np.random.default_rng(seed)
    n = days * 6
    idx = pd.date_range(start, periods=n, freq="4h", tz="UTC")
    close = 100 * np.exp(np.cumsum(rng.normal(0.0002, sigma, n)))
    open_ = np.r_[100.0, close[:-1]]
    bars = pd.DataFrame({"open": open_, "high": np.maximum(open_, close) * 1.004,
                         "low": np.minimum(open_, close) * 0.996, "close": close, "volume": 1.0}, index=idx)
    return bars.drop(pd.DatetimeIndex(list(drop), tz="UTC"))


def daily_of(b4):
    g = b4.groupby(b4.index.normalize())
    return pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                         "close": g["close"].last(), "volume": g["volume"].sum()})


LEAK_FOLDS = [("2019-07-01", "2019-09-01"), ("2019-09-01", "2019-11-01"), ("2019-11-01", "2019-11-25")]
TRAIN_START = "2019-03-01"
PURGE_DAYS = 31                                                          # card 32: stays 31 calendar days (S10)
LABEL_DAYS = intraday.bars_to_days(31, "4h")                             # 31 bars of 4h = 6 days (I5)
CADENCE = intraday.cadence_decision_points
RIDGE_VARIANTS = lambda: [Variant(f"ridge_l{lam:g}", make_rule=f81.make_ridge_rule(lam, bar_size="4h"),  # noqa: E731
                                  decision_points=CADENCE) for lam in (0.001, 0.01, 0.1, 1, 10)]
BENCH_VARIANTS = lambda: [Variant(k, make_rule=f81.make_benchmark_rule(k, bar_size="4h"),               # noqa: E731
                                  decision_points=CADENCE) for k in ("x1", "x2", "x3", "x4", "equal")]


@pytest.fixture(scope="module")
def bars4():
    return gbm4(11)


def test_label_horizon_and_purge_of_card_32():
    assert LABEL_DAYS == 6
    assert search.label_horizon_in_days(label_horizon_bars=31, bar_size="4h") == 6
    assert search.check_purge(PURGE_DAYS, LABEL_DAYS) == 31


def _decision_dates(rule, bars, lo):
    """Decision bars after ``lo`` where the signal changes (the strongest dates), the first decision bars if
    there are fewer than 3 changes, plus a decision bar that does not open at 00:00 UTC."""
    sig = rule(bars)
    idx = bars.index[:-1]
    dec = idx[CADENCE(idx) & (idx >= lo)]
    prev = sig.shift(1)
    changes = [d for d in dec if pd.notna(prev.loc[d]) and prev.loc[d] != sig.loc[d]]
    pick = changes[:3] if len(changes) >= 3 else changes + list(dec[:3])
    late = [d for d in dec if d != d.normalize()]
    return sorted(set(pick + late[len(late) // 2: len(late) // 2 + 1]))


@pytest.mark.parametrize("make", [lambda: f81.make_ridge_rule(0.001, bar_size="4h"),
                                  lambda: f81.make_ridge_rule(10, bar_size="4h")]
                         + [(lambda k: lambda: f81.make_benchmark_rule(k, bar_size="4h"))(k)
                            for k in ("x1", "x2", "x3", "x4", "equal")],
                         ids=["ridge 0.001", "ridge 10", "x1", "x2", "x3", "x4", "equal"])
def test_rules_are_causal_on_4h(make, bars4):
    rule = make()(bars4.loc[:"2019-06-30"])
    dates = _decision_dates(rule, bars4, ts("2019-07-01"))
    assert any(d != d.normalize() for d in dates) and len(dates) >= 3
    backtest.assert_causal(rule, bars4, dates, bar_size="4h", decision_points=CADENCE)


def _run(bars, variants):
    folds, end = search.check_folds(LEAK_FOLDS)
    sr = search.run_search(bars, variants, folds, end, train_start=TRAIN_START, purge_days=PURGE_DAYS,
                           label_horizon_days=LABEL_DAYS, bar_size="4h")
    res = backtest.run_positions(bars, {"spot": sr.target}, folds[0][0], end, bar_size="4h")
    return sr, res, folds


def _reshape_after(bars, cut, seed):
    """Equal to ``bars`` before ``cut``; from ``cut`` on, each of open / high / low / close is multiplied by its own
    random factor per bar and per column (a change of shape, not of scale). Rows before ``cut`` are copied."""
    rng = np.random.default_rng(seed)
    after = bars.index >= cut
    out = bars.copy()
    for col in ("open", "high", "low", "close"):
        out.loc[after, col] = bars.loc[after, col].to_numpy() * np.exp(rng.normal(0, 0.05, int(after.sum())))
    return out


def _fits(sr):
    return [[rule.fit for rule in rules] for rules in sr.fold_rules]


def test_reshape_changes_shape_only_after_the_cut(bars4):
    cut = ts("2019-09-01")
    new = _reshape_after(bars4, cut, 1)
    before = bars4.index < cut
    pd.testing.assert_frame_equal(new.loc[before], bars4.loc[before], check_exact=True)
    ratios = (new / bars4).loc[~before, ["open", "high", "low", "close"]]
    assert ratios["close"].std() > 0.02 and not np.allclose(ratios["close"], ratios["open"])


@pytest.mark.parametrize("make_variants", [RIDGE_VARIANTS, BENCH_VARIANTS], ids=["ridge", "benchmarks"])
def test_refit_never_sees_a_reshaped_future_on_4h(make_variants, bars4):
    sr, res, folds = _run(bars4, make_variants())
    assert sr.bar_size == "4h"
    for k, (a, _) in enumerate(folds):
        assert all(last < a - pd.Timedelta(days=PURGE_DAYS) for last in sr.train[k]["last_received"].values())
        assert all(rule.fit["n_rows"] > 300 for rule in sr.fold_rules[k])
        sr2, res2, _ = _run(_reshape_after(bars4, a, 100 + k), make_variants())
        np.testing.assert_array_equal(sr2.in_sample_sharpes[:k + 1], sr.in_sample_sharpes[:k + 1])
        assert sr2.chosen[:k + 1] == sr.chosen[:k + 1]
        for f1, f2 in zip(_fits(sr)[:k + 1], _fits(sr2)[:k + 1]):
            for p, q in zip(f1, f2):
                pd.testing.assert_series_equal(p["standardizer"]["mean"], q["standardizer"]["mean"], check_exact=True)
                pd.testing.assert_series_equal(p["standardizer"]["std"], q["standardizer"]["std"], check_exact=True)
                assert p["intercept"] == q["intercept"]
                np.testing.assert_array_equal(p["coef"], q["coef"])
        up_to = res.bars.index <= a                                       # positions executed up to the cut
        assert up_to.any()
        np.testing.assert_array_equal(res2.bars["executed_position"].to_numpy()[up_to],
                                      res.bars["executed_position"].to_numpy()[up_to])
        np.testing.assert_array_equal(sr2.target.loc[sr2.target.index < a].to_numpy(),
                                      sr.target.loc[sr.target.index < a].to_numpy())
        if k + 1 < len(folds):                                            # the reshaped future does reach later folds
            assert not np.array_equal(sr2.in_sample_sharpes[k + 1:], sr.in_sample_sharpes[k + 1:], equal_nan=True)


@pytest.fixture(scope="module")
def bench4(bars4):
    return f81.benchmark_oos(bars4, BENCH_VARIANTS(), LEAK_FOLDS, train_start=TRAIN_START, purge_days=PURGE_DAYS,
                             label_horizon_days=LABEL_DAYS, bar_size="4h")


def test_benchmark_oos_4h_end_to_end(bench4, bars4):
    t = bench4["table"]
    names = ["x1", "x2", "x3", "x4", "equal"]
    assert list(t.index) == names
    assert list(t.columns) == ["sharpe_x1", "sharpe_x2", "log_sharpe_x1", "final_usdt_x1", "flat"]
    assert bench4["run"].bar_size == "4h"
    start, end = ts("2019-07-01"), bench4["run"].end
    assert end == ts("2019-11-24")                                           # last end − 1 day (search.check_folds)
    for name in names:
        r1, r2 = bench4["results_x1"][name], bench4["results_x2"][name]
        for r in (r1, r2):
            assert r.meta["bar_size"] == "4h" and r.meta["start"] == start and r.meta["end"] == end
            intraday.check_one_row_per_day(r.daily, start, end)               # daily series: one row per day (I3)
            assert len(r.daily) == (end - start).days and len(r.bars) > 5 * len(r.daily)
        r_day = backtest.daily_returns(r1)
        assert len(r_day) == (end - start).days
        if not t.loc[name, "flat"]:
            assert abs(t.loc[name, "sharpe_x1"] - report.annual_sharpe(r1)) <= 1e-12
            assert abs(t.loc[name, "sharpe_x2"] - report.annual_sharpe(r2)) <= 1e-12
        assert t.loc[name, "final_usdt_x1"] == float(r1.daily["equity_usdt"].iloc[-1])
        assert r2.daily["equity_usdt"].iloc[-1] <= r1.daily["equity_usdt"].iloc[-1]   # costs x 2 cost more
        if r1.daily["cost_usdt"].sum() > 0:
            assert r2.daily["cost_usdt"].sum() > r1.daily["cost_usdt"].sum()
    assert int(t["flat"].sum()) < len(names)                               # the fixture trades


def test_benchmark_oos_4h_positions_change_only_after_decision_bars(bench4, bars4):
    """The executed position of every benchmark changes only at the open that follows a cadence bar, or at the
    first open of a fold, where the stitched account switches to that fold's refitted rule (search.stitch_target;
    the same on 1d)."""
    idx = bars4.index
    fold_starts = pd.DatetimeIndex([ts(a) for a, _ in LEAK_FOLDS])
    after_decision = pd.Index(idx[1:][CADENCE(idx)[:-1]]).union(fold_starts)
    for name, r in bench4["results_x1"].items():
        pos = r.bars["executed_position"]
        moves = pos.index[1:][pos.to_numpy()[1:] != pos.to_numpy()[:-1]]
        assert len(moves) > 0 or bench4["table"].loc[name, "flat"]
        assert moves.isin(after_decision).all(), name


def test_benchmark_oos_4h_needs_declared_decision_points(bars4):
    undeclared = [Variant(k, make_rule=f81.make_benchmark_rule(k, bar_size="4h")) for k in ("x1", "x2")]
    with pytest.raises(ValueError, match="decision_points"):
        f81.benchmark_oos(bars4, undeclared, LEAK_FOLDS, train_start=TRAIN_START, purge_days=PURGE_DAYS,
                          label_horizon_days=LABEL_DAYS, bar_size="4h")
