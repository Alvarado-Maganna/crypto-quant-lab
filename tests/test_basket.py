"""Tests of ``src/basket.py`` (Phase 8 M2, part 1: BK1-BK8 and the whole-account part of BK18). Invented data only.

The engine is compared with numbers worked out by hand, with a second ledger that shares no code with it
(``tests/basket_ledger.py``) and with the study of Phase 8 M0a in the one market where both rules are the same.
"""
from fractions import Fraction as F

import numpy as np
import pandas as pd
import pytest

from basket_ledger import interest_of, ledger
from src import basket as bk
from src import portfolio_bar as pb
from src.metrics import sharpe
from src.validation import HoldoutViolation


def utc(*days):
    return pd.DatetimeIndex(days, tz="UTC")


# =========================================================================================================
# a) The example by hand
# =========================================================================================================

HAND_DAYS = utc("2007-02-28", "2007-03-01", "2007-03-02", "2007-04-02", "2007-04-03")
HAND_TRADES = HAND_DAYS[[1, 3]]
HAND_BALANCES = {1: [998.410779702970, 1003.528249733911, 991.442615398410, 1022.606620907171],
                 2: [990.866113861386, 995.944912834158, 976.310795348962, 1006.999162514107]}
HAND_PAID = [F(3, 400), F(22590193, 2932038600)]


def hand():
    """Keyword arguments of ``run_account`` for the example, without the cost."""
    return {"closes": pd.DataFrame({"A": [100.0, 102, 104, 110, 99], "B": [50.0, 50, 49, 48, 51]}, index=HAND_DAYS),
            "opens": pd.DataFrame({"A": [101.0, 105], "B": [50.0, 49]}, index=HAND_TRADES),
            "cash": pd.Series([0.001, 0.001, 0.004, 0.001], index=HAND_DAYS[1:]),
            "weights": pd.DataFrame({"A": [0.5, 0.0], "B": [0.25, 0.5]}, index=HAND_TRADES),
            "sessions": HAND_DAYS}


def hand_ledger(cost):
    """The same example in the second ledger, with exact fractions."""
    days = [d.date() for d in HAND_DAYS]
    closes = dict(zip(days, [{"A": a, "B": b} for a, b in ((100, 50), (102, 50), (104, 49), (110, 48), (99, 51))]))
    opens = {days[1]: {"A": 101, "B": 50}, days[3]: {"A": 105, "B": 49}}
    interest = dict(zip(days[1:], [F(1, 1000), F(1, 1000), F(4, 1000), F(1, 1000)]))
    weights = {days[1]: {"A": F(1, 2), "B": F(1, 4)}, days[3]: {"A": F(0), "B": F(1, 2)}}
    return ledger(days, closes, opens, interest, weights, cost=cost, start=F(1000))


@pytest.mark.parametrize("scale", [1, 2])
def test_hand_example_in_the_engine(scale):
    acc = bk.run_account(**hand(), rate=0.01 * scale)
    assert list(acc.balances.index) == list(HAND_DAYS)
    assert acc.balances.iloc[0] == 1000.0
    assert acc.balances.iloc[1:].to_numpy() == pytest.approx(HAND_BALANCES[scale], rel=0, abs=1e-11)
    assert acc.paid.to_numpy() == pytest.approx([float(scale * f) for f in HAND_PAID], rel=1e-14)
    assert list(acc.paid.index) == list(HAND_TRADES)


@pytest.mark.parametrize("scale", [1, 2])
def test_hand_example_in_the_second_ledger(scale):
    balances, paid = hand_ledger(F(scale, 100))
    assert [float(b) for b in balances.values()] == pytest.approx(HAND_BALANCES[scale], rel=0, abs=1e-11)
    assert list(paid.values()) == [scale * f for f in HAND_PAID]               # exact


