"""The download of Phase 8 M1 with invented answers: dates, key, late prices, all or nothing, incomplete answers
and the audited prices (rules A2 and A11, and B1 and B2 of the addendum 1).

No test uses the network: ``NoNetwork`` fails the test if anything tries.
"""
import json
import logging
import socket
import subprocess
import sys
import traceback
from pathlib import Path

import pandas as pd
import pytest
import requests

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import download_phase8_m1 as dl  # noqa: E402
import run_phase8_m1_audit as ra  # noqa: E402
from fund_fakes import LATE_PRICE, NAMES, SESSIONS, NoNetwork, issuer_entry, make_fund, make_rate, ts  # noqa: E402
from src import fund_audit as fa  # noqa: E402
from src.data import funds as fd  # noqa: E402

BASE = {f: make_fund(f) for f in fa.FUNDS}
REAL_CODE_COMMIT = dl.code_commit                       # the fixture replaces it: the tree is dirty while working
KEY = "inventedkey0123456789abcdef"
LATE = "987654"                                         # what must never appear anywhere


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    guard = NoNetwork(monkeypatch)
    monkeypatch.setattr(dl, "code_commit", lambda *a: "0" * 40)
    yield guard
    assert not guard.tries, "something tried to use the network"


def seconds(day, hour="09:30"):
    return int(pd.Timestamp(f"{fa.iso(day)} {hour}", tz="America/New_York").timestamp())


def tiingo_rows(fund):
    b = BASE[fund]
    t = b["tiingo"]
    cols = zip(t.index, t["open"], t["high"], t["low"], t["close"], t["volume"], t["dividend"], t["split"], b["adjusted"])
    return [{"date": f"{fa.iso(d)}T00:00:00.000Z", "open": o, "high": h, "low": lo, "close": c, "volume": int(v),
             "divCash": x, "splitFactor": s, "adjClose": a, "adjOpen": a, "adjHigh": a, "adjLow": a, "adjVolume": int(v)}
            for d, o, h, lo, c, v, x, s, a in cols]


def yahoo_answer(fund):
    b = BASE[fund]
    y = b["yahoo"]
    div = {str(seconds(d)): {"amount": v, "date": seconds(d)} for d, (v, _) in b["yahoo_events"].items() if v}
    spl = {str(seconds(d)): {"date": seconds(d), "numerator": s, "denominator": 1.0, "splitRatio": f"{s}:1"}
           for d, (_, s) in b["yahoo_events"].items() if s != 1}
    meta = {"symbol": fund, "currency": "USD", "regularMarketPrice": LATE_PRICE, "previousClose": LATE_PRICE,
            "regularMarketTime": 1798000000, "fiftyTwoWeekHigh": LATE_PRICE, "longName": f"late {LATE_PRICE}"}
    return {"chart": {"error": None, "result": [{
        "meta": meta, "timestamp": [seconds(d) for d in y.index], "events": {"dividends": div, "splits": spl},
        "indicators": {"quote": [{c: y[c].tolist() for c in ("open", "high", "low", "close", "volume")}],
                       "adjclose": [{"adjclose": [LATE_PRICE] * len(y)}]}}]}}


def fred_text():
    return "observation_date,DGS3MO\n" + "".join(f"{fa.iso(d)},{'' if v != v else v}\n" for d, v in make_rate().items())


# The answers are built once; a test that changes one copies it first.
TIINGO = {f: tiingo_rows(f) for f in fa.FUNDS}
YAHOO = {f: json.dumps(yahoo_answer(f)) for f in fa.FUNDS}
FRED = fred_text()


class Answer:
    def __init__(self, body, status=200):
        self.body, self.status_code = body, status

    @property
    def text(self):
        return self.body if isinstance(self.body, str) else json.dumps(self.body)

    def json(self):
        return requests.models.complexjson.loads(self.body) if isinstance(self.body, str) else self.body


