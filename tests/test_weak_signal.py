"""Tests of the signal, the download and the count of 2-7. Invented data only; nothing here uses the network."""

import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import weak_signal as ws
from src.data import funds as fd
from src.fund_audit import END, expected_sessions

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import download_phase9_27 as dl  # noqa: E402
import run_phase9_27_count as rc  # noqa: E402
import run_power_map as rpm  # noqa: E402

SESSIONS = expected_sessions(pd.Timestamp("1996-03-12", tz="UTC"), END)
MONTHS = pd.period_range(ws.BASE, ws.LAST_DECISION, freq="M")
HEAD = ["--expected-head", "0" * 40]
LATE_PRICE = 98765.4321


def month(text):
    return pd.Period(text, "M")


def values(seed=1, spread=0.05):
    steps = np.random.default_rng(seed).normal(0.004, spread, (len(MONTHS), len(ws.FUNDS)))
    return pd.DataFrame(100 * np.exp(steps.cumsum(axis=0)), index=MONTHS, columns=list(ws.FUNDS))


def fund_table(seed):
    """Rows as Tiingo gives them: raw closes, dividends on each December and a split of 1 for 4 in 2016 for odd seeds; and the total value behind."""
    rng = np.random.default_rng(seed)
    total = pd.Series(60 * np.exp(rng.normal(0.0004, 0.008, len(SESSIONS)).cumsum()), index=SESSIONS)
    dividend, split = pd.Series(0.0, index=SESSIONS), pd.Series(1.0, index=SESSIONS)
    for y in range(1996, 2025):
        dividend[SESSIONS[(SESSIONS.year == y) & (SESSIONS.month == 12)][10]] = 0.1
    if seed % 2:
        split[pd.Timestamp("2016-11-07", tz="UTC")] = 0.25
    step, close = total.to_numpy()[1:] / total.to_numpy()[:-1], [60.0]
    for g, d, s in zip(step, dividend.to_numpy()[1:], split.to_numpy()[1:]):
        close.append((close[-1] / s - d) * g)                                    # A3: C = R x (previous / s - D)
    close = pd.Series(close, index=SESSIONS)
    return pd.DataFrame({"open": close, "high": close, "low": close, "close": close, "volume": 1000.0, "dividend": dividend, "split": split}), total


def yahoo_side(table):
    """The same fund in the units of today."""
    later = table["split"][::-1].cumprod()[::-1] / table["split"]
    y = table[["open", "high", "low", "close", "volume"]].copy()
    y[["open", "high", "low", "close"]] = y[["open", "high", "low", "close"]].div(later, axis=0)
    odd = table[(table["dividend"] > 0) | (table["split"] != 1)]
    return y, {d: (odd["dividend"][d] / later[d], odd["split"][d]) for d in odd.index}


def test_the_numbers_of_the_note():
    assert len(ws.FUNDS) == 16 and list(ws.FUNDS) == sorted(ws.FUNDS) and (ws.LOOK, ws.PARTS, ws.PICKS) == (54, 36, 5)
    assert (str(ws.BASE), str(ws.FIRST_DECISION), str(ws.LAST_DECISION), str(ws.FIRST_GRADED)) == ("1996-04", "2000-10", "2025-10", "2003-09")
    assert (ws.LATE_CLOSE, ws.RETURN_TOL, ws.MAX_DIFFERENT, ws.MIN_CHANGES) == (3, 0.005, 0.05, 30)
    assert ws.BASE + ws.LOOK == ws.FIRST_DECISION and ws.FIRST_DECISION + ws.PARTS == ws.FIRST_GRADED + 1


