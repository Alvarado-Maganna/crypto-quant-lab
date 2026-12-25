"""The draft of the resolutions of Phase 8 M1 (addenda 9, M2 to M6, 10, N1, N4 and N6, and 11, P2), with invented payments.
It adds nothing without a record."""
import json
from datetime import date

import pytest

import test_phase8_m1_download as td  # noqa: F401  (it adds the folder of the scripts)
from issuer_fakes import as_xlsx, ishares, pay, quarterly, state_street
from fund_fakes import SESSIONS, loop_adjusted, make_rate, ts
from src import fund_audit as fa
from src.data import issuers
from test_fund_audit import all_funds, fresh, no_network  # noqa: F401

from test_fund_issuers import eem

import draft_phase8_m1_resolutions as dr  # noqa: E402

CASES = {"SPY": ["2008", "2020"], "EFA": ["2006-01-03 2006-12-21", "2006-12-21 2007-12-24", "2008", "2020"],
         "EEM": ["split", "2006-01-03 2006-12-20", "2006-12-20 2007-12-24", "2007", "2008", "2020"], "VNQ": ["2008", "2020"],
         "IEF": ["2019-12-19 2020-02-03", "2020-12-17 2021-02-01", "2008", "2020"], "GLD": ["2008", "2020"],
         "DBC": ["2008-12-15 2018-12-24", "2019-12-23 2022-12-19", "2008", "2020"]}


def results(cases=CASES):
    def case(text):
        if text == "split":
            return {"date": "2008-07-24", "what": "event", "why": "the splits differ"}
        if " " in text:
            a, b = text.split()
            return {"date": b, "what": "event", "why": f"long gap without payments since {a}"}
        return {"date": text, "what": "issuer", "why": fa.NOT_CHECKED}
    return {"funds": {f: {"doubtful": [case(c) for c in cs]} for f, cs in cases.items()}}


YEARLY = [pay(date(y, 12, 24), 0.5) for y in range(2003, 2026) if y != 2025 and y != 2006] + [pay("2025-06-20", 0.5), pay("2006-12-21", 0.4)]


def record(**payments):
    given = {"SPY": quarterly(), "EFA": YEARLY, "EEM": [*YEARLY[:-1], pay("2006-12-20", 0.4)], "IEF": quarterly()} | payments
    return {"funds": {f: issuers.read_payments(as_xlsx(state_street(p) if f == "SPY" else ishares(f, p)), f)
                      | {"address": f"https://{f}", "received_utc": "2026-12-25T01:02:03Z", "sha256": "a" * 64}
                      for f, p in given.items() if p is not None}}


def named(draft):
    return {(k, e["fund"], e.get("year") or e.get("date") or e["to"]) for k, es in draft.items() for e in es}


FOUR = ("SPY", "EFA", "EEM", "IEF")
EVERY = {("issuer_years", f, y) for f in FOUR for y in range(2006, 2026)}
FIXED = {("issuer_years", "GLD", y) for y in (2008, 2020)} | {("issuer_years", "DBC", y) for y in range(2006, 2023)} | {("gaps", "DBC", "2018-12-24"), ("gaps", "DBC", "2022-12-19")} | {
    ("issuer_totals", "VNQ", d) for d in ("2008-01-31", "2009-01-31", "2020-01-31", "2021-01-31")}


def test_the_draft_has_every_year_and_only_what_a_record_supports():
    """N1. The two gaps of IEF have payments of the issuer inside: the draft says it and does not confirm them."""
    draft, left, gaps = dr.make_draft(results(), record())
    assert named(draft) == EVERY | FIXED | {
        ("gaps", "EFA", "2006-12-21"), ("gaps", "EFA", "2007-12-24"), ("gaps", "EEM", "2006-12-20"), ("gaps", "EEM", "2007-12-24"),
        ("events", "EEM", "2008-07-24")}
    assert [x.split(",")[0] for x in left] == ["IEF 2020-02-03", "IEF 2021-02-01"] and all("payment(s) inside" in x for x in left)
    assert set(draft) == set(fa.RESOLUTION_KEYS) and draft["days"] == draft["confirmations"] == []
    last = next(e for e in draft["issuer_years"] if (e["fund"], e["year"]) == ("SPY", 2025))
    assert len(last["payments"]) == 3 and "until 2025-11-30" in last["reason"]


