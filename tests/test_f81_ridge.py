"""Tests of src/f81_ridge.py (card 26 sections 4-5; decisions E1-E17). Synthetic data only (no file in data/ is read).

Values marked HAND come from ``experiments/f81-run-decisions-f5.md``, "Hand-computed values" (computed outside the
repo, two independent implementations agree): numbers with atol 1e-9, signals exactly (NaN equals NaN).
"""

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from src import backtest, search
from src import f81_ridge as f81
from src.search import Variant

NAN = np.nan
ATOL = 1e-9


def assert_same(series, expected):
    """Exact equality, NaN equals NaN."""
    np.testing.assert_array_equal(np.asarray(series, dtype=float), np.asarray(expected, dtype=float))


def close_to(a, b):
    return np.allclose(np.asarray(a, dtype=float), np.asarray(b, dtype=float), rtol=0, atol=ATOL, equal_nan=True)


# --- the 40-bar fixture (HAND) ----------------------------------------------------------------------

CLOSE = [100.0, 103.72, 106.94, 112.26, 110.4, 110.27, 109.0, 106.88, 104.33, 101.86, 102.95, 98.99, 99.23, 100.73,
         103.35, 106.76, 110.53, 117.15, 117.15, 119.14, 119.91, 119.44, 117.88, 115.58, 116.01, 110.65, 108.98,
         108.35, 108.97, 110.82, 113.71, 120.28, 121.05, 124.54, 127.27, 128.92, 129.33, 128.51, 129.69, 124.26]
HIGH = [101.0, 104.72, 107.94, 113.26, 113.26, 111.4, 111.27, 110.0, 107.88, 105.33, 103.95, 103.95, 100.23, 101.73,
        104.35, 107.76, 111.53, 118.15, 118.15, 120.14, 120.91, 120.91, 120.44, 118.88, 117.01, 117.01, 111.65,
        109.98, 109.97, 111.82, 114.71, 121.28, 122.05, 125.54, 128.27, 129.92, 130.33, 130.33, 130.69, 130.69]
LOW = [99.0, 99.0, 102.72, 105.94, 109.4, 109.27, 108.0, 105.88, 103.33, 100.86, 100.86, 97.99, 97.99, 98.23, 99.73,
       102.35, 105.76, 109.53, 116.15, 116.15, 118.14, 118.44, 116.88, 114.58, 114.58, 109.65, 107.98, 107.35,
       107.35, 107.97, 109.82, 112.71, 119.28, 120.05, 123.54, 126.27, 127.92, 127.51, 127.51, 123.26]
WIN = dict(ma=3, sd=2, dd=3, hi=2)                                                         # HAND windows
WIN_H = dict(WIN, h=3)

HAND_FEATURES = {                                                                          # HAND, x1-x4
    0: [NAN, NAN, NAN, NAN],
    1: [NAN, NAN, NAN, -0.0095492743],
    2: [0.0327045645, 0.0042085623, 0.0, -0.0092644062],
    3: [0.0429208473, 0.0127114544, 0.0, -0.0088292425],
    17: [0.0508611410, 0.0165919317, 0.0, -0.0084638172],
    18: [0.0191978656, 0.0411311199, 0.0, -0.0084638172],
    29: [0.0131651125, 0.0078692227, 0.0, -0.0089429440],
}
HAND_LABEL_0_6 = [0.1156474235, 0.0624151732, 0.0306639743, -0.0294697273, -0.0324034241, -0.0553729513]   # HAND
HAND_LABEL_35 = 0.0059549304                                                                                # HAND
HAND_MEAN = [0.0039297857, 0.0146057008, -0.0154413084, -0.0242106242]                                     # HAND
HAND_STD = [0.0227309357, 0.0134057830, 0.0170764028, 0.0170020197]                                        # HAND
HAND_INTERCEPT = -0.0012329979                                                                             # HAND
SUNDAYS = [6, 13, 20, 27, 34]
HAND_MODELS = {   # name: (slopes, predictions at the Sundays, signal per block 6-12/13-19/20-26/27-33/34-39)    HAND
    "ridge 0.1": ([0.0287707591, 0.0052015630, 0.0023905917, -0.0076211516],
                  [-0.0200790417, 0.0010110878, -0.0014602285, -0.0189514187, 0.0151604447], [0, 1, 0, 0, 1]),
    "ridge 10": ([0.0021306988, 0.0003150715, 0.0013841703, 0.0012754719],
                 [-0.0021070858, 0.0016108190, 0.0016046068, -0.0034599333, 0.0029004026], [0, 1, 1, 0, 1]),
    "x1": ([0.0266080076], [-0.0153134670, 0.0068534280, 0.0057674142, -0.0162902596, 0.0222647353], [0, 1, 1, 0, 1]),
    "x2": ([0.0028570434], [-0.0027776283, -0.0024497172, -0.0027782120, -0.0029276874, -0.0033301487], [0, 0, 0, 0, 0]),
    "x3": ([0.0188818902], [0.0018189815, 0.0158409194, 0.0158409194, -0.0071430744, 0.0158409194], [1, 1, 1, 0, 1]),
    "x4": ([0.0177407437], [0.0015495039, 0.0137725133, 0.0153995923, -0.0068113045, 0.0158947708], [1, 1, 1, 0, 1]),
    "equal": ([0.0311963686], [-0.0070927940, 0.0114648071, 0.0109650551, -0.0151660074, 0.0145116203], [0, 1, 1, 0, 1]),
}
HAND_RHO = [0.4593126542, 0.0493188438, 0.3259428986, 0.3062442038]                                        # HAND


