"""Tests of src/h1_range.py (card 38). Invented bars only; no market file is read."""
import numpy as np
import pandas as pd
import pytest

from src import backtest, intraday
from src.h1_range import h1_signal

L = 4


def make_bars(rows):
    """rows: (high, low, close)."""
    idx = pd.date_range("2020-01-01", periods=len(rows), freq="4h", tz="UTC")
    a = np.array(rows, dtype=float)
    return pd.DataFrame({"open": a[:, 2], "high": a[:, 0], "low": a[:, 1], "close": a[:, 2], "n_hours": 4}, index=idx)


# S = 100, R = 200: bar 0 touches the support, bar 1 closes in the upper half, bar 2 sets R.
TESTED = [(130, 100, 120), (180, 120, 170), (200, 150, 160), (160, 125, 130)]


def sig(rows, n=L):
    return h1_signal(make_bars(rows), n_bars=n).to_numpy()


def test_nan_before_n_bars_and_binary_after():
    s = sig(TESTED + [(130, 110, 115)])
    assert np.isnan(s[:L]).all() and s[L] == 1.0


@pytest.mark.parametrize("close, expected", [(100, 1.0), (120, 1.0), (120.01, 0.0), (99.99, 0.0), (150, 0.0)])
def test_entry_zone_edges(close, expected):
    assert sig(TESTED + [(close + 1, close - 1, close)])[L] == expected


def test_no_entry_if_the_support_was_never_tested():
    falling = [(200, 180, 185), (190, 150, 155), (160, 120, 125), (130, 100, 110)]
    assert sig(falling + [(115, 105, 110)])[L] == 0.0


def test_the_upper_close_must_come_after_the_touch():
    before = [(200, 150, 170), (175, 140, 145), (146, 100, 110), (130, 105, 112)]
    assert sig(before + [(115, 105, 110)])[L] == 0.0


def test_the_same_bar_is_not_touch_and_return():
    same = [(200, 100, 190), (190, 130, 140), (145, 125, 130), (135, 121, 125)]
    assert sig(same + [(126, 105, 110)])[L] == 0.0


@pytest.mark.parametrize("upper, expected", [(150, 1.0), (149.99, 0.0)])
def test_upper_half_edge(upper, expected):
    rows = [(130, 100, 120), (180, 120, upper), (200, 130, 140), (145, 125, 130)]
    assert sig(rows + [(130, 110, 115)])[L] == expected


@pytest.mark.parametrize("low, expected", [(120, 1.0), (120.01, 0.0)])
def test_touch_edge_uses_the_low(low, expected):
    rows = [(140, low, 130), (180, 125, 170), (200, 130, 140), (145, 100, 130)]
    assert sig(rows + [(130, 110, 115)])[L] == expected


@pytest.mark.parametrize("close, expected", [(182, 0.0), (181.99, 1.0)])
def test_exit_near_the_resistance(close, expected):
    # after the entry bar the window is bars 1-4: S = 110, R = 200, so z = 0.80 is 182
    rows = TESTED + [(130, 110, 115), (close + 1, 112, close)]
    s = sig(rows)
    assert s[L] == 1.0 and s[L + 1] == expected


def test_current_bar_is_outside_the_levels():
    # its own low (50) and high (400) are not part of S and R
    assert sig(TESTED + [(400, 50, 115)])[L] == 1.0


def test_break_exits_and_waits_until_a_close_leaves_the_zone():
    rows = TESTED + [(130, 110, 115),          # long
                     (116, 104, 108)]          # window low 110: break, exit, wait
    s = sig(rows)
    assert s[L] == 1.0 and s[L + 1] == 0.0
    n = 6                                      # longer window: the tested support stays inside it
    base = [(130, 100, 120), (180, 120, 170), (200, 150, 160), (160, 125, 130), (140, 122, 125), (135, 121, 124)]
    more = [(125, 95, 98),                     # break while flat: wait
            (130, 96, 105),                    # window: S = 95, R = 200; z = 0.095, tested, but waiting
            (140, 104, 116),                   # z = 0.20 exactly: still inside the zone, still waiting
            (150, 110, 130),                   # z > 0.20: the waiting ends, no entry here
            ]
    s = sig(base + more, n)
    assert s[6:].tolist() == [0.0, 0.0, 0.0, 0.0]


@pytest.mark.parametrize("close, expected", [(116, 0.0), (116.01, 1.0)])
def test_the_waiting_ends_only_strictly_above_the_zone(close, expected):
    filler = [(130, 110, 125)] * 4
    tested = [(130, 100, 120), (200, 110, 170), (172, 125, 130), (135, 121, 124)]
    after = [(125, 95, 98),                    # break: S = 95 and R = 200 from here, z = 0.20 is 116
             (130, 96, close), (125, 100, 110)]
    s = sig(filler + tested + after, 8)
    assert s[8:10].tolist() == [0.0, 0.0] and s[10] == expected