def test_hand_example_returns_and_drifted_weights():
    acc = bk.run_account(**hand(), rate=0.01)
    b = np.array([1000.0] + HAND_BALANCES[1])
    assert acc.returns.to_numpy() == pytest.approx(b[1:] / b[:-1] - 1, abs=1e-14)
    assert acc.excess.to_numpy() == pytest.approx(b[1:] / b[:-1] - 1 - [0.001, 0.001, 0.004, 0.001], abs=1e-14)
    # Second open, in units of what was left after the first cost: A = 0.5 x 105/101, B = 0.25 x 49/50,
    # cash = 0.25 x 1.001 (March 2) x 1.004 (April 2)
    parts = np.array([0.5 * 105 / 101, 0.25 * 49 / 50, 0.25 * 1.001 * 1.004])
    assert acc.drifted.to_numpy() == pytest.approx(np.array([[0, 0], (parts / parts.sum())[:2]]), abs=1e-15)
    assert list(acc.drifted.columns) == ["A", "B"] and list(acc.drifted.index) == list(HAND_TRADES)


# =========================================================================================================
# b) Engine against the second ledger, on long invented markets
# =========================================================================================================

def invented(seed, k, first="2001-01-01", last="2020-12-31", warmup=3):
    """A market with gaps at the open, holidays, a rate that changes and has days without a value, random weights."""
    rng = np.random.default_rng(seed)
    days = pd.date_range(first, last, freq="B", tz="UTC")
    days = days[rng.random(len(days)) > 0.04]                                  # invented holidays: uneven months
    names = [f"M{j}" for j in range(k)]
    gap = rng.standard_t(5, (len(days), k)) * 0.004
    inside = rng.standard_t(5, (len(days), k)) * 0.008 + 0.0002
    close = 100 * np.exp(np.cumsum(gap + inside, axis=0))
    open_ = close * np.exp(-inside)
    month = days.year * 12 + days.month
    starts = np.flatnonzero(np.diff(month, prepend=0))[warmup:]
    raw = rng.random((len(starts), k)) * (rng.random((len(starts), k)) < 0.6)
    total = raw.sum(axis=1, keepdims=True)
    invested = np.where(rng.random((len(starts), 1)) < 0.3, 1.0, rng.random((len(starts), 1)))      # some months: no cash
    w = np.divide(raw, total, out=np.zeros_like(raw), where=total > 0) * invested
    calendar = pd.date_range(days[0] - pd.Timedelta(days=4), days[-1], freq="D", tz="UTC")
    rate = pd.Series(np.clip(3 + np.cumsum(rng.normal(0, 0.05, len(calendar))), 0, 8), index=calendar)
    rate[(calendar.day_of_week >= 5) | (rng.random(len(calendar)) < 0.02)] = np.nan
    rate.iloc[0] = 3.0
    return {"closes": pd.DataFrame(close, index=days, columns=names),
            "opens": pd.DataFrame(open_[starts], index=days[starts], columns=names),
            "weights": pd.DataFrame(w, index=days[starts], columns=names), "sessions": days}, rate


def in_the_ledger(args, rate, **pay):
    """The same inputs in the second ledger, which works out the interest by itself from the published rate."""
    days = [d.date() for d in args["sessions"]]
    published = {d.date(): float(v) for d, v in rate.items() if v == v}
    interest = {b: interest_of(a, b, published) for a, b in zip(days[:-1], days[1:])}
    rows = {name: {d.date(): row for d, row in args[name].to_dict("index").items()} for name in ("closes", "opens", "weights")}
    return ledger(days, rows["closes"], rows["opens"], interest, rows["weights"], **pay)


MARKETS = [(1, 1, 0.0034), (2, 3, 0.0034), (3, 7, 0.0034), (4, 7, 0.0068), (5, 7, 0.0), (6, 12, 0.02)]


def test_the_invented_markets_are_not_trivial():
    args, rate = invented(3, 7)
    per_month = pd.Series(1, index=args["sessions"]).groupby([args["sessions"].year, args["sessions"].month]).sum()
    assert per_month.nunique() >= 5 and len(args["weights"]) == 237
    before = args["closes"].shift(1).loc[args["opens"].index]
    assert (abs(args["opens"] / before - 1) > 1e-6).all().all()                # gaps at every open
    assert rate.isna().any() and rate.nunique() > 1000
    w = args["weights"]
    assert (w == 0).any().any() and np.isclose(w.sum(axis=1), 1).any() and (w.sum(axis=1) < 0.9).any()


