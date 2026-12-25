"""Rules A3 to A10 of the Phase 8 M1 audit, on invented data (``experiments/phase-8-m1-audit-rules.md``), and
its addenda 1 (B1 to B3), 2 (D1 to D3), 3 (E1 and E2) and 4 (F1 to F4). The numbers of B3 are in the names or the docstrings of their tests.

Each planted error of A11 has its own test, and ``test_healthy_*`` shows that the same data without it passes. The two errors
of A11 that belong to the download (a late row and a late price) are in ``test_phase8_m1_download.py``.
"""
import datetime as dt
import json
import re

import numpy as np
import pandas as pd
import pytest

from fund_fakes import (NAMES, NO_RECORD, OWNER, SESSIONS, SPLIT_DAY, WHO, NoNetwork, agreeing_record, issuer_entry, loop_adjusted,
                        make_fund, make_rate, make_volatile_fund, ts)
from src import fund_audit as fa

BASE = {f: make_fund(f) for f in fa.FUNDS}


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    guard = NoNetwork(monkeypatch)
    yield guard
    assert not guard.tries, "something tried to use the network"


def fresh(fund="EFA"):
    b = BASE[fund]
    return {"tiingo": b["tiingo"].copy(), "yahoo": b["yahoo"].copy(), "yahoo_events": dict(b["yahoo_events"]),
            "adjusted": b["adjusted"].copy(), "events": dict(b["events"])}


def issuer(fund, years=None):
    return [issuer_entry(fund, y, BASE[fund]["events"]) for y in years or fa.issuer_years(fund)]


def scaled(d):
    return fa.scaled_adjusted_close(d["adjusted"].reindex(d["tiingo"].index))


def track_of(d):
    """The check of A3 with the closes and events of Tiingo."""
    t = d["tiingo"]
    return fa.Track(t["close"], scaled(d), fa.table_events(t)[0], t.index)


def run(d, fund="EFA", steps=True, name=None, ticker=None, **res):
    """``steps=False``: the source agrees with our adjustment on every day. An event without a cause gets the usual one."""
    res.setdefault("issuer_years", agreeing_record(fund, d["tiingo"], res.get("events", [])))
    res["events"] = [{"cause": "sources differ"} | e for e in res.get("events", [])]
    one = d["tiingo"][~d["tiingo"].index.duplicated()]
    adjusted = scaled(d) if steps else fa.scaled_adjusted_close(loop_adjusted(one["close"], fa.table_events(one)[0]))
    result, prices, _ = fa.audit_fund(fund, d["tiingo"], d["yahoo"], d["yahoo_events"], ticker=ticker or fund,
                                   name=name or NAMES[fund], adjusted=adjusted, resolutions=fa.read_resolutions(res),
                                   sessions=SESSIONS)
    return result, prices


D = SESSIONS[2000]                                      # an ordinary day, neither first nor last of its month


def what(result, kind="event"):
    return {x["date"] for x in result["doubtful"] if x["what"] == kind}


# --- healthy versions ---------------------------------------------------------------------------------

@pytest.mark.parametrize("fund", fa.FUNDS)
def test_healthy_fund_passes(fund):
    result, prices = run(fresh(fund), fund)
    assert result["passes"], (result["failures"], result["doubtful"])
    assert result["close_disagreements"] == result["open_disagreements"] == result["open_disagreements_other_days"] == 0
    assert result["adjusted_close_steps"] == 0 and not result["replaced_days"]
    ours = prices["close"] * prices["factor"]
    np.testing.assert_allclose(ours, BASE[fund]["adjusted"] / 0.97, rtol=1e-12)


# --- A3 -----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("dividend, split, g", [(1.0, 1.0, 0.99), (0.0, 2.0, 0.5), (0.50, 2.0, 0.495)])
def test_event_factor_by_hand(dividend, split, g):
    assert fa.event_factor(dividend, split, 100.0) == pytest.approx(g, abs=1e-15)


def test_factor_is_the_product_of_later_events_and_is_shared_by_open_and_close():
    days = SESSIONS[:5]
    close = pd.Series([100.0, 100.0, 50.0, 50.0, 50.0], index=days)
    events = {days[1]: (1.0, 1.0), days[2]: (0.0, 2.0), days[0]: (5.0, 1.0)}     # the first day has no day before
    f = fa.adjustment_factors(close, events)
    assert list(f) == pytest.approx([0.99 * 0.5, 0.5, 1.0, 1.0, 1.0], abs=1e-15)


def test_open_and_close_of_a_day_carry_the_same_factor():
    """The day before a dividend: adjusted open / raw open = adjusted close / raw close = g (PF4)."""
    d = fresh()
    result, prices = run(d)
    ex = max(x for x, (v, _) in d["events"].items() if v)
    before = prices.index[prices.index.get_loc(ex) - 1]
    row = prices.loc[before]
    g = 1 - d["events"][ex][0] / row["close"]
    adjusted_open, adjusted_close = row["open"] * row["factor"], row["close"] * row["factor"]
    assert adjusted_open / row["open"] == pytest.approx(g) and adjusted_close / row["close"] == pytest.approx(g)
    assert list(prices.columns).count("factor") == 1


def test_factor_refuses_impossible_events():
    close = pd.Series([10.0, 10.0], index=SESSIONS[:2])
    with pytest.raises(ValueError):
        fa.adjustment_factors(close, {SESSIONS[1]: (10.0, 1.0)})
    with pytest.raises(ValueError):
        fa.adjustment_factors(close, {ts("2006-01-07"): (0.1, 1.0)})


@pytest.mark.parametrize("size, caught", [(0.0010, False), (0.0011, True)])
def test_step_against_the_adjusted_close_at_the_limit(size, caught):
    d = fresh("GLD")
    d["adjusted"][d["adjusted"].index >= D] /= 1 + size
    steps = track_of(d).steps()
    before = SESSIONS[SESSIONS.get_loc(D) - 1]
    assert steps == ([(before, D)] if caught else [])
    result, _ = run(d, "GLD")
    assert result["passes"] is (not caught) and what(result) == ({fa.iso(D)} if caught else set())


def test_a_day_without_adjusted_close_is_not_ignored():
    d = fresh()
    d["adjusted"][D] = np.nan
    result, _ = run(d)
    assert not result["passes"] and what(result) == {fa.iso(D)}


def test_dividend_and_split_on_the_same_day_go_to_the_referee():
    d = fresh("SPY")
    d["tiingo"].loc[SPLIT_DAY, "dividend"] = 0.5
    d["yahoo_events"][SPLIT_DAY] = (0.5, 2.0)
    d["adjusted"] = loop_adjusted(d["tiingo"]["close"], fa.table_events(d["tiingo"])[0])
    result, _ = run(d, "SPY")
    assert what(result) == {fa.iso(SPLIT_DAY)} and not result["passes"]
    entry = {"fund": "SPY", "date": fa.iso(SPLIT_DAY), "dividend": 0.5, "split": 2.0} | WHO
    gap = [{"fund": "SPY", "from": a, "to": b} | WHO for a, b in
           [(x["why"][-10:], x["date"]) for x in run(d, "SPY", events=[entry])[0]["doubtful"]]]
    result, prices = run(d, "SPY", events=[entry], gaps=gap)
    assert result["passes"] and prices["factor"].notna().all()


# --- A4 -----------------------------------------------------------------------------------------------

def test_calendar_counts():
    assert len(SESSIONS) == 5009 and (SESSIONS[0], SESSIONS[-1]) == (ts("2006-01-03"), ts("2025-11-28"))
    assert (SESSIONS >= ts("2006-02-28")).sum() == 4971


def test_calendar_special_cases():
    s = set(SESSIONS)
    closed = ["2006-01-02", "2007-01-02", "2012-10-29", "2012-10-30", "2018-12-05", "2025-01-09", "2022-06-20", "2023-06-19",
              "2022-12-26", "2021-07-05", "2020-07-03", "2008-03-21", "2024-03-29", "2021-12-24", "2025-11-27"]
    opened = ["2021-12-31", "2010-12-31", "2021-06-18", "2012-10-31", "2025-11-28", "2024-07-05"]
    assert not s & set(map(ts, closed)) and s >= set(map(ts, opened))
    assert fa.easter(2008) == dt.date(2008, 3, 23) and fa.easter(2011) == dt.date(2011, 4, 24)


def tables(change=lambda k, t: t):
    return {(f, s): change((f, s), BASE[f][s]) for f in fa.FUNDS for s in ("tiingo", "yahoo")}


def with_day(table, when):
    return pd.concat([table, table.iloc[[0]].set_axis(pd.DatetimeIndex([when]))]).sort_index()


def test_calendar_is_wrong_only_if_every_fund_and_source_say_so():
    none = {"missing_everywhere": [], "open_everywhere": []}
    assert fa.calendar_conflicts(tables(), SESSIONS) == none
    early, sunday = SESSIONS[5], ts("2010-06-06")                # on the early day DBC has not started: it has no say
    assert early < BASE["DBC"]["tiingo"].index[0]
    all_miss = tables(lambda k, t: t.drop([x for x in (early, D) if x in t.index]))
    assert fa.calendar_conflicts(all_miss, SESSIONS)["missing_everywhere"] == [fa.iso(early), fa.iso(D)]
    one_has = tables(lambda k, t: t if k == ("DBC", "yahoo") else t.drop(D))
    assert fa.calendar_conflicts(one_has, SESSIONS) == none
    assert fa.calendar_conflicts(tables(lambda k, t: with_day(t, sunday)), SESSIONS)["open_everywhere"] == ["2010-06-06"]
    assert fa.calendar_conflicts(tables(lambda k, t: t if k[0] == "IEF" else with_day(t, sunday)), SESSIONS) == none


@pytest.mark.parametrize("start, ok", [("2006-02-28", True), ("2006-03-01", False)])
def test_latest_start_of_dbc(start, ok):
    d = fresh("DBC")
    d["tiingo"] = d["tiingo"][d["tiingo"].index >= ts(start)]
    result, _ = run(d, "DBC")
    assert result["passes"] is ok


def test_another_fund_cannot_start_late():
    d = fresh("EFA")
    d["tiingo"], d["yahoo"] = d["tiingo"].iloc[1:], d["yahoo"].iloc[1:]
    assert not run(d)[0]["passes"]


# --- A5 -----------------------------------------------------------------------------------------------

def test_c1_another_ticker_never_passes():
    names = [{"fund": "EFA", "name": NAMES["EFA"]} | OWNER]
    result, _ = run(fresh(), ticker="EFAV", names=names)
    assert not result["passes"] and result["failures"][0].startswith("C1")


def test_c1_another_name_waits_for_the_owner_and_the_decision_is_for_that_exact_name():
    new = "Some New Brand Developed ETF"
    result, _ = run(fresh(), name=new)
    assert not result["passes"] and not result["failures"] and what(result, "name") == {"-"}
    decided = [{"fund": "EFA", "name": new} | OWNER]
    assert run(fresh(), name=new, names=decided)[0]["passes"]
    for other in (new + " II", new.upper(), new + " "):
        assert what(run(fresh(), name=other, names=decided)[0], "name") == {"-"}
    assert what(run(fresh("EEM"), "EEM", name=new, names=decided)[0], "name") == {"-"}      # nor for another fund
    for bad in (decided[0] | {"by": "issuer"}, decided[0] | {"name": " "}):
        with pytest.raises(fa.ResolutionError):
            run(fresh(), name=new, names=[bad])


def test_planted_repeated_day():
    d = fresh()
    d["tiingo"] = pd.concat([d["tiingo"], d["tiingo"].loc[[D]]]).sort_index()
    result, _ = run(d, steps=False)
    assert not result["passes"] and result["repeated_days"] == [fa.iso(D)]