def fixture_bars():
    idx = pd.date_range("2024-01-01", periods=40, freq="D", tz="UTC")
    return pd.DataFrame({"open": [100.0] + CLOSE[:-1], "high": HIGH, "low": LOW, "close": CLOSE}, index=idx)


def make_model(name):
    if name.startswith("ridge"):
        return f81.make_ridge_rule(float(name.split()[1]), **WIN_H)
    return f81.make_benchmark_rule(name, **WIN_H)


def fitted(name):
    bars = fixture_bars()
    return bars, make_model(name)(bars.iloc[:30])


def block_signal(blocks):
    """Signals on the 40 bars: NaN on 0-5, then one value per Sunday block (HAND table)."""
    return [NAN] * 6 + [blocks[0]] * 7 + [blocks[1]] * 7 + [blocks[2]] * 7 + [blocks[3]] * 7 + [blocks[4]] * 6


# --- ridge_fit (HAND) -------------------------------------------------------------------------------

RIDGE_Z = [[1, 1], [2, 2.2], [-1, -0.8], [-2, -2.4]]                                      # HAND
RIDGE_Y = [1.5, 1.9, -0.1, -1.3]                                                          # HAND
RIDGE_HAND = {0: [0.1714285714, 0.5714285714], 0.25: [0.3344155844, 0.3928571429],        # HAND
              2.5: [0.2478072884, 0.2767140210]}


@pytest.mark.parametrize("lam", sorted(RIDGE_HAND))
def test_ridge_fit_hand(lam):                                                              # HAND
    a, b = f81.ridge_fit(RIDGE_Z, RIDGE_Y, lam)
    assert abs(a - 0.5) <= ATOL
    np.testing.assert_allclose(b, RIDGE_HAND[lam], rtol=0, atol=ATOL)


# --- weekly_signal (HAND) ---------------------------------------------------------------------------

WEEKLY_PRED = [NAN, NAN, NAN, 5, 5, 5, NAN, 5, 5, 5, 5, 5, 5, 0.2, 5, 5, 5, 5, 5, 5, 0.0, 5, 5, 5, 5, 5, 5, NAN,
               5, 5, 5, 5, 5, 5, 0.3, 5]                                                   # HAND
WEEKLY_HAND = [NAN] * 13 + [1] * 7 + [0] * 14 + [1] * 2                                    # HAND


def weekly_pred():
    return pd.Series(WEEKLY_PRED, index=pd.date_range("2024-01-01", periods=36, freq="D", tz="UTC"))


def test_weekly_signal_hand():                                                             # HAND
    out = f81.weekly_signal(weekly_pred())
    assert_same(out, WEEKLY_HAND)
    assert out.name == "signal"
    assert list(np.flatnonzero(out.index.day_of_week == 6)) == [6, 13, 20, 27, 34]


def test_weekly_signal_ignores_non_sundays():
    p = weekly_pred()
    other = p.copy()
    other[other.index.day_of_week != 6] = -7.0                                               # change every non-Sunday
    assert_same(f81.weekly_signal(other), WEEKLY_HAND)


