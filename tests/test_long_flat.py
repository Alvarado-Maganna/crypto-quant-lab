"""Tests for src/long_flat.py (hand-made bars, no network)."""

from functools import partial

import numpy as np
import pandas as pd
import pytest

from src.costs import PERP, SPOT, funding_events, per_side_parts
from src.long_flat import (build_segments, cagr_without, metrics, positions, resample_bars,
                           round_trips, run_long_flat, shuffle_spells, sma_signal, window,
                           yearly_growth)


def bars_from_close(close, gap=0.0, start="2024-01-01", freq="h"):
    """Bars with open = previous close * (1 + gap) (the first open = first close)."""
    close = np.asarray(close, dtype=float)
    idx = pd.date_range(start, periods=len(close), freq=freq, tz="UTC")
    o = np.r_[close[0], close[:-1] * (1 + gap)]
    return pd.DataFrame({"open": o, "high": np.maximum(o, close), "low": np.minimum(o, close),
                         "close": close, "volume": 1.0}, index=idx)


def seg_from(exposure, prices):
    """Segments with given exposure and a price chain (entry[k+1] = exit[k])."""
    prices = np.asarray(prices, dtype=float)
    idx = pd.date_range("2024-01-01", periods=len(exposure), freq="h", tz="UTC")
    return pd.DataFrame({"end": idx + pd.Timedelta(hours=1), "entry_price": prices[:-1],
                         "exit_price": prices[1:], "exposure": np.asarray(exposure, dtype=float)},
                        index=idx)


# --- signal and timing ---

def test_sma_signal_simple_case():
    close = pd.Series([1, 2, 3, 2, 1], dtype=float)
    s = sma_signal(close, window=3)
    assert s.iloc[:2].isna().all()
    assert list(s.iloc[2:]) == [1.0, 0.0, 0.0]          # 3 > 2; 2 < 2.33; 1 < 2


def test_sma_signal_truncation_no_look_ahead():
    rng = np.random.default_rng(0)
    close = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.01, 300))))
    full = sma_signal(close, 20)
    for t in [19, 20, 57, 150, 299]:
        cut = sma_signal(close.iloc[:t + 1], 20)
        assert cut.iloc[-1] == full.iloc[t]


def test_positions_shift_helper():
    s = pd.Series([np.nan, 1.0, 0.0, 1.0])
    assert positions(s, "same_bar").equals(s)
    pd.testing.assert_series_equal(positions(s, "next_open"), pd.Series([np.nan, np.nan, 1.0, 0.0]))
    with pytest.raises(ValueError):
        positions(s, "close")


def test_build_segments_prices_and_exposure():
    bars = bars_from_close([10, 11, 12, 13, 14], gap=0.01)
    sig = pd.Series([0.0, 1.0, 0.0, 1.0, 1.0], index=bars.index)
    same = build_segments(bars, sig, "same_bar")
    nxt = build_segments(bars, sig, "next_open")
    assert len(same) == len(nxt) == 3                     # first and last bars are not segments
    # same bar t: close[t-1] -> close[t], exposure signal[t]
    assert list(same["entry_price"]) == [10, 11, 12] and list(same["exit_price"]) == [11, 12, 13]
    assert list(same["exposure"]) == [1, 0, 1]
    # next open t: open[t] -> open[t+1], exposure signal[t-1]
    assert list(nxt["entry_price"]) == list(bars["open"].iloc[1:4])
    assert list(nxt["exit_price"]) == list(bars["open"].iloc[2:5])
    assert list(nxt["exposure"]) == [0, 1, 0]
    for s in (same, nxt):                                 # the price chain is never broken
        assert (s["entry_price"].iloc[1:].to_numpy() == s["exit_price"].iloc[:-1].to_numpy()).all()
        assert (s.index[1:] == s["end"].iloc[:-1]).all()


def test_window_refuses_undefined_signal():
    bars = bars_from_close(range(1, 8))
    sig = sma_signal(bars["close"], 3)
    seg = build_segments(bars, sig, "next_open")
    with pytest.raises(ValueError):
        window(seg, seg.index[0])
    assert len(window(seg, seg.index[2])) == len(seg) - 2


# --- the account ---

def test_zero_cost_always_long_equals_buy_and_hold():
    prices = [100, 110, 99, 120]
    run = run_long_flat(seg_from([1, 1, 1], prices), initial=10_000)
    assert run.equity.iloc[-1] == pytest.approx(10_000 * 120 / 100)


