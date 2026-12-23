"""Volatility targeting on invented prices (Phase 7, M4).

Rules: ``experiments/phase-7-m4-decisions.md`` (VT1-VT14). Every price here is invented: no file is read. This is NOT
the engine (``src/backtest.py`` holds only 0 or 1) and it grades no card.

Clock: one step = one day at 00:00 UTC. The weight of day t uses the returns up to the price of day t and trades at that
price; the next return is not known yet. Money in USDT.
"""

from __future__ import annotations

import math

import numpy as np

ROOT_SEED = 20261223
N_MARKETS = 2_000
N_DAYS = 2_160
WARM_UP = 90                                 # days before the account opens (the longest window)
BURN_IN = 500                                # days thrown away so that the volatility forgets its start
YEAR = 365
VOL = 0.61                                   # annual, buy and hold (phase-7-plan.md, section 4)
SHARPE = 1.007                               # annual, buy and hold (same source)
ALPHA, BETA = 0.097407, 0.874306             # notebook 16, last monthly GARCH(1,1) fit, data to 2025-10-31
T_DF = 6.7                                   # DERIVED: excess kurtosis 15.5 (card 15) given ALPHA and BETA
DAY_VAR = VOL ** 2 / YEAR
DAY_MEAN = SHARPE * VOL / YEAR
LOSS_FLOOR = -0.99
MARKETS = ("steady", "storms_flat", "storms_paid")
INITIAL = 1_000.0
SIDE_COST = 0.0010
COST_SCALES = (0.0, 1.0, 2.0)
KILL_DRAWDOWN = 0.30
Z95 = 1.959964
MIN_GAIN = 0.02                              # VT10: drawdown points that count as a real improvement
# name: (annual target, window in days, band); "main" is the only one that answers the question
VARIANTS = {"main": (0.40, 30, 0.05), "target_20": (0.20, 30, 0.05), "window_90": (0.40, 90, 0.05),
            "daily": (0.40, 30, 0.001)}


# --- 1. Markets ---------------------------------------------------------------------------------------

def draw_noise(index, *, root=ROOT_SEED, n_days=N_DAYS):
    """Student t noise with variance 1. The three markets of one ``index`` share it."""
    rng = np.random.default_rng(np.random.SeedSequence(root, spawn_key=(int(index),)))
    return rng.standard_t(T_DF, BURN_IN + WARM_UP + n_days) / math.sqrt(T_DF / (T_DF - 2))


def draw_prices(kind, indices, *, root=ROOT_SEED, n_days=N_DAYS):
    """``(prices, n_floored)``: one row per market, WARM_UP + n_days + 1 prices from 100."""
    if kind not in MARKETS:
        raise ValueError(f"unknown market {kind!r}")
    z = np.array([draw_noise(i, root=root, n_days=n_days) for i in indices])
    n, total = z.shape
    h, r = np.full(n, DAY_VAR), np.empty((n, total))
    for t in range(total):
        mean = DAY_MEAN * h / DAY_VAR if kind == "storms_paid" else DAY_MEAN
        shock = np.sqrt(h) * z[:, t]
        r[:, t] = mean + shock
        if kind != "steady":
            h = DAY_VAR * (1 - ALPHA - BETA) + ALPHA * shock ** 2 + BETA * h
    r = r[:, BURN_IN:]
    low = r < LOSS_FLOOR
    growth = np.cumprod(1 + np.where(low, LOSS_FLOOR, r), axis=1)
    return 100.0 * np.hstack([np.ones((n, 1)), growth]), low.sum(axis=1)


# --- 2. Weights and account -----------------------------------------------------------------------------

def target_weights(price, target, window):
    """``min(1, target / sigma)`` for the days of the account. ``price`` includes the WARM_UP days before it.
    sigma = annualized std (ddof 1) of the last ``window`` daily returns known at that price."""
    if not 2 <= window <= WARM_UP:
        raise ValueError("window must be between 2 and WARM_UP")
    r = price[:, 1:] / price[:, :-1] - 1
    out = np.empty((price.shape[0], price.shape[1] - WARM_UP))
    for t in range(out.shape[1]):
        end = WARM_UP + t                    # r[:, end - 1] is the return that ends at the price of day t
        sigma = r[:, end - window:end].std(axis=1, ddof=1) * math.sqrt(YEAR)
        out[:, t] = np.minimum(1.0, target / sigma)
    return out


