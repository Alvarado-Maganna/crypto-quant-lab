"""Tests for src/backtest.py with synthetic candles only (no data, no network).

Hand cases inject a flat cost (10 bps fee per side, no spread or impact) through the private
``backtest._run_positions(..., cost=...)``: the same checks and the same engine as ``run_positions``,
with an explicit cost function instead of the module's spot taker cost.
"""

import warnings
from functools import partial

import numpy as np
import pandas as pd
import pytest

from src import backtest
from src.costs import SPOT, TAKER, per_side_parts
from src.validation import DEV_END, HoldoutViolation

FLAT_10BPS = partial(per_side_parts, venue=SPOT, order_type=TAKER, spread_impact=False)


# --- synthetic generators -------------------------------------------------------------------------

def gbm_bars(seed, n=600, sigma=0.04, start="2018-01-01"):
    """Daily synthetic candles: GBM closes, a small gap to the next open, high/low around them."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range(start, periods=n, freq="D", tz="UTC")
    close = 100.0 * np.exp(np.cumsum(rng.normal(0.0, sigma, n)))
    open_ = np.r_[100.0, close[:-1]] * np.exp(rng.normal(0.0, sigma / 4, n))
    high = np.maximum(open_, close) * np.exp(np.abs(rng.normal(0.0, sigma / 2, n)))
    low = np.minimum(open_, close) * np.exp(-np.abs(rng.normal(0.0, sigma / 2, n)))
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close, "volume": 1.0}, index=idx)


def bars_from(opens, closes, start="2024-01-01", end=None):
    """Daily candles with the given opens and closes (high = max, low = min)."""
    o, c = np.asarray(opens, dtype=float), np.asarray(closes, dtype=float)
    idx = (pd.date_range(end=end, periods=len(o), freq="D", tz="UTC") if end is not None
           else pd.date_range(start, periods=len(o), freq="D", tz="UTC"))
    return pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c}, index=idx)


def flat_bars(n=20, end=None, start="2024-01-01"):
    return bars_from(np.full(n, 100.0), np.full(n, 100.0), start=start, end=end)


def sma20_rule(bars):
    c = bars["close"]
    sma = c.rolling(20, min_periods=20).mean()
    return (c > sma).astype(float).where(sma.notna())


def series(values, bars):
    return pd.Series(np.asarray(values, dtype=float), index=bars.index)


def spy_rule():
    """A rule that records every call (the bars it received) and returns all zeros."""
    calls = []

    def rule(b):
        calls.append(b.index.max())
        return pd.Series(0.0, index=b.index)
    return rule, calls


# --- b. hand cases --------------------------------------------------------------------------------

# Active days open at 100, 110, 99; the next open after the third is 108.9. Candle 0 is filler (its
# close decides day 1); candle 4 is dropped by build_segments (it only gives the next open).
HAND_OPENS = [100.0, 100.0, 110.0, 99.0, 108.9]
HAND_CLOSES = [100.0, 110.0, 99.0, 108.9, 108.9]
HAND_CASES = {
    # case: (executed positions on days 1-3, expected equity after each day, round trips)
    "A": ((1, 1, 0), (1_098.901099, 989.010989, 988.021978), 1),
    "B": ((1, 1, 1), (1_098.901099, 989.010989, 1_086.824176), 1),
    "C": ((0, 0, 0), (1_000.000000, 1_000.000000, 1_000.000000), 0),
    "D": ((1, 0, 1), (1_098.901099, 1_097.802198, 1_205.169665), 2),
}


def hand_run(executed):
    bars = bars_from(HAND_OPENS, HAND_CLOSES)
    target = series([*executed, 0.0, 0.0], bars)          # decided at closes 0-2 -> executed on days 1-3
    return backtest._run_positions(bars, {"spot": target}, bars.index[1], cost=FLAT_10BPS)


@pytest.mark.parametrize("case", list(HAND_CASES))
def test_hand_cases(case):
    executed, expected, round_trips = HAND_CASES[case]
    res = hand_run(executed)
    assert len(res.daily) == 3
    np.testing.assert_array_equal(res.daily["executed_position"].to_numpy(), executed)
    np.testing.assert_array_equal(res.daily["price"].to_numpy(), [100.0, 110.0, 99.0])
    np.testing.assert_array_equal(res.daily["exit_price"].to_numpy(), [110.0, 99.0, 108.9])
    np.testing.assert_allclose(res.daily["equity_usdt"].to_numpy(), expected, rtol=0, atol=1e-6)
    assert int((res.trades["side"] == "buy").sum()) == round_trips


def test_hand_case_b_before_the_final_sale():
    res = hand_run((1, 1, 1))
    final_sale_cost = res.trades["cost_usdt"].iloc[-1]
    assert res.trades["side"].iloc[-1] == "sell"
    assert res.daily["equity_usdt"].iloc[-1] + final_sale_cost == pytest.approx(1_087.912088, abs=1e-6)


# --- c. future invariance -------------------------------------------------------------------------

def test_future_candles_do_not_change_the_past():
    bars = gbm_bars(11)
    start = bars.index[30]
    base = backtest.run(bars, sma20_rule, start)
    rng = np.random.default_rng(12)
    for pos in (60, 250, 450):
        t = bars.index[pos]
        moved = bars.copy()
        after = moved.index > t
        factor = rng.uniform(0.5, 1.5, after.sum())
        for col in ("open", "high", "low", "close"):
            moved.loc[after, col] = moved.loc[after, col].to_numpy() * factor
        res = backtest.run(moved, sma20_rule, start)
        for col in ("target_position", "executed_position"):
            pd.testing.assert_series_equal(res.daily.loc[:t, col], base.daily.loc[:t, col])
        before = t - pd.Timedelta(days=1)
        pd.testing.assert_series_equal(res.daily.loc[:before, "equity_usdt"], base.daily.loc[:before, "equity_usdt"])
        assert not res.daily["equity_usdt"].equals(base.daily["equity_usdt"])   # the change is real


def test_assert_causal_passes_for_sma_and_fails_for_a_cheat():
    bars = gbm_bars(13)
    dates = bars.index[25::10]
    backtest.assert_causal(sma20_rule, bars, dates)

    def cheat(b):
        c = b["close"]
        return (c.shift(-1) > c).astype(float)
    with pytest.raises(AssertionError, match="uses the future"):
        backtest.assert_causal(cheat, bars, dates)


def test_assert_causal_rejects_useless_check_dates():
    bars = gbm_bars(14, n=60)
    with pytest.raises(ValueError, match="not a candle"):
        backtest.assert_causal(sma20_rule, bars, [bars.index[10] + pd.Timedelta(hours=12)])
    with pytest.raises(ValueError, match="not a candle"):
        backtest.assert_causal(sma20_rule, bars, [bars.index[-1] + pd.Timedelta(days=1)])
    with pytest.raises(ValueError, match="last candle"):
        backtest.assert_causal(sma20_rule, bars, [bars.index[30], bars.index[-1]])


# --- d. t+1 delay ---------------------------------------------------------------------------------

def test_signal_is_executed_at_the_next_open():
    bars = gbm_bars(21, n=12)
    k = 5                                                   # the signal turns 1 at the close of day k
    target = series([0.0] * k + [1.0] * (len(bars) - k), bars)
    res = backtest.run_positions(bars, {"spot": target}, bars.index[1])
    d = res.daily
    assert d.loc[bars.index[k], "executed_position"] == 0.0
    assert d.loc[bars.index[k + 1], "executed_position"] == 1.0
    buy = res.trades[res.trades["side"] == "buy"].iloc[0]
    assert buy["time"] == bars.index[k + 1]
    assert buy["price"] == bars["open"].iloc[k + 1]


# --- e. synthetic look-ahead ----------------------------------------------------------------------

def test_look_ahead_rule_loses_when_executed_honestly():
    n = 41
    opens, closes = [100.0], []
    for i in range(n):
        closes.append(opens[-1] * (1.1 if i % 2 == 0 else 0.9))   # up day, then down day, ...
        opens.append(closes[-1])                                  # next open = this close
    bars = bars_from(opens[:n], closes)

    def up_today(b):
        return (b["close"] > b["open"]).astype(float)

    # (a) honest: decided at the close, executed at the next open -> holds the down days
    honest = backtest.run(bars, up_today, bars.index[1])
    assert honest.daily["equity_usdt"].iloc[-1] < 1_000.0

    # (b) the same signal moved one day earlier = exposed on the same day it decides (look-ahead)
    cheat_target = up_today(bars).shift(-1).fillna(0.0)
    cheat = backtest.run_positions(bars, {"spot": cheat_target}, bars.index[1])
    assert cheat.daily["equity_usdt"].iloc[-1] > 1_000.0

    # (c) a rule that reads tomorrow's close is caught by assert_causal
    def peeks(b):
        return (b["close"].shift(-1) > b["close"]).astype(float)
    with pytest.raises(AssertionError, match="uses the future"):
        backtest.assert_causal(peeks, bars, bars.index[1:-1])


# --- f. holdout -----------------------------------------------------------------------------------

def test_holdout_rows_raise_before_the_rule_is_called():
    seen_day = flat_bars(end="2025-12-01")                  # last candle 2025-12-01: the seen block
    with pytest.raises(HoldoutViolation):
        backtest.run_positions(seen_day, {"spot": series(np.ones(20), seen_day)}, seen_day.index[1])
    rule, calls = spy_rule()
    with pytest.raises(HoldoutViolation):
        backtest.run(seen_day, rule, seen_day.index[1])
    assert not calls

    bars = flat_bars(end="2025-11-30")
    late = pd.concat([bars, bars.iloc[[-1]].set_axis(pd.DatetimeIndex(["2026-12-01"], tz="UTC"))])
    with pytest.raises(HoldoutViolation):
        backtest.run_positions(late, {"spot": series(np.ones(len(late)), late)}, late.index[1])
    rule, calls = spy_rule()
    with pytest.raises(HoldoutViolation):
        backtest.run(late, rule, late.index[1])
    assert not calls


def test_end_after_dev_end_raises_before_the_rule_is_called():
    bars = flat_bars(end="2025-11-30")
    with pytest.raises(HoldoutViolation):
        backtest.run_positions(bars, {"spot": series(np.ones(20), bars)}, bars.index[1], end="2025-12-01")
    rule, calls = spy_rule()
    with pytest.raises(HoldoutViolation):
        backtest.run(bars, rule, bars.index[1], end="2025-12-01")
    assert not calls


def test_target_with_holdout_rows_raises():
    bars = flat_bars(end="2025-11-30")
    for last in ("2026-12-01", "2025-12-01"):
        idx = bars.index.append(pd.DatetimeIndex([last], tz="UTC"))
        target = pd.Series(1.0, index=idx)
        with pytest.raises(HoldoutViolation):
            backtest.run_positions(bars, {"spot": target}, bars.index[1])


def test_target_longer_than_bars_is_not_trimmed():
    bars = flat_bars(end="2025-06-30")
    longer = pd.Series(1.0, index=pd.date_range(bars.index[0], periods=len(bars) + 5, freq="D", tz="UTC"))
    with pytest.raises(ValueError, match="no trimming"):
        backtest.run_positions(bars, {"spot": longer}, bars.index[1])


def test_check_order_holdout_before_columns():
    bars = flat_bars(end="2025-12-01").drop(columns="low")  # tz-aware, holdout row, missing column
    with pytest.raises(HoldoutViolation):
        backtest.run_positions(bars, {"spot": series(np.ones(20), bars)}, bars.index[1])


def test_bars_ending_on_dev_end_run():
    bars = gbm_bars(31, n=60)
    bars.index = pd.date_range(end="2025-11-30", periods=60, freq="D", tz="UTC")
    res = backtest.run(bars, sma20_rule, bars.index[25])
    assert res.daily.index.max() <= DEV_END
    assert len(res.trades) and res.trades["time"].max() <= DEV_END
    assert res.meta["end"] <= DEV_END
    res2 = backtest.run(bars, sma20_rule, bars.index[25], end="2025-11-30")
    pd.testing.assert_frame_equal(res2.daily, res.daily)


def test_end_and_start_must_be_dates():
    bars = flat_bars(end="2025-11-30")
    ones = {"spot": series(np.ones(20), bars)}
    with pytest.raises(ValueError, match="00:00"):
        backtest.run_positions(bars, ones, bars.index[1], end="2025-11-30 12:00")
    with pytest.raises(ValueError, match="00:00"):
        backtest.run_positions(bars, ones, bars.index[1] + pd.Timedelta(hours=6))


def test_rule_never_sees_data_after_end():
    bars = gbm_bars(32, n=200)
    end = bars.index[120]
    seen = []

    def spy(b):
        seen.append(b.index.max())
        return sma20_rule(b)
    res = backtest.run(bars, spy, bars.index[25], end=end)
    assert max(seen) <= end
    assert res.meta["end"] <= end and res.daily.index.max() < end


# --- daily candles and missing days ---------------------------------------------------------------

def test_hourly_or_unordered_bars_raise():
    hourly = flat_bars(n=48)
    hourly.index = pd.date_range("2024-01-01", periods=48, freq="h", tz="UTC")
    with pytest.raises(ValueError, match="daily"):
        backtest.run_positions(hourly, {"spot": series(np.ones(48), hourly)}, hourly.index[1])
    bars = flat_bars()
    unordered = bars.iloc[::-1]
    with pytest.raises(ValueError, match="increasing"):
        backtest.run_positions(unordered, {"spot": series(np.ones(20), unordered)}, bars.index[1])
    dup = pd.concat([bars, bars.iloc[[5]]]).sort_index()
    with pytest.raises(ValueError, match="increasing"):
        backtest.run_positions(dup, {"spot": series(np.ones(len(dup)), dup)}, bars.index[1])


def test_missing_days_are_reported_not_filled():
    bars = gbm_bars(61, n=120)
    gappy = bars.drop(bars.index[60:70])                    # 10 consecutive candles removed
    with pytest.warns(UserWarning, match="missing"):
        res = backtest.run(gappy, sma20_rule, gappy.index[30])
    assert res.meta["gap_rows"] == 1 and res.meta["gap_days"] == 10
    assert res.daily.index.to_series().diff().dt.days.max() == 11   # the row before the hole spans 11 days

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        clean = backtest.run(bars, sma20_rule, bars.index[30])
    assert clean.meta["gap_rows"] == 0 and clean.meta["gap_days"] == 0


# --- g. invalid inputs ----------------------------------------------------------------------------

def test_invalid_inputs():
    bars = flat_bars()
    ones = series(np.ones(len(bars)), bars)
    start = bars.index[1]
    with pytest.raises(NotImplementedError, match="Phase 5"):
        backtest.run_positions(bars, {"perp": ones}, start)
    with pytest.raises(NotImplementedError, match="Phase 5"):
        backtest.run_positions(bars, {"spot": ones, "perp": ones}, start)
    with pytest.raises(ValueError, match="spot"):
        backtest.run_positions(bars, {}, start)
    with pytest.raises(TypeError):
        backtest.run_positions(bars, {"spot": ones.to_numpy()}, start)
    with pytest.raises(ValueError):
        backtest.run_positions(bars, {"spot": ones * -1}, start)
    with pytest.raises(NotImplementedError, match="fractional"):
        backtest.run_positions(bars, {"spot": ones * 0.5}, start)
    with pytest.raises(ValueError, match="leverage"):
        backtest.run_positions(bars, {"spot": ones * 2.0}, start)
    with_nan = ones.copy()
    with_nan.iloc[5] = np.nan                               # executed on day 6, an active day
    with pytest.raises(ValueError, match="NaN"):
        backtest.run_positions(bars, {"spot": with_nan}, start)
    naive = bars.tz_localize(None)
    with pytest.raises(ValueError):
        backtest.run_positions(naive, {"spot": ones.tz_localize(None)}, start)
    for scale in (0.0, -1.0, np.nan, np.inf):
        with pytest.raises(ValueError, match="cost_scale"):
            backtest.run_positions(bars, {"spot": ones}, start, cost_scale=scale)
    for initial in (0.0, -5.0, np.nan):
        with pytest.raises(ValueError, match="initial"):
            backtest.run_positions(bars, {"spot": ones}, start, initial=initial)
    with pytest.raises(ValueError, match="start"):
        backtest.run_positions(bars, {"spot": ones}, bars.index[10], end=bars.index[5])
    with pytest.raises(ValueError):
        backtest.run_positions(bars.drop(columns="low"), {"spot": ones}, start)


def test_nan_before_the_account_starts_is_allowed():
    bars = flat_bars()
    target = series(np.ones(len(bars)), bars)
    target.iloc[0] = np.nan                                 # executed on day 1, before start = day 2
    res = backtest.run_positions(bars, {"spot": target}, bars.index[2])
    assert res.daily.index[0] == bars.index[2]


def test_cost_model_in_meta_and_no_silent_zero_cost():
    bars = flat_bars()
    target = {"spot": series(np.ones(len(bars)), bars)}
    assert backtest.run_positions(bars, target, bars.index[1]).meta["cost_model"] == \
        "costs.per_side_parts(spot, taker)"
    assert backtest._run_positions(bars, target, bars.index[1], cost=FLAT_10BPS).meta["cost_model"] == "custom"
    with pytest.raises(ValueError, match="cost"):
        backtest._run_positions(bars, target, bars.index[1], cost=None)


# --- h. format ------------------------------------------------------------------------------------

def test_output_format():
    bars = gbm_bars(41)
    res = backtest.run(bars, sma20_rule, bars.index[30])
    assert list(res.daily.columns) == ["target_position", "executed_position", "price", "exit_price",
                                       "cost_usdt", "equity_usdt"]
    assert list(res.trades.columns) == ["time", "side", "price", "qty", "notional_usdt", "cost_usdt",
                                        "fee_usdt", "spread_impact_usdt", "stress_usdt"]
    assert str(res.daily.index.tz) == "UTC" and res.daily.index.is_monotonic_increasing
    assert res.trades["time"].is_monotonic_increasing and str(res.trades["time"].dt.tz) == "UTC"
    assert set(res.trades["side"]) <= {"buy", "sell"}
    np.testing.assert_allclose(res.trades["cost_usdt"],
                               res.trades[["fee_usdt", "spread_impact_usdt", "stress_usdt"]].sum(axis=1))
    assert res.daily["cost_usdt"].sum() == pytest.approx(res.trades["cost_usdt"].sum(), abs=1e-9)
    assert set(res.meta) == {"start", "end", "initial", "cost_scale", "cost_model", "timing", "venue",
                             "order_type", "n_days", "gap_rows", "gap_days"}
    assert res.meta["timing"] == "next_open" and res.meta["n_days"] == len(res.daily)

    r = backtest.daily_returns(res)
    assert len(r) == len(res.daily) and r.index.equals(res.daily.index)
    assert np.prod(1 + r.to_numpy()) == pytest.approx(res.daily["equity_usdt"].iloc[-1] / 1_000.0, rel=1e-12)


# --- i. window ------------------------------------------------------------------------------------

def test_account_starts_flat_at_start_even_if_the_signal_was_already_long():
    bars = gbm_bars(51, n=120)
    target = series(np.ones(len(bars)), bars)
    start = bars.index[50]
    res = backtest.run_positions(bars, {"spot": target}, start)
    assert res.daily.index[0] >= start
    assert res.daily["executed_position"].iloc[0] == 1.0
    first = res.trades.iloc[0]
    assert first["side"] == "buy" and first["time"] == res.daily.index[0]
    assert res.trades.iloc[0]["notional_usdt"] < 1_000.0     # bought with the initial 1,000 USDT
