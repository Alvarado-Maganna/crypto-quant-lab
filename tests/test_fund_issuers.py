"""How the audit of Phase 8 M1 uses the records of the issuers (addenda 9, M2 and M4, 10, N1, N4 and N5, and 11, P1, P2 and P4) and what the
report says first, on invented data."""
import copy

import pytest

from fund_fakes import NAMES, OWNER, SESSIONS, WHO, issuer_entry, loop_adjusted, make_rate, ts
from src import fund_audit as fa
from test_fund_audit import ALL_ISSUER, BASE, all_funds, fresh, issuer, no_network, run, text_of, what  # noqa: F401

DAY = fa.UNITS_SPLIT_DAY
SPLIT = {"fund": "EEM", "date": "2008-07-24", "dividend": 0, "split": 3, "cause": "sources differ"} | WHO


# --- M2. units of EEM ---------------------------------------------------------------------------------

def eem(yahoo_split=9.0):
    """EEM with its split of 3 for 1, and another factor in Yahoo: the case that is pending."""
    d = fresh("EEM")
    t, before = d["tiingo"], SESSIONS < DAY
    for c in ("open", "high", "low", "close", "dividend"):
        t.loc[before, c] = (t.loc[before, c] * 3).round(4)
    t.loc[DAY, "split"] = 3.0
    d["events"] = fa.table_events(t)[0]
    d["adjusted"] = 0.97 * loop_adjusted(t["close"], d["events"])
    # Yahoo gives its prices divided by 3, and each dividend divided by the same
    d["yahoo_events"] = {k: (v / 3 if k < DAY else v, s) for k, (v, s) in d["events"].items()} | {DAY: (0.0, yahoo_split)}
    return d


def record(d, how):
    """The 20 years of the issuer. ``how(date, amount)``: the amount as its table shows it."""
    return [{"fund": "EEM", "year": y, "payments": [{"date": fa.iso(k), "amount": how(k, v)} for k, (v, _) in d["events"].items()
                                                     if v and k.year == y]} | WHO for y in range(2006, 2026)]


def divided(k, v):
    return v / 3 if k < DAY else v


@pytest.mark.parametrize("how, used", [(lambda k, v: v, "as they come"), (divided, "all multiplied by 3")])
def test_m2_all_as_they_come_or_all_by_three(how, used):
    d = eem()
    result, _ = run(d, "EEM", events=[SPLIT], issuer_years=record(d, how))
    assert result["passes"], result["doubtful"]
    come, by_three = (10, 0) if used == "as they come" else (0, 10)
    assert result["issuer_units"] == {"used": used, "payments": 10, "agree_as_they_come": come, "agree_multiplied": by_three,
                                      "factor_settled": True}
    text = text_of(result, "EEM")
    assert f"(M2 and P1): 10. They agree with Tiingo: {come} as they come and {by_three} multiplied by 3. Taken {used}." in text
    # N5, with the words of the addendum, near the top and in the fund
    limit = ("The units before the split were chosen because they agree with Tiingo. An error of exactly 3 times in both sources would "
             "not be seen.")
    assert limit in words_of(10) and text.count(limit) == 2 and limit in text.split("## To read first")[0]


def words_of(addendum):
    rules = fa.__file__.replace("\\", "/").rsplit("/", 2)[0] + f"/experiments/phase-8-m1-audit-rules-addendum-{addendum}.md"
    with open(rules, encoding="utf-8") as f:
        return " ".join(f.read().replace("**", "").split())


def mixed(k, v):
    return v / 3 if k < ts("2007-09-01") else v


def mixed_the_other_way(k, v):
    return v / 3 if ts("2007-09-01") <= k < DAY else v


def after_too(k, v):
    return v / 3


def one_wrong(k, v):
    return v / 3 * (1.02 if k.year == 2007 and k.month == 6 else 1) if k < DAY else v


BY_3, UNKNOWN = "all multiplied by 3", "the same number of them agree"


@pytest.mark.parametrize("how, used, counts, years", [
    (mixed, BY_3, (4, 6), {"2007", "2008"}), (mixed_the_other_way, "as they come", (6, 4), {"2007", "2008"}),
    (after_too, BY_3, (0, 10), {str(y) for y in range(2008, 2026)}), (one_wrong, BY_3, (0, 9), {"2007"})])
def test_p1_the_way_in_which_more_agree_is_used_for_all_and_the_others_are_differences(how, used, counts, years):
    d = eem()
    result, _ = run(d, "EEM", events=[SPLIT], issuer_years=record(d, how))
    units = result["issuer_units"]
    assert not result["passes"] and what(result, "issuer") == years == {x["date"][:4] for x in result["issuer_differences"]}
    assert units["used"] == used and (units["agree_as_they_come"], units["agree_multiplied"]) == counts
    text = text_of(result, "EEM")                                       # N5 also if a payment differs
    assert text.count(fa.WEAKER_UNITS) == 2 and f"{counts[0]} as they come and {counts[1]} multiplied by 3. Taken {used}." in text