def simulate(price, weights, band, *, cost_scale=1.0, record=False) -> dict:
    """One account per row. ``price`` and ``weights`` start on the day the account opens. It trades to the target
    weight on day 0 and then only when the weight held is at least ``band`` away from it. Never above 1x, never short.
    Cost = side cost x |change| x price. Everything is sold at the last price."""
    price, weights = np.asarray(price, float), np.asarray(weights, float)
    if price.shape != weights.shape:
        raise ValueError("price and weights must have the same shape")
    if not ((weights >= 0) & (weights <= 1)).all():
        raise ValueError("weights must be between 0 and 1")
    n, last = price.shape[0], price.shape[1] - 1
    c = SIDE_COST * cost_scale
    cash, q = np.full(n, INITIAL), np.zeros(n)
    eq, peak, dd = np.full(n, INITIAL), np.full(n, INITIAL), np.zeros(n)
    s1, s2, expo, cost = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    resizes, day_eq = np.zeros(n, int), np.full(n, INITIAL)
    path = np.empty((2,) + price.shape) if record else None
    for t in range(last + 1):
        p = price[:, t]
        held = q * p
        eq = cash + held
        if t == last:
            want, go = np.zeros(n), q > 0
        else:
            # the most that the cash can buy after its own fee is (eq + c * held) / (1 + c)
            want = np.minimum(weights[:, t] * eq, (eq + c * held) / (1 + c))
            go = np.full(n, True) if t == 0 else np.abs(weights[:, t] - held / eq) >= band
        move = np.where(go, want - held, 0.0)
        fee = c * np.abs(move)
        cash = cash - move - fee
        q = np.where(go, want / p, q)
        if 0 < t < last:
            resizes += go
        cost += fee / eq
        eq = cash + q * p
        if t < last:
            expo += q * p / eq
        peak = np.maximum(peak, eq)
        dd = np.maximum(dd, 1 - eq / peak)
        if t:
            r = eq / day_eq - 1
            s1 += r
            s2 += r * r
        day_eq = eq
        if record:
            path[0, :, t], path[1, :, t] = eq, q * p / eq
    mean = s1 / last
    sd = np.sqrt(np.maximum(s2 - last * mean ** 2, 0.0) / (last - 1))
    out = {"final": eq, "sharpe": mean / sd * math.sqrt(YEAR), "vol": sd * math.sqrt(YEAR), "max_dd": dd,
           "kill": dd >= KILL_DRAWDOWN, "exposure": expo / last, "resizes": resizes,
           "annual_cost": cost / (last / YEAR)}
    for k, v in out.items():
        if not np.isfinite(np.asarray(v, float)).all():
            raise FloatingPointError(f"{k} is not finite: the run stops")
    if record:
        out["path"] = path
    return out


def run_block(kind, indices, *, root=ROOT_SEED, n_days=N_DAYS, record=False) -> dict:
    """``{(account, cost scale): metrics}``. The twin of a variant holds, all the time, the average size that the
    variant held in that same market and at that cost scale."""
    full, floored = draw_prices(kind, indices, root=root, n_days=n_days)
    price, out = full[:, WARM_UP:], {"floored": floored}
    one = np.ones_like(price)
    weights = {v: target_weights(full, tg, w) for v, (tg, w, _) in VARIANTS.items()}
    for s in COST_SCALES:
        out["buy_hold", s] = simulate(price, one, 2.0, cost_scale=s, record=record)
        for v, (_, _, band) in VARIANTS.items():
            m = simulate(price, weights[v], band, cost_scale=s, record=record)
            out[v, s] = m
            out[v + "_twin", s] = simulate(price, one * m["exposure"][:, None], band, cost_scale=s, record=record)
    if record:
        out["price"] = price
    return out


# --- 3. Summary ------------------------------------------------------------------------------------------

def mean_ci(x):
    x = np.asarray(x, float)
    m, se = float(x.mean()), float(x.std(ddof=1) / math.sqrt(len(x)))
    return {"mean": m, "low": m - Z95 * se, "high": m + Z95 * se}


def summarize(results) -> dict:
    """``results[kind][(account, scale)]`` = metrics of every market. Differences are paired, market by market."""
    out = {}
    for kind, res in results.items():
        for key, m in res.items():
            if not isinstance(key, tuple):
                continue
            a, s = key
            row = {"final_median": float(np.median(m["final"])), "final_mean": float(m["final"].mean()),
                   "final_q05": float(np.quantile(m["final"], 0.05)), "share_loss": float((m["final"] < INITIAL).mean()),
                   "max_dd_median": float(np.median(m["max_dd"])), "max_dd_q95": float(np.quantile(m["max_dd"], 0.95)),
                   "kill": float(m["kill"].mean()), "sharpe": mean_ci(m["sharpe"]), "vol": mean_ci(m["vol"]),
                   "exposure": float(m["exposure"].mean()), "resizes_per_year": float(m["resizes"].mean() / (N_DAYS / YEAR)),
                   "annual_cost": mean_ci(m["annual_cost"])}
            others = {"buy_hold": "buy_hold"} if a.endswith("_twin") else {"buy_hold": "buy_hold", "twin": a + "_twin"}
            for name, b in others.items():
                if a != "buy_hold":
                    o = res[b, s]
                    row["vs_" + name] = {"dd_saved": mean_ci(o["max_dd"] - m["max_dd"]),
                                         "share_smaller_dd": float((m["max_dd"] < o["max_dd"]).mean()),
                                         "sharpe_gain": mean_ci(m["sharpe"] - o["sharpe"]),
                                         "final_ratio_median": float(np.median(m["final"] / o["final"]))}
            out[f"{kind}|{a}|x{s:g}"] = row
    return out


def reading(summary) -> dict:
    """VT10, mechanical, on "main" at costs x1. ``helps`` needs both storm markets."""
    def saved(kind):
        return summary[f"{kind}|main|x1"]["vs_twin"]["dd_saved"]
    pts = {k: saved(k)["mean"] >= MIN_GAIN and saved(k)["low"] > 0 for k in ("storms_flat", "storms_paid")}
    return {"dial_beats_twin": pts, "helps": all(pts.values()),
            "control_ok": abs(saved("steady")["mean"]) < MIN_GAIN}