def test_n1_the_draft_says_where_the_payments_are_in_each_gap():
    inside = [*YEARLY, pay("2007-06-20", 0.1)]
    draft, left, gaps = dr.make_draft(results({"EFA": CASES["EFA"]}), record(EFA=inside))
    assert gaps == [
        "EFA, gap from 2006-01-03 to 2006-12-21: payments of the issuer on an edge: 2006-12-21; inside: none",
        "EFA, gap from 2006-12-21 to 2007-12-24: payments of the issuer on an edge: 2006-12-21, 2007-12-24; inside: 2007-06-20"]
    assert len(left) == 1 and "1 payment(s) inside" in left[0] and ("gaps", "EFA", "2007-12-24") not in named(draft)
    gone = [r for r in YEARLY if r[1].isoformat() != "2006-12-21"]      # the case that the ninth review tried
    draft, left, gaps = dr.make_draft(results({"EFA": CASES["EFA"]}), record(EFA=gone))
    assert len(gaps) == 2 and all("WARNING: the issuer has no payment on the edge 2006-12-21" in x for x in gaps)


def test_the_fixed_records_are_the_ones_of_the_prompt():
    draft, left, _ = dr.make_draft(results({f: CASES[f] for f in ("DBC", "GLD", "VNQ")}), {"funds": {}})
    assert named(draft) == FIXED and not left
    sec = "https://www.sec.gov/Archives/edgar/data/"
    first, second = (next(e for e in draft["issuer_years"] if (e["fund"], e["year"]) == ("DBC", y)) for y in (2008, 2020))
    gold = [e for e in draft["issuer_years"] if e["fund"] == "GLD"]
    assert first["payments"] == [{"date": "2008-12-15", "amount": 0.34, "decimals": 2}] and "2008-12-17" in first["reason"] and "derived" in first["reason"]
    assert "000119312509035871" in first["source"] and second["payments"] == [] and "000156459021009012" in second["source"]
    long, short = draft["gaps"]
    assert (long["from"], short["from"]) == ("2008-12-15", "2019-12-23")
    assert "from 2009 to 2017" in long["reason"] and "record date 2018-12-26" in long["reason"]
    assert all(sec + x in long["source"] for x in ("1328237/000119312511049988/d10k.htm", "1328237/000119312514080467/d643148d10k.htm",
                                                   "1328237/000156459019005072/dbc-10k_20181231.htm"))
    assert "2020 and 2021" in short["reason"] and "does not say expressly that it was the only one" in short["reason"]
    assert all(sec + x in short["source"] for x in ("1328237/000156459021009012/dbc-10k_20201231.htm",
                                                    "1328237/000156459023002358/dbc-10k_20221231.htm"))
    assert [e["payments"] for e in gold] == [[], []] and [e["fiscal_years"] for e in gold] == [
        [["2007-10-01", "2008-09-30"], ["2008-10-01", "2009-09-30"]], [["2019-10-01", "2020-09-30"], ["2020-10-01", "2021-09-30"]]]
    assert sec + "1222333/000095012309066100/y02316e10vk.htm" in gold[0]["source"]
    assert all(sec + x in gold[1]["source"] for x in ("1222333/000119312520301561/d74464d10k.htm", "1222333/000119312521340496/d121499d10k.htm"))
    assert [(e["from"], e["to"], e["total"]) for e in draft["issuer_totals"]] == [
        ("2007-02-01", "2008-01-31", 3.111), ("2008-02-01", "2009-01-31", 3.0), ("2019-02-01", "2020-01-31", 3.144), ("2020-02-01", "2021-01-31", 3.334)]
    assert sec + "734383/000093247112004007/specialized_final.htm" in draft["issuer_totals"][1]["source"]
    assert sec + "734383/000110465922040752/tm228084d2_ncsr.htm" in draft["issuer_totals"][2]["source"]
    assert all(e["by"] == "issuer" for es in draft.values() for e in es)


