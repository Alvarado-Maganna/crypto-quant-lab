"""The download of Phase 8 M1 with invented answers: dates, key, late prices, all or nothing, incomplete answers
and the audited prices (rules A2 and A11; B1 and B2 of the addendum 1, D1 and D3 of the 2, and E1 and E2 of the 3).

No test uses the network: ``NoNetwork`` fails the test if anything tries.
"""
import json
import logging
import shutil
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
from fund_fakes import LATE_PRICE, NAMES, SESSIONS, WHO, NoNetwork, issuer_entry, make_fund, make_rate, ts  # noqa: E402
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


def git(folder, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=folder, check=True,
                          capture_output=True, text=True).stdout.strip()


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
    git(tmp_path, "init", "-q")
    git(tmp_path, "commit", "-q", "--allow-empty", "-m", "start")
    return tmp_path


def download(place, session, args=("--launch",)):
    """``place`` works as the repository too: ``launch-decisions.json`` is read from its last commit."""
    return dl.main(list(args), data=place / "data", env_file=place / ".env", audit_result=place / "none.json", repo=place,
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


def register(place):
    """Commit ``download.json`` for the data that are now in ``place``, as it was done with the real ones."""
    folder, out = place / "data" / dl.FOLDER, place / "audit"
    out.mkdir(exist_ok=True)
    files = json.loads((folder / "manifest.json").read_text())["files"]
    (out / ra.DOWNLOAD).write_text(json.dumps({"manifest_sha256": ra.sha256(folder / "manifest.json"), "files": files}))
    git(place, "add", f"audit/{ra.DOWNLOAD}")
    git(place, "commit", "-q", "--allow-empty", "-m", "data")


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
    assert len(list(folder.glob("*.parquet"))) == 29 and not list((place / "data").glob("*.partial"))
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["window"] == ["2006-01-01", "2025-11-30"] and manifest["edges"]["tiingo_SPY"] == {
        "first_is_first_session": True, "last_is_last_session": True}
    names = {f"tiingo_adjusted_{f}.parquet" for f in fa.FUNDS}
    assert "adjusted" not in "".join(manifest["edges"]) and set(manifest["files"]) >= names
    assert all(pd.read_parquet(folder / n)["adjusted"].iloc[-1] == 1.0 for n in names)                # E1.1
    assert not any("adj" in c.lower() for p in folder.glob("*.parquet") if p.name not in names for c in pd.read_parquet(p).columns)
    pd.testing.assert_frame_equal(pd.read_parquet(folder / "tiingo_SPY.parquet"), BASE["SPY"]["tiingo"], check_freq=False,
                                  check_index_type=False)
    assert [e["outcome"] for e in dl.read_log(place / "data")] == ["started", "complete"]
    assert dl.read_log(place / "data")[0]["commit"] == "0" * 40                                       # E1.3
    # every request has both dates, and only Tiingo gets the key
    assert len(session.calls) == 22
    for url, params, headers, redirects in session.calls:
        dates = [str(v) for v in params.values()]
        both = ["1136073600", "1764460800"] if "yahoo" in url else ["2006-01-01", "2025-11-30"]
        assert all(d in dates for d in both) and redirects is False
        assert ("Authorization" in headers) is url.startswith("https://api.tiingo.com/") and KEY not in url + str(params)
    # the audit reads those files; without the record of the issuer nothing passes, and with it everything does
    out = place / "audit"
    register(place)
    assert ra.main(data=place / "data", out=out, repo=place) == 0
    assert json.loads((out / "results.json").read_text())["passes"] is False
    years = [issuer_entry(f, y, BASE[f]["events"]) for f in fa.FUNDS for y in fa.issuer_years(f)]
    write_records(out, {"issuer_years": years})
    commit_resolutions(place)
    assert ra.main(data=place / "data", out=out, repo=place) == 0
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
    "tiingo": ({("tiingo", "EFA"): TIINGO["EFA"][-FEW:]}, case("tiingo_EFA", "few sessions", FEW)),
    "yahoo": ({("yahoo", "EFA"): short_yahoo("EFA", FEW)}, case("yahoo_EFA", "few sessions", FEW)),
    "fred": ({("fred", None): short_fred(FEW)}, case("fred_DGS3MO", "few values", FEW)),
    "cut history": ({("tiingo", "SPY"): TIINGO["SPY"][-1500:]}, case("tiingo_SPY", "few sessions", 1500)),
    "tiingo without dividends": (no_dividends("tiingo", "VNQ"), case("tiingo_VNQ", "no dividend", 0, 1)),
    "yahoo without dividends": (no_dividends("yahoo", "DBC"), case("yahoo_DBC", "no dividend", 0, 1)),
    "tiingo without rows": ({("tiingo", "GLD"): []}, case("tiingo_GLD", "few sessions", 0)),
    "yahoo without rows": ({("yahoo", "EFA"): no_rows_yahoo()}, case("yahoo_EFA", "few sessions", 0)),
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


# --- addendum 2, D1.1: sessions without prices --------------------------------------------------------

def nulls(source, fields, n):
    """The answer of EFA with ``fields`` empty in its first ``n`` rows. The dates are all there."""
    if source == "tiingo":
        return {("tiingo", "EFA"): [r | dict.fromkeys(fields) if i < n else r for i, r in enumerate(TIINGO["EFA"])]}
    a = json.loads(YAHOO["EFA"])
    quote = a["chart"]["result"][0]["indicators"]["quote"][0]
    for f in fields:
        quote[f] = [None] * n + quote[f][n:]
    return {("yahoo", "EFA"): json.dumps(a)}


ALL = len(SESSIONS)


@pytest.mark.parametrize("source, fields, n", [("yahoo", ("open", "high", "low", "close", "volume"), ALL),
                                               ("tiingo", ("open", "close"), ALL // 2), ("tiingo", ("adjClose",), ALL)],
                         ids=["yahoo without prices", "half of tiingo", "tiingo without adjusted close"])
def test_d1_1_the_three_cases_of_h1_are_not_saved(place, source, fields, n):
    assert download(place, FakeSession(nulls(source, fields, n))) == 1
    assert_nothing_saved(place)
    assert last_log(place)["outcome"] == dl.TECHNICAL
    assert last_log(place)["incomplete"] == [case(f"{source}_EFA", "few sessions", ALL - n)]


@pytest.mark.parametrize("source", ["yahoo", "tiingo"])
def test_e1_2_the_cases_of_n2_are_not_saved(place, source):
    """High, low and volume empty on every day."""
    assert download(place, FakeSession(nulls(source, ("high", "low", "volume"), ALL))) == 1
    assert_nothing_saved(place)
    assert last_log(place)["incomplete"] == [case(f"{source}_EFA", "few sessions", 0)]


@pytest.mark.parametrize("volume, saved", [(0, True), (-1, False)])
def test_e1_2_a_volume_of_zero_counts(place, volume, saved):
    rows = [r | {"volume": volume} if i < 1000 else r for i, r in enumerate(TIINGO["EFA"])]
    assert (download(place, FakeSession({("tiingo", "EFA"): rows})) == 0) is saved


def test_e1_1_an_absurd_value_spoils_nothing_else_of_what_is_saved(place):
    """The case of N1: a dividend of 500 and a close divided by 1,000 on the session before it."""
    i = next(k for k, r in enumerate(TIINGO["EFA"]) if r["divCash"] and r["date"] > "2013")
    rows = [dict(r) for r in TIINGO["EFA"]]
    rows[i]["divCash"], rows[i - 1]["close"] = 500.0, rows[i - 1]["close"] / 1000
    healthy, spoiled = fd.parse_tiingo(TIINGO["EFA"]), fd.parse_tiingo(rows)
    pd.testing.assert_series_equal(healthy[1], spoiled[1])
    assert download(place, FakeSession({("tiingo", "EFA"): rows})) == 0
    saved = pd.read_parquet(place / "data" / dl.FOLDER / "tiingo_adjusted_EFA.parquet")["adjusted"]
    assert saved.notna().all() and (saved.to_numpy() == healthy[1].to_numpy()).all()


@pytest.mark.parametrize("source, field", [("yahoo", "open"), ("yahoo", "close"), ("yahoo", "volume"), ("tiingo", "open"),
                                           ("tiingo", "high"), ("tiingo", "low"), ("tiingo", "adjClose")])
def test_d1_1_at_the_exact_limit(place, source, field):
    assert download(place, FakeSession(nulls(source, (field,), ALL - FEW))) == 1
    assert last_log(place)["incomplete"] == [case(f"{source}_EFA", "few sessions", FEW)]
    assert download(place, FakeSession(nulls(source, (field,), ALL - ENOUGH))) == 0


def test_rows_in_another_order_give_the_same_table_ratio_and_count():
    rows = [r | {"adjClose": None} if i < 9 else r for i, r in enumerate(TIINGO["SPY"])]
    a, b = fd.parse_tiingo(rows), fd.parse_tiingo(rows[::-1])
    pd.testing.assert_frame_equal(a[0], b[0])
    pd.testing.assert_series_equal(a[1], b[1])
    assert list(a[2]) == list(b[2]) == list(SESSIONS[9:])


# --- addendum 2, D1.2: late dates go first ------------------------------------------------------------

def yahoo_with(edit, fund="EFA"):
    a = json.loads(YAHOO[fund])
    edit(a["chart"]["result"][0])
    return {("yahoo", fund): json.dumps(a)}


LATE_S = seconds(ts("2025-12-01"))


def late_row_and_symbol(r):
    r["timestamp"].append(LATE_S)
    r["meta"]["symbol"] = "EFAX"


def no_rows_and_late_dividend(r):
    del r["timestamp"]
    r["events"]["dividends"]["x"] = {"amount": 0.5, "date": LATE_S}


def late_other_and_symbol(r):
    r["events"]["capitalGains"] = {"x": {"amount": 1, "date": LATE_S}}
    r["meta"]["symbol"] = "EFAX"


def late_row_and_broken_prices(r):
    r["timestamp"].append(LATE_S)
    r["timestamp"][3] = "x"
    del r["indicators"]


HIDDEN_LATE = {
    "wrong symbol": yahoo_with(late_row_and_symbol),
    "no rows": yahoo_with(no_rows_and_late_dividend),
    "tiingo with an hour": {("tiingo", "EFA"): TIINGO["EFA"] + [TIINGO["EFA"][-1] | {"date": "2025-12-01T14:30:00.000Z"}]},
    "yahoo without prices": yahoo_with(late_row_and_broken_prices),
    "another kind and wrong symbol": yahoo_with(late_other_and_symbol),
    "another kind of event": yahoo_with(lambda r: r["events"].update(capitalGains={"x": {"amount": 1, "date": LATE_S}})),
    "tiingo without columns": {("tiingo", "EFA"): [{"date": "2025-12-02T00:00:00.000Z"}, {"other": 1}]},
    "fred with another header": {("fred", None): FRED.replace("DGS3MO", "OTHER") + "2025-12-01,3.9\n"},
}


@pytest.mark.parametrize("name", HIDDEN_LATE)
def test_d1_2_a_late_date_is_never_hidden_by_another_error(place, name):
    assert download(place, FakeSession(HIDDEN_LATE[name])) == 1
    assert_nothing_saved(place)
    assert last_log(place)["outcome"] == dl.LATE and last_log(place)["detail"].endswith("1 date(s) after 2025-11-30")
    session = FakeSession()
    assert download(place, session) == 2 and not session.calls


def test_n12_late_data_wins_over_the_same_incomplete_case_twice(place):
    assert download(place, FakeSession(CASES["yahoo"][0])) == 1
    assert download(place, FakeSession(CASES["yahoo"][0] | late_tiingo_row())) == 1
    assert last_log(place)["incomplete"] == [CASES["yahoo"][1]] and last_log(place)["outcome"] == dl.LATE


@pytest.mark.parametrize("change", [yahoo_with(lambda r: r["timestamp"].__setitem__(5, None)),
                                    yahoo_with(lambda r: next(iter(r["events"]["dividends"].values())).pop("date")),
                                    {("tiingo", "EFA"): TIINGO["EFA"] + [{"open": 1}]}], ids=["row", "dividend", "tiingo"])
def test_d1_2_a_date_that_cannot_be_read_is_a_technical_failure(place, change):
    assert download(place, FakeSession(change)) == 1
    assert last_log(place)["outcome"] == dl.TECHNICAL and "cannot be read" in last_log(place)["detail"]


@pytest.mark.parametrize("text, late", [("2025-11-30 23:59", False), ("2025-12-01 00:00", True)])
def test_d1_2_the_limit_is_the_date_of_new_york(text, late):
    when = int(pd.Timestamp(text, tz="America/New_York").timestamp())
    answer = {"chart": {"result": [{"timestamp": [when]}]}}
    if late:
        with pytest.raises(fd.LateData):
            fd.look_for_late_seconds("x", answer)
    else:
        fd.look_for_late_seconds("x", answer)


# --- addendum 2, D1.3: lifting a stop -----------------------------------------------------------------

@pytest.fixture
def clock(monkeypatch):
    """Each reading of the time is one second later, so that two stops never share it."""
    times = iter(pd.date_range("2026-12-24 10:00", periods=1000, freq="s"))
    monkeypatch.setattr(dl, "utc_now", lambda: next(times).strftime("%Y-%m-%dT%H:%M:%SZ"))


def decide(place, *entries, commit=True):
    path = place / dl.DECISIONS
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"decisions": list(entries)}), encoding="utf-8")
    if commit:
        git(place, "add", dl.DECISIONS)
        git(place, "commit", "-q", "-m", "decision")


