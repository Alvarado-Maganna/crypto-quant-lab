"""Myth kitchen of Phase 7, M2: popular trading ideas on invented prices.

Rules: ``experiments/phase-7-m2-decisions.md`` (MK1-MK16). Every price here is invented: no file is read. This is
NOT the engine: it exists because ``src/backtest.py`` holds only 0 or 1. It grades no card.

- **Markets** (MK2-MK4): ``draw_prices``: "fair", "rebound", "streaks"; 4h steps.
- **Account** (MK5): ``simulate``: a long leg and a short leg, vectorized over markets.
- **Rules** (MK7): one class per myth and one per simple twin, listed in ``ACCOUNTS``.
- **Summary and filter** (MK9-MK11): ``summarize``, ``apply_filter``.

Clock: a rule sees the price of step t and trades at that price; the next return is not known yet. In these markets
the close of a bar is the next open, so this is "decide at the close, execute at the next open". Money in USDT.
"""

from __future__ import annotations

import math

import numpy as np

ROOT_SEED = 20261222
STEPS_PER_DAY = 6
N_DAYS = 2_160
N_STEPS = N_DAYS * STEPS_PER_DAY
DAYS_PER_YEAR = 365
VOL = 0.61
STEP_VOL = VOL / math.sqrt(DAYS_PER_YEAR * STEPS_PER_DAY)
T_DF = 5
HALF_LIFE = 60                               # steps = 10 days, both memories
RHO = 0.5 ** (1 / HALF_LIFE)
MEMORY = 0.5                                 # long-run variance ratio: 1 - 0.5 (rebound), 1 + 0.5 (streaks)
LOSS_FLOOR = -0.99
INITIAL = 1_000.0
SIDE_COST = 0.0010
COST_SCALES = (0.0, 1.0, 2.0)
MMR = 0.005                                  # liquidation when equity <= 0.5 % of the notional (leveraged only)
BUST_LEVEL = 0.10                            # equity at or below 10 % of the initial balance, at any step
KILL_DRAWDOWN = 0.30
ENTRY_PROB = 1 / 30                          # random entries: one every 5 days on average, when flat
MARKETS = ("fair", "rebound", "streaks")
Z95 = 1.959964
EDGE = 1e-12                                 # float tolerance of filter point 3a (shares are multiples of 1/2000)


# --- 1. Markets ---------------------------------------------------------------------------------------

def market_rngs(kind, index, root=ROOT_SEED):
    """Three independent streams (noise, memory, entry coins) of market ``index`` of ``kind``."""
    ss = np.random.SeedSequence(root, spawn_key=(MARKETS.index(kind), int(index)))
    return [np.random.default_rng(s) for s in ss.spawn(3)]


def _t5(rng, n):
    return rng.standard_t(T_DF, n) / math.sqrt(T_DF / (T_DF - 2))


def draw_market(kind, index, *, root=ROOT_SEED, n_steps=N_STEPS):
    """``(prices, coins, n_floored)``: n_steps + 1 prices from 100, and one uniform per price for random entries."""
    noise, memory, coin = market_rngs(kind, index, root)
    e = _t5(noise, n_steps)
    x = None
    if kind == "fair":
        r = STEP_VOL * e
    elif kind == "rebound":                  # price = fair anchor x exp(AR(1) deviation)
        r = STEP_VOL * math.sqrt(1 - MEMORY) * e
        sd = STEP_VOL * math.sqrt(MEMORY / (2 * (1 - RHO)))
        z = memory.standard_normal(n_steps + 1)
        x = np.empty(n_steps + 1)
        x[0] = sd * z[0]
        s = sd * math.sqrt(1 - RHO ** 2)
        for t in range(1, n_steps + 1):
            x[t] = RHO * x[t - 1] + s * z[t]
    elif kind == "streaks":                  # the mean return flips between +m and -m
        m = STEP_VOL * math.sqrt(MEMORY * (1 - RHO) / (2 * RHO))
        u = memory.random(n_steps)
        flips = np.r_[0, np.cumsum(u[1:] < (1 - RHO) / 2)]
        sign = np.where((flips + (u[0] < 0.5)) % 2 == 0, 1.0, -1.0)
        r = m * sign + math.sqrt(STEP_VOL ** 2 - m ** 2) * e
    else:
        raise ValueError(f"unknown market {kind!r}")
    low = r < LOSS_FLOOR
    p = 100.0 * np.cumprod(np.r_[1.0, 1.0 + np.where(low, LOSS_FLOOR, r)])
    if x is not None:
        p = p * np.exp(x - x[0])
    return p, coin.random(n_steps + 1), int(low.sum())


