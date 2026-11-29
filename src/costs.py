"""Trading costs for a backtest: fees, spread + impact, funding, and an optional stress add-on.

Notebook 12 builds this module; the Phase 4 backtester is meant to reuse it. Every number has a
**label**: *measured* (computed by us from real data) or *assumed* (taken as an input), and a
source. ``cost_components()`` returns that list as a table.

Units and conventions
- Costs are **fractions of the notional traded** (0.001 = 0.10% = 10 bps). One trade = one side.
  A round trip (enter + exit) pays two sides.
- **Notional** is in the quote currency (USDT): ``quantity * price``.
- The cost of a position change is ``|Δexposure| * notional * per-side cost``, where
  ``notional`` is the value of a full (exposure 1.0) position (``trade_cost``).
- **Funding** (perpetuals only): at each funding time, ``payment = position * notional * rate``.
  ``position`` is the exposure held **at** that time (0 when flat: nothing is paid). A positive
  rate means longs pay shorts, so a positive payment is a cost for a long and a negative payment
  is income (``funding_payment``).

Venues: ``"spot"`` (Binance spot BTC/USDT) and ``"perp"`` (Binance USDⓈ-M BTCUSDT perpetual).
"""

from __future__ import annotations

import bisect
import math

import numpy as np
import pandas as pd

SPOT, PERP = "spot", "perp"
VENUES = (SPOT, PERP)
MAKER, TAKER = "maker", "taker"
BPS = 1e-4                                   # 1 bp = 0.01% = 0.0001

# --- 1. Fees ---------------------------------------------------------------------------------
# Fractions of the notional, charged on every side. Regular user (VIP 0), no BNB discount.
FEES = {
    SPOT: {MAKER: 0.0010, TAKER: 0.0010},    # 0.10% / 0.10%
    PERP: {MAKER: 0.0002, TAKER: 0.0005},    # 0.02% / 0.05%
}
FEE_SOURCE = {
    SPOT: "assumed: Binance VIP 0 schedule, secondary sources read 2026-11-19 (notebook 07)",
    PERP: "assumed: Binance USDⓈ-M VIP 0 schedule, verified in Phase 0 (notebook 07)",
}

# --- 2. Spread + impact ----------------------------------------------------------------------
# Measured in notebook 07: market (taker) round trip walking the real order book, median across
# 270 snapshots, Binance, 2026-11-19 22:00-22:45 UTC, "taker -> taker" long, MINUS the two fees.
# Notebook 08 found the hour of that window was typical and that fees dominate up to 100k at
# every hour. Values are bps of the notional for the whole ROUND TRIP; one side is half.
# Impact from a frozen snapshot is a LOWER BOUND of real slippage (notebook 07, assumption 1).
MEASURED_SIZES_USDT = (1_000.0, 10_000.0, 100_000.0, 1_000_000.0)
SPREAD_IMPACT_ROUND_TRIP_BPS = {
    SPOT: (0.0016, 0.0016, 0.5365, 2.7481),
    PERP: (0.0162, 0.0162, 0.0162, 1.2533),
}
SPREAD_IMPACT_SOURCE = ("measured: notebook 07 order-book walk, median of 270 snapshots, "
                        "2026-11-19 22:00-22:45 UTC (one window; impact is a lower bound)")
BEYOND_OPTIONS = ("clip", "raise", "nan")

# --- 3. Funding / stress ---------------------------------------------------------------------
FUNDING_SOURCE = ("measured: Binance GET /fapi/v1/fundingRate, BTCUSDT, actual funding "
                  "timestamps (notebook 05 cache + extension in notebook 12)")
STRESS_SOURCE = "ASSUMED: sensitivity only, not measured (default 0 bps)"
MMR_BTCUSDT = 0.004                          # 0.4%: lowest notional tier (notebook 04)
MMR_SOURCE = "assumed: Binance BTCUSDT tier-1 maintenance margin rate, as in notebook 04"


def _check_venue(venue):
    if venue not in VENUES:
        raise ValueError(f"venue must be one of {VENUES}, got {venue!r}")


def fee_rate(venue, order_type=TAKER):
    """Fee per side as a fraction of the notional. ``fee_rate("spot")`` = 0.001 (10 bps)."""
    _check_venue(venue)
    if order_type not in (MAKER, TAKER):
        raise ValueError(f"order_type must be 'maker' or 'taker', got {order_type!r}")
    return FEES[venue][order_type]


def fee_cost(notional, venue, order_type=TAKER):
    """Fee in USDT for one side: ``notional * fee_rate``. 10,000 USDT on spot -> 10 USDT."""
    return np.asarray(notional, dtype=float) * fee_rate(venue, order_type)


def round_trip_fee_bps(venue, entry=TAKER, exit=TAKER):
    """Fees of a full round trip in bps of the notional. Spot taker -> taker = 20 bps."""
    return (fee_rate(venue, entry) + fee_rate(venue, exit)) / BPS


def beyond_measured(notional):
    """True where the notional is larger than the biggest measured size (1,000,000 USDT)."""
    return np.asarray(notional, dtype=float) > MEASURED_SIZES_USDT[-1]


