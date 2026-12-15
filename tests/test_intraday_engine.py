"""Intraday engine (Phase 6, M2): HAND values, an independent second loop, the anchor property, edges and
leak tests. Synthetic candles only: no file in data/ is read, and no date of the seen block (2025-12-01 ->
2026-11-30) or the holdout is loaded; the boundary tests use invented candles with those dates.

Values marked HAND come from ``experiments/intraday-code-decisions-f6.md`` section 3 (computed twice outside
the repo with exact fractions). Start 1,000 USDT, 10 bps per side (``FLAT_10BPS``), tolerance 1e-6.
"""

import warnings
from functools import partial

import numpy as np
import pandas as pd
import pytest

from src import backtest, intraday
from src.costs import SPOT, TAKER, per_side_parts
from src.long_flat import sma_signal
from src.report import fall_inside_day
from src.validation import HoldoutViolation

FLAT_10BPS = partial(per_side_parts, venue=SPOT, order_type=TAKER, spread_impact=False)
REAL_COST = partial(per_side_parts, venue=SPOT, order_type=TAKER)
DAY = pd.Timedelta(days=1)
H4 = pd.Timedelta(hours=4)


def ts(s):
    return pd.Timestamp(s, tz="UTC")


# --- builders -------------------------------------------------------------------------------------

def bars_at(opens_by_time, closes=None):
    """Candles with the given opens (dict time -> open); close = next open unless given."""
    idx = pd.DatetimeIndex([ts(t) for t in opens_by_time])
    o = np.array(list(opens_by_time.values()), dtype=float)
    c = np.r_[o[1:], o[-1]] if closes is None else np.asarray(closes, dtype=float)
    return pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c}, index=idx)


def day(d, opens, hours=(0, 4, 8, 12, 16, 20)):
    return {f"{d} {h:02d}:00": v for h, v in zip(hours, opens)}


def gbm4(seed, days=120, start="2020-01-01", sigma=0.012, bar_size="4h"):
    """Synthetic intraday candles on the 00:00 UTC grid, no gaps."""
    rng = np.random.default_rng(seed)
    step = intraday.BAR_HOURS[bar_size]
    n = days * 24 // step
    idx = pd.date_range(start, periods=n, freq=f"{step}h", tz="UTC")
    close = 100 * np.exp(np.cumsum(rng.normal(0.0002, sigma, n)))
    open_ = np.r_[100.0, close[:-1]] * np.exp(rng.normal(0, sigma / 4, n))
    high = np.maximum(open_, close) * np.exp(np.abs(rng.normal(0, sigma / 2, n)))
    low = np.minimum(open_, close) * np.exp(-np.abs(rng.normal(0, sigma / 2, n)))
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close, "volume": 1.0}, index=idx)


def to_daily(b4):
    """1d candles compounded from complete 4h candles (open of 00:00, close of 20:00)."""
    g = b4.groupby(b4.index.normalize())
    return pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                         "close": g["close"].last(), "volume": g["volume"].sum()})


def hand_run(opens, executed, end="2024-01-04", cost=FLAT_10BPS):
    """One filler bar before D1 (its close decides the first bar); executed positions per bar."""
    b = bars_at({"2024-01-01 20:00": 100.0, **opens})
    target = pd.Series(np.r_[executed, np.zeros(len(b) - len(executed))], index=b.index)
    return backtest._run_positions(b, {"spot": target}, "2024-01-02", end, cost=cost, bar_size="4h")


D1 = day("2024-01-02", [100, 102, 104, 103, 101, 105])
D2 = day("2024-01-03", [110, 108, 106, 109, 111, 107])
END112 = {"2024-01-04 00:00": 112}
H5_OPENS = {**D1, **day("2024-01-04", [120, 118, 121, 119, 122], hours=(4, 8, 12, 16, 20)), "2024-01-05 00:00": 125}
H7_OPENS = {**day("2024-01-02", [100, 110, 99, 100, 100, 100]), "2024-01-03 00:00": 101}

