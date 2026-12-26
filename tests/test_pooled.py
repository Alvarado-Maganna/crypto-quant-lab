"""Tests of src/pooled.py (Phase 6, plan B). Synthetic prices and funding only: no file in data/ is read.

Values marked HAND come from section 3 of ``experiments/pooling-decisions-f6.md`` (computed there in two ways,
outside the repo) or are worked out in the comment next to them.
"""

import numpy as np
import pandas as pd
import pytest

from src import backtest, costs, f81_ridge, phase6_preflight, pooled, report, search, verdict as vd
from src.features import daily_funding_signal, join_non_candle
from src.long_flat import shuffle_spells, sma_signal
from src.phase5_signals import f43_signal, f62_signal
from src.search import Variant

SEEDS = [41, 42]
FOLDS = [("2019-01-01", "2020-01-01"), ("2020-01-01", "2021-01-01"), ("2021-01-01", "2022-01-01")]
TRAIN_START = "2017-09-01"
OHLC = ["open", "high", "low", "close"]


def ts(s):
    return pd.Timestamp(s, tz="UTC")


def days(start, n):
    return pd.date_range(start, periods=n, freq="D", tz="UTC")


def gbm_bars(seed, n=1676, sigma=0.03, start="2017-06-01", drift=0.0005):
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(drift, sigma, n)))
    open_ = np.r_[100.0, close[:-1]]
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close) * 1.01,
                         "low": np.minimum(open_, close) * 0.99, "close": close}, index=days(start, n))


def open_bars(opens, start="2021-01-01"):
    """Bars where only the opens matter (hand-checked accounts)."""
    o = np.asarray(opens, dtype=float)
    return pd.DataFrame({"open": o, "high": o, "low": o, "close": o}, index=days(start, len(o)))


def sma_rule(window):
    return lambda b: sma_signal(b["close"], window=window)


def sma_variants(*windows):
    return [Variant(f"SMA({w})", rule=sma_rule(w)) for w in windows]


def no_cost(notional):
    return {"fee": 0.0, "spread_impact": 0.0, "stress": 0.0}


def free_account(bars, exposure, start, end):
    """A 500 USDT sleeve without costs whose executed position on day d is ``exposure[d]``."""
    target = pd.Series(np.r_[np.asarray(exposure, dtype=float)[1:], np.nan], index=bars.index)
    return backtest._run_positions(bars, {"spot": target}, start, end, initial=500.0, cost=no_cost)


def signal_from_positions(position, start="2021-01-01"):
    """The signal whose executed position on day i (from ``start``) is ``position[i]``; one day of warm-up before."""
    p = np.asarray(position, dtype=float)
    return pd.Series(np.r_[p, 0.0], index=days(ts(start) - pd.Timedelta(days=1), len(p) + 1), name="signal")


# --- 1. HAND: effective round trips (U17) ---------------------------------------------------------

@pytest.mark.parametrize("btc, eth, gross, effective", [
    ([(1, 11), (20, 31)], [(1, 11), (28, 36), (40, 51)], (2, 3), 3),                # A, mixed
    ([(1, 11), (20, 31)], [(11, 20)], (2, 1), 3),                                   # B, touching ends
    ([(1, 5), (8, 12), (15, 20)], [(3, 18)], (3, 1), 3),                            # C, long ETH over several BTC
    ([(1, 30)], [(2, 4), (6, 9), (30, 33)], (1, 3), 2)])                            # D, long BTC over several ETH
def test_hand_effective_round_trips(btc, eth, gross, effective):
    out = pooled.effective_round_trips({"BTC": btc, "ETH": eth})
    assert (out["gross"]["BTC"], out["gross"]["ETH"]) == gross
    assert out["effective"] == effective
    assert len(btc) + len(eth) - sum(len(v) for v in out["not_counted"].values()) == effective
    assert out["not_counted"]["BTC"] == []
    # the same number from signals (preflight) and BTC stays first whatever the order of the dict
    pair = {}
    for coin, trips in (("ETH", eth), ("BTC", btc)):
        pos = np.zeros(60)
        for a, b in trips:
            pos[a:b] = 1
        pair[coin] = signal_from_positions(pos)
    iv = {c: pooled.signal_intervals(s, "2021-01-01", "2021-03-01") for c, s in pair.items()}
    assert [((a - ts("2021-01-01")).days, (b - ts("2021-01-01")).days) for a, b in iv["ETH"]] == eth
    assert pooled.effective_round_trips(iv)["effective"] == effective
    assert pooled.effective_round_trips(iv)["gross"] == dict(zip(("BTC", "ETH"), gross))


def test_case_d_lists_the_eth_trips_that_count_zero():
    out = pooled.effective_round_trips({"ETH": [(2, 4), (6, 9), (30, 33)], "BTC": [(1, 30)]})
    assert out["not_counted"]["ETH"] == [(2, 4), (6, 9)]


def test_intervals_and_coins_are_validated():
    with pytest.raises(ValueError, match="in order and not overlap"):
        pooled.effective_round_trips({"BTC": [(1, 5), (4, 9)], "ETH": []})
    with pytest.raises(ValueError, match="non-empty"):
        pooled.effective_round_trips({"BTC": [(5, 5)], "ETH": []})
    for bad in ({"BTC": []}, {"BTC": [], "SOL": []}, {"BTC": [], "ETH": [], "SOL": []}, [[], []]):
        with pytest.raises(ValueError, match="exactly the coins"):
            pooled.effective_round_trips(bad)


# --- 2. HAND: the pooled account (U16) and a missing candle (U18) ---------------------------------

def test_hand_pooled_account_is_a_sum_not_an_average():
    # HAND: BTC sleeve 500, 550, 550, 605; ETH sleeve 500, 400, 440, 440
    btc, eth = open_bars([100, 100, 110, 110, 121]), open_bars([100, 100, 80, 88, 88])
    out = pooled.pool({"ETH": free_account(eth, [0, 1, 1, 1, 1], "2021-01-02", "2021-01-05"),
                       "BTC": free_account(btc, [0, 1, 1, 1, 1], "2021-01-02", "2021-01-05")})
    np.testing.assert_allclose(out.daily["equity_BTC"], [550, 550, 605], rtol=1e-14)
    np.testing.assert_allclose(out.daily["equity_ETH"], [400, 440, 440], rtol=1e-14)
    np.testing.assert_allclose(out.daily["equity_usdt"], [950, 990, 1045], rtol=1e-14)
    np.testing.assert_allclose(backtest.daily_returns(out), [-0.05, 0.0421052632, 0.0555555556], atol=5e-11)
    assert out.meta["initial"] == 1000 and list(out.trades["coin"]) == ["BTC", "ETH", "BTC", "ETH"]