def test_row_on_a_closed_day():
    d = fresh()
    d["tiingo"] = with_day(d["tiingo"], ts("2012-10-29"))
    result, _ = run(d, steps=False)
    assert not result["passes"] and result["rows_on_closed_days"] == ["2012-10-29"]


@pytest.mark.parametrize("field, value", [("close", 0.0), ("open", np.nan), ("close", -5.0), ("open", np.inf)])
def test_c3_bad_price_counts_as_missing(field, value):
    d = fresh()
    d["tiingo"].loc[D, field] = value
    result, prices = run(d)
    assert result["passes"] and result["bad_rows_c3"] == result["replaced_days"] == [fa.iso(D)]
    assert prices.at[D, field] == pytest.approx(d["yahoo"].at[D, field])


FIRST = fa.month_edges(SESSIONS)[0][100]                # a first session of the month: its open trades


@pytest.mark.parametrize("day, how, source", [(FIRST, "yahoo", "yahoo"), (D, "for information", "tiingo")],
                         ids=["it trades", "it does not trade"])
def test_planted_open_outside_its_range(day, how, source):
    d = fresh()
    d["tiingo"].loc[day, "open"] = round(d["tiingo"].at[day, "high"] * 1.03, 2)
    result, prices = run(d)
    (entry,) = result["range_or_volume"]
    assert (entry["date"], entry["what"], entry["check"], entry["resolution"]) == (fa.iso(day), "open", "C4", how)
    assert prices.at[day, "open"] == pytest.approx(d[source].at[day, "open"]) and prices.at[day, "open_source"] == source


@pytest.mark.parametrize("day, passes", [(FIRST, False), (D, True)], ids=["it trades", "it does not trade"])
def test_an_open_outside_both_ranges_is_doubtful_only_if_it_trades(day, passes):
    d = fresh()
    for s in ("tiingo", "yahoo"):
        d[s].loc[day, "open"] = d[s].at[day, "high"] * (1.10 if s == "tiingo" else 1.20)
    result, _ = run(d)
    assert result["passes"] is passes and what(result, "open") == (set() if passes else {fa.iso(day)})
    assert [e["what"] for e in result["range_or_volume"]] == ["open"]


def test_the_close_of_a_day_whose_open_does_not_trade_keeps_its_checks():
    """No volume and two closes that are far apart: the close is doubtful, and the open is only listed."""
    d = fresh()
    d["tiingo"].loc[D, "volume"] = 0.0
    d["yahoo"].loc[D, ["open", "high", "low", "close"]] *= 1.03
    d["tiingo"].loc[D, "high"] *= 1.10
    result, _ = run(d)
    assert what(result, "close") == {fa.iso(D)} and not what(result, "open")
    assert {(e["what"], e["check"], e["resolution"]) for e in result["range_or_volume"]} == {
        ("close", "C6", "doubtful"), ("open", "C6", "for information")}
    d = fresh()                                                 # no volume and no witness: the close still needs the owner
    d["tiingo"].loc[D, "volume"] = 0.0
    d["yahoo"] = d["yahoo"].drop(D)
    assert what(run(d)[0], "close") == {fa.iso(D)}


@pytest.mark.parametrize("excess, ok", [(0.01, True), (0.02, False)])
def test_c4_tolerance(excess, ok):
    assert fa.in_range(10.0 + excess, 9.0, 10.0) == fa.in_range(9.0 - excess, 9.0, 10.0) == ok


def test_planted_copied_row():
    d = fresh()
    before = SESSIONS[SESSIONS.get_loc(D) - 1]
    cols = ["open", "high", "low", "close", "volume"]
    d["tiingo"].loc[D, cols] = d["tiingo"].loc[before, cols]
    result, prices = run(d)
    assert result["copied_rows_c5"] == result["replaced_days"] == [fa.iso(D)]
    assert prices.at[D, "close"] == pytest.approx(d["yahoo"].at[D, "close"])
    d["tiingo"].loc[D, "volume"] += 1                           # same prices with another volume are not a copy
    assert run(d)[0]["copied_rows_c5"] == []


def test_c6_volume_zero_is_listed_and_resolved():
    d = fresh()
    d["tiingo"].loc[D, "volume"] = 0.0
    result, _ = run(d)
    assert result["passes"] and {e["check"] for e in result["range_or_volume"]} == {"C6"}
    assert result["close_disagreements"] == 0 and not result["disagreements"]       # B3, 11: both sources agree


@pytest.mark.parametrize("spoil", ["c3", "c5"])
def test_a_bad_row_of_yahoo_counts_as_absent(spoil):
    d = fresh()
    if spoil == "c3":
        d["yahoo"].loc[D, "close"] = np.nan
    else:
        d["yahoo"].loc[D] = d["yahoo"].loc[SESSIONS[SESSIONS.get_loc(D) - 1]]
    result, _ = run(d)
    assert result["passes"] and result["days_without_witness"] == result["close_disagreements"] == 1


def test_b3_7_a_repeated_row_of_yahoo_leaves_the_day_without_witness():
    d = fresh()
    d["yahoo"] = pd.concat([d["yahoo"], d["yahoo"].loc[[D]]]).sort_index()
    result, _ = run(d)
    assert result["passes"] and result["days_without_witness"] == result["close_disagreements"] == 1
    assert result["yahoo_ignored_rows"]["repeated"] == [fa.iso(D)]


def test_b3_9_a_copied_row_is_compared_with_the_last_row_that_exists():
    d = fresh()
    i = SESSIONS.get_loc(D)
    cols = ["open", "high", "low", "close", "volume"]
    d["tiingo"].loc[D, cols] = d["tiingo"].loc[SESSIONS[i - 2], cols]
    assert run(d, steps=False)[0]["copied_rows_c5"] == []
    d["tiingo"] = d["tiingo"].drop(SESSIONS[i - 1])
    assert run(d, steps=False)[0]["copied_rows_c5"] == [fa.iso(D)]


# --- A6 -----------------------------------------------------------------------------------------------

def drop_days(d, positions, sources=("tiingo",)):
    for s in sources:
        d[s] = d[s].drop(SESSIONS[positions])
    return d


def test_planted_missing_day_is_taken_from_yahoo_in_the_units_of_that_day():
    d = drop_days(fresh("SPY"), [500])                          # before the 2-for-1 split
    result, prices = run(d, "SPY")
    day = SESSIONS[500]
    assert result["passes"] and result["replaced_days"] == [fa.iso(day)] and prices.at[day, "close_source"] == "yahoo"
    assert prices.at[day, "close"] == pytest.approx(BASE["SPY"]["tiingo"].at[day, "close"], abs=1e-3)


@pytest.mark.parametrize("n, ok", [(5, True), (6, False)])
def test_limit_of_days_taken_from_yahoo(n, ok):
    result, _ = run(drop_days(fresh(), [2000 + 10 * i for i in range(n)]))
    assert result["passes"] is ok and len(result["replaced_days"]) == n
    assert result["close_disagreements"] == 0 and result["sessions_expected"] == 5009       # B3, 15
    assert result["close_limit"] == 25


@pytest.mark.parametrize("second, ok", [(2022, True), (2021, False)])
def test_never_two_sessions_in_a_row(second, ok):
    """None of these days has a dividend: a lost row with a dividend would also leave the dividend in dispute."""
    assert run(drop_days(fresh(), [2020, second]))[0]["passes"] is ok


@pytest.mark.parametrize("position", [0, -1])
def test_b3_2_the_first_or_last_session_absent_is_judged_by_a6(position):
    result, prices = run(drop_days(fresh(), [position]))
    assert result["passes"] and result["replaced_days"] == [fa.iso(SESSIONS[position])]
    assert prices.at[SESSIONS[position], "close_source"] == "yahoo"
    result, _ = run(drop_days(fresh(), [position], ("tiingo", "yahoo")))
    assert not result["passes"] and result["missing_in_both"] == [fa.iso(SESSIONS[position])]


def test_b3_6_dbc_counts_from_the_first_row_of_tiingo():
    for source, counted in (("tiingo", 1), ("yahoo", 0)):
        d = fresh("DBC")
        all_days = len(d["tiingo"])
        d[source] = d[source].iloc[1:]
        result, _ = run(d, "DBC")
        assert result["passes"] and result["sessions_expected"] == all_days - counted and not result["replaced_days"]
        assert result["days_without_witness"] == 1 - counted


@pytest.mark.parametrize("day", [D, FIRST], ids=["open does not trade", "open trades"])
@pytest.mark.parametrize("spoil", ["volume", "range"])
def test_b3_8_a_row_taken_from_yahoo_that_fails_its_own_checks(day, spoil):
    d = fresh()
    d["tiingo"] = d["tiingo"].drop(day)
    if spoil == "volume":
        d["yahoo"].loc[day, "volume"] = 0.0
    else:
        d["yahoo"].loc[day, "high"] = d["yahoo"].loc[day, "low"] = 1.0
    fields = {"close"} | ({"open"} if day == FIRST else set())
    result, _ = run(d)
    assert not result["passes"] and {x["what"] for x in result["doubtful"]} == fields
    assert {e["what"]: e["resolution"] for e in result["range_or_volume"]} == {
        "close": "doubtful", "open": "doubtful" if day == FIRST else "for information"}
    days = [{"fund": "EFA", "date": fa.iso(day), "field": f, "use": "yahoo"} | OWNER for f in fields]
    assert run(d, days=days)[0]["passes"]


def test_missing_in_both_sources_is_never_filled():
    result, prices = run(drop_days(fresh(), [2000], ("tiingo", "yahoo")))
    assert not result["passes"] and result["missing_in_both"] == [fa.iso(D)] and np.isnan(prices.at[D, "close"])


# --- A7 -----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("price, diff, tol, ok", [
    (10.0, 0.02, fa.CLOSE_TOL, True), (10.0, 0.0201, fa.CLOSE_TOL, False),
    (1000.0, 0.50, fa.CLOSE_TOL, True), (1000.0, 0.5001, fa.CLOSE_TOL, False),
    (10.0, 0.05, fa.OPEN_TOL, True), (10.0, 0.0501, fa.OPEN_TOL, False),
    (1000.0, 2.50, fa.OPEN_TOL, True), (1000.0, 2.5001, fa.OPEN_TOL, False)])
def test_agreement_at_the_limit(price, diff, tol, ok):
    assert fa.agree(price, price + diff, tol) == fa.agree(price, price - diff, tol) == ok


@pytest.mark.parametrize("other, ok", [(100.02004, True), (100.02006, False)])
def test_b3_14_noise_is_rounded_to_4_decimals_of_a_dollar(other, ok):
    assert fa.agree(100.0, other, (0.02, 0.0)) == ok


def test_b3_16_first_opens_before_march_2007_are_only_listed():
    d = fresh()
    firsts, _ = fa.month_edges(SESSIONS)
    assert fa.iso(firsts[14]) == "2007-03-01"
    d["yahoo"].loc[firsts[13:15], "open"] *= 1.005
    result, _ = run(d)
    assert result["passes"] and result["open_disagreements"] == 1
    assert [(e["key_day"], e["resolution"] == "for information") for e in result["disagreements"]] == [
        (True, True), (True, False)]