class FakeSession:
    """Answers like the three sources. ``change``: ``{(kind, fund): body or Answer or exception}``."""

    def __init__(self, change=None):
        self.change, self.calls = change or {}, []

    def get(self, url, *, params, headers, timeout, allow_redirects):
        self.calls.append((url, dict(params), dict(headers), allow_redirects))
        if "fred" in url:
            kind, fund, body = "fred", None, FRED
        elif "yahoo" in url:
            kind, fund = "yahoo", url.rsplit("/", 1)[1]
            body = YAHOO[fund]
        elif url.endswith("/prices"):
            kind, fund = "tiingo", url.split("/")[-2]
            body = TIINGO[fund]
        else:
            kind, fund = "card", url.rsplit("/", 1)[1]
            body = {"ticker": fund, "name": NAMES[fund], "endDate": "2026-12-23", "description": "-"}
        body = self.change.get((kind, fund), body)
        if isinstance(body, BaseException):
            raise body
        return body if isinstance(body, Answer) else Answer(body)


@pytest.fixture
def place(tmp_path):
    (tmp_path / ".env").write_text(f"OTHER=1\nTIINGO_API_KEY={KEY}\n", encoding="utf-8")
    return tmp_path


def download(place, session, args=("--launch",)):
    return dl.main(list(args), data=place / "data", env_file=place / ".env", audit_result=place / "none.json",
                   session=session, sleep=lambda s: None)


def everything_written(place):
    """Bytes of every file as text. A Parquet file is compressed, so its values are also compared with the late price."""
    out = []
    for p in (place / "data").rglob("*"):
        if p.is_file():
            out.append(p.read_bytes().decode("latin-1"))
            if p.suffix == ".parquet":
                values = pd.read_parquet(p).select_dtypes("number").to_numpy(dtype=float)
                out.append(LATE if (abs(values - LATE_PRICE) < 1).any() else "")
    return "\n".join(out)


def assert_nothing_saved(place):
    assert [p.name for p in (place / "data").iterdir()] == [dl.LOG]


def last_log(place):
    return dl.read_log(place / "data")[-1]


# --- the plan and the healthy download ----------------------------------------------------------------

def test_without_launch_it_only_shows_the_plan(place, capsys):
    session = FakeSession()
    (place / ".env").unlink()                                           # the key is not even read
    assert download(place, session, args=()) == 0
    text = capsys.readouterr().out
    assert not session.calls and not (place / "data").exists() and text.isascii()
    assert all(f in text for f in fa.FUNDS) and "2006-01-01" in text and "2025-11-30" in text and "phase8_m1" in text


def test_healthy_download_then_audit(place, capsys, caplog):
    caplog.set_level(logging.DEBUG)
    session = FakeSession()
    assert download(place, session) == 0
    folder = place / "data" / dl.FOLDER
    assert len(list(folder.glob("*.parquet"))) == 22 and not list((place / "data").glob("*.partial"))
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["window"] == ["2006-01-01", "2025-11-30"] and manifest["edges"]["tiingo_SPY"] == {
        "first_is_first_session": True, "last_is_last_session": True}
    assert not any("adj" in c.lower() for p in folder.glob("*.parquet") for c in pd.read_parquet(p).columns)
    pd.testing.assert_frame_equal(pd.read_parquet(folder / "tiingo_SPY.parquet"), BASE["SPY"]["tiingo"], check_freq=False,
                                  check_index_type=False)
    assert [e["outcome"] for e in dl.read_log(place / "data")] == ["started", "complete"]
    # every request has both dates, and only Tiingo gets the key
    assert len(session.calls) == 22
    for url, params, headers, redirects in session.calls:
        dates = [str(v) for v in params.values()]
        both = ["1136073600", "1764460800"] if "yahoo" in url else ["2006-01-01", "2025-11-30"]
        assert all(d in dates for d in both) and redirects is False
        assert ("Authorization" in headers) is url.startswith("https://api.tiingo.com/") and KEY not in url + str(params)
    # the audit reads those files; without the record of the issuer nothing passes, and with it everything does
    out = place / "audit"
    assert ra.main(data=place / "data", out=out) == 0
    assert json.loads((out / "results.json").read_text())["passes"] is False
    years = [issuer_entry(f, y, BASE[f]["events"]) for f in fa.FUNDS for y in fa.ISSUER_YEARS]
    (out / "resolutions.json").write_text(json.dumps({"issuer_years": years}), encoding="utf-8")
    assert ra.main(data=place / "data", out=out) == 0
    assert json.loads((out / "results.json").read_text())["passes"] is True
    # nothing secret or late anywhere: files, screen, log records, report
    printed = capsys.readouterr()
    written = everything_written(place) + "".join(p.read_text(encoding="utf-8") for p in out.iterdir())
    for text in (written, printed.out, printed.err, caplog.text):
        assert LATE not in text and KEY not in text
    assert printed.out.isascii()
    prices = {f"{x:.2f}" for f in fa.FUNDS for x in BASE[f]["tiingo"]["close"]}
    assert not prices & set(printed.out.split())


