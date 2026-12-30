"""Tests of the audit of 2-7 with two sources and of the download of the rate. Invented data only; nothing here uses the network."""

import json
import re

import numpy as np
import pandas as pd
import pytest

import test_value_signal as tv
import test_weak_signal as tw
from src import basket
from src import pair_audit as pa
from src import weak_signal as ws

import download_phase9_27 as dl  # noqa: E402
import download_phase9_rate as dr  # noqa: E402
import run_phase9_27_audit as ra  # noqa: E402
import run_power_map as rpm  # noqa: E402

DAYS, HEAD = pa.sessions(), ["--expected-head", "0" * 40]
WHEN = pa.trades(DAYS)


def utc(text):
    return pd.Timestamp(text, tz="UTC")


def pair(seed=1):
    """One fund in both sources, from April 1996 in Tiingo, with an open and a range around it."""
    table, total = tw.fund_table(seed)
    table["open"] = table["close"] * np.random.default_rng(seed + 50).uniform(0.99, 1.01, len(table))
    table["high"], table["low"] = table[["open", "close"]].max(axis=1) * 1.001, table[["open", "close"]].min(axis=1) * 0.999
    yahoo, events = tw.yahoo_side(table)
    return table[table.index >= "1996-04-01"].copy(), yahoo.copy(), dict(events), total


def audit(t, y, e):
    report = pa.Report()
    return pa.audit_fund("EWJ", t, y, e, report), report


def test_the_numbers_of_the_rules():
    assert (pa.MAX_FILLED, pa.MAX_OPENS, pa.LISTED, pa.GROSS, pa.BIG_MOVE, pa.RANGE_TOL, pa.PAYMENT_TOL) == (5, 13, 0.005, 0.05, 0.25, 0.01, (0.001, 0.005))
    assert (len(DAYS), len(WHEN), str(WHEN[0].date()), str(WHEN[-1].date())) == (5599, 267, "2003-09-02", "2025-11-03")
    assert utc("2004-06-11") not in DAYS and DAYS[0] == utc("2003-08-29") and dr.SERIES == "RIFLGFCM03_N.B"


@pytest.mark.parametrize("seed", [1, 2])
def test_both_sources_give_the_total_value(seed):
    t, y, e, total = pair(seed)
    out, report = audit(t, y, e)
    assert report.passes and report.filled == ["Tiingo EWJ: close of March 1996"]
    ends = total.groupby(total.index.tz_localize(None).to_period("M")).last().loc["1996-03":"2025-10"]
    for name in pa.NAMES:
        close, opens, months = out[name]
        assert np.allclose(close / close.iloc[0], total[DAYS] / total[DAYS[0]]) and close.index.equals(DAYS) and opens.index.equals(WHEN)
        assert np.allclose(opens / close[WHEN], t["open"][WHEN] / t["close"][WHEN])
        assert np.allclose(months / months.iloc[0], ends / ends.iloc[0]) and str(months.index[0]) == "1996-03"
    c = report.counts["EWJ"]
    assert c["days that differ"] == c["opens that differ"] == c["months that differ"] == c["payments that differ"] == 0 and c["payments"] == 29


def test_what_is_missing_comes_from_the_other_source():
    t, y, e, _ = pair()
    whole, _ = audit(t, y, e)
    gone, bad = [DAYS[100], DAYS[102], DAYS[-1]], [WHEN[5], WHEN[9]]
    t = t.drop(gone)
    t.loc[bad[0], "open"], t.loc[bad[1], "open"] = 0.0, t["high"][bad[1]] * 1.1            # none, and out of its own range
    out, report = audit(t, y, e)
    assert report.passes and len(report.filled) == 6
    for k in (0, 1):
        assert np.allclose(out["Tiingo"][k], whole["Tiingo"][k])


def test_a_dividend_of_a_missing_day_is_not_lost():
    t, y, e, _ = pair()
    paid = [d for d in e if e[d][0] and d.year == 2010][0]
    whole, _ = audit(t, y, e)
    out, report = audit(t, y.drop(paid), e)
    assert report.passes and np.allclose(out["Yahoo"][0], whole["Yahoo"][0])


@pytest.mark.parametrize("days, text", [(DAYS[50:52], "cannot be taken"), (DAYS[50:62:2], "6 sessions without a close"), (DAYS[:1], "cannot be taken")])
def test_too_much_missing_stops(days, text):
    t, y, e, _ = pair()
    out, report = audit(t.drop(days), y, e)
    assert out == {} and not report.passes and any(text in s for s in report.stops)


