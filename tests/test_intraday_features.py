"""Intraday features (Phase 6, M2): funding per bar (C12, I7), the 28 h cadence (C11) and the exact-time join
of non-candle series. Synthetic values only (no file in data/ is read). HAND values from
``experiments/intraday-code-decisions-f6.md`` section 3.
"""

import numpy as np
import pandas as pd
import pytest

from src import backtest, features, intraday
from src.f81_ridge import weekly_signal

H4 = pd.Timedelta(hours=4)


def ts(s):
    return pd.Timestamp(s, tz="UTC")


def prints(values_by_day, drop=()):
    """Funding prints at 00, 08, 16 UTC, in units of 1e-4."""
    idx, vals = [], []
    for d, vs in values_by_day.items():
        for h, v in zip((0, 8, 16), vs):
            t = ts(f"{d} {h:02d}:00")
            if t not in [ts(x) for x in drop]:
                idx.append(t)
                vals.append(v * 1e-4)
    return pd.Series(vals, index=pd.DatetimeIndex(idx))


HAND_PRINTS = {"2024-01-01": (10, 20, 30), "2024-01-02": (1, 2, 3), "2024-01-03": (4, 5, 6)}
BARS12 = pd.date_range("2024-01-02", periods=12, freq="4h", tz="UTC")


# --- a. funding per bar (C12) -----------------------------------------------------------------------

def test_funding_per_bar_hand_all_prints():
    out = features.bar_funding_signal(prints(HAND_PRINTS), BARS12, "4h") * 1e4
    np.testing.assert_allclose(out.to_numpy(), [51, 51, 33, 33, 6, 6, 9, 9, 12, 12, 15, 15], rtol=0, atol=1e-9)


def test_funding_per_bar_hand_missing_print_gives_nan_no_filling():
    out = features.bar_funding_signal(prints(HAND_PRINTS, drop=["2024-01-02 08:00"]), BARS12, "4h") * 1e4
    want = [51, 51, *[np.nan] * 6, 12, 12, 15, 15]
    np.testing.assert_allclose(out.to_numpy(), want, rtol=0, atol=1e-9, equal_nan=True)


def test_funding_print_exactly_at_the_close_is_not_used():
    # the bar opening 04:00 closes 08:00: the 08:00 print is NOT used (strictly before the close, I7)
    base = features.bar_funding_signal(prints(HAND_PRINTS), BARS12, "4h")
    bumped = prints(HAND_PRINTS)
    bumped.loc[ts("2024-01-02 08:00")] = 999e-4
    out = features.bar_funding_signal(bumped, BARS12, "4h")
    assert out.loc[ts("2024-01-02 04:00")] == base.loc[ts("2024-01-02 04:00")]
    assert out.loc[ts("2024-01-02 08:00")] != base.loc[ts("2024-01-02 08:00")]     # the next bar uses it


def test_funding_per_bar_on_1d_equals_daily_funding_signal_and_on_1h():
    p = prints(HAND_PRINTS)
    days = pd.date_range("2024-01-01", periods=3, freq="D", tz="UTC")
    np.testing.assert_allclose(features.bar_funding_signal(p, days, "1d").to_numpy(),
                               features.daily_funding_signal(p)["funding_day"].to_numpy(), rtol=0, atol=1e-15)
    hours = pd.date_range("2024-01-02 07:00", periods=3, freq="h", tz="UTC")     # 07:00 closes 08:00
    np.testing.assert_allclose(features.bar_funding_signal(p, hours, "1h").to_numpy() * 1e4, [51, 33, 33],
                               rtol=0, atol=1e-9)


def test_funding_per_bar_input_checks():
    p = prints(HAND_PRINTS)
    with pytest.raises(ValueError, match="00:00, 08:00 or 16:00"):
        features.bar_funding_signal(pd.concat([p, pd.Series([1e-4], index=[ts("2024-01-03 04:00")])]).sort_index(),
                                    BARS12, "4h")
    with pytest.raises(ValueError, match="grid"):
        features.bar_funding_signal(p, BARS12 + pd.Timedelta(hours=1), "4h")
    late = pd.DatetimeIndex([ts("2025-12-01 00:00")])                 # invented seen-block bar
    from src.validation import HoldoutViolation
    with pytest.raises(HoldoutViolation):
        features.bar_funding_signal(p, late, "4h")


def test_funding_leak_future_prints_do_not_change_past_bars():
    days = {f"2024-01-{d:02d}": tuple(np.random.default_rng(d).uniform(-5, 5, 3)) for d in range(1, 15)}
    p = prints(days)
    idx = pd.date_range("2024-01-02", "2024-01-13 20:00", freq="4h", tz="UTC")
    base = features.bar_funding_signal(p, idx, "4h")
    for t in (ts("2024-01-05 12:00"), ts("2024-01-09 04:00")):
        moved = p.copy()
        later = moved.index >= t + H4                                 # prints at or after the close of bar t
        moved[later] = moved[later].to_numpy() * np.random.default_rng(7).uniform(0.5, 1.5, later.sum())
        out = features.bar_funding_signal(moved, idx, "4h")
        pd.testing.assert_series_equal(out.loc[:t], base.loc[:t])
        assert not out.loc[t + H4:].equals(base.loc[t + H4:])          # the change reaches later bars