def test_p2_every_year_of_dbc_is_the_one_of_the_prompt():
    draft, left, _ = dr.make_draft(results({"DBC": ["2008", "2020"]}), {"funds": {}})
    sec = "https://www.sec.gov/Archives/edgar/data/1328237/"
    k2008, k2010, k2013 = "000119312509035871/d10k.htm", "000119312511049988/d10k.htm", "000119312514080467/d643148d10k.htm"
    k2018, k2020, k2022 = ("000156459019005072/dbc-10k_20181231.htm", "000156459021009012/dbc-10k_20201231.htm",
                           "000156459023002358/dbc-10k_20221231.htm")
    paid = {2006: ("2006-12-18", 0.61, 2, k2008), 2007: ("2007-12-17", 0.76, 2, k2008), 2008: ("2008-12-15", 0.34, 2, k2008),
            2018: ("2018-12-24", 0.18853, 5, k2018), 2019: ("2019-12-23", 0.25383, 5, k2020), 2022: ("2022-12-19", 0.14467, 5, k2022)}
    nothing = {2009: k2010, 2010: k2010, 2011: k2013, 2012: k2013, 2013: k2013, 2014: k2018, 2015: k2018, 2016: k2018, 2017: k2018,
               2020: k2020, 2021: k2022}
    found = {e["year"]: e for e in draft["issuer_years"]}
    assert set(found) == set(range(2006, 2023)) == set(paid) | set(nothing) and not left
    for y, (when, amount, decimals, source) in paid.items():
        assert found[y]["payments"] == [{"date": when, "amount": amount, "decimals": decimals}] and "derived" in found[y]["reason"]
        assert found[y]["source"].endswith(sec + source)
    for y, source in nothing.items():
        assert found[y]["payments"] == [] and found[y]["source"].endswith(sec + source) and str(y) in found[y]["reason"]
    assert [y for y in found if "does not say expressly that it was the only one" in found[y]["reason"]] == [2022]


def test_m3_the_edges_of_the_gaps_of_dbc_come_from_their_record_dates():
    assert [dr.ex_date(d) for d in ("2018-12-26", "2019-12-24", "2022-12-20")] == ["2018-12-24", "2019-12-23", "2022-12-19"]
    other = {"DBC": ["2008-12-15 2018-12-21", "2019-12-23 2023-12-18"]}
    draft, left, _ = dr.make_draft(results(other), {"funds": {}})       # other dates than the ones that were read
    assert not draft["gaps"] and len(left) == 2


def test_n6_the_split_of_eem():
    draft, left, _ = dr.make_draft(results({"EEM": ["split"]}), record())
    (split,) = draft["events"]
    assert (split["fund"], split["date"], split["dividend"], split["split"], split["cause"]) == ("EEM", "2008-07-24", 0, 3.0, "sources differ")
    assert "0001193125-08-216881" in split["source"] and "08-158" in split["source"] and "https://EEM" in split["source"]
    assert "the month. The day comes from the notice of CME Clearing and is the one of both sources" in split["reason"]
    draft, left, _ = dr.make_draft(results({"EEM": CASES["EEM"]}), record(EEM=None))
    assert not any(draft.values()) and '"dividend"' not in json.dumps(draft)
    assert len(left) == 23 and "the file of the issuer is missing" in left[0]
    draft, left, _ = dr.make_draft(results({"EEM": ["split"]}), record(EEM=[pay("2008-07-24", 0.1), *YEARLY]))
    assert not draft["events"] and "on the day of the split" in left[0]


@pytest.mark.parametrize("record_date, ex", [("2008-12-17", "2008-12-15"), ("2017-09-01", "2017-08-30"), ("2017-09-05", "2017-09-01"),
                                             ("2024-05-24", "2024-05-23"), ("2024-05-28", "2024-05-28")])
def test_m3_the_ex_date_derived_from_the_record_date(record_date, ex):
    assert dr.ex_date(record_date) == ex


def test_a_date_that_the_table_does_not_cover_is_left_without_a_record():
    late = [pay("2006-12-21", 0.4), *(r for r in YEARLY if r[1].year > 2006)]       # nothing before 2006: is the first gap really empty?
    draft, left, _ = dr.make_draft(results({"EFA": CASES["EFA"], "SPY": ["2008", "2020"]}),
                                   record(EFA=late, SPY=[r for r in quarterly() if r[1].year < 2020], EEM=None, IEF=None))
    assert named(draft) == {("gaps", "EFA", "2007-12-24"), *(("issuer_years", "EFA", y) for y in range(2007, 2026)),
                            *(("issuer_years", "SPY", y) for y in range(2006, 2019))}
    why = {" ".join(x.split(",")[0].split()): x.split(":")[-1].strip() for x in left}
    assert why.pop("EFA 2006-12-21") == "the table of the issuer does not cover those dates"
    assert set(why) == {"EFA 2006", *(f"SPY {y}" for y in range(2019, 2026))}
    assert set(why.values()) == {"the table of the issuer does not cover the whole year"}