def decision(place, **changes):
    return {"stop_utc": last_log(place)["utc"], "decided_on": "2026-12-25", "cause": "invented", "changed": "nothing",
            "read_by": "nobody: nothing changed"} | changes


def refused(place):
    session = FakeSession()
    return download(place, session) == 2 and not session.calls


@pytest.mark.parametrize("stop", ["late", "twice"])
def test_d1_3_a_valid_decision_lifts_a_stop_once(place, clock, capsys, stop):
    for _ in range(1 if stop == "late" else 2):
        assert download(place, FakeSession(late_tiingo_row() if stop == "late" else CASES["tiingo"][0])) == 1
    assert last_log(place)["outcome"] == (dl.LATE if stop == "late" else dl.REPEATED) and refused(place)
    first = decision(place)
    decide(place, first, commit=False)
    assert refused(place)                                               # it is on the disk, not in a commit
    decide(place, first)
    assert download(place, FakeSession({("tiingo", "DBC"): Answer({}, 503)})) == 1      # it is used, and this one fails
    log = dl.read_log(place / "data")
    assert log[-2]["outcome"] == dl.STARTED and log[-2]["decision"] == dl.fingerprint(first)
    assert last_log(place)["outcome"] == dl.TECHNICAL and refused(place)                # each entry allows one attempt
    decide(place, first, first | {"cause": "the attempt before failed for a technical reason"})
    assert download(place, FakeSession()) == 0