HAND = {   # case: (opens, executed positions per bar, end, daily equity, late_marks, empty_days, end_mark_early)
    "H1": ({**D1, **D2, **END112}, [0, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1], "2024-01-04",
           (988.217665, 1042.068291), 0, 0, False),
    "H2": ({**D1, **D2, **END112}, [0, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0], "2024-01-04",
           (1077.354019, 1037.139331), 0, 0, False),
    "H3": ({**D1, **D2, **END112}, [1] * 6 + [0] * 6, "2024-01-04", (1098.901099, 1097.802198), 0, 0, False),
    "H4": ({**D1, **{k: v for k, v in D2.items() if not k.endswith("00:00")}, **END112}, [1] * 11, "2024-01-04",
           (1078.921079, 1117.762238), 1, 0, False),
    "H5": (H5_OPENS, [1] * 11, "2024-01-05", (1048.951049, 1198.801199, 1247.502498), 1, 1, False),
    "H6": ({**D1, **D2}, [1] * 11, "2024-01-04", (1098.901099, 1067.862138), 0, 0, True),
    "H7": (H7_OPENS, [1] * 6, "2024-01-03", (1007.982018,), 0, 0, False),
}


# --- a. HAND values (decisions file, section 3) -----------------------------------------------------

@pytest.mark.parametrize("case", list(HAND))
def test_hand_daily_equity(case):
    opens, executed, end, expected, late, empty, early = HAND[case]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = hand_run(opens, executed, end=end)
    np.testing.assert_array_equal(res.bars["executed_position"].to_numpy(), executed)
    np.testing.assert_allclose(res.daily["equity_usdt"].to_numpy(), expected, rtol=0, atol=1e-6)
    assert list(res.daily.index) == list(pd.date_range("2024-01-02", end, freq="D", tz="UTC")[:-1])
    assert (res.meta["late_marks"], res.meta["empty_days"], res.meta["end_mark_early"]) == (late, empty, early)
    assert res.daily["cost_usdt"].sum() == pytest.approx(res.trades["cost_usdt"].sum(), abs=1e-9)


def test_hand_h3_sale_at_midnight_cost_belongs_to_d2():
    res = hand_run(*HAND["H3"][:2])
    sale = res.trades[res.trades["side"] == "sell"].iloc[0]
    assert sale["time"] == ts("2024-01-03 00:00")
    assert res.daily["cost_usdt"].iloc[0] == pytest.approx(res.trades["cost_usdt"].iloc[0], abs=1e-12)  # D1: buy only
    assert res.daily["cost_usdt"].iloc[1] == pytest.approx(sale["cost_usdt"], abs=1e-12)               # D2: the sale


def test_hand_h7_fall_inside_the_day():
    res = hand_run(*HAND["H7"][:2], end="2024-01-03")
    marks = [1000.0, *res.bars["equity_usdt"].to_numpy()[:-1]]
    np.testing.assert_allclose(marks, [1000, 1098.901099, 989.010989, 999.000999, 999.000999, 999.000999],
                               rtol=0, atol=1e-6)
    before_sale = res.bars["equity_usdt"].iloc[-1] + res.trades["cost_usdt"].iloc[-1]
    assert before_sale == pytest.approx(1008.991009, abs=1e-6)      # HAND mark at the 2024-01-03 open
    f = fall_inside_day(res)
    assert f["usdt"] == pytest.approx(109.890110, abs=1e-6) and f["pct"] == pytest.approx(0.10, abs=1e-9)
    r = backtest.daily_returns(res)
    assert len(r) == 1 and r.iloc[0] > 0                            # the daily rows show no fall


# The 1d HAND_CASES of tests/test_backtest.py (copied): 00:00 opens 100, 110, 99 and next open 108.9
HAND_1D = {"A": ((1, 1, 0), (1_098.901099, 989.010989, 988.021978)),
           "B": ((1, 1, 1), (1_098.901099, 989.010989, 1_086.824176)),
           "C": ((0, 0, 0), (1_000.000000, 1_000.000000, 1_000.000000)),
           "D": ((1, 0, 1), (1_098.901099, 1_097.802198, 1_205.169665))}


