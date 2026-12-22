"""Tests of ``src/myths.py`` (Phase 7, M2; decisions MK1-MK16 of ``experiments/phase-7-m2-decisions.md``).

Only toy markets (root seed 4242, never 20261222) and hand-made price paths. These tests check accounting and
identities; no test prints or asserts how well any myth does.
"""

from __future__ import annotations

import builtins
import io
import math
import statistics

import numpy as np
import pandas as pd
import pytest

from src import backtest
from src import myths as M

TOY = 4242
C = M.SIDE_COST


# --- helpers ------------------------------------------------------------------------------------------

def one(prices):
    return np.asarray(prices, dtype=float)[None, :]


def coins_for(n_prices, entries=()):
    c = np.ones((1, n_prices))
    c[0, list(entries)] = 0.0
    return c


def recording(cls):
    """A subclass of ``cls`` that logs, at every step, the orders it returns and its own state."""
    log = []

    class Rec(cls):
        def step(self, t, p, eq, coin):
            dl, ds = super().step(t, p, eq, coin)
            dl = np.broadcast_to(np.asarray(dl, dtype=float), p.shape).copy()
            ds = np.broadcast_to(np.asarray(ds, dtype=float), p.shape).copy()
            log.append({"t": t, "dl": dl, "ds": ds, "eq": np.array(eq, dtype=float), "p": p.copy()})
            return dl, ds

    return Rec, log


def run(cls, prices, coins=None, scale=1.0, **kw):
    price = one(prices)
    coins = coins_for(price.shape[1]) if coins is None else coins
    rec, log = recording(cls)
    out = M.simulate(rec, price, coins, cost_scale=scale, record=True, **kw)
    return out, log


def bet(eq, notional, ratio):
    """Equity after buying ``notional`` and selling it after the price moved by ``ratio``, 10 bps per side."""
    return eq - notional * (1 + C) + notional * ratio * (1 - C)


def toy_market(kind, n=4, steps=360):
    return M.draw_prices(kind, range(n), root=TOY, n_steps=steps)


# --- constants and accounts as written in the decisions ----------------------------------------------

def test_constants_match_the_decisions():
    assert M.ROOT_SEED == 20261222
    assert M.N_DAYS == 2_160 and M.STEPS_PER_DAY == 6 and M.N_STEPS == 12_960          # MK1
    assert M.VOL == 0.61 and M.T_DF == 5                                                   # MK2
    assert M.HALF_LIFE == 60 and M.RHO ** 60 == pytest.approx(0.5)                         # 10 days
    assert M.MEMORY == 0.5                                                                 # MK3, MK4
    assert M.INITIAL == 1_000.0 and M.SIDE_COST == 0.0010 and M.COST_SCALES == (0.0, 1.0, 2.0)   # MK5
    assert M.MMR == 0.005                                                                  # MK6
    assert M.BUST_LEVEL == 0.10 and M.KILL_DRAWDOWN == 0.30                                # MK8
    assert M.ENTRY_PROB * 6 * 5 == pytest.approx(1.0)                                      # one every 5 days
    assert M.MARKETS == ("fair", "rebound", "streaks")


def test_accounts_match_the_decisions():
    A = M.ACCOUNTS
    for h in (0.25, 0.5, 0.75, 1.0):
        assert A[f"long_short_{h:.2f}"] == (M.LongShort, {"h": h})
        assert A[f"long_short_{h:.2f}_twin"] == (M.HoldLess, {"h": h})
    assert A["grid"] == (M.Grid, {"units": 10}) and A["grid_twin"] == (M.Grid, {"units": 1})
    assert A["martingale_1x"] == (M.Bets, {"mode": "martingale", "base": 1 / 64, "rungs": 7})
    assert A["martingale_10x"] == (M.Bets, {"mode": "martingale", "base": 10 / 64, "rungs": 7, "cap": 10.0})
    assert A["martingale_1x_twin"] == (M.Bets, {"mode": "fixed", "base": 3.53 / 64})
    assert A["martingale_10x_twin"] == (M.Bets, {"mode": "fixed", "base": 35.3 / 64})
    assert A["average_down"] == (M.AverageDown, {"units": 4}) and A["average_down_twin"][1] == {"units": 1}
    assert A["rescue"] == (M.Rescue, {"hedge": True}) and A["rescue_twin"] == (M.Rescue, {"hedge": False})
    assert A["stop_run"] == (M.Exits, {"trail": 0.15}) and A["stop_run_twin"] == (M.Exits, {"trail": None})
    assert A["press"] == (M.Bets, {"mode": "press", "base": 1 / 8, "rungs": 4})
    assert A["press_twin"] == (M.Bets, {"mode": "fixed", "base": 2.5 / 8})
    assert len(A) == 1 + 8 + 14
    for a in A:
        if not a.endswith("_twin") and a != "buy_hold":
            assert a + "_twin" in A


def test_derived_twin_stakes():
    """MK7: 3.53 = mean stake of the 7-rung ladder in a fair game; 0.3125 = mean stake of the press ladder."""
    pi = np.array([0.5 ** k for k in range(7)])
    assert (pi * 2.0 ** np.arange(7)).sum() / pi.sum() == pytest.approx(3.53, abs=0.005)
    press = {0: 1 / 2, 1: 1 / 4, 2: 1 / 8, 3: 1 / 8}                      # stays on the last rung after a win
    assert sum(w * [1 / 8, 1 / 4, 1 / 2, 1][k] for k, w in press.items()) == pytest.approx(2.5 / 8)


def test_filter_table_matches_the_decisions():
    assert M.MYTHS == {
        "long_short_0.50": ("fair", True, False, True),
        "grid": ("rebound", True, True, True),
        "martingale_1x": ("rebound", True, False, True),
        "martingale_10x": ("rebound", True, False, False),
        "average_down": ("rebound", True, True, True),
        "rescue": ("rebound", True, False, True),
        "stop_run": ("streaks", True, True, True),
        "press": ("streaks", True, True, True),
    }