def test_planted_close_changed_by_two_thousandths():
    d = fresh()
    d["tiingo"].loc[D, "close"] *= 1.002
    d["tiingo"].loc[D, "high"] += 5                             # both prices inside both ranges: step 2
    d["yahoo"].loc[D, "high"] += 5
    result, prices = run(d)
    (entry,) = result["disagreements"]
    assert (entry["date"], entry["what"], entry["resolution"]) == (fa.iso(D), "close", "kept")
    assert entry["diff_pct"] == pytest.approx(0.2, abs=0.002) and result["close_disagreements"] == 1
    assert prices.at[D, "close"] == d["tiingo"].at[D, "close"] and result["passes"]
    assert result["adjusted_close_steps"] == 2                  # up and back, explained by the resolved day, and listed
    assert [e["by"] for e in result["adjusted_close_steps_explained"]] == [f"close of {fa.iso(D)}, resolved: kept"] * 2


@pytest.mark.parametrize("n, ok", [(25, True), (26, False)])
def test_limit_of_close_disagreements(n, ok):
    d = fresh()
    d["yahoo"].loc[SESSIONS[1000:1000 + n], "close"] *= 1.002
    result, _ = run(d)
    assert result["close_limit"] == 25 and result["close_disagreements"] == n and result["passes"] is ok


@pytest.mark.parametrize("n, ok", [(11, True), (12, False)])
def test_limit_of_open_disagreements(n, ok):
    d = fresh()
    firsts, _ = fa.month_edges(SESSIONS)
    d["yahoo"].loc[firsts[30:30 + n], "open"] *= 1.005
    result, _ = run(d)
    assert (result["months_with_trade"], result["open_limit"], result["open_disagreements"]) == (225, 11, n)
    assert result["passes"] is ok and all(e["key_day"] for e in result["disagreements"])


def test_opens_of_other_days_are_for_information():
    d = fresh()
    d["yahoo"].loc[SESSIONS[1000:1400], "open"] *= 1.03
    firsts, _ = fa.month_edges(SESSIONS)
    d["yahoo"].loc[firsts, "open"] = BASE["EFA"]["yahoo"].loc[firsts, "open"]
    result, _ = run(d)
    assert result["passes"] and result["open_disagreements"] == 0 and result["open_disagreements_other_days"] > 350


def row(open_, high, low, close):
    return {"open": open_, "high": high, "low": low, "close": close}


@pytest.mark.parametrize("main, witness, how", [
    (row(100, 101, 99, 105.0), row(100, 101, 99, 100.5), "yahoo"),        # step 1: Tiingo is outside both ranges
    (row(100, 101, 99, 100.5), row(100, 101, 99, 105.0), "tiingo"),       # step 1, the other way
    (row(100, 102, 99, 100.0), row(100, 102, 99, 101.0), "kept"),         # step 2, exactly 1 %
    (row(100, 102, 99, 100.0), row(100, 102, 99, 101.01), "doubtful"),    # step 3, just above 1 %
    (row(100, 106, 99, 105.0), row(100, 101, 99, 100.5), "doubtful")])    # Tiingo is inside its own range
def test_steps_of_a_disagreement(main, witness, how):
    assert fa.settle(main, witness, "close") == how


def doubtful_day():
    d = fresh("GLD")
    d["yahoo"].loc[D, ["open", "high", "low", "close"]] *= 1.03
    d["tiingo"].loc[D, "high"] *= 1.10
    return d


def test_a_doubtful_day_waits_for_the_owner():
    d = doubtful_day()
    result, _ = run(d, "GLD")
    assert not result["passes"] and not result["failures"] and what(result, "close") == {fa.iso(D)}
    entry = {"fund": "GLD", "date": fa.iso(D), "field": "close"} | OWNER
    for use in ("tiingo", "yahoo"):
        result, prices = run(d, "GLD", days=[entry | {"use": use}])
        assert result["passes"] and prices.at[D, "close_source"] == use
        assert prices.at[D, "close"] == d[use].at[D, "close"]


def test_the_owner_cannot_change_a_day_that_is_not_doubtful():
    entry = {"fund": "EFA", "date": fa.iso(D), "field": "close", "use": "yahoo"} | OWNER
    with pytest.raises(fa.ResolutionError, match="not doubtful"):
        run(fresh(), days=[entry])


def test_key_days_are_marked():
    d = fresh()
    _, lasts = fa.month_edges(SESSIONS)
    d["yahoo"].loc[[D, lasts[100]], "close"] *= 1.002
    marks = {e["date"]: e["key_day"] for e in run(d)[0]["disagreements"]}
    assert marks == {fa.iso(D): False, fa.iso(lasts[100]): True}


@pytest.mark.parametrize("scale", [3.0, 1 / 4])
def test_a_split_after_the_window_is_undone(scale):
    d = fresh()
    d["yahoo"][["open", "high", "low", "close"]] /= scale
    d["yahoo_events"] = {k: (v / scale, s) for k, (v, s) in d["yahoo_events"].items()}
    result, _ = run(d)
    assert result["passes"] and result["later_split_undone"]
    # 99.5 % of 5,009 common sessions are 4,984: with 25 bad days it is still undone, and each one is a disagreement
    d["yahoo"].loc[SESSIONS[2000:2025], "close"] *= 1.002
    result, _ = run(d)
    assert result["passes"] and result["later_split_undone"] and result["close_disagreements"] == 25
    d["yahoo"].loc[SESSIONS[2025], "close"] *= 1.002
    result, _ = run(d)
    assert not result["passes"] and not result["later_split_undone"]


@pytest.mark.parametrize("ratio, bad, scale", [(2.0, 0, 2.0), (2.0, 5, 2.0), (2.0, 6, 1.0), (0.25, 5, 0.25), (1.0, 0, 1.0),
                                               (1.5, 0, 1.0), (2.3, 0, 1.0)])
def test_a_later_split_at_the_exact_limit(ratio, bad, scale):
    """1,000 common sessions: 995 that agree are enough and 994 are not. The ratio must be a whole number."""
    main = pd.Series(100.0, index=SESSIONS[:1000])
    witness = main / ratio
    witness.iloc[300:300 + bad] *= 1.01
    assert fa.late_split(main, witness) == scale


def split_missing_in_yahoo(prices_adjusted=True):
    d = fresh("SPY")
    del d["yahoo_events"][SPLIT_DAY]
    if not prices_adjusted:
        old = d["yahoo"].index < SPLIT_DAY
        d["yahoo"].loc[old, ["open", "high", "low", "close"]] *= 2
    return d


def test_a_split_that_yahoo_lacks_is_undone_once_the_issuer_confirms_it():
    d = split_missing_in_yahoo()
    entry = {"fund": "SPY", "date": fa.iso(SPLIT_DAY), "dividend": 0, "split": 2} | WHO
    result, _ = run(d, "SPY")
    assert not result["passes"] and fa.iso(SPLIT_DAY) in what(result) and result["close_disagreements"] > 1000
    result, _ = run(d, "SPY", events=[entry])                   # its dividends go back to the units of their day too
    assert result["passes"] and result["close_disagreements"] == 0 and not result["doubtful"]
    result, _ = run(split_missing_in_yahoo(prices_adjusted=False), "SPY", events=[entry])
    assert not result["passes"]                                 # the daily comparison is still there


def test_a_split_that_only_yahoo_has_is_not_undone_if_the_issuer_denies_it():
    d = fresh("EFA")
    d["yahoo_events"][D] = (0.0, 3.0)
    assert not run(d)[0]["passes"]
    entry = {"fund": "EFA", "date": fa.iso(D), "dividend": 0, "split": 1} | WHO
    assert run(d, events=[entry])[0]["passes"]


# --- A8 -----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("a, diff, ok", [(0.1, 0.001, True), (0.1, 0.0011, False), (2.0, 0.01, True), (2.0, 0.0101, False)])
def test_dividends_at_the_limit(a, diff, ok):
    assert fa.dividends_agree(a, a + diff) is ok and fa.dividends_agree(a, a - diff) is ok


def an_ex_date(d, year=2013):
    return min(x for x, (v, _) in d["events"].items() if v and x.year == year)


def test_planted_missing_dividend():
    d = fresh()
    ex = an_ex_date(d)
    amount = d["events"][ex][0]
    d["tiingo"].loc[ex, "dividend"] = 0.0
    result, _ = run(d)
    assert not result["passes"] and fa.iso(ex) in what(result) and result["adjusted_close_steps"] == 1
    entry = {"fund": "EFA", "date": fa.iso(ex), "dividend": amount, "split": 1} | WHO
    result, prices = run(d, events=[entry])
    assert result["passes"]
    np.testing.assert_allclose(prices["close"] * prices["factor"], BASE["EFA"]["adjusted"] / 0.97, rtol=1e-12)


def test_a_step_explained_by_an_event_is_listed_and_the_one_of_the_owner_is_marked():
    d = fresh()
    ex = an_ex_date(d)
    entry = {"fund": "EFA", "date": fa.iso(ex), "dividend": d["events"][ex][0], "split": 1} | WHO
    d["tiingo"].loc[ex, "dividend"] = 0.0
    before = fa.iso(SESSIONS[SESSIONS.get_loc(ex) - 1])
    result, _ = run(d, events=[entry])
    assert result["adjusted_close_steps_explained"] == [
        {"from": before, "to": fa.iso(ex), "by": f"event of {fa.iso(ex)}, resolved with the issuer"}]
    assert result["passes"] and result["adjusted_close_steps_unexplained"] == []
    result, _ = run(d, events=[entry | NO_RECORD])
    (step, *_) = result["adjusted_close_steps_explained"]
    assert result["passes"] and step["by"] == f"event of {fa.iso(ex)}, SETTLED BY THE OWNER"
    late = an_ex_date(d, 2015)
    d["yahoo_events"][late] = (9.0, 1.0)
    other = entry | {"date": fa.iso(late), "dividend": d["events"][late][0]}
    result, _ = run(d, events=[other])                          # an event of another day explains nothing
    assert result["adjusted_close_steps_unexplained"] == [fa.iso(ex)]


def test_dividend_of_another_amount_in_one_source():
    d = fresh()
    ex = an_ex_date(d)
    amount = d["events"][ex][0]
    d["yahoo_events"][ex] = (amount * 1.004, 1.0)               # below 0.5 %: they agree
    assert run(d)[0]["passes"]
    d["yahoo_events"][ex] = (amount * 1.02, 1.0)
    result, _ = run(d)
    assert not result["passes"] and what(result) == {fa.iso(ex)}


def test_planted_dividend_one_session_late():
    d = fresh()
    ex = an_ex_date(d)
    nxt = SESSIONS[SESSIONS.get_loc(ex) + 1]
    amount = d["events"][ex][0]
    d["tiingo"].loc[[ex, nxt], "dividend"] = [0.0, amount]
    result, _ = run(d, steps=False)
    assert not result["passes"] and what(result) == {fa.iso(ex), fa.iso(nxt)}
    fix = [{"fund": "EFA", "date": fa.iso(ex), "dividend": amount, "split": 1} | WHO,
           {"fund": "EFA", "date": fa.iso(nxt), "dividend": 0, "split": 1} | WHO]
    assert run(d, events=fix[:1])[0]["passes"] is False and run(d, events=fix)[0]["passes"] is True


def test_planted_missing_split():
    d = fresh("SPY")
    d["tiingo"].loc[SPLIT_DAY, "split"] = 1.0
    result, _ = run(d, "SPY")
    assert not result["passes"] and what(result) == {fa.iso(SPLIT_DAY)} and result["adjusted_close_steps"] == 1
    entry = {"fund": "SPY", "date": fa.iso(SPLIT_DAY), "dividend": 0, "split": 2} | WHO
    assert run(d, "SPY", events=[entry])[0]["passes"]


def test_gld_pays_nothing_even_if_both_sources_agree():
    d = fresh("GLD")
    d["tiingo"].loc[D, "dividend"] = 0.3
    d["yahoo_events"][D] = (0.3, 1.0)
    assert fa.iso(D) in what(run(d, "GLD", steps=False)[0])