@pytest.mark.parametrize("case", list(HAND_1D))
def test_hand_cases_a_to_d_on_4h_bars(case):
    executed_days, expected = HAND_1D[case]
    rng = np.random.default_rng(ord(case))
    opens = {}
    for d, o in zip(("2024-01-02", "2024-01-03", "2024-01-04"), (100.0, 110.0, 99.0)):
        opens.update(day(d, [o, *rng.uniform(50, 150, 5)]))        # arbitrary prices inside the day
    opens["2024-01-05 00:00"] = 108.9
    executed = np.repeat(executed_days, 6)                          # changes only at 00:00
    res = hand_run(opens, executed, end="2024-01-05")
    np.testing.assert_allclose(res.daily["equity_usdt"].to_numpy(), expected, rtol=0, atol=1e-6)


# --- b. second implementation: an independent loop, only in tests ------------------------------------

def reference_daily(bars, target, start, end, cost, initial=1_000.0):
    """Bar by bar, written from the convention (not from src/): cash + quantity; trade at the open when the
    position decided at the previous existing bar's close changes; marks before trading; sell at the last
    price at the end; then V(D) = mark at the first open of day D, else at the last open before D.

    Also the daily costs (a cost paid at an open belongs to the row of the day whose mark V(D) is at or before
    that open and whose next mark V(D + 1) is after it; the final sale is paid with the last active bar, as on
    1d), and the counts late_marks / empty_days / end_mark_early, all from the same loop."""
    hist = bars.loc[:end]
    t, o = hist.index, hist["open"].to_numpy(dtype=float)
    tgt = target.reindex(t).to_numpy(dtype=float)
    cash, qty, marks, paid_at = initial, 0.0, {}, {}
    last_open = None
    for i in range(1, len(t) - 1):
        if t[i] < start:
            continue
        p = o[i]
        marks[t[i]] = cash + qty * p
        last_open = t[i]
        want = tgt[i - 1]
        if want == 1.0 and qty == 0.0:
            eq = cash
            n = min(eq, eq / (1 + sum(cost(eq).values())))
            fee = n * sum(cost(n).values())
            qty, cash = n / p, eq - n - fee
            paid_at[t[i]] = paid_at.get(t[i], 0.0) + fee
        elif want == 0.0 and qty > 0.0:
            proceeds = qty * p
            fee = proceeds * sum(cost(proceeds).values())
            cash, qty = cash + proceeds - fee, 0.0
            paid_at[t[i]] = paid_at.get(t[i], 0.0) + fee
    p = o[-1]
    value = qty * p
    final_fee = value * sum(cost(value).values()) if qty else 0.0
    marks[t[-1]] = cash + value - final_fee
    paid_at[last_open] = paid_at.get(last_open, 0.0) + final_fee
    times = sorted(marks)
    days = pd.date_range(start, end, freq="D")

    def mark_time(d):                                   # when V(d) is measured (None: the initial balance)
        inside = [x for x in times if d <= x < d + DAY]
        before = [x for x in times if x < d]
        return inside[0] if inside else before[-1] if before else None

    m = [mark_time(d) for d in days]
    equity = np.array([initial if x is None else marks[x] for x in m[1:]])
    lo = [pd.Timestamp.min.tz_localize("UTC") if x is None else x for x in m]
    costs = np.array([sum(v for k, v in paid_at.items() if lo[j] <= k < lo[j + 1]) if m[j + 1] is not None else 0.0
                      for j in range(len(days) - 1)])
    day_marks = [[x for x in times if d <= x < d + DAY] for d in days[:-1]]
    counts = {"late_marks": sum(1 for x in day_marks if x and x[0] != x[0].normalize()),
              "empty_days": sum(1 for x in day_marks if not x), "end_mark_early": bool(t[-1] < end)}
    return {"equity": equity, "cost": costs, "counts": counts}


def _gappy(seed):
    """4h candles with random holes: single bars, some 00:00 bars, a whole day, the bar at start or the whole
    first day, the bar at end or the last days."""
    b = gbm4(seed, days=60, start="2021-03-01")
    rng = np.random.default_rng(seed + 1000)
    drop = rng.random(len(b)) < (0.0 if seed % 4 == 0 else 0.05)
    midnight = b.index == b.index.normalize()
    drop |= midnight & (rng.random(len(b)) < (0.15 if seed % 3 == 0 else 0.0))
    if seed % 5 == 1:
        drop |= (b.index >= ts("2021-04-02")) & (b.index < ts("2021-04-03"))     # one empty day
    start, end = ts("2021-03-05"), ts("2021-04-25")
    if seed % 6 == 2:
        drop |= b.index == end                                                   # the bar at end is missing
    if seed % 8 == 3:
        drop |= (b.index > end - 2 * DAY) & (b.index <= end)                     # the last day and end missing
    drop[:24] = False                                                            # bars before start exist
    if seed % 4 == 1:
        drop |= b.index == start                                                 # the bar at start is missing
    if seed % 7 == 5:
        drop |= (b.index >= start) & (b.index < start + DAY)                     # the whole first day is missing
    return b[~drop], start, end


