"""Tests of src/phase5_signals.py (decisions P5, P8, P13, P14). Synthetic data only (no file in data/ is read).

Values marked HAND come from ``experiments/cards-decisions-f5.md``, "Hand-computed values" (computed outside
the repo, two independent implementations agree).
"""

import numpy as np
import pandas as pd
import pytest

from src import backtest, phase5_signals as ps

NAN = np.nan
FRAC = 1e-9


def ts(s):
    return pd.Timestamp(s, tz="UTC")


def days(n, start="2024-01-01"):
    return pd.date_range(start, periods=n, freq="D", tz="UTC")


def assert_same(series, expected):
    """Exact equality, NaN equals NaN."""
    np.testing.assert_array_equal(series.to_numpy(dtype=float), np.asarray(expected, dtype=float))


def candle_bars(close, start="2024-01-01"):
    close = np.asarray(close, dtype=float)
    return pd.DataFrame({"open": close, "high": close + 1, "low": close - 1, "close": close},
                        index=days(len(close), start))


def funding_bars(funding, start="2024-01-01"):
    bars = candle_bars(np.full(len(funding), 100.0), start)
    bars["funding_day"] = np.asarray(funding, dtype=float)
    return bars


def random_bars(n=400, seed=0, start="2022-01-01"):
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.03, n)))
    bars = pd.DataFrame({"open": close, "high": close * 1.02, "low": close * 0.98, "close": close},
                        index=days(n, start))
    funding = rng.normal(0.0001, 0.0004, n)
    funding[rng.choice(n, 10, replace=False)] = NAN
    bars["funding_day"] = funding
    return bars


CHECK_DATES = ["2022-04-15", "2022-08-01", "2022-12-20"]

F62_FUNDING = [NAN, 3, 1, 4, 1, 5, 9, 2, 6, 0, 5, NAN, 1]                                     # HAND
F43_CLOSE = [10, 11, 12, 14, 13, 12, 11, 10, 11, 14, 13, 9]                                   # HAND
F61_FUNDING = [NAN, 1, -2, 3, 0.5, -4, 2, NAN, 1, 1, 1]                                       # HAND


# --- f62_signal (P8) ------------------------------------------------------------------------------

def test_f62_percentile_hand():                                                                # HAND
    from src.features import expanding_percentile
    p = expanding_percentile(pd.Series(F62_FUNDING, dtype=float), min_periods=3)
    np.testing.assert_allclose(p.to_numpy(), [NAN, NAN, NAN, NAN, 0, 100, 100, 33.3333, 85.7143, 0, 66.6667, NAN, 10],
                               rtol=0, atol=1e-4)


def test_f62_hand_q34_hold2():                                                                 # HAND
    out = ps.f62_signal(funding_bars(F62_FUNDING), q=34, hold=2, min_periods=3)
    assert_same(out, [NAN, NAN, NAN, NAN, 1, 1, 0, 1, 1, 1, 1, 0, 1])                         # HAND
    assert out.name == "signal"


def test_f62_hand_q10_hold3():                                                                 # HAND: p = 10 triggers (<=)
    out = ps.f62_signal(funding_bars(F62_FUNDING), q=10, hold=3, min_periods=3)
    assert_same(out, [NAN, NAN, NAN, NAN, 1, 1, 1, 0, 0, 1, 1, 1, 1])                         # HAND


def test_f62_index_is_bars_index():
    bars = funding_bars(F62_FUNDING)
    assert ps.f62_signal(bars, hold=2, min_periods=3).index.equals(bars.index)


@pytest.mark.parametrize("kw", [dict(), dict(hold=0), dict(hold=2.0), dict(hold=True), dict(hold=2, q=101),
                                dict(hold=2, q=-1), dict(hold=2, q=np.nan), dict(hold=2, min_periods=0)])
def test_f62_bad_arguments(kw):
    with pytest.raises((ValueError, TypeError)):
        ps.f62_signal(funding_bars(F62_FUNDING), **kw)


def test_f62_missing_column():
    with pytest.raises(ValueError):
        ps.f62_signal(candle_bars(F43_CLOSE), hold=2)


# --- f43_signal (P13) -----------------------------------------------------------------------------

def test_f43_hand_3_2():                                                                       # HAND: bars 5-7 equal exit level
    assert_same(ps.f43_signal(candle_bars(F43_CLOSE), n_entry=3, n_exit=2),
                [NAN, NAN, NAN, 1, 1, 1, 1, 1, 1, 1, 1, 0])                                   # HAND


def test_f43_hand_2_4():                                                                       # HAND: bar 11 close = L, no exit
    assert_same(ps.f43_signal(candle_bars(F43_CLOSE), n_entry=2, n_exit=4),
                [NAN, NAN, NAN, NAN, 0, 0, 0, 0, 0, 1, 1, 1])                                 # HAND


