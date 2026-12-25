"""The files of the third witness of Phase 8 M1 (addenda 5, H1, and 6, J1, J2 and J7) with invented prices: how they are received, and that the
audit uses only the committed ones. No test uses the network.
"""
import json
import os
import re

import pandas as pd
import pytest

import test_phase8_m1_download as td
from fund_fakes import SESSIONS, ts
from src import fund_audit as fa
from src.data import witness as wt
from test_phase8_m1_download import BASE, audit, commit_report, files_of, git, got, no_network, ready, run_json  # noqa: F401

import import_phase8_m1_witness as im  # noqa: E402  (its folder is added by the module above)

dl, ra = td.dl, td.ra


def csv(fund, first="2006-01-01", last="2017-03-31", edit=None):
    """An answer of the site: newest first, dates as 11/28/08, and spaces in the names."""
    t = BASE[fund]["tiingo"].loc[ts(first):ts(last)]
    t = t if edit is None else edit(t.copy())
    rows = [f"{d:%m/%d/%y}, {o:.2f}, {h:.2f}, {lo:.2f}, {c:.2f}, {int(v)}" for d, o, h, lo, c, v in
            zip(t.index[::-1], *(t[k][::-1] for k in ("open", "high", "low", "close", "volume")))]
    return "\n".join(["Date, Open, High, Low, Close, Volume", *rows]).encode() + b"\n"


# --- one file -----------------------------------------------------------------------------------------

def test_a_file_is_read_as_the_site_sends_it():
    t = wt.read_witness(csv("EFA"))
    assert list(t.columns) == ["open", "close"] and t.index.equals(SESSIONS[SESSIONS <= fa.WITNESS_END].rename("date"))
    assert (t["close"].to_numpy() == BASE["EFA"]["tiingo"]["close"].loc[:fa.WITNESS_END].to_numpy()).all()
    assert wt.coverage(t, "EFA") == (len(t), len(t))


@pytest.mark.parametrize("text, date", [("11/28/08", "2008-11-28"), ("1/3/2006", "2006-01-03"), ("03/31/17", "2017-03-31"),
                                        ("12/31/99", "2099-12-31"), ("28/11/08", None), ("2008-11-28", None), ("", None),
                                        ("02/30/08", None), ("11/28/108", None)])
def test_dates_and_their_century(text, date):
    if date is None:
        with pytest.raises(wt.WitnessError):
            wt.read_date(text)
    else:
        assert wt.read_date(text) == ts(date)


HEAD = b"Date, Open, High, Low, Close, Volume\n"
ROW = b"11/28/08, 20.11, 20.22, 19.93, 20.04, 1000\n"


@pytest.mark.parametrize("blob, why", [
    (HEAD + ROW + b"12/30/05, 20.11, 1, 1, 20.04, 1\n", "outside"), (HEAD + ROW + b"04/03/17, 20.11, 1, 1, 20.04, 1\n", "outside"),
    (HEAD + ROW + b"11/28/99, 20.11, 1, 1, 20.04, 1\n", "outside"), (HEAD + ROW + ROW, "repeated"), (HEAD, "no rows"),
    (b"<html><body>20.11 sign in</body></html>", "columns"), (b"", "table"), (b"\xff\xfe\x00", "table"),
    (HEAD.replace(b"Close", b"Last") + ROW, "columns"), (HEAD + ROW.replace(b"20.04", b"20.04x"), "not a number"),
    (HEAD + ROW + b"11/26/08, 20.11, 20.22, 19.93, 20.0", "exactly 6 fields"), (HEAD + ROW + b"11/26/08, 20.1", "exactly 6 fields"),
    (HEAD + ROW + b"11/26/08, 20.11, 20.22, 19.93, 20.04, 1, 5\n", "exactly 6 fields")])
def test_h1_a_file_that_cannot_be_used_says_why_without_a_price(blob, why):
    with pytest.raises(wt.WitnessError, match=why) as error:
        wt.read_witness(blob)
    assert "20.0" not in str(error.value) and "20.1" not in str(error.value)