def test_funding_leak_through_the_engine():
    """A rule reading the per-bar funding column: positions up to t do not move when later prints change."""
    days = {f"2024-01-{d:02d}": tuple(np.random.default_rng(100 + d).uniform(-5, 5, 3)) for d in range(1, 29)}
    p = prints(days)
    idx = pd.date_range("2024-01-02", "2024-01-27 00:00", freq="4h", tz="UTC")
    rng = np.random.default_rng(3)
    o = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(idx))))
    bars = pd.DataFrame({"open": o, "high": o * 1.01, "low": o * 0.99, "close": o * np.exp(rng.normal(0, 0.005, len(idx)))},
                        index=idx)

    def rule(b):
        return (b["funding"] < b["funding"].rolling(12, min_periods=12).mean()).astype(float).where(
            b["funding"].rolling(12, min_periods=12).mean().notna())
    t = ts("2024-01-15 12:00")
    runs = []
    for series in (p, p.where(p.index < t + H4, p * -3.0)):
        b = features.join_non_candle(bars, features.bar_funding_signal(series, idx, "4h"), "funding", bar_size="4h")
        runs.append(backtest.run(b, rule, "2024-01-06", "2024-01-27", bar_size="4h"))
        backtest.assert_causal(rule, b, [t, ts("2024-01-20 16:00")], bar_size="4h", decision_points=intraday.EVERY_BAR)
    base, moved = runs
    pd.testing.assert_series_equal(moved.bars.loc[:t, "executed_position"], base.bars.loc[:t, "executed_position"])
    assert not moved.bars.loc[t:, "target_position"].equals(base.bars.loc[t:, "target_position"])


# --- b. 28 h cadence (C11) --------------------------------------------------------------------------

def test_cadence_28h_hand():
    idx = pd.date_range("2024-01-06 00:00", "2024-01-15 20:00", freq="4h", tz="UTC")
    pts = idx[intraday.cadence_decision_points(idx)]
    want = ["2024-01-07 00:00", "2024-01-08 04:00", "2024-01-09 08:00", "2024-01-10 12:00", "2024-01-11 16:00",
            "2024-01-12 20:00", "2024-01-14 00:00", "2024-01-15 04:00"]
    assert list(pts) == [ts(x) for x in want]
    assert ts("2024-01-07 00:00").day_name() == "Sunday"
    week = (idx >= ts("2024-01-07")) & (idx < ts("2024-01-14"))
    assert intraday.cadence_decision_points(idx)[week].sum() == 6      # 6 decisions per week, not 6 Sunday bars


def test_cadence_missing_scheduled_bar_means_no_decision_until_the_next():
    idx = pd.date_range("2024-01-07 00:00", "2024-01-14 20:00", freq="4h", tz="UTC")
    idx = idx.drop(ts("2024-01-09 08:00"))                             # a scheduled decision bar is missing
    decide = intraday.cadence_decision_points(idx)
    assert ts("2024-01-09 12:00") not in idx[decide]                   # no decision at the next existing bar
    pred = pd.Series(np.where(idx < ts("2024-01-09"), 1.0, -1.0), index=idx)
    sig = intraday.signal_at_decision_points(pred, decide)
    assert sig.loc[ts("2024-01-09 20:00")] == 1.0                      # the Monday decision still holds
    assert sig.loc[ts("2024-01-10 12:00")] == 0.0                      # next scheduled decision (Wed 12:00)
    assert np.isnan(intraday.signal_at_decision_points(pred, np.zeros(len(idx), bool)).iloc[-1])


def test_signal_at_decision_points_matches_weekly_signal_on_1d():
    idx = pd.date_range("2024-01-01", periods=40, freq="D", tz="UTC")
    pred = pd.Series(np.random.default_rng(5).normal(0, 1, 40), index=idx)
    pred.iloc[13] = np.nan                                             # a Sunday with no forecast
    decide = np.asarray(idx.day_of_week == 6)
    pd.testing.assert_series_equal(intraday.signal_at_decision_points(pred, decide), weekly_signal(pred))
    np.testing.assert_array_equal(intraday.cadence_decision_points(idx, step_hours=168), decide)


def test_cadence_input_checks():
    idx = pd.date_range("2024-01-07", periods=6, freq="4h", tz="UTC")
    for bad in (0, 169, 2.5, True):
        with pytest.raises(ValueError):
            intraday.cadence_decision_points(idx, step_hours=bad)
    with pytest.raises(ValueError, match="time zone"):
        intraday.cadence_decision_points(idx.tz_localize(None))


# --- c. non-candle series on intraday bars ---------------------------------------------------------

def _bars4(n=30, start="2024-01-02"):
    idx = pd.date_range(start, periods=n, freq="4h", tz="UTC")
    o = np.linspace(100, 110, n)
    return pd.DataFrame({"open": o, "high": o + 1, "low": o - 1, "close": o + 0.5}, index=idx)


def test_join_by_exact_open_time_without_filling():
    b = _bars4()
    s = pd.Series(np.arange(len(b), dtype=float), index=b.index)
    s.iloc[5] = np.nan
    with pytest.warns(UserWarning, match="in the middle 1"):          # counted (R2 finding H2), not filled
        out = features.join_non_candle(b, s, "x", bar_size="4h")
    np.testing.assert_array_equal(out["x"].to_numpy(), s.to_numpy())   # NaN stays NaN


def test_daily_series_on_4h_bars_raises_instead_of_five_empty_bars_in_six():
    b = _bars4()
    daily = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0], index=pd.date_range("2024-01-02", periods=5, freq="D", tz="UTC"))
    with pytest.raises(ValueError, match="have no value"):
        features.join_non_candle(b, daily, "x", bar_size="4h")
    gappy = pd.Series(1.0, index=b.index.drop(b.index[10]))
    with pytest.raises(ValueError, match="have no value"):
        features.join_non_candle(b, gappy, "x", bar_size="4h")
    with pytest.raises(ValueError, match="grid"):
        features.join_non_candle(b, pd.Series(1.0, index=b.index + pd.Timedelta(hours=2)), "x", bar_size="4h")
    with pytest.raises(ValueError, match="daily"):
        features.join_non_candle(b, pd.Series(1.0, index=b.index), "x")   # default 1d unchanged