def test_missing_in_both_and_too_many_opens_stop():
    t, y, e, _ = pair()
    assert any("cannot be taken" in s for s in audit(t.drop(DAYS[70]), y.drop(DAYS[70]), e)[1].stops)
    for n, stops in ((13, False), (14, True)):
        few = t.copy()
        few.loc[WHEN[:n], "open"] = np.nan
        assert bool(audit(few, y, e)[1].stops) is stops
    few, other = t.copy(), y.copy()
    few.loc[WHEN[3], "open"] = other.loc[WHEN[3], "open"] = 0.0
    assert any("not valid in either" in s for s in audit(few, other, e)[1].stops)
    assert any("no source has the close of March" in s for s in audit(t, y[y.index >= "1996-04-01"], e)[1].stops)
    wrong = t.copy()
    wrong.loc[DAYS[10], "split"] = 0.0
    assert any("not valid" in s for s in audit(wrong, y, e)[1].stops)
    wrong = t.copy()
    wrong.loc[DAYS[10], "dividend"] = 1e6
    out, report = audit(wrong, y, e)
    assert out == {} and report.stops and "1000000" not in "".join(report.stops)


def test_differences_are_counted_and_the_gross_ones_listed():
    t, y, e, _ = pair()
    t.loc[DAYS[200], "close"] *= 1.01                                            # two days that differ by a point, and no month
    t.loc[WHEN[20], "open"] *= 1.008
    t.loc[WHEN[20], "high"] *= 1.02
    _, report = audit(t, y, e)
    c = report.counts["EWJ"]
    assert (c["days that differ"], c["opens that differ"]) == (2, 1) and report.passes
    t.loc[DAYS[200], "close"] *= 1.07
    _, report = audit(t, y, e)
    assert not report.passes and len(report.gross) == 2 and all(re.fullmatch(r"EWJ: day \d{4}-\d\d-\d\d, \d+\.\d points", x) for x in report.gross)
    t, y, e, _ = pair()
    t.loc["1999-05-03":"1999-05-31", "close"] *= 1.2                             # before the daily window only the months are looked at
    _, report = audit(t, y, e)
    assert [x.split(",")[0] for x in report.gross] == ["EWJ: month 1999-05", "EWJ: month 1999-06"]


def test_a_split_that_one_forgets_is_gross_once_and_not_a_big_move():
    t, y, e, _ = pair()
    y.loc["2011-03-01":, ["open", "high", "low", "close"]] /= 2
    _, report = audit(t, y, e)
    assert [x.split(",")[0] for x in report.gross] == ["EWJ: day 2011-03-01"] and report.big_moves == []


def test_an_open_under_the_low_is_not_valid():
    t, y, e, _ = pair()
    t.loc[WHEN[4], "open"] = t["low"][WHEN[4]] - 0.02
    assert audit(t, y, e)[1].filled[-1] == f"Tiingo EWJ: open of {WHEN[4]:%Y-%m-%d}"
    t.loc[WHEN[4], "open"] = t["low"][WHEN[4]] - 0.009
    assert len(audit(t, y, e)[1].filled) == 1


def test_a_split_that_both_forget_is_a_big_move():
    t, y, e, _ = pair()
    for x in (t, y):
        x.loc["2011-03-01":, ["open", "high", "low", "close"]] /= 2
    _, report = audit(t, y, e)
    assert report.big_moves == ["EWJ: 2011-03-01"] and report.gross == [] and not report.passes


def test_payments_and_closed_days():
    t, y, e, _ = pair()
    paid = sorted(d for d in e if e[d][0])
    e[paid[3]] = (e[paid[3]][0] * 1.02, 1.0)
    e[paid[5] + pd.Timedelta(days=1)] = e.pop(paid[5])
    year = paid[8].year
    del e[paid[8]]
    t.loc[paid[8], "dividend"] = 0.0
    _, report = audit(t.drop(utc("2004-06-11")), y, e)                           # the invented funds trade that day
    c = report.counts["EWJ"]
    assert c["payments that differ"] == 3 and c["rows on closed days, Yahoo"] == 1 and c["rows on closed days, Tiingo"] == 0
    assert report.no_payment_years == [f"EWJ {year}"]


# --- The programs ---------------------------------------------------------------------------------------------
@pytest.fixture
def lab(monkeypatch, tmp_path):
    net = tw.Net()
    monkeypatch.setattr(dl, "new_session", lambda: net)
    monkeypatch.setattr(dl, "PAUSE_S", 0)
    monkeypatch.setattr(rpm, "check_repo", lambda *a: "x")
    (tmp_path / ".env").write_text("TIINGO_API_KEY=secret123\n")
    monkeypatch.setattr(dl, "ENV", tmp_path / ".env")
    monkeypatch.setattr(dl, "DATA", tmp_path / "data" / "phase9_27")
    monkeypatch.setattr(ra, "DATA", tmp_path / "data" / "phase9_27")
    monkeypatch.setattr(dr, "DATA", tmp_path / "data" / "phase9_rate")
    monkeypatch.setattr(ra, "RATE", tmp_path / "data" / "phase9_rate")
    monkeypatch.setattr(ra, "OUT", tmp_path / "audit")
    monkeypatch.setattr(ra, "AUDITED", tmp_path / "data" / "phase9_27_audited")
    return net, tmp_path, monkeypatch


