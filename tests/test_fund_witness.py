"""Addenda 5 to 7 of the Phase 8 M1 audit on invented data: the third witness (H2 to H4, J1 to J7, K1 to K3), H6, and the information that the owner
asked for apart. Each rule has a case that passes and one that does not. The files (H1) are in ``test_phase8_m1_witness.py``.
"""
import json
import re

import numpy as np
import pandas as pd
import pytest

from fund_fakes import agreeing_record, NAMES, OWNER, SESSIONS, SPLIT_DAY, WHO, loop_adjusted, make_rate, ts
from src import fund_audit as fa
from test_fund_audit import ALL_ISSUER, BASE, all_funds, an_ex_date, fresh, issuer, no_network, numbers_in, scaled  # noqa: F401

WINDOW = SESSIONS[SESSIONS <= fa.WITNESS_END]
D = SESSIONS[1000]                                      # an ordinary day inside the window of the witness


def good_witness(fund="EFA", source="tiingo"):
    """The right prices: the ones both sources have before anything is spoiled."""
    t = BASE[fund][source]
    return t.loc[t.index <= fa.WITNESS_END, ["open", "close"]].copy()


def run(d, witness, fund="EFA", adjusted=None, files=None, **res):
    """The adjusted close of the source is the one of its own closes, unless ``adjusted`` is given."""
    res.setdefault("issuer_years", agreeing_record(fund, d["tiingo"], res.get("events", [])))
    one = d["tiingo"]
    adjusted = fa.scaled_adjusted_close(loop_adjusted(one["close"], fa.table_events(one)[0]) if adjusted is None else adjusted)
    result, prices, _ = fa.audit_fund(fund, d["tiingo"], d["yahoo"], d["yahoo_events"], ticker=fund, name=NAMES[fund],
                                      adjusted=adjusted, resolutions=fa.read_resolutions(res), sessions=SESSIONS, witness=witness,
                                      witness_files=files)
    return result, prices


def spoil(d, source, days, factor, field="close"):
    """Prices of one source that are wrong, inside every range, so that A7 needs its steps 2 or 3."""
    d[source].loc[days, field] *= factor
    for s in ("tiingo", "yahoo"):
        d[s].loc[days, "high"] *= 1.5
        d[s].loc[days, "low"] *= 0.5
    return d


def dispute(size, field="close", when=D):
    return spoil(fresh(), "tiingo", [when], 1 + size, field)


@pytest.fixture(scope="module")
def healthy():
    return fa.audit_all(all_funds(), make_rate(), ALL_ISSUER, {f: good_witness(f) for f in fa.FUNDS})[0]


def text_of(healthy, result, fund="EFA"):
    return fa.report_markdown(healthy | {"funds": healthy["funds"] | {fund: result}})


# --- without the witness ------------------------------------------------------------------------------

def test_without_the_witness_the_result_does_not_mention_it():
    d = dispute(0.005)
    result, _ = run(d, None)
    assert "witness" not in result and all(set(e) == {"date", "what", "resolution", "key_day", "diff_pct"}
                                           for e in result["disagreements"])
    report, _ = fa.audit_all(all_funds(), make_rate(), ALL_ISSUER)
    assert "third_witness" not in report
    text = fa.report_markdown(report)
    assert "addenda 1 to 11" in text and "## The third witness" not in text and "not sessions" not in text


def test_the_committed_report_comes_out_of_the_committed_result():
    """The code still writes, byte by byte, the report that is in the repository."""
    folder = fa.__file__.replace("\\", "/").rsplit("/", 2)[0] + "/experiments/phase-8-m1-audit/"
    with open(folder + "results.json", encoding="utf-8") as r, open(folder + "report.md", "rb") as m:
        assert fa.report_markdown(json.load(r)).encode() == m.read()


# --- H2. can it be a witness? -------------------------------------------------------------------------

def flat(n=1000, price=10.0):
    t = pd.DataFrame({"open": price, "close": price}, index=SESSIONS[:n])
    return t, t.copy(), t.copy()


def third(witness, t, y, units=lambda index: np.ones(len(index)), sessions=SESSIONS[:1000]):
    return fa.ThirdWitness(witness, t, y, units, sessions)


@pytest.mark.parametrize("field, wrong, valid", [("close", 10, True), ("close", 11, False), ("open", 50, True), ("open", 51, False)])
def test_h2_the_exact_limit_of_the_control_days(field, wrong, valid):
    t, y, w = flat()
    w.iloc[:wrong, w.columns.get_loc(field)] = 11.0
    x = third(w, t, y)
    assert x.valid == {"open": True, "close": True} | {field: valid}
    s = x.summary("EFA")[field]
    assert (s["control_days"], s["agrees"], s["valid"]) == (1000, 1000 - wrong, valid)


@pytest.mark.parametrize("absent, valid", [(50, True), (51, False)])
def test_h2_2_the_exact_limit_of_the_sessions(absent, valid):
    """The days that the witness lacks are not control days here, so only the share of the sessions decides."""
    t, y, w = flat()
    x = third(w.iloc[absent:], t, y.iloc[60:])
    assert x.valid == {"close": valid, "open": valid} and x.found == {"close": 1000 - absent, "open": 1000 - absent}


@pytest.mark.parametrize("field", ["close", "open"])
@pytest.mark.parametrize("absent, valid", [(50, True), (51, False)])
def test_j1_coverage_and_agreement_are_measured_apart(field, absent, valid):
    """Those days are control days. They count in the coverage of their own price, and not against the agreement."""
    t, y, w = flat()
    w.iloc[:absent, w.columns.get_loc(field)] = np.nan
    x = third(w, t, y)
    assert x.valid == {"close": True, "open": True} | {field: valid}
    s = x.summary("EFA")[field]
    assert (s["control_days"], s["control_days_with_price"], s["agrees"], s["agrees_pct"]) == (1000, 1000 - absent, 1000 - absent, 100.0)
    assert s["sessions_with_price"] == 1000 - absent and s["sessions_pct"] == (100000 - 100 * absent) / 1000


@pytest.mark.parametrize("field, wrong, valid", [("close", 9, True), ("close", 10, False), ("open", 48, True), ("open", 49, False)])
def test_j1_the_agreement_is_over_the_control_days_with_a_price(field, wrong, valid):
    """970 days have a price: at most 9 wrong closes (99 % of 970 is 960.3) and 48 wrong opens (95 % is 921.5)."""
    t, y, w = flat()
    w.iloc[:30, w.columns.get_loc(field)] = np.nan
    w.iloc[30:30 + wrong, w.columns.get_loc(field)] = 11.0
    assert third(w, t, y).valid[field] is valid