def test_d1_3_a_decision_of_another_stop_is_not_valid(place, clock):
    assert download(place, FakeSession(late_tiingo_row())) == 1
    first = decision(place)
    decide(place, first | {"stop_utc": "2026-12-24T09:00:00Z"})
    assert refused(place)
    decide(place, first)
    assert download(place, FakeSession(late_tiingo_row())) == 1                         # a second stop
    decide(place, first, first | {"cause": "for the first stop again"})
    assert refused(place)
    decide(place, first, decision(place))
    assert download(place, FakeSession()) == 0


@pytest.mark.parametrize("change", [{"cause": " "}, {"read_by": None}, {"decided_on": "tomorrow"}, {"extra": "x"}, "missing"])
def test_d1_3_an_incomplete_decision_is_refused(place, clock, change):
    assert download(place, FakeSession(late_tiingo_row())) == 1
    entry = decision(place)
    if change == "missing":
        del entry["changed"]
    else:
        entry |= change
    decide(place, entry)
    assert refused(place)


def test_d1_3_an_attempt_that_was_cut_does_not_lift_a_stop(place, clock):
    assert download(place, FakeSession(late_tiingo_row())) == 1
    dl.write_log(place / "data", dl.STARTED)
    assert refused(place)


def test_d1_3_the_file_of_the_repository_has_no_entry():
    assert json.loads((REPO / dl.DECISIONS).read_text(encoding="utf-8")) == {"decisions": []}