def test_long_gap_between_payments():
    two = {ts("2010-01-01"): (0.1, 1.0), ts("2020-01-01"): (0.1, 1.0)}
    assert fa.long_gaps(two) == []                                                # B3, 21: at least three payments
    dates = [ts("2010-01-01") + pd.Timedelta(days=x) for x in (0, 100, 200, 350, 450)]
    assert fa.long_gaps({x: (0.1, 1.0) for x in dates}) == []                     # 150 = 1.5 x 100, at the limit
    dates[-2:] = [x + pd.Timedelta(days=1) for x in dates[-2:]]
    assert fa.long_gaps({x: (0.1, 1.0) for x in dates}) == [(dates[2], dates[3])]


def test_a_payment_that_both_sources_lost_is_found_by_the_gap():
    d = fresh()
    ex = an_ex_date(d)
    d["tiingo"].loc[ex, "dividend"] = 0.0
    del d["yahoo_events"][ex]
    result, _ = run(d, steps=False)
    (case,) = result["doubtful"]
    assert "long gap" in case["why"] and not result["passes"]
    gap = {"fund": "EFA", "from": case["why"][-10:], "to": case["date"]} | WHO
    assert run(d, steps=False, gaps=[gap])[0]["passes"]


def test_issuer_years_are_always_needed():
    result, _ = run(fresh("VNQ"), "VNQ", issuer_years=issuer("VNQ", (2008,)))
    assert not result["passes"] and what(result, "issuer") == {"2020"}
    result, _ = run(fresh(), issuer_years=issuer("EFA", (2008, 2020)))                      # N1
    assert what(result, "issuer") == {str(y) for y in range(2006, 2026)} - {"2008", "2020"}


def test_b3_19_the_issuer_writes_the_units_of_the_day_of_the_payment():
    """Before the 2-for-1 split of 2010, the adjusted amount is half the one that was paid."""
    record = issuer("SPY")
    assert run(fresh("SPY"), "SPY", issuer_years=record)[0]["passes"]
    for p in next(e for e in record if e["year"] == 2008)["payments"]:
        p["amount"] /= 2
    assert "2008" in what(run(fresh("SPY"), "SPY", issuer_years=record)[0], "issuer")


@pytest.mark.parametrize("factor, opens", [(1.004, False), (1.02, True)])
def test_b3_20_a_difference_already_resolved_is_still_one_error(factor, opens):
    d = fresh("VNQ")
    ex = an_ex_date(d, 2008)
    entry = {"fund": "VNQ", "date": fa.iso(ex), "dividend": d["events"][ex][0], "split": 1} | WHO
    d["tiingo"].loc[ex, "dividend"] *= factor
    result, _ = run(d, "VNQ", events=[entry] if opens else [], steps=False, issuer_years=issuer("VNQ"))
    years = {str(y) for y in range(2006, 2026)} - {"2008", "2020"}
    assert what(result, "issuer") == (years if opens else set()) and result["passes"] is (not opens)


def test_b3_22_gld_also_needs_its_record():
    result, _ = run(fresh("GLD"), "GLD", issuer_years=[])
    assert not result["passes"] and what(result, "issuer") == {"2008", "2020"}


def test_one_error_with_the_issuer_opens_every_year():
    record = issuer("VNQ")
    record[0]["payments"][0]["amount"] += 0.05
    result, _ = run(fresh("VNQ"), "VNQ", issuer_years=record)
    assert what(result, "issuer") == {str(y) for y in range(2006, 2026) if y != 2020}


# --- resolutions --------------------------------------------------------------------------------------

@pytest.mark.parametrize("change", [{"reason": ""}, {"source": None}, {"decided_on": "today"}, {"by": "program"},
                                    {"fund": "QQQ"}, {"date": "2025-12-01"}, {"dividend": -1}, {"split": 0},
                                    {"cause": "because"}, {"cause": None}])
def test_an_incomplete_resolution_is_refused(change):
    good = {"fund": "EFA", "date": "2013-03-15", "dividend": 0.1, "split": 1, "cause": "step"} | WHO
    assert fa.read_resolutions({"events": [good]})["events"]
    for bad in ([good | change], [good, good]):
        with pytest.raises(fa.ResolutionError):
            fa.read_resolutions({"events": bad})
    with pytest.raises(fa.ResolutionError):
        fa.read_resolutions({"event": []})


# --- A9 -----------------------------------------------------------------------------------------------

NO_RES = fa.read_resolutions({})


@pytest.mark.parametrize("last, ok", [("2006-01-05", True), ("2006-01-04", False)])
def test_age_of_the_rate(last, ok):
    """The session is 2006-01-10: 5 and 6 calendar days later."""
    days = pd.DatetimeIndex([ts("2006-01-03"), ts(last), ts("2006-01-09")])
    r = fa.audit_rate(pd.Series([4.0, 4.1, np.nan], index=days), pd.DatetimeIndex([ts("2006-01-10")]), NO_RES)
    assert r["passes"] is ok and r["empty_days"] == 1


def test_the_first_session_needs_a_value():
    r = fa.audit_rate(make_rate().iloc[2:], SESSIONS, NO_RES)
    assert r["sessions_with_old_value"] == ["2006-01-03"]


@pytest.mark.parametrize("value, ok", [(0.0, True), (8.0, True), (-0.01, False), (8.01, False)])
def test_limits_of_the_rate(value, ok):
    rate = make_rate()
    rate[D] = value
    r = fa.audit_rate(rate, SESSIONS, NO_RES)
    assert r["passes"] is ok and r["outside_limits"] == ([] if ok else [fa.iso(D)])
    checked = fa.read_resolutions({"rate": [{"date": fa.iso(D)} | WHO | {"by": "H.15"}]})
    assert fa.audit_rate(rate, SESSIONS, checked)["passes"]


# --- A10 and the report -------------------------------------------------------------------------------

def all_funds(**changed):
    out = {}
    for f in fa.FUNDS:
        d = changed.get(f) or fresh(f)
        out[f] = {k: d[k] for k in ("tiingo", "yahoo", "yahoo_events")} | {
            "ticker": f, "name": NAMES[f], "adjusted": scaled(d)}
    return out


ALL_ISSUER = {"issuer_years": [e for f in fa.FUNDS for e in issuer(f)]}


def test_healthy_audit_passes():
    report, final = fa.audit_all(all_funds(), make_rate(), ALL_ISSUER)
    assert report["passes"] and not report["stops"] and report["first_graded_month"] == "2007-03"
    assert list(final) == list(fa.FUNDS) and all(set(x) == {"prices", "events"} for x in final.values())


def test_the_events_table_says_who_resolved_each_one():
    d = fresh()
    a, b = an_ex_date(d), an_ex_date(d, 2014)
    del d["yahoo_events"][a], d["yahoo_events"][b]
    res = fa.read_resolutions({"events": [
        {"fund": "EFA", "date": fa.iso(a), "dividend": 0.4, "split": 1, "cause": "sources differ"} | WHO,
        {"fund": "EFA", "date": fa.iso(b), "dividend": 0, "split": 1, "cause": "sources differ"} | NO_RECORD]})
    *_, events = fa.audit_fund("EFA", d["tiingo"], d["yahoo"], d["yahoo_events"], ticker="EFA", name=NAMES["EFA"],
                               adjusted=scaled(d), resolutions=res, sessions=SESSIONS)
    assert tuple(events.loc[a]) == (0.4, 1.0, "issuer") and tuple(events.loc[b]) == (0.0, 1.0, "owner")
    rest = events.drop([a, b])
    assert (rest["resolved_by"] == "").all() and dict(zip(rest.index, rest["dividend"])) == {
        k: v for k, (v, _) in d["events"].items() if k not in (a, b)}


# --- addendum 2, D1: what counts and what is kept -----------------------------------------------------

def test_d1_1_and_e1_2_a_day_counts_only_if_it_is_complete():
    bad = [(f, v) for f in ("open", "high", "low", "close") for v in (np.nan, 0.0, -1.0, np.inf)]
    bad += [("volume", v) for v in (np.nan, -1.0, np.inf)]
    table = BASE["EFA"]["tiingo"].iloc[:len(bad) + 3].copy()
    for i, (field, value) in enumerate(bad):
        table.iloc[i, table.columns.get_loc(field)] = value
    table.iloc[-1, table.columns.get_loc("volume")] = 0.0       # no volume is for C6: here it counts
    assert list(fa.complete_days(table)) == list(table.index[-3:])


def test_e1_1_what_is_saved_has_no_trace_of_what_was_paid_after_the_window():
    d = fresh("SPY")
    one = scaled(d)
    for later in (0.5, 0.123456789, 1 / 3):                     # another product of later dividends and splits
        np.testing.assert_allclose(fa.scaled_adjusted_close(d["adjusted"] * later), one, rtol=1e-12)
    assert one.iloc[-1] == 1.0
    d["adjusted"].iloc[-1] = np.nan                             # without the last one, the last that exists is used
    assert np.isnan(scaled(d).iloc[-1]) and scaled(d).iloc[-2] == 1.0
    assert scaled(d | {"adjusted": d["adjusted"] * np.nan}).isna().all()


def test_d1_5_other_events_are_reported_and_not_used():
    d = fresh()
    args = dict(ticker="EFA", name=NAMES["EFA"], adjusted=scaled(d), sessions=SESSIONS,
                resolutions=fa.read_resolutions({"issuer_years": issuer("EFA")}))
    result, _, events = fa.audit_fund("EFA", d["tiingo"], d["yahoo"], d["yahoo_events"], other_events={
        "capitalGains": ["2012-12-20"]}, **args)
    assert result["passes"] and result["yahoo_other_events"] == {"capitalGains": ["2012-12-20"]}
    assert ts("2012-12-20") not in events.index
    report, _ = fa.audit_all(all_funds(), make_rate(), ALL_ISSUER)
    report["funds"]["EFA"] = result
    assert "Other events of Yahoo, not used: capitalGains, 1: 2012-12-20" in fa.report_markdown(report)


# --- addendum 2, D2 -----------------------------------------------------------------------------------

RATE_ENTRY = {"rate": [{"date": fa.iso(D)} | WHO | {"by": "H.15"}]}
EVENT_ENTRY = {"fund": "EFA", "date": fa.iso(D), "dividend": 0.1, "split": 1, "cause": "step"}


@pytest.mark.parametrize("kind, entry, allowed", [
    ("issuer_years", {"fund": "EFA", "year": 2008, "payments": []}, {"issuer"}),
    ("gaps", {"fund": "EFA", "from": "2010-01-04", "to": "2010-06-01"}, {"issuer"}),
    ("events", EVENT_ENTRY, {"issuer"}),                        # the owner only with the reason: see below
    ("rate", {"date": fa.iso(D)}, {"H.15"}),
    ("days", {"fund": "EFA", "date": fa.iso(D), "field": "close", "use": "yahoo"}, {"owner"}),
    ("confirmations", {"fund": "EFA", "date": fa.iso(D), "dividend": 0.1, "split": 1}, {"owner"}),
    ("names", {"fund": "EFA", "name": "x"}, {"owner"})])
def test_d2_1_who_settles_what(kind, entry, allowed):
    for by in ("issuer", "owner", "H.15", "program"):
        raw = {kind: [entry | WHO | {"by": by}]}
        if by in allowed:
            assert fa.read_resolutions(raw)[kind]
        else:
            with pytest.raises(fa.ResolutionError):
                fa.read_resolutions(raw)