def tie(k, v):
    return v / 3 if k < ts("2007-06-01") else v


def none_agrees(k, v):
    return v / 9 if k < DAY else v


@pytest.mark.parametrize("how, counts", [(tie, (5, 5)), (none_agrees, (0, 0))])
def test_p1_a_tie_or_none_that_agrees_does_not_pass_even_if_every_difference_is_settled(how, counts):
    d = eem()
    years = record(d, how)
    result, _ = run(d, "EEM", events=[SPLIT], issuer_years=years)
    units = result["issuer_units"]
    assert units["used"] is None and (units["agree_as_they_come"], units["agree_multiplied"]) == counts
    assert "2008-07-24" in what(result, "issuer") and any(UNKNOWN in x["why"] for x in result["doubtful"])
    text = text_of(result, "EEM")
    assert "THE UNITS ARE NOT KNOWN, and EEM does not pass" in text and fa.WEAKER_UNITS not in text
    wrong = {x["date"] for x in result["issuer_differences"]}
    events = [settled(p["date"], p["amount"]) for e in years for p in e["payments"] if p["date"] in wrong]
    result, _ = run(d, "EEM", events=[SPLIT, *events], issuer_years=years, confirmations=[e | OWNER for e in events])
    assert not result["passes"] and what(result, "issuer") == {"2008-07-24"} and not what(result)


def test_p1_the_split_is_settled_and_the_issuer_has_no_old_payment():
    d = eem()
    result, _ = run(d, "EEM", events=[SPLIT], issuer_years=[
        e | {"payments": [p for p in e["payments"] if ts(p["date"]) >= DAY]} for e in record(d, divided)])
    assert result["issuer_units"]["used"] is None and "2008-07-24" in what(result, "issuer")


def settled(date, amount):
    return {"fund": "EEM", "date": date, "dividend": amount, "split": 1, "cause": "issuer year"} | WHO


def old_one_wrong(k, v):
    return divided(k, v) * (1.05 if (k.year, k.month) == (2006, 6) else 1)


def test_p1_the_difference_is_settled_with_the_payment_of_the_issuer_in_the_units_of_the_day():
    """The first case of M-1 of the tenth review: now it passes, with the amount of the issuer."""
    d = eem()
    years = record(d, old_one_wrong)
    result, _ = run(d, "EEM", events=[SPLIT], issuer_years=years)
    (found,) = result["issuer_differences"]
    assert found["date"][:7] == "2006-06" and found["why"] == "the amounts differ" and what(result, "issuer") == {"2006"}
    table = next(p["amount"] for p in years[0]["payments"] if p["date"] == found["date"])
    event = settled(found["date"], table * 3)
    result, _, events = audit_with_events(d, [SPLIT, event], years, [event | OWNER])
    assert result["passes"], result["doubtful"]
    assert events.loc[ts(found["date"]), "dividend"] == pytest.approx(1.05 * d["events"][ts(found["date"])][0])
    others = [k for k, (v, _) in d["events"].items() if v and fa.iso(k) != found["date"]]
    assert all(events.loc[k, "dividend"] == d["events"][k][0] for k in others)
    assert fa.WEAKER_UNITS in text_of(result, "EEM") and result["issuer_differences"] == [found]
    # in the units after the split it is never settled, and Tiingo's own amount does not settle it either
    for amount in (table, d["events"][ts(found["date"])][0]):
        event = settled(found["date"], amount)
        result, _ = run(d, "EEM", events=[SPLIT, event], issuer_years=years, confirmations=[event | OWNER] * (amount == table))
        assert not result["passes"] and "2006" in what(result, "issuer")


def test_p1_all_the_old_payments_at_a_third_of_their_value_do_not_pass():
    """The second case of M-1: it passed with wrong dividends."""
    d = eem()
    years = record(d, old_one_wrong)
    events = [settled(p["date"], p["amount"]) for e in years for p in e["payments"] if ts(p["date"]) < DAY]
    assert len(events) == 10
    one = next(e for e in events if e["date"][:7] == "2006-06")
    result, _ = run(d, "EEM", events=[SPLIT, one], issuer_years=years, confirmations=[one | OWNER])
    assert not result["passes"] and what(result, "issuer") == {"2006"}
    with pytest.raises(fa.ResolutionError, match="does not exist that day"):
        run(d, "EEM", events=[SPLIT, *events], issuer_years=years, confirmations=[e | OWNER for e in events])
    for cause in ("sources differ", "step", "gap"):                     # no other cause opens the way
        others = [e | {"cause": cause} for e in events]
        with pytest.raises(fa.ResolutionError, match="does not exist that day"):
            run(d, "EEM", events=[SPLIT, *others], issuer_years=years, confirmations=[e | OWNER for e in others])