def test_h1_the_edges_of_the_window_are_inside():
    assert len(wt.read_witness(HEAD + ROW.replace(b"11/28/08", b"01/01/06") + ROW.replace(b"11/28/08", b"03/31/17"))) == 2


def test_an_empty_price_is_a_day_without_it():
    t = wt.read_witness(HEAD + ROW.replace(b"20.04", b""))
    assert t["close"].isna().all() and t["open"].iloc[0] == 20.11
    assert wt.coverage(t, "EFA", ts("2008-11-28"), ts("2008-11-28")) == (0, 1)


def test_j7_empty_prices_do_not_count_when_two_funds_are_compared():
    a, b, other = (wt.read_witness(csv(f)) for f in ("SPY", "SPY", "EFA"))
    b.iloc[5, 1] = float("nan")
    a.iloc[9, 1] = float("nan")
    assert wt.same_prices(a, b) and not wt.same_prices(a, other)
    b["close"] = float("nan")
    assert not wt.same_prices(a, b)


def test_two_files_of_a_fund_may_overlap_only_with_the_same_prices():
    a, b = wt.read_witness(csv("EFA", last="2010-03-01")), wt.read_witness(csv("EFA", first="2010-02-01"))
    pd.testing.assert_frame_equal(wt.join([a, b]), wt.read_witness(csv("EFA")), check_freq=False)
    for value in (b.iloc[0, 1] + 0.01, float("nan")):
        other = b.copy()
        other.iloc[0, 1] = value
        with pytest.raises(wt.WitnessError, match="different prices"):
            wt.join([a, other])


@pytest.mark.parametrize("found, ok", [(95, True), (94, False)])
def test_h1_at_least_95_percent_of_the_sessions(found, ok):
    assert wt.enough(found, 100) is ok


# --- the program that receives them -------------------------------------------------------------------

class Person:
    """The owner: each time the program asks, does the next thing for the address on the screen."""

    def __init__(self, place, capsys, does=None):
        self.downloads, self.capsys, self.does, self.shown = place / "downloads", capsys, does or {}, ""
        self.downloads.mkdir(exist_ok=True)
        self.asked, self.turn, self.at_close, self.reasons = [], 0, [], []

    def __call__(self, question):
        self.shown += self.capsys.readouterr().out
        self.turn += 1
        if self.turn > 80:
            pytest.fail("the program asks for ever")
        fund, first, last = re.findall(r"etf/(\w+)/historical-prices/download\?num_rows=5000&range_days=5000"
                                       r"&startDate=([\d/]+)&endDate=([\d/]+)", self.shown)[-1]
        dates = [f"{pd.Timestamp(x):%Y-%m-%d}" for x in (first, last)]
        self.asked.append((fund, *dates, question.strip()))
        if "Write 'close'" in question:
            self.asked.pop()                                    # it asks for no file
            return self.at_close.pop(0) if self.at_close else "close"
        if question.strip().startswith("Discard "):
            self.asked.pop()
            return self.reasons.pop(0) if self.reasons else "2"
        action = self.does.get(self.turn, self.save)
        return action(self, fund, *dates) or ""

    def save(self, _, fund, first, last, **more):
        if "ask in parts" not in self.asked[-1][3]:
            self.put(csv(fund, first, last, **more))

    def put(self, blob):
        """As a browser does: a new name each time."""
        n = len(list(self.downloads.iterdir()))
        name = "HistoricalPrices.csv" if n == 0 else f"HistoricalPrices ({n}).csv"
        (self.downloads / name).write_bytes(blob)


def receive(place, person):
    code = im.main(data=place / "data", downloads=person.downloads, out=place / "audit", ask=person, sleep=lambda s: None)
    person.shown += person.capsys.readouterr().out
    return code


def record(place):
    return json.loads((place / "audit" / im.RECORD).read_text())