@pytest.mark.parametrize("seed", range(32))
def test_engine_matches_an_independent_loop(seed):
    bars, start, end = _gappy(seed)
    rng = np.random.default_rng(seed)
    target = pd.Series(rng.integers(0, 2, len(bars)).astype(float), index=bars.index)
    cost = REAL_COST if seed % 2 else FLAT_10BPS
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = backtest._run_positions(bars, {"spot": target.loc[:end]}, start, end, cost=cost, bar_size="4h")
    want = reference_daily(bars, target, start, end, cost)
    np.testing.assert_allclose(res.daily["equity_usdt"].to_numpy(), want["equity"], rtol=1e-12, atol=0)
    np.testing.assert_allclose(res.daily["cost_usdt"].to_numpy(), want["cost"], rtol=1e-9, atol=1e-12)
    assert {k: res.meta[k] for k in want["counts"]} == want["counts"]
    assert len(res.daily) == (end - start).days                     # one row per calendar day, holes included


def test_the_gappy_series_cover_the_edges():
    """The 32 series above include a missing bar at start, a missing first day, a missing bar at end and
    missing last days (R2 finding H7)."""
    cases = [_gappy(s) for s in range(32)]
    assert sum(start not in b.index for b, start, _ in cases) >= 8
    assert sum(not ((b.index >= start) & (b.index < start + DAY)).any() for b, start, _ in cases) >= 3
    assert sum(end not in b.index for b, _, end in cases) >= 8
    assert sum(not ((b.index > end - 2 * DAY) & (b.index <= end)).any() for b, _, end in cases) >= 3


# --- c. anchor property ---------------------------------------------------------------------------

@pytest.mark.parametrize("seed", [1, 2, 3])
def test_anchor_midnight_positions_give_the_1d_daily_equity(seed):
    b4 = gbm4(seed, days=200, start="2020-01-01")
    b1 = to_daily(b4)
    sig = sma_signal(b1["close"], 20)
    start, end = b1.index[30], b1.index[-1]
    d1 = backtest.run_positions(b1, {"spot": sig}, start, end)
    # the 4h position held at bar t is the 1d signal of the day before t's day; decided at the bar before t
    held = sig.reindex(b4.index.normalize() - DAY).to_numpy()
    target4 = pd.Series(np.r_[held[1:], np.nan], index=b4.index)
    d4 = backtest.run_positions(b4, {"spot": target4.loc[:end]}, start, end, bar_size="4h")
    pd.testing.assert_series_equal(d4.daily["equity_usdt"], d1.daily["equity_usdt"], check_exact=False,
                                   rtol=1e-12, atol=0, check_freq=False)
    assert len(d4.trades) == len(d1.trades)
    assert set(d4.trades["time"].dt.hour) <= {0}


# --- d. edges ---------------------------------------------------------------------------------------

def test_last_development_bar_accepted_and_first_seen_bar_refused():
    ok = bars_at({"2025-11-30 16:00": 100.0, "2025-11-30 20:00": 101.0})
    backtest._check_bars(ok, "4h")                                  # opens 20:00, closes 2025-12-01 00:00 (I2)
    late = bars_at({"2025-11-30 20:00": 100.0, "2025-12-01 00:00": 101.0})   # invented candle in the seen block
    with pytest.raises(HoldoutViolation):
        backtest._check_bars(late, "4h")
    h1 = bars_at({"2025-11-30 22:00": 100.0, "2025-11-30 23:00": 101.0})
    backtest._check_bars(h1, "1h")