def test_p4_the_record_multiplied_by_hand_is_refused():
    """The third case of M-1: the audit stops, because the table of the issuer does not say that."""
    d = eem()
    table = {"funds": {"EEM": {"payments": [{"ex_date": p["date"], "amount": p["amount"]}
                                            for e in record(d, old_one_wrong) for p in e["payments"]]}}}
    fa.check_the_two_records(fa.read_resolutions({"issuer_years": record(d, old_one_wrong)}), table)
    by_hand = record(d, lambda k, v: old_one_wrong(k, v) * (3 if k < DAY else 1))
    with pytest.raises(fa.ResolutionError, match="EEM 2006: .*do not say the same"):
        fa.check_the_two_records(fa.read_resolutions({"issuer_years": by_hand}), table)


def audit_with_events(d, events, years, confirmations=()):
    res = {"events": events, "issuer_years": years, "confirmations": list(confirmations)}
    return fa.audit_fund("EEM", d["tiingo"], d["yahoo"], d["yahoo_events"], ticker="EEM", name=NAMES["EEM"],
                         adjusted=fa.scaled_adjusted_close(d["adjusted"].reindex(d["tiingo"].index)),
                         resolutions=fa.read_resolutions(res), sessions=SESSIONS)


def test_m2_a_payment_on_another_date_is_not_hidden_by_the_units():
    d = eem()
    years = record(d, divided)
    moved = years[1]["payments"][1]
    moved["date"] = fa.iso(SESSIONS[SESSIONS.get_loc(ts(moved["date"])) + 1])
    result, _ = run(d, "EEM", events=[SPLIT], issuer_years=years)
    assert what(result, "issuer") == {"2007"} and result["issuer_units"]["agree_multiplied"] == 9
    assert [x["why"] for x in result["issuer_differences"]] == ["only in Tiingo", "only in the record of the issuer"]


def test_m2_without_the_split_of_the_issuer_nothing_is_multiplied():
    d = eem()
    result, _ = run(d, "EEM", issuer_years=record(d, divided))
    assert result["issuer_units"] == {"used": None, "payments": 10, "agree_as_they_come": 0, "agree_multiplied": 10, "factor_settled": False}
    assert any("the split is not settled with the issuer" in x["why"] for x in result["doubtful"])
    assert "THE UNITS ARE NOT KNOWN" in text_of(result, "EEM") and {"2007", "2008"} <= what(result, "issuer")


def test_m2_is_only_for_eem_and_leaves_no_trace_without_a_record():
    d = fresh("IEF")
    years = issuer("IEF")
    for p in years[1]["payments"]:
        p["amount"] /= 3
    result, _ = run(d, "IEF", issuer_years=years)
    assert "2007" in what(result, "issuer") and "issuer_units" not in result
    assert "issuer_units" not in run(eem(), "EEM", issuer_years=[])[0]


# --- M4. totals of VNQ --------------------------------------------------------------------------------

def total(first, last, times=1.0, **more):
    paid = sum(v for k, (v, _) in BASE["VNQ"]["events"].items() if ts(first) <= k <= ts(last))
    return {"fund": "VNQ", "from": first, "to": last, "total": paid * times} | WHO | more


FISCAL = [("2007-02-01", "2008-01-31"), ("2008-02-01", "2009-01-31"), ("2020-01-01", "2020-12-31")]


EVERY = {str(y) for y in range(2006, 2026)}


def vnq(totals, d=None, years=()):
    return run(d or fresh("VNQ"), "VNQ", issuer_years=list(years), issuer_totals=totals)[0]


def test_m4_right_totals_check_the_two_years_and_the_report_says_that_it_is_weaker():
    result = vnq([total(*f) for f in FISCAL])
    assert result["passes"] and result["issuer_totals"]["years_checked"] == [2008, 2020] and not result["issuer_years_checked"]
    text = text_of(result, "VNQ")
    limit = ("This is weaker than A8: it checks the total and not each payment, and a payment with the same wrong date in both sources "
             "would not be seen.")
    more = ("The tolerance is taken over the total of the year. One payment can be wrong by several times what A8 allows, and two errors "
            "can cancel.")
    assert limit in words_of(9) and more in words_of(10)                # the words of M4 and N5
    assert text.count(limit) == text.count(more) == 2 and "**VNQ: 2008, 2020 checked only by the totals" in text.split("## To read first")[0]


@pytest.mark.parametrize("times, ok", [(1.004, True), (0.996, True), (1.006, False), (0.994, False)])
def test_m4_the_total_has_the_tolerance_of_a8(times, ok):
    result = vnq([total(*FISCAL[0]), total(*FISCAL[1], times=times), total(*FISCAL[2])])
    assert result["passes"] is ok and (ok or what(result, "issuer") == EVERY - {"2020"} | {"2009-01-31"})


