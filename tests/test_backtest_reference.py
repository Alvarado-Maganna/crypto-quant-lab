"""Reference loop ("second cashier") for src/backtest.py, on synthetic GBM prices (no data, no network).

The loop below is written from the execution convention in the module docstring of src/backtest.py,
day by day and on purpose slow and obvious. It does NOT call src/long_flat.py and does not copy its
code: it only shares the cost function of src/costs.py.
"""

import numpy as np
import pandas as pd
import pytest

from src import backtest
from src.costs import SPOT, TAKER, per_side_cost, per_side_parts

N_DAYS = 600
SIGMA = 0.04
SEEDS = [1, 2, 3, 4, 5]
START_POS = 30                     # the account starts on this candle (after the SMA(20) warm-up)


def gbm_bars(seed, n=N_DAYS, sigma=SIGMA, start="2018-01-01"):
    """Daily synthetic candles: GBM closes, a small gap to the next open, high/low around them."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range(start, periods=n, freq="D", tz="UTC")
    close = 100.0 * np.exp(np.cumsum(rng.normal(0.0, sigma, n)))
    open_ = np.r_[100.0, close[:-1]] * np.exp(rng.normal(0.0, sigma / 4, n))
    high = np.maximum(open_, close) * np.exp(np.abs(rng.normal(0.0, sigma / 2, n)))
    low = np.minimum(open_, close) * np.exp(-np.abs(rng.normal(0.0, sigma / 2, n)))
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close, "volume": 1.0}, index=idx)


def sma20_rule(bars):
    """1.0 if close > SMA(20) of closes, 0.0 otherwise, NaN during the warm-up."""
    c = bars["close"]
    sma = c.rolling(20, min_periods=20).mean()
    return (c > sma).astype(float).where(sma.notna())


def random_rule(full_bars, seed):
    """Random 0/1 positions with a fixed seed, decided for every candle of ``full_bars``."""
    pos = pd.Series(np.random.default_rng(seed).integers(0, 2, len(full_bars)).astype(float),
                    index=full_bars.index)
    return lambda bars: pos.loc[bars.index]


def reference_loop(bars, signal, start, initial, cost_scale):
    """Day-by-day account. Returns (dates, executed positions, equity, number of sides traded).

    Active days: candles 1 .. n-2 (the first has no previous close, the last has no next open) that
    start at or after ``start``. On day t the exposure is the signal of day t-1; trades happen at
    open[t]; the day is valued at open[t+1]. A position still open at the end is sold at that last
    open and pays the sale.
    """
    def parts(notional):
        return {k: v * cost_scale for k, v in per_side_parts(notional, SPOT, TAKER).items()}

    def side_cost(notional):
        return sum(parts(notional).values())

    o = bars["open"].to_numpy(dtype=float)
    sig = signal.to_numpy(dtype=float)
    times = bars.index
    cash, qty, sides = float(initial), 0.0, 0
    dates, executed, equity = [], [], []
    last_exit = None
    for t in range(1, len(bars) - 1):
        if times[t] < start:
            continue
        x = sig[t - 1]
        assert not np.isnan(x), "the reference needs a defined signal on every active day"
        price = o[t]
        if x == 1.0 and qty == 0.0:                       # buy with the whole equity
            e = cash
            c_guess = per_side_cost(e, SPOT, TAKER) * cost_scale
            notional = min(e, e / (1 + c_guess))
            cost = side_cost(notional) * notional
            qty = notional / price
            cash = e - notional - cost
            sides += 1
        elif x == 0.0 and qty > 0.0:                      # sell everything
            proceeds = qty * price
            cost = side_cost(proceeds) * proceeds
            cash = cash + proceeds - cost
            qty = 0.0
            sides += 1
        last_exit = o[t + 1]
        dates.append(times[t])
        executed.append(x)
        equity.append(cash + qty * last_exit)
    if qty > 0.0:                                         # sell what is open at the end
        value = qty * last_exit
        cost = side_cost(value) * value
        equity[-1] = cash + value - cost
        sides += 1
    return pd.DatetimeIndex(dates), np.array(executed), np.array(equity), sides


CASES = [(seed, rule, scale) for seed in SEEDS for rule in ("sma20", "random") for scale in (1.0, 2.0)]


@pytest.mark.parametrize("seed,rule_name,cost_scale", CASES)
def test_engine_matches_reference_loop(seed, rule_name, cost_scale):
    bars = gbm_bars(seed)
    rule = sma20_rule if rule_name == "sma20" else random_rule(bars, seed + 100)
    start = bars.index[START_POS]
    res = backtest.run(bars, rule, start, cost_scale=cost_scale)
    dates, executed, equity, sides = reference_loop(bars, rule(bars), start, 1_000.0, cost_scale)

    assert res.daily.index.equals(dates)
    np.testing.assert_array_equal(res.daily["executed_position"].to_numpy(), executed)
    np.testing.assert_allclose(res.daily["equity_usdt"].to_numpy(), equity, rtol=0, atol=1e-6)
    assert len(res.trades) == sides
    assert sides > 0                                      # the case is not trivial


def test_cost_scale_two_costs_more():
    bars = gbm_bars(7)
    start = bars.index[START_POS]
    one = backtest.run(bars, sma20_rule, start, cost_scale=1.0)
    two = backtest.run(bars, sma20_rule, start, cost_scale=2.0)
    assert two.daily["equity_usdt"].iloc[-1] < one.daily["equity_usdt"].iloc[-1]
    assert two.trades["cost_usdt"].sum() > one.trades["cost_usdt"].sum()