# --- hand-made paths, one per rule -----------------------------------------------------------------------

def test_grid_buys_two_levels_in_one_step_and_sells_one():
    prices = [100, 100, 94, 94, 97.1, 97.1, 97.1]
    out, log = run(M.Grid, prices, units=10)
    u = 1_000 / (1 + C) / 10
    q = u / 94                                          # 94 is below 100/1.03 and 100/1.03**2: two levels
    assert log[2]["dl"][0] == pytest.approx(2 * q, rel=1e-12)
    assert log[4]["dl"][0] == pytest.approx(-q, rel=1e-12)   # 97.1 >= level 2 x 1.03 = 97.087; level 1 sells at 100
    assert all(log[t]["dl"][0] == 0 for t in (0, 1, 3, 5))
    cash = 1_000 - 2 * u * (1 + C) + q * 97.1 * (1 - C)
    final = cash + q * 97.1 * (1 - C)
    assert out["final"][0] == pytest.approx(final, rel=1e-12)
    assert out["path"][0, 2] == pytest.approx(1_000 - 2 * u * (1 + C) + 2 * q * 94, rel=1e-12)
    assert out["round_trips"][0] == 1 and out["resizes"][0] == 1


def test_grid_twin_buys_everything_at_the_first_level_and_sells_at_the_centre():
    prices = [100, 97, 99, 100, 100, 100, 100]
    out, log = run(M.Grid, prices, units=1)
    n = 1_000 / (1 + C)
    assert log[1]["dl"][0] == pytest.approx(n / 97, rel=1e-12)
    assert log[3]["dl"][0] == pytest.approx(-n / 97, rel=1e-12)
    assert out["final"][0] == pytest.approx(n / 97 * 100 * (1 - C), rel=1e-12)
    assert out["round_trips"][0] == 1 and out["resizes"][0] == 0


def test_grid_centre_follows_the_price_up_only_when_flat():
    prices = [100, 103.5, 103.5, 100.5, 100, 100, 100]
    out, log = run(M.Grid, prices, units=10)
    # flat at 103.5 >= 100 x 1.03: the centre moves to 103.5, whose first level is 103.5 / 1.03 = 100.49
    assert log[3]["dl"][0] == 0                         # 100.5 is above that level
    assert log[4]["dl"][0] > 0                          # 100 is below it (with the old centre it would not buy)


def test_grid_quantity_is_exactly_zero_whenever_the_rule_is_flat():
    """The engine's long quantity must be exactly 0 when every level is sold; otherwise the next purchase is
    counted as a resize, not as a new round trip (protocol section 2)."""
    price, coins, _ = toy_market("rebound", n=20, steps=6 * 120)
    rec, log = recording(M.Grid)
    holding = []

    class G(rec):
        def step(self, t, p, eq, coin):
            dl, ds = super().step(t, p, eq, coin)
            holding.append((self.qty > 0).any(axis=1))
            return dl, ds

    out = M.simulate(G, price, coins, cost_scale=1.0, units=10)
    ql = np.zeros(price.shape[0])
    opens = np.zeros(price.shape[0], int)
    was = np.zeros(price.shape[0], bool)
    for row, held in zip(log, holding):
        ql = ql + row["dl"]
        assert (ql[~held] == 0).all()
        opens += ~was & held
        was = held
    np.testing.assert_array_equal(out["round_trips"], opens)


def test_martingale_climbs_seven_rungs_and_goes_back_to_the_base():
    p, prices = 100.0, []
    for _ in range(7):                                  # seven losses: enter, then 5 % lower
        prices += [p, p * (1 - 0.05)]
        p = p * (1 - 0.05)
    prices += [p, p * (1 + 0.05)]                       # a win at the base
    p = p * (1 + 0.05)
    prices += [p, p, p]                                 # one more bet at the base, closed at the end
    assert len(prices) == 19
    out, log = run(M.Bets, prices, mode="martingale", base=1 / 64, rungs=7)
    eq, want = 1_000.0, []
    for k in range(7):
        n = min(1_000 / 64 * 2 ** k, eq / (1 + C))
        want.append(n)
        eq = bet(eq, n, 0.95)
    assert 1_000 / 64 * 64 > want[-1]                   # the seventh rung is capped at 1x of the equity
    n = eq / 64                                         # after the seventh loss: back to the base, new series
    want.append(n)
    eq = bet(eq, n, 1.05)
    n = eq / 64                                         # after a win: back to the base
    want.append(n)
    eq = bet(eq, n, 1.0)
    got = [log[t]["dl"][0] * prices[t] for t in range(0, 17, 2)]
    np.testing.assert_allclose(got, want, rtol=1e-12)
    assert out["final"][0] == pytest.approx(eq, rel=1e-12)
    assert out["round_trips"][0] == 9 and out["resizes"][0] == 0


def test_average_down_reaches_the_fourth_purchase_and_exits_above_the_average():
    p0 = 100.0
    buys = [p0, p0 * (1 - 0.05)]
    buys += [buys[-1] * (1 - 0.05)]
    buys += [buys[-1] * (1 - 0.05)]
    fifth = buys[-1] * (1 - 0.05)                       # 5 % lower again, but four purchases is the most
    harmonic = 4 / sum(1 / b for b in buys)             # average price paid per coin
    arithmetic = sum(buys) / 4
    exit_price = 97.2
    assert harmonic * 1.05 < exit_price < arithmetic * 1.05
    prices = buys + [fifth, exit_price, 90.0]
    out, log = run(M.AverageDown, prices, units=4)
    u = 1_000 / (1 + C) / 4
    for t in range(4):
        assert log[t]["dl"][0] == pytest.approx(u / buys[t], rel=1e-12)
    assert log[4]["dl"][0] == 0
    qty = sum(u / b for b in buys)
    assert log[5]["dl"][0] == pytest.approx(-qty, rel=1e-12)
    assert out["final"][0] == pytest.approx(1_000 - 4 * u * (1 + C) + qty * exit_price * (1 - C), rel=1e-12)
    assert out["round_trips"][0] == 1 and out["resizes"][0] == 3


