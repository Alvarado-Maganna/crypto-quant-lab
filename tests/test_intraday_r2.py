"""Adjustments after the R2 review of the intraday code (Phase 6, M2; findings H2-H7 of
``experiments/review-intraday-code-f6.md``). H1 (``scripts/run_notebook.py``) is tested in
``tests/test_run_notebook.py``.

Synthetic candles only: no file in data/ is read, and no date of the seen block or the holdout is loaded.
Round-trip counts and HAND times are written by hand in the tests.
"""

import warnings

import numpy as np
import pandas as pd
import pytest

from src import backtest, f81_ridge, features, intraday, kill_switch, metrics, report, search
from src.long_flat import sma_signal
from src.search import Variant

H1 = pd.Timedelta(hours=1)
H4 = pd.Timedelta(hours=4)
DAY = pd.Timedelta(days=1)
NOW = pd.Timestamp("2026-12-14 12:00", tz="UTC")
HOURS_4H = (0, 4, 8, 12, 16, 20)


def ts(s):
    return pd.Timestamp(s, tz="UTC")


def gbm(seed, days, start, bar_size="4h", sigma=0.012, drift=0.0003):
    """Synthetic candles on the 00:00 UTC grid of ``bar_size``, no gaps."""
    rng = np.random.default_rng(seed)
    step = intraday.BAR_HOURS[bar_size]
    n = days * 24 // step
    idx = pd.date_range(start, periods=n, freq=f"{step}h", tz="UTC")
    close = 100 * np.exp(np.cumsum(rng.normal(drift, sigma, n)))
    open_ = np.r_[100.0, close[:-1]] * np.exp(rng.normal(0, sigma / 4, n))
    high = np.maximum(open_, close) * np.exp(np.abs(rng.normal(0, sigma / 2, n)))
    low = np.minimum(open_, close) * np.exp(-np.abs(rng.normal(0, sigma / 2, n)))
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close, "volume": 1.0}, index=idx)


def to_daily(b):
    g = b.groupby(b.index.normalize())
    return pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                         "close": g["close"].last(), "volume": g["volume"].sum()})


def sma_bars(n):
    def rule(b):
        return sma_signal(b["close"], n)
    rule.__name__ = f"sma{n}_bars"
    return rule


def daily_r(res):
    eq = res.daily["equity_usdt"].to_numpy(dtype=float)
    return np.r_[eq[0] / res.meta["initial"] - 1, eq[1:] / eq[:-1] - 1]


def reshape_after(bars, t, seed, lo=0.5, hi=1.5):
    """Every bar opening after ``t`` changed by a different factor per bar and per column (volume included)."""
    out = bars.copy()
    after = out.index > t
    rng = np.random.default_rng(seed)
    for col in ("open", "high", "low", "close", "volume"):
        out.loc[after, col] = out.loc[after, col].to_numpy() * rng.uniform(lo, hi, after.sum())
    out["high"] = out[["open", "high", "low", "close"]].max(axis=1)
    out["low"] = out[["open", "high", "low", "close"]].min(axis=1)
    return out


def quiet(fn, *a, **kw):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return fn(*a, **kw)


# --- H2. missing values of a non-candle series on intraday bars ------------------------------------

def _bars4(n=12, start="2024-01-02"):
    idx = pd.date_range(start, periods=n, freq="4h", tz="UTC")
    o = np.linspace(100, 110, n)
    return pd.DataFrame({"open": o, "high": o + 1, "low": o - 1, "close": o + 0.5}, index=idx)