# --- one download -------------------------------------------------------------------------------------

def test_a_complete_download_is_never_repeated(place, capsys):
    assert download(place, FakeSession()) == 0
    before = everything_written(place)
    session = FakeSession()
    assert download(place, session) == 2 and not session.calls and everything_written(place) == before
    dl.shutil.rmtree(place / "data" / dl.FOLDER)                        # the log remembers it too
    assert download(place, session) == 2 and not session.calls


def test_no_download_after_the_audit_was_read(place):
    (place / "none.json").write_text("{}")
    session = FakeSession()
    assert download(place, session) == 2 and not session.calls


def test_a_technical_failure_is_logged_saves_nothing_and_can_be_repeated(place, capsys):
    broken = FakeSession({("tiingo", "DBC"): Answer({"detail": "secret body"}, 503)})
    assert download(place, broken) == 1
    assert_nothing_saved(place)
    entry = last_log(place)
    assert entry["outcome"] == dl.TECHNICAL and entry["detail"] == "Tiingo prices DBC: HTTP 503" and entry["utc"].endswith("Z")
    assert "secret body" not in capsys.readouterr().out
    assert download(place, FakeSession()) == 0


def test_a_failure_while_writing_saves_nothing(place, monkeypatch):
    monkeypatch.setattr(dl.os, "replace", lambda *a: (_ for _ in ()).throw(PermissionError("busy")))
    assert download(place, FakeSession()) == 1
    assert_nothing_saved(place)


# --- addendum, B1: incomplete answers -----------------------------------------------------------------

ENOUGH, FEW = 4759, 4758                                # 95 % of 5,009 sessions is 4,758.55


def short_yahoo(fund, n):
    a = json.loads(YAHOO[fund])
    r = a["chart"]["result"][0]
    r["timestamp"] = r["timestamp"][-n:]
    q = r["indicators"]["quote"][0]
    for c in q:
        q[c] = q[c][-n:]
    return json.dumps(a)


def no_dividends(source, fund):
    if source == "tiingo":
        return {("tiingo", fund): [r | {"divCash": 0.0} for r in TIINGO[fund]]}
    a = json.loads(YAHOO[fund])
    a["chart"]["result"][0]["events"].pop("dividends", None)
    return {("yahoo", fund): json.dumps(a)}


def short_fred(n):
    """``n`` sessions with a value. The other rows stay, without a value."""
    keep = {fa.iso(d) for d in SESSIONS[:n]}
    lines = FRED.splitlines()
    return "\n".join(lines[:1] + [x if x[:10] in keep else x[:11] for x in lines[1:]]) + "\n"


def no_rows_yahoo():
    return json.dumps({"chart": {"error": None, "result": [{"meta": {"symbol": "EFA", "currency": "USD",
                       "regularMarketPrice": LATE_PRICE}, "indicators": {"quote": [{}]}}]}})


def case(table, kind, found, expected=5009):
    return {"table": table, "case": kind, "found": found, "expected": expected}