def test_h1_the_seven_files_are_received_and_no_price_is_shown(tmp_path, capsys):
    person = Person(tmp_path, capsys)
    old = person.downloads / "HistoricalPrices-old.csv"
    old.write_bytes(b"of another day")
    (person.downloads / "other.csv").write_bytes(b"mine")
    assert receive(tmp_path, person) == 0
    assert [a[:3] for a in person.asked] == [(f, "2006-01-01", "2017-03-31") for f in fa.FUNDS]
    folder = tmp_path / "data" / im.FOLDER
    facts = record(tmp_path)
    assert set(files_of(folder)) == {f"{f}_1.csv" for f in fa.FUNDS} | {"manifest.json"}
    for f in fa.FUNDS:
        blob = (folder / f"{f}_1.csv").read_bytes()
        assert blob == csv(f)
        x = facts["files"][f"{f}_1.csv"]
        assert (x["fund"], x["sha256"], x["rows"], x["last"]) == (f, im.sha256(blob), len(wt.read_witness(blob)), "2017-03-31")
        assert x["received_utc"].endswith("Z")
    assert facts["files"]["DBC_1.csv"]["first"] == "2006-02-06" and facts["refused"] == []
    # only its own copies are deleted, and nothing is left behind
    assert {p.name for p in person.downloads.iterdir()} == {"HistoricalPrices-old.csv", "other.csv"}
    assert not (tmp_path / "data" / im.INCOMING).exists()
    seen = person.shown + (tmp_path / "audit" / im.RECORD).read_text() + (folder / "manifest.json").read_text()
    assert not re.search(r"\d\.\d\d\b", seen) and str(tmp_path) not in (tmp_path / "audit" / im.RECORD).read_text()
    # a complete set is never replaced
    before = files_of(folder)
    assert receive(tmp_path, person) == 2 and "not replaced" in person.shown and files_of(folder) == before


def test_none_or_two_files_and_it_asks_again(tmp_path, capsys):
    def two(p, fund, first, last):
        p.put(csv("EEM"))
        p.put(csv(fund))

    def leave_one(p, *a):
        (p.downloads / "HistoricalPrices.csv").unlink()
    person = Person(tmp_path, capsys, {1: lambda *a: None, 2: two, 3: leave_one})
    assert receive(tmp_path, person) == 0
    assert "There is no new file yet" in person.shown and "There are 2 new files" in person.shown
    assert (tmp_path / "data" / im.FOLDER / "SPY_1.csv").read_bytes() == csv("SPY")


def test_a_file_that_was_there_before_the_address_is_not_taken_unless_it_changes(tmp_path, capsys):
    def again(p, fund, *a):
        path = p.downloads / "HistoricalPrices.csv"
        path.write_bytes(csv(fund))                             # some browsers write over the same name
        os.utime(path, ns=(1, 1))
    person = Person(tmp_path, capsys, {1: lambda *a: None, 2: again})
    (person.downloads / "HistoricalPrices.csv").write_bytes(csv("SPY"))
    assert receive(tmp_path, person) == 0 and "There is no new file yet" in person.shown


@pytest.mark.parametrize("bad, why", [
    (lambda fund: csv(fund, last="2017-04-03"), "outside"), (lambda fund: csv("SPY"), "it has the prices of SPY"),
    (lambda fund: csv(fund).replace(b"Close", b"Last"), "columns")])
def test_h1_a_wrong_file_is_refused_written_down_and_asked_for_again(tmp_path, capsys, bad, why):
    person = Person(tmp_path, capsys, {2: lambda p, fund, *a: p.put(bad(fund))})
    assert receive(tmp_path, person) == 0
    (case,) = record(tmp_path)["refused"]
    assert case["fund"] == "EFA" and why in case["why"] and case["sha256"] == im.sha256(bad("EFA"))
    assert f"NOT SAVED: HistoricalPrices (1).csv: " in person.shown and [a[0] for a in person.asked].count("EFA") == 2
    assert [p.name for p in person.downloads.iterdir()] == ["HistoricalPrices (1).csv"]      # it is not one of its copies


def cut(rows):
    """The site sends only the newest ``rows`` of what was asked."""
    return lambda p, fund, first, last: Person.save(p, p, fund, first, last, edit=lambda t: t.iloc[-rows:])


