"""The draft of the resolutions of Phase 8 M1 (addendum 9, M2, M3 and M6), with invented payments. It adds nothing without a record."""
import json
from datetime import date

import pytest

import test_phase8_m1_download as td  # noqa: F401  (it adds the folder of the scripts)
from issuer_fakes import as_xlsx, ishares, pay, quarterly, state_street
from src import fund_audit as fa
from src.data import issuers
from test_fund_audit import no_network  # noqa: F401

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


YEARLY = [pay(date(y, 12, 24), 0.5) for y in range(2003, 2026) if y != 2025 and y != 2006] + [pay("2006-12-21", 0.4)]


def record(**payments):
    given = {"SPY": quarterly(), "EFA": YEARLY, "EEM": [*YEARLY[:-1], pay("2006-12-20", 0.4)], "IEF": quarterly()} | payments
    return {"funds": {f: issuers.read_payments(as_xlsx(state_street(p) if f == "SPY" else ishares(f, p)), f)
                      | {"address": f"https://{f}", "received_utc": "2026-12-25T01:02:03Z", "sha256": "a" * 64}
                      for f, p in given.items() if p is not None}}


def named(draft):
    return {(k, e["fund"], e.get("year") or e.get("date") or e["to"]) for k, es in draft.items() for e in es}


def test_the_draft_has_only_what_a_record_supports():
    quiet = [r for r in quarterly() if (r[1].year, r[1].month) not in ((2020, 3),)]
    draft, left = dr.make_draft(results(), record(IEF=quiet))
    assert named(draft) == {
        ("issuer_years", f, y) for f, y in (("SPY", 2008), ("SPY", 2020), ("EFA", 2008), ("EFA", 2020), ("EEM", 2007), ("EEM", 2008),
                                             ("EEM", 2020), ("IEF", 2008), ("IEF", 2020), ("DBC", 2008), ("DBC", 2020))} | {
        ("gaps", "EFA", "2006-12-21"), ("gaps", "EFA", "2007-12-24"), ("gaps", "EEM", "2006-12-20"), ("gaps", "EEM", "2007-12-24"),
        ("events", "EEM", "2008-07-24")}
    text = "\n".join(left)
    assert len(left) == 8 and sum("no record" in x for x in left) == 6
    assert "IEF 2020-02-03" in text and "IEF 2021-02-01" in text and "1 payment(s) inside" in text
    assert set(draft) == set(fa.RESOLUTION_KEYS) and draft["issuer_totals"] == draft["days"] == draft["confirmations"] == []


def test_the_fixed_records_are_the_ones_of_the_prompt():
    draft, _ = dr.make_draft(results({"EEM": ["split"], "DBC": ["2008", "2020"]}), {"funds": {}})
    split = draft["events"][0]
    assert (split["fund"], split["date"], split["dividend"], split["split"], split["cause"]) == \
        ("EEM", "2008-07-24", 0, 3.0, "sources differ") and "0001193125-08-216881" in split["source"] and "08-158" in split["source"]
    first, second = draft["issuer_years"]
    assert first["payments"] == [{"date": "2008-12-15", "amount": 0.34}] and "2008-12-17" in first["reason"] and "derived" in first["reason"]
    assert "000119312509035871" in first["source"] and second["payments"] == [] and "000156459021009012" in second["source"]
    assert all(e["by"] == "issuer" for es in draft.values() for e in es)


@pytest.mark.parametrize("record_date, ex", [("2008-12-17", "2008-12-15"), ("2017-09-01", "2017-08-30"), ("2017-09-05", "2017-09-01"),
                                             ("2024-05-24", "2024-05-23"), ("2024-05-28", "2024-05-28")])
def test_m3_the_ex_date_derived_from_the_record_date(record_date, ex):
    assert dr.ex_date(record_date) == ex