def test_d2_1_the_owner_settles_an_event_only_if_the_reason_says_that_there_is_no_record():
    assert fa.read_resolutions({"events": [EVENT_ENTRY | NO_RECORD]})["events"]


def test_d2_2_an_event_that_nobody_disputes_cannot_be_changed():
    """The cases of M3: a dividend of 3.00 of the owner and one of 9.00 of the issuer, on a day without any dispute."""
    for amount, who in ((3.0, NO_RECORD), (9.0, WHO)):
        for cause in fa.CAUSES:
            entry = {"fund": "EFA", "date": fa.iso(D), "dividend": amount, "split": 1, "cause": cause} | who
            with pytest.raises(fa.ResolutionError, match="does not exist"):
                run(fresh(), events=[entry], issuer_years=issuer("EFA"))


def disputed(cause):
    """``(data, date, true dividend, more resolutions)`` with that cause on that date."""
    d = fresh()
    ex = an_ex_date(d)
    amount = d["events"][ex][0]
    more = {}
    if cause == "sources differ":
        del d["yahoo_events"][ex]
    elif cause == fa.IMPOSSIBLE:
        d["tiingo"].loc[ex, "dividend"] = 500.0
        d["yahoo_events"][ex] = (500.0, 1.0)
    else:
        d["tiingo"].loc[ex, "dividend"] = 0.0
        del d["yahoo_events"][ex]
        if cause != "step":                                     # the source lost it too: there is no step
            adjusted = loop_adjusted(d["tiingo"]["close"], fa.table_events(d["tiingo"])[0])
            d["adjusted"] = adjusted
    if cause != "sources differ":                               # the amount of the issuer is in neither source (F1)
        more["confirmations"] = [{"fund": "EFA", "date": fa.iso(ex), "dividend": amount, "split": 1} | OWNER]
    if cause == "issuer year":
        more["issuer_years"] = issuer("EFA")
    return d, ex, amount, more


@pytest.mark.parametrize("cause", fa.CAUSES)
def test_d2_2_each_cause_is_accepted_only_where_it_exists(cause):
    d, ex, amount, more = disputed(cause)
    entry = {"fund": "EFA", "date": fa.iso(ex), "dividend": amount, "split": 1, "cause": cause} | WHO
    result, _ = run(d, events=[entry], **more)
    assert result["passes"], result["doubtful"]
    (case,) = result["events_resolved"]
    assert (case["cause"], case["by"], case["confirmed"]) == (cause, "issuer", "confirmations" in more)
    assert case["changes_agreed_event"] is (cause != "sources differ")
    with pytest.raises(fa.ResolutionError, match="does not exist"):
        run(fresh(), events=[entry], **more)                    # the same resolution on healthy data
    with pytest.raises(fa.ResolutionError, match="does not exist"):
        run(d, events=[entry | {"date": fa.iso(an_ex_date(d, 2016))}], **more)          # and on another date


def bad_dividend(d):
    """The dividend of 2013 is half the true one in both sources, and the adjusted close has the true one."""
    ex = an_ex_date(d)
    amount = d["events"][ex][0]
    d["tiingo"].loc[ex, "dividend"] = amount / 2
    d["yahoo_events"][ex] = (amount / 2, 1.0)
    return ex, amount, SESSIONS.get_loc(ex)


@pytest.mark.parametrize("beside", [-1, 0, 1])
def test_d2_3_a_resolved_close_does_not_hide_a_wrong_dividend(beside):
    """The case of M4: a day without volume, resolved as "kept", next to a dividend that is wrong in both sources."""
    d = fresh()
    ex, amount, i = bad_dividend(d)
    d["tiingo"].loc[SESSIONS[i + beside], "volume"] = 0.0
    result, _ = run(d)
    assert not result["passes"] and result["adjusted_close_steps_unexplained"] == [fa.iso(ex)]


def spoil_close(d, days, factor=1.002):
    """Closes that differ a little, inside every range: A7 resolves them as "kept"."""
    d["tiingo"].loc[days, "close"] *= factor
    d["tiingo"].loc[days, "high"] += 5
    d["yahoo"].loc[days, "high"] += 5


def test_d2_3_a_wrong_close_beside_a_wrong_dividend_does_not_hide_it():
    d = fresh()
    ex, amount, i = bad_dividend(d)
    spoil_close(d, [SESSIONS[i - 1]], 1.006)
    result, _ = run(d)
    assert not result["passes"] and fa.iso(ex) in result["adjusted_close_steps_unexplained"]
    # once the issuer gives the true amount, the ratio comes back and the close explains its own step
    entry = {"fund": "EFA", "date": fa.iso(ex), "dividend": amount, "split": 1, "cause": "step"} | WHO
    result, _ = run(d, events=[entry], confirmations=[entry | OWNER])      # its amount is in neither source (F1)
    assert result["passes"] and len(result["adjusted_close_steps_explained"]) == 2
    assert result["events_resolved"][0]["step"] == "none"


def test_d2_3_resolved_sessions_in_a_row_are_taken_together():
    d = fresh()
    spoil_close(d, SESSIONS[2000:2002], 1.002)
    spoil_close(d, SESSIONS[2002:2003], 1.004)
    result, _ = run(d)
    assert result["passes"] and result["adjusted_close_steps"] == 3


@pytest.mark.parametrize("position", [0, -1])
def test_d2_3_without_a_session_on_one_side_nothing_is_explained(position):
    d = fresh()
    spoil_close(d, [SESSIONS[position]])
    result, _ = run(d)
    assert not result["passes"] and len(result["adjusted_close_steps_unexplained"]) == 1


@pytest.mark.parametrize("size, explained", [(0.0010, True), (0.0011, False)])
def test_d2_3_the_ratio_comes_back_within_the_limit(size, explained):
    d = fresh("GLD")
    d["adjusted"][d["adjusted"].index > D] /= 1 + size
    spoil_close(d, [D], 1.004)
    assert run(d, "GLD")[0]["passes"] is explained


@pytest.mark.parametrize("case", ["doubtful", "no witness"])
def test_l2_a_close_that_is_not_resolved_explains_no_step(case):
    d = fresh()
    spoil_close(d, [D], 1.02 if case == "doubtful" else 1.002)
    if case == "no witness":
        d["yahoo"] = d["yahoo"].drop(D)
    result, _ = run(d)
    assert not result["passes"] and not result["adjusted_close_steps_explained"]
    assert len(result["adjusted_close_steps_unexplained"]) == 2


CONVENTIONS = ["previous close", "close of the ex-date"]


@pytest.mark.parametrize("convention", CONVENTIONS)
def test_d2_4_large_dividends_on_moving_days_pass_with_both_conventions(convention):
    d = make_volatile_fund(convention)
    record = [issuer_entry("VNQ", y, d["events"]) for y in fa.ISSUER_YEARS]
    result, _ = run(d, "VNQ", issuer_years=record)
    assert result["passes"] and result["adjusted_close_steps"] == 0
    moves = pd.Series(track_of(d)._ratio).pct_change().abs()    # the second one would have given false steps
    assert bool((moves > fa.ADJ_STEP).sum() > 10) is (convention != CONVENTIONS[0])


@pytest.mark.parametrize("convention", CONVENTIONS)
def test_d2_4_a_missing_dividend_is_found_with_both_conventions(convention):
    d = make_volatile_fund(convention)
    ex = an_ex_date(d)
    d["tiingo"].loc[ex, "dividend"] = 0.0
    del d["yahoo_events"][ex]
    record = [issuer_entry("VNQ", y, d["events"]) for y in fa.ISSUER_YEARS]
    result, _ = run(d, "VNQ", issuer_years=record)
    assert not result["passes"] and result["adjusted_close_steps_unexplained"] == [fa.iso(ex)]


@pytest.mark.parametrize("times, step", [(1.0, "none"), (0.5, "REMAINS")])
def test_d2_5_the_report_says_if_the_step_disappears(times, step):
    d = fresh()
    ex = an_ex_date(d)
    entry = {"fund": "EFA", "date": fa.iso(ex), "dividend": times * d["events"][ex][0], "split": 1} | WHO
    d["tiingo"].loc[ex, "dividend"] = 0.0
    result, _ = run(d, events=[entry])
    assert result["events_resolved"][0]["step"] == step
    report, _ = fa.audit_all(all_funds(), make_rate(), ALL_ISSUER)
    report["funds"]["EFA"] = result
    text = fa.report_markdown(report)
    assert (f"WHOSE STEP DOES NOT DISAPPEAR, for the owner to read: {fa.iso(ex)}" in text) is (step == "REMAINS")


def test_d2_6_payments_lost_at_the_end_or_at_the_start_are_found():
    """The case of M5: they are in neither source, and the adjusted close does not have them either."""
    for lost in (lambda t: t.year >= 2023, lambda t: t.year <= 2007):
        d = fresh()
        events = {k: v for k, v in d["events"].items() if not lost(k)}
        d["tiingo"].loc[[k for k in d["events"] if lost(k)], "dividend"] = 0.0
        d["yahoo_events"] = dict(events)
        d["adjusted"] = loop_adjusted(d["tiingo"]["close"], events)
        result, _ = run(d)
        (case,) = result["doubtful"]
        assert "long gap" in case["why"]
        gap = {"fund": "EFA", "from": case["why"][-10:], "to": case["date"]} | WHO
        assert fa.iso(SESSIONS[0]) == gap["from"] or fa.iso(SESSIONS[-1]) == gap["to"]
        assert run(d, gaps=[gap])[0]["passes"]


def test_d2_6_the_ends_at_the_exact_limit():
    dates = [ts("2010-01-01") + pd.Timedelta(days=100 * k) for k in range(4)]
    events = {x: (0.1, 1.0) for x in dates}
    first, last = dates[0] - pd.Timedelta(days=150), dates[-1] + pd.Timedelta(days=150)
    one = pd.Timedelta(days=1)
    assert fa.long_gaps(events, first, last) == []
    assert fa.long_gaps(events, first - one, last + one) == [(first - one, dates[0]), (dates[-1], last + one)]


# --- addendum 3, E2 -----------------------------------------------------------------------------------

def test_e2_1_an_absurd_dividend_is_doubtful_and_can_be_resolved():
    d = fresh()
    ex = an_ex_date(d)
    true = d["events"][ex][0]
    d["tiingo"].loc[ex, "dividend"] = 500.0
    result, prices = run(d)
    assert not result["passes"] and not result["failures"] and prices["factor"].isna().all()
    assert fa.IMPOSSIBLE in {x["why"] for x in result["doubtful"] if x["date"] == fa.iso(ex)}
    entry = {"fund": "EFA", "date": fa.iso(ex), "dividend": true, "split": 1, "cause": fa.IMPOSSIBLE} | WHO
    result, prices = run(d, events=[entry])
    assert result["passes"] and prices["factor"].notna().all() and result["events_resolved"][0]["matches"] == "Yahoo"
    result, _ = run(d, events=[entry | {"dividend": 400.0}])    # resolved with another impossible amount
    assert not result["passes"] and fa.IMPOSSIBLE in {x["why"] for x in result["doubtful"]}


def absurd_close(whole_row):
    """The session before an ex-date has its close (or its four prices) divided by 1,000."""
    d = fresh()
    ex = an_ex_date(d)
    before = SESSIONS[SESSIONS.get_loc(ex) - 1]
    d["tiingo"].loc[before, ["open", "high", "low", "close"] if whole_row else ["close"]] /= 1000
    return d, ex, before