def spread_impact_bps(notional, venue, beyond="clip"):
    """Half spread + impact for ONE side, in bps of the notional, for a taker order.

    Interpolated **linearly in log10(notional)** between the measured sizes 1k / 10k / 100k / 1M
    (so the curve is monotone because the measured points are). Outside the measured range:
    - below 1,000 USDT: the 1,000 value (a smaller order pays the same spread, no impact);
    - above 1,000,000 USDT: depends on ``beyond`` (never silent):
      ``"clip"`` keeps the 1M value, a **lower bound**; check ``beyond_measured`` and report how
      often it happens. ``"raise"`` raises ``ValueError``. ``"nan"`` returns NaN.
    """
    _check_venue(venue)
    if beyond not in BEYOND_OPTIONS:
        raise ValueError(f"beyond must be one of {BEYOND_OPTIONS}, got {beyond!r}")
    if isinstance(notional, (int, float)):            # fast path for one number (backtest loop)
        return _spread_impact_scalar(float(notional), venue, beyond)
    n = np.asarray(notional, dtype=float)
    if np.any(n < 0):
        raise ValueError("notional must be >= 0")
    over = beyond_measured(n)
    if beyond == "raise" and np.any(over):
        raise ValueError("notional above the largest measured size (1,000,000 USDT)")
    x = np.log10(MEASURED_SIZES_USDT)
    y = np.asarray(SPREAD_IMPACT_ROUND_TRIP_BPS[venue]) / 2
    with np.errstate(divide="ignore"):
        out = np.interp(np.log10(np.maximum(n, 1e-12)), x, y)   # np.interp clips at both ends
    if beyond == "nan":
        out = np.where(over, np.nan, out)
    return out.item() if out.ndim == 0 else out


_LOG_SIZES = [math.log10(x) for x in MEASURED_SIZES_USDT]


def _spread_impact_scalar(n, venue, beyond):
    """Same as the array path of ``spread_impact_bps`` for one float, without numpy overhead."""
    if math.isnan(n):
        return float("nan")
    if n < 0:
        raise ValueError("notional must be >= 0")
    y = [v / 2 for v in SPREAD_IMPACT_ROUND_TRIP_BPS[venue]]
    if n > MEASURED_SIZES_USDT[-1]:
        if beyond == "raise":
            raise ValueError("notional above the largest measured size (1,000,000 USDT)")
        return float("nan") if beyond == "nan" else y[-1]
    if n <= MEASURED_SIZES_USDT[0]:
        return y[0]
    x = math.log10(n)
    i = bisect.bisect_right(_LOG_SIZES, x) - 1
    if i >= len(y) - 1:
        return y[-1]
    w = (x - _LOG_SIZES[i]) / (_LOG_SIZES[i + 1] - _LOG_SIZES[i])
    return y[i] + w * (y[i + 1] - y[i])


def per_side_parts(notional, venue, order_type=TAKER, *, fees=True, spread_impact=True,
                   stress_bps=0.0, flat_round_trip_bps=None, beyond="clip"):
    """Cost of one side split into its parts, each as a fraction of the notional.

    Returns ``{"fee": ..., "spread_impact": ..., "stress": ...}``.
    - ``fees`` / ``spread_impact`` switch a part off (used to build the step-by-step waterfall).
    - ``stress_bps``: an ASSUMED extra cost per side (default 0), for sensitivity only.
    - ``flat_round_trip_bps``: if given, replaces fee + spread/impact by one flat cost of
      ``flat_round_trip_bps / 2`` per side, reported under ``"fee"`` (the cost grid).
    """
    if isinstance(notional, (int, float)):            # fast path for one number (backtest loop)
        if flat_round_trip_bps is not None:
            fee, si = flat_round_trip_bps / 2 * BPS, 0.0
        else:
            fee = fee_rate(venue, order_type) if fees else 0.0
            si = (spread_impact_bps(float(notional), venue, beyond) * BPS
                  if spread_impact and order_type == TAKER else 0.0)
        return {"fee": float(fee), "spread_impact": float(si), "stress": stress_bps * BPS}
    n = np.asarray(notional, dtype=float)
    zero = np.zeros_like(n)
    if flat_round_trip_bps is not None:
        fee = zero + flat_round_trip_bps / 2 * BPS
        si = zero
    else:
        fee = zero + (fee_rate(venue, order_type) if fees else 0.0)
        si = (np.asarray(spread_impact_bps(n, venue, beyond)) * BPS if spread_impact and
              order_type == TAKER else zero)
    stress = zero + stress_bps * BPS
    parts = {"fee": fee, "spread_impact": si, "stress": stress}
    if n.ndim == 0:
        parts = {k: float(v) for k, v in parts.items()}
    return parts


def per_side_cost(notional, venue, order_type=TAKER, **kwargs):
    """Total cost of one side as a fraction of the notional (sum of ``per_side_parts``)."""
    parts = per_side_parts(notional, venue, order_type, **kwargs)
    return sum(parts.values())