@pytest.mark.parametrize("read", [[FISCAL[0]], [FISCAL[1]], [("2008-01-02", "2008-12-31")], [("2008-01-01", "2008-12-30")],
                                  [FISCAL[0], ("2008-02-02", "2009-01-31")]])
def test_n4_a_year_of_vnq_that_the_fiscal_years_do_not_cover_whole_does_not_count(read):
    """No payment is in January: point 1 of M4 alone would accept some of these."""
    result = vnq([*(total(*f) for f in read), total(*FISCAL[2])])
    assert what(result, "issuer") == {"2008"} and "do not cover the whole year (N4)" in result["doubtful"][0]["why"]


GLD_FISCAL = [["2007-10-01", "2008-09-30"], ["2008-10-01", "2009-09-30"]]


@pytest.mark.parametrize("fiscal, ok", [(GLD_FISCAL, True), (GLD_FISCAL[::-1], True), (GLD_FISCAL[:1], False), (GLD_FISCAL[1:], False),
                                        ([], False), (None, False), ([GLD_FISCAL[0], ["2008-10-02", "2009-09-30"]], False)])
def test_n4_a_year_of_gld_counts_only_if_its_fiscal_years_cover_it(fiscal, ok):
    years = issuer("GLD")
    del years[0]["fiscal_years"]
    years[0] |= {} if fiscal is None else {"fiscal_years": fiscal}
    result, _ = run(fresh("GLD"), "GLD", issuer_years=years)
    assert result["passes"] is ok and result["issuer_years_checked"] == ([2008, 2020] if ok else [2020])
    assert ok or what(result, "issuer") == {"2008"} and "do not cover the whole year (N4)" in result["doubtful"][0]["why"]


@pytest.mark.parametrize("fund, fiscal, why", [
    ("VNQ", GLD_FISCAL, "only for GLD"), ("GLD", [["2007-10-01", "2009-09-30"]], "must be one year"), ("GLD", 3, "wrong type"),
    ("GLD", [["2008-09-30", "2007-10-01"]], "must be one year"), ("GLD", [["2025-01-01", "2025-12-31"]], "dated after")])
def test_n4_fiscal_years_that_are_not_well_written_are_refused(fund, fiscal, why):
    with pytest.raises(fa.ResolutionError, match=why):
        fa.read_resolutions({"issuer_years": [issuer_entry(fund, 2008, {}) | {"fiscal_years": fiscal}]})


def test_n4_the_totals_must_also_agree_with_the_payments_finally_used():
    """L-3: a payment of 2008 is changed by a resolution that the owner confirms, and Tiingo agreed with the total."""
    d = fresh("VNQ")
    ex = next(k for k in d["events"] if k.year == 2008)
    event = {"fund": "VNQ", "date": fa.iso(ex), "dividend": 1.5 * d["events"][ex][0], "split": 1, "cause": "step"}
    d["adjusted"][d["adjusted"].index >= ex] *= 1.004                   # a step that needs an event
    result = run(d, "VNQ", issuer_years=[], issuer_totals=[total(*f) for f in FISCAL], events=[
        event | OWNER | {"reason": "no record"}], confirmations=[event | OWNER])[0]
    assert "2008" in what(result, "issuer") and result["issuer_totals"]["years_checked"] == [2020]
    assert [p["agrees"] for p in result["issuer_totals"]["periods"]] == [True, False, True]


def test_m4_a_wrong_total_waits_for_the_record_of_each_payment():
    bad = [total(*FISCAL[0]), total(*FISCAL[1], times=1.1), total(*FISCAL[2])]
    assert what(vnq(bad, years=issuer("VNQ", (2008, 2009))), "issuer") == EVERY - {"2008", "2009", "2020"}      # N1
    but = lambda *out: issuer("VNQ", [y for y in range(2006, 2026) if y not in out])                       # noqa: E731
    assert "2009-01-31" in what(vnq(bad, years=but(2009)), "issuer")    # that fiscal year ends in 2009
    assert vnq(bad, years=but())["passes"]


def test_m4_a_wrong_total_of_another_year_also_stops_the_fund():
    result = vnq([*(total(*f) for f in FISCAL), total("2015-01-01", "2015-12-31", times=2)])
    assert what(result, "issuer") == EVERY - {"2008", "2020"} | {"2015-12-31"} and not result["passes"]         # N1


def test_m4_both_sources_must_agree_on_each_payment():
    d = fresh("VNQ")
    ex = next(k for k in d["events"] if k.year == 2008)
    d["yahoo_events"][ex] = (d["yahoo_events"][ex][0] * 1.1, 1.0)
    event = {"fund": "VNQ", "date": fa.iso(ex), "dividend": d["events"][ex][0], "split": 1} | WHO
    result = run(d, "VNQ", issuer_years=[], issuer_totals=[total(*f) for f in FISCAL], events=[event])[0]
    assert what(result, "issuer") == {"2008"} and "do not agree on a payment" in result["doubtful"][0]["why"]