def test_one_round_trip_by_hand_with_spot_fees():
    # buy at 100, price goes to 110, sell at 110, stay flat while it falls to 50
    run = run_long_flat(seg_from([1, 0, 0], [100, 110, 80, 50]),
                        cost=partial(per_side_parts, venue=SPOT, spread_impact=False))
    n = 10_000 / 1.001                                    # notional + fee = equity (sizing cap)
    final = n / 100 * 110 * (1 - 0.001)
    assert run.equity.to_numpy() == pytest.approx([n / 100 * 110, final, final])
    assert run.costs["fee"].sum() == pytest.approx(n * 0.001 + n / 100 * 110 * 0.001)
    assert run.trades["side"].tolist() == ["buy", "sell"]
    rt = round_trips(run)
    assert rt["gross_ret"].iloc[0] == pytest.approx(0.10)
    assert rt["net_ret"].iloc[0] == pytest.approx(final / 10_000 - 1)


def test_no_position_change_no_cost():
    run = run_long_flat(seg_from([0, 0, 0], [1, 2, 3, 4]),
                        cost=partial(per_side_parts, venue=SPOT))
    assert run.costs.to_numpy().sum() == 0 and run.equity.iloc[-1] == 10_000
    assert len(run.trades) == 0


def _funding_case():
    seg = seg_from([1, 0, 1, 1], [100, 100, 100, 100, 100])     # segments 00-01, 01-02, ...
    times = pd.DatetimeIndex(["2024-01-01 01:00:00.004",          # end of seg 0: long -> pays
                              "2024-01-01 02:00",                 # end of seg 1: flat -> nothing
                              "2024-01-01 03:30"], tz="UTC")      # inside seg 3: long, negative
    ev = funding_events(seg.index, seg["end"], times, [0.001, 0.5, -0.002], [100.0, 100.0, 100.0])
    return seg, ev


@pytest.mark.parametrize("mode", ["from_position", "margin"])
def test_funding_charged_only_when_long_at_the_time(mode):
    seg, ev = _funding_case()
    run = run_long_flat(seg, funding=ev, funding_mode=mode, mmr=0.004)
    assert run.funding.iloc[0] == pytest.approx(0.001 * 10_000)
    assert run.funding.iloc[1] == 0.0                              # flat at 02:00: not charged
    q = (10_000 - 10.0) / 100
    assert run.funding.iloc[3] == pytest.approx(-0.002 * q * 100)  # income
    assert run.equity.iloc[-1] == pytest.approx(10_000 - 10.0 + 0.002 * q * 100)
    assert run.funding_rate.sum() == pytest.approx(0.001 - 0.002)  # rate x exposure, flat excluded


def test_from_position_keeps_1x_and_pays_fees_on_the_sliver():
    seg, ev = _funding_case()
    cost = partial(per_side_parts, venue=PERP, spread_impact=False)  # 5 bps per side
    run = run_long_flat(seg.iloc[:1], cost=cost, funding={k: v[:1] for k, v in ev.items()})
    n = 10_000 / 1.0005
    pay = n * 0.001
    sold = pay / (100 * (1 - 0.0005))                               # coins sold to pay funding
    assert run.equity.iloc[0] == pytest.approx((n / 100 - sold) * 100)
    assert run.rebalance_cost.iloc[0] == pytest.approx(sold * 100 * 0.0005)
    assert run.leverage.iloc[0] == pytest.approx(1.0)


def test_perp_long_steady_funding_and_falling_price():
    # 1,000 hourly segments, price falls 0.1% per hour, funding 0.5% paid every hour
    n = 1_000
    prices = 100 * 0.999 ** np.arange(n + 1)
    seg = seg_from(np.ones(n), prices)
    ev = {"segment": np.arange(n), "rate": np.full(n, 0.005), "price": prices[1:]}
    safe = run_long_flat(seg, funding=ev)                          # pays from the position
    assert (safe.equity > 0).all() and safe.liquidation is None
    assert safe.leverage.max() == pytest.approx(1.0)
    assert metrics(safe)["max leverage"] == pytest.approx(1.0)
    expected = 10_000 * prices[-1] / prices[0] * (1 - 0.005) ** n
    assert safe.equity.iloc[-1] == pytest.approx(expected)
    margin = run_long_flat(seg, funding=ev, funding_mode="margin", mmr=0.004)
    liq = margin.liquidation
    assert liq is not None
    k = margin.equity.index.get_loc(liq["time"])
    assert (margin.equity.iloc[:k] > 0).all() and (margin.equity.iloc[k:] == 0).all()
    assert seg["exit_price"].iloc[k] <= liq["price"]                # the low reached it
    assert liq["leverage at segment start"] > 10
    assert metrics(margin)["CAGR (%)"] == -100.0


def test_margin_mode_needs_mmr():
    seg, ev = _funding_case()
    with pytest.raises(ValueError):
        run_long_flat(seg, funding=ev, funding_mode="margin")