@pytest.mark.parametrize("absent, valid", [(29, True), (141, True), (142, False)])
def test_j1_a_perfect_witness_without_some_sessions(absent, valid):
    """The case of H-1: 2,831 sessions, of which 5 % are 141.55."""
    assert len(WINDOW) == 2831
    result, _ = run(dispute(0.005), good_witness().iloc[absent:])
    assert result["witness"]["close"]["valid"] is valid and result["close_disagreements"] == (0 if valid else 1)


def test_j1_all_the_closes_and_very_few_opens():
    when = ts("2010-03-01")
    d = spoil(dispute(0.005), "tiingo", [when], 1.02, "open")
    w = good_witness()
    w.loc[w.index.difference([when, *WINDOW[:100]]), "open"] = np.nan   # the few that it has are right
    result, _ = run(d, w)
    assert result["witness"]["close"]["valid"] and not result["witness"]["open"]["valid"]
    assert result["witness"]["open"]["agrees_pct"] == 100.0
    assert {e["what"]: e["resolution"] for e in result["disagreements"]} == {"close": "witness: yahoo", "open": "doubtful"}


def test_j1_without_a_price_on_any_control_day_it_is_not_valid():
    t, y, w = flat()
    y.iloc[:990] = 11.0                                                 # 10 control days, and the witness lacks them
    assert third(w.iloc[:990], t, y).valid == {"close": False, "open": False}


def test_j1_the_days_that_it_lacks_are_the_ones_in_dispute():
    days = SESSIONS[1000:1060]
    d = spoil(fresh(), "tiingo", days, 1.006)
    result, prices = run(d, good_witness().drop(days))
    w = result["witness"]
    assert w["close"]["valid"] and w["settled"]["close"] == 0 and w["close"]["disputes"]["no price"]["days"] == 60
    assert result["close_disagreements"] == 60 and result["failures"] and (prices["close_source"] == "tiingo").all()


@pytest.mark.parametrize("field, size, agrees", [("close", 0.02, True), ("close", 0.03, False), ("open", 0.05, True), ("open", 0.06, False)])
def test_h2_the_control_uses_the_tolerance_of_a7(field, size, agrees):
    t, y, w = flat()
    w[field] += size
    assert third(w, t, y).valid[field] is agrees


def test_h2_without_control_days_it_is_not_valid():
    t, y, w = flat()
    assert third(w, t, y + 1).valid == {"close": False, "open": False}


def test_h2_the_days_in_dispute_are_not_control_days():
    t, y, w = flat()
    y.iloc[:200] = 11.0
    w.iloc[:200] = 12.0                                         # wrong only where the two sources disagree
    x = third(w, t, y)
    assert len(x.control["close"]) == 800 and x.valid["close"]


@pytest.mark.parametrize("change", [lambda w: pd.concat([w, w.iloc[[5]]]),
                                    lambda w: pd.concat([w, w.iloc[[5]].set_axis(pd.DatetimeIndex(["2017-04-03"], tz="UTC"))])])
def test_h1_a_repeated_day_or_a_late_row_is_never_used(change):
    with pytest.raises(ValueError):
        run(fresh(), change(good_witness()))


@pytest.mark.parametrize("units, name", [(1, "raw"), (2, "adjusted for splits")])
@pytest.mark.parametrize("good", ["tiingo", "yahoo"])
def test_h2_1_raw_or_adjusted_for_splits(units, name, good):
    d = fresh("SPY")
    before = SESSIONS[900]
    assert before < SPLIT_DAY
    spoil(d, "yahoo" if good == "tiingo" else "tiingo", [before], 1.006)
    w = good_witness("SPY")
    if units == 2:
        w[w.index < SPLIT_DAY] /= 2
    result, prices = run(d, w.round(2), "SPY")
    assert result["witness"]["units"] == name and result["passes"], result["doubtful"]
    assert result["disagreements"][0]["witness"] == good and result["close_disagreements"] == 0
    assert prices.at[before, "close"] == pytest.approx(BASE["SPY"]["tiingo"].at[before, "close"], rel=1e-6)


def test_h2_1_a_split_after_the_window_is_undone_as_in_yahoo():
    d = dispute(0.005)
    d["yahoo"][fa.PRICES] /= 3
    d["yahoo_events"] = {k: (v / 3, s) for k, (v, s) in d["yahoo_events"].items()}
    result, _ = run(d, (good_witness() / 3).round(3))
    assert result["later_split_undone"] and result["witness"]["units"] == "adjusted for splits" and result["passes"]


def test_h2_1_prices_adjusted_for_dividends_are_not_valid_and_are_not_corrected():
    b = BASE["EFA"]
    factor = (b["adjusted"] / b["tiingo"]["close"]).loc[:fa.WITNESS_END]
    result, _ = run(dispute(0.005), good_witness().mul(factor, axis=0))
    assert not result["witness"]["close"]["valid"] and not result["witness"]["open"]["valid"]
    assert result["disagreements"][0]["resolution"] == "kept" and result["close_disagreements"] == 1


def test_h2_the_file_of_another_fund_does_not_pass_the_control_days():
    result, _ = run(dispute(0.005), good_witness("EEM"))
    w = result["witness"]
    assert not w["close"]["valid"] and not w["open"]["valid"] and w["settled"] == {"close": 0, "open": 0}


def test_h2_4_a_bad_witness_settles_nothing_even_if_it_is_right_on_the_days_in_dispute():
    days = SESSIONS[1000:1060]
    d = spoil(fresh(), "tiingo", days, 1.02)
    first, _ = run(d, None)
    w = good_witness()
    w.loc[SESSIONS[100:140], "close"] *= 1.05                   # 40 control days of some 2,770: more than 1 %
    result, prices = run(d, w)
    assert result["witness"]["close"]["disputes"]["yahoo"]["days"] == 60 and not result["witness"]["close"]["valid"]
    days_of = lambda r: [(x["date"], x["what"]) for x in r["doubtful"]]                                 # noqa: E731
    assert (result["failures"], days_of(result), result["close_disagreements"]) == \
        (first["failures"], days_of(first), first["close_disagreements"]) and first["failures"]
    assert (prices["close_source"] == "tiingo").all()
    assert [e["resolution"] for e in result["disagreements"]] == [e["resolution"] for e in first["disagreements"]]


