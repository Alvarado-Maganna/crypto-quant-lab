"""Tests of src/kill_switch.py (plan D9, decision B15). Synthetic prices only.

The HAND case comes from ``experiments/code-b-decisions-f5.md``: a flat 10 bps fee per side without
spread (``FLAT_10BPS``, as in tests/test_backtest.py), passed through ``cost=``.
"""

from functools import partial

import numpy as np
import pandas as pd
import pytest

from src import kill_switch, report
from src.costs import SPOT, TAKER, per_side_parts
from src.long_flat import COST_PARTS

FLAT_10BPS = partial(per_side_parts, venue=SPOT, order_type=TAKER, spread_impact=False)
FRAC, USDT = 1e-9, 1e-6


def zero_cost(notional):
    """No cost at all: every part of COST_PARTS is 0 (for the exact ≤ boundary)."""
    return {p: 0.0 for p in COST_PARTS}


def ts(s):
    return pd.Timestamp(s, tz="UTC")


def bars_from(opens, start="2024-01-01", last_close=None):
    """Daily candles: each close is the next open; the last close is ``last_close`` (default: last open)."""
    o = np.asarray(opens, dtype=float)
    c = np.r_[o[1:], o[-1] if last_close is None else last_close]
    idx = pd.date_range(start, periods=len(o), freq="D", tz="UTC")
    return pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c}, index=idx)


HAND_OPENS = [100, 100, 90, 80, 70, 60, 65, 70]                                      # HAND


def hand(**kw):
    bars = bars_from(HAND_OPENS, last_close=70)                                       # HAND
    target = pd.Series(1.0, index=bars.index)                                         # always long
    return bars, kill_switch.kill_switch_curve(bars, target, "2024-01-02", "2024-01-08", cost=FLAT_10BPS, **kw)


def test_hand_case():                                                                 # HAND
    _, ks = hand()
    assert ks["triggered"] is True
    assert ks["trigger_time"] == ts("2024-01-04")                                     # HAND
    assert ks["trigger_equity_usdt"] == pytest.approx(699.3006993006994, abs=USDT)   # HAND
    assert ks["peak_usdt"] == pytest.approx(1000.0, abs=USDT) and ks["peak_time"] is None   # HAND
    assert ks["exit_time"] == ts("2024-01-06") and ks["exit_price"] == pytest.approx(60.0, abs=USDT)  # HAND
    assert ks["final_usdt"] == pytest.approx(598.8011988011989, abs=USDT)            # HAND
    assert ks["final_usdt_without"] == pytest.approx(698.6013986013987, abs=USDT)    # HAND
    eq = ks["result"].daily["equity_usdt"].to_numpy()
    np.testing.assert_allclose(eq, [899.100899, 799.200799, 699.3006993006994, 599.400599,   # HAND
                                    598.8011988011989, 598.8011988011989], rtol=0, atol=1e-6)
    eq0 = ks["result_without"].daily["equity_usdt"].to_numpy()
    np.testing.assert_allclose(eq0[-2:], [649.350649, 698.6013986013987], rtol=0, atol=1e-6)  # HAND
    assert ks["drawdown"] == kill_switch.KILL_SWITCH_DRAWDOWN == 0.30
    assert ks["label"] == "sensitivity (plan D9): no verdict, DSR or label"
    # never re-entered: one buy, one sale
    assert list(ks["result"].trades["side"]) == ["buy", "sell"]
    # the sale is the switch's: without it the strategy stays long (R3 finding 7)
    assert ks["exit_reason"] == "kill switch sale" and ks["exit_caused_by_switch"] is True
    assert "(kill switch sale, caused by the switch)" in report._md_kill_switch(ks)


def test_trigger_at_exactly_70_percent_of_the_peak():
    """R3 finding 6: zero cost, opens 100, 100, 70, 70, 70, always long from bar 1. The first row
    (2024-01-02: buy at 100, valued at 70) is exactly 700.0 = 0.70 × 1,000: ≤ triggers (< would not)."""
    bars = bars_from([100, 100, 70, 70, 70])
    target = pd.Series(1.0, index=bars.index)
    ks = kill_switch.kill_switch_curve(bars, target, "2024-01-02", "2024-01-05", cost=zero_cost)
    eq = ks["result_without"].daily["equity_usdt"]
    assert eq.index[0] == ts("2024-01-02") and eq.iloc[0] == 700.0                   # exact, no tolerance
    assert ks["triggered"] is True and ks["trigger_time"] == ts("2024-01-02")
    assert ks["trigger_equity_usdt"] == 700.0 and ks["peak_usdt"] == 1000.0


def test_not_triggered_keeps_the_same_curve():
    _, ks = hand(drawdown=0.5)
    assert ks["triggered"] is False and ks["trigger_time"] is None and ks["exit_time"] is None
    assert ks["exit_reason"] is None and ks["exit_caused_by_switch"] is False
    assert ks["result"] is ks["result_without"]
    assert ks["final_usdt"] == ks["final_usdt_without"]


def test_trigger_on_the_last_row_has_no_exit():
    bars = bars_from([100, 100, 100, 100, 60], last_close=60)
    target = pd.Series(1.0, index=bars.index)
    ks = kill_switch.kill_switch_curve(bars, target, "2024-01-02", "2024-01-05", cost=FLAT_10BPS)
    assert ks["triggered"] is True and ks["trigger_time"] == ts("2024-01-04")
    assert ks["result"].daily.index[-1] == ks["trigger_time"]
    assert ks["exit_time"] is None and ks["exit_price"] is None
    assert ks["final_usdt"] == ks["final_usdt_without"]
    assert ks["exit_reason"] == "triggered on the last row" and ks["exit_caused_by_switch"] is False
    assert "no exit (triggered on the last row)" in report._md_kill_switch(ks)