@pytest.mark.parametrize("seed, k, cost", MARKETS)
def test_engine_agrees_with_the_second_ledger(seed, k, cost):
    args, rate = invented(seed, k)
    acc = bk.run_account(**args, cash=bk.cash_returns(rate, args["sessions"]), rate=cost)
    balances, paid = in_the_ledger(args, rate, cost=cost)
    assert [d.date() for d in acc.balances.index[1:]] == list(balances)
    assert acc.balances.iloc[1:].to_numpy() == pytest.approx(list(balances.values()), rel=1e-9, abs=0)
    assert acc.paid.to_numpy() == pytest.approx(list(paid.values()), rel=1e-9, abs=1e-15)


def test_engine_agrees_with_the_second_ledger_when_it_pays_a_list():
    args, rate = invented(7, 7)
    trades = args["weights"].index
    fractions = pd.Series(np.random.default_rng(0).random(len(trades)) * 0.01, index=trades)
    acc = bk.run_account(**args, cash=bk.cash_returns(rate, args["sessions"]), fractions=fractions)
    balances, _ = in_the_ledger(args, rate, fees={d.date(): f for d, f in fractions.items()})
    assert acc.balances.iloc[1:].to_numpy() == pytest.approx(list(balances.values()), rel=1e-9, abs=0)
    assert (acc.paid == fractions).all()


# =========================================================================================================
# c) Bridge with the study (BK18, whole account)
# =========================================================================================================

def bridge(n_months=60):
    """Months of 21 sessions; prices move only in the first one, from an open equal to the last close."""
    rng = np.random.default_rng(11)
    months = pd.period_range("2010-01", periods=n_months + 1, freq="M")
    days = pd.DatetimeIndex([m.start_time + pd.Timedelta(days=d) for m in months for d in range(21)], tz="UTC")
    r = np.zeros((n_months * 21, 7))
    r[::21] = rng.normal(0.004, 0.05, (n_months, 7))
    close = 100 * np.cumprod(np.vstack([np.ones((21, 7)), 1 + r]), axis=0)
    starts = np.arange(21, len(days), 21)
    w = rng.random((n_months, 7)) * (rng.random((n_months, 7)) < 0.7) / 7
    names = list("ABCDEFG")
    args = {"closes": pd.DataFrame(close, index=days, columns=names),
            "opens": pd.DataFrame(close[starts - 1], index=days[starts], columns=names),
            "cash": pd.Series(0.0, index=days[1:]),
            "weights": pd.DataFrame(w, index=days[starts], columns=names), "sessions": days}
    return args, w, r


def test_bridge_with_the_study():
    args, w, r = bridge()
    acc = bk.run_account(**args, rate=0.0)
    study = pb.daily_returns(w, r, np.zeros(len(w)))
    assert np.abs(study).max() > 0.01
    assert np.abs(acc.excess.to_numpy() - study).max() <= 1e-12


# =========================================================================================================
# d) Properties
# =========================================================================================================

def with_cash(seed=3, k=7):
    args, rate = invented(seed, k)
    return {**args, "cash": bk.cash_returns(rate, args["sessions"])}


def test_fractions_at_double_cost_are_double():
    args = with_cash()
    one, two = bk.run_account(**args, rate=0.0034), bk.run_account(**args, rate=0.0068)
    assert (one.paid > 0).all()
    assert two.paid.to_numpy() == pytest.approx(2 * one.paid.to_numpy(), rel=1e-12)
    assert two.drifted.to_numpy() == pytest.approx(one.drifted.to_numpy(), abs=1e-14)
    assert two.balances.iloc[-1] < one.balances.iloc[-1]


def test_paying_by_rate_or_by_the_list_of_its_fractions_is_the_same_account():
    args = with_cash()
    by_rate = bk.run_account(**args, rate=0.0034)
    by_list = bk.run_account(**args, fractions=by_rate.paid)
    assert (by_rate.balances == by_list.balances).all() and (by_rate.drifted == by_list.drifted).all().all()