def test_the_signal_by_a_slow_second_way():
    v = values()
    position, sets = ws.held(v), []
    assert len(position) == 267 and str(position.index[-1]) == "2025-11"
    for m in position.index:
        now = set()
        for back in range(1, 37):                                                # the parts bought in m - 35 to m
            d = m - back
            if d < month("2000-10"):                                             # the first part is not known
                continue
            past = {f: v.loc[d, f] / v.loc[d - 54, f] for f in ws.FUNDS}
            now |= set(sorted(past, key=lambda f: (past[f], f))[:5])
        assert now == set(position.columns[position.loc[m]])
        sets.append(now)
    seen = set()
    for first in itertools.combinations(ws.FUNDS, 5):                            # with every first part that could be
        real = [sets[0] | set(first)] + sets[1:]
        seen.add(1 + sum(a != b for a, b in zip(real, real[1:])))
    assert ws.changes(position) == (min(seen), max(seen)) and max(seen) == min(seen) + 1 and 5 < min(seen) < 267


def test_the_signal_does_not_know_the_future():
    v = values()
    late = v.copy()
    late.loc["2010-07":] = values(9).loc["2010-07":]
    a, b = ws.held(v), ws.held(late)
    assert a[:"2010-07"].equals(b[:"2010-07"]) and not a.equals(b)               # July trades with the close of June


def test_ties_and_the_first_month():
    flat = pd.DataFrame(1.0, index=MONTHS, columns=list(ws.FUNDS))
    p = ws.held(flat)
    assert list(p.columns[p.iloc[0]]) == ["EWA", "EWC", "EWD", "EWG", "EWH"] and ws.changes(p) == (1, 2)
    with pytest.raises(ws.DataStopped):
        ws.held(flat[sorted(flat.columns, reverse=True)])
    with pytest.raises(ws.DataStopped):
        ws.held(flat.iloc[1:])


def test_the_second_month_is_never_counted_and_the_third_is():
    p = pd.DataFrame(False, index=pd.period_range("2003-09", "2025-11", freq="M"), columns=list(ws.FUNDS))
    p["EWA"] = True
    for first, want in (("2003-10", (1, 2)), ("2003-11", (2, 3)), ("2025-11", (2, 3))):
        q = p.copy()
        q.loc[first:, "SPY"] = True
        assert ws.changes(q) == want


def test_the_first_count_is_not_written_over():
    assert rc.OUT.name == "phase-9-2-7-count-2"


def test_a_part_lives_36_months():
    v = pd.DataFrame(np.tile(np.exp(0.01 * np.arange(16)), (len(MONTHS), 1)) ** np.arange(len(MONTHS))[:, None], index=MONTHS, columns=list(ws.FUNDS))
    v.loc["2010-01", "SPY"] *= 1e-9                                              # it is the weakest at the end of that one month only
    p = ws.held(v)["SPY"]                                                        # and 54 months later that close is a base, which makes it strong
    assert [str(p.index[p][0]), str(p.index[p][-1]), int(p.sum())] == ["2010-02", "2013-01", 36]


@pytest.mark.parametrize("seed", [1, 2])
def test_dividends_and_splits_give_the_total_value_in_both_sources(seed):
    table, total = fund_table(seed)
    ends = total.groupby(total.index.tz_localize(None).to_period("M")).last().loc[ws.BASE:ws.LAST_DECISION]
    want = (ends / ends.iloc[0]).to_numpy()
    a = ws.from_tiingo(table, "X")
    b = ws.from_yahoo(*yahoo_side(table), "X")
    assert a.index.equals(MONTHS) and np.allclose(a / a.iloc[0], want) and np.allclose(b / b.iloc[0], want)


def test_a_split_of_yahoo_is_never_applied_again():
    y, _ = yahoo_side(fund_table(2)[0])
    day = SESSIONS[3000]
    assert ws.from_yahoo(y, {day: (0.1, 0.25)}, "X").equals(ws.from_yahoo(y, {day: (0.1, 1.0)}, "X"))