def draw_prices(kind, indices, *, root=ROOT_SEED, n_steps=N_STEPS):
    out = [draw_market(kind, i, root=root, n_steps=n_steps) for i in indices]
    return np.array([o[0] for o in out]), np.array([o[1] for o in out]), np.array([o[2] for o in out])


# --- 2. Account ---------------------------------------------------------------------------------------

def notional(want, equity, cost, cap=1.0):
    """Notional of a buy: what the rule wants, never more than ``cap`` times the equity left after its cost."""
    return np.minimum(want, cap * equity / (1 + cap * cost))


def simulate(rule_class, price, coins, *, cost_scale=1.0, record=False, **params) -> dict:
    """Run one account per row of ``price``. ``rule.step(t, P, E, coin)`` returns the change of the quantity of the
    long leg and of the short leg (both legs are >= 0). Cost = side cost x |change| x price, on each leg. At the last
    price both legs are closed. A leveraged rule whose equity falls to MMR x notional is liquidated: equity 0 for good.
    """
    price = np.asarray(price, dtype=float)
    n, last = price.shape[0], price.shape[1] - 1
    if last % STEPS_PER_DAY:
        raise ValueError("the steps must fill whole days")
    c = SIDE_COST * cost_scale
    rule = rule_class(n, c, **params)
    cash, ql, qs = np.full(n, INITIAL), np.zeros(n), np.zeros(n)
    peak, dd, low = np.full(n, INITIAL), np.zeros(n), np.full(n, INITIAL)
    day_eq, s1, s2 = np.full(n, INITIAL), np.zeros(n), np.zeros(n)
    trips, resizes = np.zeros(n, int), np.zeros(n, int)
    cost_rel, gross_expo = np.zeros(n), np.zeros(n)
    dead = np.zeros(n, bool)
    path = np.empty_like(price) if record else None
    for t in range(last + 1):
        p = price[:, t]
        eq = cash + (ql - qs) * p
        if rule.leveraged:
            hit = ~dead & (ql + qs > 0) & (eq <= MMR * (ql + qs) * p)
            if hit.any():
                dead |= hit
                cash, ql, qs = np.where(hit, 0.0, cash), np.where(hit, 0.0, ql), np.where(hit, 0.0, qs)
                eq = np.where(hit, 0.0, eq)
        if t == last:
            dl, ds = -ql, -qs
        else:
            dl, ds = rule.step(t, p, eq, coins[:, t])
            if rule.leveraged:
                dl, ds = np.where(dead, 0.0, dl), np.where(dead, 0.0, ds)
        moved = (dl != 0) | (ds != 0)
        if moved.any():
            fee = c * (np.abs(dl) + np.abs(ds)) * p
            was = (ql != 0) | (qs != 0)
            cash = cash - (dl - ds) * p - fee
            ql, qs = ql + dl, qs + ds
            now = (ql != 0) | (qs != 0)
            trips += (~was & now)
            resizes += (was & now & moved)
            cost_rel += np.divide(fee, eq, out=np.zeros(n), where=eq > 0)
            eq = cash + (ql - qs) * p
        gross_expo += np.divide((ql + qs) * p, eq, out=np.zeros(n), where=eq > 0)
        peak = np.maximum(peak, eq)
        dd = np.maximum(dd, 1 - eq / peak)
        low = np.minimum(low, eq)
        if record:
            path[:, t] = eq
        if t and t % STEPS_PER_DAY == 0:
            r = np.divide(eq, day_eq, out=np.ones(n), where=day_eq > 0) - 1
            s1 += r
            s2 += r * r
            day_eq = eq
    days = last // STEPS_PER_DAY
    mean = s1 / days
    var = np.maximum(s2 - days * mean ** 2, 0.0) / (days - 1)
    sharpe = np.divide(mean, np.sqrt(var), out=np.zeros(n), where=var > 1e-24) * math.sqrt(DAYS_PER_YEAR)
    out = {"final": eq, "sharpe": sharpe, "mean_daily": mean, "max_dd": dd, "bust": low <= BUST_LEVEL * INITIAL,
           "kill": dd >= KILL_DRAWDOWN, "liquidated": dead, "round_trips": trips, "resizes": resizes,
           "annual_cost": cost_rel / (days / DAYS_PER_YEAR), "gross_exposure": gross_expo / (last + 1)}
    for k, v in out.items():
        if not np.isfinite(np.asarray(v, dtype=float)).all():
            raise FloatingPointError(f"{k} is not finite: the run stops")
    if record:
        out["path"] = path
    return out