def test_bar_off_the_grid_and_unknown_sizes_are_refused():
    b = bars_at({"2024-01-02 00:00": 100.0, "2024-01-02 05:00": 101.0})
    with pytest.raises(ValueError, match="grid"):
        backtest._check_bars(b, "4h")
    backtest._check_bars(b, "1h")                                   # 05:00 is a valid 1h open
    for bad in ("2h", "4H", None, 4):
        with pytest.raises(ValueError, match="bar_size"):
            backtest._check_bars(b, bad)
    with pytest.raises(ValueError, match="daily"):
        backtest._check_bars(b)                                     # default stays 1d


def test_incomplete_bars_raise_and_can_be_dropped():
    b = gbm4(3, days=5)
    b["n_hours"] = 4
    b.iloc[7, b.columns.get_loc("n_hours")] = 3
    with pytest.raises(ValueError, match="fewer than 4 hours"):
        backtest._check_bars(b, "4h")
    kept, dropped = intraday.drop_incomplete_bars(b, "4h")
    assert dropped == 1 and len(kept) == len(b) - 1 and b.index[7] not in kept.index
    backtest._check_bars(kept, "4h")
    with pytest.raises(ValueError):
        intraday.drop_incomplete_bars(b.assign(n_hours=5), "4h")


def test_bars_to_days_hand():
    hand = [(30, "4h", 5), (31, "4h", 6), (6, "4h", 1), (7, "4h", 2), (30, "1d", 30), (30, "1h", 2), (0, "4h", 0)]
    for n, size, days in hand:
        assert intraday.bars_to_days(n, size) == days
    with pytest.raises(ValueError):
        intraday.bars_to_days(-1, "4h")
    with pytest.raises(ValueError):
        intraday.bars_to_days(2.5, "4h")


def test_meta_days_bars_and_gaps():
    bars, _, end = _gappy(1)                                        # holes, an empty day, no bar at start
    with pytest.warns(UserWarning, match="missing bar"):
        res = backtest.run_positions(bars, {"spot": pd.Series(1.0, index=bars.loc[:end].index)},
                                     "2021-03-05", end, bar_size="4h")
    m = res.meta
    assert m["n_days"] == len(res.daily) == (end - ts("2021-03-05")).days
    assert m["n_bars"] == len(res.bars) and m["n_bars"] > m["n_days"]
    assert m["gap_rows"] >= 1 and m["gap_days"] == m["empty_days"] >= 1 and m["missing_bars"] >= m["gap_rows"]
    assert min(m["gap_rows"], m["gap_days"], m["missing_bars"], m["late_marks"]) >= 0
    expected_bars = int((m["last_mark_time"] - res.bars.index[0]) / H4)
    assert m["n_bars"] + m["missing_bars"] == expected_bars


def test_intraday_daily_table_has_no_executed_position():
    res = hand_run(*HAND["H1"][:2])
    assert list(res.daily.columns) == ["cost_usdt", "equity_usdt", "mark_time"]
    with pytest.raises(KeyError):
        res.daily["executed_position"]
    assert "executed_position" in res.bars.columns


def test_guard_metrics_need_one_row_per_calendar_day():
    import dataclasses
    with pytest.warns(UserWarning, match="missing bar"):
        res = hand_run(*HAND["H5"][:2], end="2024-01-05")
    broken = dataclasses.replace(res, daily=res.daily.drop(res.daily.index[1]))
    with pytest.raises(ValueError, match="one row per calendar day"):
        backtest.daily_returns(broken)
    with pytest.raises(ValueError, match="one row per calendar day"):
        backtest.daily_returns(dataclasses.replace(res, daily=res.bars))   # bar rows reaching the metrics


def test_730_bars_are_not_730_days():
    from src.report import min_sample_check, test_days
    b = gbm4(9, days=130)
    start = b.index[6]
    end = start + 730 * H4 - pd.Timedelta(hours=(730 * 4) % 24)    # a date: 730 4h bars ≈ 121.7 days
    end = end.normalize()
    res = backtest.run_positions(b, {"spot": pd.Series(1.0, index=b.loc[:end].index)}, start, end, bar_size="4h")
    assert res.meta["n_bars"] >= 726 and test_days(res) == res.meta["n_days"] < 730
    assert not min_sample_check(test_days(res), 30)["days_ok"]