def test_nothing_without_a_record_is_added():
    assert dr.make_draft(results({}), record())[0] == {k: [] for k in fa.RESOLUTION_KEYS}
    draft, left, _ = dr.make_draft(results({"SPY": ["2008"], "VNQ": ["2009"], "GLD": ["2009"], "DBC": ["2023"]}), {"funds": {}})
    assert named(draft) == {("issuer_years", "DBC", y) for y in range(2006, 2023)} and len(left) == 23
    done = {"funds": {"SPY": {"doubtful": [{"date": "2008-01-02", "what": "close", "why": "A7, step 3"},
                                           {"date": "2010", "what": "issuer", "why": "payments differ from the record of the issuer"}],
                              "issuer_years_checked": [y for y in range(2006, 2026) if y != 2015]}}}
    draft, left, _ = dr.make_draft(done, record())                      # not what is already in resolutions.json
    assert named(draft) == {("issuer_years", "SPY", 2015)} and left == ["SPY 2010, payments differ from the record of the issuer: "
                                                                        "this draft has no record for it"]


def test_the_program_of_the_draft(tmp_path, capsys):
    assert dr.main(folder=tmp_path) == 2
    (tmp_path / "results.json").write_text(json.dumps(results()))
    assert dr.main(folder=tmp_path) == 2 and not (tmp_path / "resolutions-draft.json").exists()
    quiet = [r for r in quarterly() if (r[1].year, r[1].month) not in ((2019, 12), (2020, 12))]
    (tmp_path / "issuer-payments.json").write_text(json.dumps(record(IEF=quiet)))
    (tmp_path / "resolutions.json").write_text("{}")
    assert dr.main(folder=tmp_path) == 0 == dr.main(folder=tmp_path)
    screen = capsys.readouterr().out
    assert "stay without a record: 0" in screen and "issuer_years: GLD 2008" in screen and "issuer_totals: VNQ 2020-02-01 to 2021-01-31" in screen
    path = tmp_path / "resolutions-draft.json"
    assert fa.read_resolutions(json.loads(path.read_text())) and (tmp_path / "resolutions.json").read_text() == "{}"
    path.write_text("{}")
    assert dr.main(folder=tmp_path) == 2 and path.read_text() == "{}" and "changes made by hand" in capsys.readouterr().out
    (tmp_path / "results.json").write_text("{")
    assert dr.main(folder=tmp_path) == 1


def test_the_draft_of_the_committed_result_covers_the_28_cases_and_the_new_years():
    committed = json.loads((dr.FOLDER / "results.json").read_text(encoding="utf-8"))
    cases = dr.pending(committed)
    if len(cases) != 28:
        pytest.skip("another audit was committed")
    ends = {f: [d for c in cases if c["fund"] == f and (g := dr.GAP.fullmatch(c["why"])) for d in (g.group(1), c["date"])] for f in ("EFA", "EEM", "IEF")}
    tables = {f: [pay("2003-12-22", 0.1), pay("2025-06-20", 0.1), *(pay(d, 0.1) for d in sorted(set(x)) if d != "2006-01-03")]
              for f, x in ends.items()}
    draft, left, gaps = dr.make_draft(committed, record(**tables))
    assert not left and len(gaps) == 10 and not any("WARNING" in x for x in gaps)
    assert {k: len(v) for k, v in draft.items() if v} == {"events": 1, "issuer_years": 99, "issuer_totals": 4, "gaps": 12}


# --- the whole way: invented payments, the draft, and the whole audit ---------------------------------