# --- 3. Rules -----------------------------------------------------------------------------------------

class Rule:
    leveraged = False

    def __init__(self, n, cost):
        self.n, self.c, self.zero = n, cost, np.zeros(n)
        self.q = np.zeros(n)                 # long quantity held
        self.entry = np.ones(n)


class BuyHold(Rule):
    def step(self, t, p, eq, coin):
        return (notional(eq, eq, self.c) / p if t == 0 else self.zero), self.zero


class LongShort(Rule):
    """Long 1 plus short h, both reset to the equity every 30 days."""

    def __init__(self, n, cost, h):
        super().__init__(n, cost)
        self.h, self.qs = h, np.zeros(n)

    def step(self, t, p, eq, coin):
        if t % (30 * STEPS_PER_DAY):
            return self.zero, self.zero
        q = eq / (1 + self.c * (1 + self.h)) / p
        dl, ds = q - self.q, self.h * q - self.qs
        self.q, self.qs = q, self.h * q
        return dl, ds


class HoldLess(Rule):
    """Twin of LongShort: long 1 - h, reset at the same steps."""

    def __init__(self, n, cost, h):
        super().__init__(n, cost)
        self.h = h

    def step(self, t, p, eq, coin):
        if t % (30 * STEPS_PER_DAY):
            return self.zero, self.zero
        q = notional((1 - self.h) * eq, eq, self.c) / p
        dl, self.q = q - self.q, q
        return dl, self.zero


class Grid(Rule):
    """``units`` purchases, one every 3 % below the centre; each is sold one level above. No stop. When flat, the
    centre follows the price up in moves of 3 %. ``units`` = 1 is the twin: a single purchase of everything."""

    def __init__(self, n, cost, units=10, gap=0.03):
        super().__init__(n, cost)
        self.units, self.gap = units, gap
        self.qty = np.zeros((n, units))
        self.unit = np.zeros(n)
        self.centre = None
        self.down = (1 + gap) ** -np.arange(1, units + 1)

    def step(self, t, p, eq, coin):
        if self.centre is None:
            self.centre = p.copy()
        held = self.qty > 0
        flat = ~held.any(axis=1)
        self.centre = np.where(flat & (p >= self.centre * (1 + self.gap)), p, self.centre)
        self.unit = np.where(flat, notional(eq, eq, self.c) / self.units, self.unit)
        level = self.centre[:, None] * self.down
        buy = ~held & (p[:, None] <= level)
        sell = held & (p[:, None] >= level * (1 + self.gap) * (1 - 1e-12))
        dq = np.where(buy, (self.unit / p)[:, None], 0.0) - np.where(sell, self.qty, 0.0)
        before = self.qty.sum(axis=1)
        self.qty = np.where(sell, 0.0, self.qty + np.where(buy, dq, 0.0))
        moved = (buy | sell).any(axis=1)
        after = self.qty.sum(axis=1)
        # when every level is sold, return minus the running total (the same float sum the account keeps), so
        # that the account's quantity is exactly 0 and the next purchase opens a new round trip
        dl = np.where(moved, np.where(after == 0, -self.q, after - before), 0.0)
        self.q = self.q + dl
        return dl, self.zero