# --- addendum 2, D1.5, and L1 and L6 of the first review ----------------------------------------------

def test_d1_5_another_kind_of_event_is_saved_apart_and_reported(place, capsys):
    gains = {"x": {"amount": LATE_PRICE, "date": seconds(ts("2012-12-20"))}}
    assert download(place, FakeSession(yahoo_with(lambda r: r["events"].update(capitalGains=gains)))) == 0
    manifest = json.loads((place / "data" / dl.FOLDER / "manifest.json").read_text())
    assert manifest["funds"]["EFA"]["yahoo"]["other_events"] == {"capitalGains": ["2012-12-20"]}
    assert manifest["funds"]["SPY"]["yahoo"]["other_events"] == {}
    text = capsys.readouterr().out
    assert "1 event(s) of another kind (capitalGains)" in text and LATE not in text + everything_written(place)
    register(place)
    assert audit(place) == 0
    assert "capitalGains, 1: 2012-12-20" in (place / "audit" / "report.md").read_text()


def test_l1_a_netrc_file_does_not_replace_the_key(tmp_path, monkeypatch):
    (tmp_path / "netrc").write_text("machine api.tiingo.com login other password other\n")
    monkeypatch.setenv("NETRC", str(tmp_path / "netrc"))
    sent = []

    class Listen(AngryAdapter):
        def send(self, request, **kwargs):
            sent.append(request.headers["Authorization"])
            raise requests.ConnectionError
    session = dl.new_session()
    session.mount("https://", Listen())
    with pytest.raises(fd.FundsError):
        fd.fetch_tiingo_prices(session, "SPY", KEY)
    assert sent == [f"Token {KEY}"]


def test_the_headers_that_go_out_to_each_source(place):
    """A whole download with the real machinery of ``requests``: what each prepared request carries."""
    sent, invented = [], FakeSession()

    class Listen(AngryAdapter):
        def send(self, request, **kwargs):
            sent.append((request.url, dict(request.headers)))
            fake = invented.get(request.url.split("?")[0], params={}, headers={}, timeout=0, allow_redirects=False)
            response = requests.Response()
            response.status_code, response.encoding = 200, "utf-8"
            response._content = (fake.body if isinstance(fake.body, str) else json.dumps(fake.body)).encode()
            return response
    session = dl.new_session()
    session.mount("https://", Listen())
    assert download(place, session) == 0
    normal = dict(requests.utils.default_headers())                     # what requests sends by itself
    assert "python-requests/" in normal["User-Agent"]
    own = {"https://fred.stlouisfed.org/": {}, "https://api.tiingo.com/": {"Authorization": f"Token {KEY}"},
           "https://query1.finance.yahoo.com/": {"User-Agent": "Mozilla/5.0"}}
    for source, headers in own.items():
        got = [h for url, h in sent if url.startswith(source)]
        assert len(got) == {"fred": 1, "api.": 14, "quer": 7}[source[8:12]]
        assert all(h == normal | headers for h in got)
    assert len(sent) == 22 and KEY not in "".join(url for url, _ in sent)


def test_l6_a_cut_after_saving_does_not_say_that_nothing_was_saved(place, monkeypatch, capsys):
    rename = dl.os.replace

    def cut(*args):
        rename(*args)
        raise KeyboardInterrupt
    monkeypatch.setattr(dl.os, "replace", cut)
    assert download(place, FakeSession()) == 0
    assert last_log(place)["outcome"] == dl.COMPLETE and "interrupted" in last_log(place)["detail"]
    assert "nothing was saved" not in capsys.readouterr().out and refused(place)


