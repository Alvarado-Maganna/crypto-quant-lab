"""Addendum 5 of the Phase 8 M1 audit on invented data: the third witness (H2 to H4), H6, and the information that the owner
asked for apart. Each rule has a case that passes and one that does not. The files (H1) are in ``test_phase8_m1_witness.py``.
"""
import json
import re

import numpy as np
import pandas as pd
import pytest

from fund_fakes import NAMES, OWNER, SESSIONS, SPLIT_DAY, WHO, loop_adjusted, make_rate, ts
from src import fund_audit as fa
from test_fund_audit import ALL_ISSUER, BASE, all_funds, an_ex_date, fresh, issuer, no_network, numbers_in, scaled  # noqa: F401

WINDOW = SESSIONS[SESSIONS <= fa.WITNESS_END]
D = SESSIONS[1000]                                      # an ordinary day inside the window of the witness


def good_witness(fund="EFA", source="tiingo"):
    """The right prices: the ones both sources have before anything is spoiled."""
    t = BASE[fund][source]
    return t.loc[t.index <= fa.WITNESS_END, ["open", "close"]].copy()


def run(d, witness, fund="EFA", adjusted=None, **res):
    """The adjusted close of the source is the one of its own closes, unless ``adjusted`` is given."""
    res.setdefault("issuer_years", issuer(fund))
    one = d["tiingo"]
    adjusted = fa.scaled_adjusted_close(loop_adjusted(one["close"], fa.table_events(one)[0]) if adjusted is None else adjusted)
    result, prices, _ = fa.audit_fund(fund, d["tiingo"], d["yahoo"], d["yahoo_events"], ticker=fund, name=NAMES[fund],
                                      adjusted=adjusted, resolutions=fa.read_resolutions(res), sessions=SESSIONS, witness=witness)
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
    assert "addenda 1 to 4" in text and "hird witness" not in text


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
    assert x.valid == {"close": valid, "open": True} and x.found == 1000 - absent


@pytest.mark.parametrize("absent, valid", [(10, True), (11, False)])
def test_h2_2_a_control_day_without_a_price_does_not_agree(absent, valid):
    t, y, w = flat()
    w.iloc[:absent, w.columns.get_loc("close")] = np.nan
    assert third(w, t, y).valid["close"] is valid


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
    assert (result["failures"], result["doubtful"], result["close_disagreements"]) == \
        (first["failures"], first["doubtful"], first["close_disagreements"]) and first["failures"]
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


def test_h3_a_decision_of_the_owner_on_a_settled_day_is_refused():
    days = [{"fund": "EFA", "date": fa.iso(D), "field": "close", "use": "tiingo"} | OWNER]
    assert run(dispute(0.03), None, days=days)[0]["passes"]
    with pytest.raises(fa.ResolutionError, match="not doubtful"):
        run(dispute(0.03), good_witness(), days=days)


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
    assert fa.FIRST_AUDIT in text and "addenda 1 to 5" in text


def test_h2_the_report_says_if_it_is_valid_and_never_rounds_up(healthy):
    assert fa.percent_down(98_996, 100_000) == 98.99 and fa.percent_down(99, 100) == 99.0 and fa.percent_down(0, 0) is None
    result, _ = run(dispute(0.005), good_witness("EEM"))
    text = text_of(healthy, result)
    assert "- NOT VALID, it settles nothing for the closes: it agrees on" in text and "| EFA | NO | NO | 1 | 0 | 1 (25) |" in text
    assert "- Valid for the closes: it agrees on" in text


def test_the_report_with_the_witness_has_no_price():
    changed, witnesses = {}, {f: good_witness(f) for f in fa.FUNDS}
    for f in ("EEM", "VNQ", "DBC"):
        a, b = (ts(x) for x in fa.WITNESS_GROUPS[f])
        days = SESSIONS[(SESSIONS >= a) & (SESSIONS <= b)]
        changed[f] = spoil(spoil(fresh(f), "tiingo", days, 1.013), "tiingo", days, 1.013, "open")
        witnesses[f].loc[days[:9], "close"] *= 1.1
        witnesses[f].loc[days[9:15], "close"] = changed[f]["tiingo"].loc[days[9:15], "close"]
    report, _ = fa.audit_all(all_funds(**changed), make_rate(), ALL_ISSUER, witnesses)
    text = fa.report_markdown(report)
    assert text.isascii() and json.dumps(report, allow_nan=False)
    decimals = list(numbers_in(report))
    assert {k for k, _ in decimals} == {"diff_pct", "sessions_pct", "agrees_pct"}
    allowed = {f"{v:.3f}" for k, v in decimals if k == "diff_pct"} | {f"{v:.2f}" for k, v in decimals if k != "diff_pct"}
    assert set(re.findall(r"-?\d+\.\d+", text)) <= allowed
    tokens = set(re.findall(r"\d+\.\d+", text + json.dumps(report))) - allowed - {str(v) for _, v in decimals}
    prices = {f"{p:.{k}f}" for f in fa.FUNDS for t in (witnesses[f], changed.get(f, BASE[f])["tiingo"][["open", "close"]])
              for p in t.to_numpy().ravel() for k in (2, 3, 4)}
    assert not tokens & prices


def test_the_agreement_near_the_groups_is_counted_and_decides_nothing(healthy):
    """Not in addendum 5: the owner asked for it. Control days inside the group and in the 20 sessions on each side."""
    a, b = (ts(x) for x in fa.WITNESS_GROUPS["VNQ"])
    i, j = SESSIONS.get_loc(a), SESSIONS.get_loc(b)
    inside = SESSIONS[i:j + 1]
    d = spoil(fresh("VNQ"), "tiingo", [*inside[3:], SESSIONS[i - 1]], 1.006)    # control closes: 3 inside, 19 before, 20 after
    w = good_witness("VNQ")
    before = run(d, w, "VNQ")[0]
    assert before["witness"]["near_group"] == {
        "before": {"close": {"control_days": 19, "agrees": 19}, "open": {"control_days": 20, "agrees": 20}},
        "inside": {"close": {"control_days": 3, "agrees": 3}, "open": {"control_days": len(inside), "agrees": len(inside)}},
        "after": {"close": {"control_days": 20, "agrees": 20}, "open": {"control_days": 20, "agrees": 20}}}
    w.loc[[SESSIONS[i - 20], SESSIONS[i - 21], inside[0], inside[2], SESSIONS[j + 20], SESSIONS[j + 21]], "close"] *= 1.05
    w.loc[[SESSIONS[j + 1], inside[5]], "open"] *= 1.05
    result = run(d, w, "VNQ")[0]
    assert result["witness"]["near_group"] == {
        "before": {"close": {"control_days": 19, "agrees": 18}, "open": {"control_days": 20, "agrees": 20}},
        "inside": {"close": {"control_days": 3, "agrees": 1}, "open": {"control_days": len(inside), "agrees": len(inside) - 1}},
        "after": {"close": {"control_days": 20, "agrees": 19}, "open": {"control_days": 20, "agrees": 19}}}
    for key in ("passes", "disagreements", "close_disagreements", "doubtful", "failures"):      # it decides nothing
        assert result[key] == before[key]
    text = text_of(healthy, result, "VNQ")
    assert "it is not in addendum 5, the owner asked for it" in text and "it decides nothing" in text
    assert "| 20 sessions before | 19 | 18 | 20 | 20 |" in text and f"| Inside | 3 | 1 | {len(inside)} | {len(inside) - 1} |" in text
    assert "| 20 sessions after | 20 | 19 | 20 | 19 |" in text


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