class AverageDown(Rule):
    """A first purchase of 1/``units``; one more each time the price is 5 % below the last purchase; everything is
    sold 5 % above the average price. No stop. ``units`` = 1 is the twin: everything at the first purchase."""

    def __init__(self, n, cost, units=4, step=0.05):
        super().__init__(n, cost)
        self.units, self.gap = units, step
        self.k, self.paid, self.unit, self.last = np.zeros(n, int), np.zeros(n), np.zeros(n), np.ones(n)

    def step(self, t, p, eq, coin):
        flat = self.k == 0
        avg = np.divide(self.paid, self.q, out=np.full(self.n, np.inf), where=self.q > 0)
        out = ~flat & (p >= avg * (1 + self.gap))
        self.unit = np.where(flat, notional(eq, eq, self.c) / self.units, self.unit)
        buy = flat | (~out & (self.k < self.units) & (p <= self.last * (1 - self.gap)))
        dq = np.where(buy, self.unit / p, 0.0) - np.where(out, self.q, 0.0)
        self.q = np.where(out, 0.0, self.q + np.where(buy, self.unit / p, 0.0))
        self.paid = np.where(out, 0.0, self.paid + np.where(buy, self.unit, 0.0))
        self.last = np.where(buy, p, self.last)
        self.k = np.where(out, 0, self.k + buy)
        return dq, self.zero


class Bets(Rule):
    """Long bets that end 5 % above or below their entry; the next one starts one step later. ``mode``:
    "martingale" doubles after a loss (7 rungs, stake on the equity at the start of the series, back to the base after
    a win or after the last rung); "press" doubles after a win (4 rungs, stays on the last one, back to the base after
    a loss, stake on the current equity); "fixed" always stakes ``base``. ``cap``: most notional per equity."""

    def __init__(self, n, cost, mode, base, rungs=1, cap=1.0, move=0.05):
        super().__init__(n, cost)
        self.mode, self.base, self.rungs, self.cap, self.move = mode, base, rungs, cap, move
        self.leveraged = cap > 1
        self.k, self.series = np.zeros(n, int), np.zeros(n)

    def step(self, t, p, eq, coin):
        flat = self.q == 0
        win = ~flat & (p >= self.entry * (1 + self.move))
        loss = ~flat & (p <= self.entry * (1 - self.move))
        if self.mode == "martingale":
            self.series = np.where(flat & (self.k == 0), eq, self.series)
            stake = self.series
        else:
            stake = eq
        q = notional(self.base * 2.0 ** self.k * stake, eq, self.c, self.cap) / p
        dq = np.where(flat, q, np.where(win | loss, -self.q, 0.0))
        self.q = np.where(flat, q, np.where(win | loss, 0.0, self.q))
        self.entry = np.where(flat, p, self.entry)
        if self.mode == "martingale":
            self.k = np.where(win, 0, np.where(loss, (self.k + 1) % self.rungs, self.k))
        elif self.mode == "press":
            self.k = np.where(loss, 0, np.where(win, np.minimum(self.k + 1, self.rungs - 1), self.k))
        return dq, self.zero


