"""Tests of ``src/basket_data.py`` (Phase 8 M2, part 4: BK14). Invented files only, in a temporary folder that imitates the
repository and its data folder. No test here, and no script, may give the loader the real data folder (last test).

The invented market has flat prices, so the adjusted ones can be worked out by hand:

- SPY closes at 200 and opens at 202 until a 2-for-1 split on 2010-06-01, and then at 100 and 101. On 2015-03-16 it pays 5 USD
  after a close of 100. Factors: 1 from that day on; 0.95 = 1 - 5/100 before it; 0.95 / 2 = 0.475 before the split.
- The other funds have no events: closes 11, 12, ... and opens 0.5 above, in the order of the funds.

Those tables are written by hand. Section d uses the ones that the audit itself writes, from the invented funds of its tests.
"""
import ast
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import basket as bk
from src import basket_data as bd
from src import fund_audit as fa
from src.validation import HoldoutViolation

REPO = Path(__file__).resolve().parents[1]
if str(REPO / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO / "scripts"))

import run_phase8_m1_audit as ra  # noqa: E402
from fund_fakes import loop_adjusted, make_rate  # noqa: E402
from test_fund_audit import ALL_ISSUER, BASE, all_funds, fresh  # noqa: E402

FUNDS = ["SPY", "EFA", "EEM", "VNQ", "IEF", "GLD", "DBC"]
FIRST = "2006-02-28"
DAYS = fa.expected_sessions()
AUDIT = "experiments/phase-8-m1-audit"


def ts(text):
    return pd.Timestamp(text, tz="UTC")


def first_sessions():
    """First session of each month from 2007-03 to 2025-11, with a plain loop."""
    out, seen = [], set()
    for d in DAYS:
        if (d.year, d.month) not in seen and (2007, 3) <= (d.year, d.month) <= (2025, 11):
            out.append(d)
        seen.add((d.year, d.month))
    return pd.DatetimeIndex(out)


TRADES = first_sessions()


def invented_table(fund):
    days = DAYS[DAYS >= ts("2006-02-03")] if fund == "DBC" else DAYS
    k = FUNDS.index(fund)
    table = pd.DataFrame({"open": 10.5 + k, "close": 10.0 + k, "open_source": "tiingo", "close_source": "tiingo",
                          "open_trades": days.isin(TRADES), "factor": 1.0}, index=days)
    if fund == "SPY":
        old, before = days < ts("2010-06-01"), days < ts("2015-03-16")
        table["open"], table["close"] = np.where(old, 202.0, 101.0), np.where(old, 200.0, 100.0)
        table["factor"] = np.where(old, 0.475, np.where(before, 0.95, 1.0))
    if fund == "EEM":                                                # 2 closes and 1 open that trades come from Yahoo
        table.loc[[ts("2008-01-02"), ts("2008-01-03")], "close_source"] = "yahoo"
        table.loc[[ts("2008-01-02"), ts("2008-01-03")], "open_source"] = "yahoo"
    return table


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Place:
    """An invented repository and data folder. ``seal`` writes the records again, so a test can change one thing and leave
    the rest consistent."""

    def __init__(self, root):
        self.repo, self.data = root / "repo", root / "somewhere" / "data"
        self.audited, self.rate = self.data / "phase8_m1_audited", self.data / "phase8_m1" / "fred_DGS3MO.parquet"
        for folder in (self.repo / AUDIT, self.audited, self.rate.parent):
            folder.mkdir(parents=True)
        for f in FUNDS:
            invented_table(f).to_parquet(self.audited / f"{f}.parquet")
            pd.DataFrame({"dividend": [0.0]}).to_parquet(self.audited / f"events_{f}.parquet")
        days = pd.date_range("2006-01-03", "2025-11-28", freq="B", tz="UTC")
        rate = pd.DataFrame({"rate": 3.65}, index=days)
        rate.loc[ts("2006-03-01"):ts("2006-03-02"), "rate"] = [7.3, np.nan]          # NaN: a day without a value
        rate.to_parquet(self.rate)
        self.run = {"passes": True, "audited_files": {p.name: sha256(p) for p in self.audited.iterdir()},
                    "download": {"files": {self.rate.name: {"sha256": sha256(self.rate)}}}}
        self.download = {"files": {self.rate.name: {"sha256": sha256(self.rate)}}}
        self.seal()

    def seal(self):
        seals = {}
        for name, record in (("run.json", self.run), ("download.json", self.download)):
            path = self.repo / AUDIT / name
            path.write_bytes(json.dumps(record, indent=1).encode())
            seals[f"{AUDIT}/{name}"] = sha256(path)
        (self.repo / "experiments" / "sealed-files.json").write_text(json.dumps({"whole": seals}), encoding="utf-8")

    def change(self, fund, edit):
        """Edit the table of a fund (or "rate") as if the audit had left it so: every sha256 follows."""
        path = self.rate if fund == "rate" else self.audited / f"{fund}.parquet"
        table = pd.read_parquet(path)
        out = edit(table)
        (table if out is None else out).to_parquet(path)
        if fund == "rate":
            for record in (self.run["download"], self.download):
                record["files"][path.name]["sha256"] = sha256(path)
        else:
            self.run["audited_files"][path.name] = sha256(path)
        self.seal()

    def load(self, first=FIRST):
        assert not self.data.resolve().is_relative_to(REPO)          # never the data folder of the repository
        return bd.load_basket_data(self.repo, self.data, first)


