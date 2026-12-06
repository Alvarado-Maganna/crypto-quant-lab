"""A long/flat backtest on bars, with explicit timing and costs (notebook 12).

Four building blocks, kept separate so each one can be tested on its own:

1. ``resample_bars``: 1h candles -> 4h, 1d (00:00 UTC) or 1w (Monday 00:00 UTC) candles.
2. ``sma_signal``: 1 if close > SMA(window) of closes, else 0. Uses only bars up to t.
3. ``build_segments``: turns bars + signal into **holding segments**, the stretches of time
   between two trading decisions. Two timings:

   - ``"same_bar"`` (look-ahead on purpose): the signal from the close of bar t is credited bar
     t's own return. Segment t: entry price ``close[t-1]``, exit price ``close[t]``, exposure
     ``signal[t]``. This is impossible to trade: the close of t is not known at the close of t-1.
   - ``"next_open"`` (tradeable): the signal from the close of bar t is executed at the **open of
     t+1**. Segment t: entry price ``open[t]``, exit price ``open[t+1]``, exposure ``signal[t-1]``.
     Returns, costs and funding all use these same prices and this same time span.

   In both timings segment t covers the time ``(open[t], open[t+1]]`` and the entry price of
   segment t+1 equals the exit price of segment t, so the price chain is never broken. The first
   bar (no previous close) and the last bar (no next open) are not segments.
4. ``run_long_flat``: the account. Exposure 0 or 1; sizing from ``src/sizing.py``
   (``fraction_all_in``: 100% of current equity, capped so notional + cost fits in the cash,
   as in ``sizing.simulate``). Costs are paid at the segment's entry price on every change;
   funding is paid on the quantity held at each funding time. Equity is marked at segment ends.
   On a perpetual, funding paid out of the margin raises the leverage above 1x over time. The
   default (``funding_mode="from_position"``) pays it by selling a sliver of the position, so the
   account stays at 1x and cannot be liquidated; ``"margin"`` keeps the quantity and liquidates
   the account when the maintenance margin is breached.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from src.costs import MEASURED_SIZES_USDT
from src.data.candles import to_utc
from src.sizing import fraction_all_in, max_drawdown

HOUR = pd.Timedelta(hours=1)
FREQS = {"1h": pd.Timedelta(hours=1), "4h": pd.Timedelta(hours=4), "1d": pd.Timedelta(days=1),
         "1w": pd.Timedelta(days=7)}
WEEK_ORIGIN = pd.Timestamp("2017-08-14", tz="UTC")       # a Monday, 00:00 UTC
TIMINGS = ("same_bar", "next_open")
FUNDING_MODES = ("from_position", "margin")
YEAR = pd.Timedelta(days=365.25)
COST_PARTS = ("fee", "spread_impact", "stress")


# --- 1. Bars ---------------------------------------------------------------------------------

def resample_bars(h1, freq):
    """Build ``freq`` candles from 1h candles (open first, high max, low min, close last).

    Bins start at 00:00 UTC (4h: 00, 04, ... 20; 1d: each day; 1w: each Monday). A bin is kept
    if it is fully inside the 1h data (the partial first and last bins are dropped) and holds at
    least one hourly candle. Bins with some hours missing (exchange outages) are kept and counted.
    Returns ``(bars, report)``; bars have an ``n_hours`` column.
    """
    if freq not in FREQS:
        raise ValueError(f"freq must be one of {list(FREQS)}")
    if str(getattr(h1.index, "tz", None)) != "UTC":
        raise ValueError("index must be timezone-aware UTC")
    if not (h1.index.is_unique and h1.index.is_monotonic_increasing):
        raise ValueError("1h index must be unique and sorted")
    step = FREQS[freq]
    g = h1.resample(step, origin=WEEK_ORIGIN, label="left", closed="left")
    bars = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(),
                         "low": g["low"].min(), "close": g["close"].last(),
                         "volume": g["volume"].sum(), "n_hours": g["open"].count()})
    inside = (bars.index >= h1.index[0]) & (bars.index + step <= h1.index[-1] + HOUR)
    bins = bars[inside]
    expected = int(step / HOUR)
    out = bins[bins["n_hours"] > 0]
    report = {"freq": freq, "bars": len(out), "first": out.index[0], "last": out.index[-1],
              "empty bins dropped": int((bins["n_hours"] == 0).sum()),
              "bars with missing hours": int((out["n_hours"] < expected).sum()),
              "hours missing inside kept bars": int((expected - out["n_hours"]).sum())}
    return out, report


# --- 2. Signal -------------------------------------------------------------------------------

def sma_signal(close, window=20):
    """1.0 if ``close[t] > mean(close[t-window+1 .. t])``, else 0.0; NaN for the first
    ``window - 1`` bars. Counted in bars, not in time. Uses nothing after bar t."""
    sma = close.rolling(window, min_periods=window).mean()
    return (close > sma).astype(float).where(sma.notna())


def positions(signal, timing):
    """Exposure held over bar t: the signal itself (``same_bar``) or the signal of t-1
    (``next_open``: decided at the close of t-1, entered at the open of t)."""
    if timing == "same_bar":
        return signal.copy()
    if timing == "next_open":
        return signal.shift(1)
    raise ValueError(f"timing must be one of {TIMINGS}")


def build_segments(bars, signal, timing):
    """Holding segments (see the module docstring). Index = segment start (bar open time).

    Columns: ``end`` (next bar's open time), ``entry_price``, ``exit_price``, ``exposure``
    (NaN while the signal is not defined yet), and ``low`` (bar t's low, used only to detect a
    liquidation in margin mode).
    """
    if not signal.index.equals(bars.index):
        raise ValueError("signal and bars must share the same index")
    o, c = bars["open"], bars["close"]
    nxt_open, nxt_time = o.shift(-1), bars.index.to_series().shift(-1)
    if timing == "same_bar":
        entry, exit_ = c.shift(1), c
    elif timing == "next_open":
        entry, exit_ = o, nxt_open
    else:
        raise ValueError(f"timing must be one of {TIMINGS}")
    seg = pd.DataFrame({"end": nxt_time, "entry_price": entry, "exit_price": exit_,
                        "exposure": positions(signal, timing), "low": bars["low"]},
                       index=bars.index)
    return seg.iloc[1:-1]


def window(seg, start, end=None):
    """Segments that start at or after ``start`` and end at or before ``end`` (read as UTC)."""
    keep = seg.index >= to_utc(start)
    if end is not None:
        keep &= (seg["end"] <= to_utc(end)).to_numpy()
    out = seg[keep]
    if out["exposure"].isna().any():
        raise ValueError("signal not defined on part of the window (warm-up not finished)")
    return out


# --- 3. The account --------------------------------------------------------------------------

@dataclass
class Run:
    """Result of ``run_long_flat``. All money in USDT; series indexed by segment start."""
    seg: pd.DataFrame          # the segments used
    equity: pd.Series          # equity at each segment end (marked at its exit price)
    costs: pd.DataFrame        # cost parts paid at each segment start (fee, spread_impact, stress);
                               # after close_at_end, the last row also holds the exit paid at its END
    funding: pd.Series         # funding paid during each segment (negative = received)
    trades: pd.DataFrame       # one row per side traded
    initial: float
    rebalance_cost: pd.Series = None   # costs of the small trades that pay funding (from_position)
    funding_rate: pd.Series = None     # sum of funding rates while long, per segment (fraction)
    leverage: pd.Series = None         # position value / equity at each segment end
    liquidation: dict = None           # margin mode: time, price, leverage... ; None if never

    @property
    def equity_start(self):
        """Equity at each segment start, before that segment's trade."""
        return pd.Series(np.r_[self.initial, self.equity.to_numpy()[:-1]], index=self.equity.index)


def run_long_flat(seg, cost=None, funding=None, initial=10_000.0, fraction=fraction_all_in,
                  funding_mode="from_position", mmr=None):
    """Simulate the account over the segments.

    - ``seg``: from ``build_segments`` (exposure must be 0 or 1). The account starts flat.
    - ``cost``: ``f(notional) -> {"fee", "spread_impact", "stress"}`` fractions per side (e.g.
      ``functools.partial(costs.per_side_parts, venue="spot")``); ``None`` = zero cost.
    - ``funding``: funding events from ``costs.funding_events`` (dict with arrays ``segment``,
      ``rate``, ``price``, in time order); ``None`` = no funding.
    - ``fraction``: the sizing function of ``src/sizing.py``, called as ``fraction(sigma, entry,
      equity)``; here ``fraction_all_in`` (always 1.0).
    - ``funding_mode`` (how a long pays funding):

      - ``"from_position"`` (default): each payment is settled by selling a sliver of the coin
        (or, when funding is income, buying a sliver), so the position stays at 1x and the equity
        can never go below 0. The sliver pays ``cost`` like any trade: selling ``x`` coins at price
        p with cost c gives ``x * p * (1 - c)``, which must equal the payment; an income I buys
        ``I / (1 + c) / p`` coins.
      - ``"margin"``: the quantity is kept and funding comes out of the margin (what Binance does),
        so leverage drifts above 1x while funding is paid. The account is **liquidated** in the
        first segment whose ``low`` (``seg["low"]``; ``min(entry, exit)`` if absent) reaches the
        liquidation price ``-cash / (qty * (1 - mmr))``; equity then drops to 0 and the account
        stops. The cash used is the one after the segment's funding (slightly early).

    A buy at entry price P with equity E: guess the per-side cost c at notional ``f * E``, then
    notional N = ``min(f * E, E / (1 + c))`` (as in ``sizing.simulate``), the real cost is taken
    at N, quantity = N / P. A sell: proceeds = qty * P, cost = proceeds * c. A position still open
    at the end is marked at the last exit price, with no exit cost (same for every benchmark).
    """
    if funding_mode not in FUNDING_MODES:
        raise ValueError(f"funding_mode must be one of {FUNDING_MODES}")
    if funding_mode == "margin" and mmr is None:
        raise ValueError("margin mode needs mmr (maintenance margin rate)")
    e = seg["exposure"].to_numpy(dtype=float)
    if not np.isin(e, (0.0, 1.0)).all():
        raise ValueError("exposure must be 0 or 1 everywhere (long/flat only)")
    entry = seg["entry_price"].to_numpy(dtype=float)
    exit_ = seg["exit_price"].to_numpy(dtype=float)
    low = np.minimum(entry, exit_)                       # a gap to the next open counts too
    if "low" in seg:
        low = np.minimum(low, seg["low"].to_numpy(dtype=float))
    n = len(e)
    if funding is None:
        ev_seg, ev_rate, ev_price = np.zeros(0, np.int64), np.zeros(0), np.zeros(0)
    else:
        ev_seg = np.asarray(funding["segment"], dtype=np.int64)
        ev_rate = np.asarray(funding["rate"], dtype=float)
        ev_price = np.asarray(funding["price"], dtype=float)
        keep = ev_seg >= 0
        ev_seg, ev_rate, ev_price = ev_seg[keep], ev_rate[keep], ev_price[keep]
        if np.any(np.diff(ev_seg) < 0) or (len(ev_seg) and ev_seg[-1] >= n):
            raise ValueError("funding events must be in time order and inside the segments")
    ev_first = np.searchsorted(ev_seg, np.arange(n + 1))   # events of segment k: [k] .. [k+1]
    unit = np.bincount(ev_seg, weights=ev_rate * ev_price, minlength=n)   # margin mode
    rate_sum = np.bincount(ev_seg, weights=ev_rate, minlength=n)
    zero_cost = {p: 0.0 for p in COST_PARTS}

    def parts_at(notional):
        return zero_cost if cost is None else {p: float(v) for p, v in cost(notional).items()}

    equity = np.zeros(n)
    leverage = np.zeros(n)
    cost_parts = {p: np.zeros(n) for p in COST_PARTS}
    funding_paid, rebalance, funding_rate = np.zeros(n), np.zeros(n), np.zeros(n)
    trades, liquidation = [], None
    cash, qty = float(initial), 0.0
    edges = np.unique(np.r_[0, np.flatnonzero(np.diff(e) != 0) + 1, n])
    for a, b in zip(edges[:-1], edges[1:]):
        a, b = int(a), int(b)
        price = entry[a]
        paid = None
        if e[a] == 1.0 and qty == 0.0:                         # buy
            eq = cash
            if eq <= 0:
                raise ValueError(f"cannot buy with equity {eq:.2f} <= 0 at segment {a}")
            f = float(np.asarray(fraction(None, np.asarray([price]), np.asarray([eq])))[0])
            c_guess = sum(parts_at(f * eq).values())
            notional = min(f * eq, eq / (1 + c_guess))
            parts = parts_at(notional)
            paid = {p: notional * v for p, v in parts.items()}
            qty = notional / price
            cash = eq - notional - sum(paid.values())
            trades.append({"time": a, "side": "buy", "price": price,
                           "notional": notional, "equity_before": eq, **paid})
        elif e[a] == 0.0 and qty > 0.0:                         # sell
            eq = cash + qty * price
            proceeds = qty * price
            parts = parts_at(proceeds)
            paid = {p: proceeds * v for p, v in parts.items()}
            cash = cash + proceeds - sum(paid.values())
            qty = 0.0
            trades.append({"time": a, "side": "sell", "price": price,
                           "notional": proceeds, "equity_before": eq, **paid})
        if paid is not None:
            for p in COST_PARTS:
                cost_parts[p][a] = paid[p]
        if qty == 0.0:
            equity[a:b] = cash
            continue
        funding_rate[a:b] = rate_sum[a:b]
        if funding_mode == "from_position":
            q_end = np.full(b - a, np.nan)
            q = qty
            for j in range(ev_first[a], ev_first[b]):
                s, p_t, r = ev_seg[j], ev_price[j], ev_rate[j]
                pay = q * p_t * r                                # USDT owed (< 0: received)
                c = sum(parts_at(abs(pay)).values())
                if pay >= 0:
                    dq = pay / (p_t * (1 - c))                   # coins sold to pay it
                    q -= dq
                    rebalance[s] += dq * p_t * c
                else:
                    dq = -pay / (1 + c) / p_t                    # coins bought with the income
                    q += dq
                    rebalance[s] += -pay - dq * p_t
                funding_paid[s] += pay
                q_end[s - a] = q
            known = ~np.isnan(q_end)                             # carry qty forward (no event)
            last = np.maximum.accumulate(np.where(known, np.arange(b - a), -1))
            q_end = np.where(last >= 0, q_end[np.maximum(last, 0)], qty)
            if np.any(q_end <= 0):
                raise ValueError("funding used up the whole position")
            equity[a:b] = cash + q_end * exit_[a:b]
            leverage[a:b] = q_end * exit_[a:b] / equity[a:b]
            qty = float(q_end[-1])
        else:                                                    # margin
            cash_path = cash - qty * np.cumsum(unit[a:b])
            funding_paid[a:b] = qty * unit[a:b]
            p_liq = np.full(b - a, -np.inf)
            neg = cash_path < 0
            p_liq[neg] = -cash_path[neg] / (qty * (1 - mmr))
            hit = np.flatnonzero(low[a:b] <= p_liq)
            stop = b if not hit.size else a + int(hit[0])
            equity[a:stop] = cash_path[:stop - a] + qty * exit_[a:stop]
            leverage[a:stop] = qty * exit_[a:stop] / equity[a:stop]
            if hit.size:
                eq_before = float(equity[stop - 1]) if stop > a else float(cash + qty * entry[stop])
                liquidation = {"time": seg.index[stop], "price": float(p_liq[stop - a]),
                               "equity at segment start": eq_before,
                               "leverage at segment start": float(qty * entry[stop] / eq_before),
                               "funding paid in this position (USDT)":
                                   float(qty * np.sum(unit[a:stop + 1]))}
                equity[stop:] = 0.0                              # margin lost, account stops
                funding_paid[stop + 1:] = 0.0
                funding_rate[stop + 1:] = 0.0
                break
            cash = float(cash_path[-1])
        if np.any(equity[a:b] <= 0):
            raise ValueError("equity reached 0 or below without a liquidation")
    idx = seg.index
    columns = ["time", "side", "price", "notional", "equity_before", *COST_PARTS]
    trades = pd.DataFrame(trades, columns=columns)
    trades["time"] = idx[trades["time"].to_numpy(dtype=np.int64)]   # positions -> timestamps
    return Run(seg=seg, equity=pd.Series(equity, index=idx, name="equity"),
               costs=pd.DataFrame(cost_parts, index=idx),
               funding=pd.Series(funding_paid, index=idx, name="funding"),
               trades=trades, initial=float(initial),
               rebalance_cost=pd.Series(rebalance, index=idx, name="rebalance_cost"),
               funding_rate=pd.Series(funding_rate, index=idx, name="funding_rate"),
               leverage=pd.Series(leverage, index=idx, name="leverage"),
               liquidation=liquidation)


def close_at_end(run, cost=None):
    """Sell a position still open at the end, at the last exit price, paying ``cost`` (notebook 17).

    ``run_long_flat`` marks an open position at the last exit price with no exit cost; this charges
    the exit so every account ends in cash. Returns a new ``Run``: the last equity value is reduced
    by the cost, the cost is added to the last row of ``costs`` and a "sell" row is appended to
    ``trades`` (time = the last segment's end). Note: ``costs`` is indexed by segment START, so this
    exit cost sits on the last row's start time although it is paid at the segment's END (totals
    are right; read the timing from ``trades``). A flat run is returned unchanged. Spot only: a run
    with funding is refused (its quantity drifts, and the perpetual exit is not modelled here).
    """
    if run.funding is not None and float(np.abs(run.funding).sum()) > 0:
        raise ValueError("close_at_end supports runs without funding only")
    if run.seg["exposure"].iloc[-1] != 1.0 or run.liquidation is not None:
        return run
    eq_last = float(run.equity.iloc[-1])
    value = float(run.leverage.iloc[-1]) * eq_last           # qty * last exit price, in USDT
    parts = {p: 0.0 for p in COST_PARTS} if cost is None else {
        p: value * float(v) for p, v in cost(value).items()}
    paid = sum(parts.values())
    equity = run.equity.copy()
    equity.iloc[-1] = eq_last - paid
    costs = run.costs.copy()
    for p in COST_PARTS:
        costs.iloc[-1, costs.columns.get_loc(p)] += parts[p]
    sell = pd.DataFrame([{"time": run.seg["end"].iloc[-1], "side": "sell",
                          "price": float(run.seg["exit_price"].iloc[-1]), "notional": value,
                          "equity_before": eq_last, **parts}])
    trades = pd.concat([run.trades, sell], ignore_index=True) if len(run.trades) else sell
    leverage = run.leverage.copy()
    leverage.iloc[-1] = 0.0
    return replace(run, equity=equity, costs=costs, trades=trades, leverage=leverage)


# --- 4. Metrics ------------------------------------------------------------------------------

def years(seg):
    """Length of the segments' time span in years of 365.25 days."""
    return (seg["end"].iloc[-1] - seg.index[0]) / YEAR


def round_trips(run):
    """One row per buy with its sell (or the final mark if still open): gross price return and
    net account return. ``gross_ret = exit price / entry price - 1``."""
    t = run.trades
    buys, sells = t[t["side"] == "buy"].reset_index(drop=True), t[t["side"] == "sell"].reset_index(drop=True)
    out = pd.DataFrame({"entry_time": buys["time"], "entry_price": buys["price"],
                        "equity_before": buys["equity_before"]})
    n_closed = len(sells)
    exit_price = np.r_[sells["price"].to_numpy(), [run.seg["exit_price"].iloc[-1]] * (len(buys) - n_closed)]
    exit_equity = np.r_[(sells["equity_before"] - sells[list(COST_PARTS)].sum(axis=1)).to_numpy(),
                        [run.equity.iloc[-1]] * (len(buys) - n_closed)]
    out["exit_time"] = list(sells["time"]) + [run.seg["end"].iloc[-1]] * (len(buys) - n_closed)
    out["exit_price"] = exit_price
    out["open_at_end"] = [False] * n_closed + [True] * (len(buys) - n_closed)
    out["gross_ret"] = out["exit_price"] / out["entry_price"] - 1
    out["net_ret"] = exit_equity / out["equity_before"] - 1
    return out


def metrics(run):
    """Summary of one run (money in USDT, rates per year of 365.25 days)."""
    seg, eq = run.seg, run.equity
    yrs = years(seg)
    final = float(eq.iloc[-1])
    dur = (seg["end"] - seg.index.to_series()).dt.total_seconds().to_numpy()
    expo = seg["exposure"].to_numpy(dtype=float).copy()
    if run.liquidation is not None:                      # no position after the account stopped
        expo[seg.index > run.liquidation["time"]] = 0.0
    t = run.trades
    cost_total = run.costs.sum(axis=1)
    traded = t["notional"].to_numpy() if len(t) else np.zeros(0)
    over = traded > MEASURED_SIZES_USDT[-1]
    eq_start = run.equity_start.to_numpy()
    pos = eq_start > 0
    fund_share = np.zeros(len(eq_start))
    fund_share[pos] = run.funding.to_numpy()[pos] / eq_start[pos]
    rebal_share = np.zeros(len(eq_start))
    if run.rebalance_cost is not None:
        rebal_share[pos] = run.rebalance_cost.to_numpy()[pos] / eq_start[pos]
    lev = run.leverage if run.leverage is not None else pd.Series(expo, index=seg.index)
    return {
        "final equity": final,
        "total return (%)": 100 * (final / run.initial - 1),
        "CAGR (%)": 100 * ((final / run.initial) ** (1 / yrs) - 1) if final > 0 else -100.0,
        "max drawdown (%)": 100 * float(max_drawdown(np.r_[run.initial, eq.to_numpy()])),
        "round trips / year": int((t["side"] == "buy").sum()) / yrs if len(t) else 0.0,
        "turnover (sides / year)": len(t) / yrs,
        "time in market (%)": 100 * float((expo * dur).sum() / dur.sum()),
        "cost drag (bps / year)": 1e4 * float((cost_total[cost_total > 0] /
                                               t.set_index("time")["equity_before"]).sum()) / yrs
        if len(t) else 0.0,
        "funding (bps / year)": 1e4 * float(fund_share.sum()) / yrs,
        "funding, rate × exposure (bps / year)": (1e4 * float(run.funding_rate.sum()) / yrs
                                                  if run.funding_rate is not None else 0.0),
        "funding rebalance cost (bps / year)": 1e4 * float(rebal_share.sum()) / yrs,
        "max leverage": float(lev.max()),
        "liquidated": None if run.liquidation is None else run.liquidation["time"],
        "notional > 1M (% of traded)": 100 * float(traded[over].sum() / traded.sum()) if len(t) else 0.0,
        "years": yrs,
    }


def yearly_growth(run):
    """Account return per calendar year (UTC) of the segment start: ``equity_end / equity_start``
    multiplied over the year's segments, minus 1. Also the years covered by each calendar year."""
    start = run.equity_start
    g = (run.equity / start).where(start > 0, 1.0)      # after a liquidation nothing changes
    yr = run.equity.index.year
    dur = (run.seg["end"] - run.seg.index.to_series()) / YEAR
    return pd.DataFrame({"return": g.groupby(yr).prod() - 1, "years": dur.groupby(yr).sum()})


def cagr_without(run, year):
    """CAGR (%) of the run with one calendar year's segments removed (the rest chained)."""
    y = yearly_growth(run)
    rest = y.drop(index=year)
    return 100 * ((1 + rest["return"]).prod() ** (1 / rest["years"].sum()) - 1)


# --- 5. Random benchmark ---------------------------------------------------------------------

def shuffle_spells(exposure, rng):
    """Random long/flat path with the SAME number of entries, the same time in market (in bars)
    and the same turnover as ``exposure``: the lengths of the long spells are shuffled among
    themselves, the flat spells among themselves, and they are laid out alternately starting with
    the same state as the original. Only the timing of the entries is random."""
    x = np.asarray(exposure, dtype=float)
    edges = np.r_[0, np.flatnonzero(np.diff(x) != 0) + 1, len(x)]
    lengths = np.diff(edges)
    states = x[edges[:-1]]
    ones, zeros = lengths[states == 1].copy(), lengths[states == 0].copy()
    rng.shuffle(ones)
    rng.shuffle(zeros)
    out_states = states                                  # same alternation, same first state
    out_lengths = np.empty_like(lengths)
    out_lengths[states == 1], out_lengths[states == 0] = ones, zeros
    return np.repeat(out_states, out_lengths)