class Rescue(Rule):
    """Long half the account. +5 %: take the profit. -5 %: open an equal short (the loss is frozen). Frozen: 5 % lower,
    close the short and keep the long, whose exit is now halfway between the entry and that price; another 5 % lower,
    freeze again. Frozen and back at the entry: close both. ``hedge`` False is the twin: sell instead of opening the
    short and buy back instead of closing it, at the same steps."""
    FLAT, OPEN, FROZEN = 0, 1, 2

    def __init__(self, n, cost, hedge=True, move=0.05):
        super().__init__(n, cost)
        self.hedge, self.move = hedge, move
        self.state, self.ref, self.target = np.zeros(n, int), np.ones(n), np.ones(n)

    def step(self, t, p, eq, coin):
        flat, open_, frozen = self.state == 0, self.state == 1, self.state == 2
        done = open_ & (p >= self.target)
        freeze = open_ & (p <= self.ref * (1 - self.move))
        back = frozen & (p >= self.entry)
        thaw = frozen & (p <= self.ref * (1 - self.move))
        q0 = self.q
        q = np.where(flat, notional(0.5 * eq, eq, self.c) / p, q0)
        if self.hedge:
            dl = np.where(flat, q, np.where(done | back, -q0, 0.0))
            ds = np.where(freeze, q0, np.where(back | thaw, -q0, 0.0))
        else:
            dl = np.where(flat, q, np.where(done | freeze, -q0, np.where(thaw, q0, 0.0)))
            ds = self.zero
        self.q = np.where(done | back, 0.0, q)
        self.entry = np.where(flat, p, self.entry)
        self.target = np.where(flat, p * (1 + self.move), np.where(thaw, (self.entry + p) / 2, self.target))
        self.ref = np.where(flat | freeze | thaw, p, self.ref)
        self.state = np.where(flat | thaw, 1, np.where(freeze, 2, np.where(done | back, 0, self.state)))
        return dl, ds


class Exits(Rule):
    """Random entries with the whole account. ``trail`` given: stop 3 % below the entry, or ``trail`` below the
    highest price since the entry, whichever is higher ("cut short, let it run"). ``trail`` None is the twin: the same
    coins, out 5 % above or below the entry."""

    def __init__(self, n, cost, stop=0.03, trail=0.15, move=0.05):
        super().__init__(n, cost)
        self.stop, self.trail, self.move = stop, trail, move
        self.high = np.ones(n)

    def step(self, t, p, eq, coin):
        flat = self.q == 0
        go = flat & (coin < ENTRY_PROB)
        self.high = np.where(flat, p, np.maximum(self.high, p))
        if self.trail is None:
            out = (p >= self.entry * (1 + self.move)) | (p <= self.entry * (1 - self.move))
        else:
            out = p <= np.maximum(self.entry * (1 - self.stop), self.high * (1 - self.trail))
        out = ~flat & out
        q = notional(eq, eq, self.c) / p
        dq = np.where(go, q, np.where(out, -self.q, 0.0))
        self.q = np.where(go, q, np.where(out, 0.0, self.q))
        self.entry = np.where(go, p, self.entry)
        return dq, self.zero


H = (0.25, 0.50, 0.75, 1.0)
ACCOUNTS = {"buy_hold": (BuyHold, {})}
for _h in H:
    ACCOUNTS[f"long_short_{_h:.2f}"] = (LongShort, {"h": _h})
    ACCOUNTS[f"long_short_{_h:.2f}_twin"] = (HoldLess, {"h": _h})
ACCOUNTS.update({
    "grid": (Grid, {"units": 10}), "grid_twin": (Grid, {"units": 1}),
    "martingale_1x": (Bets, {"mode": "martingale", "base": 1 / 64, "rungs": 7}),
    "martingale_1x_twin": (Bets, {"mode": "fixed", "base": 3.53 / 64}),
    "martingale_10x": (Bets, {"mode": "martingale", "base": 10 / 64, "rungs": 7, "cap": 10.0}),
    "martingale_10x_twin": (Bets, {"mode": "fixed", "base": 35.3 / 64}),
    "average_down": (AverageDown, {"units": 4}), "average_down_twin": (AverageDown, {"units": 1}),
    "rescue": (Rescue, {"hedge": True}), "rescue_twin": (Rescue, {"hedge": False}),
    "stop_run": (Exits, {"trail": 0.15}), "stop_run_twin": (Exits, {"trail": None}),
    "press": (Bets, {"mode": "press", "base": 1 / 8, "rungs": 4}),
    "press_twin": (Bets, {"mode": "fixed", "base": 2.5 / 8}),
})