def test_run_is_causal_under_truncation():
    rng = np.random.default_rng(1)
    prices = 100 * np.exp(np.cumsum(rng.normal(0, 0.02, 201)))
    expo = (rng.random(200) < 0.5).astype(float)
    cost = partial(per_side_parts, venue=PERP)
    times = pd.date_range("2024-01-01 00:30", periods=200, freq="h", tz="UTC")
    rates = rng.normal(1e-4, 3e-4, 200)

    def go(k):
        seg = seg_from(expo[:k], prices[:k + 1])
        return run_long_flat(seg, cost=cost, funding=funding_events(
            seg.index, seg["end"], times, rates, prices[1:]))
    full, cut = go(200), go(120)
    assert cut.equity.to_numpy() == pytest.approx(full.equity.to_numpy()[:120])


def test_exposure_must_be_zero_or_one():
    with pytest.raises(ValueError):
        run_long_flat(seg_from([0.5, 1], [1, 2, 3]))


def test_metrics_basic():
    seg = seg_from([1, 1, 0, 0], [100, 120, 90, 90, 90])
    m = metrics(run_long_flat(seg))
    assert m["total return (%)"] == pytest.approx(-10.0)
    assert m["max drawdown (%)"] == pytest.approx(25.0)
    assert m["time in market (%)"] == pytest.approx(50.0)
    assert m["turnover (sides / year)"] == pytest.approx(2 / m["years"])


def test_cagr_without_year():
    idx = pd.DatetimeIndex(["2023-06-01", "2024-06-01"], tz="UTC")
    seg = pd.DataFrame({"end": [pd.Timestamp("2024-06-01", tz="UTC"), pd.Timestamp("2025-06-01", tz="UTC")],
                        "entry_price": [100.0, 200.0], "exit_price": [200.0, 220.0],
                        "exposure": [1.0, 1.0]}, index=idx)
    run = run_long_flat(seg)
    y = yearly_growth(run)
    assert y.loc[2023, "return"] == pytest.approx(1.0)
    assert cagr_without(run, 2023) == pytest.approx(100 * (1.1 ** (1 / y.loc[2024, "years"]) - 1))


# --- bars ---

