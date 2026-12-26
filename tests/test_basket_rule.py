"""Tests of the rule of E1 and of the count in ``src/basket.py`` (Phase 8 M2, part 2: BK9, BK10, BK18-BK20).

Invented prices only. The rule is compared with numbers worked out by hand, with a second version that shares no code
with it (``tests/basket_rule.py``) and with the study of Phase 8 M0a.
"""
import inspect

import numpy as np
import pandas as pd
import pytest

from basket_rule import changes, rule
from src import basket as bk
from src import portfolio_bar as pb
from src.fund_audit import expected_sessions
from src.validation import HoldoutViolation


def utc(*days):
    return pd.DatetimeIndex(days, tz="UTC")


def sessions_of(first, per_month):
    """The first ``n`` days of each month, from ``first`` on, with ``n`` taken from ``per_month``."""
    months = pd.period_range(first, periods=len(per_month), freq="M")
    return pd.DatetimeIndex([m.start_time + pd.Timedelta(days=d) for m, n in zip(months, per_month) for d in range(n)], tz="UTC")


def prices(returns, index, names):
    """Closes from 100, from the daily returns of every session but the first."""
    r = np.asarray(returns, dtype=float).reshape(len(index) - 1, len(names))
    return pd.DataFrame(100 * np.cumprod(np.vstack([np.ones((1, len(names))), 1 + r]), axis=0), index=index, columns=names)


# =========================================================================================================
# a) The signal by hand
# =========================================================================================================

def signal_example(between=24):
    """``between`` sessions after the last close of m - 12 and up to the last close of m. January 2010 is m - 12."""
    per_month = [2] * 14
    per_month[6] += between - 24
    days = sessions_of("2010-01", per_month)
    closes = pd.DataFrame(100.0, index=days, columns=["A", "B"])
    closes.loc["2011-01-02":] = [102.42, 102.43]                               # the last close of m, and later
    return closes, pd.Series(0.001, index=days[1:]), days


@pytest.mark.parametrize("between, expected", [(23, [True, True]), (24, [False, True]), (25, [False, False])])
def test_signal_by_hand(between, expected):
    closes, cash, days = signal_example(between)
    assert ((days > pd.Timestamp("2010-01-02", tz="UTC")) & (days <= pd.Timestamp("2011-01-02", tz="UTC"))).sum() == between
    held = bk.trend_signal(closes, cash, days, "2011-02")
    assert held.to_numpy().tolist() == [expected]
    assert list(held.index) == list(utc("2011-02-01")) and list(held.columns) == ["A", "B"]


def test_the_signal_is_strict():
    """A market that grows exactly as cash (here both 0, so there is no rounding) is not held."""
    closes, cash, days = signal_example()
    closes[:] = 100.0
    closes.loc["2011-01-02":, "B"] = 100.0 + 1e-9
    assert bk.trend_signal(closes, cash * 0, days, "2011-02").to_numpy().tolist() == [[False, True]]


# =========================================================================================================
# b) The cap by hand
# =========================================================================================================

def cap_example():
    days = sessions_of("2010-01", [1] * 10 + [2, 1, 3, 1])
    cash = pd.Series(0.001, index=days[1:])
    six = slice(9, 15)                                                         # November to January, in ``cash``
    cash.iloc[six] = [0.001, 0.002, 0.003, 0.004, 0.005, 0.006]
    a = np.zeros(len(cash))
    a[8] = 0.5                                                                 # October
    a[six] = cash.iloc[six].to_numpy() + [0.02, -0.02, 0.02, 0.02, -0.02, -0.02]
    return prices(np.column_stack([a, np.zeros(len(a))]), days, ["A", "B"]), cash, days


def test_cap_by_hand():
    closes, cash, days = cap_example()
    assert closes["A"].loc["2010-10-01"] == 150 and list(cash.index[[8, 9, 14]]) == list(utc("2010-10-01", "2010-11-01", "2011-01-03"))
    held = bk.trend_signal(closes, cash, days, "2011-02")
    assert held.to_numpy().tolist() == [[True, False]]
    cap = bk.volatility_cap(closes, cash, days, held)
    assert cap.factor.tolist() == pytest.approx([0.629940788348712], rel=0, abs=1e-14)
    assert cap.weights.to_numpy()[0] == pytest.approx([0.314970394174356, 0], rel=0, abs=1e-14)
    assert cap.volatility.tolist() == pytest.approx([0.01 * np.sqrt(252)], rel=1e-12)
    assert list(cap.weights.index) == list(utc("2011-02-01"))