def test_already_flat_at_the_trigger_has_no_exit():
    """The strategy sells at the open of 2024-01-03 (70.1); that sale's fee takes the equity from
    700.30 to 699.60 ≤ 700, so the trigger row (2024-01-03) is already flat. The switch only stops the
    re-entry of 2024-01-05; there is nothing to sell."""
    bars = bars_from([100, 100, 70.1, 70.1, 80, 90, 95])
    target = pd.Series([1.0, 0, 0, 1, 1, 1, 1], index=bars.index)
    ks = kill_switch.kill_switch_curve(bars, target, "2024-01-02", "2024-01-07", cost=FLAT_10BPS)
    eq0 = ks["result_without"].daily["equity_usdt"]
    assert eq0.iloc[0] > 700 and ks["trigger_time"] == ts("2024-01-03")
    assert ks["result_without"].daily["executed_position"].loc[ts("2024-01-03")] == 0.0
    assert ks["exit_time"] is None and ks["exit_price"] is None
    assert ks["exit_reason"] == "already flat at the trigger" and ks["exit_caused_by_switch"] is False
    assert list(ks["result"].trades["side"]) == ["buy", "sell"]                       # no re-entry
    md = report._md_kill_switch(ks)
    assert "no exit (already flat at the trigger)" in md and "last row" not in md


def test_a_sale_the_strategy_makes_anyway_is_not_caused_by_the_switch():
    """HAND prices, but the strategy itself goes flat at the close of the trigger row (2024-01-04): the
    first sale after the trigger (2024-01-05 at 70) is also in the run without the switch."""
    bars = bars_from(HAND_OPENS, last_close=70)
    target = pd.Series([1.0, 1, 1, 0, 0, 1, 1, 1], index=bars.index)
    ks = kill_switch.kill_switch_curve(bars, target, "2024-01-02", "2024-01-08", cost=FLAT_10BPS)
    assert ks["trigger_time"] == ts("2024-01-04")
    assert ks["exit_time"] == ts("2024-01-05") and ks["exit_price"] == pytest.approx(70.0, abs=USDT)
    assert ks["exit_reason"] == "kill switch sale" and ks["exit_caused_by_switch"] is False
    assert "not caused by the switch" in report._md_kill_switch(ks)


def test_causality_prices_after_the_trigger_do_not_matter():
    bars, ks = hand()
    changed = bars.copy()
    changed.loc[changed.index > ts("2024-01-05"), ["open", "high", "low", "close"]] *= 3.0
    target = pd.Series(1.0, index=changed.index)
    ks2 = kill_switch.kill_switch_curve(changed, target, "2024-01-02", "2024-01-08", cost=FLAT_10BPS)
    assert ks2["trigger_time"] == ks["trigger_time"]
    upto = ks["result"].daily.index <= ks["trigger_time"]
    np.testing.assert_array_equal(ks2["result"].daily["equity_usdt"].to_numpy()[upto],
                                  ks["result"].daily["equity_usdt"].to_numpy()[upto])


def test_peak_time_is_a_row_when_the_peak_is_above_the_initial():
    bars = bars_from([100, 100, 150, 100, 90, 95])
    ks = kill_switch.kill_switch_curve(bars, pd.Series(1.0, index=bars.index), "2024-01-02", "2024-01-06",
                                       cost=FLAT_10BPS)
    assert ks["triggered"] and ks["peak_time"] == ts("2024-01-02")
    assert ks["trigger_time"] == ts("2024-01-03")


def test_drawdown_must_be_a_fraction():
    bars = bars_from(HAND_OPENS)
    for bad in (0.0, 1.0, -0.1, 30):
        with pytest.raises(ValueError, match="drawdown"):
            kill_switch.kill_switch_curve(bars, pd.Series(1.0, index=bars.index), "2024-01-02", "2024-01-08",
                                          drawdown=bad, cost=FLAT_10BPS)


# --- in the report --------------------------------------------------------------------------------

def gbm_bars(seed, n=700, sigma=0.05, start="2018-01-01"):
    rng = np.random.default_rng(seed)
    idx = pd.date_range(start, periods=n, freq="D", tz="UTC")
    close = 100 * np.exp(np.cumsum(rng.normal(-0.002, sigma, n)))
    open_ = np.r_[100.0, close[:-1]]
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close) * 1.01,
                         "low": np.minimum(open_, close) * 0.99, "close": close}, index=idx)


def every5_rule(bars):
    return pd.Series(((np.arange(len(bars)) // 5) % 2).astype(float), index=bars.index)


@pytest.fixture(scope="module")
def falling_report():
    return report.build_report(gbm_bars(3), every5_rule, "2018-01-25", "2019-10-01", seeds=[1], n_trials_after=1,
                               counter_is_floor=False, n_reps=3, now="2026-12-10 12:00:00+00:00")


def test_report_blocks_have_the_kill_switch(falling_report):
    rep = falling_report
    for ev, scale in ((rep.base, 1.0), (rep.x2, 2.0)):
        ks = ev["kill_switch"]
        assert ks["label"] == kill_switch.SENSITIVITY_LABEL
        assert ks["result_without"].meta["cost_scale"] == scale
        # the curve without the switch is the strategy itself
        pd.testing.assert_frame_equal(ks["result_without"].daily, ev["results"]["strategy"].daily)
    assert rep.base["kill_switch"]["triggered"]                       # a falling market: it fires
    md = rep.to_markdown()
    assert md.count("Kill switch at 30% below the running peak, sensitivity (plan D9): no verdict, DSR or label") == 2
    assert "without the kill switch" in md