@pytest.fixture
def place(tmp_path):
    return Place(tmp_path)


@pytest.fixture(scope="module")
def good(tmp_path_factory):
    return Place(tmp_path_factory.mktemp("good")).load()


# =========================================================================================================
# a) The good case, by hand
# =========================================================================================================

def test_sessions_and_shapes(good):
    assert good.sessions[0] == ts("2006-02-28") and good.sessions[-1] == ts("2025-11-28") and len(good.sessions) == 4971
    assert good.closes.index.equals(good.sessions) and good.cash.index.equals(good.sessions[1:])
    assert list(good.closes.columns) == list(good.opens.columns) == FUNDS == list(fa.FUNDS)


@pytest.mark.parametrize("day, close", [
    ("2006-02-28", 95.0), ("2010-05-28", 95.0),                      # 200 x 0.475
    ("2010-06-01", 95.0), ("2015-03-13", 95.0),                      # 100 x 0.95: the split leaves no jump
    ("2015-03-16", 100.0), ("2025-11-28", 100.0)])                   # the dividend is a gain of 5 / 95
def test_adjusted_closes_by_hand(good, day, close):
    assert good.closes.loc[day, "SPY"] == pytest.approx(close, rel=1e-14)
    assert good.closes.loc[day].iloc[1:].tolist() == [11, 12, 13, 14, 15, 16]


@pytest.mark.parametrize("day, open_", [
    ("2007-03-01", 95.95), ("2010-05-03", 95.95),                    # 202 x 0.475
    ("2010-06-01", 95.95),                                           # the day of the split: 101 x 0.95, not x 0.475
    ("2015-03-02", 95.95), ("2015-04-01", 101.0), ("2025-11-03", 101.0)])
def test_adjusted_opens_by_hand(good, day, open_):
    assert good.opens.loc[day, "SPY"] == pytest.approx(open_, rel=1e-14)
    assert good.opens.loc[day].iloc[1:].tolist() == [11.5, 12.5, 13.5, 14.5, 15.5, 16.5]


def test_the_factors_of_the_example_are_those_of_the_audit():
    table = invented_table("SPY")
    events = {ts("2010-06-01"): (0.0, 2.0), ts("2015-03-16"): (5.0, 1.0)}
    assert fa.adjustment_factors(table["close"], events).to_numpy() == pytest.approx(table["factor"].to_numpy(), rel=1e-14)


def test_only_the_opens_that_trade_come_out(good):
    assert len(good.opens) == 225 and good.opens.index.equals(TRADES)
    assert ts("2007-02-01") not in good.opens.index and ts("2007-03-02") not in good.opens.index


def test_cash_by_hand(good):
    # 3.65 % a year is 0.0001 a day. 2006-03-02 uses the 7.3 of March 1; March 3 too, because March 2 has no value
    assert good.cash.iloc[:4].to_numpy() == pytest.approx([1e-4, 2e-4, 2e-4, 3e-4], rel=1e-12)       # the last: a weekend
    assert np.isfinite(good.cash).all()


def test_the_sources_are_counted_among_what_comes_out(good):
    assert list(good.close_sources.index) == list(good.open_sources.index) == FUNDS
    assert good.close_sources.loc["EEM"].to_dict() == {"tiingo": 4969, "yahoo": 2}
    assert good.open_sources.loc["EEM"].to_dict() == {"tiingo": 224, "yahoo": 1}     # the open of January 3 does not trade
    assert (good.close_sources.drop("EEM") == [4971, 0]).all(axis=None)
    assert (good.open_sources.drop("EEM") == [225, 0]).all(axis=None)