def test_h2_closes_and_opens_are_valid_apart():
    when = ts("2010-03-01")
    d = spoil(dispute(0.005), "tiingo", [when], 1.02, "open")
    w = good_witness()
    w["open"] *= 1.05
    result, _ = run(d, w)
    how = {e["what"]: e["resolution"] for e in result["disagreements"]}
    assert how == {"close": "witness: yahoo", "open": "doubtful"} and result["open_disagreements"] == 1
    w = good_witness()
    w["close"] *= 1.05
    result, _ = run(d, w)
    how = {e["what"]: e["resolution"] for e in result["disagreements"]}
    assert how == {"close": "kept", "open": "witness: yahoo"} and result["close_disagreements"] == 1


# --- H3. how it settles -------------------------------------------------------------------------------

@pytest.mark.parametrize("field, when", [("close", D), ("open", ts("2010-03-01"))])
@pytest.mark.parametrize("size", [0.006, 0.03])
@pytest.mark.parametrize("says", ["tiingo", "yahoo", "neither", "no price", "no row"])
def test_h3_the_table(field, when, size, says):
    d = dispute(size, field, when)
    a, b = d["tiingo"].at[when, field], d["yahoo"].at[when, field]
    w = good_witness()
    w.loc[when, field] = {"tiingo": a, "yahoo": b, "neither": 1.2 * a}.get(says, np.nan)
    if says == "no row":
        w = w.drop(when)
    result, prices = run(d, w)
    (case,) = result["disagreements"]
    a7 = "kept" if size < 0.01 else "doubtful"
    settled = says in ("tiingo", "yahoo")
    assert case["witness"] == ("no price" if says == "no row" else says) and case["without_witness"] == a7
    assert case["resolution"] == (f"witness: {says}" if settled else a7)
    assert result[f"{field}_disagreements"] == (0 if settled else 1)
    assert result["witness"]["settled"][field] == int(settled) and result["witness"]["without_witness"][field] == 1
    assert result["passes"] is (settled or a7 == "kept")
    # the price used is one of the two, never the one of the witness and never an average
    assert prices.at[when, field] == (b if says == "yahoo" else a)
    assert prices.at[when, f"{field}_source"] == ("yahoo" if says == "yahoo" else "tiingo")
    assert result["witness"]["prices_of_yahoo"][field] == (says == "yahoo")


@pytest.mark.parametrize("field, when, size, middle", [("close", D, 0.0008, 1.0004), ("open", ts("2010-03-01"), 0.004, 1.002)])
def test_h3_if_it_agrees_with_both_the_price_of_tiingo_stays(field, when, size, middle):
    d = dispute(size, field, when)
    w = good_witness()
    w.loc[when, field] *= middle
    result, prices = run(d, w)
    (case,) = result["disagreements"]
    assert (case["witness"], case["resolution"]) == ("both", "witness: both") and result[f"{field}_disagreements"] == 0
    assert prices.at[when, field] == d["tiingo"].at[when, field]


@pytest.mark.parametrize("tiingo, yahoo, price, side", [
    (10.0, 11.0, 10.02, "tiingo"), (10.0, 11.0, 10.03, "neither"), (10.0, 11.0, 11.02, "yahoo"), (10.0, 11.0, 11.03, "neither"),
    (10.0, 10.04, 10.02, "both"), (10.0, None, 10.02, "tiingo"), (10.0, None, 10.03, "neither"), (10.0, 11.0, np.nan, "no price"),
    (100.0, 200.0, 200.05, "yahoo"), (100.0, 200.0, 200.06, "neither")])         # 0.05 % of Tiingo, not of Yahoo
def test_h3_the_exact_limit_of_the_tie_break(tiingo, yahoo, price, side):
    t, y, w = flat()
    w.iloc[7] = price
    assert third(w, t, y).side(SESSIONS[7], "close", tiingo, yahoo) == side


def test_h3_only_the_opens_that_trade_are_settled():
    before, other = ts("2006-06-01"), D                         # a first open before March 2007, and an open of another day
    d = spoil(spoil(fresh(), "tiingo", [before], 1.02, "open"), "tiingo", [other], 1.02, "open")
    result, prices = run(d, good_witness())
    (case,) = result["disagreements"]
    assert (case["date"], case["resolution"], case["witness"]) == ("2006-06-01", fa.INFORMATION, "yahoo")
    assert result["open_disagreements"] == 0 and result["open_disagreements_other_days"] == 2
    assert result["witness"]["settled"]["open"] == 0 and result["witness"]["open"]["disputes"]["yahoo"]["days"] == 0
    assert (prices["open_source"] == "tiingo").all()


def test_h3_a_dispute_after_the_window_of_the_witness_is_not_settled():
    when = SESSIONS[SESSIONS > fa.WITNESS_END][5]
    result, _ = run(dispute(0.02, when=when), good_witness())
    assert result["disagreements"][0]["resolution"] == "doubtful" and result["disagreements"][0]["witness"] == "no price"


@pytest.mark.parametrize("left, passes", [(25, True), (26, False)])
def test_h3_the_limit_counts_only_what_is_not_settled(left, passes):
    days = SESSIONS[1000:1060]
    d = spoil(fresh(), "tiingo", days, 1.005)
    w = good_witness()
    w.loc[days[:left], "close"] *= 1.2                          # on these it agrees with neither
    result, _ = run(d, w)
    assert (result["close_disagreements"], result["close_limit"]) == (left, 25)
    assert bool(result["failures"]) is not passes and result["witness"]["without_witness"]["close"] == 60


@pytest.mark.parametrize("size", [1.006, 1.02])
@pytest.mark.parametrize("wrong", ["tiingo", "yahoo"])
def test_h3_a_block_of_60_days_with_a_dividend_inside(wrong, size):
    """The wrong source is not known before. In both cases the right price is used and the dividend is still checked."""
    d = fresh()
    ex = an_ex_date(d, 2010)
    i = SESSIONS.get_loc(ex)
    days = SESSIONS[i - 30:i + 30]
    spoil(d, wrong, days, size)
    assert not run(d, None)[0]["passes"]                        # without the witness it is above the limit
    result, prices = run(d, good_witness())
    assert result["passes"], (result["failures"], result["doubtful"])
    assert result["witness"]["settled"]["close"] == 60
    assert (prices.loc[days, "close_source"] == ("yahoo" if wrong == "tiingo" else "tiingo")).all()
    np.testing.assert_allclose(prices["close"], BASE["EFA"]["tiingo"]["close"], rtol=1e-6)
    # a dividend that only one source has goes to the issuer as always
    only = {k: v for k, v in d["yahoo_events"].items() if k != ex}
    result, _ = run(d | {"yahoo_events": only}, good_witness())
    assert not result["passes"] and fa.iso(ex) in {x["date"] for x in result["doubtful"]}
    # and one that both sources lack is not hidden by the settled closes around it
    true = loop_adjusted(d["tiingo"]["close"], d["events"])
    bad = d["tiingo"].copy()
    bad.loc[ex, "dividend"] = 0.0
    result, _ = run(d | {"yahoo_events": only, "tiingo": bad}, good_witness(), adjusted=true)
    assert not result["passes"] and fa.iso(ex) in result["adjusted_close_steps_unexplained"]