CASES = {
    "tiingo": ({("tiingo", "EFA"): TIINGO["EFA"][-FEW:]}, case("tiingo_EFA", "few dates", FEW)),
    "yahoo": ({("yahoo", "EFA"): short_yahoo("EFA", FEW)}, case("yahoo_EFA", "few dates", FEW)),
    "fred": ({("fred", None): short_fred(FEW)}, case("fred_DGS3MO", "few values", FEW)),
    "cut history": ({("tiingo", "SPY"): TIINGO["SPY"][-1500:]}, case("tiingo_SPY", "few dates", 1500)),
    "tiingo without dividends": (no_dividends("tiingo", "VNQ"), case("tiingo_VNQ", "no dividend", 0, 1)),
    "yahoo without dividends": (no_dividends("yahoo", "DBC"), case("yahoo_DBC", "no dividend", 0, 1)),
    "tiingo without rows": ({("tiingo", "GLD"): []}, case("tiingo_GLD", "few dates", 0)),
    "yahoo without rows": ({("yahoo", "EFA"): no_rows_yahoo()}, case("yahoo_EFA", "few dates", 0)),
    "fred without rows": ({("fred", None): "observation_date,DGS3MO\n"}, case("fred_DGS3MO", "few values", 0)),
}


@pytest.mark.parametrize("name", CASES)
def test_b1_an_incomplete_answer_saves_nothing_and_the_second_time_stops(place, capsys, caplog, name):
    caplog.set_level(logging.DEBUG)
    change, expected = CASES[name]
    assert download(place, FakeSession(change)) == 1
    assert_nothing_saved(place)
    assert last_log(place)["outcome"] == dl.TECHNICAL and last_log(place)["incomplete"] == [expected]
    assert download(place, FakeSession(change)) == 1                    # it was allowed to try again, and it is the same
    assert_nothing_saved(place)
    assert last_log(place)["outcome"] == dl.REPEATED and expected["table"] in last_log(place)["detail"]
    session = FakeSession()
    assert download(place, session) == 2 and not session.calls
    printed = capsys.readouterr()
    assert expected["table"] in printed.out and "the owner decides" in printed.out
    for text in (printed.out, printed.err, caplog.text, everything_written(place)):
        assert LATE not in text and KEY not in text


@pytest.mark.parametrize("change", [{("tiingo", "EFA"): TIINGO["EFA"][-ENOUGH:]},
                                    {("yahoo", "EFA"): short_yahoo("EFA", ENOUGH)}, {("fred", None): short_fred(ENOUGH)}],
                         ids=["tiingo", "yahoo", "fred"])
def test_b1_just_enough_sessions_are_saved(place, change):
    """B3, 2: what is missing is reported by the download and judged by the audit."""
    assert download(place, FakeSession(change)) == 0
    assert last_log(place)["incomplete"] == [] and (place / "data" / dl.FOLDER).exists()


def test_b1_different_cases_are_still_technical_failures(place):
    for name in ("tiingo", "yahoo", "fred", "cut history"):
        assert download(place, FakeSession(CASES[name][0])) == 1 and last_log(place)["outcome"] == dl.TECHNICAL
    both = CASES["tiingo without dividends"][0] | CASES["tiingo without rows"][0]
    assert download(place, FakeSession(both)) == 1 and len(last_log(place)["incomplete"]) == 2
    assert last_log(place)["outcome"] == dl.TECHNICAL
    assert download(place, FakeSession(CASES["tiingo"][0])) == 1        # the same as the first, not in a row
    assert last_log(place)["outcome"] == dl.REPEATED


def test_b1_a_case_is_remembered_even_if_the_attempt_ends_in_another_error(place):
    change = CASES["yahoo"][0] | {("tiingo", "DBC"): Answer({}, 503)}
    assert download(place, FakeSession(change)) == 1
    assert last_log(place)["detail"].endswith("HTTP 503") and last_log(place)["incomplete"] == [CASES["yahoo"][1]]
    assert download(place, FakeSession(change)) == 1 and last_log(place)["outcome"] == dl.REPEATED


# --- addendum, B2: the audited prices -----------------------------------------------------------------