# --- the 40-bar fixture (HAND) ----------------------------------------------------------------------

def test_features_hand():                                                                  # HAND
    X = f81.f81_features(fixture_bars(), **WIN)
    assert list(X.columns) == list(f81.FEATURES)
    for row, vals in HAND_FEATURES.items():
        assert close_to(X.iloc[row].to_numpy(), vals), (row, X.iloc[row].to_numpy())


def test_label_hand():                                                                     # HAND
    y = f81.f81_label(fixture_bars(), h=3)
    assert close_to(y.iloc[:6].to_numpy(), HAND_LABEL_0_6)
    assert abs(y.iloc[35] - HAND_LABEL_35) <= ATOL
    assert y.iloc[36:].isna().all()


def test_training_rows_hand():                                                             # HAND: rows 2…25
    train = fixture_bars().iloc[:30]
    keep = f81.f81_features(train, **WIN).notna().all(axis=1) & f81.f81_label(train, h=3).notna()
    assert list(np.flatnonzero(keep.to_numpy())) == list(range(2, 26))


@pytest.mark.parametrize("name", list(HAND_MODELS))
def test_model_fit_hand(name):                                                             # HAND
    bars, rule = fitted(name)
    slopes, preds, blocks = HAND_MODELS[name]
    fit = rule.fit
    assert fit["n_rows"] == 24
    assert close_to(fit["standardizer"]["mean"].to_numpy(), HAND_MEAN)
    assert close_to(fit["standardizer"]["std"].to_numpy(), HAND_STD)
    assert abs(fit["intercept"] - HAND_INTERCEPT) <= ATOL
    assert close_to(fit["coef"], slopes)
    assert close_to(rule.predict(bars).iloc[SUNDAYS].to_numpy(), preds)
    out = rule(bars)
    assert_same(out, block_signal(blocks))
    assert out.index.equals(bars.index) and out.name == "signal"
    if name == "equal":
        assert close_to(fit["rho"], HAND_RHO)
        assert_same(fit["weights"], [1, 1, 1, 1])


def test_prediction_only_where_every_feature_is_defined():
    bars, rule = fitted("x4")
    pred = rule.predict(bars)
    assert pred.iloc[:2].isna().all()                                                     # row 1 has x4 but not x1-x3
    assert pred.iloc[2:].notna().all()


# --- training features = prediction features ---------------------------------------------------------