def test_average_down_twin_buys_everything_at_once():
    prices = [100, 95, 90, 100, 105, 105, 105]
    out, log = run(M.AverageDown, prices, units=1)
    n = 1_000 / (1 + C)
    assert log[0]["dl"][0] == pytest.approx(n / 100, rel=1e-12)
    assert all(log[t]["dl"][0] == 0 for t in (1, 2, 3))
    assert log[4]["dl"][0] == pytest.approx(-n / 100, rel=1e-12)
    eq = n / 100 * 105 * (1 - C)                         # sold at 105 = 100 x 1.05 ...
    assert out["final"][0] == pytest.approx(eq / (1 + C) * (1 - C), rel=1e-12)   # ... then a new purchase at 105


def _rescue_path():
    p = [100.0]
    p.append(p[0] * (1 - 0.05))         # 1 freeze: an equal short
    p.append(p[1] * (1 - 0.05))         # 2 frozen and 5 % lower: close the short, exit now halfway
    p.append((p[0] + p[2]) / 2)         # 3 halfway reached: sell the long
    p.append(p[3])                      # 4 flat: a new long
    p.append(p[4] * (1 - 0.05))         # 5 freeze
    p.append(p[4])                      # 6 back at the entry: close both
    p.append(100.0)                     # 7 a new long
    p.append(p[7] * (1 + 0.05))         # 8 up 5 %: take the profit
    p += [p[8]] * 4                     # 9 a new long, held to the end (12)
    return p


def _rescue_by_hand(p, hedge):
    cash = 1_000.0
    q0 = 500 / 100
    cash -= q0 * p[0] * (1 + C)
    cash += q0 * p[1] * (1 - C)                          # hedge: open the short; twin: sell the long
    cash -= q0 * p[2] * (1 + C)                          # hedge: close the short; twin: buy back
    cash += q0 * p[3] * (1 - C)                          # sell the long halfway
    q4 = 0.5 * cash / p[4]
    cash -= q4 * p[4] * (1 + C)
    cash += q4 * p[5] * (1 - C)                          # hedge: freeze; twin: sell
    if hedge:                                            # back at the entry: the hedge closes both legs,
        cash += q4 * p[6] * (1 - C) - q4 * p[6] * (1 + C)   # the twin is already out
    q7 = 0.5 * cash / p[7]
    cash += -q7 * p[7] * (1 + C) + q7 * p[8] * (1 - C)
    q9 = 0.5 * cash / p[9]
    cash += -q9 * p[9] * (1 + C) + q9 * p[12] * (1 - C)
    return cash


def test_rescue_four_exits_by_hand():
    p = _rescue_path()
    out, log = run(M.Rescue, p, hedge=True)
    assert out["final"][0] == pytest.approx(_rescue_by_hand(p, True), rel=1e-12)
    cash = 1_000.0
    q0 = 500 / 100                                       # half the account
    cash -= q0 * p[0] * (1 + C)
    cash += q0 * p[1] * (1 - C)                          # open the short
    cash -= q0 * p[2] * (1 + C)                          # close the short
    cash += q0 * p[3] * (1 - C)                          # sell the long halfway
    eq4 = cash
    q4 = 0.5 * eq4 / p[4]
    cash -= q4 * p[4] * (1 + C)
    cash += q4 * p[5] * (1 - C)                          # freeze
    cash += q4 * p[6] * (1 - C) - q4 * p[6] * (1 + C)    # back at the entry: sell the long, buy back the short
    eq7 = cash
    q7 = 0.5 * eq7 / p[7]
    cash += -q7 * p[7] * (1 + C) + q7 * p[8] * (1 - C)
    eq9 = cash
    q9 = 0.5 * eq9 / p[9]
    cash += -q9 * p[9] * (1 + C) + q9 * p[12] * (1 - C)
    assert out["final"][0] == pytest.approx(cash, rel=1e-12)
    assert log[1]["ds"][0] == pytest.approx(q0) and log[2]["ds"][0] == pytest.approx(-q0)
    assert log[2]["dl"][0] == 0 and log[3]["dl"][0] == pytest.approx(-q0)
    assert log[6]["dl"][0] == pytest.approx(-q4, rel=1e-12) and log[6]["ds"][0] == pytest.approx(-q4, rel=1e-12)
    assert log[8]["dl"][0] == pytest.approx(-q7, rel=1e-12)
    assert out["round_trips"][0] == 4 and out["resizes"][0] == 3

    twin, tlog = run(M.Rescue, p, hedge=False)
    assert twin["final"][0] == pytest.approx(_rescue_by_hand(p, False), rel=1e-12)
    out0, _ = run(M.Rescue, p, scale=0.0, hedge=True)
    twin0, _ = run(M.Rescue, p, scale=0.0, hedge=False)
    np.testing.assert_allclose(out0["path"], twin0["path"], rtol=1e-12)    # equal before costs (MK7)
    assert all((r["ds"] == 0).all() for r in tlog)
    assert tlog[1]["dl"][0] == pytest.approx(-q0) and tlog[2]["dl"][0] == pytest.approx(q0)
    assert twin["round_trips"][0] == 5 and twin["resizes"][0] == 0


def test_stop_three_percent_below_the_entry():
    prices = [100, 98, 100 * (1 - 0.03), 97, 97, 97, 97]
    out, log = run(M.Exits, prices, coins_for(7, [0]), trail=0.15)
    q = 1_000 / (1 + C) / 100
    assert log[2]["dl"][0] == pytest.approx(-q, rel=1e-12)
    assert out["final"][0] == pytest.approx(q * prices[2] * (1 - C), rel=1e-12)