@pytest.mark.parametrize("agrees", [True, False])
def test_h3_dbc_on_the_day_that_only_tiingo_has(agrees):
    d = fresh("DBC")
    first = ts("2006-02-03")
    row = d["tiingo"].iloc[[0]].set_axis(pd.DatetimeIndex([first], name="date"))
    row[["dividend", "split"]] = [0.0, 1.0]
    d["tiingo"] = pd.concat([row, d["tiingo"]])
    w = pd.concat([row[["open", "close"]] * (1 if agrees else 1.01), good_witness("DBC")])
    result, prices = run(d, w, "DBC")
    case = next(e for e in result["disagreements"] if e["what"] == "close")
    assert (case["date"], case["diff_pct"], case["without_witness"]) == ("2006-02-03", None, "no witness")
    assert case["resolution"] == ("witness: tiingo" if agrees else "no witness")
    assert result["close_disagreements"] == (0 if agrees else 1) and result["witness"]["without_witness"]["close"] == 1
    assert prices.at[first, "close_source"] == "tiingo" and result["passes"]


def test_h3_a_close_that_only_tiingo_has_does_not_explain_a_step():
    """E2.4 asks for two sources that disagree. The witness confirms that price, so a step there is still an event."""
    d = fresh()
    d["yahoo"] = d["yahoo"].drop(D)
    adjusted = BASE["EFA"]["adjusted"].copy()
    adjusted[D] *= 1.005
    result, _ = run(d, good_witness(), adjusted=adjusted)
    assert result["disagreements"][0]["resolution"] == "witness: tiingo" and result["adjusted_close_steps_unexplained"]


@pytest.mark.parametrize("field, when", [("close", D), ("open", ts("2010-03-01"))])
@pytest.mark.parametrize("says", ["settled", "neither", "not valid"])
def test_j3_with_a_witness_no_price_is_chosen_by_hand(field, when, says):
    days = [{"fund": "EFA", "date": fa.iso(when), "field": field, "use": "tiingo"} | OWNER]
    d = dispute(0.03, field, when)
    assert run(d, None, days=days)[0]["passes"]                         # without a witness, as before
    w = good_witness("EEM" if says == "not valid" else "EFA")
    if says == "neither":
        w.loc[when, field] *= 1.2
    result, _ = run(d, w)
    assert result["passes"] is (says == "settled")
    if says != "settled":
        (why,) = [x["why"] for x in result["doubtful"]]
        assert why.startswith("A7, step 3") and why.endswith("M1 stops (H5, J3)")
    with pytest.raises(fa.ResolutionError, match="J3"):
        run(d, w, days=days)


@pytest.mark.parametrize("with_witness", [True, False])
def test_j3_also_for_a_row_taken_from_yahoo_that_fails_its_range(with_witness):
    d = fresh()
    d["tiingo"] = d["tiingo"].drop(D)
    d["yahoo"].loc[D, "close"] = d["yahoo"].at[D, "high"] * 1.05
    days = [{"fund": "EFA", "date": fa.iso(D), "field": "close", "use": "yahoo"} | OWNER]
    w = good_witness() if with_witness else None
    assert fa.iso(D) in {x["date"] for x in run(d, w)[0]["doubtful"]}
    if with_witness:
        with pytest.raises(fa.ResolutionError, match="J3"):
            run(d, w, days=days)
    else:
        assert run(d, w, days=days)[0]["replaced_days"] == [fa.iso(D)]


def test_j3_dividends_are_still_settled_with_the_issuer():
    d = fresh()
    ex = an_ex_date(d)
    del d["yahoo_events"][ex]
    event = {"fund": "EFA", "date": fa.iso(ex), "dividend": d["events"][ex][0], "split": 1, "cause": "sources differ"} | WHO
    assert not run(d, good_witness())[0]["passes"] and run(d, good_witness(), events=[event])[0]["passes"]


def test_j5_the_witness_goes_before_the_high_low_test():
    """L-1: Tiingo is out of both ranges and A7 would take Yahoo, but the witness agrees with Tiingo."""
    d = fresh()
    d["tiingo"].loc[D, "close"] *= 1.09
    w = good_witness()
    assert run(d, None)[0]["disagreements"][0]["resolution"] == "yahoo"
    w.loc[D, "close"] = d["tiingo"].at[D, "close"]
    result, prices = run(d, w)
    (case,) = result["disagreements"]
    assert (case["resolution"], case["without_witness"]) == ("witness: tiingo", "yahoo")
    assert prices.at[D, "close_source"] == "tiingo"


def test_j5_the_units_are_chosen_with_the_closes():
    """L-5: the closes come adjusted for the split and the opens come raw."""
    d = fresh("SPY")
    w = good_witness("SPY")
    w.loc[w.index < SPLIT_DAY, "close"] /= 2
    x = run(d, w, "SPY")[0]["witness"]
    assert x["units"] == "adjusted for splits" and x["close"]["valid"] and not x["open"]["valid"]
    w = good_witness("SPY")
    w.loc[w.index < SPLIT_DAY, "open"] /= 2
    x = run(d, w, "SPY")[0]["witness"]
    assert x["units"] == "raw" and x["close"]["valid"] and not x["open"]["valid"]
    assert run(fresh(), good_witness())[0]["witness"]["units"] == "raw"         # a fund without splits: a tie


def test_h3_a_settled_close_beside_an_ex_date_is_listed_as_any_resolved_one():
    d = fresh()
    ex = an_ex_date(d)
    result, _ = run(spoil(d, "tiingo", [ex], 1.006), good_witness())
    assert [(c["date"], c["resolution"]) for c in result["closes_beside_ex_dates"]] == [(fa.iso(ex), "witness: yahoo")]


# --- H4. what the report says -------------------------------------------------------------------------

def counted(x):
    return {k: v["days"] for k, v in x.items()}