def test_cap_without_volatility_or_without_markets_does_nothing():
    closes, cash, days = cap_example()
    index = utc("2011-02-01")
    for row, weights in (([False, True], [0, 0.5]), ([False, False], [0, 0])):
        cap = bk.volatility_cap(closes, cash * 0, days, pd.DataFrame([row], index=index, columns=["A", "B"]))
        assert cap.volatility.tolist() == [0.0] and cap.factor.tolist() == [1.0] and cap.weights.to_numpy().tolist() == [weights]


# =========================================================================================================
# c) Against a second version, on long invented markets
# =========================================================================================================

def long_market(seed, k=7, first="2001-01-01", last="2020-12-31"):
    """Uneven months, jumps, a changing rate, and calm and turbulent years shared by every market."""
    rng = np.random.default_rng(seed)
    days = pd.date_range(first, last, freq="B", tz="UTC")
    days = days[rng.random(len(days)) > 0.04]
    n = len(days) - 1
    regime = rng.integers(0, 4, n // 300 + 1).repeat(300)[:n]                  # changes every 300 sessions
    drift = np.array([0.0012, 0.0002, 0.0004, -0.0015])[regime]
    vol = np.array([0.004, 0.006, 0.013, 0.02])[regime]
    common = drift + vol * rng.standard_normal(n)
    own = rng.standard_t(5, (n, k)) * 0.004
    jumps = (rng.random((n, k)) < 0.004) * rng.normal(0, 0.05, (n, k))
    level = np.clip(3 + np.cumsum(rng.normal(0, 0.03, n)), 0, 8)
    cash = pd.Series(level / 100 * (days[1:] - days[:-1]).days.to_numpy() / 365, index=days[1:])
    return prices(np.exp(common[:, None] + own + jumps) - 1, days, [f"M{j}" for j in range(k)]), cash, days


def plain(closes, cash):
    return ([d.date() for d in closes.index], {d.date(): row for d, row in closes.to_dict("index").items()},
            {d.date(): float(c) for d, c in cash.items()})


LONG = [(1, 7), (2, 7), (3, 3), (4, 12), (5, 1)]


@pytest.mark.parametrize("seed, k", LONG)
def test_rule_agrees_with_the_second_version(seed, k):
    closes, cash, days = long_market(seed, k)
    held = bk.trend_signal(closes, cash, days, "2002-02")
    cap = bk.volatility_cap(closes, cash, days, held)
    other = rule(*plain(closes, cash), (2002, 2))
    assert [d.date() for d in held.index] == list(other) and len(other) == 227
    assert held.to_numpy().tolist() == [list(h.values()) for h, _, _ in other.values()]
    assert np.abs(cap.weights.to_numpy() - [list(w.values()) for _, w, _ in other.values()]).max() <= 1e-12
    assert np.abs(cap.volatility.to_numpy() - [v for _, _, v in other.values()]).max() <= 1e-12
    count = bk.count_changes(held, days[days >= held.index[0]])
    assert count.change_months == changes(h for h, _, _ in other.values())


def test_the_long_markets_cover_every_case():
    seen, lengths = [], set()
    for seed, k in LONG[:2]:
        closes, cash, days = long_market(seed, k)
        held = bk.trend_signal(closes, cash, days, "2002-02")
        factor = bk.volatility_cap(closes, cash, days, held).factor
        number = held.sum(axis=1)
        seen.append([(number == 0).any(), ((number > 0) & (number < k)).any(), (number == k).any(),
                     (factor < 1).any(), ((factor == 1) & (number > 0)).any()])
        lengths |= set(pd.Series(1, index=days).groupby([days.year, days.month]).sum())
        assert cash.nunique() > 1000
    assert np.all(seen) and len(lengths) >= 5


# =========================================================================================================
# d) Against the study (BK18)
# =========================================================================================================

def study_market(kind, index):
    """A world of the study as closes: 238 months of 21 sessions, after one flat month that gives the first close."""
    r, _ = pb.draw_world(kind, pb.world_rng(pb.WORLD_TYPES.index(kind), index, 1))      # root 1: not the study's
    days = sessions_of("2006-01", [21] * 239)
    closes = prices(np.vstack([np.zeros((20, 7)), r]), days, list("ABCDEFG"))
    return r, closes, pd.Series(0.0, index=days[1:]), days


@pytest.mark.parametrize("kind", ["S3", "N4", "S4", "N1"])
@pytest.mark.parametrize("index", [0, 1, 2])
def test_rule_and_count_agree_with_the_study(kind, index):
    r, closes, cash, days = study_market(kind, index)
    weights, held = pb.rule_weights(r)
    got = bk.trend_signal(closes, cash, days, "2007-02")
    assert (got.to_numpy() == held).all() and held.shape == (226, 7)
    cap = bk.volatility_cap(closes, cash, days, got)
    assert np.abs(cap.weights.to_numpy() - weights).max() <= 1e-12
    assert (cap.factor < 1).any() and (cap.factor == 1).any()
    assert bk.count_changes(got, days[days >= got.index[0]]).change_months == pb.switch_months(held)


# =========================================================================================================
# e) The real calendar with invented prices, and h) everything together
# =========================================================================================================

def e1_size():
    days = expected_sessions(pd.Timestamp("2006-02-28", tz="UTC"))
    rng = np.random.default_rng(5)
    closes = prices(rng.normal(0.0003, 0.012, (len(days) - 1, 7)), days, list("ABCDEFG"))
    return closes, pd.Series(0.0001, index=days[1:]), days


def test_the_real_calendar_gives_225_months():
    closes, cash, days = e1_size()
    held = bk.trend_signal(closes, cash, days, "2007-03")
    assert len(days) == 4971 and held.shape == (225, 7)
    assert [held.index[0], held.index[-1]] == list(utc("2007-03-01", "2025-11-03"))
    with pytest.raises(ValueError, match="not enough history: there is no session in 2006-01"):
        bk.trend_signal(closes, cash, days, "2007-02")


def test_rule_count_and_account_fit_together():
    closes, cash, days = e1_size()
    held = bk.trend_signal(closes, cash, days, "2007-03")
    always = pd.DataFrame(True, index=held.index, columns=held.columns)        # the basket with the cap and no signal
    graded = days[days >= held.index[0]]
    assert bk.count_changes(held, graded).years == bk.years_covered(graded)
    opens = closes.shift(1).loc[held.index] * 1.001
    for table in (held, always):
        weights = bk.volatility_cap(closes, cash, days, table).weights
        account = bk.run_account(closes, opens, cash, weights, days, rate=0.0034)
        assert list(account.returns.index) == list(graded) and list(account.paid.index) == list(held.index)


# =========================================================================================================
# f) No look-ahead (BK19)
# =========================================================================================================

def rows_until(closes, cash, days, g):
    held = bk.trend_signal(closes, cash, days, "2002-02")
    cap = bk.volatility_cap(closes, cash, days, held)
    return np.column_stack([held, cap.weights, cap.volatility, cap.factor])[:g + 1]


@pytest.mark.parametrize("g", [0, 1, 50, 120, 226])
def test_later_closes_and_cash_do_not_change_a_decision(g):
    closes, cash, days = long_market(1)
    base = rows_until(closes, cash, days, g)
    first = bk.trend_signal(closes, cash, days, "2002-02").index[g]            # first session after the decision
    rng = np.random.default_rng(g)
    later = days >= first
    changed, other = closes.copy(), cash.copy()
    changed.loc[later] = rng.uniform(1, 1000, (later.sum(), closes.shape[1]))
    other.loc[later[1:]] = rng.uniform(-0.01, 0.05, later.sum())
    assert (rows_until(changed, other, days, g) == base).all()
    if g < 226:                                                                # the change was not invisible
        assert not (rows_until(changed, other, days, 226) == rows_until(closes, cash, days, 226)).all()


def test_the_last_close_before_the_month_does_change_the_decision():
    closes, cash, days = signal_example()
    base = bk.trend_signal(closes, cash, days, "2011-02")
    closes.loc["2011-01-02", "A"] = 102.44
    assert base.to_numpy().tolist() == [[False, True]]
    assert bk.trend_signal(closes, cash, days, "2011-02").to_numpy().tolist() == [[True, True]]
    closes, cash, days = cap_example()
    held = bk.trend_signal(closes, cash, days, "2011-02")
    base = bk.volatility_cap(closes, cash, days, held).factor
    closes.loc["2011-01-03", "A"] *= 1.01
    assert bk.volatility_cap(closes, cash, days, held).factor.iloc[0] != base.iloc[0]


def test_no_function_of_the_rule_receives_opens_or_balances():
    names = {f: list(inspect.signature(f).parameters) for f in (bk.trend_signal, bk.volatility_cap, bk.count_changes)}
    assert names == {bk.trend_signal: ["closes", "cash", "sessions", "first"],
                     bk.volatility_cap: ["closes", "cash", "sessions", "held"], bk.count_changes: ["held", "graded"]}


# =========================================================================================================
# g) The count (BK10)
# =========================================================================================================

def count(rows, days=None):
    days = sessions_of("2001-01", [2] * len(rows)) if days is None else days
    first = days[~days.tz_localize(None).to_period("M").duplicated()]
    return bk.count_changes(pd.DataFrame(rows, index=first, columns=["A", "B"]), days)


@pytest.mark.parametrize("rows, expected", [
    ([[True, False], [True, False], [True, False]], 1),                        # enters in the first month
    ([[False, False], [False, False], [False, False]], 0),
    ([[True, False], [False, True], [False, True]], 2),                        # two changes in one month
    ([[False, False], [True, True], [False, False], [False, False]], 2),
    ([[True, True], [False, True], [True, True]], 3),
])
def test_count_by_hand(rows, expected):
    got = count(rows)
    assert got.change_months == expected and got.enough is False


def test_a_change_of_size_does_not_count():
    """The cap changes the weights of this market every month; the markets held never change."""
    closes, cash, days = long_market(1)
    held = pd.DataFrame(True, index=bk.trend_signal(closes, cash, days, "2002-02").index, columns=closes.columns)
    assert bk.volatility_cap(closes, cash, days, held).weights.nunique().min() > 50
    assert bk.count_changes(held, days[days >= held.index[0]]).change_months == 1


def ten_years(last="2010-12-29"):
    """From 2001-01-01; 2010-12-29 is day number 3,650 = 10 x 365."""
    days = sessions_of("2001-01", [1] * 120)
    return days.append(utc(last))


def alternating(n_changes, n_months=120):
    return [[m < n_changes and m % 2 == 0, False] if m < n_changes else [n_changes % 2 == 1, False] for m in range(n_months)]


@pytest.mark.parametrize("n, last, enough", [(29, "2010-12-29", False), (30, "2010-12-29", True), (31, "2010-12-29", True),
                                             (30, "2010-12-28", False)])
def test_the_minimums_of_pf8(n, last, enough):
    got = count(alternating(n), ten_years(last))
    assert got.change_months == n and got.enough is enough
    assert got.years == (10.0 if last == "2010-12-29" else 3649 / 365)


def test_the_count_returns_three_things_and_no_more():
    assert list(vars(count([[True, False]]))) == ["change_months", "years", "enough"]


# =========================================================================================================
# Refusals
# =========================================================================================================

def example():
    closes, cash, days = cap_example()
    return {"closes": closes, "cash": cash, "sessions": days}, pd.DataFrame([[True, False]], index=utc("2011-02-01"), columns=["A", "B"])


def refused(match, error=ValueError, **changes):
    """Both the signal and the cap refuse the same bad market."""
    args, held = example()
    args.update(changes)
    with pytest.raises(error, match=match):
        bk.trend_signal(**args, first="2011-02")
    with pytest.raises(error, match=match):
        bk.volatility_cap(**args, held=held)


def without(args, gone):
    days = args["sessions"].drop(gone)
    return {"closes": args["closes"].loc[days], "cash": args["cash"].loc[days[1:]], "sessions": days}


@pytest.mark.parametrize("value", [np.nan, np.inf, 0.0, -1.0])
def test_refuses_a_bad_price(value):
    closes = example()[0]["closes"]
    closes.iloc[3, 1] = value
    refused("a price is missing, not finite or not above 0", closes=closes)


@pytest.mark.parametrize("value", [np.nan, np.inf])
def test_refuses_a_bad_cash_return(value):
    cash = example()[0]["cash"]
    cash.iloc[3] = value
    refused("cash: a return is not finite", cash=cash)


def test_refuses_bad_dates():
    args, _ = example()
    days = args["sessions"]
    refused("sorted and unique", sessions=days[::-1])
    refused("00:00 UTC", sessions=days + pd.Timedelta(hours=1))
    refused("no time zone", sessions=days.tz_localize(None))
    refused("closes: not the expected dates .1 missing", closes=args["closes"].drop(days[4]))
    refused("cash: not the expected dates .1 missing", cash=args["cash"].drop(days[4]))
    refused("development", HoldoutViolation, sessions=days.append(utc("2025-12-01")))
    refused("only once", closes=args["closes"].set_axis(["A", "A"], axis=1))


def test_refuses_a_month_without_sessions():
    args, _ = example()
    refused("a month between the first and the last one has no session", **without(args, utc("2010-12-01")))


def test_the_signal_refuses_a_missing_month_that_the_cap_does_not_need():
    args, held = example()
    short = without(args, utc("2010-05-01"))
    with pytest.raises(ValueError, match="a month between the first and the last one has no session"):
        bk.trend_signal(**short, first="2011-02")
    assert bk.volatility_cap(**short, held=held).factor.iloc[0] < 1


def test_refuses_too_little_history():
    args, held = example()
    with pytest.raises(ValueError, match="not enough history: there is no session in 2010-01"):
        bk.trend_signal(**without(args, utc("2010-01-01")), first="2011-02")
    until_october = args["sessions"][args["sessions"] < pd.Timestamp("2010-11-01", tz="UTC")]
    bk.volatility_cap(**without(args, until_october[:-1]), held=held)          # October gives the close before
    with pytest.raises(ValueError, match="not enough history: there is no session in 2010-10"):
        bk.volatility_cap(**without(args, until_october), held=held)


def test_refuses_a_first_month_after_the_sessions():
    args, held = example()
    with pytest.raises(ValueError, match="no session in the first graded month, 2011-03"):
        bk.trend_signal(**args, first="2011-03")
    with pytest.raises(ValueError, match="no session in the first graded month, 2011-03"):
        bk.volatility_cap(**args, held=held.set_axis(utc("2011-03-01")))


def test_refuses_a_table_of_other_markets_or_dates():
    args, held = example()
    for other in (held[["B", "A"]], held[["A"]], held.set_axis(["A", "C"], axis=1)):
        with pytest.raises(ValueError, match="same markets in the same order"):
            bk.volatility_cap(**args, held=other)
    with pytest.raises(ValueError, match="held: not the expected dates"):
        bk.volatility_cap(**args, held=held.set_axis(utc("2011-02-02")))
    with pytest.raises(ValueError, match="held: not the expected dates"):
        bk.count_changes(held, utc("2011-02-01", "2011-03-01"))                # March has no row
    with pytest.raises(ValueError, match="a month between the first and the last one has no session"):
        bk.count_changes(pd.concat([held, held.set_axis(utc("2011-04-01"))]), utc("2011-02-01", "2011-04-01"))


@pytest.mark.parametrize("dtype", [int, float, object])
def test_refuses_a_table_that_is_not_true_or_false(dtype):
    args, held = example()
    with pytest.raises(ValueError, match="true or false"):
        bk.volatility_cap(**args, held=held.astype(dtype))
    with pytest.raises(ValueError, match="true or false"):
        bk.count_changes(held.astype(dtype), utc("2011-02-01"))
    for name in held.columns:                                                  # one wrong column is enough
        one_wrong = held.astype({name: dtype})
        assert sorted(one_wrong.dtypes == bool) == [False, True]
        with pytest.raises(ValueError, match="true or false"):
            bk.volatility_cap(**args, held=one_wrong)
        with pytest.raises(ValueError, match="true or false"):
            bk.count_changes(one_wrong, utc("2011-02-01"))