def test_trailing_stop_fifteen_percent_below_the_highest_price():
    prices = [100, 130, 120, 110, 110, 110, 110]          # 110 <= 130 x 0.85 = 110.5, far above 97
    out, log = run(M.Exits, prices, coins_for(7, [0]), trail=0.15)
    q = 1_000 / (1 + C) / 100
    assert log[2]["dl"][0] == 0 and log[3]["dl"][0] == pytest.approx(-q, rel=1e-12)
    assert out["final"][0] == pytest.approx(q * 110 * (1 - C), rel=1e-12)
    twin, tlog = run(M.Exits, prices, coins_for(7, [0]), trail=None)      # out 5 % up or down
    assert tlog[1]["dl"][0] == pytest.approx(-q, rel=1e-12)
    assert twin["final"][0] == pytest.approx(q * 130 * (1 - C), rel=1e-12)


def test_random_entries_only_when_flat():
    prices = [100] * 7
    out, log = run(M.Exits, prices, coins_for(7, [0, 1, 2]), trail=0.15)
    assert log[0]["dl"][0] > 0 and log[1]["dl"][0] == 0 and log[2]["dl"][0] == 0
    assert out["round_trips"][0] == 1


def test_press_climbs_to_the_cap_and_goes_back_after_a_loss():
    p = [100.0]
    for _ in range(4):                                   # four wins: enter, then 5 % higher
        p += [p[-1] * (1 + 0.05), None]
        p[-1] = p[-2]                                    # the next bet enters at the same price
    p.append(p[-1] * (1 - 0.05))                         # 9: a loss of the fifth bet (entered at 8)
    p += [p[-1]] * 3                                     # 10: a new bet at the base, closed at 12
    assert len(p) == 13
    out, log = run(M.Bets, p, mode="press", base=1 / 8, rungs=4)
    eq, want = 1_000.0, []
    for stake, ratio in [(1 / 8, 1.05), (1 / 4, 1.05), (1 / 2, 1.05), (1, 1.05), (1, 0.95), (1 / 8, 1.0)]:
        n = min(stake * eq, eq / (1 + C))
        want.append(n)
        eq = bet(eq, n, ratio)
    got = [log[t]["dl"][0] * p[t] for t in range(0, 11, 2)]
    np.testing.assert_allclose(got, want, rtol=1e-12)
    assert out["final"][0] == pytest.approx(eq, rel=1e-12)


def test_long_short_resets_every_thirty_days_and_counts_one_round_trip():
    price, coins, _ = toy_market("fair", n=3, steps=360)
    rec, log = recording(M.LongShort)
    out = M.simulate(rec, price, coins, cost_scale=1.0, h=0.5)
    moved = [r["t"] for r in log if (r["dl"] != 0).any() or (r["ds"] != 0).any()]
    assert moved == [0, 180]
    t0 = log[0]
    np.testing.assert_allclose(t0["ds"], 0.5 * t0["dl"], rtol=1e-15)
    np.testing.assert_allclose(t0["dl"] * t0["p"], 1_000 / (1 + C * 1.5), rtol=1e-12)
    assert (out["round_trips"] == 1).all() and (out["resizes"] == 1).all()


def test_hold_less_holds_one_minus_h():
    price, coins, _ = toy_market("fair", n=2, steps=360)
    rec, log = recording(M.HoldLess)
    M.simulate(rec, price, coins, cost_scale=1.0, h=0.25)
    np.testing.assert_allclose(log[0]["dl"] * log[0]["p"], 750.0, rtol=1e-12)
    out = M.simulate(M.HoldLess, price, coins, cost_scale=1.0, h=1.0)
    assert (out["final"] == 1_000).all() and (out["round_trips"] == 0).all() and (out["sharpe"] == 0).all()


# --- account: liquidation, bust, costs, Sharpe ------------------------------------------------------------

def test_liquidation_at_half_a_percent_of_the_notional():
    out, _ = run(M.Bets, [100, 90.4, 90.4, 95, 100, 100, 100], mode="fixed", base=10.0, cap=10.0)
    assert out["liquidated"][0] and out["final"][0] == 0 and out["bust"][0]
    assert (out["path"][0, 1:] == 0).all()
    n = 10 * 1_000 / (1 + 10 * C)
    cash = 1_000 - n * (1 + C)
    q = n / 100
    assert cash + q * 90.4 <= M.MMR * q * 90.4                  # the rule of MK6 at 90.4
    assert cash + q * 91.0 > M.MMR * q * 91.0                   # and not at 91

    out, _ = run(M.Bets, [100, 91, 91, 91, 91, 91, 91], mode="fixed", base=10.0, cap=10.0)
    assert not out["liquidated"][0]
    eq = cash + q * 91 * (1 - C)                                # a 5 % loss closes the bet at 91
    n2 = min(10 * eq, 10 * eq / (1 + 10 * C))
    assert out["final"][0] == pytest.approx(eq - 2 * C * n2, rel=1e-12)


def test_only_the_leveraged_account_can_be_liquidated():
    assert M.ACCOUNTS["martingale_10x"][0](1, C, **M.ACCOUNTS["martingale_10x"][1]).leveraged
    for name, (cls, kw) in M.ACCOUNTS.items():
        if name != "martingale_10x":
            assert not cls(1, C, **kw).leveraged, name


def test_bust_is_ten_percent_of_the_start_at_any_step_and_kill_is_a_thirty_percent_fall():
    out, _ = run(M.BuyHold, [100, 50, 9.5, 50, 100, 100, 100])
    assert out["bust"][0] and out["kill"][0] and out["final"][0] > 900
    out, _ = run(M.BuyHold, [100, 50, 10.5, 50, 100, 100, 100])
    assert not out["bust"][0]
    out, _ = run(M.BuyHold, [100, 80, 71, 100, 100, 100, 100])
    n = 1_000 / (1 + C)                                  # everything bought at 100; at 71 the equity is n x 0.71
    assert not out["kill"][0] and out["max_dd"][0] == pytest.approx(1 - n * 0.71 / 1_000, rel=1e-12)