def audit(place, **changed):
    """Run the audit with the record of the issuer; ``changed`` adds or replaces lists of resolutions."""
    out = place / "audit"
    out.mkdir(exist_ok=True)
    years = [issuer_entry(f, y, BASE[f]["events"]) for f in fa.FUNDS for y in fa.ISSUER_YEARS]
    (out / "resolutions.json").write_text(json.dumps({"issuer_years": years} | changed), encoding="utf-8")
    return ra.main(data=place / "data", out=out)


def files_of(folder):
    return {p.name: p.read_bytes() for p in folder.iterdir()} if folder.exists() else None


def test_b2_audited_prices_are_saved_complete_and_only_once(place, capsys):
    folder = place / "data" / ra.AUDITED
    assert download(place, FakeSession()) == 0
    assert audit(place, issuer_years=[]) == 0 and not folder.exists()                       # M1 does not pass
    assert json.loads((place / "audit" / "run.json").read_text())["audited_files"] == {}
    assert audit(place) == 0
    saved = files_of(folder)
    assert set(saved) == {f"{p}{f}.parquet" for f in fa.FUNDS for p in ("", "events_")}
    sums = {n: ra.hashlib.sha256(b).hexdigest() for n, b in saved.items()}
    assert json.loads((place / "audit" / "run.json").read_text())["audited_files"] == sums
    table = pd.read_parquet(folder / "SPY.parquet")
    assert list(table.columns) == ["open", "close", "open_source", "close_source", "factor"] and table.notna().all().all()
    assert (table["close"].to_numpy() == BASE["SPY"]["tiingo"]["close"].to_numpy()).all()
    assert not list((place / "data").glob("*.partial"))
    # the same audit again: nothing changes
    assert audit(place) == 0 and files_of(folder) == saved
    # another set: refused, and neither the saved prices nor the report change
    report = {n: b for n, b in files_of(place / "audit").items() if n != "resolutions.json"}
    ex = min(d for d, (v, _) in BASE["EFA"]["events"].items() if v and d.year == 2013)
    other = {"fund": "EFA", "date": fa.iso(ex), "dividend": 0.4321, "split": 1, "decided_on": "2026-12-24", "by": "issuer",
             "reason": "invented", "source": "invented"}
    capsys.readouterr()
    assert audit(place, events=[other]) == 2 and "never overwritten" in capsys.readouterr().out
    assert files_of(folder) == saved
    assert {n: b for n, b in files_of(place / "audit").items() if n != "resolutions.json"} == report
    # an audit that no longer passes does not touch them either, and says so
    assert audit(place, issuer_years=[]) == 0 and files_of(folder) == saved
    assert "WARNING" in capsys.readouterr().out


def test_b2_one_fund_that_does_not_pass_leaves_all_the_prices_unsaved(place):
    rows = [r for r in TIINGO["IEF"] if r["date"][:10] not in ("2012-05-08", "2012-05-09")]         # two in a row
    assert download(place, FakeSession({("tiingo", "IEF"): rows})) == 0
    assert audit(place) == 0
    funds = json.loads((place / "audit" / "results.json").read_text())["funds"]
    assert [f for f in funds if not funds[f]["passes"]] == ["IEF"]
    assert not (place / "data" / ra.AUDITED).exists()


@pytest.mark.parametrize("spoil", ["write", "rename"])
def test_b2_a_failure_while_saving_leaves_nothing_and_shows_no_price(place, monkeypatch, capsys, spoil):
    assert download(place, FakeSession()) == 0

    def fail(*args):
        raise OSError(f"price {LATE_PRICE}")
    with monkeypatch.context() as m:
        m.setattr(*((Path, "write_bytes") if spoil == "write" else (ra.os, "replace")), fail)
        assert audit(place) == 1
    assert sorted(p.name for p in (place / "data").iterdir()) == [dl.FOLDER, dl.LOG]
    assert [p.name for p in (place / "audit").iterdir()] == ["resolutions.json"]
    printed = capsys.readouterr()
    assert LATE not in printed.out + printed.err and "OSError" in printed.out
    assert audit(place) == 0 and (place / "data" / ra.AUDITED).exists()