def test_m4_two_errors_that_cancel_in_the_total_are_still_seen_between_the_sources():
    d = fresh("VNQ")
    a, b = [k for k in d["events"] if k.year == 2008][:2]
    for k, move in ((a, 0.1), (b, -0.1)):
        d["tiingo"].loc[k, "dividend"] += move
    assert not vnq([total(*f) for f in FISCAL], d)["passes"]


def test_n5_two_errors_of_both_sources_that_cancel_pass_and_the_report_warns():
    d = fresh("VNQ")
    a, b = [k for k in d["events"] if k.year == 2008][:2]
    for k, move in ((a, 0.1), (b, -0.1)):
        d["tiingo"].loc[k, "dividend"] += move
        d["yahoo_events"][k] = (d["yahoo_events"][k][0] + move, 1.0)
    result = run(d, "VNQ", steps=False, issuer_years=[], issuer_totals=[total(*f) for f in FISCAL])[0]
    assert result["passes"] and "two errors can cancel" in text_of(result, "VNQ").split("## To read first")[0]


# --- N1. every year, and one difference opens the others ----------------------------------------------

def other_amount(fund, year, times=1.05):
    """The issuer has another amount for one payment of that year, and both sources agree on theirs."""
    record = issuer(fund, sorted({*fa.issuer_years(fund), year}))
    paid = next(e for e in record if e["year"] == year)["payments"][0]
    paid["amount"] *= times
    event = {"fund": fund, "date": paid["date"], "dividend": paid["amount"], "split": 1, "cause": "issuer year"}
    return record, event


def test_n1_another_payment_of_2010_in_efa_is_listed_and_settled_and_every_year_is_compared():
    record, event = other_amount("EFA", 2010)
    result, _ = run(fresh(), issuer_years=record)
    listed = [{"date": event["date"], "why": "the amounts differ"}]
    assert what(result, "issuer") == {"2010"} and result["issuer_differences"] == listed
    result, _ = run(fresh(), issuer_years=record, events=[event | WHO], confirmations=[event | OWNER])
    assert result["passes"] and result["issuer_differences"] == listed and result["issuer_years_checked"] == list(range(2006, 2026))
    assert f"(N1): {event['date']} (the amounts differ)" in text_of(result)


@pytest.mark.parametrize("fund", ["DBC", "VNQ"])
def test_n1_a_difference_in_2018_opens_every_year_of_the_other_funds(fund):
    record, event = other_amount(fund, 2018)
    left = EVERY - {"2018", *map(str, fa.issuer_years(fund))}
    assert what(run(fresh(fund), fund, issuer_years=record)[0], "issuer") == left | {"2018"}
    settled = {"events": [event | WHO], "confirmations": [event | OWNER]}
    assert what(run(fresh(fund), fund, issuer_years=record, **settled)[0], "issuer") == left             # settled, and still open
    whole = [e for e in issuer(fund, range(2006, 2026)) if e["year"] != 2018] + [e for e in record if e["year"] == 2018]
    assert run(fresh(fund), fund, issuer_years=whole, **settled)[0]["passes"]


def test_n1_an_event_of_the_issuer_that_changes_tiingo_also_opens_every_year():
    """M6 says "a payment of an issuer", and an event settled with the issuer is one."""
    d = fresh("DBC")
    ex = next(k for k in d["events"] if k.year == 2018)
    right = {"fund": "DBC", "date": fa.iso(ex), "dividend": d["events"][ex][0], "split": 1} | WHO
    years = issuer("DBC")
    d["yahoo_events"][ex] = (d["yahoo_events"][ex][0] * 1.1, 1.0)
    assert run(d, "DBC", issuer_years=years, events=[right])[0]["passes"]                       # Tiingo was right
    d["tiingo"].loc[ex, "dividend"] *= 1.1
    d["yahoo_events"][ex] = d["events"][ex]
    result = run(d, "DBC", issuer_years=years, events=[right])[0]
    assert what(result, "issuer") == {"2023", "2024", "2025"} and result["issuer_differences"][0]["date"] == fa.iso(ex)


def test_n1_the_kinds_of_difference():
    a, b, c = ts("2010-03-01"), ts("2010-06-01"), ts("2011-03-01")
    found = fa.issuer_differences({a: 0.5, c: 0.5}, {2010: {b: 0.5}}, {})
    assert found == [{"date": "2010-03-01", "why": "only in Tiingo"}, {"date": "2010-06-01", "why": "only in the record of the issuer"}]
    assert fa.issuer_differences({a: 0.5}, {2010: {a: 0.502}}, {}) == []


# --- P2. rounded amounts of DBC -----------------------------------------------------------------------