def test_what_comes_out_goes_into_the_engine_as_it_is(good):
    held = bk.trend_signal(good.closes, good.cash, good.sessions, "2007-03")
    capped = bk.volatility_cap(good.closes, good.cash, good.sessions, held)
    account = bk.run_account(good.closes, good.opens, good.cash, capped.weights, good.sessions, rate=0.0034)
    assert held.index.equals(good.opens.index) and len(account.paid) == 225 and np.isfinite(account.balances).all()
    # Flat prices never beat cash. SPY does after its dividend: 12 months later it has gained 5 / 95 against 3.7 %
    assert not held.drop(columns="SPY").any(axis=None)
    assert list(held.index[held["SPY"]].strftime("%Y-%m")) == [f"2015-{m:02d}" for m in range(4, 13)] + [
        "2016-01", "2016-02", "2016-03"]


def test_it_prints_and_writes_nothing(place, capsys):
    before = {p: sha256(p) for p in place.repo.parent.rglob("*") if p.is_file()}
    place.load()
    assert {p: sha256(p) for p in place.repo.parent.rglob("*") if p.is_file()} == before
    out = capsys.readouterr()
    assert out.out == "" and out.err == ""


def test_the_folders_have_no_default():
    with pytest.raises(TypeError):
        bd.load_basket_data()


# =========================================================================================================
# b) Refused before opening any table
# =========================================================================================================