# --- addendum, B2: the audited prices -----------------------------------------------------------------

def audit(place, save=False, sleep=lambda s: None, **changed):
    """Run the audit with the record of the issuer; ``changed`` adds or replaces lists of resolutions."""
    out = place / "audit"
    out.mkdir(exist_ok=True)
    if not save or changed:
        years = [issuer_entry(f, y, BASE[f]["events"]) for f in fa.FUNDS for y in fa.issuer_years(f)]
        write_records(out, {"issuer_years": years} | changed)
        commit_resolutions(place)
    return ra.main(["--save"] if save else [], data=place / "data", out=out, repo=place, sleep=sleep)


RECORDS = ("resolutions.json", "issuer-payments.json")


def write_records(out, resolutions):
    """``resolutions.json``, and ``issuer-payments.json`` with the same payments of the four funds (P4)."""
    (out / "resolutions.json").write_text(json.dumps(resolutions), encoding="utf-8")
    table = {f: {"payments": [{"ex_date": p["date"], "amount": p["amount"]} for e in resolutions["issuer_years"] if e["fund"] == f
                              for p in e["payments"]]} for f in fa.EVERY_YEAR_FUNDS}
    (out / "issuer-payments.json").write_text(json.dumps({"funds": table}), encoding="utf-8")


def commit_resolutions(place):
    """N7: the audit asks for them in the last commit."""
    git(place, "add", *(f"audit/{n}" for n in RECORDS if (place / "audit" / n).exists()))
    git(place, "commit", "-q", "--allow-empty", "-m", "resolutions")


def commit_report(place):
    git(place, "add", "audit")
    git(place, "commit", "-q", "--allow-empty", "-m", "report")


def files_of(folder):
    return {p.name: p.read_bytes() for p in folder.iterdir()} if folder.exists() else None


def run_json(place):
    return json.loads((place / "audit" / "run.json").read_text())


@pytest.fixture(scope="module")
def ready(tmp_path_factory):
    """A complete download, once for all the tests of this part. Each one works on its own copy."""
    folder = tmp_path_factory.mktemp("ready")
    (folder / ".env").write_text(f"TIINGO_API_KEY={KEY}\n", encoding="utf-8")
    git(folder, "init", "-q")
    git(folder, "commit", "-q", "--allow-empty", "-m", "start")
    with pytest.MonkeyPatch.context() as m:
        m.setattr(dl, "code_commit", lambda *a: "0" * 40)
        assert download(folder, FakeSession()) == 0
    register(folder)
    return folder


@pytest.fixture
def got(ready, tmp_path):
    return Path(shutil.copytree(ready, tmp_path / "place"))


def test_e2_3_the_audit_never_saves_and_the_other_order_saves_once(got, capsys):
    folder = got / "data" / ra.AUDITED
    assert audit(got) == 0 and run_json(got)["passes"] is True and run_json(got)["audited_files"] == {}
    assert not folder.exists() and "saves no prices" in capsys.readouterr().out
    assert audit(got, save=True) == 2 and "not committed" in capsys.readouterr().out and not folder.exists()
    commit_report(got)
    report = {n: b for n, b in files_of(got / "audit").items() if n != "run.json"}
    assert audit(got, save=True) == 0
    saved = files_of(folder)
    assert set(saved) == {f"{p}{f}.parquet" for f in fa.FUNDS for p in ("", "events_")}
    assert run_json(got)["audited_files"] == {n: ra.hashlib.sha256(b).hexdigest() for n, b in saved.items()}
    assert {n: b for n, b in files_of(got / "audit").items() if n != "run.json"} == report
    table = pd.read_parquet(folder / "SPY.parquet")
    assert list(table.columns) == ["open", "close", "open_source", "close_source", "open_trades", "factor"]
    assert table.notna().all().all() and (table["close"].to_numpy() == BASE["SPY"]["tiingo"]["close"].to_numpy()).all()
    assert not list((got / "data").glob("*.partial"))
    commit_report(got)                                                  # both orders again: nothing changes
    assert audit(got, save=True) == 0 and audit(got) == 0 and files_of(folder) == saved
    assert set(run_json(got)["audited_files"]) == set(saved)
    printed = capsys.readouterr()
    assert not {f"{x:.2f}" for x in BASE["SPY"]["tiingo"]["close"]} & set(printed.out.split())


def another_result():
    """Resolutions of an audit that passes with another dividend."""
    record = issuer_entry("EFA", 2013, BASE["EFA"]["events"])
    record["payments"][0]["amount"] = 0.4321
    event = {"fund": "EFA", "date": record["payments"][0]["date"], "dividend": 0.4321, "split": 1} | WHO
    years = [issuer_entry(f, y, BASE[f]["events"]) for f in fa.FUNDS for y in fa.issuer_years(f)]
    return {"events": [event | {"cause": "issuer year"}], "confirmations": [event | {"by": "owner"}],
            "issuer_years": [e for e in years if (e["fund"], e["year"]) != ("EFA", 2013)] + [record]}