def test_all_in_cash_has_no_excess_and_no_sharpe():
    args = with_cash()
    acc = bk.run_account(**{**args, "weights": args["weights"] * 0}, rate=0.0034)
    assert np.abs(acc.excess).max() < 1e-15 and (acc.paid == 0).all()
    assert acc.balances.iloc[-1] == pytest.approx(1000 * (1 + args["cash"].loc[acc.returns.index]).prod(), rel=1e-12)
    with pytest.raises(ValueError, match="undefined"):
        bk.excess_sharpe(acc.excess)


@pytest.mark.parametrize("which", ["close", "open"])
def test_a_later_price_changes_no_earlier_balance(which):
    args = with_cash()
    base = bk.run_account(**args, rate=0.0034).balances
    trade = args["opens"].index[100]
    if which == "open":
        day = trade
        opens = args["opens"].copy()
        opens.loc[day] *= 1.3
        changed = bk.run_account(**{**args, "opens": opens}, rate=0.0034).balances
    else:
        day = args["sessions"][args["sessions"].get_loc(trade) + 7]            # in the middle of a month
        closes = args["closes"].copy()
        closes.loc[day] *= 1.3
        changed = bk.run_account(**{**args, "closes": closes}, rate=0.0034).balances
    assert (base[base.index < day] == changed[changed.index < day]).all()
    assert base[day] != changed[day]


def test_rows_before_the_last_close_do_not_matter():
    args = with_cash()
    base = bk.run_account(**args, rate=0.0034).balances
    cut = args["sessions"][args["sessions"] >= base.index[0]]
    short = {**args, "sessions": cut, "closes": args["closes"].loc[cut], "cash": args["cash"].loc[cut[1:]]}
    assert (bk.run_account(**short, rate=0.0034).balances == base).all()


# =========================================================================================================
# e) Refusals of BK3
# =========================================================================================================

def refused(match, error=ValueError, pay=None, **changes):
    args = {**hand(), **changes}
    with pytest.raises(error, match=match):
        bk.run_account(**args, **({"rate": 0.01} if pay is None else pay))


def put(name, row, column, value):
    table = hand()[name].astype(float)
    if column is None:
        table.iloc[row] = value
    else:
        table.iloc[row, column] = value
    return {name: table}


def redate(name, index):
    table = hand()[name].copy()
    table.index = index
    return {name: table}


@pytest.mark.parametrize("name", ["closes", "opens"])
@pytest.mark.parametrize("value", [np.nan, np.inf, 0.0, -1.0])
def test_refuses_a_bad_price(name, value):
    refused("a price is missing, not finite or not above 0", **put(name, 1, 1, value))


@pytest.mark.parametrize("value", [np.nan, np.inf, -np.inf])
def test_refuses_a_cash_return_that_is_not_finite(value):
    refused("cash: a return is not finite", **put("cash", 2, None, value))


@pytest.mark.parametrize("name", ["closes", "opens", "cash", "weights", "sessions"])
@pytest.mark.parametrize("bad, match", [("hour", "00:00 UTC"), ("order", "sorted and unique"), ("twice", "sorted and unique"),
                                        ("no zone", "no time zone"), ("other zone", "00:00 UTC")])
def test_refuses_bad_dates(name, bad, match):
    index = hand()[name] if name == "sessions" else hand()[name].index
    index = {"hour": lambda: index[:-1].append(index[-1:] + pd.Timedelta(hours=16)),
             "order": lambda: index[::-1],
             "twice": lambda: index[:-1].append(index[-2:-1]),
             "no zone": lambda: index.tz_localize(None),
             "other zone": lambda: index.tz_localize(None).tz_localize("America/New_York")}[bad]()
    refused(match, **({"sessions": index} if name == "sessions" else redate(name, index)))


def test_refuses_a_missing_date():
    refused("a date is missing", **redate("closes", HAND_DAYS[:-1].append(pd.DatetimeIndex([pd.NaT], tz="UTC"))))