def test_h1_an_answer_that_was_cut_is_asked_for_in_parts(tmp_path, capsys):
    person = Person(tmp_path, capsys, {1: cut(1000)})
    assert receive(tmp_path, person) == 0
    parts = [a[1:3] for a in person.asked if a[0] == "SPY"][2:]
    assert parts[0][0] == "2006-01-01" and parts[-1][1] == "2017-03-31" and len(parts) == 4
    for (_, a), (b, _) in zip(parts, parts[1:]):
        assert ts(b) - ts(a) == pd.Timedelta(days=1)            # no day is left out and none is asked for twice
    folder = tmp_path / "data" / im.FOLDER
    pieces = [wt.read_witness((folder / f"SPY_{n}.csv").read_bytes()) for n in range(1, 5)]
    assert all(len(p) < 1000 for p in pieces)
    pd.testing.assert_frame_equal(wt.join(pieces), wt.read_witness(csv("SPY")), check_freq=False)
    assert "it has 1000 of the" in record(tmp_path)["refused"][0]["why"]


def test_h1_a_short_file_of_a_wrong_address_is_asked_for_again(tmp_path, capsys):
    person = Person(tmp_path, capsys, {1: cut(84), 2: lambda *a: "again"})
    assert receive(tmp_path, person) == 0
    assert (tmp_path / "data" / im.FOLDER / "SPY_1.csv").read_bytes() == csv("SPY")


def test_h1_a_part_that_contradicts_another_is_refused(tmp_path, capsys):
    def clash(p, fund, first, last):                            # the second part, with one day of the first at another price
        p.put(csv(fund, "2006-01-01", last, edit=lambda t: t.assign(close=t["close"] + 0.01)))
    person = Person(tmp_path, capsys, {1: cut(1500), 4: clash})
    assert receive(tmp_path, person) == 0
    assert "different prices" in record(tmp_path)["refused"][1]["why"]


def test_h1_if_even_a_short_part_is_cut_the_owner_decides(tmp_path, capsys):
    person = Person(tmp_path, capsys, {n: cut(5) for n in range(1, 80, 2)})
    assert receive(tmp_path, person) == 2 and "The owner decides" in person.shown
    assert not (tmp_path / "data" / im.FOLDER).exists() and not (tmp_path / "audit").exists()


@pytest.mark.parametrize("error", [KeyboardInterrupt, EOFError])
def test_an_interruption_keeps_what_was_received(tmp_path, capsys, error):
    def stop(*a):
        raise error
    person = Person(tmp_path, capsys, {3: stop})
    assert receive(tmp_path, person) == 1 and "Interrupted" in person.shown
    assert not (tmp_path / "data" / im.FOLDER).exists() and len(list(person.downloads.iterdir())) == 2
    person.does, person.asked = {}, []
    assert receive(tmp_path, person) == 0
    assert [a[0] for a in person.asked] == list(fa.FUNDS[2:]) and "SPY: already received" in person.shown
    assert not list(person.downloads.iterdir())                 # the copies of the first time are deleted too


def test_a_file_that_changed_during_the_interruption_is_refused(tmp_path, capsys):
    def stop(*a):
        raise KeyboardInterrupt
    person = Person(tmp_path, capsys, {3: stop})
    receive(tmp_path, person)
    path = tmp_path / "data" / im.INCOMING / "SPY_1.csv"
    path.write_bytes(path.read_bytes() + b"\n")
    person.does = {}
    assert receive(tmp_path, person) == 2 and "SPY_1.csv" in person.shown


def test_an_interruption_at_the_very_end_can_be_finished(tmp_path, capsys, monkeypatch):
    person = Person(tmp_path, capsys)
    with monkeypatch.context() as m:
        m.setattr(im, "finish", lambda *a: (_ for _ in ()).throw(KeyboardInterrupt))
        assert receive(tmp_path, person) == 1
    assert (tmp_path / "data" / im.FOLDER).exists() and not (tmp_path / "audit").exists()
    person.asked = []
    assert receive(tmp_path, person) == 0 and not person.asked and len(record(tmp_path)["files"]) == 7
    assert not list(person.downloads.iterdir())