def test_missing_candle_in_one_coin_repeats_its_last_balance():
    # ETH has no candle on 01-04: at that open its sleeve keeps the 400 of 01-03; the move to 88 is booked on 01-05
    btc = open_bars([100, 100, 110, 110, 121])
    eth = open_bars([100, 100, 80, 999, 88]).drop(ts("2021-01-04"))
    with pytest.warns(UserWarning, match="missing"):
        sleeve = free_account(eth, [0, 1, 1, 1], "2021-01-02", "2021-01-05")
    out = pooled.pool({"BTC": free_account(btc, [0, 1, 1, 1, 1], "2021-01-02", "2021-01-05"), "ETH": sleeve})
    assert list(out.daily.index) == list(days("2021-01-02", 3))
    np.testing.assert_allclose(out.daily["equity_ETH"], [400, 400, 440], rtol=1e-14)
    np.testing.assert_allclose(out.daily["equity_usdt"], [950, 950, 1045], rtol=1e-14)
    assert list(out.daily["executed_ETH"]) == [1, 1, 1]                # the position is held
    assert out.meta["gap_days"] == 0 and out.sleeves["ETH"].meta["gap_days"] == 1


def test_a_coin_that_starts_one_day_late_holds_its_cash():
    btc = open_bars([100, 100, 110, 110, 121])
    eth = open_bars([100, 50, 100, 120, 120]).drop(ts("2021-01-02"))    # first candle of the window: 01-03
    out = pooled.pool({"BTC": free_account(btc, [0, 1, 1, 1, 1], "2021-01-02", "2021-01-05"),
                       "ETH": free_account(eth, [0, 1, 1, 1], "2021-01-02", "2021-01-05")})
    np.testing.assert_allclose(out.daily["equity_ETH"], [500, 600, 600], rtol=1e-14)
    assert list(out.daily["executed_ETH"]) == [0, 1, 1]


def test_pool_refuses_sleeves_at_different_costs():
    b = gbm_bars(1, 60)
    run = [backtest.run(b, report._bh_rule, "2017-06-05", "2017-07-20", initial=500.0, cost_scale=k) for k in (1, 2)]
    with pytest.raises(ValueError, match="same cost_scale"):
        pooled.pool({"BTC": run[0], "ETH": run[1]})


def test_undefined_position_inside_the_window_stops():
    b = gbm_bars(1, 60)
    t = pd.Series(1.0, index=b.index)
    hole = t.copy()
    hole.iloc[30] = np.nan
    with pytest.raises(ValueError, match="NaN position"):
        pooled.run_positions({"BTC": b, "ETH": b}, {"BTC": t, "ETH": hole}, "2017-06-05", b.index[-1])


# --- 3. Two identical coins = one coin with 1,000 USDT --------------------------------------------

SAME_VARIANTS = (10, 20, 40)
KW = dict(train_start=TRAIN_START, seeds=SEEDS, n_trials_after=5, counter_is_floor=True, sharpe_threshold=0.3,
          n_reps=8, now="2026-12-16 12:00:00+00:00")


@pytest.fixture(scope="module")
def same():
    bars = gbm_bars(4)
    one = report.build_search_report(bars, sma_variants(*SAME_VARIANTS), FOLDS, **KW)
    two = pooled.build_pooled_report({"ETH": bars.copy(), "BTC": bars}, sma_variants(*SAME_VARIANTS), FOLDS, **KW)
    return bars, one, two


def numbers(x, path=""):
    """Every number inside dicts, lists, frames and series, with its path."""
    if isinstance(x, dict):
        for k, v in x.items():
            yield from numbers(v, f"{path}/{k}")
    elif isinstance(x, (pd.DataFrame, pd.Series)):
        yield from numbers(x.to_dict(), path)
    elif isinstance(x, np.ndarray):
        yield from numbers(x.tolist(), path)
    elif isinstance(x, (list, tuple)):
        for i, v in enumerate(x):
            yield from numbers(v, f"{path}[{i}]")
    elif isinstance(x, (bool, int, float, np.number, np.bool_)):
        yield path, float(x)


SKIP = ("results", "kill_switch", "table")       # objects and text: compared apart


def test_identical_coins_give_the_one_coin_report_exactly(same):
    _, one, two = same
    n = 0
    for block in ("base", "x2"):
        a = dict(numbers({k: v for k, v in getattr(one, block).items() if k not in SKIP}))
        b = dict(numbers({k: v for k, v in getattr(two, block).items() if k not in SKIP}))
        assert a.keys() == b.keys()
        for path, value in a.items():
            expected = 2 * value if path.endswith("/round_trips") else value     # the table counts both coins (gross)
            np.testing.assert_equal(b[path], expected, err_msg=f"{block}{path}")  # exact: 500 is 1,000 / 2 in binary
            n += 1
    assert n > 300
    for res in ("strategy", "buy & hold", "SMA(20) fixed"):
        pd.testing.assert_series_equal(backtest.daily_returns(two.base["results"][res]),
                                       backtest.daily_returns(one.base["results"][res]), check_exact=True)
    s1, s2 = one.search, two.search
    for mode in ("main", "rolling"):
        assert s2[mode]["run"].chosen == s1[mode]["run"].chosen
        np.testing.assert_array_equal(s2[mode]["run"].in_sample_sharpes, s1[mode]["run"].in_sample_sharpes)
        assert s2[mode]["optimism"] == s1[mode]["optimism"]
        pd.testing.assert_frame_equal(s2[mode]["fold_table"], s1[mode]["fold_table"])
    assert s2["dsr"] == s1["dsr"] and s2["effective_n"] == s1["effective_n"]
    assert two.position_agreement_sma20 == one.position_agreement_sma20
    assert two.window["n_days"] == one.window["n_days"]