# Fixed before the run (MK9): friendly market, exact rule, economic reason, runnable (or cost to build it known)
MYTHS = {
    "long_short_0.50": ("fair", True, False, True),
    "grid": ("rebound", True, True, True),
    "martingale_1x": ("rebound", True, False, True),
    "martingale_10x": ("rebound", True, False, False),
    "average_down": ("rebound", True, True, True),
    "rescue": ("rebound", True, False, True),
    "stop_run": ("streaks", True, True, True),
    "press": ("streaks", True, True, True),
}


def run_block(kind, indices, *, root=ROOT_SEED, n_steps=N_STEPS, accounts=ACCOUNTS) -> dict:
    """``{(account, cost scale): metrics}`` for a block of markets: the unit of work of the launcher."""
    price, coins, floored = draw_prices(kind, indices, root=root, n_steps=n_steps)
    out = {(a, s): simulate(cls, price, coins, cost_scale=s, **kw)
           for a, (cls, kw) in accounts.items() for s in COST_SCALES}
    out["floored"] = floored
    return out


# --- 4. Summary and filter --------------------------------------------------------------------------------

def mean_ci(x):
    x = np.asarray(x, dtype=float)
    m, se = float(x.mean()), float(x.std(ddof=1) / math.sqrt(len(x)))
    return {"mean": m, "se": se, "low": m - Z95 * se, "high": m + Z95 * se}


def summarize(results) -> dict:
    """``results[kind][(account, scale)]`` = metrics of every market → means, shares, quantiles, paired twins."""
    out = {}
    for kind, res in results.items():
        for (a, s), m in ((k, v) for k, v in res.items() if k != "floored"):
            row = {"sharpe": mean_ci(m["sharpe"]), "mean_daily": mean_ci(m["mean_daily"]),
                   "annual_cost": mean_ci(m["annual_cost"]), "gross_exposure": float(m["gross_exposure"].mean()),
                   "final_mean": float(m["final"].mean()),
                   "final_q": [float(q) for q in np.quantile(m["final"], [0.05, 0.25, 0.5, 0.75, 0.95])],
                   "share_gain": float((m["final"] > INITIAL).mean()), "bust": float(m["bust"].mean()),
                   "kill": float(m["kill"].mean()), "liquidated": float(m["liquidated"].mean()),
                   "max_dd_median": float(np.median(m["max_dd"])),
                   "round_trips_median": float(np.median(m["round_trips"])),
                   "resizes_median": float(np.median(m["resizes"]))}
            if (a + "_twin", s) in res:
                row["sharpe_minus_twin"] = mean_ci(m["sharpe"] - res[(a + "_twin", s)]["sharpe"])
            out[f"{kind}|{a}|x{s:g}"] = row
    return out


def apply_filter(summary, myths=MYTHS) -> dict:
    """MK9-MK11, mechanical. A myth goes up only with every point True."""
    out = {}
    for a, (friend, rule, reason, runnable) in myths.items():
        def g(kind, s, name=a):
            return summary[f"{kind}|{name}|x{s}"]
        pts = {
            "1 exact rule": rule,
            "2 economic reason": reason,
            # + EDGE: k/2000 + 0.01 can round below (k + 20)/2000; the exact edge passes, as MK9 says
            "3a bust <= buy and hold + 1 pp": all(g(k, 2)["bust"] <= g(k, 2, "buy_hold")["bust"] + 0.01 + EDGE
                                                  for k in MARKETS),
            "3b annual cost x2 <= 25 %": all(g(k, 2)["annual_cost"]["mean"] <= 0.25 for k in MARKETS),
            "3c Sharpe x2 > 0 in its friendly market": g(friend, 2)["sharpe"]["low"] > 0,
            "4 round trips >= 30": all(g(k, 1)["round_trips_median"] >= 30 for k in MARKETS),
            "5 runnable or cost known": runnable,
            "6 better than its twin in its friendly market": g(friend, 1)["sharpe_minus_twin"]["low"] > 0,
        }
        out[a] = {"friendly_market": friend, "points": pts, "goes_up": all(pts.values())}
    return out