@pytest.mark.parametrize("name", ["closes", "cash"])
def test_refuses_sessions_that_are_not_the_expected_ones(name):
    table = hand()[name]
    refused(f"{name}: not the expected dates .1 missing", **{name: table.drop(HAND_DAYS[2])})
    refused(f"{name}: not the expected dates .1 missing.*1 not expected",
            **redate(name, table.index.where(table.index != HAND_DAYS[2], HAND_DAYS[2] + pd.Timedelta(days=1))))


def test_refuses_an_unexpected_session():
    extra = HAND_DAYS.insert(3, pd.Timestamp("2007-03-05", tz="UTC"))
    closes = hand()["closes"].reindex(extra).ffill()
    refused("closes: not the expected dates .0 missing.*1 not expected", closes=closes)


def test_refuses_a_cash_return_for_the_first_session():
    refused("cash: not the expected dates", cash=pd.Series(0.001, index=HAND_DAYS))


@pytest.mark.parametrize("name", ["closes", "opens", "cash", "weights", "sessions", "fractions"])
@pytest.mark.parametrize("day", ["2025-12-01", "2026-12-01"])
def test_refuses_a_date_after_development(name, day):
    late = utc(day)
    if name == "sessions":
        return refused("development|holdout", HoldoutViolation, sessions=HAND_DAYS.append(late))
    if name == "fractions":
        fractions = pd.Series([0.01, 0.01], index=HAND_TRADES[:1].append(late))
        return refused("development|holdout", HoldoutViolation, pay={"fractions": fractions})
    refused("development|holdout", HoldoutViolation, **redate(name, hand()[name].index[:-1].append(late)))


def test_the_last_day_of_development_is_accepted():
    days = utc("2025-10-31", "2025-11-03", "2025-11-30")
    acc = bk.run_account(pd.DataFrame({"A": [1.0, 1, 2]}, index=days), pd.DataFrame({"A": [1.0]}, index=days[1:2]),
                         pd.Series(0.0, index=days[1:]), pd.DataFrame({"A": [1.0]}, index=days[1:2]), days, rate=0.0)
    assert acc.balances.iloc[-1] == 2000


def three_months():
    """The example with one more month, so that a month in the middle can be taken out."""
    days = HAND_DAYS.append(utc("2007-05-01"))
    a = hand()
    trades = days[[1, 3, 5]]
    return {"closes": pd.concat([a["closes"], pd.DataFrame({"A": [100.0], "B": [52.0]}, index=days[-1:])]),
            "opens": pd.DataFrame({"A": [101.0, 105, 99], "B": [50.0, 49, 51]}, index=trades),
            "cash": pd.Series(0.001, index=days[1:]),
            "weights": pd.DataFrame({"A": [0.5, 0.0, 0.2], "B": [0.25, 0.5, 0.2]}, index=trades), "sessions": days}


@pytest.mark.parametrize("name", ["opens", "weights"])
@pytest.mark.parametrize("gone", [1, 2])
def test_refuses_a_graded_month_without_its_row(name, gone):
    """In the middle, or the last month of the sessions."""
    args = three_months()
    bk.run_account(**args, rate=0.01)
    refused(f"{name}: not the expected dates .1 missing", **{**args, name: args[name].drop(args[name].index[gone])})


def test_refuses_a_graded_month_without_sessions():
    args = three_months()
    keep = [0, 1, 2, 5]                                                        # no session in April
    days = args["sessions"][keep]
    trades = days[[1, 3]]
    refused("has no session", sessions=days, closes=args["closes"].loc[days], cash=args["cash"].loc[days[1:]],
            opens=args["opens"].loc[trades], weights=args["weights"].loc[trades])


@pytest.mark.parametrize("name", ["opens", "weights"])
def test_refuses_a_row_that_is_not_the_first_session_of_its_month(name):
    """An open that the audit did not resolve has no way in (BK2)."""
    refused(f"{name}: not the expected dates", **redate(name, HAND_DAYS[[1, 4]]))


