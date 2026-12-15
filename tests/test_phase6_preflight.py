"""Tests of the Phase 6 preflight of cards 31-33 (M3; ``experiments/cards-decisions-f6.md`` sections 4 and 5.1-5.5).

- the F6.2 chain on 4h (``features.bar_funding_signal`` -> ``phase5_signals.f62_signal``), HAND 5.1 (S7, S8);
- F4.3 on 4h, HAND 5.2 (windows count rows, S12);
- ``phase5_signals.preflight_counts`` on 4h, HAND 5.3 (counts bars);
- ``phase6_preflight.decision_counts``, HAND 5.4 (S2); gates (b) and (c) and ``card_route``, HAND 5.5 (S3, S4);
- ``backtest.assert_causal`` on 4h for F6.2 and F4.3 (``intraday.EVERY_BAR``, S13).

Synthetic data only: no file in data/ is read and no date of the seen block or the holdout is used. Values marked
HAND come from that file (computed outside the repo by two independent paths); signals and counts exactly.
"""

import warnings
from fractions import Fraction

import numpy as np
import pandas as pd
import pytest

from src import backtest, features, intraday
from src import phase5_signals as ps
from src import phase6_preflight as pf

NAN = np.nan


def ts(s):
    return pd.Timestamp(s, tz="UTC")


def assert_same(series, expected):
    np.testing.assert_array_equal(np.asarray(series, dtype=float), np.asarray(expected, dtype=float))


def opens(start, n, missing=()):
    idx = pd.date_range(start, periods=n, freq="4h", tz="UTC")
    return idx[~idx.isin(pd.DatetimeIndex(list(missing), tz="UTC"))]


# --- 5.1 F6.2 chain on 4h -----------------------------------------------------------------------------------

PRINTS = [10, 20, 30, 1, 2, 3, 4, None, 6, -9, 2, 1, 0, 3, 8]          # HAND, every 8 h; None = missing print
HAND_FUNDING = [NAN, NAN, NAN, NAN, 60, 60, 51, 51, 33, 6, 6, 9, 9, NAN, NAN, NAN, NAN, NAN, NAN, -1, -1, -6, -6,
                3, 3, 4, 4, 11, 11]                                                                       # HAND
HAND_PCT = [NAN] * 8 + [0, 0, 0, 28.5714, 25] + [NAN] * 6 + [0, 0, 0, 0, 30.7692, 28.5714, 40, 37.5, 70.5882,
                                                              66.6667]                                    # HAND
HAND_Q10_H3 = [NAN] * 8 + [1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0]                  # HAND
HAND_Q40_H2 = [NAN] * 8 + [1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0]                  # HAND


def f62_rates():
    times = pd.date_range("2024-01-01", periods=len(PRINTS), freq="8h", tz="UTC")
    keep = [v is not None for v in PRINTS]
    return pd.Series([v for v in PRINTS if v is not None], index=times[keep], dtype=float)


def f62_index():
    return opens("2024-01-01", 30, missing=["2024-01-02 12:00"])


def f62_bars():
    return pd.DataFrame({"funding": features.bar_funding_signal(f62_rates(), f62_index(), "4h")})


def test_f62_chain_funding_hand():                                                            # HAND
    idx = f62_index()
    assert len(idx) == 29
    out = features.bar_funding_signal(f62_rates(), idx, "4h")
    assert_same(out, HAND_FUNDING)


def test_f62_chain_percentile_hand():                                                         # HAND, atol 1e-4
    p = features.expanding_percentile(f62_bars()["funding"], min_periods=4)
    np.testing.assert_allclose(p.to_numpy(), HAND_PCT, rtol=0, atol=1e-4, equal_nan=True)


def test_f62_chain_q10_hold3_hand():                                                          # HAND
    assert_same(ps.f62_signal(f62_bars(), q=10, hold=3, min_periods=4, col="funding"), HAND_Q10_H3)


def test_f62_chain_q40_hold2_hand():                                                          # HAND
    out = ps.f62_signal(f62_bars(), q=40, hold=2, min_periods=4, col="funding")
    assert_same(out, HAND_Q40_H2)
    assert np.isnan(f62_bars()["funding"].iloc[13]) and out.iloc[13] == 1.0                 # S7: NaN funding, held


def test_f62_nan_funding_is_not_filled_and_not_counted():                                     # S7
    bars = f62_bars()
    assert bars["funding"].isna().sum() == 10                                                 # 4 before, 6 in the middle
    assert features.missing_value_counts(bars["funding"]) == {"before": 4, "middle": 6, "after": 0}
    filled = bars.fillna(0.0)                                                                  # what S7 forbids
    assert not np.array_equal(ps.f62_signal(filled, q=10, hold=3, min_periods=4, col="funding").to_numpy(),
                              np.asarray(HAND_Q10_H3, dtype=float), equal_nan=True)