def test_f43_shorter_than_warmup_is_all_nan():
    assert ps.f43_signal(candle_bars(F43_CLOSE[:3]), n_entry=3, n_exit=2).isna().all()


@pytest.mark.parametrize("kw", [dict(n_entry=0, n_exit=2), dict(n_entry=3, n_exit=0), dict(n_entry=3.0, n_exit=2),
                                dict(n_entry=True, n_exit=2)])
def test_f43_bad_arguments(kw):
    with pytest.raises(ValueError):
        ps.f43_signal(candle_bars(F43_CLOSE), **kw)


# --- f61_signal (P14) -----------------------------------------------------------------------------

def test_f61_hand_theta0():                                                                    # HAND
    assert_same(ps.f61_signal(funding_bars(F61_FUNDING), theta=0, window=3),
                [NAN, NAN, NAN, 1, 1, 0, 0, 0, 0, 0, 1])                                      # HAND


def test_f61_hand_theta06():                                                                   # HAND
    assert_same(ps.f61_signal(funding_bars(F61_FUNDING), theta=0.6, window=3),
                [NAN, NAN, NAN, 1, 0, 0, 0, 0, 0, 0, 1])                                      # HAND


@pytest.mark.parametrize("kw", [dict(), dict(theta=np.inf), dict(theta="0"), dict(theta=0, window=0),
                                dict(theta=0, window=2.5)])
def test_f61_bad_arguments(kw):
    with pytest.raises((ValueError, TypeError)):
        ps.f61_signal(funding_bars(F61_FUNDING), **kw)


# --- causality (backtest.assert_causal) -----------------------------------------------------------

RULES = {
    "f62": lambda b: ps.f62_signal(b, hold=10, min_periods=30),
    "f43": lambda b: ps.f43_signal(b, n_entry=20, n_exit=10),
    "f61": lambda b: ps.f61_signal(b, theta=0.0001),
}


@pytest.mark.parametrize("name", sorted(RULES))
def test_signals_are_causal(name):
    bars = random_bars()
    out = RULES[name](bars)
    assert out.notna().any() and out.dropna().nunique() == 2     # the check sees both states
    backtest.assert_causal(RULES[name], bars, CHECK_DATES)


MUTANTS = {   # "reads tomorrow": the decision at t is the signal of t+1 (shift(-1) inside the rule)
    name: (lambda rule: (lambda b: rule(b).shift(-1)))(rule) for name, rule in RULES.items()
}


@pytest.mark.parametrize("name", sorted(MUTANTS))
def test_reads_tomorrow_mutation_is_caught(name):
    bars = random_bars()
    with pytest.raises(AssertionError):
        backtest.assert_causal(MUTANTS[name], bars, CHECK_DATES)


# --- the funding signals read only the funding_day column of their bars (no closure) --------------

@pytest.mark.parametrize("name", ["f62", "f61"])
def test_funding_signals_read_the_column_of_bars(name):
    bars = random_bars()
    base = RULES[name](bars)
    other = bars.copy()
    other["funding_day"] = -other["funding_day"]
    assert not base.equals(RULES[name](other))                  # changing the column changes the signal
    candles = bars.copy()
    candles[["open", "high", "low", "close"]] *= 3              # the candles are not read
    assert base.equals(RULES[name](candles))


# --- preflight_counts (P5, P6) --------------------------------------------------------------------

PF_SIGNAL = pd.Series([NAN, 1, 1, 0, 0, 1, 0, 1, 1, 1], index=days(10), dtype=float)          # HAND


def test_preflight_hand_a():                                                                   # HAND
    assert ps.preflight_counts(PF_SIGNAL, "2024-01-03", "2024-01-10") == dict(
        oos_days=7, n_active=7, nan_days=0, round_trips=3, position_changes=6)                # HAND


def test_preflight_hand_b():                                                                   # HAND
    assert ps.preflight_counts(PF_SIGNAL, "2024-01-01", "2024-01-06") == dict(
        oos_days=5, n_active=5, nan_days=2, round_trips=1, position_changes=2)                # HAND


def test_preflight_long_before_start_enters_on_first_day():
    sig = pd.Series([0, 1, 1, 1, 0, 0], index=days(6), dtype=float)
    out = ps.preflight_counts(sig, "2024-01-03", "2024-01-07")       # executed on 01-03 = signal of 01-02 = 1
    assert out["round_trips"] == 1 and out["position_changes"] == 2