def trade_cost(delta_exposure, notional, per_side):
    """Cost in USDT of changing the exposure by ``delta_exposure``.

    ``|Δexposure| * notional * per_side``. ``notional`` is the value of a full (1.0) position and
    ``per_side`` the cost per side as a fraction. No change (Δ = 0) costs 0.
    """
    return (np.abs(np.asarray(delta_exposure, dtype=float)) * np.asarray(notional, dtype=float)
            * np.asarray(per_side, dtype=float))


def funding_payment(position, notional, rate):
    """Funding in USDT at one funding time: ``position * notional * rate``.

    ``position``: exposure held AT the funding time (1 = long, 0 = flat; a short would be < 0).
    Positive result = paid by us (a cost); negative = received (income). A long pays when the
    rate is positive and receives when it is negative; a flat account pays nothing.
    """
    return (np.asarray(position, dtype=float) * np.asarray(notional, dtype=float)
            * np.asarray(rate, dtype=float))


def assign_funding_to_segments(seg_start, seg_end, funding_times):
    """For each funding time, the index of the holding segment ``(start, end]`` that contains it.

    A segment is the time between two trading decisions. Funding at time τ is charged on the
    position held **just before** τ: an order triggered by a bar that closes at τ is sent after τ,
    so it cannot change the position Binance sees at τ. Hence the left-open, right-closed
    interval. Funding times are floored to the minute first (Binance stamps them a few ms after
    the hour, e.g. 08:00:00.007).

    Segments must be sorted and contiguous (``end[k] == start[k+1]``). Returns an int array, -1
    for funding times outside every segment.
    """
    start = pd.DatetimeIndex(seg_start)
    end = pd.DatetimeIndex(seg_end)
    if len(start) and not (start[1:] == end[:-1]).all():
        raise ValueError("segments must be contiguous: end[k] == start[k+1]")
    tau = pd.DatetimeIndex(funding_times).floor("min")
    k = end.searchsorted(tau, side="left")             # first segment with end >= tau
    k = np.asarray(k, dtype=np.int64)
    ok = (k < len(end))
    ok[ok] &= np.asarray(start[k[ok]] < tau[ok])
    return np.where(ok, k, -1)


def funding_per_unit(n_segments, segment_of_funding, rate, price_at_funding):
    """Funding owed per unit of quantity (1 BTC) held, summed per segment, in USDT.

    ``Σ rate_τ * price_τ`` over the funding times τ of each segment. Multiply by the quantity
    held in the segment to get the payment (``funding_payment`` with notional = qty * price_τ).
    ``price_at_funding`` is the price at τ used for the notional (Binance uses the mark price;
    notebook 12 uses the last-trade price and reports the difference). Times with segment -1
    are ignored.
    """
    seg = np.asarray(segment_of_funding)
    use = seg >= 0
    amount = np.asarray(rate, dtype=float)[use] * np.asarray(price_at_funding, dtype=float)[use]
    return np.bincount(seg[use], weights=amount, minlength=n_segments)


def funding_events(seg_start, seg_end, funding_times, rate, price_at_funding):
    """Funding events ready for ``long_flat.run_long_flat``: one entry per funding time that falls
    inside a segment (see ``assign_funding_to_segments``), in time order.

    Returns ``{"segment": int array, "rate": array, "price": array}``. ``price`` is the price used
    for the notional at that time (Binance uses the mark price; notebook 12 uses the last price).
    """
    k = assign_funding_to_segments(seg_start, seg_end, funding_times)
    use = k >= 0
    return {"segment": k[use], "rate": np.asarray(rate, dtype=float)[use],
            "price": np.asarray(price_at_funding, dtype=float)[use]}


def cost_components():
    """Every cost component with its value, unit, label (measured / assumed) and source."""
    rows = []
    for venue in VENUES:
        for order_type in (MAKER, TAKER):
            rows.append({"venue": venue, "component": f"fee ({order_type})",
                         "value": FEES[venue][order_type] / BPS, "unit": "bps per side",
                         "label": "assumed", "source": FEE_SOURCE[venue]})
        for size, rt in zip(MEASURED_SIZES_USDT, SPREAD_IMPACT_ROUND_TRIP_BPS[venue]):
            rows.append({"venue": venue, "component": f"spread + impact at {size:,.0f} USDT",
                         "value": rt / 2, "unit": "bps per side (taker)", "label": "measured",
                         "source": SPREAD_IMPACT_SOURCE})
    rows.append({"venue": PERP, "component": "funding", "value": np.nan,
                 "unit": "rate per funding time", "label": "measured", "source": FUNDING_SOURCE})
    rows.append({"venue": PERP, "component": "maintenance margin rate (margin mode only)",
                 "value": MMR_BTCUSDT * 1e4, "unit": "bps of notional", "label": "assumed",
                 "source": MMR_SOURCE})
    rows.append({"venue": "both", "component": "stress add-on", "value": 0.0,
                 "unit": "bps per side", "label": "assumed", "source": STRESS_SOURCE})
    return pd.DataFrame(rows)