def test_b2_a_saved_set_is_never_replaced(got, capsys):
    folder = got / "data" / ra.AUDITED
    assert audit(got) == 0
    commit_report(got)
    assert audit(got, save=True) == 0
    saved, report = files_of(folder), {n: b for n, b in files_of(got / "audit").items() if n not in RECORDS}
    assert audit(got, **another_result()) == 2 and "never overwritten" in capsys.readouterr().out
    assert files_of(folder) == saved
    assert {n: b for n, b in files_of(got / "audit").items() if n not in RECORDS} == report
    assert "DO NOT USE" not in (got / "audit" / "report.md").read_text()
    assert audit(got, issuer_years=[]) == 0 and files_of(folder) == saved                             # D3.2
    assert "DO NOT USE" in capsys.readouterr().out
    text = [x for x in (got / "audit" / "report.md").read_text().splitlines() if x]
    assert text[1].startswith("**DO NOT USE THE SAVED PRICES")
    assert run_json(got)["passes"] is False and run_json(got)["audited_files"] == {}


def test_e2_3_save_refuses_a_report_that_does_not_pass(got, capsys):
    assert audit(got, issuer_years=[]) == 0
    commit_report(got)
    assert audit(got, save=True) == 2 and "does not pass" in capsys.readouterr().out
    assert not (got / "data" / ra.AUDITED).exists()


@pytest.mark.parametrize("change", ["data", "resolutions", "result", "report"])
def test_e2_3_save_refuses_if_something_changed_after_the_report(got, capsys, change):
    assert audit(got) == 0
    if change == "report":
        path = got / "audit" / "report.md"
        path.write_text(path.read_text() + "one more line\n")
    commit_report(got)
    out, more = got / "audit" / "resolutions.json", {}
    if change == "data":                                                # a volume, which leaves the same report
        folder = got / "data" / dl.FOLDER
        table = pd.read_parquet(folder / "tiingo_SPY.parquet")
        table.iloc[5, table.columns.get_loc("volume")] += 1
        table.to_parquet(folder / "tiingo_SPY.parquet")
        manifest = json.loads((folder / "manifest.json").read_text())
        manifest["files"]["tiingo_SPY.parquet"]["sha256"] = ra.sha256(folder / "tiingo_SPY.parquet")
        (folder / "manifest.json").write_text(json.dumps(manifest))
        register(got)
    elif change == "resolutions":                                       # one space more: the same report too
        out.write_text(out.read_text() + " ")
        commit_resolutions(got)                                         # without it, N7 stops the audit before
    elif change == "result":
        more = another_result()
    before = files_of(got / "audit")
    assert audit(got, save=True, **more) == 2
    assert ("does not give" if change == "report" else "are not the ones of the committed report") in capsys.readouterr().out
    assert not (got / "data" / ra.AUDITED).exists()
    assert {n: b for n, b in files_of(got / "audit").items() if n not in RECORDS} == {
        n: b for n, b in before.items() if n not in RECORDS}


def test_e2_2_a_wrong_amount_is_not_saved_and_can_be_corrected(got):
    """The case of N3, from the first audit to the saved prices."""
    folder = got / "data" / dl.FOLDER
    events = pd.read_parquet(folder / "yahoo_events_EFA.parquet")
    ex = min(d for d in events.index if d.year == 2013)
    events.drop(ex).to_parquet(folder / "yahoo_events_EFA.parquet")
    manifest = json.loads((folder / "manifest.json").read_text())
    manifest["files"]["yahoo_events_EFA.parquet"]["sha256"] = ra.sha256(folder / "yahoo_events_EFA.parquet")
    (folder / "manifest.json").write_text(json.dumps(manifest))
    register(got)
    true = BASE["EFA"]["events"][ex][0]
    event = {"fund": "EFA", "date": fa.iso(ex), "dividend": 10 * true, "split": 1, "cause": "sources differ"} | WHO
    assert audit(got, events=[event]) == 0 and run_json(got)["passes"] is False
    commit_report(got)
    assert audit(got, save=True) == 2 and not (got / "data" / ra.AUDITED).exists()
    assert audit(got, events=[event | {"dividend": true}]) == 0 and run_json(got)["passes"] is True
    commit_report(got)
    assert audit(got, save=True) == 0
    assert pd.read_parquet(got / "data" / ra.AUDITED / "events_EFA.parquet").at[ex, "dividend"] == true


def test_b2_one_fund_that_does_not_pass_leaves_all_the_prices_unsaved(place):
    rows = [r for r in TIINGO["IEF"] if r["date"][:10] not in ("2012-05-08", "2012-05-09")]         # two in a row
    assert download(place, FakeSession({("tiingo", "IEF"): rows})) == 0
    register(place)
    assert audit(place) == 0
    funds = json.loads((place / "audit" / "results.json").read_text())["funds"]
    assert [f for f in funds if not funds[f]["passes"]] == ["IEF"]
    commit_report(place)
    assert audit(place, save=True) == 2 and not (place / "data" / ra.AUDITED).exists()