def test_resample_daily_and_weekly_edges():
    idx = pd.date_range("2024-01-01 05:00", "2024-01-16 10:00", freq="h", tz="UTC")
    h1 = pd.DataFrame({"open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5, "volume": 1.0},
                      index=idx).drop(pd.Timestamp("2024-01-03 12:00", tz="UTC"))
    d, rep = resample_bars(h1, "1d")
    assert d.index[0] == pd.Timestamp("2024-01-02", tz="UTC")    # partial first day dropped
    assert d.index[-1] == pd.Timestamp("2024-01-15", tz="UTC")   # partial last day dropped
    assert rep["bars with missing hours"] == 1
    w, _ = resample_bars(h1, "1w")
    assert list(w.index) == [pd.Timestamp("2024-01-08", tz="UTC")]  # Mondays; partial ones dropped
    assert w["n_hours"].iloc[0] == 168


def test_resample_ohlc_values():
    idx = pd.date_range("2024-01-01", periods=8, freq="h", tz="UTC")
    h1 = pd.DataFrame({"open": np.arange(8.0), "high": np.arange(8.0) + 10,
                       "low": np.arange(8.0) - 1, "close": np.arange(8.0) + 0.5,
                       "volume": 1.0}, index=idx)
    b, _ = resample_bars(h1, "4h")
    assert list(b["open"]) == [0, 4] and list(b["close"]) == [3.5, 7.5]
    assert list(b["high"]) == [13, 17] and list(b["low"]) == [-1, 3]


# --- random benchmark ---

def test_shuffle_spells_keeps_turnover_and_time_in_market():
    rng = np.random.default_rng(3)
    x = np.array([0, 0, 1, 1, 1, 0, 1, 0, 0, 0, 1, 1], dtype=float)
    for _ in range(20):
        y = shuffle_spells(x, rng)
        assert len(y) == len(x) and y.sum() == x.sum() and y[0] == x[0]
        assert np.abs(np.diff(y)).sum() == np.abs(np.diff(x)).sum()


def test_margin_liquidation_triggered_by_the_low_only():
    # flat prices, one big funding payment makes cash negative; only the low of segment 2 dips
    seg = seg_from([1, 1, 1, 1], [100, 100, 100, 100, 100]).assign(low=[100, 100, 40, 100])
    ev = {"segment": np.array([0]), "rate": np.array([0.5]), "price": np.array([100.0])}
    run = run_long_flat(seg, funding=ev, funding_mode="margin", mmr=0.004)
    liq = run.liquidation
    q = 100.0                                                       # 10,000 / 100
    p_liq = 5_000 / (q * (1 - 0.004))
    assert liq["time"] == seg.index[2] and liq["price"] == pytest.approx(p_liq)
    assert liq["equity at segment start"] == pytest.approx(5_000.0)
    assert liq["leverage at segment start"] == pytest.approx(2.0)
    assert run.equity.iloc[1] == pytest.approx(5_000.0) and (run.equity.iloc[2:] == 0).all()
    assert metrics(run)["time in market (%)"] == pytest.approx(75.0)  # nothing held after it


def test_margin_liquidation_in_the_entry_segment():
    seg = seg_from([0, 1, 1], [100, 100, 100, 100]).assign(low=[100, 40, 100])
    ev = {"segment": np.array([1]), "rate": np.array([0.5]), "price": np.array([100.0])}
    liq = run_long_flat(seg, funding=ev, funding_mode="margin", mmr=0.004).liquidation
    assert liq["time"] == seg.index[1]                               # stop == start of the spell
    assert liq["equity at segment start"] == pytest.approx(10_000.0)
    assert liq["leverage at segment start"] == pytest.approx(1.0)


def test_margin_gap_below_the_low_still_liquidates():
    seg = seg_from([1, 1], [100, 100, 40]).assign(low=[100, 100])   # exit gaps below the low
    ev = {"segment": np.array([0]), "rate": np.array([0.5]), "price": np.array([100.0])}
    run = run_long_flat(seg, funding=ev, funding_mode="margin", mmr=0.004)
    assert run.liquidation["time"] == seg.index[1]


def test_from_position_income_pays_cost_on_the_sliver():
    seg = seg_from([1], [100, 100])
    ev = {"segment": np.array([0]), "rate": np.array([-0.01]), "price": np.array([100.0])}
    cost = partial(per_side_parts, venue=PERP, spread_impact=False)   # 5 bps
    run = run_long_flat(seg, cost=cost, funding=ev)
    n = 10_000 / 1.0005
    income = n * 0.01
    bought = income / 1.0005 / 100
    assert run.equity.iloc[0] == pytest.approx(n + bought * 100)
    assert run.rebalance_cost.iloc[0] == pytest.approx(income - bought * 100)
    assert run.funding.iloc[0] == pytest.approx(-income)


def test_margin_mode_is_causal_under_truncation():
    rng = np.random.default_rng(5)
    prices = 100 * np.exp(np.cumsum(rng.normal(0, 0.02, 301)))
    expo = (rng.random(300) < 0.6).astype(float)
    times = pd.date_range("2024-01-01 00:30", periods=300, freq="h", tz="UTC")
    rates = rng.normal(5e-4, 5e-4, 300)

    def go(k):
        seg = seg_from(expo[:k], prices[:k + 1])
        return run_long_flat(seg, cost=partial(per_side_parts, venue=PERP), funding_mode="margin",
                             mmr=0.004, funding=funding_events(seg.index, seg["end"], times, rates,
                                                               prices[1:]))
    full, cut = go(300), go(170)
    assert cut.equity.to_numpy() == pytest.approx(full.equity.to_numpy()[:170])


# --- closing the final position (notebook 17) ---

def test_close_at_end_charges_the_exit_fee():
    from src.long_flat import close_at_end
    cost = partial(per_side_parts, venue=SPOT, spread_impact=False)
    run = close_at_end(run_long_flat(seg_from([1, 1, 1], [100, 110, 99, 120]), cost=cost,
                                     initial=10_000), cost)
    n = 10_000 / 1.001                                    # entry notional (fee fits in the cash)
    final = n / 100 * 120 * (1 - 0.001)                   # sold at the last price, fee paid
    assert run.equity.iloc[-1] == pytest.approx(final)
    assert run.equity.iloc[-2] == pytest.approx(n / 100 * 99)   # earlier points untouched
    assert run.costs["fee"].sum() == pytest.approx(n * 0.001 + n / 100 * 120 * 0.001)
    assert run.trades["side"].tolist() == ["buy", "sell"]
    assert round_trips(run)["net_ret"].iloc[0] == pytest.approx(final / 10_000 - 1)


def test_close_at_end_leaves_a_flat_run_unchanged():
    from src.long_flat import close_at_end
    cost = partial(per_side_parts, venue=SPOT, spread_impact=False)
    run = run_long_flat(seg_from([1, 0, 0], [100, 110, 80, 50]), cost=cost)
    assert close_at_end(run, cost) is run


def test_close_at_end_refuses_a_run_with_funding():
    from dataclasses import replace

    from src.long_flat import close_at_end
    run = run_long_flat(seg_from([1, 1, 1], [100, 110, 99, 120]))
    with_funding = replace(run, funding=pd.Series(1.0, index=run.equity.index))
    with pytest.raises(ValueError):
        close_at_end(with_funding)