def test_e2_1_an_absurd_close_before_an_ex_date_is_resolved_with_the_close():
    d, ex, before = absurd_close(whole_row=True)
    result, _ = run(d)
    assert not result["passes"] and not result["failures"] and what(result, "close") == {fa.iso(before)}
    assert fa.IMPOSSIBLE in {x["why"] for x in result["doubtful"]}
    days = [{"fund": "EFA", "date": fa.iso(before), "field": "close", "use": "yahoo"} | OWNER]
    assert run(d, days=days)[0]["passes"]                       # the event was right: nothing else to resolve
    entry = {"fund": "EFA", "date": fa.iso(ex), "dividend": d["events"][ex][0], "split": 1, "cause": fa.IMPOSSIBLE} | WHO
    assert run(d, days=days, events=[entry])[0]["passes"]       # the issuer answered before the owner: still valid
    assert not run(d, events=[entry])[0]["passes"]              # and without the close it settles nothing
    d, ex, before = absurd_close(whole_row=False)               # only the close: A7 settles it with the ranges
    result, prices = run(d)
    assert result["passes"] and prices.at[before, "close_source"] == "yahoo"


def test_e2_1_the_way_out_if_tiingo_used_the_absurd_close_in_its_own_adjustment():
    d, ex, before = absurd_close(whole_row=True)
    true = d["events"][ex][0]
    events = {k: v for k, v in d["events"].items() if k != ex}  # its factor for that dividend was lost
    d["adjusted"] = loop_adjusted(BASE["EFA"]["tiingo"]["close"], events)
    d["adjusted"][before] /= 1000
    days = [{"fund": "EFA", "date": fa.iso(before), "field": "close", "use": "yahoo"} | OWNER]
    assert not run(d, days=days)[0]["passes"]
    event = {"fund": "EFA", "date": fa.iso(ex), "dividend": true, "split": 1}
    issuer_says = [event | {"cause": "step"} | WHO]
    result, _ = run(d, days=days, events=issuer_says)
    assert not result["passes"] and result["events_resolved"][0]["step"] == "REMAINS"
    result, prices = run(d, days=days, events=issuer_says, confirmations=[event | OWNER])
    assert result["passes"], result["doubtful"]
    assert any("STEP CONFIRMED BY THE OWNER" in e["by"] for e in result["adjusted_close_steps_explained"])
    np.testing.assert_allclose(prices["close"] * prices["factor"], BASE["EFA"]["adjusted"] / 0.97, rtol=1e-5)


def test_e2_2_a_resolved_event_that_leaves_its_step_needs_that_exact_confirmation():
    """The case of N3: ten times the true amount."""
    d = fresh()
    ex = an_ex_date(d)
    true = d["events"][ex][0]
    del d["yahoo_events"][ex]
    event = {"fund": "EFA", "date": fa.iso(ex), "dividend": 10 * true, "split": 1}
    result, _ = run(d, events=[event | WHO])
    assert not result["passes"] and "has not confirmed" in " ".join(x["why"] for x in result["doubtful"])
    for other in ({"dividend": 9 * true}, {"split": 2}, {"date": fa.iso(D)}):
        with pytest.raises(fa.ResolutionError, match="confirmation of"):                    # F4, R5
            run(d, events=[event | WHO], confirmations=[event | OWNER | other])
    result, _ = run(d, events=[event | WHO], confirmations=[event | OWNER])
    assert result["passes"] and result["events_resolved"][0]["confirmed"]
    with pytest.raises(fa.ResolutionError, match="other numbers"):                          # corrected later
        run(d, events=[event | WHO | {"dividend": true}], confirmations=[event | OWNER])
    result, _ = run(d, events=[event | WHO | {"dividend": true}])
    assert result["passes"] and not result["events_resolved"][0]["confirmed"]


def test_e2_2_an_event_whose_step_cannot_be_checked_needs_it_too():
    d = fresh()
    first = SESSIONS[0]
    d["yahoo_events"][first] = (0.3, 1.0)
    event = {"fund": "EFA", "date": fa.iso(first), "dividend": 0.0, "split": 1}
    result, _ = run(d, events=[event | WHO])
    assert not result["passes"] and result["events_resolved"][0]["step"] == "cannot be checked"
    assert run(d, events=[event | WHO], confirmations=[event | OWNER])[0]["passes"]


def test_e2_4_a_close_on_which_both_sources_agree_explains_nothing():
    """The case of N4: a dividend one session late in both sources, and no volume on the true ex-date."""
    d = fresh()
    ex = an_ex_date(d)
    late = SESSIONS[SESSIONS.get_loc(ex) + 1]
    amount = d["events"][ex][0]
    d["tiingo"].loc[[ex, late], "dividend"] = [0.0, amount]
    d["yahoo_events"][late] = d["yahoo_events"].pop(ex)
    d["tiingo"].loc[ex, "volume"] = 0.0
    result, _ = run(d)
    assert not result["passes"] and set(result["adjusted_close_steps_unexplained"]) == {fa.iso(ex), fa.iso(late)}


def test_e2_5_a_step_that_a_close_explains_is_not_a_cause():
    """The case of N5: an invented dividend beside a wrong close."""
    d = fresh()
    spoil_close(d, [D])
    assert run(d)[0]["passes"]
    for day in (D, SESSIONS[SESSIONS.get_loc(D) + 1]):
        event = {"fund": "EFA", "date": fa.iso(day), "dividend": 3.0, "split": 1}
        with pytest.raises(fa.ResolutionError, match="does not exist"):
            run(d, events=[event | {"cause": "step"} | WHO], confirmations=[event | OWNER])


def test_n12_the_session_before_a_step_does_not_have_that_cause():
    d, ex, amount, _ = disputed("step")
    before = SESSIONS[SESSIONS.get_loc(ex) - 1]
    entry = {"fund": "EFA", "date": fa.iso(before), "dividend": amount, "split": 1, "cause": "step"} | WHO
    with pytest.raises(fa.ResolutionError, match="does not exist"):
        run(d, events=[entry])


@pytest.mark.parametrize("n, every_year", [(2, True), (3, False)])
def test_e2_6_a_fund_with_fewer_than_three_payments_needs_every_year(n, every_year):
    d = fresh("VNQ")
    keep = [k for k in d["events"] if k.month == 6 and k.year in (2009, 2013, 2017)][:n]
    events = {k: d["events"][k] for k in keep}
    d["tiingo"]["dividend"] = [events.get(k, (0.0, 1.0))[0] for k in d["tiingo"].index]
    d["yahoo_events"] = dict(events)
    d["adjusted"] = loop_adjusted(d["tiingo"]["close"], events)
    years = [issuer_entry("VNQ", y, events) for y in range(2006, 2026)]
    result, _ = run(d, "VNQ", issuer_years=[y for y in years if y["year"] in fa.ISSUER_YEARS])
    assert what(result, "issuer") == ({str(y) for y in range(2006, 2026)} - {"2008", "2020"} if every_year else set())
    if every_year:
        assert run(d, "VNQ", issuer_years=years)[0]["passes"]


def test_e2_6_an_empty_gap_cannot_have_a_payment_inside():
    """The case of N9."""
    d, ex, amount, more = disputed("gap")
    event = {"fund": "EFA", "date": fa.iso(ex), "dividend": amount, "split": 1, "cause": "gap"} | WHO
    dates = sorted(k for k in d["events"])
    i = dates.index(ex)
    gap = {"fund": "EFA", "from": fa.iso(dates[i - 1]), "to": fa.iso(dates[i + 1])} | WHO
    assert run(d, gaps=[gap])[0]["passes"]
    with pytest.raises(fa.ResolutionError, match="payment inside"):
        run(d, events=[event], gaps=[gap], confirmations=more["confirmations"])
    with pytest.raises(fa.ResolutionError, match="payment inside"):
        run(d, gaps=[gap], issuer_years=issuer("EFA"))


def test_e2_7_days_without_high_low_or_volume_are_counted():
    d = fresh()
    d["tiingo"].loc[SESSIONS[100:103], ["high", "volume"]] = np.nan
    d["yahoo"].loc[SESSIONS[200:202], "low"] = np.nan
    d["yahoo"].loc[SESSIONS[300], "volume"] = 0.0               # no volume is C6, not a day without the number
    result, _ = run(d)
    assert result["days_without_high_low_or_volume"] == {"tiingo": 3, "yahoo": 2}
    report, _ = fa.audit_all(all_funds(EFA=d), make_rate(), ALL_ISSUER)
    assert "Days without high, low or volume: 3 in Tiingo, 2 in Yahoo" in fa.report_markdown(report)


# --- addendum 2, D2.7 and D3 --------------------------------------------------------------------------

def test_d2_7_payments_of_the_same_day_are_added():
    record = issuer("EFA")
    whole = record[0]["payments"][0]
    parts = [whole | {"amount": 0.4 * whole["amount"]}, whole | {"amount": 0.6 * whole["amount"]}]
    record[0]["payments"][:1] = parts
    assert run(fresh(), issuer_years=record)[0]["passes"]
    record[0]["payments"].pop(0)
    assert str(record[0]["year"]) in what(run(fresh(), issuer_years=record)[0], "issuer")


def test_d2_7_the_tolerance_is_taken_over_the_amount_of_tiingo():
    assert fa.dividends_agree(10.0, 10.05) and not fa.dividends_agree(10.0, 10.0502)
    assert fa.dividends_agree(10.05, 10.0) and fa.dividends_agree(10.0502, 10.0)


def test_d3_1_only_the_first_opens_from_march_2007_are_marked_to_trade():
    _, prices = run(fresh())
    firsts, _ = fa.month_edges(SESSIONS)
    assert list(prices.index[prices["open_trades"]]) == [d for d in firsts if d >= ts("2007-03-01")]
    assert prices["open_trades"].sum() == 225


# --- addendum, B1 -------------------------------------------------------------------------------------

@pytest.mark.parametrize("found, enough", [(95, True), (94, False)])
def test_b1_coverage_at_the_exact_limit(found, enough):
    case = fa.low_coverage(SESSIONS[:found], "few dates", sessions=SESSIONS[:100])
    assert case == (None if enough else {"case": "few dates", "found": 94, "expected": 100})


def test_b1_only_different_sessions_count():
    dates = SESSIONS[:94].append(SESSIONS[:1]).append(pd.DatetimeIndex([ts("2006-01-07")]))     # a repeat and a Saturday
    assert fa.low_coverage(dates, "few dates", sessions=SESSIONS[:100])["found"] == 94


def test_b1_dbc_counts_from_the_end_of_february_2006():
    late = SESSIONS[SESSIONS >= ts("2006-02-28")]
    assert fa.low_coverage(late[:4723], "few dates", "DBC") is None                # 95 % of 4,971 is 4,722.45
    assert fa.low_coverage(late[:4722], "few dates", "DBC") == {"case": "few dates", "found": 4722, "expected": 4971}
    early = SESSIONS[SESSIONS < ts("2006-02-28")]
    assert fa.low_coverage(late[:4722].append(early), "few dates", "DBC")["found"] == 4722


def test_b1_gld_may_have_no_dividend():
    assert fa.no_payment("GLD", []) is None and fa.no_payment("EFA", [0.0, 0.2]) is None
    assert fa.no_payment("EFA", [0.0, np.nan]) == fa.no_payment("EFA", []) == {"case": "no dividend", "found": 0, "expected": 1}


def test_without_the_issuer_nothing_passes():
    report, _ = fa.audit_all(all_funds(), make_rate())
    assert not report["passes"] and len(report["stops"]) == 7


def test_first_graded_month_stops_if_dbc_has_a_close_in_january():
    d = fresh("DBC")
    old = make_fund("EFA")["tiingo"].loc["2006-01-31":"2006-02-03"]
    d["tiingo"] = pd.concat([old, d["tiingo"]])
    report, _ = fa.audit_all(all_funds(DBC=d), make_rate(), ALL_ISSUER)
    assert report["first_graded_month"] is None and not report["passes"]
    assert "A4: the first graded month is not March 2007" in report["stops"]