# --- 5.2 F4.3 on 4h -----------------------------------------------------------------------------------------

F43_CLOSE = [10, 11, 12, 14, 13, 12, 11, 10, 11, 14, 13, 9]                                  # HAND (cards-decisions-f5)


def f43_bars():
    idx = opens("2024-01-01", 13, missing=["2024-01-01 16:00"])                               # the 5th open is missing
    c = np.array(F43_CLOSE, dtype=float)
    return pd.DataFrame({"high": c + 1, "low": c - 1, "close": c}, index=idx)


@pytest.mark.parametrize("n_entry, n_exit, expected", [
    (3, 2, [NAN, NAN, NAN, 1, 1, 1, 1, 1, 1, 1, 1, 0]),                                       # HAND
    (2, 4, [NAN, NAN, NAN, NAN, 0, 0, 0, 0, 0, 1, 1, 1]),                                     # HAND
])
def test_f43_on_4h_same_signal_by_position(n_entry, n_exit, expected):                        # HAND
    bars = f43_bars()
    assert len(bars) == 12 and ts("2024-01-01 16:00") not in bars.index
    out = ps.f43_signal(bars, n_entry=n_entry, n_exit=n_exit)
    assert_same(out, expected)
    assert out.index.equals(bars.index)


# --- 5.3 preflight_counts on 4h -------------------------------------------------------------------------------

PF_SIGNAL = [NAN, 1, 1, 0, 1, 1, 1, 0, 0, 1, 1, 1, 0, 1, 0, 0, 1]                              # HAND


@pytest.mark.parametrize("start, end, expected", [
    ("2024-01-03", "2024-01-04", dict(oos_days=1, n_active=5, nan_days=0, round_trips=2, position_changes=4)),
    ("2024-01-02", "2024-01-04", dict(oos_days=2, n_active=11, nan_days=2, round_trips=3, position_changes=6)),
    ("2024-01-03", "2024-01-05", dict(oos_days=2, n_active=11, nan_days=0, round_trips=3, position_changes=6)),
])                                                                                             # HAND
def test_preflight_counts_on_4h_hand(start, end, expected):                                   # HAND
    idx = opens("2024-01-02", 18, missing=["2024-01-03 04:00"])
    assert len(idx) == 17
    assert ps.preflight_counts(pd.Series(PF_SIGNAL, index=idx, dtype=float), start, end) == expected


# --- 5.4 decision_counts --------------------------------------------------------------------------------------

def dc_index():
    return opens("2024-01-05", 66, missing=["2024-01-08 08:00", "2024-01-10 12:00"])


@pytest.mark.parametrize("start, end, scheduled, existing", [
    ("2024-01-07", "2024-01-14", 6, 5),
    ("2024-01-07", "2024-01-13", 5, 4),
    ("2024-01-13", "2024-01-15", 2, 2),
    ("2024-01-09", "2024-01-12", 3, 2),
])                                                                                             # HAND
def test_decision_counts_hand(start, end, scheduled, existing):                               # HAND
    assert pf.decision_counts(dc_index(), start, end) == {"scheduled": scheduled, "existing": existing}


def test_decision_counts_counts_by_execution_time():                                          # HAND: Fri 20:00
    """The Friday 2024-01-12 20:00 decision is executed at 2024-01-13 00:00: outside [01-07, 01-13), inside
    [01-13, 01-15)."""
    idx = dc_index()
    assert intraday.cadence_decision_points(pd.DatetimeIndex([ts("2024-01-12 20:00")]))[0]
    assert pf.decision_counts(idx, "2024-01-12", "2024-01-13") == {"scheduled": 0, "existing": 0}   # none executed
    assert pf.decision_counts(idx, "2024-01-13", "2024-01-14") == {"scheduled": 1, "existing": 1}   # Fri 20:00


def test_decision_counts_missing_next_bar_delays_execution():
    """Mon 2024-01-08 04:00 decides; its next bar (08:00) is missing, so it is executed at 12:00."""
    idx = dc_index()
    assert pf.decision_counts(idx, "2024-01-08 08:00", "2024-01-08 12:00") == {"scheduled": 1, "existing": 0}
    assert pf.decision_counts(idx, "2024-01-08 12:00", "2024-01-08 16:00") == {"scheduled": 0, "existing": 1}