def test_end_is_a_date_and_bars_after_it_are_not_read():
    b = gbm4(4, days=20)
    seen = []

    def spy(x):
        seen.append(x.index[-1])
        return pd.Series(1.0, index=x.index)
    end = b.index.normalize()[60]
    res = backtest.run(b, spy, b.index[6], end, bar_size="4h")
    assert max(seen) == end and res.meta["last_mark_time"] == end
    with pytest.raises(ValueError, match="00:00"):
        backtest.run(b, spy, b.index[6], end + H4, bar_size="4h")


# --- e. leak tests: change the future with a different factor per bar and per column ------------------

def _reshape_after(bars, t, seed):
    out = bars.copy()
    after = out.index > t
    rng = np.random.default_rng(seed)
    for col in ("open", "high", "low", "close"):
        out.loc[after, col] = out.loc[after, col].to_numpy() * rng.uniform(0.6, 1.4, after.sum())
    out["high"] = out[["open", "high", "low", "close"]].max(axis=1)
    out["low"] = out[["open", "high", "low", "close"]].min(axis=1)
    return out


def sma20_bars(b):
    return sma_signal(b["close"], 20)


def test_future_bars_do_not_change_the_past_cut_at_midday():
    b = gbm4(21, days=80)
    start = b.index.normalize()[60]
    base = backtest.run(b, sma20_bars, start, b.index.normalize()[-1], bar_size="4h")
    for k, d in enumerate((ts("2020-01-20"), ts("2020-02-11"), ts("2020-03-03"))):
        t = d + pd.Timedelta(hours=12)                               # bar t opens at 12:00
        moved = _reshape_after(b, t, 100 + k)
        assert (moved.loc[d + pd.Timedelta(hours=16):d + pd.Timedelta(hours=20), "close"]
                != b.loc[d + pd.Timedelta(hours=16):d + pd.Timedelta(hours=20), "close"]).all()   # 16:00, 20:00 = future
        res = backtest.run(moved, sma20_bars, start, b.index.normalize()[-1], bar_size="4h")
        for col in ("target_position", "executed_position"):
            pd.testing.assert_series_equal(res.bars.loc[:t, col], base.bars.loc[:t, col])
        pd.testing.assert_series_equal(res.bars.loc[:t - H4, "equity_usdt"], base.bars.loc[:t - H4, "equity_usdt"])
        pd.testing.assert_series_equal(res.daily.loc[:d - DAY, "equity_usdt"], base.daily.loc[:d - DAY, "equity_usdt"])
        assert not res.bars.loc[t:, "equity_usdt"].equals(base.bars.loc[t:, "equity_usdt"])   # the change is real
        assert not res.bars.loc[t:, "target_position"].equals(base.bars.loc[t:, "target_position"])


def test_assert_causal_catches_a_rule_that_reads_the_next_bar_at_midday():
    b = gbm4(22, days=40)

    def peek(x):
        return x["close"].shift(-1)                                 # the next bar's close: the future
    t = ts("2020-01-20 12:00")
    with pytest.raises(AssertionError, match="2020-01-20 12:00"):
        backtest.assert_causal(peek, b, [t], bar_size="4h", decision_points=intraday.EVERY_BAR)
    backtest.assert_causal(sma20_bars, b, [t], bar_size="4h", decision_points=intraday.EVERY_BAR)


def test_assert_causal_intraday_needs_a_bar_off_midnight_and_a_decision_point():
    b = gbm4(23, days=40)
    with pytest.raises(ValueError, match="I10"):
        backtest.assert_causal(sma20_bars, b, [ts("2020-01-20"), ts("2020-01-21")], bar_size="4h",
                               decision_points=intraday.EVERY_BAR)
    sundays = lambda idx: np.asarray(idx.day_of_week == 6)          # noqa: E731
    with pytest.raises(ValueError, match="decision point"):
        backtest.assert_causal(sma20_bars, b, [ts("2020-01-20 12:00")], bar_size="4h", decision_points=sundays)
    backtest.assert_causal(sma20_bars, b, [ts("2020-01-19 04:00")], bar_size="4h", decision_points=sundays)
    backtest.assert_causal(sma20_bars, b.loc[b.index == b.index.normalize()], [ts("2020-01-20")])   # 1d unchanged