def spoiled_audit():
    """Every kind of finding at once, so that every line of the report is written."""
    spy, efa, gld = fresh("SPY"), fresh("EFA"), doubtful_day()
    spy["tiingo"].loc[D, "open"] = round(spy["tiingo"].at[D, "high"] * 1.03, 2)
    spy["yahoo"].loc[SESSIONS[1000:1030], "close"] *= 1.002
    spy = drop_days(spy, [100, 101])
    gld["yahoo_events"][SESSIONS[50]] = (0.3, 1.0)
    ex = an_ex_date(efa)
    efa["tiingo"].loc[ex, "dividend"] = 0.0
    efa["yahoo"] = efa["yahoo"].drop(SESSIONS[300])
    efa["tiingo"].loc[D, "close"] *= 1.002
    efa["tiingo"].loc[D, "high"] += 5
    efa["yahoo"].loc[D, "high"] += 5
    rate = make_rate()
    rate[D] = 9.1234
    changed = {"SPY": spy, "EFA": efa, "GLD": gld}
    return changed, rate, fa.audit_all(all_funds(**changed), rate, ALL_ISSUER)[0]


def numbers_in(x, path=()):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from numbers_in(v, path + (k,))
    elif isinstance(x, list):
        for v in x:
            yield from numbers_in(v, path)
    elif isinstance(x, float):
        yield path[-1], x


def test_the_report_has_no_price_and_no_return():
    changed, rate, report = spoiled_audit()
    text = fa.report_markdown(report)
    everything = text + json.dumps(report)
    assert text.isascii() and "DOUBTFUL" in text and "FAILS" in text and "no witness" in text
    assert "Step explained: " in text and "for information (C4)" in text
    # 1. The only decimal numbers are the unsigned differences between sources, in percent.
    found = list(numbers_in(report))
    assert found and {k for k, _ in found} == {"diff_pct"} and all(v >= 0 for _, v in found)
    allowed = {f"{v:.3f}" for _, v in found}
    assert set(re.findall(r"-?\d+\.\d+", text)) <= allowed
    # 2. No price, volume, dividend, rate or daily return of the invented data is in it, with 2 to 6 decimals.
    tokens = set(re.findall(r"\d+\.\d+|\d+", everything))
    for fund in fa.FUNDS:
        d = changed.get(fund) or BASE[fund]
        values = set()
        for t in (d["tiingo"], d["yahoo"]):
            prices = t[["open", "high", "low", "close"]].to_numpy().ravel()
            values |= {f"{p:.{k}f}" for p in prices for k in (2, 4, 6)} | {str(p) for p in prices}
            values |= {str(int(v)) for v in t["volume"]}
            returns = np.abs(t["close"].pct_change().dropna().to_numpy())
            values |= {f"{x * m:.{k}f}" for x in returns for m in (1, 100) for k in (4, 6)}
        values |= {f"{v:.3f}" for v, _ in d["events"].values() if v} - allowed
        assert not tokens & values
    assert "9.1234" not in everything


# --- addendum 4 ---------------------------------------------------------------------------------------

def text_of(result, fund="EFA"):
    """The whole Markdown report, with ``result`` in the place of a healthy fund."""
    report, _ = fa.audit_all(all_funds(), make_rate(), ALL_ISSUER)
    report["funds"][fund] = result
    return fa.report_markdown(report)


@pytest.mark.parametrize("times", [1.19, 1.02, 0.98, 0.9])
def test_f1_an_amount_that_matches_no_source_waits_for_the_owner(times):
    """The case of R1: Yahoo lacks a dividend of about 0.5 % of the price, and the typed amount leaves no step."""
    d = fresh()
    ex = an_ex_date(d)
    true = d["events"][ex][0]
    del d["yahoo_events"][ex]
    event = {"fund": "EFA", "date": fa.iso(ex), "dividend": true, "split": 1}
    result, _ = run(d, events=[event | WHO])
    assert result["passes"] and result["events_resolved"][0]["matches"] == "Tiingo"
    wrong = event | {"dividend": times * true}
    result, _ = run(d, events=[wrong | WHO])
    (case,) = result["events_resolved"]
    assert (case["matches"], case["step"], case["confirmed"]) == ("neither", "none", False)
    assert not result["passes"] and what(result) == {fa.iso(ex)}
    result, prices = run(d, events=[wrong | WHO], confirmations=[wrong | OWNER])
    assert result["passes"] and result["events_resolved"][0]["confirmed"]
    assert not result["adjusted_close_steps_unexplained"]       # there was no step: the confirmation creates none


def test_f1_a_very_small_dividend_has_no_step_and_is_caught_too():
    """R1: 0.06 % of the price, typed 2.5 times larger."""
    d = fresh()
    ex = an_ex_date(d)
    small = round(0.0006 * d["tiingo"].at[ex, "close"], 3)
    d["tiingo"].loc[ex, "dividend"] = small
    del d["yahoo_events"][ex]
    d["adjusted"] = loop_adjusted(d["tiingo"]["close"], fa.table_events(d["tiingo"])[0])
    event = {"fund": "EFA", "date": fa.iso(ex), "dividend": small, "split": 1} | WHO
    assert run(d, events=[event])[0]["passes"]
    result, _ = run(d, events=[event | {"dividend": 2.5 * small}])
    assert not result["passes"] and result["events_resolved"][0]["step"] == "none"


@pytest.mark.parametrize("sent, seen, resolved, matches", [
    ((2.0, 1.0), (2.0, 1.0), (2.01, 1.0), "both"), ((2.0, 1.0), (2.0, 1.0), (2.0101, 1.0), "neither"),
    ((0.1, 1.0), (0.2, 1.0), (0.101, 1.0), "Tiingo"), ((0.1, 1.0), (0.2, 1.0), (0.2, 1.0), "Yahoo"),
    ((0.1, 1.0), (0.1, 1.0), (0.1, 2.0), "neither"), ((0.0005, 1.0), (0.0, 1.0), (0.0, 1.0), "Yahoo"),
    (None, (0.1, 1.0), (0.1, 1.0), "Yahoo"), (None, (0.1, 1.0), (0.3, 1.0), "neither")])
def test_f1_the_match_has_the_tolerance_of_a8(sent, seen, resolved, matches):
    assert fa.matching_sources(sent, seen, resolved) == matches


def test_f1_in_the_units_of_the_day_for_yahoo():
    """Before the 2-for-1 split, Yahoo sends half the amount. What is compared is the one that was paid."""
    d = fresh("SPY")
    ex = an_ex_date(d, 2009)
    true = d["events"][ex][0]
    d["tiingo"].loc[ex, "dividend"] = 0.0
    event = {"fund": "SPY", "date": fa.iso(ex), "dividend": true, "split": 1} | WHO
    result, _ = run(d, "SPY", events=[event])
    assert result["passes"] and result["events_resolved"][0]["matches"] == "Yahoo"
    assert run(d, "SPY", events=[event | {"dividend": true / 2}])[0]["events_resolved"][0]["matches"] == "neither"


def two_faults(invented):
    """R2: the closes of an ex-date differ by 0.1 %, and the next day both sources may have an invented dividend."""
    d = fresh()
    ex = an_ex_date(d)
    after = SESSIONS[SESSIONS.get_loc(ex) + 1]
    spoil_close(d, [ex], 1.001)
    if invented:
        d["tiingo"].loc[after, "dividend"] = 2.0
        d["yahoo_events"][after] = (2.0, 1.0)
    del d["yahoo_events"][ex]
    return d, ex, after


def test_f2_a_confirmation_does_not_hide_another_wrong_dividend_beside_it():
    d, ex, after = two_faults(True)
    event = {"fund": "EFA", "date": fa.iso(ex), "dividend": 2 * d["events"][ex][0], "split": 1}
    result, _ = run(d, events=[event | WHO], confirmations=[event | OWNER])
    assert result["events_resolved"][0]["confirmed"] and not result["passes"]
    assert any("another event to resolve (F2)" in x["why"] for x in result["doubtful"])
    # the opposite case: the same confirmation, without the invented dividend, covers its whole step
    d, ex, after = two_faults(False)
    result, _ = run(d, events=[event | WHO], confirmations=[event | OWNER])
    assert result["passes"] and result["events_resolved"][0]["step"] == "REMAINS"
    assert "STEP CONFIRMED BY THE OWNER" in " ".join(e["by"] for e in result["adjusted_close_steps_explained"])


@pytest.mark.parametrize("size, covered", [(0.0009, True), (0.0012, False)])
@pytest.mark.parametrize("sign", [1, -1])
def test_f2_what_is_left_of_the_step_has_the_limit_of_a3(size, covered, sign):
    d = fresh()
    ex = an_ex_date(d)
    del d["yahoo_events"][ex]
    d["adjusted"][d["adjusted"].index >= ex] *= 1 + sign * size
    event = {"fund": "EFA", "date": fa.iso(ex), "dividend": 5 * d["events"][ex][0], "split": 1}
    result, _ = run(d, events=[event | WHO], confirmations=[event | OWNER])
    assert result["passes"] is covered and result["events_resolved"][0]["step"] == "REMAINS"
    assert bool(result["adjusted_close_steps_unexplained"]) is not covered


@pytest.mark.parametrize("convention", CONVENTIONS)
def test_f2_with_each_of_the_two_conventions(convention):
    d = make_volatile_fund(convention)
    ex = [k for k in d["events"] if k.year not in fa.ISSUER_YEARS]
    t = d["tiingo"]["close"]
    ex = max(ex, key=lambda k: abs(np.log(t[k] / t[SESSIONS[SESSIONS.get_loc(k) - 1]])))    # the day that moves most
    del d["yahoo_events"][ex]
    event = {"fund": "VNQ", "date": fa.iso(ex), "dividend": 4 * d["events"][ex][0], "split": 1}
    result, _ = run(d, "VNQ", events=[event | WHO], confirmations=[event | OWNER])
    assert result["passes"], result["doubtful"]


def test_f2_the_change_of_a_close_that_the_source_used_in_its_factor():
    """Tiingo used a close 60 % too low before the ex-date. Its factor is possible and wrong: that change is covered."""
    d = fresh()
    ex = an_ex_date(d)
    before = SESSIONS[SESSIONS.get_loc(ex) - 1]
    d["tiingo"].loc[before, ["open", "high", "low", "close"]] *= 0.4
    d["adjusted"] = loop_adjusted(d["tiingo"]["close"], d["events"])
    days = [{"fund": "EFA", "date": fa.iso(before), "field": "close", "use": "yahoo"} | OWNER]
    event = {"fund": "EFA", "date": fa.iso(ex), "dividend": d["events"][ex][0], "split": 1, "cause": "step"}
    result, _ = run(d, days=days, events=[event | WHO])
    assert not result["passes"] and result["events_resolved"][0]["matches"] == "both"
    result, prices = run(d, days=days, events=[event | WHO], confirmations=[event | OWNER])
    assert result["passes"], result["doubtful"]
    np.testing.assert_allclose(prices["close"] * prices["factor"], BASE["EFA"]["adjusted"] / 0.97, rtol=1e-5)