def test_identical_coins_count_the_round_trips_of_btc(same):
    _, one, two = same
    assert two.n5 == one.n5                                                  # N5 reads the effective number
    rt, k = two.pooled["round_trips"], one.n5["n_round_trips"]
    assert rt["gross"] == {"BTC": k, "ETH": k} and rt["effective"] == k and len(rt["not_counted"]["ETH"]) == k


def test_identical_coins_same_kill_switch(same):
    _, one, two = same
    a, b = one.base["kill_switch"], two.base["kill_switch"]
    assert a["triggered"] and a["exit_time"] is not None                     # the case exercises the switch
    for key in ("triggered", "trigger_time", "trigger_equity_usdt", "peak_usdt", "peak_time", "exit_time", "exit_reason",
                "exit_caused_by_switch", "final_usdt", "final_usdt_without"):
        assert b[key] == a[key], key
    assert {e["price"] for e in b["exits_by_coin"].values()} == {a["exit_price"]}


def test_identical_coins_same_criteria_verdict_and_label(same):
    bars, one, two = same
    args = dict(sharpe_threshold=0.3, dsr_threshold=0.95, percentile_threshold=95, percentile_source="max of N, main")
    c1, c2 = vd.criteria_from_report(one, **args), vd.criteria_from_report(two, **args)
    assert c1 == c2
    both = {"BTC": bars, "ETH": bars}
    for n_final in (5, 9):                                                   # 9 > 5: DSR and percentile recomputed
        i1 = vd.phase_label_inputs(one, bars, n_final=n_final)
        i2 = pooled.phase_label_inputs(two, both, n_final=n_final)
        assert i1 == i2
        assert i2["sharpe_benchmark"] == two.base["rows"]["buy & hold"]["sharpe"]
    other = pooled.phase_label_inputs(two, both, n_final=5, benchmark="SMA(20) fixed")
    assert other["sharpe_benchmark"] == two.base["rows"]["SMA(20) fixed"]["sharpe"] != i2["sharpe_benchmark"]
    with pytest.raises(ValueError, match="benchmark must be one of"):
        pooled.phase_label_inputs(two, both, n_final=5, benchmark="hold")
    v1 = vd.verdict(c1, n5=one.n5, mixed=one.base["mixed"]["mixed"])
    v2 = vd.verdict(c2, n5=two.n5, mixed=two.base["mixed"]["mixed"])
    assert v1 == v2
    assert vd.phase_label(run_status="run", verdict=v1, **i1) == vd.phase_label(run_status="run", verdict=v2, **i2)


def test_the_one_coin_label_path_refuses_a_pooled_report(same):
    bars, one, two = same
    with pytest.raises(ValueError, match="pooled.phase_label_inputs"):
        vd.phase_label_inputs(two, bars, n_final=9)
    with pytest.raises(ValueError, match="not a pooled report"):
        pooled.phase_label_inputs(one, {"BTC": bars, "ETH": bars}, n_final=9)


def test_order_size_is_the_only_source_of_a_difference(monkeypatch):
    """Above 10,000 USDT the measured impact grows with the order (``costs.SPREAD_IMPACT_ROUND_TRIP_BPS``), so two orders
    of half the size pay a little less than one. Measured here, not hidden in a tolerance."""
    bars = gbm_bars(11, n=900, sigma=0.02, drift=0.006)
    target = sma_rule(5)(bars)
    args = ("2017-07-01", bars.index[-1])

    def final_and_costs(result):
        return float(result.daily["equity_usdt"].iloc[-1]), float(result.daily["cost_usdt"].sum())

    def both():
        one = backtest.run_positions(bars, {"spot": target}, *args)
        two = pooled.run_positions({"BTC": bars, "ETH": bars}, {"BTC": target, "ETH": target}, *args)
        return final_and_costs(one), final_and_costs(two), one
    (f1, c1), (f2, c2), one = both()
    biggest = one.trades["notional_usdt"].max()
    assert biggest > 10_000
    assert f2 > f1                                                           # smaller orders, less impact
    # the gap is bounded by what the rates themselves differ by, side by side, at each order of the one-coin account
    rate = [costs.per_side_cost(float(n), costs.SPOT) - costs.per_side_cost(float(n) / 2, costs.SPOT)
            for n in one.trades["notional_usdt"]]
    assert 0 < np.log(f2 / f1) == pytest.approx(sum(rate), rel=0.02)
    # with a rate that does not depend on the size the two accounts are the same number, bit by bit
    monkeypatch.setitem(costs.SPREAD_IMPACT_ROUND_TRIP_BPS, costs.SPOT, (0.0016,) * 4)
    (f1, c1), (f2, c2), _ = both()
    assert (f1, c1) == (f2, c2)


# --- 4. The choice is that of the pooled account (U1) ---------------------------------------------

CHOICE_SEED = 102          # BTC alone picks SMA(40), ETH alone SMA(5), the sum SMA(20)
CHOICE_FOLD = [("2019-01-01", "2020-01-01")]


def single_choice(bars, variants):
    folds, end = search.check_folds(CHOICE_FOLD)
    return search.run_search(bars, variants, folds, end, train_start=TRAIN_START, check_causal=False)


def test_the_common_variant_is_the_best_of_the_pooled_account():
    bars = {"BTC": gbm_bars(CHOICE_SEED, n=1000), "ETH": gbm_bars(CHOICE_SEED + 500, n=1000, sigma=0.05)}
    variants = sma_variants(5, 10, 20, 40, 60)
    folds, end = search.check_folds(CHOICE_FOLD)
    run = pooled.run_search(bars, variants, folds, end, train_start=TRAIN_START)
    own = {c: single_choice(bars[c], variants) for c in bars}
    picks = {"BTC": own["BTC"].chosen[0], "ETH": own["ETH"].chosen[0], "pooled": run.chosen[0]}
    assert len(set(picks.values())) == 3, picks                              # three different answers
    # recomputed by hand: 500 + 500 from the training start, summed, Sharpe of the sum
    by_hand = []
    for v in variants:
        eq = sum(backtest.run(bars[c], v.rule, TRAIN_START, "2018-12-30", initial=500.0).daily["equity_usdt"] for c in bars)
        r = np.diff(np.r_[1000.0, eq]) / np.r_[1000.0, eq[:-1]]
        by_hand.append(r.mean() / r.std(ddof=1) * np.sqrt(365))
    np.testing.assert_allclose(run.in_sample_sharpes[0], by_hand, rtol=1e-12)
    assert run.chosen[0] == int(np.argmax(by_hand))
    for c in bars:                                                           # both sleeves trade that same variant
        expected = variants[run.chosen[0]].rule(bars[c].loc[:end])
        got = run.sleeves[c].target.dropna()
        pd.testing.assert_series_equal(got, expected.loc[got.index], check_names=False)