def dbc(amount, fund="DBC", year=2007):
    """An invented fund whose first payment of that year has exactly that amount in both sources."""
    d = fresh(fund)
    ex = next(k for k, (v, _) in d["events"].items() if v and k.year == year)
    d["tiingo"].loc[ex, "dividend"] = amount
    d["yahoo_events"][ex] = (amount, 1.0)
    d["events"] = fa.table_events(d["tiingo"])[0]
    return d, ex


def stated(d, ex, amount, decimals=None, years=range(2006, 2023), fund="DBC"):
    out = [issuer_entry(fund, y, d["events"]) for y in years]
    paid = next(p for e in out for p in e["payments"] if p["date"] == fa.iso(ex))
    paid |= {"amount": amount} | ({} if decimals is None else {"decimals": decimals})
    return out


@pytest.mark.parametrize("tiingo, ok", [(0.6149, True), (0.6151, False), (0.605, True), (0.6049, False), (0.615, False), (0.61, True)])
def test_p2_an_amount_with_two_decimals_agrees_if_tiingo_rounds_to_it(tiingo, ok):
    d, ex = dbc(tiingo)
    result, _ = run(d, "DBC", steps=False, issuer_years=stated(d, ex, 0.61, 2))
    assert result["passes"] is ok and bool(result["issuer_differences"]) is not ok
    assert what(result, "issuer") == (set() if ok else {"2007", "2023", "2024", "2025"})                # N1: it opens every year
    text = text_of(result, "DBC")
    assert text.count(fa.WEAKER_ROUNDED) == 2 and f"DBC: rounded amounts of {fa.iso(ex)} (P2)" in text.split("## To read first")[0]


@pytest.mark.parametrize("amount, decimals", [(0.61, None), (0.61, 4), (0.61, 5), (0.6101, 4)])
def test_p2_without_decimals_or_with_four_or_more_the_tolerance_is_the_one_of_a8(amount, decimals):
    d, ex = dbc(0.6149)
    result, _ = run(d, "DBC", steps=False, issuer_years=stated(d, ex, amount, decimals))
    assert not result["passes"] and result["issuer_differences"] == [{"date": fa.iso(ex), "why": "the amounts differ"}]
    assert "issuer_rounded" not in result and "less strict" not in text_of(result, "DBC")
    near, ex = dbc(0.612)
    assert run(near, "DBC", steps=False, issuer_years=stated(near, ex, amount, decimals))[0]["passes"]


def test_p2_three_decimals_are_rounded_to_three():
    assert fa.dividends_agree(0.6154, 0.615, 3) and not fa.dividends_agree(0.6156, 0.615, 3)


@pytest.mark.parametrize("fund", [f for f in fa.FUNDS if f not in ("DBC", "GLD")])
def test_p2_is_only_for_dbc(fund):
    d, ex = dbc(0.6149, fund)
    years = range(2006, 2026)
    assert not run(d, fund, steps=False, issuer_years=stated(d, ex, 0.61, None, years, fund))[0]["passes"]
    with pytest.raises(fa.ResolutionError, match="only for DBC"):
        run(d, fund, steps=False, issuer_years=stated(d, ex, 0.61, 2, years, fund))


@pytest.mark.parametrize("change", [{"decimals": 2.0}, {"decimals": True}, {"decimals": -1}, {"decimals": None}, {"decimals": 1}, {"decimals": "2"}])
def test_p2_decimals_that_are_not_the_ones_of_the_amount_are_refused(change):
    entry = issuer_entry("DBC", 2007, {}) | {"payments": [{"date": "2007-12-17", "amount": 0.76} | change]}
    with pytest.raises(fa.ResolutionError, match="decimals must be"):
        fa.read_resolutions({"issuer_years": [entry]})
    twice = [{"date": "2007-12-17", "amount": 0.5}, {"date": "2007-12-17", "amount": 0.26, "decimals": 2}]
    for payments in (twice, twice[::-1]):
        with pytest.raises(fa.ResolutionError, match="two payments of one day"):
            fa.read_resolutions({"issuer_years": [entry | {"payments": payments}]})


def test_p2_only_a_payment_of_tiingo_is_rounded_and_not_a_resolved_one():
    d, ex = dbc(0.70)
    years = stated(d, ex, 0.61, 2, range(2006, 2026))
    for amount, ok in ((0.61, True), (0.6149, False)):
        event = {"fund": "DBC", "date": fa.iso(ex), "dividend": amount, "split": 1, "cause": "issuer year"} | WHO
        result, _ = run(d, "DBC", steps=False, issuer_years=years, events=[event], confirmations=[event | OWNER])
        assert result["passes"] is ok, result["doubtful"]