@pytest.mark.parametrize("spoil", ["write", "rename"])
def test_b2_a_failure_while_saving_leaves_nothing_and_shows_no_price(got, monkeypatch, capsys, spoil):
    assert audit(got) == 0
    commit_report(got)
    before = files_of(got / "audit")

    def fail(*args):
        raise OSError(f"price {LATE_PRICE}")
    with monkeypatch.context() as m:
        m.setattr(*((Path, "write_bytes") if spoil == "write" else (ra.os, "replace")), fail)
        assert audit(got, save=True) == 1
    assert sorted(p.name for p in (got / "data").iterdir()) == [dl.FOLDER, dl.LOG]
    assert files_of(got / "audit") == before
    printed = capsys.readouterr()
    assert LATE not in printed.out + printed.err and "OSError" in printed.out
    assert audit(got, save=True) == 0 and (got / "data" / ra.AUDITED).exists()


@pytest.mark.parametrize("blocked, code", [(2, 0), (99, 1)], ids=["for a moment", "always"])
def test_a_folder_that_windows_blocks_is_tried_again(got, monkeypatch, capsys, blocked, code):
    """The second attempt of the download ended because Windows did not allow the folder to be renamed."""
    assert audit(got) == 0
    commit_report(got)
    before, real, tries, waits = files_of(got / "audit"), ra.os.replace, [], []

    def replace(a, b):
        tries.append(a)
        if len(tries) <= blocked:
            raise PermissionError(f"price {LATE_PRICE}")
        real(a, b)
    with monkeypatch.context() as m:
        m.setattr(ra.os, "replace", replace)
        assert audit(got, save=True, sleep=waits.append) == code
    names = {p.name for p in (got / "data").iterdir()}
    if code == 0:
        assert len(waits) == 2 and names == {dl.FOLDER, dl.LOG, ra.AUDITED}
        assert set(run_json(got)["audited_files"]) == set(files_of(got / "data" / ra.AUDITED))
    else:                                                       # it gives up after some seconds, with nothing half done
        assert len(waits) == 5 and sum(waits) < 60 and names == {dl.FOLDER, dl.LOG} and files_of(got / "audit") == before
    printed = capsys.readouterr()
    assert LATE not in printed.out + printed.err


@pytest.mark.parametrize("change", ["edited", "never committed"])
def test_f4_r4_save_needs_the_committed_resolutions(got, capsys, change):
    """The case of R4: the report and run.json are committed, and the resolutions are not."""
    assert audit(got) == 0
    path = got / "audit" / "resolutions.json"
    if change == "edited":                                      # an older text is in the commit
        text = path.read_text()
        path.write_text("{}")
        commit_report(got)
        path.write_text(text)
    else:
        git(got, "rm", "-q", "--cached", "audit/resolutions.json")
        git(got, "add", "audit/report.md", "audit/results.json", "audit/run.json")
        git(got, "commit", "-q", "-m", "report without the decisions")
    assert audit(got, save=True) == 2 and "resolutions.json is not the one" in capsys.readouterr().out
    assert not (got / "data" / ra.AUDITED).exists()
    commit_report(got)
    assert audit(got, save=True) == 0


def test_b2_a_damaged_saved_set_is_refused(got):
    assert audit(got) == 0
    commit_report(got)
    assert audit(got, save=True) == 0
    path = got / "data" / ra.AUDITED / "GLD.parquet"
    path.write_bytes(b"x")
    assert audit(got) == 2 and audit(got, save=True) == 2 and path.read_bytes() == b"x"
    path.unlink()
    assert audit(got) == 2 and audit(got, save=True) == 2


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
    assert set(clean) == {"symbol", "currency", "timestamp", "open", "high", "low", "close", "volume", "dividends", "splits",
                          "other"} and clean["other"] == {}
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
    assert ra.main(data=place / "data", out=place / "audit", repo=place) == 2       # nothing downloaded yet
    assert download(place, FakeSession()) == 0
    register(place)
    path = place / "data" / dl.FOLDER / "tiingo_SPY.parquet"
    pd.read_parquet(path).iloc[1:].to_parquet(path)
    capsys.readouterr()
    assert ra.main(data=place / "data", out=place / "audit", repo=place) == 2
    assert "tiingo_SPY.parquet" in capsys.readouterr().out and set(files_of(place / "audit")) == {ra.DOWNLOAD}