def test_preflight_open_run_at_end_counts_round_trip_and_exit():
    sig = pd.Series([0, 0, 1, 1, 1, 1], index=days(6), dtype=float)
    out = ps.preflight_counts(sig, "2024-01-01", "2024-01-07")
    assert out == dict(oos_days=6, n_active=6, nan_days=1, round_trips=1, position_changes=2)  # first day: no previous bar


def test_preflight_mixed_fixture():
    sig = pd.Series([NAN, NAN, 1, NAN, 1, 1, 0, 1, NAN, 0, 1, 1, 0, 0, 1], index=days(15), dtype=float)
    # executed (shift 1), 2024-01-02..2024-01-15: NaN, NaN, 1, NaN, 1, 1, 0, 1, NaN, 0, 1, 1, 0, 0
    # NaN as 0: 0,0,1,0,1,1,0,1,0,0,1,1,0,0 -> runs of 1: 4; entries 4, exits 4, none open at the end
    out = ps.preflight_counts(sig, "2024-01-02", "2024-01-16")
    assert out == dict(oos_days=14, n_active=14, nan_days=4, round_trips=4, position_changes=8)


def test_preflight_counts_rows_not_calendar_days():
    idx = days(10).delete([4, 5])                                   # two missing days
    sig = pd.Series(1.0, index=idx)
    out = ps.preflight_counts(sig, "2024-01-01", "2024-01-11")
    assert out["oos_days"] == 10 and out["n_active"] == 8 and out["nan_days"] == 1


@pytest.mark.parametrize("args", [
    (pd.Series([0.5, 1.0], index=days(2)), "2024-01-01", "2024-01-03"),
    (pd.Series([0.0, 1.0], index=days(2)), "2024-01-03", "2024-01-01"),
    (pd.Series([0.0, 1.0], index=pd.date_range("2024-01-01", periods=2, freq="D")), "2024-01-01", "2024-01-03"),
    ([0.0, 1.0], "2024-01-01", "2024-01-03"),
])
def test_preflight_bad_arguments(args):
    with pytest.raises(ValueError):
        ps.preflight_counts(*args)


# --- strict equalities and preflight counts against the engine (R4 finding 14) ---------------------

def test_f43_entry_equal_to_channel_does_not_enter():                                         # HAND
    # closes 11, 12, 13 equal H_t on bars 3-5: no entry (strict); close 15 > H = 14 on bar 6: entry
    assert_same(ps.f43_signal(candle_bars([10, 10, 10, 11, 12, 13, 15]), n_entry=2, n_exit=2),
                [NAN, NAN, 0, 0, 0, 0, 1])                                                    # HAND


def test_f61_mean_equal_to_theta_is_off():                                                     # HAND
    # m = 1 = theta on bar 2: off (strict); m = 4/3 > 1 on bar 3: on
    assert_same(ps.f61_signal(funding_bars([1, 1, 1, 2]), theta=1, window=3), [NAN, NAN, 0, 1])  # HAND


def engine_fixture():
    """Synthetic bars with one missing day; a signal long at the close before both starts and open at both ends."""
    idx = days(30).delete(12)                                         # 2024-01-13 missing
    rng = np.random.default_rng(7)
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.02, len(idx))))
    opens = np.concatenate([[100.0], close[:-1]])
    bars = pd.DataFrame({"open": opens, "high": np.maximum(opens, close) * 1.01,
                         "low": np.minimum(opens, close) * 0.99, "close": close}, index=idx)
    pattern = [1, 1, 0, 1, 0, 0, 1, 1, 1, 0, 1, 1, 1, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1, 1, 0, 1, 1, 1]
    signal = pd.Series(np.asarray(pattern, dtype=float), index=idx, name="signal")
    return bars, signal


@pytest.mark.parametrize("start,end", [("2024-01-02", "2024-01-30"), ("2024-01-05", "2024-01-24"),
                                       ("2024-01-08", "2024-01-16")])
def test_preflight_counts_match_the_engine(start, end):
    from src import report
    bars, signal = engine_fixture()
    executed = signal.shift(1)[(signal.index >= ts(start)) & (signal.index < ts(end))]
    assert executed.iloc[0] == 1.0                                    # long at the close before start
    assert executed.iloc[-1] == 1.0                                   # position open at the end (forced exit)
    assert ts("2024-01-13") not in bars.index and ts(start) < ts("2024-01-13") < ts(end)
    with pytest.warns(UserWarning, match="missing"):                 # the engine notes the missing day
        result = backtest.run(bars, lambda b: signal.reindex(b.index), start, end)
    counts = ps.preflight_counts(signal, start, end)
    rts = report.round_trips(result)
    assert counts["round_trips"] == len(rts) and rts["forced_exit"].iloc[-1]
    assert counts["oos_days"] == report.test_days(result)