def test_h4_the_counts_by_side_to_the_cent_and_in_the_group():
    first, last = (ts(x) for x in fa.WITNESS_GROUPS["EEM"])
    group = SESSIONS[(SESSIONS >= first) & (SESSIONS <= last)]
    outside = [SESSIONS[SESSIONS.get_loc(first) - 1], SESSIONS[SESSIONS.get_loc(last) + 1]]
    days = [group[0], group[-1], *group[10:16], *outside]
    d = spoil(fresh("EEM"), "tiingo", days, 1.006)
    w = good_witness("EEM")
    w.loc[group[10], "close"] += 0.01                           # Yahoo, but not to the cent
    w.loc[group[11:13], "close"] = d["tiingo"].loc[group[11:13], "close"]
    w.loc[group[13], "close"] *= 1.1
    w = w.drop(group[14])
    result, _ = run(d, w, "EEM")
    x = result["witness"]
    assert counted(x["close"]["disputes"]) == {"tiingo": 2, "yahoo": 6, "both": 0, "neither": 1, "no price": 1}
    assert x["close"]["disputes"]["yahoo"]["equal_to_yahoo"] == 5 and x["close"]["disputes"]["tiingo"]["equal_to_tiingo"] == 2
    assert (x["group"]["from"], x["group"]["to"]) == fa.WITNESS_GROUPS["EEM"]
    assert counted(x["group"]["close"]) == {"tiingo": 2, "yahoo": 4, "both": 0, "neither": 1, "no price": 1}
    assert x["group"]["close"]["yahoo"]["equal_to_yahoo"] == 3


def test_h4_only_the_three_funds_have_a_group(healthy):
    assert {f for f, r in healthy["funds"].items() if "group" in r["witness"]} == {"EEM", "VNQ", "DBC"}
    assert healthy["passes"]


def test_h4_an_exact_copy_of_yahoo_can_be_seen_in_the_counts(healthy):
    days = SESSIONS[1000:1060]
    d = spoil(fresh(), "yahoo", days, 1.006)                    # Yahoo is the wrong one, and the witness repeats it
    w = d["yahoo"].loc[:fa.WITNESS_END, ["open", "close"]]
    result, _ = run(d, w)
    x = result["witness"]["close"]
    assert x["valid"] and counted(x["disputes"]) == {"tiingo": 0, "yahoo": 60, "both": 0, "neither": 0, "no price": 0}
    assert x["disputes"]["yahoo"]["equal_to_yahoo"] == 60
    assert "| Closes, all | 0 | 0 | 60 | 60 | 0 | 0 | 0 | 0 | 0 |" in text_of(healthy, result)


def test_j4_and_j6_what_the_report_says(healthy):
    d = spoil(fresh(), "tiingo", SESSIONS[1000:1003], 1.0008)
    w = good_witness()
    w.loc[SESSIONS[1000:1002], "close"] *= 1.0004                       # both on two days, Yahoo only on the third
    text = text_of(healthy, run(d, w)[0])
    assert '"a second source of unknown origin supports this price"' in text and "even where it is wrong" in text
    assert "| EFA | yes | yes | 3 | 3, 2 of them both | 0 (25) |" in text
    for fact in ("All seven funds failed the first audit, and 13 closes (DBC 11, VNQ 1, GLD 1) and 3 opens", "start in August 2008",
                 "ends in March 2017 because", "not because it was known to be independent", f"commit `{fa.FIRST_AUDIT}`"):
        assert fact in text
    assert "confirmed" not in text.split("## The third witness")[1].split("## The seven funds")[0]
    without = fa.report_markdown(fa.audit_all(all_funds(), make_rate(), ALL_ISSUER)[0])
    assert "unknown origin" not in without and "August 2008" not in without


@pytest.mark.parametrize("units", ["raw", "adjusted for splits"])
def test_j7_equal_to_the_cent_in_the_units_of_the_file(units):
    """M-4: a 3-for-1 split of EEM after the group. The witness repeats Yahoo, rounded to the cent."""
    split, before = ts("2008-07-24"), SESSIONS < ts("2008-07-24")
    d = fresh("EEM")
    cents = np.arange(before.sum()) % 3 / 100                           # so that a third of the price is not a whole cent
    d["tiingo"].loc[before, fa.PRICES] = d["tiingo"].loc[before, fa.PRICES].mul(3).add(cents, axis=0).round(2)
    d["yahoo"].loc[before, fa.PRICES] = (d["tiingo"].loc[before, fa.PRICES] / 3).astype("float32").astype(float)
    d["tiingo"].loc[before, "dividend"] *= 3
    d["tiingo"].loc[split, "split"] = 3.0
    d["yahoo_events"][split] = (0.0, 3.0)
    good = d["tiingo"][["open", "close"]].copy()
    a, b = (ts(x) for x in fa.WITNESS_GROUPS["EEM"])
    days = SESSIONS[(SESSIONS >= a) & (SESSIONS <= b)]
    spoil(d, "tiingo", days, 1.006)
    w = good.loc[:fa.WITNESS_END].copy()
    if units != "raw":
        w[w.index < split] /= 3
    result, _ = run(d, w.round(2), "EEM")
    x = result["witness"]
    assert x["units"] == units and len(days) == 124
    assert x["group"]["close"]["yahoo"] == {"days": 124, "equal_to_yahoo": 124}
    w.loc[days[:7], "close"] += 0.02                                    # near it, and not to the cent
    assert run(d, w.round(2), "EEM")[0]["witness"]["group"]["close"]["yahoo"]["equal_to_yahoo"] == 117


# --- J2. a file of another fund -----------------------------------------------------------------------

@pytest.mark.parametrize("wrong, below", [(500, False), (501, True)])
def test_j2_2_the_exact_limit_of_a_file(wrong, below):
    t, y, w = flat()
    w.iloc[:wrong, w.columns.get_loc("close")] = 11.0
    x = fa.ThirdWitness(w, t, y, lambda index: np.ones(len(index)), SESSIONS[:1000], {"EFA_1.csv": w})
    assert x.files == {"EFA_1.csv": {"control_closes": 1000, "agrees": 1000 - wrong, "agrees_pct": (1000 - wrong) / 10,
                                     "below_half": below, "other_funds": {}, "is_of": []}}


def test_j2_2_only_the_control_closes_with_a_price_and_the_better_units():
    t, y, w = flat()
    w.iloc[:800, w.columns.get_loc("close")] = np.nan                   # 200 with a price, all right
    w.iloc[:, w.columns.get_loc("open")] = 99.0
    first, second = w.iloc[:900], w.iloc[900:]
    halves = second / 2                                                 # one file in each kind of units
    x = fa.ThirdWitness(pd.concat([first, halves]), t, y, lambda index: np.full(len(index), 2.0), SESSIONS[:1000],
                        {"a": first, "b": halves, "c": w.iloc[:10]})
    assert [(v["control_closes"], v["agrees"], v["below_half"]) for v in x.files.values()] == \
        [(100, 100, False), (100, 100, False), (0, 0, False)] and x.files["c"]["agrees_pct"] is None