def test_refuses_an_account_without_a_session_before():
    a = hand()
    cut = HAND_DAYS[1:]
    refused("no session before the first graded one", sessions=cut, closes=a["closes"].loc[cut], cash=a["cash"].loc[cut[1:]])


def test_refuses_empty_tables():
    refused("weights: no dates", weights=hand()["weights"].iloc[:0])


@pytest.mark.parametrize("value", [np.nan, np.inf, -0.01, 1.01])
def test_refuses_a_bad_weight(value):
    refused("not finite or is outside 0 to 1", **put("weights", 1, 0, value))


def test_refuses_weights_above_one_with_the_tolerance_of_bk3():
    refused("sums to more than 1", **put("weights", 1, 0, 0.5 + 1e-11))
    bk.run_account(**{**hand(), **put("weights", 1, 0, 0.5 + 1e-13)}, rate=0.01)


@pytest.mark.parametrize("name", ["closes", "opens", "weights"])
def test_refuses_markets_in_another_order(name):
    refused("same markets in the same order", **{name: hand()[name][["B", "A"]]})


def test_refuses_no_market_or_a_market_twice():
    a = hand()
    tables = ("closes", "opens", "weights")
    refused("at least one market", **{n: a[n][[]] for n in tables})
    refused("at least one market", **{n: a[n][["A", "A"]] for n in tables})


def test_refuses_two_ways_to_pay_or_none():
    fractions = pd.Series([0.01, 0.01], index=HAND_TRADES)
    refused("only one", pay={"rate": 0.01, "fractions": fractions})
    refused("only one", pay={})


@pytest.mark.parametrize("rate", [np.nan, np.inf, -0.01])
def test_refuses_a_bad_cost_rate(rate):
    refused("rate: it must be finite", pay={"rate": rate})


@pytest.mark.parametrize("value", [np.nan, np.inf, -0.01, 1.0])
def test_refuses_a_bad_fraction(value):
    refused("not between 0 and 1", pay={"fractions": pd.Series([0.01, value], index=HAND_TRADES)})


def test_refuses_fractions_of_other_months():
    refused("fractions: not the expected dates", pay={"fractions": pd.Series([0.01], index=HAND_TRADES[:1])})


# =========================================================================================================
# BK6: cash
# =========================================================================================================

# 2020-01-02 is a Thursday. The 6th has no value; the 8th is not a session.
RATE = pd.Series([5.0, 1.0, 2.0, np.nan, 3.0, 4.0, 6.0],
                 index=utc("2019-12-31", "2020-01-02", "2020-01-03", "2020-01-06", "2020-01-07", "2020-01-08", "2020-01-09"))


def test_cash_over_a_weekend_and_a_day_without_a_value():
    days = utc("2020-01-02", "2020-01-03", "2020-01-06", "2020-01-07", "2020-01-09")
    got = bk.cash_returns(RATE, days)
    assert list(got.index) == list(days[1:])
    expected = [1.0 * 1,       # Friday: Thursday's value, 1 day
                2.0 * 3,       # Monday: Friday's value, 3 calendar days
                2.0 * 1,       # Tuesday: Monday was not published, so Friday's value again
                3.0 * 2]       # Thursday: Tuesday's value (that of the 8th is later than the session before), 2 days
    assert got.to_numpy() == pytest.approx(np.array(expected) / 100 / 365, rel=1e-14)


def test_cash_uses_a_value_published_on_a_day_without_session():
    days = utc("2020-01-07", "2020-01-09", "2020-01-10")
    rate = RATE.drop(utc("2020-01-09"))                                        # the last one before the 9th is the 8th
    assert bk.cash_returns(rate, days).iloc[1] == pytest.approx(4.0 / 100 / 365, rel=1e-14)


def test_cash_refuses_a_value_older_than_5_days():
    one = pd.Series([1.0], index=utc("2020-01-02"))
    ok = utc("2020-01-07", "2020-01-20")                                       # 5 days old at the session before
    assert bk.cash_returns(one, ok).iloc[0] == pytest.approx(1.0 / 100 * 13 / 365, rel=1e-14)
    with pytest.raises(ValueError, match="more than 5 calendar days old on 2020-01-08"):
        bk.cash_returns(one, utc("2020-01-08", "2020-01-09"))