def gbm_bars(seed, n=1830, sigma=0.03, start="2017-01-01"):
    """Synthetic GBM candles; the default runs 2017-01-01 -> 2022-01-04."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range(start, periods=n, freq="D", tz="UTC")
    close = 100 * np.exp(np.cumsum(rng.normal(0.0005, sigma, n)))
    open_ = np.r_[100.0, close[:-1]]
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close) * 1.01,
                         "low": np.minimum(open_, close) * 0.99, "close": close}, index=idx)


def test_training_features_equal_prediction_features():
    """Card windows; the training slice starts later than the bars (as a purged training set). Rolling sums
    restarted at another row can differ in the last bits, so the comparison has atol 1e-12."""
    bars = gbm_bars(1)
    train = bars.loc["2018-01-01":"2019-06-30"]
    a = f81.f81_features(train)
    b = f81.f81_features(bars).loc[train.index]
    both = a.notna() & b.notna()
    assert int(both.all(axis=1).sum()) > 300
    np.testing.assert_allclose(a.where(both).to_numpy(), b.where(both).to_numpy(), rtol=0, atol=1e-12)


def test_card_defaults():
    import inspect
    sig = inspect.signature(f81.f81_features).parameters
    assert {k: sig[k].default for k in ("ma", "sd", "dd", "hi")} == {"ma": 200, "sd": 30, "dd": 200, "hi": 20}
    assert inspect.signature(f81.f81_label).parameters["h"].default == 30


# --- causality (backtest.assert_causal), card windows --------------------------------------------------

ALL_RULES = {**{f"ridge {lam:g}": (lambda lam: lambda: f81.make_ridge_rule(lam))(lam) for lam in (0.001, 10)},
             **{k: (lambda k: lambda: f81.make_benchmark_rule(k))(k) for k in ("x1", "x2", "x3", "x4", "equal")}}


def check_dates(rule, bars, lo, n=3):
    """Sundays inside [lo, last bar) where the rule's signal changes (the strongest dates for a weekly rule);
    other Sundays if there are fewer than n changes. Never the last bar."""
    sig = rule(bars)
    days = sig.loc[lo:].index[:-1]
    sun = days[days.day_of_week == 6]
    changes = [d for d in sun if sig.shift(1).loc[d] != sig.loc[d] and pd.notna(sig.shift(1).loc[d])]
    pick = changes if len(changes) >= n else list(sun)
    return [pick[int(j)] for j in np.linspace(0, len(pick) - 1, n)]


@pytest.fixture(scope="module")
def causal_bars():
    return gbm_bars(3, n=1000)


@pytest.mark.parametrize("name", sorted(ALL_RULES))
def test_rules_are_causal(name, causal_bars):
    bars = causal_bars
    rule = ALL_RULES[name]()(bars.iloc[:600])
    dates = check_dates(rule, bars, bars.index[620])
    backtest.assert_causal(rule, bars, dates)


# --- leak test (code A style, T7 of tests/test_search.py) -----------------------------------------------

LEAK_FOLDS = [("2019-01-01", "2020-01-01"), ("2020-01-01", "2021-01-01"), ("2021-01-01", "2022-01-01")]
LEAK_TRAIN_START = "2018-01-01"
RIDGE_VARIANTS = lambda: [Variant(f"ridge_l{lam:g}", make_rule=f81.make_ridge_rule(lam))   # noqa: E731
                          for lam in (0.001, 0.01, 0.1, 1, 10)]
BENCH_VARIANTS = lambda: [Variant(k, make_rule=f81.make_benchmark_rule(k))                  # noqa: E731
                          for k in ("x1", "x2", "x3", "x4", "equal")]


def _leak_run(bars, variants):
    """Card windows, purge = label horizon = 31 days, 3 annual folds 2019-2021, expanding from 2018-01-01.
    The GBM runs 2017-01-01 -> 2022-01-04: the 200-row warm-up ends in July 2017 (before 2018-01-01) and the
    first fold's training bars (2018-01-01 -> 2018-11-30) hold ~130 rows with every feature and the label."""
    folds, end = search.check_folds(LEAK_FOLDS)
    sr = search.run_search(bars, variants, folds, end, train_start=LEAK_TRAIN_START, purge_days=31,
                           label_horizon_days=31)
    res = backtest.run_positions(bars, {"spot": sr.target}, folds[0][0], end)
    return sr, res, folds


def _future_x10(bars, a3):
    future = bars.copy()
    future.loc[future.index >= a3, ["open", "high", "low", "close"]] *= 10
    return future


def _fits(sr):
    return [[rule.fit for rule in rules] for rules in sr.fold_rules]


@pytest.fixture(scope="module")
def leak_bars():
    return gbm_bars(5)


@pytest.mark.parametrize("make_variants", [RIDGE_VARIANTS, BENCH_VARIANTS], ids=["ridge", "benchmarks"])
def test_refit_never_sees_the_future(make_variants, leak_bars):
    bars = leak_bars
    sr, res, folds = _leak_run(bars, make_variants())
    for k, (a, _) in enumerate(folds):                       # make_rule received only dates before a_k - 31 days
        for rule in sr.fold_rules[k]:
            assert rule.fit["n_rows"] > 100
        assert all(last < a - pd.Timedelta(days=31) for last in sr.train[k]["last_received"].values())
    a3 = folds[2][0]
    sr2, res2, _ = _leak_run(_future_x10(bars, a3), make_variants())
    assert sr2.chosen == sr.chosen
    np.testing.assert_array_equal(sr2.in_sample_sharpes, sr.in_sample_sharpes)
    for fold1, fold2 in zip(_fits(sr), _fits(sr2)):
        for p, q in zip(fold1, fold2):
            pd.testing.assert_series_equal(p["standardizer"]["mean"], q["standardizer"]["mean"], check_exact=True)
            pd.testing.assert_series_equal(p["standardizer"]["std"], q["standardizer"]["std"], check_exact=True)
            assert p["intercept"] == q["intercept"]
            np.testing.assert_array_equal(p["coef"], q["coef"])
    up_to = res.daily.index <= a3
    np.testing.assert_array_equal(res2.daily["executed_position"].to_numpy()[up_to],
                                  res.daily["executed_position"].to_numpy()[up_to])
    assert res.daily.index[up_to][-1] == a3