def reference(bars, n):
    """Literal version, written apart: loops only."""
    h, lo, c = (bars[k].to_numpy() for k in ("high", "low", "close"))
    out, state, wait = [], 0, False
    for t in range(len(c)):
        if t < n:
            out.append(np.nan)
            continue
        s, r = min(lo[t - n:t]), max(h[t - n:t])

        def z(x, s=s, r=r):
            return (x - s) / (r - s) if r > s else float("nan")
        wait = True if c[t] < s else (False if z(c[t]) > 0.2 else wait)
        if state:
            state = 0 if c[t] < s or z(c[t]) >= 0.8 else 1
        elif not wait and 0 <= z(c[t]) <= 0.2:
            state = int(any(z(lo[i]) <= 0.2 and any(z(c[j]) >= 0.5 for j in range(i + 1, t)) for i in range(t - n, t)))
        out.append(state)
    return np.array(out, dtype=float)


def random_bars(seed, n=700):
    rng = np.random.default_rng(seed)
    p = np.exp(np.cumsum(rng.standard_normal(n * 4) * 0.007)).reshape(n, 4) * 100
    return make_bars(np.c_[p.max(axis=1), p.min(axis=1), p[:, -1]])


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("n", [5, 20, 90, 180])
def test_equals_the_literal_reference(seed, n):
    bars = random_bars(seed)
    s = h1_signal(bars, n_bars=n)
    np.testing.assert_array_equal(s.to_numpy(), reference(bars, n))
    assert n > 90 or s.sum() > 0


def test_re_entry_after_the_waiting_ends():
    """In random bars, every entry after a break has a close above the zone between them."""
    entries_after_break = 0
    for seed in range(6):
        bars = random_bars(seed)
        s = h1_signal(bars, n_bars=20).to_numpy()
        lo, h, c = (bars[k].to_numpy() for k in ("low", "high", "close"))
        last_break = left = None
        for t in range(20, len(c)):
            sup, res = lo[t - 20:t].min(), h[t - 20:t].max()
            if c[t] < sup:
                last_break, left = t, False
            elif (c[t] - sup) / (res - sup) > 0.2:
                left = True
            if s[t] == 1 and s[t - 1] == 0 and last_break is not None:
                assert left
                entries_after_break += 1
    assert entries_after_break > 20


def test_flat_prices_give_no_entry_and_no_error():
    s = sig([(100, 100, 100)] * 8)
    assert (s[L:] == 0).all()


def test_flat_window_break_starts_the_waiting():
    rows = [(100, 100, 100)] * 4 + [(100, 90, 95)]
    assert sig(rows)[L] == 0.0


def test_causal():
    bars = random_bars(3)
    dates = [bars.index[i] for i in (200, 301, 402, 555, 698)]
    assert any(d.hour != 0 for d in dates)
    backtest.assert_causal(lambda b: h1_signal(b, n_bars=90), bars, dates, bar_size="4h",
                           decision_points=intraday.EVERY_BAR)


def test_a_rule_that_reads_the_next_bar_is_caught():
    bars = random_bars(3)

    def cheat(b):
        moved = b.copy()
        moved[["high", "low", "close"]] = b[["high", "low", "close"]].shift(-1).ffill()
        return h1_signal(moved, n_bars=20)
    with pytest.raises(AssertionError):
        backtest.assert_causal(cheat, bars, list(bars.index[100:690:7]), bar_size="4h",
                               decision_points=intraday.EVERY_BAR)


def test_an_undefined_z_does_not_end_the_waiting():
    rows = [(101, 100, 100.5)] * 3 + [
        (100, 95, 95),                         # break: wait
        (95, 95, 95), (95, 95, 95), (95, 95, 95),
        (100, 95, 100),                        # window flat (S = R = 95): z undefined, still waiting
        (100, 95, 95.5)]                       # near and tested (closed at R one bar before), but still waiting
    s = sig(rows, 3)
    assert s[3:].tolist() == [0.0] * 6


@pytest.mark.parametrize("close, expected", [(120, 1.0), (115, 1.0), (114, 0.0)])
def test_long_in_a_flat_window_exits_only_on_a_break(close, expected):
    rows = TESTED + [(130, 110, 115)] + [(115, 115, 115)] * 4 + [(max(close, 115), min(close, 115), close)]
    s = sig(rows)
    assert (s[L:L + 5] == 1).all() and s[L + 5] == expected


def test_the_break_has_no_tolerance():
    rows = TESTED + [(130, 110, 115), (116, 109, 110 - 1e-12)]
    assert sig(rows)[L:].tolist() == [1.0, 0.0]


@pytest.mark.parametrize("column", ["high", "low", "close"])
@pytest.mark.parametrize("value", [np.nan, np.inf])
def test_undefined_prices_are_refused(column, value):
    bars = random_bars(0, 50)
    bars.iloc[30, bars.columns.get_loc(column)] = value
    with pytest.raises(ValueError, match="finite"):
        h1_signal(bars, n_bars=5)


@pytest.mark.parametrize("bad", [0, -1, 2.5])
def test_bad_length(bad):
    with pytest.raises((ValueError, TypeError)):
        h1_signal(random_bars(0, 50), n_bars=bad)