def test_j2_2_one_part_of_three_is_of_another_fund():
    good, other = good_witness(), good_witness("EEM")
    a, b = WINDOW[900], WINDOW[1800]
    files = {"EFA_1.csv": good[good.index < a], "EFA_2.csv": other[(other.index >= a) & (other.index < b)],
             "EFA_3.csv": good[good.index >= b]}
    report, _ = fa.audit_all(all_funds(), make_rate(), ALL_ISSUER, {f: good_witness(f) for f in fa.FUNDS}
                             | {"EFA": pd.concat(files.values())}, {"EFA": files})
    result = report["funds"]["EFA"]
    assert {n: x["below_half"] for n, x in result["witness"]["files"].items()} == \
        {"EFA_1.csv": False, "EFA_2.csv": True, "EFA_3.csv": False} and not result["witness"]["close"]["valid"]
    text = fa.report_markdown(report)
    assert "control closes (J2): EFA_2.csv. At that share" in text and "- EFA_2.csv: it is of EEM: it agrees on at least 99%" in text
    assert text.count("it is of ") == 2 and "it may be of another fund" not in text     # in the summary and in the fund
    assert run(fresh(), good)[0]["passes"]


# --- K1 and K2. whose is a file below 50 %, and what happens then --------------------------------------

NOBODY = "below 50 %: it may be of another fund, or adjusted in another way"


def with_files(**wrong):
    """The whole audit with one file for each fund: the right ones, except those of ``wrong``."""
    rows = {f: good_witness(f) for f in fa.FUNDS} | wrong
    report, _ = fa.audit_all(all_funds(), make_rate(), ALL_ISSUER, rows, {f: {f"{f}_1.csv": w} for f, w in rows.items()})
    return report, fa.report_markdown(report), {f: r["witness"]["files"][f"{f}_1.csv"] for f, r in report["funds"].items()}


def test_k1_the_file_of_efa_received_as_spy_is_identified():
    report, text, files = with_files(SPY=good_witness("EFA"))
    x = files["SPY"]
    assert x["below_half"] and x["is_of"] == ["EFA"] and list(x["other_funds"]) == [f for f in fa.FUNDS if f != "SPY"]
    assert x["other_funds"]["EFA"] == {"control_closes": 2831, "agrees": 2831, "agrees_pct": 100.0}
    assert all(c["agrees_pct"] < 50 for f, c in x["other_funds"].items() if f != "EFA")
    assert text.count("it is of EFA: it agrees on at least 99%") == 2 and "It can be repeated once" in text and NOBODY not in text
    assert "EFA 2831 of 2831 (100.00 %)" in text
    # the other six are not compared with anybody, and the witness settles nothing in SPY
    assert all(not y["below_half"] and y["other_funds"] == {} and y["is_of"] == [] for f, y in files.items() if f != "SPY")
    assert not report["funds"]["SPY"]["witness"]["close"]["valid"] and report["funds"]["EFA"]["witness"]["close"]["valid"]


@pytest.mark.parametrize("units", [1, 2])
def test_k1_the_other_fund_is_tried_in_its_own_two_units(units):
    w = good_witness("SPY")
    w[w.index < SPLIT_DAY] /= units
    assert with_files(GLD=w)[2]["GLD"]["is_of"] == ["SPY"]


def test_k1_seven_right_files_adjusted_for_dividends_are_not_of_another_fund():
    wrong = {}
    for f in fa.FUNDS:
        factor = (BASE[f]["adjusted"] / BASE[f]["tiingo"]["close"]).loc[:fa.WITNESS_END]
        wrong[f] = good_witness(f).mul(factor, axis=0)
    report, text, files = with_files(**wrong)
    assert all(x["below_half"] and x["is_of"] == [] and len(x["other_funds"]) == 6 for x in files.values())
    assert text.count(NOBODY) == 14 and "it is of " not in text and "can be repeated" not in text
    assert not any(r["witness"]["close"]["valid"] for r in report["funds"].values())


def test_k1_and_k2_a_fund_that_is_not_one_of_the_seven():
    w = good_witness("EFA")
    w[["open", "close"]] = 300 + 50 * np.random.default_rng(5).random((len(w), 2))
    _, text, files = with_files(VNQ=w)
    assert files["VNQ"]["below_half"] and files["VNQ"]["is_of"] == []
    assert f"- VNQ_1.csv: {NOBODY}. It is not repeated" in text and "can be repeated" not in text
    assert "it is not repeated again and no other source is looked for" in text and "M1 stops (K2)" in text


def test_k2_is_said_only_if_there_is_a_file_below_50_percent():
    _, text, files = with_files()
    assert not any(x["below_half"] for x in files.values())
    assert "control closes (J2): none. At that share" in text and "K2" not in text and "K1" not in text


def flat_funds(edit, own=0):
    """EFA at 10 USD and SPY at 20, 1,000 control closes each. ``edit``: changes the file, which is the one of EFA received as
    SPY. Its first ``own`` closes are the ones of SPY."""
    t, y, w = flat()
    s = t * 2
    w.iloc[:own] = 20.0
    edit(w)
    thirds = {"SPY": fa.ThirdWitness(w, s, s.copy(), lambda index: np.ones(len(index)), SESSIONS[:1000], {"SPY_1.csv": w}),
              "EFA": third(t.copy(), t, y)}
    fa.find_the_fund(thirds, {"SPY": {"SPY_1.csv": w}})
    return thirds["SPY"].files["SPY_1.csv"]


@pytest.mark.parametrize("absent, wrong, found", [(0, 10, True), (0, 11, False), (200, 8, True), (200, 9, False)])
def test_k1_the_exact_limit_of_99_percent_over_the_closes_with_a_price(absent, wrong, found):
    def edit(w):
        w.iloc[:absent, 1] = np.nan
        w.iloc[absent:absent + wrong, 1] = 11.0
    x = flat_funds(edit)
    assert x["other_funds"]["EFA"]["control_closes"] == 1000 - absent and x["below_half"]
    assert x["is_of"] == (["EFA"] if found else [])


@pytest.mark.parametrize("own, compared", [(499, True), (500, False)])
def test_k1_a_file_at_50_percent_is_not_compared_with_the_others(own, compared):
    x = flat_funds(lambda w: None, own)
    assert x["below_half"] is compared and bool(x["other_funds"]) is compared and x["is_of"] == []