def test_decision_counts_last_bar_is_not_executed():
    idx = opens("2024-01-07", 1)                                                               # a lone Sunday 00:00 bar
    assert pf.decision_counts(idx, "2024-01-07", "2024-01-08") == {"scheduled": 1, "existing": 0}
    idx = opens("2024-01-07", 2)
    assert pf.decision_counts(idx, "2024-01-07", "2024-01-08") == {"scheduled": 1, "existing": 1}


def test_decision_counts_six_per_week():
    idx = opens("2024-01-07", 6 * 7 * 4 + 1)                                                   # four full weeks + 1 bar
    assert pf.decision_counts(idx, "2024-01-07", "2024-02-04") == {"scheduled": 24, "existing": 24}


@pytest.mark.parametrize("args", [
    (opens("2024-01-05", 10), "2024-01-06", "2024-01-06"),                                    # empty window
    (opens("2024-01-05", 10), "2024-01-06 02:00", "2024-01-07"),                              # off the 4h grid
    (opens("2024-01-05", 10).tz_localize(None), "2024-01-06", "2024-01-07"),                  # no time zone
    (opens("2024-01-05", 10)[::-1], "2024-01-06", "2024-01-07"),                              # not increasing
    (pd.date_range("2024-01-05 02:00", periods=3, freq="4h", tz="UTC"), "2024-01-06", "2024-01-07"),
])
def test_decision_counts_bad_arguments(args):
    with pytest.raises(ValueError):
        pf.decision_counts(*args)


# --- 5.5 gates and route ----------------------------------------------------------------------------------------

def test_cost_hand():                                                                         # HAND
    assert abs(pf.annual_cost_pct(30, 1794) - 2.4414715719) <= 1e-9
    assert gates(30, 1794) == (True, True)


def gates(rt, days):
    return pf.gate_b(rt, days), pf.gate_c(rt, days)


def test_gate_b_hand():                                                                       # HAND
    assert not pf.gate_b(29, 1794)
    assert not pf.gate_b(30, 729)
    assert pf.gate_b(30, 730)


def test_gate_c_exactly_25_percent_passes():                                                  # HAND tie
    assert pf.gate_c(125, 730)
    assert pf.annual_cost_pct(125, 730) == 25.0
    assert pf.gate_c(125.0, 730) and pf.gate_c(Fraction(125), 730)
    assert not pf.gate_c(126, 730) and abs(pf.annual_cost_pct(126, 730) - 25.2) <= 1e-12   # HAND


def test_gate_c_uses_the_unrounded_estimate():                                                # HAND
    rt = pf.proxy_round_trips(1001)
    assert rt == Fraction(1001, 8) == Fraction(125.125)
    assert abs(pf.annual_cost_pct(rt, 730) - 25.025) <= 1e-12
    assert not pf.gate_c(rt, 730) and not pf.gate_c(1001 * 0.25 / 2, 730)
    assert pf.gate_c(125, 730)                                                                 # floor would pass


def test_gate_b_floors_the_estimate():                                                        # HAND
    assert pf.proxy_round_trips(240) == 30 and pf.gate_b(pf.proxy_round_trips(240), 2160)
    assert pf.proxy_round_trips(239) == Fraction(239, 8) and not pf.gate_b(pf.proxy_round_trips(239), 2160)


def test_gate_c_exact_not_floating_point():
    """175 round trips over 1,022 days cost exactly 25 % (175 × 146 = 25 × 1,022), but the same formula in floating
    point gives a little more than 25 % and would fail the gate. The gate compares exact fractions (S3)."""
    assert not 175 / (1022 / 365) * 0.40 <= 25                                                 # floating point fails
    assert pf.gate_c(175, 1022) and pf.gate_c(350, 2044)
    assert not pf.gate_c(Fraction(175) + Fraction(1, 10**12), 1022)


@pytest.mark.parametrize("results, status, route", [
    ({"a": (True, True), "b": (True, True)}, "run", "M4"),
    ({"a": (True, True), "b": (False, True)}, "not run — N5 by design", "A2"),                # HAND
    ({"a": (False, True), "b": (True, False)}, "not run — cost gate", "out of plan A"),       # HAND
    ({"a": (False, False)}, "not run — cost gate", "out of plan A"),                          # S4: both fail
    ({"a": (True, False), "b": (True, True)}, "not run — cost gate", "out of plan A"),
])
def test_card_route(results, status, route):
    out = pf.card_route(results)
    assert (out["run_status"], out["route"]) == (status, route)


def test_card_route_names_both_failures():                                                    # S4
    out = pf.card_route({"f62_h10": (False, False), "f62_h30": (True, True)})
    assert out["failed_b"] == ["f62_h10"] and out["failed_c"] == ["f62_h10"]