def test_b2_a_damaged_saved_set_is_refused(place):
    assert download(place, FakeSession()) == 0 and audit(place) == 0
    folder = place / "data" / ra.AUDITED
    (folder / "GLD.parquet").write_bytes(b"x")
    assert audit(place) == 2 and (folder / "GLD.parquet").read_bytes() == b"x"
    (folder / "GLD.parquet").unlink()
    assert audit(place) == 2


# --- A2.2: late data ----------------------------------------------------------------------------------

def late_tiingo_row():
    return {("tiingo", "GLD"): TIINGO["GLD"] + [TIINGO["GLD"][-1] | {"date": "2025-12-01T00:00:00.000Z"}]}


def late_yahoo(kind):
    a = json.loads(YAHOO["EFA"])
    r = a["chart"]["result"][0]
    when = seconds(ts("2025-12-01"))
    if kind == "row":
        r["timestamp"].append(when)
        for c in r["indicators"]["quote"][0].values():
            c.append(LATE_PRICE)
    elif kind == "dividend":
        r["events"]["dividends"]["x"] = {"amount": 0.5, "date": when}
    else:
        r["events"]["splits"]["x"] = {"date": when, "numerator": 2, "denominator": 1}
    return {("yahoo", "EFA"): json.dumps(a)}


@pytest.mark.parametrize("change", [late_tiingo_row(), late_yahoo("row"), late_yahoo("dividend"), late_yahoo("split"),
                                    {("fred", None): FRED + "2025-12-01,3.9\n"}],
                         ids=["tiingo row", "yahoo row", "yahoo dividend", "yahoo split", "fred row"])
def test_planted_row_after_the_window_stops_everything(place, capsys, change):
    assert download(place, FakeSession(change)) == 1
    assert_nothing_saved(place)
    assert last_log(place)["outcome"] == dl.LATE and "after 2025-11-30" in last_log(place)["detail"]
    text = capsys.readouterr().out
    assert LATE not in text and LATE not in everything_written(place)
    session = FakeSession()                                             # not a technical failure: the owner decides
    assert download(place, session) == 2 and not session.calls


@pytest.mark.parametrize("wrong", [{"symbol": "SPYX"}, {"currency": "EUR"}])
def test_b3_3_a_wrong_symbol_or_currency_is_a_technical_failure(place, wrong):
    change = {("yahoo", "SPY"): spoil(lambda r: r["meta"].update(wrong))}
    for _ in range(2):                                                  # it is not a case of B1: it may happen twice
        assert download(place, FakeSession(change)) == 1 and last_log(place)["outcome"] == dl.TECHNICAL
        assert_nothing_saved(place)
    assert download(place, FakeSession()) == 0


def test_the_last_day_of_the_window_is_accepted():
    fd.check_dates("x", pd.DatetimeIndex([ts("2025-11-30")]))
    with pytest.raises(fd.LateData):
        fd.check_dates("x", pd.DatetimeIndex([ts("2025-12-01")]))
    with pytest.raises(fd.FundsError):
        fd.check_dates("x", pd.DatetimeIndex([ts("2005-12-31")]))


# --- A2.6: the late price inside an answer of Yahoo ---------------------------------------------------

def spoil(edit):
    a = json.loads(YAHOO["SPY"])
    edit(a["chart"]["result"][0])
    return json.dumps(a)