@pytest.mark.parametrize("change", ["not committed", "another file", "file and manifest", "one file more", "one file less"])
def test_the_audit_reads_only_the_data_that_were_committed(got, capsys, monkeypatch, change):
    folder, record = got / "data" / dl.FOLDER, got / "audit" / ra.DOWNLOAD
    assert audit(got) == 0
    before = files_of(folder)
    if change == "not committed":
        git(got, "rm", "-q", "--cached", f"audit/{ra.DOWNLOAD}")
        git(got, "commit", "-q", "-m", "without it")
    elif change == "another file":                              # the file on the disk does not count, only the committed one
        facts = json.loads(record.read_text())
        facts["files"]["tiingo_SPY.parquet"]["sha256"] = "0" * 64
        record.write_text(json.dumps(facts))
        assert audit(got) == 0
        git(got, "commit", "-q", "-a", "-m", "another")
    elif change == "file and manifest":                         # both changed together: the manifest alone would not see it
        path = folder / "tiingo_SPY.parquet"
        table = pd.read_parquet(path)
        table.iloc[5, table.columns.get_loc("volume")] += 1
        table.to_parquet(path)
        manifest = json.loads((folder / "manifest.json").read_text())
        manifest["files"][path.name]["sha256"] = ra.sha256(path)
        (folder / "manifest.json").write_text(json.dumps(manifest))
    elif change == "one file more":
        (folder / "more.parquet").write_bytes(b"x")
    else:
        (folder / "tiingo_SPY.parquet").unlink()
    if change in ("not committed", "another file"):
        assert files_of(folder) == before                       # the audit does not touch the download
    capsys.readouterr()
    monkeypatch.setattr(ra.pd, "read_parquet", lambda *a: pytest.fail("a price table was opened"))
    report = files_of(got / "audit")
    assert audit(got) == 2 and ra.DOWNLOAD in capsys.readouterr().out
    assert {n: b for n, b in files_of(got / "audit").items()} == report


@pytest.mark.parametrize("name", ["resolutions.json", "issuer-payments.json"])
def test_n7_a_record_that_is_not_in_the_last_commit_stops_the_audit_before_any_price(got, capsys, monkeypatch, name):
    out = got / "audit"
    (out / "resolutions.json").write_text("{}")
    commit_resolutions(got)
    opened = []

    def stop(*args):
        opened.append(1)
        raise dl.Refused("the data would be opened here")
    monkeypatch.setattr(ra, "load", stop)
    run = lambda: (opened.clear(), ra.main(data=got / "data", out=out, repo=got))[1]                       # noqa: E731
    assert run() == 2 and opened                                        # all in order: it goes on to the data
    (out / name).write_text('{"funds": {}, "x": 1}' if name.startswith("issuer") else '{"gaps": []}')
    for _ in range(2):
        assert run() == 2 and not opened and f"{name} is not the one of the last commit" in capsys.readouterr().out
        git(got, "add", f"audit/{name}")                                # added is not committed
    git(got, "commit", "-q", "-m", "x")
    assert run() == 2 and opened
    (out / name).unlink()                                               # in the commit and not on the disk
    capsys.readouterr()
    assert run() == 2 and not opened and name in capsys.readouterr().out


def test_p4_an_amount_changed_by_hand_between_the_two_records_stops_the_audit_before_any_price(got, capsys, monkeypatch):
    out = got / "audit"
    years = [issuer_entry(f, y, BASE[f]["events"]) for f in fa.FUNDS for y in fa.issuer_years(f)]
    opened = []

    def stop(*args):
        opened.append(1)
        raise dl.Refused("the data would be opened here")
    monkeypatch.setattr(ra, "load", stop)

    def run():
        opened.clear()
        commit_resolutions(got)
        capsys.readouterr()
        return ra.main(data=got / "data", out=out, repo=got), capsys.readouterr().out
    write_records(out, {"issuer_years": years})
    assert run()[0] == 2 and opened                                     # both say the same: it goes on to the data
    before = files_of(out)
    for name, key in (("resolutions.json", "issuer_years"), ("issuer-payments.json", "funds")):
        write_records(out, {"issuer_years": years})
        whole = json.loads((out / name).read_text())
        paid = next(e for e in whole[key] if e["fund"] == "SPY")["payments"][0] if key == "issuer_years" else whole[key]["SPY"]["payments"][0]
        paid["amount"] += 0.01
        (out / name).write_text(json.dumps(whole))
        code, screen = run()
        assert code == 2 and not opened and "SPY 2006: the resolutions and the payments of the issuers do not say the same (P4)" in screen
    git(got, "rm", "-q", "audit/issuer-payments.json")
    (out / "resolutions.json").write_text(json.dumps({"issuer_years": years}))
    code, screen = run()
    assert code == 2 and not opened and "is not in the payments of the issuers (P4)" in screen
    assert {n for n in files_of(out)} == set(before) - {"issuer-payments.json"}                       # no report was written


def test_the_audit_refuses_resolutions_that_are_not_well_written(place, capsys):
    assert download(place, FakeSession()) == 0
    out = place / "audit"
    register(place)
    for text in ("{", json.dumps({"days": [{"fund": "SPY"}]})):
        (out / "resolutions.json").write_text(text)
        commit_resolutions(place)
        assert ra.main(data=place / "data", out=out, repo=place) == 2 and len(list(out.iterdir())) == 2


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