def test_p2_a_rounded_amount_that_agrees_is_not_a_cause():
    d, ex = dbc(0.6149)
    event = {"fund": "DBC", "date": fa.iso(ex), "dividend": 0.61, "split": 1, "cause": "issuer year"} | WHO
    with pytest.raises(fa.ResolutionError, match="does not exist that day"):
        run(d, "DBC", steps=False, issuer_years=stated(d, ex, 0.61, 2), events=[event])


def test_p2_a_payment_of_2015_that_the_issuer_does_not_have_opens_every_year():
    years = [e | ({"payments": []} if e["year"] == 2015 else {}) for e in issuer("DBC")]
    result, _ = run(fresh("DBC"), "DBC", issuer_years=years)
    assert what(result, "issuer") == {"2015", "2023", "2024", "2025"}
    assert [(x["date"][:4], x["why"]) for x in result["issuer_differences"]] == [("2015", "only in Tiingo")]


# --- P4. the two records ------------------------------------------------------------------------------

def table_of(years):
    out: dict = {}
    for e in years:
        out.setdefault(e["fund"], {"payments": []})["payments"] += [{"ex_date": p["date"], "amount": p["amount"]} for p in e["payments"]]
    return {"funds": out}


@pytest.mark.parametrize("fund", fa.EVERY_YEAR_FUNDS)
def test_p4_both_records_must_say_the_same(fund):
    check = lambda years, table: fa.check_the_two_records(fa.read_resolutions({"issuer_years": years}), table)                 # noqa: E731
    years = ALL_ISSUER["issuer_years"]
    table = table_of(years)
    check(years, table)                                                 # VNQ, GLD and DBC are not in the real file: they are not looked at
    check(years, {"funds": {f: x for f, x in table["funds"].items() if f in fa.EVERY_YEAR_FUNDS}})
    check([], None)
    check([e for e in years if e["year"] != 2011], table)               # a year that is not written waits in the audit
    bad = "do not say the same"
    for change, why in ((lambda e: e["payments"][0].update(amount=e["payments"][0]["amount"] + 0.0001), bad),
                        (lambda e: e["payments"].pop(), bad), (lambda e: e["payments"].clear(), bad),
                        (lambda e: e["payments"][0].update(date="2011-01-03"), bad),
                        (lambda e: e["payments"].append({"date": "2011-01-03", "amount": 0.1}), bad)):
        other = copy.deepcopy(years)
        change(next(e for e in other if (e["fund"], e["year"]) == (fund, 2011)))
        with pytest.raises(fa.ResolutionError, match=f"{fund} 2011.*{why}") as error:
            check(other, table)
        assert "0." not in str(error.value)                             # no amount
    del table["funds"][fund]
    for record_ in (table, None):
        with pytest.raises(fa.ResolutionError, match="is not in the payments of the issuers"):
            check([e for e in years if e["fund"] == fund], record_)


def test_l1_the_report_never_says_none_when_a_total_differs_or_nothing_was_read():
    line = lambda r, f: next(x for x in text_of(r, f).split(f"\n## {f}\n")[1].splitlines() if x.startswith("- Differences between"))                   # noqa: E731
    bad = [total(*FISCAL[0]), total(*FISCAL[1], times=1.1), total(*FISCAL[2])]
    assert line(vnq(bad), "VNQ").endswith("(N1): a total of a fiscal year does not agree")
    assert line(vnq([total(*f) for f in FISCAL]), "VNQ").endswith("(N1): none")
    for f in fa.FUNDS:
        assert line(run(fresh(f), f, issuer_years=[])[0], f).endswith("NOT COMPARED, there is no record of the issuer")
        assert line(run(fresh(f), f, issuer_years=issuer(f))[0], f).endswith("(N1): none")


@pytest.mark.parametrize("change, why", [
    ({"fund": "EFA"}, "only for VNQ"), ({"fund": "DBC"}, "only for VNQ"), ({"from": "2005-02-01", "to": "2006-01-31"}, "one fiscal year"),
    ({"to": "2009-02-10"}, "one fiscal year"), ({"to": "2008-01-01"}, "one fiscal year"), ({"total": 0}, "above 0"),
    ({"total": "1"}, "above 0"), ({"by": "owner"}, "not decided"), ({"source": ""}, "cannot be empty"), ({"total": None}, "above 0")])
def test_m4_a_total_that_is_not_allowed_is_refused(change, why):
    with pytest.raises(fa.ResolutionError, match=why):
        fa.read_resolutions({"issuer_totals": [total(*FISCAL[1]) | change]})


def test_m4_repeated_overlapping_or_late_totals_are_refused():
    for bad in ([total(*FISCAL[1])] * 2, [total(*FISCAL[1]), total("2009-01-31", "2009-12-31")], [total("2025-01-01", "2025-12-31")]):
        with pytest.raises(fa.ResolutionError):
            fa.read_resolutions({"issuer_totals": bad})


# --- a gap, and the first part of the report ----------------------------------------------------------