# --- post-run tests (R5 findings 3, 4) ------------------------------------------------------------------

def _future_new_path(bars, a, seed, sigma=0.03):
    """Bars equal to ``bars`` before ``a``; from ``a`` on, the log returns are replaced by an independent GBM path
    (a change of shape, not of scale). Candles are rebuilt as in ``gbm_bars``: open = previous close, high/low =
    max/min(open, close) × 1.01 / 0.99. Rows before ``a`` are copied, so they are bit-identical."""
    after = bars.index >= a
    rng = np.random.default_rng(seed)
    last_close = float(bars["close"].to_numpy()[~after][-1])
    close = last_close * np.exp(np.cumsum(rng.normal(0.0005, sigma, int(after.sum()))))
    open_ = np.r_[last_close, close[:-1]]
    future = bars.copy()
    future.loc[after, "open"] = open_
    future.loc[after, "close"] = close
    future.loc[after, "high"] = np.maximum(open_, close) * 1.01
    future.loc[after, "low"] = np.minimum(open_, close) * 0.99
    return future


def test_future_new_path_changes_shape_only_after_a(leak_bars):
    """Post-inspection, added after the run (R5 findings 3, 4); the rule does not change. Checks the fixture."""
    a = pd.Timestamp("2020-01-01", tz="UTC")
    new = _future_new_path(leak_bars, a, seed=99)
    before = leak_bars.index < a
    pd.testing.assert_frame_equal(new.loc[before], leak_bars.loc[before], check_exact=True)
    ratio = (new["close"] / leak_bars["close"]).loc[~before]
    assert ratio.std() > 0.1                                  # not a constant scale


@pytest.mark.parametrize("make_variants", [RIDGE_VARIANTS, BENCH_VARIANTS], ids=["ridge", "benchmarks"])
def test_refit_never_sees_a_changed_future_path(make_variants, leak_bars):
    """Post-inspection, added after the run (R5 findings 3, 4); the rule does not change.

    For each fold start a_k the log returns from a_k on are replaced by an independent GBM path. The fits of
    every fold ≤ k (standardizer, intercept, slopes), their in-sample Sharpes, the chosen variants and the
    executed positions up to a_k must be bit-identical. Unlike the × 10 test, every feature and label after a_k
    changes, so a leak of any later bar (not only those near a_k) would show."""
    bars = leak_bars
    sr, res, folds = _leak_run(bars, make_variants())
    for k, (a, _) in enumerate(folds):
        sr2, res2, _ = _leak_run(_future_new_path(bars, a, seed=1000 + k), make_variants())
        np.testing.assert_array_equal(sr2.in_sample_sharpes[:k + 1], sr.in_sample_sharpes[:k + 1])
        assert sr2.chosen[:k + 1] == sr.chosen[:k + 1]
        for fold1, fold2 in zip(_fits(sr)[:k + 1], _fits(sr2)[:k + 1]):
            for p, q in zip(fold1, fold2):
                pd.testing.assert_series_equal(p["standardizer"]["mean"], q["standardizer"]["mean"],
                                               check_exact=True)
                pd.testing.assert_series_equal(p["standardizer"]["std"], q["standardizer"]["std"], check_exact=True)
                assert p["intercept"] == q["intercept"]
                np.testing.assert_array_equal(p["coef"], q["coef"])
        up_to = res.daily.index <= a
        assert res.daily.index[up_to][-1] == a
        np.testing.assert_array_equal(res2.daily["executed_position"].to_numpy()[up_to],
                                      res.daily["executed_position"].to_numpy()[up_to])
        if k + 1 < len(folds):                                  # the changed path does reach the later folds
            assert not np.array_equal(sr2.in_sample_sharpes[k + 1:], sr.in_sample_sharpes[k + 1:], equal_nan=True)


def _sunday_check_dates(rule, bars, a, b):
    """Sundays of the fold [a, b) where the rule's signal changes (vs the day before); if none, the first 3
    Sundays of the fold. Never the last bar."""
    sig = rule(bars)
    days = sig.loc[a:b].index
    days = days[(days < b) & (days < bars.index[-1])]
    sun = days[days.day_of_week == 6]
    prev = sig.shift(1)
    changes = [d for d in sun if pd.notna(prev.loc[d]) and pd.notna(sig.loc[d]) and prev.loc[d] != sig.loc[d]]
    return changes if changes else list(sun[:3])