def always(x):
    return lambda b: pd.Series(float(x), index=b.index)


def test_sigma_zero_and_exact_ties():
    bars = {"BTC": gbm_bars(4), "ETH": gbm_bars(5)}
    folds, end = search.check_folds(FOLDS)
    kw = dict(train_start=TRAIN_START, check_causal=False)
    run = pooled.run_search(bars, [Variant("flat", rule=always(0)), Variant("long", rule=always(1)),
                                   Variant("long again", rule=always(1))], folds, end, **kw)
    assert np.isnan(run.in_sample_sharpes[:, 0]).all() and run.chosen == [1, 1, 1]    # σ = 0 out; tie → the first
    with pytest.raises(ValueError, match="no eligible variant"):
        pooled.run_search(bars, [Variant("a", rule=always(0)), Variant("b", rule=always(0))], folds, end, **kw)


# --- 5. Random benchmark (U2) ---------------------------------------------------------------------

def facts(paths):
    """What every shuffle must keep, computed by brute force from sets of days."""
    out = {}
    trips = {}
    for c in ("BTC", "ETH"):
        x = np.r_[0, paths[c], 0]
        step = np.diff(x)
        trips[c] = list(zip(np.flatnonzero(step == 1), np.flatnonzero(step == -1)))
        out[f"long {c}"], out[f"trips {c}"] = int(np.sum(paths[c])), len(trips[c])
    out["both long"] = int(np.sum(np.asarray(paths["BTC"]) * np.asarray(paths["ETH"])))
    btc_days = {d for a, b in trips["BTC"] for d in range(a, b)}
    out["effective"] = len(trips["BTC"]) + sum(not btc_days & set(range(a, b)) for a, b in trips["ETH"])
    return out


def test_hand_random_benchmark():
    e = {"BTC": np.array([0, 1, 1, 0, 0, 1, 0, 0]), "ETH": np.array([0, 0, 1, 1, 0, 0, 0, 1])}
    assert pooled.union_spells(e) == {"in_market": 3, "out_of_market": 3}
    hand = {"long BTC": 3, "long ETH": 3, "trips BTC": 2, "trips ETH": 2, "both long": 1, "effective": 3}
    assert facts(e) == hand
    rng = np.random.default_rng(0)
    seen = set()
    for _ in range(200):
        out = pooled.shuffle_union(e, rng)
        assert facts(out) == hand
        seen.add(tuple(np.r_[out["BTC"], out["ETH"]]))
    assert len(seen) == 6                                    # 3! orders of the blocks; the flat spells are all alike


def random_pair(rng, n, *, start=None, end=None):
    def path():
        x, state = [], int(rng.integers(2))
        while len(x) < n:
            x += [state] * int(rng.integers(1, 9))
            state = 1 - state
        return np.array(x[:n])
    e = {"BTC": path() * path(), "ETH": path() * path()}
    for c in e:
        if start is not None:
            e[c][:3] = start
        if end is not None:
            e[c][-3:] = end
    return e


@pytest.mark.parametrize("start, end", [(1, 1), (1, 0), (0, 1), (0, 0), (None, None)])
def test_shuffles_keep_every_fact(start, end):
    rng = np.random.default_rng(17)
    moved = 0
    for k in range(60):
        e = random_pair(rng, 120, start=start, end=end)
        for seed in range(5):
            out = pooled.shuffle_union(e, np.random.default_rng(seed))
            assert facts(out) == facts(e)
            union = np.maximum(e["BTC"], e["ETH"])
            np.testing.assert_array_equal(np.maximum(out["BTC"], out["ETH"]),
                                          shuffle_spells(union, np.random.default_rng(seed)))   # same generator
            moved += any((out[c] != e[c]).any() for c in e)
    assert moved > 250


def test_union_with_one_spell():
    e = {"BTC": np.array([0, 0, 1, 1, 0, 0, 0, 0]), "ETH": np.array([0, 0, 0, 1, 1, 0, 0, 0])}
    seen = set()
    for seed in range(40):
        out = pooled.shuffle_union(e, np.random.default_rng(seed))
        assert facts(out) == facts(e)
        seen.add(int(np.argmax(out["BTC"])))
    assert pooled.union_spells(e)["in_market"] == 1 and seen == {2, 3}      # only the two flat spells can swap
    always_in = {"BTC": np.ones(5), "ETH": np.zeros(5)}
    np.testing.assert_array_equal(pooled.shuffle_union(always_in, np.random.default_rng(1))["BTC"], np.ones(5))


def test_separate_shuffle_breaks_what_the_coins_share():
    e = {"BTC": np.array([0, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0])}
    e["ETH"] = e["BTC"].copy()
    both = [facts(pooled.shuffle_each_coin(e, np.random.default_rng(s)))["both long"] for s in range(50)]
    assert len(set(both)) > 1                                                # so it cannot be the main benchmark


@pytest.fixture(scope="module")
def different():
    """Two different coins, breakouts; the position is open at the start and at the end of the window."""
    rng = np.random.default_rng(35)
    common = rng.normal(0.0006, 0.025, 1676)
    bars = {}
    for c, seed in (("BTC", 1), ("ETH", 2)):
        own = np.random.default_rng(seed).normal(0, 0.02, 1676)
        close = 100 * np.exp(np.cumsum(common + own))
        open_ = np.r_[100.0, close[:-1]]
        bars[c] = pd.DataFrame({"open": open_, "high": np.maximum(open_, close) * 1.004,
                                "low": np.minimum(open_, close) * 0.996, "close": close}, index=days("2017-06-01", 1676))
    variants = [Variant("d20", rule=lambda b: f43_signal(b, n_entry=20, n_exit=10)),
                Variant("d55", rule=lambda b: f43_signal(b, n_entry=55, n_exit=20))]
    return bars, variants, pooled.build_pooled_report(bars, variants, FOLDS, **KW)