def test_the_last_close_of_a_month():
    table, _ = fund_table(2)
    ends = [d for d in SESSIONS if (d.year, d.month) == (2005, 6)]
    early = table.drop(ends[-3:])
    ratio = ws.from_tiingo(early, "X")["2005-06"] / ws.from_tiingo(table, "X")["2005-06"]
    assert ratio == pytest.approx(table["close"][ends[-4]] / table["close"][ends[-1]]) and ratio != 1
    with pytest.raises(ws.DataStopped, match="2005-06"):
        ws.from_tiingo(table.drop(ends[-4:]), "X")
    with pytest.raises(ws.DataStopped, match="of 1996-04, 1996-05$"):
        ws.from_tiingo(table[table.index >= "1996-06-03"], "X")
    assert ws.from_tiingo(table[table.index >= "1996-04-01"], "X").index[0] == month("1996-04")  # as the main source came
    broken = table.copy()
    broken.loc[ends[-1], "close"] = np.nan                                       # it is not a close: the one before is used
    assert np.isfinite(ws.from_tiingo(broken, "X")["2005-06"])
    broken.loc[ends[3], "dividend"] = -1.0
    with pytest.raises(ws.DataStopped, match="1 days"):
        ws.from_tiingo(broken, "X")
    huge = table.copy()
    huge.loc[ends[3], "dividend"] = 1e6
    with pytest.raises(ws.DataStopped, match="not possible"):
        ws.from_tiingo(huge, "X")
    with pytest.raises(ws.DataStopped, match="order"):
        ws.from_tiingo(table.iloc[::-1], "X")


def test_the_outcomes():
    assert ws.outcome((28, 29), (12, 13), 0.0) == "not evaluable" and ws.outcome((30, 31), (55, 56), 0.05) == "30 or more"
    for a, b in (((30, 31), (28, 29)), ((28, 29), (30, 31)), ((29, 30), (29, 30)), ((29, 30), (12, 13)), ((40, 41), (29, 30))):
        assert ws.outcome(a, b, 0.0) == "whole audit first: the numbers are on both sides of 30"
    assert ws.outcome((9, 10), (9, 10), 0.051) == ws.outcome((50, 51), (50, 51), 0.051) == "whole audit first: the sources differ too much"


def test_both_sources_are_counted_and_compared():
    v = values()
    same = ws.run(v, v)
    assert same.main == same.witness == ws.changes(ws.held(v)) and same.months_that_differ == same.funds_with_a_difference == 0
    assert (same.first_month, same.last_month, same.months, same.months_compared) == ("2003-09", "2025-11", 267, 354 * 16)
    other = v.copy()
    other.loc["2004-05":, "EWJ"] *= 1.006                                        # one month of one fund, over half a point
    other.loc["2004-05":, "EWK"] *= 1.004                                        # under it
    got = ws.run(v, other)
    assert (got.months_that_differ, got.funds_with_a_difference) == (1, 1)
    far = ws.run(v, values(7))
    assert far.witness == ws.changes(ws.held(values(7))) != far.main and far.outcome.endswith("too much")


# --- Download and count, with a false network ----------------------------------------------------------------
class Answer:
    status_code = 200

    def __init__(self, body):
        self.body = body

    def json(self):
        return self.body


class Net:
    def __init__(self):
        self.asked, self.change = [], {}

    def get(self, url, params, headers, timeout, allow_redirects):
        fund = url.split("/")[-2] if url.endswith("/prices") else url.split("/")[-1]
        self.asked.append((url, params))
        table, _ = fund_table(ws.FUNDS.index(fund))
        kind = "yahoo" if "yahoo" in url else "prices" if url.endswith("/prices") else "card"
        if kind == "card":
            return Answer({"ticker": fund, "name": f"fund {fund}", "endDate": "2026-12-29"})
        if kind == "prices":
            body = [{"date": f"{d:%Y-%m-%d}T00:00:00.000Z", "open": c, "high": c, "low": c, "close": c, "volume": 1000, "divCash": x, "splitFactor": s, "adjClose": c}
                    for d, c, x, s in zip(table.index, table["close"], table["dividend"], table["split"])]
        else:
            y, events = yahoo_side(table)

            def at(d):
                return int(pd.Timestamp(f"{d:%Y-%m-%d} 09:30", tz="America/New_York").timestamp())
            body = {"chart": {"result": [{
                "meta": {"symbol": fund, "currency": "USD", "regularMarketPrice": LATE_PRICE}, "timestamp": [at(d) for d in y.index],
                "events": {"dividends": {str(at(d)): {"amount": v, "date": at(d)} for d, (v, _) in events.items() if v},
                           "splits": {str(at(d)): {"date": at(d), "numerator": s, "denominator": 1.0} for d, (_, s) in events.items() if s != 1}},
                "indicators": {"quote": [{c: y[c].tolist() for c in ("open", "high", "low", "close", "volume")}], "adjclose": [{"adjclose": [LATE_PRICE] * len(y)}]}}]}}
        return Answer(self.change.get((kind, fund), lambda b: b)(body))