@pytest.mark.parametrize("make_variants", [RIDGE_VARIANTS, BENCH_VARIANTS], ids=["ridge", "benchmarks"])
def test_fold_rules_are_causal_on_sundays(make_variants, leak_bars):
    """Post-inspection, added after the run (R5 findings 3, 4); the rule does not change.

    The in-run checks of ``search.run_search`` use the first, middle and last day of each fold, which are rarely
    Sundays, so for a weekly rule they compare carried values. Here every rule_k of a synthetic run goes through
    ``backtest.assert_causal`` on the Sundays of fold k where its position changes."""
    bars = leak_bars
    sr, _, folds = _leak_run(bars, make_variants())
    n_changes = 0
    for k, (a, b) in enumerate(folds):
        for rule in sr.fold_rules[k]:
            dates = _sunday_check_dates(rule, bars, a, b)
            assert len(dates) > 0 and all(d.day_of_week == 6 for d in dates)
            n_changes += len(dates)
            backtest.assert_causal(rule, bars, dates)
    assert n_changes >= 3 * len(folds)


# --- mutations that must fail ---------------------------------------------------------------------------

def test_mutation_ge_instead_of_gt_fails(monkeypatch):
    monkeypatch.setattr(f81, "_long", lambda p: p >= 0)
    assert not close_to(f81.weekly_signal(weekly_pred()), WEEKLY_HAND)


def test_mutation_ddof0_fails(monkeypatch):
    monkeypatch.setattr(f81, "SIGMA_DDOF", 0)
    X = f81.f81_features(fixture_bars(), **WIN)
    assert not close_to(X["sigma30"].iloc[[2, 3, 17, 18, 29]].to_numpy(),
                        [HAND_FEATURES[r][1] for r in (2, 3, 17, 18, 29)])


def test_mutation_label_h_minus_1_fails(monkeypatch):
    label = f81.f81_label
    monkeypatch.setattr(f81, "f81_label", lambda bars, *, h=30: label(bars, h=h - 1))
    bars, rule = fitted("ridge 0.1")
    slopes = HAND_MODELS["ridge 0.1"][0]
    assert not (abs(rule.fit["intercept"] - HAND_INTERCEPT) <= ATOL and close_to(rule.fit["coef"], slopes))


def test_mutation_feature_read_with_shift_minus_1_is_caught(monkeypatch, causal_bars):
    features = f81.f81_features
    monkeypatch.setattr(f81, "f81_features", lambda bars, **kw: features(bars, **kw).shift(-1))
    bars = causal_bars
    rule = f81.make_ridge_rule(0.001)(bars.iloc[:600])
    with pytest.raises(AssertionError):
        backtest.assert_causal(rule, bars, check_dates(rule, bars, bars.index[620]))
    b, r = fitted("ridge 0.1")
    assert not close_to(r.predict(b).iloc[SUNDAYS].to_numpy(), HAND_MODELS["ridge 0.1"][1])


def test_mutation_standardizer_on_all_bars_is_caught(monkeypatch, leak_bars):
    fit = search.fit_standardizer
    current = {}

    def leaky(_train_rows):                                  # fits on every bar of the run, not the training rows
        return fit(f81.f81_features(current["bars"]).dropna())

    monkeypatch.setattr(search, "fit_standardizer", leaky)
    bars = leak_bars
    current["bars"] = bars
    sr, _, folds = _leak_run(bars, RIDGE_VARIANTS())
    current["bars"] = _future_x10(bars, folds[2][0])
    sr2, _, _ = _leak_run(current["bars"], RIDGE_VARIANTS())
    same = all(p["standardizer"]["mean"].equals(q["standardizer"]["mean"])
               for f1, f2 in zip(_fits(sr), _fits(sr2)) for p, q in zip(f1, f2))
    assert not same                                          # the leak test sees the future through the scaler


# --- benchmark_oos and criterion (iv) -------------------------------------------------------------------

def _flat_make_rule(train):
    def rule(bars):
        return pd.Series(0.0, index=bars.index, name="signal")
    rule.fit = {}
    return rule