def test_missing_value_counts_hand():
    nan = np.nan
    idx = pd.date_range("2024-01-02", periods=12, freq="4h", tz="UTC")
    v = pd.Series([nan, nan, 1, nan, 2, 3, nan, nan, 4, nan, nan, nan], index=idx)
    assert features.missing_value_counts(v) == {"before": 2, "middle": 3, "after": 3}
    # [08:00 of 01-02, 08:00 of 01-03): bars 2..7 = 1, NaN, 2, 3, NaN, NaN
    assert features.missing_value_counts(v, ts("2024-01-02 08:00"), ts("2024-01-03 08:00")) == \
        {"before": 0, "middle": 1, "after": 2}
    # a window with no value at all: every bar counts as "before" the first value
    assert features.missing_value_counts(v, ts("2024-01-02 12:00"), ts("2024-01-02 16:00")) == \
        {"before": 1, "middle": 0, "after": 0}
    assert features.missing_value_counts(pd.Series(1.0, index=idx)) == {"before": 0, "middle": 0, "after": 0}
    with pytest.raises(ValueError, match="start"):
        features.missing_value_counts(v, ts("2024-01-03"), ts("2024-01-02"))


def test_join_non_candle_intraday_warns_with_the_three_counts_and_does_not_fill():
    b = _bars4(12)
    s = pd.Series([np.nan, 1, 2, np.nan, 3, 4, 5, 6], index=b.index[2:10])   # bars 2..9; NaN at bars 2 and 5
    with pytest.warns(UserWarning, match=r"before the first value 3, in the middle 1, after the last value 2"):
        out = features.join_non_candle(b, s, "x", bar_size="4h")
    assert int(out["x"].isna().sum()) == 6                                    # C12: NaN stays NaN
    with warnings.catch_warnings():
        warnings.simplefilter("error")                                        # a complete series: no warning
        features.join_non_candle(b, pd.Series(np.arange(12.0), index=b.index), "x", bar_size="4h")