@pytest.fixture
def net(monkeypatch, tmp_path):
    n = Net()
    monkeypatch.setattr(dl, "new_session", lambda: n)
    monkeypatch.setattr(dl, "PAUSE_S", 0)
    monkeypatch.setattr(rpm, "check_repo", lambda *a: "x")
    (tmp_path / ".env").write_text("TIINGO_API_KEY=secret123\n")
    monkeypatch.setattr(dl, "ENV", tmp_path / ".env")
    for module in (dl, rc):
        monkeypatch.setattr(module, "DATA", tmp_path / "data" / "phase9_27")
    monkeypatch.setattr(rc, "OUT", tmp_path / "out")
    return n


def test_the_download_and_the_count(net, tmp_path, capsys, monkeypatch):
    assert dl.main([]) == 0 and net.asked == []                                  # without --launch, nothing
    assert dl.main(["--launch", *HEAD]) == 0
    assert len(net.asked) == 48 and {p["startDate"] for u, p in net.asked if u.endswith("/prices")} == {"1996-03-01"}
    assert {p["endDate"] for u, p in net.asked if u.endswith("/prices")} == {"2025-11-30"}
    assert len({(p["period1"], p["period2"]) for u, p in net.asked if "yahoo" in u}) == 1
    assert all(p["period1"] == int(ws.START.timestamp()) and p["period2"] == int(END.timestamp()) for u, p in net.asked if "yahoo" in u)
    everything = "".join(x.read_text() for x in dl.DATA.iterdir()) + capsys.readouterr().out
    assert str(LATE_PRICE) not in everything and "secret123" not in everything and "2026-12-29" not in everything and len(list(dl.DATA.iterdir())) == 49
    with pytest.raises(rpm.RunRefused):
        dl.main(["--launch", *HEAD])
    assert rc.main(HEAD) == 0
    saved = json.loads((tmp_path / "out" / "count.json").read_text())
    assert set(saved) == {"idea", "what", "commit", "started_utc", "finished_utc", "download", "stopped", "count", "versions"} and saved["stopped"] is None
    assert set(saved["count"]) == {"main", "witness", "outcome", "first_month", "last_month", "months", "months_that_differ", "months_compared", "funds_with_a_difference"}
    want = ws.changes(ws.held(pd.DataFrame({f: ws.from_tiingo(fund_table(i)[0], f) for i, f in enumerate(ws.FUNDS)})))
    c = saved["count"]
    assert c["main"] == c["witness"] == list(want) and c["months_that_differ"] == 0
    assert capsys.readouterr().out == (f"months with a change, of 267: Tiingo {want[0]} or {want[1]}, Yahoo {want[0]} or {want[1]}; {c['outcome']}\n"
                                       "monthly returns that differ by more than 0.5 points: 0 of 5664\n")
    with pytest.raises(rpm.RunRefused):
        rc.main(HEAD)
    (dl.DATA / "yahoo_EWJ.csv").write_bytes(b"other")
    monkeypatch.setattr(rc, "OUT", tmp_path / "out2")
    assert rc.main(HEAD) == 1
    assert json.loads((tmp_path / "out2" / "count.json").read_text())["count"] is None