@pytest.fixture(scope="module")
def bench(leak_bars):
    variants = [Variant("B1", make_rule=f81.make_benchmark_rule("x1")), Variant("flat", make_rule=_flat_make_rule)]
    return f81.benchmark_oos(leak_bars, variants, LEAK_FOLDS, train_start=LEAK_TRAIN_START, purge_days=31,
                             label_horizon_days=31)


def test_benchmark_oos_table(bench):
    t = bench["table"]
    assert list(t.columns) == ["sharpe_x1", "sharpe_x2", "log_sharpe_x1", "final_usdt_x1", "flat"]
    assert t.loc["flat", "flat"] and t.loc["flat", "sharpe_x1"] == 0 and t.loc["flat", "log_sharpe_x1"] == 0
    assert t.loc["flat", "final_usdt_x1"] == 1000.0
    assert not t.loc["B1", "flat"] and t.loc["B1", "sharpe_x2"] < t.loc["B1", "sharpe_x1"]
    assert set(bench["results_x1"]) == set(bench["results_x2"]) == {"B1", "flat"}


def _fake_rep(strategy_x1, strategy_x2, sr, se, sr_x2, sr_log):
    return SimpleNamespace(
        base={"results": {"strategy": strategy_x1}, "rows": {"strategy": {"sharpe": sr, "sharpe_se": se}},
              "uncertainty": {"strategy": {"sharpe_log": sr_log}}},
        x2={"results": {"strategy": strategy_x2}, "rows": {"strategy": {"sharpe": sr_x2}}})


def test_criterion_iv(bench):
    t = bench["table"]
    s1, s2, sl = (float(t[c].max()) for c in ("sharpe_x1", "sharpe_x2", "log_sharpe_x1"))
    strat1, strat2 = bench["results_x1"]["B1"], bench["results_x2"]["B1"]
    c = f81.criterion_iv(_fake_rep(strat1, strat2, s1 + 0.5, 0.25, s2 - 0.1, sl + 0.1), bench)
    assert c.name == "beats every benchmark (catalog refutation)"
    assert c.passed and abs(c.margin_se - 2.0) <= ATOL and not c.upper_bound_only
    assert c.sensitivities == {"costs x2": False, "log returns": True}
    c = f81.criterion_iv(_fake_rep(strat1, strat2, s1, 0.25, s2, sl), bench)       # equal is not ">"
    assert not c.passed and c.margin_se == 0


def test_criterion_iv_needs_the_same_dates(bench, leak_bars):
    end = bench["results_x1"]["B1"].meta["end"]
    hist = leak_bars.loc[:end]
    other = backtest.run_positions(leak_bars, {"spot": pd.Series(1.0, index=hist.index)}, "2019-02-01", end)
    with pytest.raises(ValueError):
        f81.criterion_iv(_fake_rep(other, bench["results_x2"]["B1"], 1.0, 0.25, 1.0, 1.0), bench)


# --- errors ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("lam", [-0.1, np.inf, np.nan, True, "1"])
def test_bad_lambda(lam):
    with pytest.raises(ValueError):
        f81.ridge_fit(RIDGE_Z, RIDGE_Y, lam)
    with pytest.raises(ValueError):
        f81.make_ridge_rule(lam)


def test_bad_kind():
    with pytest.raises(ValueError):
        f81.make_benchmark_rule("x5")


def test_b5_s_with_zero_sigma():
    Z = np.array([[1, 1, 1, 1], [-1, -1, -1, -1], [1, 1, 1, 1], [-1, -1, -1, -1]], dtype=float)
    y = np.array([1.0, 1.0, -1.0, -1.0])                       # every ρ_j = 0 → every weight 0 → s ≡ 0
    with pytest.raises(ValueError, match="standard deviation 0"):
        f81._equal_weights_fit(Z, y)


@pytest.mark.parametrize("Z, y", [([[1, NAN], [2, 1], [3, 0]], [1, 2, 3]), ([[1, 0], [2, 1], [3, 0]], [1, NAN, 3]),
                                  ([[1.0, 2.0]], [1.0])])
def test_ridge_fit_nan_or_too_few_rows(Z, y):
    with pytest.raises(ValueError):
        f81.ridge_fit(Z, y, 0.1)


def test_bad_window_argument():
    with pytest.raises(ValueError):
        f81.make_ridge_rule(0.1, ma=0)
    with pytest.raises(ValueError):
        f81.make_benchmark_rule("x1", window=3)