def one_byte(path):
    raw = bytearray(path.read_bytes())
    raw[len(raw) // 2] ^= 1
    path.write_bytes(bytes(raw))


def _run_not_sealed(p):
    path = p.repo / AUDIT / "run.json"
    path.write_bytes(path.read_bytes() + b"\n")                      # the same content, other bytes


def _download_not_sealed(p):
    path = p.repo / AUDIT / "download.json"
    path.write_bytes(path.read_bytes() + b"\n")


def _seal_missing(p):
    path = p.repo / "experiments" / "sealed-files.json"
    seals = json.loads(path.read_text(encoding="utf-8"))
    del seals["whole"][f"{AUDIT}/run.json"]
    path.write_text(json.dumps(seals), encoding="utf-8")


def _passes(value):
    def edit(p):
        p.run["passes"] = value
        p.seal()
    return edit


def _a_name_less(p):
    del p.run["audited_files"]["events_GLD.parquet"]
    (p.audited / "events_GLD.parquet").unlink()
    p.seal()


def _a_name_more(p):
    (p.audited / "TLT.parquet").write_bytes(b"x")
    p.run["audited_files"]["TLT.parquet"] = sha256(p.audited / "TLT.parquet")
    p.seal()


def _rate_other_in_run(p):
    p.run["download"]["files"]["fred_DGS3MO.parquet"]["sha256"] = "0" * 64
    p.seal()


def _rate_other_in_download(p):
    p.download["files"]["fred_DGS3MO.parquet"]["sha256"] = "0" * 64
    p.seal()


BEFORE = {
    "1: run.json is not the sealed one": (_run_not_sealed, "run.json is not the sealed one"),
    "1: download.json is not the sealed one": (_download_not_sealed, "download.json is not the sealed one"),
    "1: run.json is not in the list of seals": (_seal_missing, "run.json is not the sealed one"),
    "1: no run.json": (lambda p: (p.repo / AUDIT / "run.json").unlink(), "run.json does not exist"),
    "1: no download.json": (lambda p: (p.repo / AUDIT / "download.json").unlink(), "download.json does not exist"),
    "1: no list of seals": (lambda p: (p.repo / "experiments" / "sealed-files.json").unlink(), "does not exist"),
    "2: passes is false": (_passes(False), "the audit did not pass"),
    "2: passes is not a true": (_passes("true"), "the audit did not pass"),
    "2: a name less in run.json": (_a_name_less, "exactly the 14"),
    "2: a name more in run.json": (_a_name_more, "exactly the 14"),
    "3: a file more": (lambda p: (p.audited / "notes.txt").write_text("x"), r"not expected \['notes.txt'\]"),
    "3: a file less": (lambda p: (p.audited / "VNQ.parquet").unlink(), r"missing \['VNQ.parquet'\]"),
    "3: no folder": (lambda p: p.audited.rename(p.data / "other"), "missing"),
    "3: one byte of prices": (lambda p: one_byte(p.audited / "GLD.parquet"), r"not the audited files: \['GLD.parquet'\]"),
    "3: one byte of events": (lambda p: one_byte(p.audited / "events_SPY.parquet"), "not the audited files"),
    "4: another sha256 of the rate in run.json": (_rate_other_in_run, "do not have the same sha256"),
    "4: another sha256 of the rate in download.json": (_rate_other_in_download, "do not have the same sha256"),
    "4: one byte of the rate": (lambda p: one_byte(p.rate), "is not the file that was downloaded"),
    "4: no rate": (lambda p: p.rate.unlink(), "fred_DGS3MO.parquet does not exist")}


@pytest.mark.parametrize("case", BEFORE)
def test_refused_before_opening_any_table(place, monkeypatch, case):
    edit, message = BEFORE[case]
    edit(place)

    def opened(*args, **kwargs):
        raise AssertionError("a table was opened")
    monkeypatch.setattr(bd.pd, "read_parquet", opened)
    with pytest.raises(bd.DataRefused, match=message):
        place.load()


def test_the_guard_of_the_test_above_works(place, monkeypatch):
    def opened(*args, **kwargs):
        raise AssertionError("a table was opened")
    monkeypatch.setattr(bd.pd, "read_parquet", opened)
    with pytest.raises(AssertionError, match="a table was opened"):
        place.load()


def test_the_hash_and_the_table_come_from_the_same_bytes(place, monkeypatch):
    """Each file is read once: a change after the check cannot reach the table."""
    read, seen = Path.read_bytes, []
    monkeypatch.setattr(Path, "read_bytes", lambda self: (seen.append(self.name), read(self))[1])
    place.load()
    assert sorted(seen) == sorted([*bd.AUDITED_FILES, "fred_DGS3MO.parquet", "run.json", "download.json", "sealed-files.json"])
    assert len(bd.AUDITED_FILES) == 14


# =========================================================================================================
# c) Refused after opening
# =========================================================================================================

def at(day, column, value):
    def edit(table):
        table.loc[ts(day), column] = value
    return edit


def mark(day, value):
    return at(day, "open_trades", value)


def with_row(day):
    """The table with one more row, a copy of the last one."""
    return lambda t: pd.concat([t, t.iloc[[-1]].set_axis(pd.DatetimeIndex([ts(day)]))]).sort_index()


AFTER = {
    "a session is missing": ("EFA", lambda t: t.drop(ts("2012-05-15")), "not the expected sessions .1 missing.*2012-05-15"),
    "a row on a closed day": ("EFA", with_row("2012-05-13"), "not the expected sessions"),
    "a repeated day": ("EFA", with_row("2012-05-15"), "sorted and unique"),
    "a close is empty": ("IEF", at("2012-05-15", "close", np.nan), "IEF: the close is missing.*2012-05-15"),
    "a close is 0": ("IEF", at("2012-05-15", "close", 0.0), "IEF: the close"),
    "an open that trades is empty": ("IEF", at("2012-05-01", "open", np.nan), "IEF: the open is missing.*2012-05-01"),
    "a factor is empty": ("GLD", at("2012-05-15", "factor", np.nan), "GLD: the factor"),
    "a factor is 0": ("GLD", at("2012-05-15", "factor", 0.0), "GLD: the factor"),
    "a factor is negative": ("GLD", at("2012-05-15", "factor", -1.0), "GLD: the factor"),
    "a factor is infinite": ("GLD", at("2012-05-15", "factor", np.inf), "GLD: the factor"),
    "an open marked on another day": ("VNQ", mark("2012-05-15", True), "VNQ: the opens marked to trade"),
    "an open not marked": ("VNQ", mark("2012-05-01", False), "VNQ: the opens marked to trade"),
    "a mark before the first graded month": ("VNQ", mark("2006-01-03", True), "VNQ: the opens marked to trade"),
    "the marks are not true or false": ("VNQ", lambda t: t.astype({"open_trades": int}), "VNQ: the opens marked to trade"),
    "a source with another name": ("DBC", at("2012-05-15", "close_source", "witness"), "DBC: the closes: a source"),
    "an open without a source": ("DBC", at("2012-05-01", "open_source", None), "DBC: the opens: a source"),
    "no factor": ("SPY", lambda t: t.drop(columns="factor"), r"SPY: the table has no \['factor'\]"),
    "no rate": ("rate", lambda t: t.rename(columns={"rate": "value"}), r"the table has no \['rate'\]"),
    "rows that are not dates": ("SPY", lambda t: t.reset_index(drop=True), "the rows are not dates")}


@pytest.mark.parametrize("case", AFTER)
def test_refused_after_opening(place, case):
    name, edit, message = AFTER[case]
    place.change(name, edit)
    with pytest.raises(bd.DataRefused, match=message):
        place.load()


@pytest.mark.parametrize("name", ["SPY", "DBC", "rate"])
@pytest.mark.parametrize("day", ["2025-12-01", "2026-06-01"])
def test_a_date_after_development_is_refused(place, name, day):
    place.change(name, with_row(day))
    with pytest.raises(HoldoutViolation):
        place.load()


def test_an_open_that_does_not_trade_may_be_empty(place):
    """The audit did not resolve those opens, so they are not even checked."""
    place.change("IEF", at("2012-05-15", "open", np.nan))
    assert ts("2012-05-15") not in place.load().opens.index


def test_a_rate_too_old_is_refused(place):
    def empty(table):
        table.loc[ts("2012-05-07"):ts("2012-05-18"), "rate"] = np.nan
    place.change("rate", empty)
    with pytest.raises(ValueError, match="more than 5 calendar days old"):
        place.load()


def test_dbc_has_no_price_in_the_first_days_of_2006(place):
    with pytest.raises(bd.DataRefused, match="DBC: not the expected sessions .22 missing.*2006-01-03"):
        place.load("2006-01-03")
    assert place.load("2006-02-03").sessions[0] == ts("2006-02-03")


@pytest.mark.parametrize("first, message", [
    ("2006-02-25", "is not a session"), ("2006-02-28 14:30", "is not a session"), ("2006-07-04", "is not a session"),
    ("2005-12-30", "is not a session"),
    ("2007-03-01", "before the first graded month"), ("2010-06-01", "before the first graded month")])
def test_a_bad_first_session_is_refused(place, first, message):
    with pytest.raises(bd.DataRefused, match=message):
        place.load(first)


# =========================================================================================================
# d) From the audit to the account: the files that the audit writes, not tables written by hand
# =========================================================================================================

SPY_CLOSE = ts("2007-12-28")         # before the split of SPY, and not the first session of a month: only its close is used
EFA_BOTH = ts("2012-05-01")          # a first session of the month: the close and the open that trades
GLD_OPEN = ts("2015-04-01")          # another one: only the open


@pytest.fixture(scope="module")
def audited(tmp_path_factory):
    """``(what the loader returns, final prices of the audit, report)``. Three days need Yahoo: Tiingo has no row for SPY and
    EFA on two of them, and an open of GLD above the high of its day."""
    changed = {f: fresh(f) for f in ("SPY", "EFA", "GLD")}
    changed["SPY"]["tiingo"] = changed["SPY"]["tiingo"].drop(SPY_CLOSE)
    changed["EFA"]["tiingo"] = changed["EFA"]["tiingo"].drop(EFA_BOTH)
    gld = changed["GLD"]["tiingo"]
    gld.loc[GLD_OPEN, "open"] = round(gld.at[GLD_OPEN, "high"] * 1.03, 2)
    rate = make_rate()
    report, final = fa.audit_all(all_funds(**changed), rate, ALL_ISSUER)
    assert report["passes"], report["stops"]

    p = Place(tmp_path_factory.mktemp("audited"))
    for old in p.audited.iterdir():
        old.unlink()
    for name, blob in ra.as_files(final).items():
        (p.audited / name).write_bytes(blob)
    rate.to_frame("rate").to_parquet(p.rate)
    p.run["passes"], p.run["audited_files"] = report["passes"], {x.name: sha256(x) for x in p.audited.iterdir()}
    for record in (p.run["download"], p.download):
        record["files"][p.rate.name]["sha256"] = sha256(p.rate)
    p.seal()
    return p.load(), {f: x["prices"] for f, x in final.items()}, report


def test_the_planted_days_come_from_the_other_source(audited):
    """The audit used Yahoo where it was planted and nowhere else, and SPY got its units before the split back."""
    _, prices, _ = audited
    for field, planted in (("close", {("SPY", SPY_CLOSE), ("EFA", EFA_BOTH)}),
                           ("open", {("SPY", SPY_CLOSE), ("EFA", EFA_BOTH), ("GLD", GLD_OPEN)})):
        assert {(f, d) for f in FUNDS for d in prices[f].index[prices[f][f"{field}_source"] == "yahoo"]} == planted
        for f, d in planted:
            units = 2.0 if f == "SPY" else 1.0
            assert prices[f].at[d, field] == pytest.approx(BASE[f]["yahoo"].at[d, field] * units, rel=1e-12)


@pytest.mark.parametrize("fund", FUNDS)
def test_the_audited_closes_match_a_plain_loop(audited, fund):
    data, prices, _ = audited
    expected = loop_adjusted(prices[fund]["close"], BASE[fund]["events"])
    expected = expected[expected.index >= ts(FIRST)]
    assert data.sessions[0] == ts(FIRST) and data.closes.index.equals(expected.index)
    np.testing.assert_allclose(data.closes[fund], expected, rtol=1e-12, atol=0)


@pytest.mark.parametrize("fund", FUNDS)
def test_the_audited_opens_are_those_of_the_audit_by_their_factor(audited, fund):
    data, prices, _ = audited
    table = prices[fund].loc[TRADES]
    factor = (loop_adjusted(prices[fund]["close"], BASE[fund]["events"]) / prices[fund]["close"]).loc[TRADES]
    assert data.opens.index.equals(TRADES)
    np.testing.assert_allclose(data.opens[fund], table["open"] * table["factor"], rtol=1e-12, atol=0)
    np.testing.assert_allclose(data.opens[fund], table["open"] * factor, rtol=1e-12, atol=0)


def test_the_sources_are_those_of_the_audit(audited):
    data, prices, report = audited
    for f in FUNDS:
        table = prices[f][prices[f].index >= ts(FIRST)]
        for counts, sources in ((data.close_sources, table["close_source"]), (data.open_sources, table.loc[TRADES, "open_source"])):
            assert counts.loc[f].to_dict() == {s: int((sources == s).sum()) for s in ("tiingo", "yahoo")}
    assert data.close_sources["yahoo"].to_dict() == {f: int(f in ("SPY", "EFA")) for f in FUNDS}
    assert data.open_sources["yahoo"].to_dict() == {f: int(f in ("EFA", "GLD")) for f in FUNDS}
    assert {f: report["funds"][f]["replaced_days"] for f in ("SPY", "EFA")} == {"SPY": ["2007-12-28"], "EFA": ["2012-05-01"]}


def test_what_the_audit_wrote_goes_through_the_rule_the_cap_and_the_account(audited):
    data, _, _ = audited
    held = bk.trend_signal(data.closes, data.cash, data.sessions, "2007-03")
    capped = bk.volatility_cap(data.closes, data.cash, data.sessions, held)
    account = bk.run_account(data.closes, data.opens, data.cash, capped.weights, data.sessions, rate=0.0034)
    assert held.index.equals(data.opens.index) and list(held.columns) == FUNDS and len(account.paid) == 225
    assert held.any().all() and not held.all().any()                 # every fund enters and leaves
    # Seven independent funds are too calm together for the cap to cut, so here it is only checked that it can be measured
    assert np.isfinite(capped.volatility).all() and (capped.volatility[held.any(axis=1)] > 0).all()
    assert np.isfinite(capped.factor).all() and (account.paid > 0).any()
    assert len(account.balances) == len(data.sessions[data.sessions >= TRADES[0]]) + 1
    assert np.isfinite(account.balances).all() and (account.balances > 0).all()


# =========================================================================================================
# e) No one here opens the real data
# =========================================================================================================

def test_no_test_and_no_script_gives_the_loader_the_real_data():
    """The loader is used for the first time in M4 (BK14). No file of ``scripts/`` names its module. In ``tests/`` only this
    file calls it: in ``Place.load``, which refuses a folder inside the repository, and once without arguments.
    ``test_trend_card.py`` (M4) builds the loader's result by hand and reads how the two notebooks call it, but never does."""
    names = {p.relative_to(REPO).as_posix() for folder in ("tests", "scripts") for p in (REPO / folder).rglob("*.py")
             if "basket_data" in p.read_text(encoding="utf-8")}
    assert names == {"tests/test_basket_data.py", "tests/test_trend_card.py"}

    def calls_in(path):
        return [n for n in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
                if isinstance(n, ast.Call) and ast.unparse(n.func).split(".")[-1] == "load_basket_data"]
    assert calls_in(REPO / "tests" / "test_trend_card.py") == []
    calls = calls_in(Path(__file__))
    assert sorted(ast.unparse(c) for c in calls) == ["bd.load_basket_data()",
                                                     "bd.load_basket_data(self.repo, self.data, first)"]