def test_a_copy_that_changed_in_downloads_is_not_deleted(tmp_path, capsys):
    def swap(p, fund, first, last):                             # the same name, size and time, and another content
        path = p.downloads / "HistoricalPrices.csv"
        when = path.stat().st_mtime_ns
        path.write_bytes(path.read_bytes()[:-2] + b"?\n")
        os.utime(path, ns=(when, when))
        p.save(p, fund, first, last)
    person = Person(tmp_path, capsys, {3: swap})
    assert receive(tmp_path, person) == 0
    assert [p.read_bytes() for p in person.downloads.iterdir()] == [csv("SPY")[:-2] + b"?\n"]


def test_an_unexpected_error_shows_no_price(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(im.wt, "coverage", lambda *a: (_ for _ in ()).throw(RuntimeError("the close is 123.45")))
    person = Person(tmp_path, capsys)
    assert receive(tmp_path, person) == 1 and "STOPPED: RuntimeError" in person.shown and "123.45" not in person.shown


def test_it_refuses_code_that_is_not_committed(tmp_path, capsys, monkeypatch):
    def dirty(*a):
        raise dl.Refused("src/ or scripts/ have changes that are not committed")
    monkeypatch.setattr(dl, "code_commit", dirty)
    assert receive(tmp_path, Person(tmp_path, capsys)) == 2 and not (tmp_path / "data").exists()


# --- the audit uses only what was committed -----------------------------------------------------------

@pytest.fixture(scope="module")
def with_files(ready, tmp_path_factory):  # noqa: F811
    """The invented download with the witness received and not committed."""
    place = tmp_path_factory.mktemp("witness") / "place"
    td.shutil.copytree(ready, place)
    folder = place / "data" / im.FOLDER
    folder.mkdir()
    files = {}
    for f in fa.FUNDS:
        blob = csv(f)
        (folder / f"{f}_1.csv").write_bytes(blob)
        files[f"{f}_1.csv"] = {"fund": f, "sha256": im.sha256(blob)}
    (folder / "manifest.json").write_bytes(b"{}")
    (place / "audit" / im.RECORD).write_text(json.dumps({"files": files, "manifest_sha256": im.sha256(b"{}")}))
    return place


@pytest.fixture
def seen(with_files, tmp_path):
    return td.Path(td.shutil.copytree(with_files, tmp_path / "seen"))


def commit_record(place):
    git(place, "add", f"audit/{im.RECORD}")
    git(place, "commit", "-q", "-m", "witness")


def test_h1_without_the_commit_the_audit_is_the_one_of_before(got, seen, capsys):  # noqa: F811
    assert audit(got) == 0 and "NOTE" not in capsys.readouterr().out
    assert audit(seen) == 0 and "NOTE: witness.json is not committed" in capsys.readouterr().out
    for name in ("report.md", "results.json"):
        assert (got / "audit" / name).read_bytes() == (seen / "audit" / name).read_bytes()
    assert set(run_json(got)) == set(run_json(seen)) and "witness" not in run_json(seen)


def test_h1_with_the_commit_it_is_used_and_the_prices_can_be_saved(seen, capsys):
    commit_record(seen)
    assert audit(seen) == 0
    run, text = run_json(seen), (seen / "audit" / "report.md").read_text()
    assert run["passes"] and run["witness"]["files"] == record(seen)["files"] and "## The third witness" in text
    assert text.count("- Valid for the closes") == 7 and text.count("- Valid for the opens") == 7
    commit_report(seen)
    assert audit(seen, save=True) == 0
    # if the record is no longer there, the committed report is of another audit
    git(seen, "rm", "-q", "--cached", f"audit/{im.RECORD}")
    git(seen, "commit", "-q", "-m", "without it")
    capsys.readouterr()
    assert audit(seen, save=True) == 2 and "audit again" in capsys.readouterr().out


@pytest.mark.parametrize("change", ["file", "manifest", "one more", "one less", "no folder"])
def test_h1_the_sha256_are_checked_before_a_file_is_opened(seen, capsys, monkeypatch, change):
    commit_record(seen)
    folder = seen / "data" / im.FOLDER
    if change in ("file", "manifest"):
        path = folder / ("EFA_1.csv" if change == "file" else "manifest.json")
        path.write_bytes(path.read_bytes() + b"\n")
    elif change == "one more":
        (folder / "EFA_2.csv").write_bytes(b"x")
    elif change == "one less":
        (folder / "EFA_1.csv").unlink()
    else:
        td.shutil.rmtree(folder)
    monkeypatch.setattr(ra.wt, "read_witness", lambda *a: pytest.fail("a file of the witness was opened"))
    assert audit(seen) == 2 and im.RECORD in capsys.readouterr().out
    assert not (seen / "audit" / "report.md").exists()


def test_h1_a_committed_late_row_or_a_missing_fund_stops_the_audit(seen, capsys):
    path = seen / "audit" / im.RECORD
    late, facts = csv("EFA", last="2017-04-03"), record(seen)
    (seen / "data" / im.FOLDER / "EFA_1.csv").write_bytes(late)
    facts["files"]["EFA_1.csv"]["sha256"] = im.sha256(late)
    path.write_text(json.dumps(facts))
    commit_record(seen)
    assert audit(seen) == 2 and "outside" in capsys.readouterr().out
    del facts["files"]["EFA_1.csv"]
    (seen / "data" / im.FOLDER / "EFA_1.csv").unlink()
    path.write_text(json.dumps(facts))
    commit_record(seen)
    assert audit(seen) == 2 and "seven funds" in capsys.readouterr().out


def test_j2_2_and_j3_reach_the_report_of_the_program(seen, capsys):
    folder, path = seen / "data" / im.FOLDER, seen / "audit" / im.RECORD
    facts = record(seen)
    for name, fund in (("SPY_1.csv", "EFA"), ("EFA_1.csv", "SPY")):     # swapped, and closed like that
        (folder / name).write_bytes(csv(fund))
        facts["files"][name]["sha256"] = im.sha256(csv(fund))
    path.write_text(json.dumps(facts))
    commit_record(seen)
    assert audit(seen) == 0
    text = (seen / "audit" / "report.md").read_text()
    assert "- SPY_1.csv: it is of EFA" in text and "- EFA_1.csv: it is of SPY" in text and "(J2): SPY_1.csv, EFA_1.csv. At" in text
    shown = capsys.readouterr().out + text + (seen / "audit" / "results.json").read_text() + (seen / "audit" / "run.json").read_text()
    prices = {f"{x:.2f}" for f in fa.FUNDS for x in BASE[f]["tiingo"][["open", "close"]].to_numpy().ravel()}
    percents = {f"{x['agrees_pct']:.2f}" for r in json.loads((seen / "audit" / "results.json").read_text())["funds"].values()
                for file in r["witness"]["files"].values() for x in (file, *file["other_funds"].values())}
    assert not (set(re.findall(r"\d+\.\d+", shown)) - percents - {"100.00"}) & prices
    day = [{"fund": "GLD", "date": "2010-03-02", "field": "close", "use": "tiingo", "decided_on": "2026-12-24", "by": "owner",
            "reason": "x", "source": "x"}]
    assert audit(seen, days=day) == 2 and "no price is chosen by hand" in capsys.readouterr().out


# --- J1 and J2.1: before the set is closed ------------------------------------------------------------

def without(days, column=None):
    def edit(t):
        if column is None:
            return t.drop(days)
        t.loc[days, column] = 0.0                               # not a price: it counts as missing
        return t
    return edit


def test_j1_what_is_missing_is_shown_before_closing(tmp_path, capsys):
    window = SESSIONS[SESSIONS <= fa.WITNESS_END]
    lacks = lambda p, *a: Person.save(p, p, *a, edit=without(window[[10, 11, 12, 500]]))               # noqa: E731
    few = lambda p, *a: Person.save(p, p, *a, edit=without(window[:142], "open"))                      # noqa: E731
    enough = lambda p, *a: Person.save(p, p, *a, edit=without(window[:141], "open"))                   # noqa: E731
    person = Person(tmp_path, capsys, {1: lacks, 2: few, 3: enough})
    person.at_close = ["", "yes", "closed", "close"]            # only the exact word closes it
    assert receive(tmp_path, person) == 0 and person.shown.count("That was not understood") == 3
    table = person.shown.split("What each one has")[1]
    spy, efa, eem, vnq = (table.split(f"\n{f}: ")[1].split("\n\n")[0] for f in ("SPY", "EFA", "EEM", "VNQ"))
    assert "2827 rows in SPY_1.csv" in spy and "closes: 2827 of 2831 sessions. Missing: 4" in spy
    assert f"    {fa.iso(window[10])} to {fa.iso(window[12])}\n    {fa.iso(window[500])}\n" in spy and "WARNING" not in spy
    assert "opens:  2689 of 2831 sessions. Missing: 142" in efa and "WARNING: fewer than 95% of the opens" in efa
    assert "opens:  2690 of 2831" in eem and "WARNING" not in eem and vnq.count("Missing: 0") == 2
    assert not re.search(r"\d\.\d\d\b", person.shown)


def test_j2_1_two_swapped_funds_are_corrected_before_closing(tmp_path, capsys):
    swap = {1: lambda p, *a: p.put(csv("EFA")), 2: lambda p, *a: p.put(csv("SPY"))}
    person = Person(tmp_path, capsys, swap)
    person.at_close = ["spy"]
    person.does[10] = lambda *a: "EFA"                          # turn 8 is the closing, 9 the reason, 10 asks for SPY
    assert receive(tmp_path, person) == 0
    folder = tmp_path / "data" / im.FOLDER
    assert (folder / "SPY_2.csv").read_bytes() == csv("SPY") and (folder / "EFA_2.csv").read_bytes() == csv("EFA")
    assert len(files_of(folder)) == 8
    gone = record(tmp_path)["discarded"]
    assert [(g["file"], g["fund"], g["why"], g["sha256"]) for g in gone] == [
        ("SPY_1.csv", "SPY", "of another fund", im.sha256(csv("EFA"))), ("EFA_1.csv", "EFA", "of another fund", im.sha256(csv("SPY")))]
    assert all(g["discarded_utc"].endswith("Z") for g in gone)
    seen_text = person.shown + (tmp_path / "audit" / im.RECORD).read_text() + (folder / "manifest.json").read_text()
    assert not re.search(r"\d\.\d\d\b", seen_text)
    assert len(list(person.downloads.iterdir())) == 2           # what was discarded is not deleted from Downloads


def test_j2_1_a_wrong_first_file_does_not_block_the_right_one(tmp_path, capsys):
    """M-1: EFA is given as SPY. The right file of EFA is refused until the owner discards that one."""
    person = Person(tmp_path, capsys, {1: lambda p, *a: p.put(csv("EFA")), 3: lambda *a: "SPY"})
    assert receive(tmp_path, person) == 0
    assert "write SPY to discard it" in person.shown and "it has the prices of SPY" in record(tmp_path)["refused"][0]["why"]
    assert [g["file"] for g in record(tmp_path)["discarded"]] == ["SPY_1.csv"]
    assert {x["sha256"] for x in record(tmp_path)["files"].values()} == {im.sha256(csv(f)) for f in fa.FUNDS}


def test_j2_1_only_one_part_is_discarded_and_only_its_dates_are_asked_again(tmp_path, capsys):
    person = Person(tmp_path, capsys, {1: cut(1000)})
    person.at_close, person.reasons = ["SPY_2"], ["1"]
    assert receive(tmp_path, person) == 0
    facts = record(tmp_path)
    (gone,) = facts["discarded"]
    assert (gone["file"], gone["why"]) == ("SPY_2.csv", "incomplete")
    assert person.asked[-1][:3] == ("SPY", *gone["asked"]) and facts["files"]["SPY_5.csv"]["asked"] == gone["asked"]
    assert [n for n in facts["files"] if n.startswith("SPY")] == ["SPY_1.csv", "SPY_3.csv", "SPY_4.csv", "SPY_5.csv"]
    assert set(files_of(tmp_path / "data" / im.FOLDER)) == {*facts["files"], "manifest.json"}


def test_j2_1_a_part_of_the_fund_that_is_being_asked_for_can_be_discarded(tmp_path, capsys):
    person = Person(tmp_path, capsys, {1: cut(1500), 4: lambda *a: "spy"})
    assert receive(tmp_path, person) == 0
    spy = [tuple(x["asked"]) for n, x in record(tmp_path)["files"].items() if n.startswith("SPY")]
    assert sorted(spy)[0][0] == "2006-01-01" and sorted(spy)[-1][1] == "2017-03-31" and len(set(spy)) == len(spy) == 3


@pytest.mark.parametrize("answer, says", [("SPYY", "not understood"), ("DBC", "nothing to discard"), ("SPY_9", "nothing to discard")])
def test_j2_1_another_answer_discards_nothing(tmp_path, capsys, answer, says):
    person = Person(tmp_path, capsys, {2: lambda *a: answer})
    assert receive(tmp_path, person) == 0 and says in person.shown and record(tmp_path)["discarded"] == []


def test_j2_1_without_a_reason_nothing_is_discarded(tmp_path, capsys):
    person = Person(tmp_path, capsys)
    person.at_close, person.reasons = ["SPY", "close"], [""]
    assert receive(tmp_path, person) == 0 and "Nothing was discarded" in person.shown and record(tmp_path)["discarded"] == []


@pytest.mark.parametrize("where", ["after", "before the file goes"])
def test_j2_1_a_discard_survives_an_interruption(tmp_path, capsys, monkeypatch, where):
    def stop(*a):
        raise KeyboardInterrupt
    person = Person(tmp_path, capsys, {10: stop})
    person.at_close = ["GLD"]
    with monkeypatch.context() as m:
        if where != "after":
            m.setattr(im.Path, "unlink", stop)
        assert receive(tmp_path, person) == 1
    folder = tmp_path / "data" / im.INCOMING
    assert (folder / "GLD_1.csv").exists() is (where != "after")
    person.does, person.asked = {}, []
    assert receive(tmp_path, person) == 0 and [a[0] for a in person.asked] == ["GLD"]
    assert [g["file"] for g in record(tmp_path)["discarded"]] == ["GLD_1.csv"] and "GLD_2.csv" in record(tmp_path)["files"]
    assert set(files_of(tmp_path / "data" / im.FOLDER)) == {*record(tmp_path)["files"], "manifest.json"}


def test_an_interruption_at_the_closing_question_closes_nothing(tmp_path, capsys):
    person = Person(tmp_path, capsys)
    ask = lambda q: (_ for _ in ()).throw(KeyboardInterrupt) if "Write 'close'" in q else person(q)    # noqa: E731
    assert im.main(data=tmp_path / "data", downloads=person.downloads, out=tmp_path / "audit", ask=ask) == 1
    assert not (tmp_path / "data" / im.FOLDER).exists() and not (tmp_path / "audit").exists()
    (tmp_path / "data" / im.INCOMING / "manifest.json.tmp").write_text("{")     # half a side file does not block it
    person.asked = []
    assert receive(tmp_path, person) == 0 and not person.asked and len(record(tmp_path)["files"]) == 7


def test_a_file_that_nobody_received_stops_the_closing(tmp_path, capsys):
    person = Person(tmp_path, capsys, {7: lambda p, *a: ((tmp_path / "data" / im.INCOMING / "more.csv").write_bytes(b"x"), p.save(p, *a))[1]})
    assert receive(tmp_path, person) == 2 and "does not have exactly" in person.shown
    assert not (tmp_path / "data" / im.FOLDER).exists()