def test_cash_refuses_a_session_before_the_first_value():
    with pytest.raises(ValueError, match="no value on or before 2019-12-30"):
        bk.cash_returns(RATE, utc("2019-12-30", "2020-01-02"))
    with pytest.raises(ValueError, match="no value on or before"):
        bk.cash_returns(RATE * np.nan, utc("2020-01-02", "2020-01-03"))


@pytest.mark.parametrize("value", [np.inf, -np.inf])
def test_cash_refuses_a_rate_that_is_not_finite(value):
    bad = RATE.copy()
    bad.iloc[1] = value
    with pytest.raises(ValueError, match="not finite"):
        bk.cash_returns(bad, utc("2020-01-02", "2020-01-03"))


def test_cash_refuses_bad_dates():
    days = utc("2020-01-02", "2020-01-03")
    with pytest.raises(ValueError, match="rate: .*sorted and unique"):
        bk.cash_returns(RATE[::-1], days)
    with pytest.raises(ValueError, match="sessions: .*00:00 UTC"):
        bk.cash_returns(RATE, days + pd.Timedelta(hours=1))
    with pytest.raises(HoldoutViolation):
        bk.cash_returns(pd.concat([RATE, pd.Series([1.0], index=utc("2025-12-01"))]), days)
    with pytest.raises(HoldoutViolation):
        bk.cash_returns(RATE, utc("2025-11-28", "2025-12-01"))


# =========================================================================================================
# BK8: metrics
# =========================================================================================================

def test_excess_sharpe_uses_ddof_1_and_252_days():
    x = pd.Series([0.01, -0.02, 0.03, 0.0])
    mean, sd = 0.005, np.sqrt((0.005 ** 2 + 0.025 ** 2 + 0.025 ** 2 + 0.005 ** 2) / 3)
    assert bk.excess_sharpe(x) == pytest.approx(mean / sd * np.sqrt(252), rel=1e-12)
    assert bk.excess_sharpe(x) == sharpe(x, 252)


def test_excess_sharpe_refuses_missing_or_constant_returns():
    with pytest.raises(ValueError, match="not finite"):
        bk.excess_sharpe(pd.Series([0.01, np.nan, 0.02]))
    with pytest.raises(ValueError, match="undefined"):
        bk.excess_sharpe(pd.Series([0.0, 0.0, 0.0]))


def test_only_rounding_noise_is_taken_as_a_deviation_of_0():
    """Returns m + a and m - a: the deviation is a x sqrt(4 / 3). SIGMA_ZERO is 1e-12."""
    def returns(a):
        return pd.Series([3 * a, a, 3 * a, a])                                 # m = 2a
    assert bk.excess_sharpe(returns(2e-12)) == pytest.approx(2 / np.sqrt(4 / 3) * np.sqrt(252), rel=1e-9)
    with pytest.raises(ValueError, match="undefined"):
        bk.excess_sharpe(returns(5e-13))


def test_worst_drawdown_includes_the_starting_balance_and_the_interest():
    days = utc("2007-02-28", "2007-03-01", "2007-03-02")
    acc = bk.run_account(pd.DataFrame({"A": [100.0, 80, 90]}, index=days), pd.DataFrame({"A": [100.0]}, index=days[1:2]),
                         pd.Series([0.01, 0.01], index=days[1:]), pd.DataFrame({"A": [0.5]}, index=days[1:2]), days, rate=0.0)
    # 1,000 earns 1 % before the open (1,010); half falls 20 %: 505 x 0.8 + 505 = 909. The peak is the first 1,000.
    assert acc.balances.to_numpy() == pytest.approx([1000, 909, 505 * 0.9 + 505 * 1.01])
    assert bk.worst_drawdown(acc) == pytest.approx(-0.091)


def test_years_covered_counts_both_ends():
    assert bk.years_covered(utc("2007-03-01", "2007-06-01", "2008-02-28")) == 1.0
    assert bk.years_covered(HAND_DAYS[1:]) == 34 / 365