def test_a_gap_with_a_payment_of_the_issuer_inside_is_refused():
    d = fresh("EFA")
    lost = [k for k in d["events"] if k.year == 2008][1]
    d["tiingo"].loc[lost, "dividend"] = 0.0
    del d["yahoo_events"][lost]
    case = next(x for x in run(d, issuer_years=[], steps=False)[0]["doubtful"] if "long gap" in x["why"])
    gap = {"fund": "EFA", "from": case["why"][-10:], "to": case["date"]} | WHO
    assert case["date"] not in what(run(d, issuer_years=[], steps=False, gaps=[gap])[0])
    with pytest.raises(fa.ResolutionError, match="payment inside"):
        run(d, issuer_years=[issuer_entry("EFA", 2008, BASE["EFA"]["events"])], steps=False, gaps=[gap])


def first_part(report):
    text = fa.report_markdown(report)
    assert text.index("**Result") < text.index("## What is final") < text.index("## To read first")
    return text.split("## What is final and what is pending\n")[1].split("## To read first")[0]


def test_the_report_puts_the_final_apart_from_the_pending():
    report, _ = fa.audit_all(all_funds(), make_rate(), {})
    text = first_part(report)
    assert "NOT YET: the third witness was not used" in text and "Cases: 101" in text and "- EEM: 20 (2006, 2007, " in text and "- DBC: 17 (2006, 2007, " in text
    report["third_witness"] = True
    final, pending = first_part(report).split("**Pending")
    assert "no fourth source is looked for (H5)" in final and "- SPY: within the limits. Doubtful prices: 0" in final
    assert "issuer" not in final and "NOT FINAL" not in final and "limits" not in pending
    report["funds"]["EEM"]["doubtful"].append({"date": "2008-07-24", "what": "event", "why": "the splits differ"})
    report["funds"]["DBC"]["failures"].append("A7: too many disagreements in the close")
    report["funds"]["DBC"]["doubtful"].append({"date": "2010-01-05", "what": "close", "why": "A7"})
    final = first_part(report).split("**Pending")[0]
    assert "- DBC: A7: too many disagreements in the close. Doubtful prices: 1" in final
    assert [x.split(":")[0] for x in final.splitlines() if "NOT FINAL" in x] == ["- EEM"]


def test_l1_both_counts_of_eem_stay_in_sight_after_the_split():
    from test_fund_witness import good_witness
    d = eem()
    funds = all_funds()
    funds["EEM"] |= {"tiingo": d["tiingo"], "yahoo": d["yahoo"], "yahoo_events": d["yahoo_events"],
                     "adjusted": fa.scaled_adjusted_close(d["adjusted"].reindex(d["tiingo"].index))}
    witnesses = {f: good_witness(f) for f in fa.FUNDS} | {
        "EEM": d["tiingo"][["open", "close"]].loc[:fa.WITNESS_END].copy()}
    years = [e for e in ALL_ISSUER["issuer_years"] if e["fund"] != "EEM"] + record(d, divided)
    report, _ = fa.audit_all(funds, make_rate(), {"issuer_years": years, "events": [SPLIT]}, witnesses)
    assert report["passes"], report["stops"]
    text = first_part(report)
    assert fa.SECOND_AUDIT in text and "closes in dispute 29 without the witness and 0 left, now 0 and 0" in text
    assert "first opens in dispute 3 without the witness and 0 left" in text and "Cases: 0" in text
    waiting, _ = fa.audit_all(funds, make_rate(), {"issuer_years": years}, witnesses)
    assert fa.SECOND_AUDIT not in first_part(waiting) and "NOT FINAL" in first_part(waiting)


def test_the_counts_of_the_second_audit_are_the_ones_of_its_commit():
    import json
    import subprocess
    repo = fa.__file__.replace("\\", "/").rsplit("/", 2)[0]
    done = subprocess.run(["git", "-C", repo, "show", f"{fa.SECOND_AUDIT}:experiments/phase-8-m1-audit/results.json"], capture_output=True)
    if done.returncode:
        pytest.skip("that commit is not in this copy")
    r = json.loads(done.stdout)["funds"]["EEM"]
    assert fa.SECOND_AUDIT_EEM == {p: (r["witness"]["without_witness"][p], r[f"{p}_disagreements"]) for p in ("close", "open")}


def test_without_new_entries_the_result_has_no_new_field():
    for raw in ({}, {"issuer_totals": []}, ALL_ISSUER, ALL_ISSUER | {"issuer_totals": []}):
        report, _ = fa.audit_all(all_funds(), make_rate(), raw)
        assert not any({"issuer_totals"} & set(r) for r in report["funds"].values())
        assert ("issuer_units" in report["funds"]["EEM"]) is bool(raw.get("issuer_years"))
        assert "weaker" not in fa.report_markdown(report)