def test_random_accounts_keep_exposure_and_round_trips(different):
    bars, _, rep = different
    strat, w = rep.base["results"]["strategy"], rep.window
    n5 = rep.pooled["round_trips"]
    for _, _, r in pooled.random_results(bars, strat, w["start"], w["end"], n_strategies=2, n_reps=10, seed=3):
        rt = pooled.effective_round_trips(pooled.holding_intervals(r))
        assert rt["gross"] == n5["gross"] and rt["effective"] == n5["effective"]
        for c in bars:
            assert r.daily[f"executed_{c}"].sum() == strat.daily[f"executed_{c}"].sum()
        assert (r.daily["executed_BTC"] * r.daily["executed_ETH"]).sum() == \
            (strat.daily["executed_BTC"] * strat.daily["executed_ETH"]).sum()


def test_the_report_uses_the_union_shuffle_and_shows_the_other_one(different):
    bars, _, rep = different
    strat, w, sr = rep.base["results"]["strategy"], rep.window, rep.base["rows"]["strategy"]["sharpe"]

    def percentile(shuffle):
        rng = np.random.default_rng(41)
        e = {c: strat.daily[f"executed_{c}"].to_numpy() for c in bars}
        best = []
        for _ in range(8):
            row = []
            for _ in range(2):
                p = shuffle(e, rng)
                t = {c: pd.Series(np.nan, index=bars[c].loc[:w["end"]].index) for c in bars}
                for c in bars:
                    t[c].iloc[t[c].index.get_indexer(strat.daily.index) - 1] = p[c]
                row.append(report.annual_sharpe(pooled.run_positions(bars, t, w["start"], w["end"])))
            best.append(max(row))
        return 100 * np.mean(np.array(best) < sr), np.quantile(best, 0.95)
    main = rep.base["random"]["max of N, main (N = variants)"]["by_seed"][41]
    assert (main["percentile"], main["threshold_sharpe"]) == pytest.approx(percentile(pooled.shuffle_union))
    alone = rep.pooled["random_each_coin"]
    assert (alone["percentile"], alone["threshold_sharpe"]) == pytest.approx(percentile(pooled.shuffle_each_coin))
    assert alone["threshold_sharpe"] != main["threshold_sharpe"]


# --- 6. The report on two different coins ---------------------------------------------------------

def test_report_reads_the_sum_of_the_sleeves(different):
    bars, _, rep = different
    strat = rep.base["results"]["strategy"]
    total = sum(s.daily["equity_usdt"] for s in strat.sleeves.values())
    pd.testing.assert_series_equal(strat.daily["equity_usdt"], total, check_names=False)
    r = np.diff(np.r_[1000.0, total]) / np.r_[1000.0, total[:-1]]
    sr = r.mean() / r.std(ddof=1) * np.sqrt(365)
    averaged = np.mean([backtest.daily_returns(s) for s in strat.sleeves.values()], axis=0)
    assert rep.base["rows"]["strategy"]["sharpe"] == pytest.approx(sr, rel=1e-12)
    assert abs(averaged.mean() / averaged.std(ddof=1) * np.sqrt(365) - sr) > 1e-3       # the wrong answer is different
    bh = rep.base["results"]["buy & hold"]
    expected = sum(backtest.run(b, report._bh_rule, "2019-01-01", rep.window["end"], initial=500.0).daily["equity_usdt"]
                   for b in bars.values())
    pd.testing.assert_series_equal(bh.daily["equity_usdt"], expected, check_names=False)
    assert rep.base["rows"]["strategy"]["final_balance"] == pytest.approx(
        rep.pooled["per_coin"]["final balance (USDT, from 500)"].sum())


def test_n5_reads_the_effective_number_and_the_report_shows_both(different):
    _, _, rep = different
    strat, rt = rep.base["results"]["strategy"], rep.pooled["round_trips"]
    e = {c: strat.daily[f"executed_{c}"].to_numpy() for c in ("BTC", "ETH")}
    f = facts(e)
    assert rt["effective"] == f["effective"] == rep.n5["n_round_trips"]
    assert rt["gross"] == {"BTC": f["trips BTC"], "ETH": f["trips ETH"]}
    assert sum(rt["gross"].values()) > rt["effective"]
    assert rep.base["rows"]["strategy"]["round_trips"] == sum(rt["gross"].values())
    assert strat.daily["executed_position"].iloc[-1] == 1 and strat.daily["executed_position"].iloc[0] == 1
    md = rep.to_markdown()
    assert f"gross {f['trips BTC']} BTC + {f['trips ETH']} ETH; effective {f['effective']}" in md
    assert "effective round trips (12, PC2)" in md and "never rebalanced" in md


def test_costs_x2_double_the_cost_rate_of_both_sleeves(different):
    _, _, rep = different
    a, b = rep.base["results"]["strategy"], rep.x2["results"]["strategy"]
    pd.testing.assert_frame_equal(a.daily[["executed_BTC", "executed_ETH"]], b.daily[["executed_BTC", "executed_ETH"]])
    for res, scale in ((a, 1), (b, 2)):
        rate = res.trades["cost_usdt"] / res.trades["notional_usdt"]
        expected = [scale * costs.per_side_cost(float(n), costs.SPOT) for n in res.trades["notional_usdt"]]
        np.testing.assert_allclose(rate, expected, rtol=1e-9)


def test_kill_switch_reads_the_pooled_equity():
    # BTC loses 60 % in one day, ETH is flat in price: the sum falls 30 % and closes both coins two days later
    flat = [100.0] * 12
    btc = open_bars(flat[:5] + [39.0] * 7)
    eth = open_bars(flat)
    long = {c: pd.Series(1.0, index=btc.index) for c in ("BTC", "ETH")}
    ks = pooled.kill_switch_curve({"BTC": btc, "ETH": eth}, long, "2021-01-02", "2021-01-12")
    assert ks["triggered"] and ks["trigger_time"] == ts("2021-01-05")        # valued at the open of 01-06
    assert {c: e["time"] for c, e in ks["exits_by_coin"].items()} == {"BTC": ts("2021-01-07"), "ETH": ts("2021-01-07")}
    assert ks["exit_caused_by_switch"] and "BTC: exit 2021-01-07" in report._md_kill_switch(ks)
    btc2 = open_bars(flat[:5] + [60.0] * 7)                                  # a 40 % fall of one coin is 20 % of the sum
    assert not pooled.kill_switch_curve({"BTC": btc2, "ETH": eth}, long, "2021-01-02", "2021-01-12")["triggered"]


