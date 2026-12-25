"""How the audit of Phase 8 M1 uses the records of the issuers (addendum 9, M2 and M4) and what the report says first, on invented data."""
import pytest

from fund_fakes import SESSIONS, WHO, issuer_entry, loop_adjusted, make_rate, ts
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
    """The years of the issuer. ``how(date, amount)``: the amount as its table shows it."""
    return [{"fund": "EEM", "year": y, "payments": [{"date": fa.iso(k), "amount": how(k, v)} for k, (v, _) in d["events"].items()
                                                     if v and k.year == y]} | WHO for y in (2007, 2008, 2020)]


def divided(k, v):
    return v / 3 if k < DAY else v


@pytest.mark.parametrize("how, used", [(lambda k, v: v, "as they come"), (divided, "all multiplied by 3")])
def test_m2_all_as_they_come_or_all_by_three(how, used):
    d = eem()
    result, _ = run(d, "EEM", events=[SPLIT], issuer_years=record(d, how))
    assert result["passes"], result["doubtful"]
    assert result["issuer_units"] == {"used": used, "payments": 6, "agree": True, "factor_settled": True}
    text = text_of(result, "EEM")
    assert f"(M2): 6, taken {used}. They agree with Tiingo" in text


def mixed(k, v):
    return v / 3 if k < ts("2007-09-01") else v


def mixed_the_other_way(k, v):
    return v / 3 if ts("2007-09-01") <= k < DAY else v


def after_too(k, v):
    return v / 3


def one_wrong(k, v):
    return v / 3 * (1.02 if k.year == 2007 and k.month == 6 else 1) if k < DAY else v


@pytest.mark.parametrize("how, years", [(mixed, {"2007"}), (mixed_the_other_way, {"2007", "2008"}), (after_too, {"2008", "2020"}), (one_wrong, {"2007", "2008"}),
                                         (lambda k, v: v / 9 if k < DAY else v, {"2007", "2008"})])
def test_m2_a_mixed_or_wrong_record_does_not_pass(how, years):
    d = eem()
    result, _ = run(d, "EEM", events=[SPLIT], issuer_years=record(d, how))
    assert not result["passes"] and years <= what(result, "issuer")
    assert "2010" in what(result, "issuer")                             # A8: one error opens every year
    if how is not after_too:
        assert not result["issuer_units"]["agree"] and result["issuer_units"]["used"] == "as they come"
        assert "THEY DO NOT AGREE with Tiingo, and multiplied by 3 they do not either" in text_of(result, "EEM")


def test_m2_a_payment_on_another_date_is_not_hidden_by_the_units():
    d = eem()
    years = record(d, divided)
    moved = years[0]["payments"][1]
    moved["date"] = fa.iso(SESSIONS[SESSIONS.get_loc(ts(moved["date"])) + 1])
    result, _ = run(d, "EEM", events=[SPLIT], issuer_years=years)
    assert "2007" in what(result, "issuer") and not result["issuer_units"]["agree"]


def test_m2_without_the_split_of_the_issuer_nothing_is_multiplied():
    d = eem()
    result, _ = run(d, "EEM", issuer_years=record(d, divided))
    assert result["issuer_units"] == {"used": "as they come", "payments": 6, "agree": False, "factor_settled": False}
    assert "was not tried" in text_of(result, "EEM") and {"2007", "2008"} <= what(result, "issuer")


def test_m2_is_only_for_eem_and_leaves_no_trace_without_a_record():
    d = fresh("IEF")
    years = issuer("IEF", (2007, 2008, 2020))
    for p in years[0]["payments"]:
        p["amount"] /= 3
    result, _ = run(d, "IEF", issuer_years=years)
    assert "2007" in what(result, "issuer") and "issuer_units" not in result
    assert "issuer_units" not in run(eem(), "EEM", issuer_years=[])[0]


# --- M4. totals of VNQ --------------------------------------------------------------------------------

def total(first, last, times=1.0, **more):
    paid = sum(v for k, (v, _) in BASE["VNQ"]["events"].items() if ts(first) <= k <= ts(last))
    return {"fund": "VNQ", "from": first, "to": last, "total": paid * times} | WHO | more


FISCAL = [("2007-02-01", "2008-01-31"), ("2008-02-01", "2009-01-31"), ("2020-01-01", "2020-12-31")]


def vnq(totals, d=None, years=()):
    return run(d or fresh("VNQ"), "VNQ", issuer_years=list(years), issuer_totals=totals)[0]


def test_m4_right_totals_check_the_two_years_and_the_report_says_that_it_is_weaker():
    result = vnq([total(*f) for f in FISCAL])
    assert result["passes"] and result["issuer_totals"]["years_checked"] == [2008, 2020] and not result["issuer_years_checked"]
    text = text_of(result, "VNQ")
    limit = ("This is weaker than A8: it checks the total and not each payment, and a payment with the same wrong date in both sources "
             "would not be seen.")
    rules = (fa.__file__.replace("\\", "/").rsplit("/", 2)[0] + "/experiments/phase-8-m1-audit-rules-addendum-9.md")
    with open(rules, encoding="utf-8") as f:
        assert limit in " ".join(f.read().replace("**", "").split())    # the words of M4
    assert text.count(limit) == 2 and "**VNQ: 2008, 2020 checked only by the totals" in text.split("## To read first")[0]


@pytest.mark.parametrize("times, ok", [(1.004, True), (0.996, True), (1.006, False), (0.994, False)])
def test_m4_the_total_has_the_tolerance_of_a8(times, ok):
    result = vnq([total(*FISCAL[0]), total(*FISCAL[1], times=times), total(*FISCAL[2])])
    assert result["passes"] is ok and (ok or what(result, "issuer") == {"2008", "2009-01-31"})


def test_m4_a_payment_outside_the_fiscal_years_leaves_the_year_unchecked():
    result = vnq([total("2008-02-01", "2008-11-30"), total(*FISCAL[2])])
    assert what(result, "issuer") == {"2008"} and "outside the fiscal years" in result["doubtful"][0]["why"]


def test_m4_the_part_of_the_year_that_no_total_covers_is_said():
    result = vnq([total(*FISCAL[1]), total(*FISCAL[2])])                 # no payment in January 2008: point 1 of M4 is met
    assert result["passes"] and result["issuer_totals"]["sessions_outside"] == {"2008": 21, "2020": 0}
    assert "Sessions of 2008 outside the fiscal years read: 21" in text_of(result, "VNQ")


def test_m4_a_wrong_total_waits_for_the_record_of_each_payment():
    bad = [total(*FISCAL[0]), total(*FISCAL[1], times=1.1), total(*FISCAL[2])]
    assert not vnq(bad, years=issuer("VNQ", (2008,)))["passes"]         # that fiscal year ends in 2009
    assert vnq(bad, years=issuer("VNQ", (2008, 2009)))["passes"]


def test_m4_a_wrong_total_of_another_year_also_stops_the_fund():
    result = vnq([*(total(*f) for f in FISCAL), total("2015-01-01", "2015-12-31", times=2)])
    assert what(result, "issuer") == {"2015-12-31"} and not result["passes"]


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
    assert "NOT YET: the third witness was not used" in text and "Cases: 15" in text and "- EEM: 3 (2007, 2008, 2020)" in text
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