@pytest.mark.parametrize("where, change", [
    (("prices", "SPY"), lambda b: b + [b[-1] | {"date": "2025-12-01T00:00:00.000Z", "close": LATE_PRICE}]),
    (("prices", "SPY"), lambda b: [b[0] | {"date": "1996-02-29T00:00:00.000Z"}] + b),
    (("card", "EWK"), lambda b: b | {"ticker": "OTHER"}),
    (("yahoo", "EWU"), lambda b: {"chart": {"result": [b["chart"]["result"][0] | {"meta": {"symbol": "EWU", "currency": "GBP"}}]}}),
    (("prices", "EWA"), lambda b: []),
    (("prices", "EWJ"), lambda b: b[-300:]),
    (("prices", "EWJ"), lambda b: [r | {"close": 0.0} if i % 19 == 0 else r for i, r in enumerate(b)]),
    (("prices", "EWJ"), lambda b: [r | {"divCash": 0.0} for r in b]),
    (("yahoo", "EWJ"), lambda b: {"chart": {"result": [b["chart"]["result"][0] | {"events": {}}]}})])
def test_a_bad_answer_saves_nothing(net, capsys, where, change):
    if where[0] == "card":
        real = net.get
        net.get = lambda url, **k: Answer({"ticker": "OTHER", "name": "x"}) if url.endswith("/EWK") and "tiingo" in url else real(url, **k)
    net.change[where] = change
    assert dl.main(["--launch", *HEAD]) == 1
    out = capsys.readouterr().out
    assert "nothing was saved" in out and str(LATE_PRICE) not in out and not dl.DATA.exists()


def test_an_incomplete_answer_says_everything_that_is_missing(net, capsys):
    net.change[("prices", "EWJ")] = lambda b: [r | {"divCash": 0.0} for r in b[-300:]]
    net.change[("yahoo", "SPY")] = lambda b: {"chart": {"result": [b["chart"]["result"][0] | {"events": {}}]}}
    assert dl.main(["--launch", *HEAD]) == 1 and len(net.asked) == 48 and not dl.DATA.exists()
    assert ("incomplete answer: Tiingo EWJ: few sessions (300 of 7483); Tiingo EWJ: no dividend (0 of 1); Yahoo SPY: no dividend (0 of 1)"
            in capsys.readouterr().out)
    net.change = {("prices", "EWJ"): lambda b: [r | {"close": 0.0} if i % 21 == 0 else r for i, r in enumerate(b)]}
    assert dl.main(["--launch", *HEAD]) == 0                                     # 4.8 % without a close is enough, and it can be launched again


def test_a_disk_that_fails_leaves_nothing(net, monkeypatch):
    real, n = Path.write_bytes, []

    def fail(self, raw):
        n.append(self)
        assert ".partial" in str(self.parent)
        if len(n) == 20:
            raise OSError("full")
        return real(self, raw)
    monkeypatch.setattr(Path, "write_bytes", fail)
    with pytest.raises(OSError):
        dl.main(["--launch", *HEAD])
    assert not dl.DATA.exists() and list(dl.DATA.parent.iterdir()) == []


def test_the_window_of_phase_8_is_still_the_default(net):
    with pytest.raises(fd.FundsError, match="before 2006-01-01"):
        fd.fetch_tiingo_prices(net, "SPY", "k")
    assert net.asked[-1][1]["startDate"] == "2006-01-01"


@pytest.mark.parametrize("funds", [("EWJ",), ("EWJ", "SPY")])
def test_a_count_that_stops_says_every_month_that_is_missing(net, capsys, funds):
    for kind in funds:
        net.change[("prices", kind)] = lambda b: [r for r in b if not r["date"].startswith("2001-08")]
    dl.main(["--launch", *HEAD])
    assert rc.main(HEAD) == 1
    assert "stopped: '" + "; ".join(f"Tiingo {f}: no close in the last 4 sessions of 2001-08" for f in funds) + "'" in capsys.readouterr().out


def test_the_count_says_no_market_and_no_month(net, tmp_path):
    dl.main(["--launch", *HEAD])
    rc.main(HEAD)
    count = json.loads((tmp_path / "out" / "count.json").read_text())["count"]
    assert not any(f in json.dumps(count) for f in ws.FUNDS) and [k for k, v in count.items() if isinstance(v, (list, dict))] == ["main", "witness"]