def test_a_coin_that_never_buys():
    bars = {"BTC": gbm_bars(4), "ETH": gbm_bars(5)}
    marked = bars["ETH"].assign(skip=1.0)

    def rule(window):
        return lambda b: sma_rule(window)(b) * (0.0 if "skip" in b.columns else 1.0)
    variants = [Variant("a", rule=rule(20)), Variant("b", rule=rule(40))]
    rep = pooled.build_pooled_report({"BTC": bars["BTC"], "ETH": marked}, variants, FOLDS, **{**KW, "n_reps": 2})
    rt = rep.pooled["round_trips"]
    assert rt["gross"]["ETH"] == 0 and rt["effective"] == rt["gross"]["BTC"]
    assert (rep.base["results"]["strategy"].daily["equity_ETH"] == 500).all()


def test_the_report_checks_both_coins_first():
    good, bad = gbm_bars(4), gbm_bars(5)
    bad.index = bad.index + pd.Timedelta(days=3000)                           # reaches after development
    with pytest.raises(AssertionError):
        pooled.build_pooled_report({"BTC": good, "ETH": bad}, sma_variants(10, 20), FOLDS, **KW)
    short = gbm_bars(5).loc[:"2021-06-01"]
    with pytest.raises(ValueError, match="before the end of the out-of-sample window"):
        pooled.build_pooled_report({"BTC": good, "ETH": short}, sma_variants(10, 20), FOLDS, **KW)
    late = gbm_bars(5).loc["2017-08-25":]                                     # ETH's SMA(20) is not ready on 09-01
    with pytest.raises(ValueError, match="inside the longest warm-up"):
        pooled.build_pooled_report({"BTC": good, "ETH": late}, sma_variants(10, 20), FOLDS, **KW)


# --- 7. F8.1: fitted per coin, common λ -----------------------------------------------------------

F81_FOLDS = [("2020-01-01", "2021-01-01"), ("2021-01-01", "2022-01-01")]
F81_KW = dict(train_start="2018-04-01", purge_days=31, label_horizon_days=31)


def ridge_variants(*lams):
    return [Variant(f"ridge_l{x:g}", make_rule=f81_ridge.make_ridge_rule(x)) for x in lams]


def f81_benchmarks():
    return [Variant(k, make_rule=f81_ridge.make_benchmark_rule(k)) for k in f81_ridge.BENCHMARK_KINDS]


def shake(bars, mask, seed):
    """Multiply the rows of ``mask`` by a different factor in every row and column (it changes the shape too)."""
    out = bars.copy()
    f = np.random.default_rng(seed).uniform(0.5, 2.0, (int(mask.sum()), len(out.columns)))
    out.loc[mask] = out.loc[mask].to_numpy() * f
    return out


def test_f81_is_fitted_on_each_coins_own_training_bars():
    bars = {"BTC": gbm_bars(4), "ETH": gbm_bars(5, sigma=0.05)}
    folds, end = search.check_folds(F81_FOLDS)
    variants = ridge_variants(0.01, 1)
    run = pooled.run_search(bars, variants, folds, end, **F81_KW)
    for c in bars:
        for k, (a, _) in enumerate(folds):
            train = bars[c].loc[ts("2018-04-01"):a - pd.Timedelta(days=32)]       # purge 31: the last bar is a - 32 days
            for j, v in enumerate(variants):
                want, got = v.make_rule(train).fit, run.sleeves[c].fold_rules[k][j].fit
                np.testing.assert_array_equal(got["coef"], want["coef"])
                pd.testing.assert_series_equal(got["standardizer"]["mean"], want["standardizer"]["mean"])
                assert got["n_rows"] == want["n_rows"]
    assert (run.sleeves["BTC"].fold_rules[0][0].fit["coef"] != run.sleeves["ETH"].fold_rules[0][0].fit["coef"]).all()
    # changing the purge gap and everything after the start of fold 2 in both coins changes no fit of fold 1 or 2
    cut = folds[1][0] - pd.Timedelta(days=31)
    moved = {c: shake(b, b.index >= cut, i) for i, (c, b) in enumerate(bars.items())}
    again = pooled.run_search(moved, variants, folds, end, **F81_KW)
    for c in bars:
        for k in range(2):
            np.testing.assert_array_equal(again.sleeves[c].fold_rules[k][0].fit["coef"],
                                          run.sleeves[c].fold_rules[k][0].fit["coef"])
    assert again.chosen == run.chosen


def test_f81_identical_coins_same_benchmarks_and_criterion_iv():
    bars = gbm_bars(4)
    both = {"BTC": bars, "ETH": bars}
    kw = {**KW, "train_start": "2018-04-01", "purge_days": 31, "label_horizon_days": 31, "n_reps": 2, "n_trials_after": 10}
    one = report.build_search_report(bars, ridge_variants(0.01, 1), F81_FOLDS, **kw)
    two = pooled.build_pooled_report(both, ridge_variants(0.01, 1), F81_FOLDS, **kw)
    b1 = f81_ridge.benchmark_oos(bars, f81_benchmarks(), F81_FOLDS, **F81_KW)
    b2 = pooled.benchmark_oos(both, f81_benchmarks(), F81_FOLDS, **F81_KW)
    pd.testing.assert_frame_equal(b1["table"], b2["table"], check_exact=True)
    assert f81_ridge.criterion_iv(one, b1) == f81_ridge.criterion_iv(two, b2)
    assert two.search["dsr"] == one.search["dsr"]


# --- 8. No leaks and no mixing between coins ------------------------------------------------------

def funding_column(seed, index, name="funding_day"):
    """Daily funding from synthetic 8-hour prints, through the functions the cards use."""
    prints = pd.date_range(index[0], index[-1] + pd.Timedelta(hours=16), freq="8h")
    rates = pd.Series(np.random.default_rng(seed).normal(1e-4, 1e-4, len(prints)), index=prints)
    return daily_funding_signal(rates)[name]


