"""Tests for src/costs.py (hand-made numbers, no network)."""

import numpy as np
import pandas as pd
import pytest

from src.costs import (BPS, MEASURED_SIZES_USDT, PERP, SPOT, SPREAD_IMPACT_ROUND_TRIP_BPS,
                       assign_funding_to_segments, beyond_measured, cost_components, fee_cost,
                       funding_events,
                       fee_rate, funding_payment, funding_per_unit, per_side_cost, per_side_parts,
                       round_trip_fee_bps, spread_impact_bps, trade_cost)


# --- fees ---

def test_fee_10000_at_10_bps_is_10_usdt():
    assert fee_cost(10_000, SPOT) == pytest.approx(10.0)


def test_spot_taker_round_trip_is_20_bps():
    assert round_trip_fee_bps(SPOT) == pytest.approx(20.0)


def test_perp_fees_maker_and_taker():
    assert fee_rate(PERP, "maker") == pytest.approx(0.0002)
    assert fee_rate(PERP, "taker") == pytest.approx(0.0005)
    assert round_trip_fee_bps(PERP, "maker", "taker") == pytest.approx(7.0)


def test_unknown_venue_or_order_type_raises():
    with pytest.raises(ValueError):
        fee_rate("dex")
    with pytest.raises(ValueError):
        fee_rate(SPOT, "market")


# --- spread + impact ---

@pytest.mark.parametrize("venue", [SPOT, PERP])
def test_impact_matches_measured_points_per_side(venue):
    got = spread_impact_bps(np.array(MEASURED_SIZES_USDT), venue)
    assert got == pytest.approx(np.array(SPREAD_IMPACT_ROUND_TRIP_BPS[venue]) / 2)


@pytest.mark.parametrize("venue", [SPOT, PERP])
def test_impact_is_monotone_in_size(venue):
    sizes = np.logspace(2, 6, 400)
    bps = spread_impact_bps(sizes, venue)
    assert np.all(np.diff(bps) >= 0)


def test_impact_interpolates_in_log_size():
    # halfway between 100k and 1M in log10 is sqrt(1e5 * 1e6)
    mid = np.sqrt(1e5 * 1e6)
    lo, hi = np.array(SPREAD_IMPACT_ROUND_TRIP_BPS[SPOT][2:]) / 2
    assert spread_impact_bps(mid, SPOT) == pytest.approx((lo + hi) / 2)


def test_impact_beyond_measured_is_never_silent():
    top = SPREAD_IMPACT_ROUND_TRIP_BPS[SPOT][-1] / 2
    assert spread_impact_bps(5e6, SPOT, beyond="clip") == pytest.approx(top)
    assert np.isnan(spread_impact_bps(5e6, SPOT, beyond="nan"))
    with pytest.raises(ValueError):
        spread_impact_bps(5e6, SPOT, beyond="raise")
    assert beyond_measured(5e6) and not beyond_measured(1e6)


def test_impact_below_smallest_size_uses_smallest():
    assert spread_impact_bps(10.0, PERP) == pytest.approx(SPREAD_IMPACT_ROUND_TRIP_BPS[PERP][0] / 2)


def test_per_side_parts_switches_and_stress():
    p = per_side_parts(10_000, SPOT, stress_bps=3.0)
    assert p["fee"] == pytest.approx(0.001)
    assert p["stress"] == pytest.approx(3 * BPS)
    assert per_side_cost(10_000, SPOT, fees=False, spread_impact=False) == 0.0
    maker = per_side_parts(10_000, PERP, "maker")
    assert maker["spread_impact"] == 0.0 and maker["fee"] == pytest.approx(0.0002)


def test_flat_round_trip_grid_replaces_fee_and_spread():
    p = per_side_parts(1e9, SPOT, flat_round_trip_bps=30)
    assert p["fee"] == pytest.approx(15 * BPS) and p["spread_impact"] == 0.0