def test_k1_without_a_control_close_of_the_other_fund_it_is_not_of_it():
    t, y, w = flat()
    s = t * 2
    thirds = {"SPY": fa.ThirdWitness(w, s, s.copy(), lambda index: np.ones(len(index)), SESSIONS[:1000], {"a": w}),
              "EFA": third(t.copy(), t, y + 1)}                         # the two sources of EFA never agree
    fa.find_the_fund(thirds, {"SPY": {"a": w}})
    x = thirds["SPY"].files["a"]
    assert x["other_funds"] == {"EFA": {"control_closes": 0, "agrees": 0, "agrees_pct": None}} and x["is_of"] == []


# --- K3. the years checked with the issuer ------------------------------------------------------------

@pytest.mark.parametrize("with_witness", [True, False])
def test_k3_eem_also_needs_2007(with_witness):
    w = good_witness("EEM") if with_witness else None
    doubts = lambda years: [x["date"] for x in run(fresh("EEM"), w, "EEM", issuer_years=issuer("EEM", years))[0]["doubtful"]]  # noqa: E731
    every = set(range(2006, 2026))                                      # N1: 2007 and all the others
    assert doubts(every - {2007}) == ["2007"] and doubts(every - {2020}) == ["2020"] and doubts(every) == []


@pytest.mark.parametrize("fund", ["VNQ", "GLD"])
def test_n1_a_fund_without_a_file_of_its_issuer_needs_only_two_years(fund):
    assert fa.issuer_years(fund) == (2008, 2020)
    assert run(fresh(fund), good_witness(fund), fund, issuer_years=issuer(fund, (2008, 2020)))[0]["passes"]


def test_p2_dbc_needs_the_years_that_were_read():
    assert fa.issuer_years("DBC") == tuple(range(2006, 2023))
    assert run(fresh("DBC"), good_witness("DBC"), "DBC", issuer_years=issuer("DBC"))[0]["passes"]
    result, _ = run(fresh("DBC"), good_witness("DBC"), "DBC", issuer_years=issuer("DBC", (2008, 2020)))
    assert {x["date"] for x in result["doubtful"]} == {str(y) for y in range(2006, 2023)} - {"2008", "2020"}


def test_n1_the_four_funds_need_every_year():
    assert all(fa.issuer_years(f) == tuple(range(2006, 2026)) for f in ("SPY", "EFA", "EEM", "IEF"))
    result, _ = run(fresh("EEM"), good_witness("EEM"), "EEM", issuer_years=issuer("EEM", (2008, 2020)))
    assert {x["date"] for x in result["doubtful"]} == {str(y) for y in range(2006, 2026)} - {"2008", "2020"}


# --- rows on days that are not sessions, and "both" (L-8 of the seventh review) -----------------------

def test_the_rows_on_a_holiday_are_counted_and_change_nothing(healthy):
    d, w = dispute(0.005), good_witness()
    closed = pd.DatetimeIndex(["2007-01-02", "2007-12-25", "2010-01-02"], tz="UTC")     # special closing, holiday, Saturday
    assert not closed.isin(SESSIONS).any()
    extra = pd.concat([w, pd.DataFrame({"open": 777.77, "close": 777.77}, index=closed)]).sort_index()
    (a, p), (b, q) = run(d, w, files={"x": w}), run(d, extra, files={"x": extra})
    assert (a["witness"].pop("rows_not_sessions"), b["witness"].pop("rows_not_sessions")) == (0, 3) and a == b
    pd.testing.assert_frame_equal(p, q)
    text = text_of(healthy, run(d, extra)[0])
    assert "- Rows on days that are not sessions: 3. They are not used" in text and "777.77" not in text


def test_the_sessions_before_the_first_row_of_dbc_are_not_closed_days():
    first = good_witness("SPY").iloc[:5]                                # January 2006, before DBC starts in Tiingo
    result, _ = run(fresh("DBC"), pd.concat([first, good_witness("DBC")]), "DBC")
    assert result["witness"]["rows_not_sessions"] == 0


def test_both_is_not_counted_as_settled_where_the_witness_is_not_valid(healthy):
    d, w = dispute(0.0008), good_witness()
    w.loc[D, "close"] *= 1.0004
    assert "| EFA | yes | yes | 1 | 1, 1 of them both | 0 (25) |" in text_of(healthy, run(d, w)[0])
    w.loc[SESSIONS[100:140], "close"] *= 1.05                           # more than 1 % of the control closes
    result, _ = run(d, w)
    assert result["witness"]["close"]["disputes"]["both"]["days"] == 1 and not result["witness"]["close"]["valid"]
    assert "| EFA | NO | yes | 1 | 0 | 1 (25) |" in text_of(healthy, result)


def test_h4_the_key_days_one_by_one_and_the_first_result_in_sight(healthy):
    assert SESSIONS[1000] < ts("2009-12-31") < SESSIONS[1059]
    d = spoil(fresh(), "tiingo", SESSIONS[1000:1060], 1.006)
    d = spoil(d, "tiingo", [ts("2010-03-01")], 1.02, "open")
    result, _ = run(d, good_witness())
    text = text_of(healthy, result)
    keys = text.split("Key days in dispute:\n")[1].strip().split("\n\n")[0].splitlines()[2:]
    assert "| 2009-12-31 | close | yahoo | witness: yahoo | kept |" in keys
    assert "| 2010-03-01 | open | yahoo | witness: yahoo | doubtful |" in keys
    n = result["witness"]["without_witness"]["close"]
    assert n >= 60 and f"| EFA | yes | yes | {n} ABOVE THE LIMIT | {n} | 0 (25) | 1 | 1 | 0 (11) | {n} | 1 |" in text
    assert "less strict than the rules the funds failed, and it was decided knowing that they failed" in text
    assert fa.FIRST_AUDIT in text and "addenda 1 to 11" in text


def test_h2_the_report_says_if_it_is_valid_and_never_rounds_up(healthy):
    assert fa.percent_down(98_996, 100_000) == 98.99 and fa.percent_down(99, 100) == 99.0 and fa.percent_down(0, 0) is None
    result, _ = run(dispute(0.005), good_witness("EEM"))
    text = text_of(healthy, result)
    assert "- NOT VALID, it settles nothing for the closes: it has a price on" in text and "| EFA | NO | NO | 1 | 0 | 1 (25) |" in text
    assert "- Valid for the closes: it has a price on 2831 of 2831 sessions (100.00 %, at least 95%), and agrees on" in text