@pytest.mark.parametrize("results", [{}, [], {"a": (1, 1)}, {"a": (True,)}, {"a": [True, True]}])
def test_card_route_bad_arguments(results):
    with pytest.raises(ValueError):
        pf.card_route(results)


@pytest.mark.parametrize("fn, args", [
    (pf.gate_b, (-1, 730)), (pf.gate_c, (float("nan"), 730)), (pf.gate_c, (float("inf"), 730)),
    (pf.gate_b, (30, 0)), (pf.gate_c, (30, 730.0)), (pf.gate_b, (True, 730)), (pf.annual_cost_pct, ("30", 730)),
    (pf.proxy_round_trips, (1.5,)), (pf.proxy_round_trips, (-1,)),
])
def test_gates_bad_arguments(fn, args):
    with pytest.raises(ValueError):
        fn(*args)


def test_constants_are_the_plan_values():
    assert (pf.MIN_OOS_DAYS, pf.MIN_ROUND_TRIPS, pf.MAX_COST_PCT) == (730, 30, 25)
    assert pf.COST_PER_ROUND_TRIP_PCT == Fraction(2, 5) and pf.SWITCH_RATE == Fraction(1, 4)


# --- causality on 4h: F6.2 and F4.3 (EVERY_BAR) ------------------------------------------------------------

def synthetic_4h(seed, days=90, start="2023-01-01"):
    rng = np.random.default_rng(seed)
    n = days * 6
    idx = pd.date_range(start, periods=n, freq="4h", tz="UTC")
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
    open_ = np.r_[100.0, close[:-1]]
    bars = pd.DataFrame({"open": open_, "high": np.maximum(open_, close) * 1.003,
                         "low": np.minimum(open_, close) * 0.997, "close": close, "volume": 1.0}, index=idx)
    prints_t = pd.date_range(start, periods=days * 3, freq="8h", tz="UTC")
    rates = pd.Series(rng.normal(1e-4, 1e-4, len(prints_t)), index=prints_t).drop(prints_t[100])   # one missing
    return bars.drop(idx[200]), rates


def funding_bars(seed):
    bars, rates = synthetic_4h(seed)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)                     # the NaN counts warning of join_non_candle
        return features.join_non_candle(bars, features.bar_funding_signal(rates, bars.index, "4h"), "funding_3_prints",
                                        bar_size="4h")


def change_dates(sig, lo, n=3):
    """Bars after ``lo`` where the signal changes, plus one that does not open at 00:00 UTC; never the last bar."""
    idx = sig.index[:-1]
    prev = sig.shift(1)
    ch = [d for d in idx[idx >= lo] if pd.notna(prev.loc[d]) and pd.notna(sig.loc[d]) and prev.loc[d] != sig.loc[d]]
    late = [d for d in idx[idx >= lo] if d != d.normalize()]
    return sorted(set(ch[:n] + late[:1]))


@pytest.mark.parametrize("hold", [10, 30])
def test_f62_is_causal_on_4h(hold):
    bars = funding_bars(3)
    rule = lambda b: ps.f62_signal(b, q=10, hold=hold, min_periods=60, col="funding_3_prints")  # noqa: E731
    dates = change_dates(rule(bars), bars.index[100])
    assert len(dates) >= 3 and any(d != d.normalize() for d in dates)
    backtest.assert_causal(rule, bars, dates, bar_size="4h", decision_points=intraday.EVERY_BAR)


@pytest.mark.parametrize("n_entry, n_exit", [(20, 10), (55, 20)])
def test_f43_is_causal_on_4h(n_entry, n_exit):
    bars, _ = synthetic_4h(4)
    rule = lambda b: ps.f43_signal(b, n_entry=n_entry, n_exit=n_exit)  # noqa: E731
    dates = change_dates(rule(bars), bars.index[100])
    assert len(dates) >= 3 and any(d != d.normalize() for d in dates)
    backtest.assert_causal(rule, bars, dates, bar_size="4h", decision_points=intraday.EVERY_BAR)


def test_a_4h_rule_that_reads_the_next_bar_is_caught():
    bars, _ = synthetic_4h(4)
    rule = lambda b: ps.f43_signal(b, n_entry=20, n_exit=10).shift(-1)  # noqa: E731
    dates = change_dates(ps.f43_signal(bars, n_entry=20, n_exit=10), bars.index[100])
    shifted = [bars.index[bars.index.get_loc(d) - 1] for d in dates]
    with pytest.raises(AssertionError):
        backtest.assert_causal(rule, bars, sorted(set(dates + shifted)), bar_size="4h",
                               decision_points=intraday.EVERY_BAR)