HALFWAY = {
    "cut in the middle": Answer(YAHOO["SPY"][:len(YAHOO["SPY"]) // 2]),
    "price where a date goes": Answer(spoil(lambda r: r["timestamp"].__setitem__(9, f"x{LATE_PRICE}"))),
    "text where a price goes": Answer(spoil(lambda r: r["indicators"]["quote"][0]["close"].__setitem__(9, f"x{LATE_PRICE}"))),
    "a list is shorter": Answer(spoil(lambda r: r["indicators"]["quote"][0]["low"].pop())),
    "a block is missing": Answer(spoil(lambda r: r.pop("indicators"))),
    "wrong symbol": Answer(spoil(lambda r: r["meta"].update(symbol=f"X{LATE_PRICE}"))),
    "wrong currency": Answer(spoil(lambda r: r["meta"].update(currency=f"{LATE_PRICE}"))),
    "bad split": Answer(spoil(lambda r: next(iter(r["events"]["splits"].values())).update(denominator=0))),
    "http error with a body": Answer(YAHOO["SPY"], 500),
    "exception with the body": ValueError(f"answer: {LATE_PRICE}"),
}


@pytest.mark.parametrize("case", HALFWAY)
def test_planted_late_price_never_leaves_an_answer_that_fails(place, capsys, caplog, case):
    caplog.set_level(logging.DEBUG)
    assert download(place, FakeSession({("yahoo", "SPY"): HALFWAY[case]})) == 1
    assert_nothing_saved(place)
    printed = capsys.readouterr()
    assert last_log(place)["detail"].startswith("Yahoo SPY: ") or "symbol" in last_log(place)["detail"] \
        or "split" in last_log(place)["detail"]
    for text in (printed.out, printed.err, caplog.text, everything_written(place)):
        assert LATE not in text


@pytest.mark.parametrize("case", HALFWAY)
def test_the_error_carries_nothing_of_the_answer(case):
    """Neither its text, nor its attributes, nor the errors chained to it (JSONDecodeError keeps the whole answer)."""
    with pytest.raises(fd.FundsError) as info:
        fd.fetch_yahoo(FakeSession({("yahoo", "SPY"): HALFWAY[case]}), "SPY")
    error = info.value
    assert error.__context__ is None and error.__cause__ is None and not vars(error)
    assert LATE not in "".join(traceback.format_exception(error)) + repr(error.args)


def test_strip_yahoo_keeps_only_the_allowed_fields():
    clean = fd.strip_yahoo(json.loads(YAHOO["SPY"]))
    assert set(clean) == {"symbol", "currency", "timestamp", "open", "high", "low", "close", "volume", "dividends", "splits"}
    assert LATE not in json.dumps(clean) and LATE in YAHOO["SPY"]


# --- key ----------------------------------------------------------------------------------------------

class AngryAdapter(requests.adapters.BaseAdapter):
    """The real machinery of ``requests``, with a failure whose text has the headers of the request."""

    def send(self, request, **kwargs):
        raise requests.ConnectionError(f"{request.url} {dict(request.headers)}")

    def close(self):
        pass


def test_the_key_is_never_shown_even_if_the_request_fails(place, capsys, caplog):
    caplog.set_level(logging.DEBUG)
    session = dl.new_session()
    session.mount("https://", AngryAdapter())
    for fetch in (fd.fetch_tiingo_prices, fd.fetch_tiingo_meta):
        with pytest.raises(fd.FundsError) as info:
            fetch(session, "SPY", KEY)
        assert "ConnectionError" in str(info.value)
        assert KEY not in "".join(traceback.format_exception(info.value)) + repr(vars(info.value))
    for error in (requests.ConnectionError(f"Token {KEY}"), KeyboardInterrupt(KEY)):
        assert download(place, FakeSession({("tiingo", "SPY"): error})) == 1
    assert download(place, FakeSession({("card", "SPY"): Answer({"detail": KEY}, 401)})) == 1
    printed = capsys.readouterr()
    for text in (printed.out, printed.err, caplog.text, everything_written(place)):
        assert KEY not in text


@pytest.mark.parametrize("content, value", [
    (f"TIINGO_API_KEY={KEY}\n", KEY), (f'\ufeffexport TIINGO_API_KEY = "{KEY}"\n# note\n', KEY),
    ("TIINGO_API_KEY=\n", None), ("OTHER=1\n", None), (f"#TIINGO_API_KEY={KEY}\n", None),
    (f"TIINGO_API_KEY={KEY}\nTIINGO_API_KEY={KEY}\n", None), (f"TIINGO_API_KEY={KEY} \u00e9\n", None)])
def test_env_reader(tmp_path, content, value):
    path = tmp_path / ".env"
    path.write_text(content, encoding="utf-8")
    if value:
        assert fd.read_env_key(path) == value
        return
    with pytest.raises(fd.FundsError) as info:
        fd.read_env_key(path)
    assert KEY not in str(info.value)


def test_env_reader_hides_a_file_it_cannot_decode(tmp_path):
    path = tmp_path / ".env"
    path.write_bytes(f"TIINGO_API_KEY={KEY}".encode("utf-16"))
    with pytest.raises(fd.FundsError) as info:
        fd.read_env_key(path)
    assert info.value.__context__ is None and KEY not in str(info.value)


def test_env_example_has_the_name_and_no_value():
    lines = [x for x in (REPO / ".env.example").read_text(encoding="utf-8").splitlines() if x and not x.startswith("#")]
    assert lines == ["TIINGO_API_KEY="]


# --- dates and small parsers --------------------------------------------------------------------------

@pytest.mark.parametrize("text, date", [
    ("2024-01-05 14:30", "2024-01-05"), ("2024-07-05 13:30", "2024-07-05"),      # winter and summer openings
    ("2024-01-06 02:00", "2024-01-05"), ("2024-07-06 03:59", "2024-07-05")])     # already the next day in UTC
def test_yahoo_times_become_the_date_of_new_york(text, date):
    (got,) = fd.new_york_days([int(ts(text).timestamp())])
    assert got == ts(date)


def test_fred_empty_values_stay_empty():
    s = fd.parse_fred("observation_date,DGS3MO\n2006-01-02,.\n2006-01-03,4.16\n2006-01-04,\n")
    assert s.isna().tolist() == [True, False, True] and s.iloc[1] == 4.16
    for bad in ("DATE,DTB3\n2006-01-03,4\n", "<html></html>", "a,DGS3MO\n2006-01-04,1\n2006-01-03,1\n"):
        with pytest.raises(fd.FundsError):
            fd.fetch_fred(FakeSession({("fred", None): bad}))


def test_first_and_last_row_are_checked_and_written_down(place, capsys):
    assert download(place, FakeSession({("tiingo", "IEF"): TIINGO["IEF"][:-1]})) == 0
    manifest = json.loads((place / "data" / dl.FOLDER / "manifest.json").read_text())
    assert manifest["edges"]["tiingo_IEF"]["last_is_last_session"] is False
    assert "tiingo_IEF (last)" in capsys.readouterr().out


def test_the_audit_refuses_a_changed_file(place, capsys):
    assert ra.main(data=place / "data", out=place / "audit") == 2       # nothing downloaded yet
    assert download(place, FakeSession()) == 0
    path = place / "data" / dl.FOLDER / "tiingo_SPY.parquet"
    pd.read_parquet(path).iloc[1:].to_parquet(path)
    assert ra.main(data=place / "data", out=place / "audit") == 2 and not (place / "audit").exists()


def test_the_audit_refuses_resolutions_that_are_not_well_written(place, capsys):
    assert download(place, FakeSession()) == 0
    out = place / "audit"
    out.mkdir()
    for text in ("{", json.dumps({"days": [{"fund": "SPY"}]})):
        (out / "resolutions.json").write_text(text)
        assert ra.main(data=place / "data", out=out) == 2 and len(list(out.iterdir())) == 1


def test_the_programs_refuse_code_that_is_not_committed(tmp_path):
    def git(*args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=tmp_path, check=True,
                              capture_output=True, text=True).stdout.strip()
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("1")
    git("init", "-q")
    git("add", ".")
    git("commit", "-q", "-m", "x")
    (tmp_path / "note.md").write_text("outside src and scripts")
    assert REAL_CODE_COMMIT(tmp_path) == git("rev-parse", "HEAD")
    (tmp_path / "src" / "a.py").write_text("2")
    with pytest.raises(dl.Refused):
        REAL_CODE_COMMIT(tmp_path)


@pytest.mark.parametrize("way", [lambda: requests.get("https://example.com", timeout=1),
                                 lambda: socket.create_connection(("example.com", 443))])
def test_the_guard_catches_a_connection(no_network, way):
    with pytest.raises(Exception):
        way()
    assert no_network.tries
    no_network.tries.clear()