def rates(last="2026-06-30"):
    days = pd.date_range("2003-01-02", last, freq="B")
    r = pd.Series(np.linspace(1, 5, len(days)), index=days)
    r[days > "2025-11-30"] = 19.777
    return r


def test_the_rate(lab, capsys):
    _, folder, mp = lab
    mp.setattr(dr, "get", lambda url: tv.zipped(tv.board(rates(), name=dr.SERIES)))
    assert dr.main([]) == 0 and not dr.DATA.exists()
    assert dr.main(["--launch", *HEAD]) == 0
    rate, record = dr.read_rate(dr.DATA)
    assert rate.index[-1] == utc("2025-11-28") and np.array_equal(rate, rates()[:"2025-11-30"]) and record["series"] == "RIFLGFCM03_N.B"
    text = "".join(x.read_text() for x in dr.DATA.iterdir()) + capsys.readouterr().out
    assert "19.777" not in text and "2025-12" not in "".join(x.read_text() for x in dr.DATA.glob("*.csv"))
    assert len(basket.cash_returns(rate, DAYS)) == len(DAYS) - 1
    with pytest.raises(rpm.RunRefused):
        dr.main(["--launch", *HEAD])
    for bad in (tv.board(rates()), tv.board(rates() * 10, name=dr.SERIES)):
        with pytest.raises(ValueError):
            dr.rate_table(tv.zipped(bad))


def test_the_whole_audit(lab, capsys):
    net, folder, mp = lab
    mp.setattr(dr, "get", lambda url: tv.zipped(tv.board(rates(), name=dr.SERIES)))
    dl.main(["--launch", *HEAD])
    dr.main(["--launch", *HEAD])
    capsys.readouterr()
    assert ra.main(HEAD) == 0
    assert capsys.readouterr().out == "passes: True; stops 0, gross 0, big moves 0, filled 0\n"
    run = json.loads((folder / "audit" / "run.json").read_text())
    assert run["passes"] is True and sorted(run["audited_files"]) == sorted(p.name for p in ra.AUDITED.iterdir()) and len(run["audited_files"]) == 6
    closes = pd.read_csv(ra.AUDITED / "tiingo_closes.csv", index_col=0)
    assert closes.shape == (5599, 16) and list(closes.columns) == list(ws.FUNDS)
    assert pd.read_csv(ra.AUDITED / "yahoo_opens.csv", index_col=0).shape == (267, 16) and pd.read_csv(ra.AUDITED / "yahoo_months.csv", index_col=0).shape == (356, 16)
    report = (folder / "audit" / "report.md").read_text()
    shown = {f"{closes[f].iloc[i]:.2f}" for f in ws.FUNDS for i in (0, 100, -1)}
    assert "It passes." in report and not any(x in report for x in shown) and "secret123" not in report
    with pytest.raises(rpm.RunRefused):
        ra.main(HEAD)


def test_an_audit_that_stops_leaves_no_prices(lab, capsys):
    net, folder, mp = lab
    mp.setattr(dr, "get", lambda url: tv.zipped(tv.board(rates("2025-06-30"), name=dr.SERIES)))
    net.change[("prices", "EWK")] = lambda b: [r for r in b if r["date"][:10] not in ("2010-05-04", "2010-05-05")]
    dl.main(["--launch", *HEAD])
    dr.main(["--launch", *HEAD])
    assert ra.main(HEAD) == 1 and not ra.AUDITED.exists()
    report = (folder / "audit" / "report.md").read_text()
    assert "It does not pass yet." in report and "Tiingo EWK: the close of 2010-05-05 cannot" in report and "- rate: the last value is more than" in report
    assert json.loads((folder / "audit" / "run.json").read_text())["audited_files"] == {}


def test_changed_files_are_refused(lab):
    _, folder, mp = lab
    mp.setattr(dr, "get", lambda url: tv.zipped(tv.board(rates(), name=dr.SERIES)))
    dl.main(["--launch", *HEAD])
    dr.main(["--launch", *HEAD])
    (dr.DATA / dr.FILE).write_bytes(b"day,rate\n2003-01-02,1\n")
    assert ra.main(HEAD) == 2 and not ra.OUT.exists()