def test_annual_cost_by_hand():
    out, _ = run(M.BuyHold, [100] * 13)
    n = 1_000 / (1 + C)
    first = C * n / 1_000
    second = C * n / (1_000 - C * n)
    assert out["annual_cost"][0] == pytest.approx((first + second) / (2 / 365), rel=1e-12)
    assert out["final"][0] == pytest.approx(1_000 - 2 * C * n, rel=1e-12)


def test_costs_count_the_short_leg():
    out, _ = run(M.LongShort, [100] * 13, h=1.0)        # long 1 plus short 1 at a constant price
    q = 1_000 / (1 + 2 * C) / 100
    fee = C * 2 * q * 100                                # both legs, at the open and at the close
    assert out["final"][0] == pytest.approx(1_000 - 2 * fee, rel=1e-12)
    assert out["annual_cost"][0] == pytest.approx((fee / 1_000 + fee / (1_000 - fee)) / (2 / 365), rel=1e-12)


def test_sharpe_by_hand():
    prices = [100] * 19
    prices[6], prices[12], prices[18] = 110.0, 99.0, 108.9
    out, _ = run(M.BuyHold, prices, scale=0.0)
    r = [0.1, -0.1, 0.1]
    assert out["mean_daily"][0] == pytest.approx(statistics.mean(r), rel=1e-12)
    assert out["sharpe"][0] == pytest.approx(statistics.mean(r) / statistics.stdev(r) * math.sqrt(365), rel=1e-9)


def test_sharpe_is_zero_without_variance_and_days_out_count():
    out, _ = run(M.Exits, [100] * 13, coins_for(13), trail=0.15)       # never enters
    assert out["sharpe"][0] == 0 and out["mean_daily"][0] == 0
    prices = [100] * 13
    prices[6], prices[12] = 110.0, 110.0
    out, _ = run(M.BuyHold, prices, scale=0.0)
    assert out["mean_daily"][0] == pytest.approx(0.05)                   # +10 % then 0 %: the flat day counts


def test_steps_must_fill_whole_days():
    with pytest.raises(ValueError):
        M.simulate(M.BuyHold, one([100] * 6), coins_for(6))


def test_non_finite_metrics_stop_the_run():
    with pytest.raises(FloatingPointError):
        M.simulate(M.BuyHold, one([100, np.nan, 100, 100, 100, 100, 100]), coins_for(7))


# --- against the engine ---------------------------------------------------------------------------------

def _engine_final(p, held_after, scale):
    """Final balance of ``backtest.run_positions`` on 4h bars whose opens are ``p``. The position held after
    step t of the simulator is the engine's signal at the close of the bar before (it trades at the next open)."""
    last = len(p) - 1
    start = pd.Timestamp("2021-01-01", tz="UTC")
    idx = pd.date_range(start - pd.Timedelta(hours=4), periods=last + 2, freq="4h")
    o = np.r_[p[0], p]
    c = np.r_[p, p[-1]]
    bars = pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c}, index=idx)
    sig = np.r_[held_after[:last], 0.0, 0.0]
    res = backtest.run_positions(bars, {"spot": pd.Series(sig, index=idx)}, start, idx[-1],
                                 cost_scale=scale, bar_size="4h")
    return float(res.bars["equity_usdt"].iloc[-1])


ENGINE_DIFFS = {}


@pytest.mark.parametrize("account", ["buy_hold", "stop_run"])
@pytest.mark.parametrize("scale", [1.0, 2.0])
def test_zero_or_one_accounts_match_the_engine(account, scale):
    price, coins, _ = toy_market("streaks", n=4, steps=6 * 60)
    cls, kw = M.ACCOUNTS[account]
    rec, log = recording(cls)
    out = M.simulate(rec, price, coins, cost_scale=scale, **kw)
    dl = np.array([r["dl"] for r in log]).T                       # orders of steps 0 .. last-1
    held = (np.cumsum(dl, axis=1) > 0).astype(float)
    assert set(np.unique(held)) <= {0.0, 1.0}
    if account == "stop_run":
        assert (out["round_trips"] >= 2).all()                    # the toy really trades
    diffs = []
    for i in range(price.shape[0]):
        eng = _engine_final(price[i], held[i], scale)
        diffs.append(abs(out["final"][i] / eng - 1))
    ENGINE_DIFFS[(account, scale)] = max(diffs)
    print(f"max relative difference against the engine, {account} x{scale:g}: {max(diffs):.3e}")
    assert max(diffs) <= 1e-3


# --- identities and an independent ledger ------------------------------------------------------------------

@pytest.mark.parametrize("kind", M.MARKETS)
def test_mk12a_identities_before_costs(kind):
    price, coins, _ = toy_market(kind, n=6, steps=6 * 90)
    pairs = [(f"long_short_{h:.2f}", f"long_short_{h:.2f}_twin") for h in M.H] + [("rescue", "rescue_twin")]
    for a, b in pairs:
        pa = M.simulate(M.ACCOUNTS[a][0], price, coins, cost_scale=0.0, record=True, **M.ACCOUNTS[a][1])["path"]
        pb = M.simulate(M.ACCOUNTS[b][0], price, coins, cost_scale=0.0, record=True, **M.ACCOUNTS[b][1])["path"]
        assert np.max(np.abs(pa - pb) / np.abs(pb)) <= 1e-9, a