# --- cost of a position change ---

def test_trade_cost_zero_change_or_zero_notional_is_zero():
    assert trade_cost(0.0, 10_000, 0.001) == 0.0
    assert trade_cost(1.0, 0.0, 0.001) == 0.0


def test_trade_cost_uses_absolute_change():
    assert trade_cost(-1.0, 10_000, 0.001) == pytest.approx(10.0)
    assert trade_cost(0.5, 10_000, 0.001) == pytest.approx(5.0)


# --- funding ---

def test_funding_sign_long_pays_positive_rate_and_receives_negative():
    assert funding_payment(1, 10_000, 0.0001) == pytest.approx(1.0)      # cost
    assert funding_payment(1, 10_000, -0.0001) == pytest.approx(-1.0)    # income
    assert funding_payment(-1, 10_000, 0.0001) == pytest.approx(-1.0)    # a short receives


def test_funding_flat_pays_nothing():
    assert funding_payment(0, 10_000, 0.003) == 0.0


def _segments(hours):
    start = pd.date_range("2024-01-01", periods=hours, freq="h", tz="UTC")
    return start, start + pd.Timedelta(hours=1)


def test_funding_goes_to_segment_ending_at_its_time():
    start, end = _segments(10)                          # 00:00 ... 10:00
    times = pd.DatetimeIndex(["2024-01-01 08:00:00.007", "2024-01-01 04:30",
                              "2023-12-31 16:00", "2024-01-02 00:00"], tz="UTC")
    k = assign_funding_to_segments(start, end, times)
    # 08:00:00.007 -> floored to 08:00 -> segment (07:00, 08:00] = index 7
    assert list(k) == [7, 4, -1, -1]


def test_assign_requires_contiguous_segments():
    start, end = _segments(3)
    with pytest.raises(ValueError):
        assign_funding_to_segments(start[[0, 2]], end[[0, 2]], start[:1])


def test_funding_per_unit_sums_rate_times_price_per_segment():
    out = funding_per_unit(3, np.array([0, 2, 2, -1]), np.array([1e-4, 2e-4, -1e-4, 9.0]),
                           np.array([100.0, 100.0, 200.0, 1.0]))
    assert out == pytest.approx([0.01, 0.0, 0.0])


def test_cost_components_labels():
    t = cost_components()
    assert set(t["label"]) == {"measured", "assumed"}
    assert (t.loc[t["component"].str.startswith("fee"), "label"] == "assumed").all()
    assert (t.loc[t["component"] == "stress add-on", "value"] == 0).all()


@pytest.mark.parametrize("venue", [SPOT, PERP])
def test_scalar_fast_path_matches_array_path(venue):
    sizes = [0.0, 500.0, 1_000.0, 3_162.0, 10_000.0, 55_555.0, 100_000.0, 999_999.0, 1e6, 7e6]
    arr = spread_impact_bps(np.array(sizes), venue)
    one = [spread_impact_bps(float(s), venue) for s in sizes]
    assert one == pytest.approx(arr, rel=1e-12, abs=1e-15)
    for s in sizes:
        a, b = per_side_parts(np.float64(s) + np.zeros(1), venue), per_side_parts(s, venue)
        assert {k: float(v[0]) for k, v in a.items()} == pytest.approx(b)


def test_scalar_nan_is_nan():
    assert np.isnan(spread_impact_bps(float("nan"), SPOT))


def test_funding_events_drop_times_outside_segments():
    start = pd.date_range("2024-01-01", periods=3, freq="h", tz="UTC")
    ev = funding_events(start, start + pd.Timedelta(hours=1),
                        pd.DatetimeIndex(["2023-12-31", "2024-01-01 02:00"], tz="UTC"),
                        [0.1, 0.2], [1.0, 2.0])
    assert list(ev["segment"]) == [1] and list(ev["rate"]) == [0.2] and list(ev["price"]) == [2.0]