def test_the_report_with_the_witness_has_no_price():
    changed, witnesses = {}, {f: good_witness(f) for f in fa.FUNDS}
    for f in ("EEM", "VNQ", "DBC"):
        a, b = (ts(x) for x in fa.WITNESS_GROUPS[f])
        days = SESSIONS[(SESSIONS >= a) & (SESSIONS <= b)]
        changed[f] = spoil(spoil(fresh(f), "tiingo", days, 1.013), "tiingo", days, 1.013, "open")
        witnesses[f].loc[days[:9], "close"] *= 1.1
        witnesses[f].loc[days[9:15], "close"] = changed[f]["tiingo"].loc[days[9:15], "close"]
    witnesses["SPY"], witnesses["IEF"] = good_witness("EFA"), good_witness("IEF") * 1.01                # K1: one of each kind
    report, _ = fa.audit_all(all_funds(**changed), make_rate(), ALL_ISSUER, witnesses, {f: {f: w} for f, w in witnesses.items()})
    text = fa.report_markdown(report)
    assert text.isascii() and json.dumps(report, allow_nan=False)
    assert "it is of EFA" in text and NOBODY in text
    decimals = list(numbers_in(report))
    assert {k for k, _ in decimals} == {"diff_pct", "sessions_pct", "agrees_pct"}
    allowed = {f"{v:.3f}" for k, v in decimals if k == "diff_pct"} | {f"{v:.2f}" for k, v in decimals if k != "diff_pct"}
    assert set(re.findall(r"-?\d+\.\d+", text)) <= allowed
    tokens = set(re.findall(r"\d+\.\d+", text + json.dumps(report))) - allowed - {str(v) for _, v in decimals}
    prices = {f"{p:.{k}f}" for f in fa.FUNDS for t in (witnesses[f], changed.get(f, BASE[f])["tiingo"][["open", "close"]])
              for p in t.to_numpy().ravel() for k in (2, 3, 4)}
    assert not tokens & prices


def near(control_days, with_price=None, agrees=None):
    with_price = control_days if with_price is None else with_price
    return {"control_days": control_days, "with_price": with_price, "agrees": with_price if agrees is None else agrees}


def test_the_agreement_near_the_groups_is_counted_and_decides_nothing(healthy):
    """Not in addendum 5: the owner asked for it. Control days inside the group and in the 20 sessions on each side."""
    a, b = (ts(x) for x in fa.WITNESS_GROUPS["VNQ"])
    i, j = SESSIONS.get_loc(a), SESSIONS.get_loc(b)
    inside = SESSIONS[i:j + 1]
    d = spoil(fresh("VNQ"), "tiingo", [*inside[3:], SESSIONS[i - 1]], 1.006)    # control closes: 3 inside, 19 before, 20 after
    w = good_witness("VNQ")
    before = run(d, w, "VNQ")[0]
    assert before["witness"]["near_group"] == {
        "before": {"close": near(19), "open": near(20)}, "inside": {"close": near(3), "open": near(len(inside))},
        "after": {"close": near(20), "open": near(20)}}
    w.loc[[SESSIONS[i - 20], SESSIONS[i - 21], inside[0], inside[2], SESSIONS[j + 20], SESSIONS[j + 21]], "close"] *= 1.05
    w.loc[[SESSIONS[j + 1], inside[5]], "open"] *= 1.05
    w.loc[SESSIONS[j + 2], "close"] = np.nan
    result = run(d, w, "VNQ")[0]
    assert result["witness"]["near_group"] == {
        "before": {"close": near(19, 19, 18), "open": near(20)},
        "inside": {"close": near(3, 3, 1), "open": near(len(inside), len(inside), len(inside) - 1)},
        "after": {"close": near(20, 19, 18), "open": near(20, 20, 19)}}
    for key in ("passes", "disagreements", "close_disagreements", "doubtful", "failures"):      # it decides nothing
        assert result[key] == before[key]
    text = text_of(healthy, result, "VNQ")
    assert "it is not in addendum 5, the owner asked for it" in text and "it decides nothing" in text
    n = len(inside)
    assert "| 20 sessions before | 19 | 19 | 18 | 20 | 20 | 20 |" in text and f"| Inside | 3 | 3 | 1 | {n} | {n} | {n - 1} |" in text
    assert "| 20 sessions after | 20 | 19 | 18 | 20 | 20 | 19 |" in text


# --- H6 -----------------------------------------------------------------------------------------------

def test_h6_a_step_that_cannot_be_measured_is_said_before_the_confirmation(healthy):
    d = fresh()
    ex = an_ex_date(d)
    before = SESSIONS[SESSIONS.get_loc(ex) - 1]
    d["tiingo"].loc[before, fa.PRICES] /= 1000
    adjusted = loop_adjusted(BASE["EFA"]["tiingo"]["close"], {k: v for k, v in d["events"].items() if k != ex})
    adjusted[before] /= 1000
    days = [{"fund": "EFA", "date": fa.iso(before), "field": "close", "use": "yahoo"} | OWNER]
    event = {"fund": "EFA", "date": fa.iso(ex), "dividend": d["events"][ex][0], "split": 1, "cause": "step"}
    result, _ = run(d, None, adjusted=adjusted, days=days, events=[event | WHO])
    why = next(x["why"] for x in result["doubtful"] if x["date"] == fa.iso(ex))
    assert "cannot be measured" in why and why.endswith("The owner has not confirmed it")
    first = text_of(healthy, result).split("## To read first\n\n")[1].splitlines()[0]
    assert first == f"- STEP THAT CANNOT BE MEASURED, because the factor with the values of Tiingo is impossible (H6): EFA {fa.iso(ex)}, NOT CONFIRMED"
    # the opposite case: a step that can be measured does not say it
    d = fresh()
    del d["yahoo_events"][ex]
    event = event | {"dividend": 5 * d["events"][ex][0], "cause": "sources differ"}
    result, _ = run(d, None, events=[event | WHO])
    assert "REMAINS" in str(result["doubtful"]) and "cannot be measured" not in str(result["doubtful"])


@pytest.mark.parametrize("other, shown", [(200.0, 100.0), (200.01, "more than 100"), (99.5, 0.5), (None, None)])
def test_h6_above_100_percent_only_that_is_said(other, shown):
    assert fa.shown_difference(100.0, other) == shown


def test_h6_in_the_report_and_in_the_result(healthy):
    d = fresh()
    d["tiingo"].loc[D, fa.PRICES] /= 1000
    for when, field in ((D, "close"), (ts("2006-06-01"), "open")):
        d["tiingo"].loc[when, field] = 0.07
    result, _ = run(d, None)
    assert [e["diff_pct"] for e in result["disagreements"]] == ["more than 100"] * 2
    assert f"| {fa.iso(D)} | close | no | more than 100 | " in text_of(healthy, result)