def test_join_non_candle_daily_is_unchanged_no_new_warning():
    d = pd.DataFrame({"open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0},
                     index=pd.date_range("2024-01-01", periods=5, freq="D", tz="UTC"))
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        out = features.join_non_candle(d, pd.Series([np.nan, 1, 2, np.nan, 4], index=d.index), "x")
    assert int(out["x"].isna().sum()) == 2


# --- H3. weekly_signal refuses intraday bars -------------------------------------------------------

def test_weekly_signal_refuses_more_than_one_bar_per_day_and_points_to_c11():
    idx = pd.date_range("2024-01-01", periods=7 * 6, freq="4h", tz="UTC")
    with pytest.raises(ValueError, match="C11"):
        f81_ridge.weekly_signal(pd.Series(1.0, index=idx))
    d = pd.date_range("2024-01-01", periods=14, freq="D", tz="UTC")              # 2024-01-07 is a Sunday
    out = f81_ridge.weekly_signal(pd.Series(np.arange(14) - 6.5, index=d))
    assert out.iloc[:6].isna().all() and (out.iloc[6:13] == 0).all() and out.iloc[13] == 1   # 1d unchanged


# --- H4. every intraday variant declares its decision points (I10) ----------------------------------

def peek_off_midnight(b):
    """SMA(30), except at bars that do not open at 00:00, where it reads the next close: the future."""
    s = sma_signal(b["close"], 30)
    return s.where(~intraday.not_midnight(b.index), b["close"].shift(-1))


def test_assert_causal_intraday_needs_a_declared_cadence():
    b = gbm(23, 40, "2020-01-01")
    t = ts("2020-01-20 12:00")
    with pytest.raises(ValueError, match="decision_points"):
        backtest.assert_causal(sma_bars(20), b, [t], bar_size="4h")
    with pytest.raises(ValueError, match="decision_points"):
        backtest.assert_causal(sma_bars(20), b, [t], bar_size="4h", decision_points="sundays")
    backtest.assert_causal(sma_bars(20), b, [t], bar_size="4h", decision_points=intraday.EVERY_BAR)
    with pytest.raises(AssertionError, match="12:00"):
        backtest.assert_causal(peek_off_midnight, b, [t], bar_size="4h", decision_points=intraday.EVERY_BAR)
    daily = b.loc[b.index == b.index.normalize()]
    backtest.assert_causal(sma_bars(20), daily, [ts("2020-01-20")])            # 1d unchanged: nothing to declare


def test_variant_decision_points_accepts_a_function_or_every_bar():
    Variant("a", rule=sma_bars(5), decision_points=intraday.EVERY_BAR)
    Variant("b", rule=sma_bars(5), decision_points=intraday.cadence_decision_points)
    with pytest.raises(ValueError, match="decision_points"):
        Variant("c", rule=sma_bars(5), decision_points="every bar, please")


def test_run_search_intraday_refuses_a_variant_without_decision_points_before_any_rule_runs():
    b = gbm(5, 200, "2020-01-01")
    folds, end = search.check_folds([("2020-05-01", "2020-06-01"), ("2020-06-01", "2020-07-01")])
    calls = []

    def spy(x):
        calls.append(1)
        return sma_signal(x["close"], 20)
    vs = [Variant("declared", rule=sma_bars(20), decision_points=intraday.EVERY_BAR), Variant("silent", rule=spy)]
    with pytest.raises(ValueError, match=r"'silent'.*decision_points"):
        search.run_search(b, vs, folds, end, train_start="2020-02-01", bar_size="4h")
    assert calls == []


@pytest.fixture(scope="module")
def pair200():
    b4 = gbm(7, 200, "2020-01-01")
    return b4, to_daily(b4)


def _kw(b1):
    return dict(seeds=[1], n_trials_after=1, counter_is_floor=True, n_reps=2, now=NOW, bar_size="4h", daily_bars=b1)


def test_build_report_intraday_needs_decision_points_before_the_rule_runs(pair200):
    b4, b1 = pair200
    calls = []

    def spy(x):
        calls.append(1)
        return sma_signal(x["close"], 30)
    with pytest.raises(ValueError, match="decision_points"):
        report.build_report(b4, spy, "2020-03-01", "2020-07-01", **_kw(b1))
    assert calls == []


def test_build_report_intraday_runs_assert_causal_itself(pair200):
    b4, b1 = pair200
    with pytest.raises(AssertionError, match="uses the future"):
        report.build_report(b4, peek_off_midnight, "2020-03-01", "2020-07-01", decision_points=intraday.EVERY_BAR,
                            **_kw(b1))


def test_build_report_intraday_passes_the_c10_dates(pair200, monkeypatch):
    b4, b1 = pair200
    seen = {}

    class Stop(Exception):
        pass

    def fake(rule, bars, dates, *, bar_size, decision_points):
        seen.update(dates=pd.DatetimeIndex(dates), bar_size=bar_size, dp=decision_points, last=bars.index[-1])
        raise Stop
    monkeypatch.setattr(backtest, "assert_causal", fake)
    with pytest.raises(Stop):
        report.build_report(b4, sma_bars(30), "2020-03-01", "2020-07-01",
                            decision_points=intraday.cadence_decision_points, **_kw(b1))
    d = seen["dates"]
    assert d[0] == ts("2020-03-01") and d.max() == ts("2020-06-30 20:00")     # first and last bar of [start, end)
    assert intraday.cadence_decision_points(d).any() and intraday.not_midnight(d).any()
    assert seen["bar_size"] == "4h" and seen["dp"] is intraday.cadence_decision_points
    assert seen["last"] == ts("2020-07-01")                                    # the bars the rule sees: up to end


def test_build_report_daily_refuses_decision_points():
    b1 = to_daily(gbm(8, 200, "2020-01-01"))
    with pytest.raises(ValueError, match="decision_points"):
        report.build_report(b1, sma_bars(20), "2020-03-01", "2020-07-01", seeds=[1], n_trials_after=1,
                            counter_is_floor=True, n_reps=2, decision_points=intraday.EVERY_BAR)


# --- H5. bars declared smaller than their hours -----------------------------------------------------

def test_bars_with_more_hours_than_the_declared_size_raise():
    b = gbm(3, 10, "2020-01-01").assign(n_hours=4)

    def hold(x):
        return pd.Series(1.0, index=x.index)
    with pytest.raises(ValueError, match="more than 1 hour"):
        backtest.run(b, hold, "2020-01-02", "2020-01-09", bar_size="1h")       # 4h bars declared as 1h
    res = backtest.run(b, hold, "2020-01-02", "2020-01-09", bar_size="4h")
    assert res.meta["missing_bars"] == 0


# --- H6. fall inside the day: peak and trough at the time the value was measured --------------------

def _bars_at(opens_by_time):
    idx = pd.DatetimeIndex([ts(t) for t in opens_by_time])
    o = np.array(list(opens_by_time.values()), dtype=float)
    c = np.r_[o[1:], o[-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c}, index=idx)


def _hold_run(opens, end):
    b = _bars_at({"2024-01-01 20:00": 100.0, **opens})
    return backtest.run_positions(b, {"spot": pd.Series(1.0, index=b.index)}, "2024-01-02", end, bar_size="4h")


def test_fall_inside_day_times_are_the_times_the_values_were_measured():
    h7 = {f"2024-01-02 {h:02d}:00": v for h, v in zip(HOURS_4H, (100, 110, 99, 100, 100, 100))}
    res = _hold_run({**h7, "2024-01-03 00:00": 101}, "2024-01-03")
    f = report.fall_inside_day(res)
    assert f["peak_time"] == ts("2024-01-02 04:00") and f["trough_time"] == ts("2024-01-02 08:00")   # HAND H7
    down = {f"2024-01-02 {h:02d}:00": v for h, v in zip(HOURS_4H, (100, 90, 95, 99, 98, 97))}
    res = _hold_run({**down, "2024-01-03 00:00": 96}, "2024-01-03")
    f = report.fall_inside_day(res)
    assert f["peak_time"] == ts("2024-01-02 00:00")            # the initial balance, measured at the first open
    assert f["trough_time"] == ts("2024-01-02 04:00")


def test_drawdown_stats_initial_time_only_moves_the_clock():
    eq = pd.Series([900.0, 1000.0], index=[ts("2024-01-03"), ts("2024-01-05")])
    base = report.drawdown_stats(eq, 1000.0)
    assert base["peak_to_recovery_days"] == 3                  # 1d default: the initial balance one day before
    moved = report.drawdown_stats(eq, 1000.0, initial_time=ts("2024-01-01"))
    assert moved["peak_to_recovery_days"] == 4
    assert {k: v for k, v in moved.items() if k != "peak_to_recovery_days"} == \
        {k: v for k, v in base.items() if k != "peak_to_recovery_days"}


# --- H7 b. leak tests: cuts at the 6 opening hours of 4h bars ---------------------------------------

LEAK_START, LEAK_END = ts("2020-02-01"), ts("2020-03-20")


@pytest.fixture(scope="module")
def leak_bars():
    return gbm(21, 80, "2020-01-01")


@pytest.mark.parametrize("hour", HOURS_4H)
def test_engine_leak_cut_at_every_4h_open(leak_bars, hour):
    b = leak_bars
    t = ts("2020-02-20") + hour * H1
    base = quiet(backtest.run, b, sma_bars(20), LEAK_START, LEAK_END, bar_size="4h")
    moved = reshape_after(b, t, 100 + hour)
    res = quiet(backtest.run, moved, sma_bars(20), LEAK_START, LEAK_END, bar_size="4h")
    for col in ("target_position", "executed_position"):             # row t + 4h: decided at the close of t
        pd.testing.assert_series_equal(res.bars.loc[:t + H4, col], base.bars.loc[:t + H4, col])
    pd.testing.assert_series_equal(res.bars.loc[:t - H4, "equity_usdt"], base.bars.loc[:t - H4, "equity_usdt"])
    known = base.daily["mark_time"] <= t
    pd.testing.assert_frame_equal(res.daily[known], base.daily[known])
    assert not res.bars.loc[t + 2 * H4:, "target_position"].equals(base.bars.loc[t + 2 * H4:, "target_position"])


@pytest.fixture(scope="module")
def ks_case():
    b = gbm(4, 160, "2020-01-01", sigma=0.03, drift=0.0)
    start, end = ts("2020-02-01"), ts("2020-05-31")
    base = quiet(kill_switch.kill_switch_curve, b, sma_bars(120)(b.loc[:end]), start, end, drawdown=0.15,
                 bar_size="4h")
    assert base["triggered"] and base["exit_reason"] == kill_switch.EXIT_SALE and base["exit_caused_by_switch"]
    return b, start, end, base


@pytest.mark.parametrize("hour", HOURS_4H)
@pytest.mark.parametrize("where", ["before the trigger", "between trigger and exit"])
def test_kill_switch_leak_cut_at_every_4h_open(ks_case, hour, where):
    b, start, end, base = ks_case
    trig_mark = base["result_without"].daily["mark_time"].loc[base["trigger_time"]]   # 00:00 of the next day
    t = (trig_mark - 3 * DAY if where == "before the trigger" else trig_mark) + hour * H1
    moved = reshape_after(b, t, 200 + hour)
    ks = quiet(kill_switch.kill_switch_curve, moved, sma_bars(120)(moved.loc[:end]), start, end, drawdown=0.15,
               bar_size="4h")
    for key in ("result", "result_without"):
        d0, d1 = base[key].daily, ks[key].daily
        known = d0["mark_time"] <= t
        pd.testing.assert_frame_equal(d1[known], d0[known])
        for col in ("target_position", "executed_position"):
            pd.testing.assert_series_equal(ks[key].bars.loc[:t + H4, col], base[key].bars.loc[:t + H4, col])
    if where == "between trigger and exit":
        assert ks["triggered"] and ks["trigger_time"] == base["trigger_time"]
        assert base["exit_time"] == trig_mark + DAY                                # 00:00 two days after the row
        # after the cut the strategy may sell by itself first (a decision after t), never before t and never
        # after the switch's own sale
        assert t < ks["exit_time"] <= trig_mark + DAY


@pytest.mark.parametrize("hour", HOURS_4H)
def test_benchmarks_1_2_leak_cut_at_every_4h_open(leak_bars, hour):
    """Benchmarks 1-2 run on the 1d bars built from the 4h bars: a change after t only reaches day t onward."""
    t = ts("2020-02-20") + hour * H1
    d = t.normalize()
    b1, m1 = to_daily(leak_bars), to_daily(reshape_after(leak_bars, t, 300 + hour))
    for rule in (report._bh_rule, report._sma20_rule):
        r0 = backtest.run(b1, rule, LEAK_START, LEAK_END)
        r1 = backtest.run(m1, rule, LEAK_START, LEAK_END)
        for col in ("target_position", "executed_position"):
            pd.testing.assert_series_equal(r1.daily.loc[:d, col], r0.daily.loc[:d, col])
        pd.testing.assert_series_equal(r1.daily.loc[:d - DAY, "equity_usdt"], r0.daily.loc[:d - DAY, "equity_usdt"])
        assert not r1.daily.loc[d:, "equity_usdt"].equals(r0.daily.loc[d:, "equity_usdt"])


@pytest.mark.parametrize("hour", HOURS_4H)
def test_benchmarks_3_4_leak_cut_at_every_4h_open(leak_bars, hour):
    """Benchmarks 3-4 with the strategy's exposure held fixed (the shuffle uses the whole window by design,
    C8): each random account up to t depends on no price after t."""
    b = leak_bars
    t = ts("2020-02-20") + hour * H1
    strat = quiet(backtest.run, b, sma_bars(20), LEAK_START, LEAK_END, bar_size="4h")
    expo = strat.bars["executed_position"]
    moved = reshape_after(b, t, 400 + hour)
    kw = dict(n_strategies=2, n_reps=3, seed=5, cost_scale=1.0, bar_size="4h")
    runs0 = list(quiet(lambda: list(report._random_results(b, expo, LEAK_START, LEAK_END, **kw))))
    runs1 = list(quiet(lambda: list(report._random_results(moved, expo, LEAK_START, LEAK_END, **kw))))
    assert len(runs0) == len(runs1) == 6
    for (i0, j0, r0), (i1, j1, r1) in zip(runs0, runs1):
        assert (i0, j0) == (i1, j1)
        pd.testing.assert_series_equal(r1.bars["executed_position"], r0.bars["executed_position"])
        pd.testing.assert_series_equal(r1.bars.loc[:t - H4, "equity_usdt"], r0.bars.loc[:t - H4, "equity_usdt"])
        known = r0.daily["mark_time"] <= t
        pd.testing.assert_frame_equal(r1.daily[known], r0.daily[known])


# --- H7 c. N5 on intraday bars: many bars, few round trips (hand count) ------------------------------

def test_n5_intraday_counts_round_trips_not_bars():
    b4 = gbm(9, 800, "2020-01-01", sigma=0.006)
    b1 = to_daily(b4)
    windows = [("2020-03-10", "2020-04-02"), ("2020-06-01 08:00", "2020-06-20"), ("2020-09-01", "2020-09-03 12:00"),
               ("2021-01-05 16:00", "2021-02-01"), ("2021-05-01", "2021-05-02"), ("2021-08-08 04:00", "2021-08-30"),
               ("2021-11-11", "2021-12-01"), ("2022-02-14 20:00", "2022-12-31")]   # the last one is still open at end

    def schedule(b):
        s = pd.Series(0.0, index=b.index)
        for a, z in windows:
            s[(b.index >= ts(a)) & (b.index < ts(z))] = 1.0
        return s
    rep = quiet(report.build_report, b4, schedule, "2020-02-01", "2022-03-01", seeds=[1], n_trials_after=1,
                counter_is_floor=True, n_reps=3, now=NOW, bar_size="4h", daily_bars=b1,
                decision_points=intraday.EVERY_BAR)
    strat = rep.base["results"]["strategy"]
    assert len(strat.bars) > 4_000                                 # many bars inside the window
    assert rep.n5["n_round_trips"] == 8                            # HAND: 7 closed windows + 1 forced exit at end
    assert rep.n5["n_test_days"] == (ts("2022-03-01") - ts("2020-02-01")).days == 759     # 366 + 365 + 28
    assert rep.n5["days_ok"] and not rep.n5["round_trips_ok"] and rep.n5["inconclusive_forced"]


# --- H7 d. a small 1h search report, end to end ----------------------------------------------------

def test_search_report_on_1h_bars_end_to_end():
    full = gbm(13, 200, "2021-01-01", bar_size="1h", sigma=0.005)
    keep = np.random.default_rng(14).random(len(full)) >= 0.01
    keep[:24 * 40] = True
    b = full[keep]
    b1 = to_daily(full)
    folds = [("2021-04-01", "2021-05-01"), ("2021-05-01", "2021-06-01"), ("2021-06-01", "2021-07-01")]
    variants = [Variant("sma48", rule=sma_bars(48), decision_points=intraday.EVERY_BAR),
                Variant("sma240", rule=sma_bars(240), decision_points=intraday.EVERY_BAR)]
    rep = quiet(report.build_search_report, b, variants, folds, train_start="2021-02-01", seeds=[3],
                n_trials_after=2, counter_is_floor=True, n_reps=3, now=NOW, bar_size="1h", daily_bars=b1)
    strat = rep.base["results"]["strategy"]
    n_days = (ts("2021-06-30") - ts("2021-04-01")).days
    assert strat.meta["bar_size"] == "1h" and len(strat.daily) == n_days == rep.base["dsr"]["n_obs"]
    assert rep.window["n_bars"] > 20 * n_days and rep.window["missing_bars"] > 0
    assert rep.base["rows"]["strategy"]["sharpe"] == pytest.approx(metrics.sharpe(daily_r(strat), 365), rel=1e-12)
    main = rep.search["main"]["run"]
    for k, (a, _) in enumerate(main.folds):
        for j, v in enumerate(variants):
            res = quiet(backtest.run, b, v.rule, "2021-02-01", a - 2 * DAY, bar_size="1h")
            assert main.in_sample_sharpes[k, j] == pytest.approx(metrics.sharpe(daily_r(res), 365), rel=1e-12)
    assert rep.settings["bar_size"] == "1h" and rep.x3 is not None and "fall_inside_day" in rep.base
    md = rep.to_markdown()
    assert "1h bars" in md and "protocol v1.2" in md