def funded_bars(drop=None):
    bars = {"BTC": gbm_bars(4), "ETH": gbm_bars(5)}
    fund = {c: funding_column(s, bars[c].index) for c, s in (("BTC", 71), ("ETH", 72))}
    if drop is not None:
        fund["ETH"].loc[drop] = np.nan
    return {c: join_non_candle(bars[c], fund[c], "funding_day") for c in bars}


F62 = [Variant("h10", rule=lambda b: f62_signal(b, hold=10)), Variant("h30", rule=lambda b: f62_signal(b, hold=30))]
F62_FOLDS = FOLDS[1:]
F62_KW = dict(train_start="2018-02-01")


@pytest.mark.parametrize("coin", ["BTC", "ETH"])
@pytest.mark.parametrize("variants, folds, kw", [(F62, F62_FOLDS, F62_KW), (ridge_variants(0.01, 1), F81_FOLDS, F81_KW)],
                         ids=["F6.2", "F8.1"])
def test_the_future_of_one_coin_changes_no_earlier_position(coin, variants, folds, kw):
    bars = funded_bars()
    folds, end = search.check_folds(folds)
    base = pooled.run_search(bars, variants, folds, end, **kw)
    for cut in (folds[0][0] + pd.Timedelta(days=100), folds[1][0] - pd.Timedelta(days=5)):
        moved = {**bars, coin: shake(bars[coin], bars[coin].index > cut, 9)}
        run = pooled.run_search(moved, variants, folds, end, **kw)
        for c in bars:
            pd.testing.assert_series_equal(run.target[c].loc[:cut], base.target[c].loc[:cut], check_exact=True)
        assert run.chosen[0] == base.chosen[0]
        assert not run.target[coin].equals(base.target[coin])                # the change was large enough to matter


def test_each_coin_reads_its_own_funding():
    bars = funded_bars()
    folds, end = search.check_folds(F62_FOLDS)
    variants = [F62[0], Variant("h10 again", rule=lambda b: f62_signal(b, hold=10))]      # a tie: the choice is fixed
    base = pooled.run_search(bars, variants, folds, end, **F62_KW)
    for c in bars:                                       # exactly the signal of that coin's own bars
        got = base.target[c].dropna()
        pd.testing.assert_series_equal(got, f62_signal(bars[c], hold=10).loc[got.index], check_names=False)
    swapped = {"BTC": bars["BTC"].assign(funding_day=bars["ETH"]["funding_day"]),
               "ETH": bars["ETH"].assign(funding_day=bars["BTC"]["funding_day"])}
    run = pooled.run_search(swapped, variants, folds, end, **F62_KW)
    assert not run.target["BTC"].equals(base.target["BTC"]) and not run.target["ETH"].equals(base.target["ETH"])
    pd.testing.assert_series_equal(run.target["BTC"], base.target["ETH"])    # F6.2 reads funding only: it just swaps
    only_eth = pooled.run_search({**bars, "ETH": swapped["ETH"]}, variants, folds, end, **F62_KW)
    pd.testing.assert_series_equal(only_eth.target["BTC"], base.target["BTC"])


def test_a_rule_that_peeks_is_caught_on_the_second_coin_too():
    def rule(b):                                         # honest on BTC; on ETH it reads tomorrow's close
        ahead = b["close"].shift(-1) if "peek" in b.columns else b["close"]
        return (ahead > b["close"].shift(1)).astype(float)
    folds, end = search.check_folds(FOLDS)
    variants = [Variant("p", rule=rule), Variant("long", rule=always(1))]
    honest, kw = {"BTC": gbm_bars(4), "ETH": gbm_bars(5)}, dict(train_start=TRAIN_START)
    pooled.run_search(honest, variants, folds, end, **kw)
    with pytest.raises(AssertionError, match="uses the future"):
        pooled.run_search({**honest, "ETH": honest["ETH"].assign(peek=1.0)}, variants, folds, end, **kw)


def test_missing_funding_makes_no_trigger_and_keeps_the_term():
    full = funded_bars()
    sig = f62_signal(full["ETH"], hold=10)
    entry = sig.index[(sig == 1) & (sig.shift(1) == 0)][5]
    hole = funded_bars(drop=[entry])                                         # the day that opens the position
    after = f62_signal(hole["ETH"], hold=10)
    assert after.loc[entry] == 0.0 and after.notna().sum() == sig.notna().sum()      # no new trigger, never undefined
    second = entry + pd.Timedelta(days=1)
    held = f62_signal(funded_bars(drop=[second])["ETH"], hold=10)
    assert held.loc[second] == 1.0                                           # an open position keeps its term
    pooled.preflight({"h10": {c: f62_signal(b, hold=10) for c, b in hole.items()}}, "2020-01-01", "2021-12-31")


# --- 9. Preflight and route (U7, U8, U18) ---------------------------------------------------------