def _ledger(log, price, c, leveraged):
    """Replay the orders with plain Python floats, one market at a time."""
    n, last = price.shape[0], price.shape[1] - 1
    res = []
    for i in range(n):
        cash, ql, qs, dead = 1_000.0, 0.0, 0.0, False
        path, trips, resizes, cost_rel = [], 0, 0, 0.0
        for t in range(last + 1):
            p = float(price[i, t])
            eq = cash + (ql - qs) * p
            if leveraged and not dead and ql + qs > 0 and eq <= 0.005 * (ql + qs) * p:
                dead, cash, ql, qs, eq = True, 0.0, 0.0, 0.0, 0.0
            if t == last:
                dl, ds = -ql, -qs
            elif dead:
                dl, ds = 0.0, 0.0
            else:
                dl, ds = float(log[t]["dl"][i]), float(log[t]["ds"][i])
            if dl != 0 or ds != 0:
                fee = c * (abs(dl) + abs(ds)) * p
                was = ql != 0 or qs != 0
                cash = cash - dl * p + ds * p - fee
                ql, qs = ql + dl, qs + ds
                now = ql != 0 or qs != 0
                trips += (not was) and now
                resizes += was and now
                if eq > 0:
                    cost_rel += fee / eq
                eq = cash + (ql - qs) * p
            path.append(eq)
        days = [1_000.0] + [path[d * 6] for d in range(1, last // 6 + 1)]     # the first day starts at 1,000
        r = [days[d] / days[d - 1] - 1 if days[d - 1] > 0 else 0.0 for d in range(1, len(days))]
        sd = statistics.stdev(r)
        res.append({"path": path, "final": path[-1], "trips": trips, "resizes": resizes,
                    "annual_cost": cost_rel / (len(r) / 365), "bust": min(path) <= 100.0,
                    "sharpe": statistics.mean(r) / sd * math.sqrt(365) if sd > 1e-12 else 0.0})
    return res


@pytest.mark.parametrize("kind", M.MARKETS)
@pytest.mark.parametrize("scale", M.COST_SCALES)
def test_independent_ledger_every_account(kind, scale):
    price, coins, _ = toy_market(kind, n=3, steps=6 * 60)
    accounts = dict(M.ACCOUNTS, leveraged_toy=(M.Bets, {"mode": "fixed", "base": 10.0, "cap": 10.0}))
    worst = 0.0
    for name, (cls, kw) in accounts.items():
        rec, log = recording(cls)
        out = M.simulate(rec, price, coins, cost_scale=scale, record=True, **kw)
        led = _ledger(log, price, C * scale, rec(1, 0.0, **kw).leveraged)
        for i, L in enumerate(led):
            d = np.abs(out["path"][i] - np.array(L["path"])) / np.maximum(np.abs(np.array(L["path"])), 1.0)
            worst = max(worst, float(d.max()))
            assert d.max() <= 1e-9, name
            assert out["round_trips"][i] == L["trips"] and out["resizes"][i] == L["resizes"], name
            assert out["bust"][i] == L["bust"], name
            assert out["annual_cost"][i] == pytest.approx(L["annual_cost"], rel=1e-9, abs=1e-12), name
            assert out["sharpe"][i] == pytest.approx(L["sharpe"], rel=1e-7, abs=1e-9), name
    print(f"max relative difference against the ledger, {kind} x{scale:g}: {worst:.3e}")


# --- no look-ahead --------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", list(M.ACCOUNTS))
def test_prices_after_t_do_not_change_any_order_up_to_t(name):
    price, coins, _ = toy_market("rebound", n=4, steps=6 * 40)
    cls, kw = M.ACCOUNTS[name]
    rng = np.random.default_rng(TOY)
    for t in (60, 150):
        changed = price.copy()
        changed[:, t + 1:] *= np.exp(rng.normal(0, 0.05, changed[:, t + 1:].shape)).cumprod(axis=1)
        logs = []
        for p in (price, changed):
            rec, log = recording(cls)
            M.simulate(rec, p, coins, cost_scale=1.0, **kw)
            logs.append(log)
        for a, b in zip(logs[0][:t + 1], logs[1][:t + 1]):
            np.testing.assert_array_equal(a["dl"], b["dl"])
            np.testing.assert_array_equal(a["ds"], b["ds"])
        assert any((a["dl"] != b["dl"]).any() for a, b in zip(logs[0][t + 1:], logs[1][t + 1:])) or name in (
            "buy_hold", "long_short_1.00_twin")


# --- markets ------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def big_markets():
    return {k: M.draw_prices(k, range(300), root=TOY)[0] for k in M.MARKETS}


@pytest.mark.parametrize("kind", M.MARKETS)
def test_annual_volatility(big_markets, kind):
    r = np.diff(np.log(big_markets[kind][:40]), axis=1)
    assert r.std() * math.sqrt(365 * 6) == pytest.approx(0.61, rel=0.02)


def _expected_variance_ratio(kind, h):
    s2 = M.STEP_VOL ** 2
    rho = M.RHO
    if kind == "fair":
        return 1.0
    if kind == "rebound":
        sd2 = s2 * M.MEMORY / (2 * (1 - rho))
        return ((1 - M.MEMORY) * s2 * h + 2 * sd2 * (1 - rho ** h)) / (s2 * h)
    m2 = s2 * M.MEMORY * (1 - rho) / (2 * rho)
    k = np.arange(1, h)
    return ((s2 - m2) * h + m2 * (h + 2 * np.sum((h - k) * rho ** k))) / (s2 * h)


@pytest.mark.parametrize("kind", M.MARKETS)
def test_long_run_variance(big_markets, kind):
    """MK3/MK4: long-run variance half (rebound) and one and a half times (streaks) the fair one."""
    h = 1_080                                            # 180 days
    lr = np.diff(np.log(big_markets[kind]), axis=1)
    one_step = lr.var()
    sums = lr[:, : (lr.shape[1] // h) * h].reshape(lr.shape[0], -1, h).sum(axis=2)
    ratio = sums.var() / (h * one_step)
    assert ratio == pytest.approx(_expected_variance_ratio(kind, h), rel=0.10)
    far = {"fair": 1.0, "rebound": 1 - M.MEMORY, "streaks": 1 + M.MEMORY}[kind]
    assert _expected_variance_ratio(kind, 10 ** 6) == pytest.approx(far, rel=1e-3)


def test_streaks_last_29_days_on_average():
    assert 1 / ((1 - M.RHO) / 2) / 6 == pytest.approx(29.0, abs=0.05)


def test_rebound_half_life_is_ten_days():
    assert M.RHO ** (10 * 6) == pytest.approx(0.5)


def test_markets_are_reproducible_and_use_their_own_streams():
    a = M.draw_market("fair", 3, root=TOY, n_steps=60)
    b = M.draw_market("fair", 3, root=TOY, n_steps=60)
    np.testing.assert_array_equal(a[0], b[0])
    np.testing.assert_array_equal(a[1], b[1])
    ss = np.random.SeedSequence(TOY, spawn_key=(0, 3)).spawn(3)
    noise = np.random.default_rng(ss[0]).standard_t(5, 60) / math.sqrt(5 / 3)
    np.testing.assert_allclose(a[0], 100 * np.cumprod(np.r_[1, 1 + M.STEP_VOL * noise]), rtol=1e-13)
    np.testing.assert_array_equal(a[1], np.random.default_rng(ss[2]).random(61))
    assert not np.array_equal(M.draw_market("fair", 4, root=TOY, n_steps=60)[0], a[0])
    assert not np.array_equal(M.draw_market("rebound", 3, root=TOY, n_steps=60)[0], a[0])
    assert not np.array_equal(M.draw_market("fair", 3, root=TOY + 1, n_steps=60)[0], a[0])
    assert M.draw_market("fair", 0, n_steps=6)[0].shape == (7,)
    assert M.draw_market("fair", 0, root=TOY)[0].shape == (M.N_STEPS + 1,)
    with pytest.raises(ValueError):
        M.draw_market("other", 0, n_steps=6)


def test_a_market_does_not_change_with_the_block():
    big = M.run_block("rebound", [0, 1, 2, 3], root=TOY, n_steps=36)
    small = M.run_block("rebound", [2], root=TOY, n_steps=36)
    for key, m in small.items():
        if key == "floored":
            assert big[key][2] == m[0]
            continue
        for metric, v in m.items():
            np.testing.assert_array_equal(big[key][metric][2:3], v, err_msg=f"{key} {metric}")
    assert set(k for k in big if k != "floored") == {(a, s) for a in M.ACCOUNTS for s in M.COST_SCALES}


def test_loss_floor_is_counted(monkeypatch):
    monkeypatch.setattr(M, "STEP_VOL", 0.5)
    p, _, floored = M.draw_market("fair", 0, root=TOY, n_steps=600)
    assert np.isfinite(p).all() and (p > 0).all()
    assert floored > 0
    assert np.min(p[1:] / p[:-1]) == pytest.approx(1 + M.LOSS_FLOOR)


# --- summary and filter ---------------------------------------------------------------------------------

def _metrics(n, rng, **over):
    m = {"final": rng.uniform(500, 1500, n), "sharpe": rng.normal(0, 1, n), "mean_daily": rng.normal(0, 1e-3, n),
         "max_dd": rng.uniform(0, 1, n), "bust": rng.random(n) < 0.1, "kill": rng.random(n) < 0.3,
         "liquidated": np.zeros(n, bool), "round_trips": rng.integers(0, 60, n), "resizes": rng.integers(0, 9, n),
         "annual_cost": rng.uniform(0, 0.2, n), "gross_exposure": rng.uniform(0, 1, n)}
    m.update(over)
    return m


def test_summarize_by_hand():
    rng = np.random.default_rng(TOY)
    myth = _metrics(5, rng, final=np.array([900.0, 1000.0, 1000.0001, 1200.0, 2000.0]),
                    sharpe=np.array([1.0, 2.0, 3.0, 4.0, 5.0]), round_trips=np.array([10, 20, 30, 40, 1]))
    twin = _metrics(5, rng, sharpe=np.array([0.9, 2.1, 2.8, 4.2, 4.6]))
    s = M.summarize({"fair": {("grid", 1.0): myth, ("grid_twin", 1.0): twin, "floored": np.zeros(5)}})
    row = s["fair|grid|x1"]
    assert row["share_gain"] == 0.6 and row["round_trips_median"] == 20
    assert row["final_q"][2] == 1000.0001 and row["final_mean"] == pytest.approx(1220.00002)
    assert row["sharpe"]["mean"] == 3 and row["sharpe"]["se"] == pytest.approx(math.sqrt(2.5 / 5))
    d = np.array([0.1, -0.1, 0.2, -0.2, 0.4])
    assert row["sharpe_minus_twin"]["mean"] == pytest.approx(d.mean())
    assert row["sharpe_minus_twin"]["se"] == pytest.approx(d.std(ddof=1) / math.sqrt(5))     # paired
    assert row["sharpe_minus_twin"]["low"] == pytest.approx(d.mean() - 1.959964 * d.std(ddof=1) / math.sqrt(5))
    assert "sharpe_minus_twin" not in s["fair|grid_twin|x1"]


def test_twin_interval_is_paired():
    """Myth and twin move together market by market: the paired interval is narrow, the unpaired one is not."""
    rng = np.random.default_rng(TOY)
    base = rng.normal(0, 1, 400)
    myth = _metrics(400, rng, sharpe=base + 0.05)
    twin = _metrics(400, rng, sharpe=base)
    row = M.summarize({"fair": {("grid", 1.0): myth, ("grid_twin", 1.0): twin}})["fair|grid|x1"]
    assert row["sharpe_minus_twin"]["se"] < 1e-12 and row["sharpe_minus_twin"]["low"] > 0


def _passing_summary(myth="grid", friend="rebound"):
    good = {"bust": 0.05, "annual_cost": {"mean": 0.10}, "sharpe": {"low": 0.2}, "round_trips_median": 40.0,
            "sharpe_minus_twin": {"low": 0.1}}
    s = {}
    for k in M.MARKETS:
        for x in (0, 1, 2):
            s[f"{k}|{myth}|x{x}"] = {**good, "annual_cost": dict(good["annual_cost"]),
                                     "sharpe": dict(good["sharpe"]),
                                     "sharpe_minus_twin": dict(good["sharpe_minus_twin"])}
            s[f"{k}|buy_hold|x{x}"] = {"bust": 0.05}
    return s


MYTH_OK = {"grid": ("rebound", True, True, True)}


def test_filter_all_points_pass():
    f = M.apply_filter(_passing_summary(), MYTH_OK)
    assert f["grid"]["goes_up"] and all(f["grid"]["points"].values()) and len(f["grid"]["points"]) == 8


@pytest.mark.parametrize("point", ["1", "2", "3a", "3b", "3c", "4", "5", "6"])
def test_each_point_fails_alone_and_stops_the_myth(point):
    s = _passing_summary()
    myths = dict(MYTH_OK)
    if point in ("1", "2", "5"):
        t = list(myths["grid"])
        t[{"1": 1, "2": 2, "5": 3}[point]] = False
        myths["grid"] = tuple(t)
    elif point == "3a":
        s["streaks|grid|x2"]["bust"] = 0.0601                    # only one market, only at x2
    elif point == "3b":
        s["fair|grid|x2"]["annual_cost"]["mean"] = 0.2501
    elif point == "3c":
        s["rebound|grid|x2"]["sharpe"]["low"] = -0.001
    elif point == "4":
        s["fair|grid|x1"]["round_trips_median"] = 29.5
    elif point == "6":
        s["rebound|grid|x1"]["sharpe_minus_twin"]["low"] = -0.001
    f = M.apply_filter(s, myths)["grid"]
    failed = [k for k, v in f["points"].items() if not v]
    assert len(failed) == 1 and failed[0].startswith(point + " ")
    assert not f["goes_up"]


def test_points_are_judged_at_the_cost_and_market_of_the_decisions():
    s = _passing_summary()
    s["fair|grid|x1"]["bust"] = 0.9                    # 3a is judged at x2 only
    s["fair|grid|x1"]["annual_cost"]["mean"] = 0.9     # 3b at x2 only
    s["fair|grid|x2"]["sharpe"]["low"] = -1            # 3c in the friendly market only
    s["rebound|grid|x1"]["sharpe"]["low"] = -1         # 3c at x2 only
    s["fair|grid|x2"]["round_trips_median"] = 0        # 4 at x1
    s["fair|grid|x1"]["sharpe_minus_twin"]["low"] = -1  # 6 in the friendly market only
    s["rebound|grid|x2"]["sharpe_minus_twin"]["low"] = -1  # 6 at x1 only
    assert M.apply_filter(s, MYTH_OK)["grid"]["goes_up"]


def test_exact_edges_count_as_the_decisions_say_3a():
    """3a: share of blown accounts <= buy and hold + 1 percentage point, with 2,000 markets (shares are k/2000).
    Every possible pair at the exact edge passes, and one market more fails."""
    point = "3a bust <= buy and hold + 1 pp"
    wrong = []
    for bh_count in range(0, 1981):
        s = _passing_summary()
        for k in M.MARKETS:
            s[f"{k}|buy_hold|x2"]["bust"] = bh_count / 2000
            s[f"{k}|grid|x2"]["bust"] = (bh_count + 20) / 2000      # exactly 1 pp more: passes
        at_edge = M.apply_filter(s, MYTH_OK)["grid"]["points"][point]
        s["fair|grid|x2"]["bust"] = (bh_count + 21) / 2000          # one market more: fails
        above = M.apply_filter(s, MYTH_OK)["grid"]["points"][point]
        if not at_edge or above:
            wrong.append(bh_count)
    assert wrong == []


def test_exact_edges_count_as_the_decisions_say_other_points():
    s = _passing_summary()
    for k in M.MARKETS:
        s[f"{k}|grid|x2"]["annual_cost"]["mean"] = 0.25          # <= 25 %: passes
        s[f"{k}|grid|x1"]["round_trips_median"] = 30.0           # >= 30: passes
    assert M.apply_filter(s, MYTH_OK)["grid"]["goes_up"]
    s["rebound|grid|x2"]["sharpe"]["low"] = 0.0                  # "above 0": 0 fails
    assert not M.apply_filter(s, MYTH_OK)["grid"]["points"]["3c Sharpe x2 > 0 in its friendly market"]
    s = _passing_summary()
    s["rebound|grid|x1"]["sharpe_minus_twin"]["low"] = 0.0
    assert not M.apply_filter(s, MYTH_OK)["grid"]["points"]["6 better than its twin in its friendly market"]


def test_myths_without_an_economic_reason_never_go_up():
    s = {}
    for a in M.MYTHS:
        s.update(_passing_summary(a))
    f = M.apply_filter(s)
    assert {a for a, v in f.items() if v["goes_up"]} == {"grid", "average_down", "stop_run", "press"}


# --- no files -------------------------------------------------------------------------------------------

def test_reads_no_file(monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("a file was read")

    monkeypatch.setattr(builtins, "open", refuse)
    monkeypatch.setattr(io, "open", refuse)
    monkeypatch.setattr(pd, "read_parquet", refuse)
    monkeypatch.setattr(pd, "read_csv", refuse)
    monkeypatch.setattr(np, "load", refuse)
    out = M.run_block("streaks", [0, 1], root=TOY, n_steps=12)
    s = M.summarize({"streaks": out})
    assert "streaks|grid|x1" in s
