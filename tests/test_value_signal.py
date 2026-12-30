"""Tests of the signal and of the count of 6-12. Invented data only."""

import dataclasses
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import fund_audit
from src import value_signal as vs

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import download_phase9_612 as dl  # noqa: E402
import run_phase9_612_count as rc  # noqa: E402
import run_power_map as rpm  # noqa: E402

CALENDAR = fund_audit.expected_sessions()


def month(text):
    return pd.Period(text, "M")


def index_table(seed=1, first="1960-12", last="2025-12"):
    rng, m = np.random.default_rng(seed), pd.period_range(first, last, freq="M")
    ends = 50 * np.exp(np.cumsum(rng.normal(0.004, 0.06, len(m) // 3 + 2)))
    earnings = np.interp(np.arange(len(m)), 3 * np.arange(len(ends)), ends)      # December 1960 is an end of quarter
    return pd.DataFrame({"price": 900 * np.exp(np.cumsum(rng.normal(0.004, 0.04, len(m)))), "earnings": earnings}, index=m)


def daily_rates(seed=2, first="1961-12-01", last="2025-12-31"):
    days = pd.date_range(first, last, freq="B")
    walk = np.random.default_rng(seed).normal(0, 0.03, len(days)).cumsum()
    return pd.Series(5 + 3 * np.sin(walk / 3), index=days)


def test_the_numbers_of_the_note():
    assert (str(vs.FIRST_SPREAD), str(vs.FIRST_DECISION), str(vs.LAST_DECISION), str(vs.FIRST_EARNINGS)) == ("1962-01", "1993-01", "2025-10", "1961-09")
    assert (vs.DELAY, vs.PERCENTILE, vs.WEEK, vs.RATE_RANGE, vs.BENT_LIMIT, vs.BENT_TOLERANCE, vs.MIN_CHANGES) == (3, 10, 5, (-1.0, 20.0), 0.05, 0.005, 30)
    assert (str(vs.FIRST_SESSION_MONTH), vs.BILLS) == ("2006-01", "RIFSGFSM03_N.B")
    assert len(vs.months(vs.FIRST_DECISION, vs.LAST_DECISION)) == 394


def test_each_quarter_is_used_when_the_note_says():
    use = {"2001-01": "2000-09", "2001-02": "2000-09", "2001-03": "2000-12", "2001-04": "2000-12", "2001-05": "2000-12", "2001-06": "2001-03", "2001-08": "2001-03",
           "2001-09": "2001-06", "2001-11": "2001-06", "2001-12": "2001-09", "2002-02": "2001-09", "2002-03": "2001-12"}
    assert {m: str(vs.quarter_known(month(m))) for m in use} == use


def test_the_signal_by_a_slow_second_way():
    table, rates = index_table(), daily_rates()
    got = vs.spreads(table, rates, CALENDAR)
    want = {}
    for y in range(1962, 2026):
        for m in range(1, 13 if y < 2025 else 11):
            q = {1: (y - 1, 9), 2: (y - 1, 9), 12: (y, 9), 3: (y - 1, 12), 4: (y - 1, 12), 5: (y - 1, 12), 6: (y, 3), 7: (y, 3), 8: (y, 3)}.get(m, (y, 6))
            days = [d for d in rates.index if (d.year, d.month) == (y, m)]
            last = max(d.tz_localize(None) for d in CALENDAR if (d.year, d.month) == (y, m)) if y >= 2006 else days[-1]
            week = [rates[d] for d in rates.index[(rates.index < last)][-5:]]
            want[(y, m)] = 100 * table["earnings"][month(f"{q[0]}-{q[1]:02d}")] / table["price"][month(f"{y}-{m:02d}")] - sum(week) / 5
    assert len(got) == len(want) == 766 and np.allclose(got.to_numpy(), list(want.values()))
    position, values, before, changes = vs.held(got), list(want.values()), False, 0
    for i in range(394):
        known = sorted(values[:373 + i])
        where = 0.1 * (len(known) - 1)
        line = known[int(where)] + (where - int(where)) * (known[int(where) + 1] - known[int(where)])
        assert position.iloc[i] == (values[372 + i] > line)
        changes += position.iloc[i] != before
        before = position.iloc[i]
    count = vs.count_changes(position)
    assert dataclasses.asdict(count) == {"months_with_a_change": changes, "reaches_30": changes >= 30, "first_month": "1993-02", "last_month": "2025-11", "months": 394}
    assert 3 < changes < 300


def test_the_signal_does_not_know_the_future():
    """What changes after the decision, or was not public yet, changes nothing before."""
    table, rates = index_table(), daily_rates()
    base = vs.spreads(table, rates, CALENDAR)
    late = table.copy()
    late.loc["2010-07":, "price"] *= 3
    late.loc["2010-04":, "earnings"] *= 2                                        # the quarter that ends in June 2010 is used from September
    late_rates = rates.copy()
    late_rates[late_rates.index >= "2010-06-30"] += 4                            # the last trading day of June is not used in June
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(vs, "BENT_LIMIT", 1.0)
        got = vs.spreads(late, late_rates, CALENDAR)
    assert np.array_equal(got[:"2010-06"], base[:"2010-06"]) and not np.isclose(got["2010-07"], base["2010-07"])
    assert np.array_equal(vs.held(got)[:"2010-07"], vs.held(base)[:"2010-07"])


def test_the_position_of_a_month_comes_from_the_month_before():
    spread = pd.Series(np.arange(766, dtype=float), index=vs.months(vs.FIRST_SPREAD, vs.LAST_DECISION))
    assert vs.held(spread).all() and vs.count_changes(vs.held(spread)).months_with_a_change == 1       # the first purchase
    spread["2000-05"] = -1.0
    p = vs.held(spread)
    assert [str(m) for m in p.index[~p]] == ["2000-06"] and vs.count_changes(p).months_with_a_change == 3
    flat = pd.Series(1.0, index=spread.index)
    assert not vs.held(flat).any() and vs.count_changes(vs.held(flat)).months_with_a_change == 0        # equal is not above


def test_the_place_of_the_threshold():
    """373 spreads up to January 1993, month m included: the 38 lowest are out. The line between two places changes no decision, because the
    spread of the month is itself in the list."""
    for place in (36, 37, 38, 39):
        others = np.random.default_rng(3).permutation([i for i in range(373) if i != place]).astype(float)
        spread = pd.Series(np.concatenate([others, [place], np.zeros(393)]), index=vs.months(vs.FIRST_SPREAD, vs.LAST_DECISION))
        assert bool(vs.held(spread).iloc[0]) is (place >= 38)


def test_thirty_is_enough():
    for n in (29, 30):
        p = pd.Series(np.concatenate([np.arange(n) % 2 == 0, [n % 2 == 1] * 20]), index=vs.months(month("2000-01"), month("2000-01") + n + 19))
        c = vs.count_changes(p)
        assert (c.months_with_a_change, c.reaches_30) == (n, n == 30)


@pytest.mark.parametrize("what", ["price missing", "earnings missing", "earnings zero", "repeated", "bent"])
def test_a_bad_file_of_the_index_stops(what):
    t = index_table()
    if what == "price missing":
        t = t.drop(month("1987-10"))
    elif what == "earnings missing":
        t.loc["1990-06", "earnings"] = np.nan
    elif what == "earnings zero":
        t.loc["2008-12", "earnings"] = 0.0
    elif what == "repeated":
        t = pd.concat([t, t.iloc[[5]]])
    else:
        t.loc[t.index.month % 3 == 1, "earnings"] *= 1.05
    with pytest.raises(vs.DataStopped):
        vs.checked_index(t)


def test_months_that_are_not_used_may_be_empty():
    t = index_table()
    t.loc["2025-07":, "earnings"] = np.nan                                       # June 2025 is the last quarter used
    vs.checked_index(t)
    t.loc["2025-06", "earnings"] = np.nan
    with pytest.raises(vs.DataStopped):
        vs.checked_index(t)


@pytest.mark.parametrize("what", ["month without rates", "four days", "too high", "order", "hole"])
def test_bad_rates_stop(what):
    r = daily_rates()
    in_month = (r.index >= "1971-03-01") & (r.index <= "1971-03-31")
    if what == "month without rates":
        r = r[~in_month]
    elif what == "four days":
        r = r[~in_month | (r.index <= "1971-03-04")]
    elif what == "too high":
        r.iloc[500] = 20.1
    elif what == "order":
        r = r.iloc[::-1]
    else:
        r = r[~((r.index >= "2015-03-04") & (r.index <= "2015-03-30"))]
        r = r[~((r.index >= "2015-02-20") & (r.index <= "2015-02-27"))]
        r[pd.Timestamp("2015-03-31 01:00")] = r[pd.Timestamp("2015-03-31 02:00")] = r[pd.Timestamp("2015-03-31 03:00")] = 5.0
        r = r.sort_index()
    with pytest.raises(vs.DataStopped):
        vs.bill_yields(r, CALENDAR)


def test_reading_the_file_of_shiller():
    rows = [["a title"] + [None] * 4, ["Date", "P", "D", "E", "CPI"], [1871.01, 4.4, 0.2, 0.4, 12], [1871.09, 5, 0.2, 0.5, 12], [1871.1, 5.1, 0.2, 0.6, 12], [1871.12, 5.2, 0.2, None, 12], [None, "a note"] + [None] * 3]
    t = vs.read_shiller(pd.DataFrame(rows))
    assert [str(m) for m in t.index] == ["1871-01", "1871-09", "1871-10", "1871-12"] and t["earnings"].tolist()[:3] == [0.4, 0.5, 0.6] and t["price"].iloc[2] == 5.1
    with pytest.raises(vs.DataStopped):
        vs.read_shiller(pd.DataFrame(rows).drop(index=1))
    with pytest.raises(vs.DataStopped):
        vs.read_shiller(pd.DataFrame([rows[1], [1871.13, 1, 1, 1, 1]]))
    late = pd.DataFrame([rows[1], [2025.09, 1, 1, 1, 1], [2025.1, 2, 1, 2, 1], [2025.11, 3, 1, 3, 1], [2026.01, 4, 1, 4, 1], [2026.13, 5, 1, 5, 1]])
    assert [str(m) for m in vs.read_shiller(late).index] == ["2025-09", "2025-10"]


def test_the_tolerance_of_the_line_and_a_wrong_end_of_quarter():
    t = index_table()
    for size, stops in ((1.0049, False), (1.0051, True)):
        moved = t.copy()
        moved.loc[moved.index.month % 3 == 1, "earnings"] *= size
        assert (vs.bent_share(moved["earnings"]) == 1.0) is stops and (vs.bent_share(moved["earnings"]) == 0.0) is not stops
    hole = t.copy()
    hole.loc[hole.index.month % 3 == 1, "earnings"] = np.nan
    assert vs.bent_share(hole["earnings"]) == 1.0
    shifted = t.copy()
    shifted["earnings"] = np.append(t["earnings"].to_numpy()[1:], t["earnings"].iloc[-1])      # the ends are one month away
    with pytest.raises(vs.DataStopped, match="line"):
        vs.checked_index(shifted)


def test_the_limits_of_s5():
    t = index_table()                                                            # 255 quarters: 12 is 4.7 %, 13 is 5.1 %
    used = [m for m in vs.months(month("1961-10"), month("2025-06")) if m.month % 3 == 1]
    assert len(used) == 255
    for n, stops in ((12, False), (13, True)):
        bent = t.copy()
        bent.loc[used[:n], "earnings"] *= 1.05
        assert (vs.bent_share(vs.checked_index(bent)["earnings"][:"2025-06"]) if not stops else 1) > 0.04
        if stops:
            with pytest.raises(vs.DataStopped, match="line"):
                vs.checked_index(bent)
    for low, stops in ((-1.0, False), (-1.01, True)):
        r = daily_rates()
        r.iloc[500] = low
        if stops:
            with pytest.raises(vs.DataStopped, match="between"):
                vs.bill_yields(r, CALENDAR)
        else:
            vs.bill_yields(r, CALENDAR)
    r = daily_rates()                                                            # March 2015: its last trading day is the 31st
    four = pd.DatetimeIndex(["2015-03-25", "2015-03-26", "2015-03-27", "2015-03-30"])
    for first, stops in (("2015-03-17", False), ("2015-03-16", True)):
        keep = (r.index < first) | (r.index > "2015-03-30") | r.index.isin(four) | (r.index == first)
        if stops:
            with pytest.raises(vs.DataStopped, match="hole"):
                vs.bill_yields(r[keep], CALENDAR)
        else:
            vs.bill_yields(r[keep], CALENDAR)


def test_the_last_day_changes_of_meaning_in_2006():
    """A calendar that starts before changes nothing: until 2005 it is the last day with a rate."""
    r, longer = daily_rates(), fund_audit.expected_sessions(pd.Timestamp("1993-01-29", tz="UTC"))
    assert longer[0].year == 1993 and vs.bill_yields(r, longer).equals(vs.bill_yields(r, CALENDAR))


def board(rates, name=vs.BILLS, extra=""):
    obs = "".join(f'<frb:Obs OBS_STATUS="A" OBS_VALUE="{v!r}" TIME_PERIOD="{d:%Y-%m-%d}"/>' for d, v in rates.items())
    return (f'<?xml version="1.0"?><message:MessageGroup xmlns:message="m" xmlns:frb="f" xmlns:kf="k"><frb:DataSet><kf:Series SERIES_NAME="OTHER"><frb:Obs OBS_STATUS="A" '
            f'OBS_VALUE="9" TIME_PERIOD="1990-01-02"/></kf:Series><kf:Series SERIES_NAME="{name}"><frb:Annotations/>{obs}{extra}</kf:Series></frb:DataSet></message:MessageGroup>').encode()


def zipped(xml):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("H15_data.xml", xml)
        z.writestr("H15_struct.xml", "<a/>")
    return out.getvalue()


def test_reading_the_file_of_the_board():
    few = pd.Series({pd.Timestamp("1962-01-02"): 2.70, pd.Timestamp("1962-01-04"): 2.75, pd.Timestamp("2025-10-31"): 3.0, pd.Timestamp("2025-11-03"): 7.0})
    nothing = '<frb:Obs OBS_STATUS="ND" OBS_VALUE="-9999" TIME_PERIOD="1962-01-03"/>'
    assert dl.bills_table(zipped(board(few, extra=nothing))).to_dict() == few.iloc[:3].to_dict()
    again = '<frb:Obs OBS_STATUS="A" OBS_VALUE="1" TIME_PERIOD="1962-01-02"/>'
    unknown = '<frb:Obs OBS_STATUS="E" OBS_VALUE="1" TIME_PERIOD="1962-01-03"/>'
    letters = '<frb:Obs OBS_STATUS="A" OBS_VALUE="1.1x" TIME_PERIOD="1962-01-03"/>'
    later = "".join(x.replace("1962-01", "2026-01") for x in (again, again, unknown, letters))
    assert dl.bills_table(zipped(board(few, extra=later))).to_dict() == few.iloc[:3].to_dict()          # after the cut nothing is looked at
    for bad in (board(few, extra=unknown), board(few, extra=letters), board(few, name="X"), board(few, extra=again), board(few).replace(b"OTHER", vs.BILLS.encode()), board(few.iloc[:0])):
        with pytest.raises(vs.DataStopped):
            dl.bills_table(zipped(bad))


def test_the_link_of_the_page():
    one = '<a href="https://x.org/d/ie_data.xls?ver=1&amp;b=2">x</a> {"url":"https://x.org/d/ie_data.xls?ver=1&amp;b=2"}'
    assert dl.index_link(one) == "https://x.org/d/ie_data.xls?ver=1&b=2"
    for bad in ("nothing", one + '<a href="https://y.org/ie_data.xls">'):
        with pytest.raises(rpm.RunRefused):
            dl.index_link(bad)


@pytest.fixture
def web(monkeypatch, tmp_path):
    """Both files as the sites give them, with months after October 2025, which must reach neither the disk nor the screen."""
    t, r = index_table(last="2026-12"), daily_rates(last="2026-12-24")
    t.loc["2025-11":, "price"], t.loc["2025-11":, "earnings"], r[r.index > "2025-10-31"] = 77777.0, 66666.0, 19.777
    sheet = pd.DataFrame([["Date", "P", "D", "E"]] + [[round(m.year + m.month / 100, 2), p, 1.0, e] for m, p, e in zip(t.index, t["price"], t["earnings"])])
    pages = {dl.PAGE: b'<a href="https://x.org/ie_data.xls?v=1">', "https://x.org/ie_data.xls?v=1": b"the file", dl.BOARD: zipped(board(r))}
    monkeypatch.setattr(dl, "get", lambda url: pages[url])
    monkeypatch.setattr(pd, "read_excel", lambda *a, **k: sheet)
    monkeypatch.setattr(rpm, "check_repo", lambda *a: "x")
    for module in (dl, rc):
        monkeypatch.setattr(module, "DATA", tmp_path / "data" / "phase9_612")
    monkeypatch.setattr(rc, "OUT", tmp_path / "out")
    return tmp_path, t, r, sheet


def test_the_download_saves_only_the_cut_tables(web, capsys):
    folder, t, r, _ = web
    assert dl.main([]) == 0 and not (folder / "data").exists()                   # without --launch, nothing
    assert dl.main(["--launch", "--expected-head", "0" * 40]) == 0
    index, bills, record = dl.read_tables(dl.DATA)
    assert index.index[-1] == vs.LAST_DECISION and bills.index[-1] == pd.Timestamp("2025-10-31")
    assert np.array_equal(index["price"], t["price"][:"2025-10"]) and np.array_equal(bills, r[:"2025-10-31"])
    assert sorted(x.name for x in dl.DATA.iterdir()) == ["bills_to_2025_10.csv", "download.json", "index_to_2025_10.csv"]
    assert record["index"]["sha256_original"] == hashlib.sha256(b"the file").hexdigest() and record["index"]["url"].startswith("https://x.org")
    tables = "".join(x.read_text() for x in dl.DATA.glob("*.csv"))
    assert not any(x in tables + capsys.readouterr().out for x in ("77777.0", "66666.0", "19.777", "2025-11", "2026-"))
    with pytest.raises(rpm.RunRefused):
        dl.main(["--launch", "--expected-head", "0" * 40])


def test_the_file_saved_with_a_browser(web):
    folder, *_ = web
    (folder / "ie.xls").write_bytes(b"by hand")
    assert dl.main(["--launch", "--expected-head", "0" * 40, "--index-file", str(folder / "ie.xls")]) == 0
    text = (dl.DATA / "download.json").read_text()
    assert str(folder) not in text and hashlib.sha256(b"by hand").hexdigest() in text


def test_the_count_shows_only_the_count(web, monkeypatch, capsys):
    folder, t, r, _ = web
    dl.main(["--launch", "--expected-head", "0" * 40])
    capsys.readouterr()
    assert rc.main(["--expected-head", "0" * 40]) == 0
    saved = json.loads((folder / "out" / "count.json").read_text())
    assert set(saved) == {"idea", "what", "commit", "started_utc", "finished_utc", "files", "stopped", "count", "versions"}
    assert set(saved["count"]) == {"months_with_a_change", "reaches_30", "first_month", "last_month", "months"} and saved["stopped"] is None
    want = vs.count_changes(vs.held(vs.spreads(vs.cut_index(t), vs.cut_bills(r), CALENDAR)))
    assert saved["count"] == dataclasses.asdict(want) and capsys.readouterr().out == (
        f"months with a change: {want.months_with_a_change} of 394; 30 or more: {want.reaches_30}\n")
    assert saved["files"]["index"]["sha256_cut"]
    with pytest.raises(rpm.RunRefused):
        rc.main(["--expected-head", "0" * 40])
    (dl.DATA / "bills_to_2025_10.csv").write_bytes(b"other")
    monkeypatch.setattr(rc, "OUT", folder / "out2")
    assert rc.main(["--expected-head", "0" * 40]) == 1
    assert json.loads((folder / "out2" / "count.json").read_text())["count"] is None


def test_a_failure_of_the_download_saves_nothing(web, monkeypatch):
    good = dl.get
    monkeypatch.setattr(dl, "get", lambda url: zipped(board(daily_rates(), name="X")) if url == dl.BOARD else good(url))
    with pytest.raises(vs.DataStopped):
        dl.main(["--launch", "--expected-head", "0" * 40])
    assert not dl.DATA.exists()


def test_it_uses_no_price_of_the_fund():
    text = "".join(Path(m.__file__).read_text(encoding="utf-8") for m in (vs, rc, dl))
    assert "basket_" + "data" not in text and "yfinance" not in text and "stlouisfed" not in text


@pytest.mark.parametrize("what", ["index", "bills"])
def test_the_download_says_if_a_check_of_s5_fails(web, monkeypatch, what):
    _, _, r, sheet = web
    if what == "index":
        sheet.iloc[400, 1] = -1.0
    else:
        good = dl.get
        monkeypatch.setattr(dl, "get", lambda url: zipped(board(r["1963":])) if url == dl.BOARD else good(url))
    with pytest.raises(vs.DataStopped):
        dl.main(["--launch", "--expected-head", "0" * 40])