def paying(fund, paid):
    """An invented fund with exactly these payments in both sources."""
    d = fresh(fund)
    split = {k: s for k, (_, s) in d["events"].items() if s != 1}
    d["events"] = {ts(k): (v, 1.0) for k, v in paid.items()} | {k: (0.0, s) for k, s in split.items()}
    d["tiingo"]["dividend"] = [d["events"].get(k, (0.0, 1.0))[0] for k in d["tiingo"].index]
    d["yahoo_events"] = {k: (v / (split and k < min(split) and 2 or 1), s) for k, (v, s) in d["events"].items()}
    d["adjusted"] = 0.97 * loop_adjusted(d["tiingo"]["close"], d["events"])
    return d


def invented():
    """The seven funds with the kinds of case of the second audit. VNQ adds up to the totals that were read, and DBC pays on its
    dates; all the other amounts are invented."""
    after = lambda text: fa.iso(SESSIONS[SESSIONS.searchsorted(ts(text))])                               # noqa: E731
    monthly = {after(f"{y}-{m:02d}-01"): 0.3 for y in range(2006, 2026) for m in range(1, 13) if m > 1 and (y, m) != (2025, 12)}
    december = {after(f"{y}-12-17"): 0.3 for y in range(2006, 2025) if y != 2019}
    vnq = {after(f"{y}-{m:02d}-20"): 0.8 for y in range(2006, 2026) for m in (3, 6, 9, 12) if (y, m) != (2025, 12)}
    for a, b, total in (t for x, _ in dr.VNQ_TOTALS.values() for t in x):
        inside = [d for d in vnq if a <= d <= b]
        vnq |= {d: round(total / len(inside), 6) for d in inside}
    dbc = {dr.ex_date(record): float(amount) for amount, record, _ in dr.DBC_PAID.values()} | {"2023-12-18": 0.9, "2024-12-23": 0.8}
    dbc["2006-12-18"] = 0.6149                                          # P2: the document says 0.61
    efa = {"2006-12-21": 0.9, "2007-12-24": 1.1} | {after(f"{y}-{m}-20"): 0.5 for y in range(2008, 2026) for m in ("06", "12") if (y, m) != (2025, "12")}
    funds = {"EFA": paying("EFA", efa), "EEM": eem(3.0003), "VNQ": paying("VNQ", vnq), "IEF": paying("IEF", monthly | december), "DBC": paying("DBC", dbc)}
    return funds | {"SPY": fresh("SPY")}


def tables_of(funds):
    def rows(f):
        old = [pay(date(y, 12, 20), 0.5) for y in (2003, 2004, 2005)]
        return old + [pay(fa.iso(k), v / 3 if f == "EEM" and k < fa.UNITS_SPLIT_DAY else v) for k, (v, _) in sorted(funds[f]["events"].items()) if v]
    return record(**{f: rows(f) for f in FOUR})


def test_the_whole_draft_with_invented_payments_passes_the_whole_audit():
    funds = invented()
    first, _ = fa.audit_all(all_funds(**funds), make_rate(), {})
    draft, left, gaps = dr.make_draft(json.loads(json.dumps(first)), tables_of(funds))
    assert not left and not first["passes"] and any(x["fund"] == "IEF" for x in draft["gaps"]) and any(x["fund"] == "EFA" for x in draft["gaps"])
    assert named(draft) >= EVERY | FIXED | {("events", "EEM", "2008-07-24")}
    fa.check_the_two_records(fa.read_resolutions(json.loads(json.dumps(draft))), tables_of(funds))                             # P4
    report, _ = fa.audit_all(all_funds(**funds), make_rate(), json.loads(json.dumps(draft)))
    assert report["passes"], [(f, r["failures"], r["doubtful"]) for f, r in report["funds"].items() if not r["passes"]]
    text = fa.report_markdown(report)
    assert "Cases: 0." in text and "addenda 1 to 11" in text and fa.WEAKER_ROUNDED in text and fa.WEAKER_UNITS in text and fa.WEAKER_TOTALS in text
    # one payment of the issuer that differs in 2010 is seen by the same way
    tables = tables_of(funds)
    paid = next(p for p in tables["funds"]["EFA"]["payments"] if p["ex_date"][:4] == "2010")
    paid["amount"] *= 1.1
    report, _ = fa.audit_all(all_funds(**funds), make_rate(), dr.make_draft(json.loads(json.dumps(first)), tables)[0])
    assert report["stops"] == ["EFA does not pass"] and report["funds"]["EFA"]["issuer_differences"] == [
        {"date": paid["ex_date"], "why": "the amounts differ"}]