def every(period, held, n, offset=0, stop=None):
    """Positions of n days: ``held`` days long at the start of every ``period`` days, ``stop`` round trips."""
    x = np.zeros(n)
    for k in range(stop if stop is not None else n // period):
        x[offset + k * period:offset + k * period + held] = 1
    return x


@pytest.mark.parametrize("trips, ok", [(29, False), (30, True), (31, True)])
def test_gate_b_needs_30_effective_round_trips(trips, ok):
    n = 800
    btc = every(20, 5, n, stop=trips)
    t = pooled.preflight({"v": {"BTC": signal_from_positions(btc), "ETH": signal_from_positions(btc)}},
                         "2021-01-01", ts("2021-01-01") + pd.Timedelta(days=n))
    row = t.loc["v"]
    assert (row["gross_BTC"], row["gross_ETH"], row["effective"], row["eth_count_0"]) == (trips, trips, trips, trips)
    assert row["b"] is ok and row["c"] is True
    assert pooled.route(t) == {"run_status": "run" if ok else "not run — N5 by design",
                               "route": "M6" if ok else "out of plan B", "failed_b": [] if ok else ["v"], "failed_c": []}


def test_eth_that_enters_the_day_btc_exits_counts():
    n = 800
    btc, eth = every(50, 5, n, stop=15), every(50, 5, n, offset=5, stop=15)  # ETH enters at the open where BTC exits
    args = ("2021-01-01", ts("2021-01-01") + pd.Timedelta(days=n))
    t = pooled.preflight({"v": {"BTC": signal_from_positions(btc), "ETH": signal_from_positions(eth)}}, *args)
    assert t.loc["v", "effective"] == 30 and t.loc["v", "b"] is True
    early = every(50, 6, n, offset=4, stop=15)                               # one common day is enough to count 0
    t = pooled.preflight({"v": {"BTC": signal_from_positions(btc), "ETH": signal_from_positions(early)}}, *args)
    assert t.loc["v", "effective"] == 15 and t.loc["v", "b"] is False


@pytest.mark.parametrize("n, ok", [(729, False), (730, True)])
def test_gate_b_needs_730_days(n, ok):
    s = signal_from_positions(every(20, 5, n))
    t = pooled.preflight({"v": {"BTC": s, "ETH": s}}, "2021-01-01", ts("2021-01-01") + pd.Timedelta(days=n))
    assert t.loc["v", "oos_days"] == n and t.loc["v", "b"] is ok


@pytest.mark.parametrize("trips, ok", [(125, True), (126, False)])
def test_gate_c_uses_every_round_trip_of_each_coin(trips, ok):
    # HAND: 125 round trips in 730 days = 62.5 a year x 0.40 % = exactly 25 %, which passes
    n = 730
    btc = every(20, 19, n)                                                   # long almost always: most ETH trips count 0
    eth = every(5, 2, n, stop=trips)
    t = pooled.preflight({"ok": {"BTC": signal_from_positions(btc), "ETH": signal_from_positions(btc)},
                          "v": {"BTC": signal_from_positions(btc), "ETH": signal_from_positions(eth)}},
                         "2021-01-01", ts("2021-01-01") + pd.Timedelta(days=n))
    row = t.loc["v"]
    assert row["gross_ETH"] == trips and row["effective"] < 60
    assert (row["cost_pct_ETH"] == 25.0) is ok and row["c_BTC"] is True
    assert row["c_ETH"] is ok and row["c"] is ok and row["b"] is True
    r = pooled.route(t)
    assert r["run_status"] == ("run" if ok else "not run — cost gate") and r["failed_c"] == ([] if ok else ["v"])
    assert r["route"] == ("M6" if ok else "out of plan B")


def test_preflight_counts_open_positions_at_both_ends():
    pos = np.zeros(800)
    pos[:4] = pos[-3:] = 1
    s = signal_from_positions(pos)
    start, end = ts("2021-01-01"), ts("2021-01-01") + pd.Timedelta(days=800)
    assert pooled.signal_intervals(s, start, end) == [(start, start + pd.Timedelta(days=4)), (end - pd.Timedelta(days=3), end)]
    assert pooled.preflight({"v": {"BTC": s, "ETH": s * 0}}, start, end).loc["v", "gross_BTC"] == 2


def test_preflight_and_run_count_the_same(different):
    bars, variants, rep = different
    sig = {v.name: {c: v.rule(bars[c].loc[:rep.window["end"]]) for c in bars} for v in variants}
    t = pooled.preflight(sig, "2019-01-01", rep.window["end"])
    for name, res in rep.search["variant_results"].items():
        rt = pooled.effective_round_trips(pooled.holding_intervals(res))
        assert (t.loc[name, "gross_BTC"], t.loc[name, "gross_ETH"], t.loc[name, "effective"]) == \
            (rt["gross"]["BTC"], rt["gross"]["ETH"], rt["effective"])


def test_preflight_stops_on_an_undefined_position_in_either_coin():
    s = signal_from_positions(every(20, 5, 800))
    hole = s.copy()
    hole.iloc[300] = np.nan
    args = ("2021-01-01", ts("2021-01-01") + pd.Timedelta(days=800))
    for pair in ({"BTC": s, "ETH": hole}, {"BTC": hole, "ETH": s}):
        with pytest.raises(ValueError, match="set-up error"):
            pooled.preflight({"v": pair}, *args)
    seen = pd.Series(0.0, index=days("2024-01-01", 800))                     # reaches the seen block
    with pytest.raises(AssertionError):
        pooled.preflight({"v": {"BTC": seen, "ETH": seen}}, "2024-02-01", "2025-11-30")


def test_route_order_and_data_gate():
    t = pd.DataFrame({"b": [False, True], "c": [True, False]}, index=["x", "y"])
    assert pooled.route(t) == {"run_status": "not run — cost gate", "route": "out of plan B", "failed_b": ["x"],
                               "failed_c": ["y"]}
    r = pooled.route(None, data_gate=False)
    assert (r["run_status"], r["route"]) == ("not run — data gate", "out of plan B")
    for status in ("not run — data gate", "not run — cost gate", "not run — N5 by design"):
        assert status in vd.NOT_RUN_STATUSES


def test_hand_gates_of_f81():
    idx = pd.date_range("2017-08-17", "2025-11-30", freq="D", tz="UTC")
    names = ["ridge_l0.001", "ridge_l10"]
    t = pooled.preflight_f81({"BTC": idx, "ETH": idx}, names, "2020-01-01", "2025-11-30")
    assert pooled.weekly_decisions(idx, "2020-01-01", "2025-11-30") == 308   # HAND
    assert list(t.index) == names and (t["effective"] == 38).all() and (t["oos_days"] == 2160).all()
    for c in ("BTC", "ETH"):
        assert (t[f"gross_{c}"] == 38.5).all()
        np.testing.assert_allclose(t[f"cost_pct_{c}"].astype(float), 2.6023148148, atol=5e-11)
    assert pooled.route(t)["route"] == "M6"
    # gate (b) reads BTC only: with half of the BTC Sundays missing, ETH cannot help
    few = idx[~((idx.day_of_week == 6) & (idx.isocalendar().week.to_numpy() % 2 == 0))]
    half = pooled.preflight_f81({"BTC": few, "ETH": idx}, names, "2020-01-01", "2025-11-30")
    assert (half["effective"] < 30).all() and pooled.route(half)["run_status"] == "not run — N5 by design"
    assert pooled.preflight_f81({"BTC": idx, "ETH": few}, names, "2020-01-01", "2025-11-30")["b"].all()


def test_hand_cost_of_38_5_round_trips():
    assert phase6_preflight.annual_cost_pct(38.5, 2160) == pytest.approx(2.6023148148, abs=5e-11)