@pytest.mark.parametrize("beside, passes", [(None, True), (2, True), (1, False), (-1, False)])
def test_f2_2_an_impossible_factor_is_covered_only_without_another_event_beside_it(beside, passes):
    """E2.1: Tiingo used an absurd close in its own adjustment. ``beside``: sessions to another, right, dividend."""
    d, ex, before = absurd_close(whole_row=True)
    i = SESSIONS.get_loc(ex)
    good = {k: v for k, v in d["events"].items() if k != ex}
    if beside:
        other = SESSIONS[i + beside]
        good[other] = (0.3, 1.0)
        d["tiingo"].loc[other, "dividend"] = 0.3
        d["yahoo_events"][other] = (0.3, 1.0)
    if beside == -1:                                            # that dividend is on the very day of the absurd close
        assert other == before
    d["adjusted"] = loop_adjusted(BASE["EFA"]["tiingo"]["close"], good)
    d["adjusted"][before] /= 1000
    days = [{"fund": "EFA", "date": fa.iso(before), "field": "close", "use": "yahoo"} | OWNER]
    event = {"fund": "EFA", "date": fa.iso(ex), "dividend": d["events"][ex][0], "split": 1, "cause": "step"}
    result, _ = run(d, days=days, events=[event | WHO], confirmations=[event | OWNER])
    assert result["passes"] is passes, result["doubtful"]
    (case,) = result["events_resolved"]
    assert case["tiingo_factor_impossible"]
    text = text_of(result).split("## To read first\n\n")[1]
    assert text.startswith("- CONFIRMED STEP THAT CANNOT BE MEASURED") and f"EFA {fa.iso(ex)}" in text.splitlines()[0]
    if not passes:
        assert any("another event is beside it (F2)" in x["why"] for x in result["doubtful"])


def test_f2_2_another_event_in_the_same_stretch_of_resolved_closes_is_not_covered_either():
    d, ex, before = absurd_close(whole_row=True)
    i = SESSIONS.get_loc(ex)
    other = SESSIONS[i + 2]
    spoil_close(d, SESSIONS[i:i + 2], 1.002)                    # the ratio is only good again on the day of the other one
    d["tiingo"].loc[other, "dividend"] = 2.0
    d["yahoo_events"][other] = (2.0, 1.0)                       # invented: the adjusted close does not have it
    d["adjusted"] = loop_adjusted(BASE["EFA"]["tiingo"]["close"], {k: v for k, v in d["events"].items() if k != ex})
    d["adjusted"][before] /= 1000
    days = [{"fund": "EFA", "date": fa.iso(before), "field": "close", "use": "yahoo"} | OWNER]
    event = {"fund": "EFA", "date": fa.iso(ex), "dividend": d["events"][ex][0], "split": 1, "cause": "step"}
    result, _ = run(d, days=days, events=[event | WHO], confirmations=[event | OWNER])
    assert not result["passes"]


@pytest.mark.parametrize("dividend, split, prev, factors", [
    (1.0, 1.0, 100.0, (0.99, 50 / 51)), (0.0, 2.0, np.nan, (0.5, 0.5)), (0.5, 2.0, 100.0, (0.495, 50 / 50.5 / 2)),
    (1.0, 1.0, 0.0, None), (1.0, 1.0, np.nan, None), (100.0, 1.0, 100.0, None)])
def test_f2_the_two_factors_by_hand(dividend, split, prev, factors):
    got = fa.both_factors(dividend, split, prev, 50.0)
    assert got == (None if factors is None else pytest.approx(factors))


def late_dividend(how):
    """R3: a dividend one session late in both sources, with the close of the true ex-date ``kept`` or taken from Yahoo."""
    d = fresh()
    ex = an_ex_date(d)
    late = SESSIONS[SESSIONS.get_loc(ex) + 1]
    amount = d["events"][ex][0]
    d["tiingo"].loc[[ex, late], "dividend"] = [0.0, amount]
    d["yahoo_events"][late] = d["yahoo_events"].pop(ex)
    if how == "kept":
        spoil_close(d, [ex], 1.001)
    else:
        d["tiingo"] = d["tiingo"].drop(ex)
    return d, ex, late


@pytest.mark.parametrize("how", ["kept", "taken from Yahoo"])
def test_f3_the_late_dividend_that_passes_is_listed_to_be_read(how):
    d, ex, late = late_dividend(how)
    result, _ = run(d)
    assert result["passes"] and result["closes_beside_ex_dates"] == [
        {"date": fa.iso(ex), "resolution": how, "ex_dates": [fa.iso(late)]}]
    first = text_of(result).split("## The seven funds")[0]
    assert f"ex-date (F3): EFA {fa.iso(ex)}, {how}, ex-date {fa.iso(late)}" in first


@pytest.mark.parametrize("distance, listed", [(-2, False), (-1, True), (0, True), (1, True), (2, False)])
def test_f3_only_within_one_session_of_an_ex_date(distance, listed):
    d = fresh()
    i = SESSIONS.get_loc(an_ex_date(d))
    spoil_close(d, [SESSIONS[i + distance]])
    result, _ = run(d)
    assert result["close_disagreements"] == 1 and bool(result["closes_beside_ex_dates"]) is listed
    assert ("(F3)" in text_of(result)) is listed


def test_f3_other_ways_of_resolving_a_close_are_listed_and_a_healthy_fund_has_none():
    d = fresh()
    ex = an_ex_date(d)
    d["tiingo"].loc[ex, "volume"] = 0.0                         # both sources agree, and C6 sent it to A7
    assert [c["resolution"] for c in run(d)[0]["closes_beside_ex_dates"]] == ["kept"]
    d["yahoo"] = d["yahoo"].drop(ex)                            # doubtful, until the owner decides
    assert not run(d)[0]["closes_beside_ex_dates"]
    days = [{"fund": "EFA", "date": fa.iso(ex), "field": "close", "use": "tiingo"} | OWNER]
    assert [c["resolution"] for c in run(d, days=days)[0]["closes_beside_ex_dates"]] == ["owner: tiingo"]
    result, _ = run(fresh())
    assert result["closes_beside_ex_dates"] == []
    assert "## To read first\n\n- none\n" in text_of(result)


def test_f4_r5_a_gap_that_is_not_in_doubt_is_refused():
    d, ex, _, _ = disputed("gap")
    dates = sorted(d["events"])
    i = dates.index(ex)
    good = {"fund": "EFA", "from": fa.iso(dates[i - 1]), "to": fa.iso(dates[i + 1])} | WHO
    assert run(d, gaps=[good])[0]["passes"]
    for a, b in ((dates[i + 1], dates[i + 2]), (dates[i - 1], ex)):         # a usual one, and other dates than the case
        with pytest.raises(fa.ResolutionError, match="not in doubt"):
            run(d, gaps=[good, good | {"from": fa.iso(a), "to": fa.iso(b)}])
    with pytest.raises(fa.ResolutionError, match="not in doubt"):
        run(fresh("EEM"), "EEM", gaps=[good | {"fund": "EEM", "from": "2010-01-05", "to": "2010-01-06"}])


def test_f4_r5_a_confirmation_that_is_not_needed_is_refused():
    d = fresh()
    ex = an_ex_date(d)
    del d["yahoo_events"][ex]
    event = {"fund": "EFA", "date": fa.iso(ex), "dividend": d["events"][ex][0], "split": 1}
    assert run(d, events=[event | WHO])[0]["passes"]
    with pytest.raises(fa.ResolutionError, match="is not needed"):
        run(d, events=[event | WHO], confirmations=[event | OWNER])
    with pytest.raises(fa.ResolutionError, match="not of a resolved event"):
        run(fresh(), confirmations=[event | OWNER])


@pytest.mark.parametrize("ticker, name", [("None", NAMES["EFA"]), ("EFA", "None"), ("None", "None")])
def test_f4_r6_a_ticker_or_a_name_saved_as_none_waits_for_the_owner(ticker, name):
    result, _ = run(fresh(), ticker=ticker, name=name)
    assert not result["passes"] and not result["failures"] and what(result, "name") == {"-"}
    decided = [{"fund": "EFA", "name": name} | OWNER]
    assert run(fresh(), ticker=ticker, name=name, names=decided)[0]["passes"]
    assert not run(fresh(), ticker=ticker, name=name, names=[decided[0] | {"fund": "EEM"}])[0]["passes"]
    if name == "None":                                          # another ticker never passes, with any name
        assert run(fresh(), ticker="EFAV", name=name, names=decided)[0]["failures"]


def test_f4_r7_an_adjusted_close_of_zero_is_not_valid():
    d = fresh()
    d["adjusted"][D] = 0.0
    assert np.isnan(scaled(d)[D]) and scaled(d).notna().sum() == len(SESSIONS) - 1
    result, _ = run(d)
    assert not result["passes"] and what(result) == {fa.iso(D)}
    d["adjusted"].iloc[-1] = 0.0                                # nor is it the one that divides the others
    assert scaled(d).iloc[-2] == 1.0


def test_f5_a_fund_like_dbc_that_starts_one_session_earlier_in_tiingo():
    """A4 and reading 6 of addendum 1: it counts from the first row of Tiingo, and that session has no witness."""
    d = fresh("DBC")
    first, second = ts("2006-02-03"), d["tiingo"].index[0]
    assert fa.iso(second) == "2006-02-06"
    row = d["tiingo"].iloc[[0]].set_axis(pd.DatetimeIndex([first], name="date")) + [0.1, 0.1, 0.1, 0.1, 7, 0, 0]
    d["tiingo"] = pd.concat([row, d["tiingo"]])
    d["adjusted"] = loop_adjusted(d["tiingo"]["close"], d["events"])
    report, final = fa.audit_all(all_funds(DBC=d), make_rate(), ALL_ISSUER)
    result = report["funds"]["DBC"]
    assert report["passes"] and report["first_graded_month"] == "2007-03" and result["first_row"] == "2006-02-03"
    assert result["sessions_expected"] == 4987 and result["days_without_witness"] == result["close_disagreements"] == 1
    assert not result["replaced_days"] and final["DBC"]["prices"]["close_source"].iloc[0] == "tiingo"
    d["tiingo"] = d["tiingo"].drop(second)                      # a hole after its first row is a missing day (A6)
    result, _ = run(d, "DBC")
    assert result["passes"] and result["replaced_days"] == ["2006-02-06"]
    d["yahoo"] = d["yahoo"].drop(second)
    assert run(d, "DBC")[0]["missing_in_both"] == ["2006-02-06"] and not run(d, "DBC")[0]["passes"]


def test_the_report_puts_first_what_the_owner_must_read():
    d = fresh()
    a, b = an_ex_date(d), an_ex_date(d, 2015)
    del d["yahoo_events"][a], d["yahoo_events"][b]
    spoil_close(d, [an_ex_date(d, 2017)])
    typed = {"fund": "EFA", "date": fa.iso(a), "dividend": 1.1 * d["events"][a][0], "split": 1}
    owner = {"fund": "EFA", "date": fa.iso(b), "dividend": d["events"][b][0], "split": 1} | NO_RECORD
    for confirmations, state in (([], "NOT CONFIRMED"), ([typed | OWNER], "confirmed by the owner")):
        result, _ = run(d, events=[typed | WHO, owner], confirmations=confirmations)
        text = text_of(result)
        assert text.index("**Result") < text.index("## To read first") < text.index("- Expected sessions") < text.index("## EFA")
        lines = text.split("## To read first\n\n")[1].split("\n\n")[0].splitlines()
        assert lines[0].startswith("- Resolved event that matches neither source (F1): EFA") and lines[0].endswith(state)
        assert [("confirmed by the owner (E2.2" in x) for x in lines].count(True) == len(confirmations)
        assert f"without a record of the issuer (D2.1): EFA {fa.iso(b)}" in lines[-2] and "(F3)" in lines[-1]
        assert not re.search(r"\d\.\d{2,}", " ".join(lines))    # no amount and no price