def test_a_date_that_the_table_does_not_cover_is_left_without_a_record():
    late = [pay("2006-12-21", 0.4), *(r for r in YEARLY if r[1].year > 2006)]       # nothing before 2006: is the first gap really empty?
    draft, left = dr.make_draft(results({"EFA": CASES["EFA"], "SPY": ["2008", "2020"]}),
                                record(EFA=late, SPY=[r for r in quarterly() if r[1].year < 2020], EEM=None, IEF=None))
    assert named(draft) == {("gaps", "EFA", "2007-12-24"), ("issuer_years", "EFA", 2008), ("issuer_years", "EFA", 2020),
                            ("issuer_years", "SPY", 2008)}
    assert [x.split(":")[-1].strip() for x in left] == ["the table of the issuer does not cover those dates",
                                                        "the table of the issuer does not cover the whole year"]


def test_nothing_that_is_not_pending_is_added_and_a_fund_without_a_file_has_nothing():
    assert dr.make_draft(results({}), record())[0] == {k: [] for k in fa.RESOLUTION_KEYS}
    draft, left = dr.make_draft(results({"SPY": ["2008"], "VNQ": ["2008"], "GLD": ["2008"]}), {"funds": {}})
    assert not any(draft.values()) and len(left) == 3
    price = {"funds": {"SPY": {"doubtful": [{"date": "2008-01-02", "what": "close", "why": "A7, step 3"}]}}}
    assert dr.make_draft(price, record()) == ({k: [] for k in fa.RESOLUTION_KEYS}, [])


def test_a_payment_of_eem_on_the_day_of_the_split_is_not_hidden():
    draft, left = dr.make_draft(results({"EEM": ["split"]}), record(EEM=[pay("2008-07-24", 0.1), *YEARLY]))
    assert not draft["events"] and "on the day of the split" in left[0]


def test_the_program_of_the_draft(tmp_path, capsys):
    assert dr.main(folder=tmp_path) == 2
    (tmp_path / "results.json").write_text(json.dumps(results()))
    assert dr.main(folder=tmp_path) == 2 and not (tmp_path / "resolutions-draft.json").exists()
    (tmp_path / "issuer-payments.json").write_text(json.dumps(record()))
    (tmp_path / "resolutions.json").write_text("{}")
    assert dr.main(folder=tmp_path) == 0 == dr.main(folder=tmp_path)
    screen = capsys.readouterr().out
    assert "stay without a record: " in screen and "GLD 2008" in screen and "VNQ 2020" in screen
    path = tmp_path / "resolutions-draft.json"
    assert fa.read_resolutions(json.loads(path.read_text())) and (tmp_path / "resolutions.json").read_text() == "{}"
    path.write_text("{}")
    assert dr.main(folder=tmp_path) == 2 and path.read_text() == "{}" and "changes made by hand" in capsys.readouterr().out
    (tmp_path / "results.json").write_text("{")
    assert dr.main(folder=tmp_path) == 1


def test_the_draft_of_the_committed_result_leaves_six_cases():
    """The pending cases of the second audit are 28. With the four files complete, six wait for another record."""
    committed = json.loads((dr.FOLDER / "results.json").read_text(encoding="utf-8"))
    cases = dr.pending(committed)
    if len(cases) != 28:
        pytest.skip("another audit was committed")
    ends = {f: [d for c in cases if c["fund"] == f and (g := dr.GAP.fullmatch(c["why"])) for d in (g.group(1), c["date"])] for f in ("EFA", "EEM", "IEF")}
    tables = {f: [pay("2003-12-22", 0.1), pay("2025-06-20", 0.1), *(pay(d, 0.1) for d in sorted(set(x)) if d != "2006-01-03")]
              for f, x in ends.items()}
    draft, left = dr.make_draft(committed, record(**tables))
    assert sum(map(len, draft.values())) == 22 and sorted(x.split(",")[0] for x in left) == [
        "DBC 2018-12-24", "DBC 2022-12-19", "GLD 2008", "GLD 2020", "VNQ 2008", "VNQ 2020"]
