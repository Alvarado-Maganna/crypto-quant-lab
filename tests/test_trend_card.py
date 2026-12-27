"""Tests of ``src/trend_card.py`` and of the two notebooks of card 39 (Phase 8 M4: EK2-EK6).

Invented prices only, on the real calendar of sessions. No test here loads a price file: the loader is named only to check, by
reading the notebooks, how they call it.
"""
import ast
import importlib.metadata as metadata
import inspect
import io
import json
import re
import sys
import warnings
from dataclasses import fields, replace
from pathlib import Path
from types import SimpleNamespace

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pytest  # noqa: E402
from packaging.requirements import Requirement  # noqa: E402  (a dependency of matplotlib and pytest)

from src import basket as bk  # noqa: E402
from src import basket_grade as bg  # noqa: E402
from src import fund_audit as fa  # noqa: E402
from src import seal_check  # noqa: E402
from src import trend_card as tc  # noqa: E402
from src.basket_data import BasketData  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
# Sections 0-5 only: the sealed part. What is written later in sections 6-9 must not change these tests
CARD = (REPO / "experiments" / "39_trend_seven_markets.md").read_text(encoding="utf-8").split("## 6. Variants log")[0]
FUNDS = list(fa.FUNDS)
COUNT_NB, RUN_NB = "39_trend_count", "39_trend_seven_markets"


# =========================================================================================================
# Invented data
# =========================================================================================================

def sources(yahoo, total):
    """Fund x source, with every price of Yahoo in the first fund."""
    table = pd.DataFrame({"tiingo": total, "yahoo": 0}, index=FUNDS)
    table.loc[FUNDS[0]] = [total - yahoo, yahoo]
    return table


DAYS = fa.expected_sessions()[fa.expected_sessions() >= tc.FIRST_SESSION]


def from_returns(r, rng, gap=0.002):
    """The data of seven markets from their daily log returns, one row per session."""
    days, n = DAYS, len(DAYS)
    firsts = fa.month_edges(fa.expected_sessions())[0]
    trades = firsts[firsts >= tc.FIRST_MONTH]
    closes = pd.DataFrame(100 * np.exp(np.cumsum(r, axis=0)), index=days, columns=FUNDS)
    opens = closes.shift(1).loc[trades] * (1 + gap * rng.standard_normal((len(trades), 7)))
    cash = pd.Series(0.02 * (days[1:] - days[:-1]).days.to_numpy() / 365, index=days[1:])
    return BasketData(sessions=days, closes=closes, opens=opens, cash=cash,
                      close_sources=sources(tc.MAX_YAHOO_CLOSES, n), open_sources=sources(tc.YAHOO_OPENS, len(trades)))


def invented(seed=5, moving=True):
    """Seven invented markets on the real sessions. They share calm and turbulent years. Flat prices if not ``moving``."""
    rng = np.random.default_rng(seed)
    n = len(DAYS)
    regime = rng.integers(0, 4, n // 250 + 1).repeat(250)[:n]
    drift, vol = np.array([0.0010, 0.0003, 0.0002, -0.0012])[regime], np.array([0.004, 0.006, 0.012, 0.02])[regime]
    r = drift[:, None] + vol[:, None] * rng.standard_normal((n, 1)) + 0.006 * rng.standard_normal((n, 7))
    return from_returns(r * moving, rng, gap=0.002 * moving)


@pytest.fixture(scope="module")
def data():
    return invented()


@pytest.fixture(scope="module")
def recorded(data):
    return tc.count(data).change_months


@pytest.fixture(scope="module")
def result(data, recorded):
    return tc.grade(data, recorded)


def stops(name):
    return pytest.raises(tc.CheckFailed, match=rf"^check failed: {re.escape(name)}\. No result is shown$")


# =========================================================================================================
# a) The constants are those of the card, read from its text
# =========================================================================================================

def in_card(pattern):
    found = re.findall(pattern, " ".join(CARD.split()))
    assert len(found) == 1, (pattern, found)
    return found[0]


def number(text):
    return int(text.replace(",", ""))


def test_the_call_of_the_card():
    block = CARD.split("## 5c.", 1)[1].split("```python\n", 1)[1].split("```", 1)[0]
    call = ast.parse(block.strip(), mode="eval").body
    assert ast.unparse(call.func) == "grade_basket"
    assert {k.arg: ast.literal_eval(k.value) for k in call.keywords} == {
        "later": tc.LATER, "rate": tc.COST, "n_trials": tc.N_TRIALS, "other_n": tc.OTHER_N, "seed_pass": tc.SEED_PASS,
        "seed_interval": tc.SEED_INTERVAL, "seed_range": tc.SEED_RANGE}


def test_the_constants_of_the_text():
    assert in_card(r"\*\*Seeds:\*\* (\d+) \(bootstrap of \"pass\"\), (\d+) \(interval of 95 %\), (\d+) \(range") == tuple(
        str(s) for s in (tc.SEED_PASS, tc.SEED_INTERVAL, tc.SEED_RANGE))
    assert float(in_card(r"Costs \(ASSUMED\):\*\* ([\d.]+) % per side")) / 100 == pytest.approx(tc.COST, rel=1e-12)
    assert in_card(r"DSR ≥ 0\.80 with N = (\d+) and V") == str(tc.N_TRIALS)
    assert in_card(r"DSR also with N = (\d+), (\d+) and (\d+)\.") == tuple(str(n) for n in tc.OTHER_N)
    assert in_card(r"First session loaded:\*\* (\S+),") == tc.FIRST_SESSION
    assert in_card(r"Graded window:\*\* (\S+) to (\S+):") == (tc.FIRST_MONTH, tc.LAST_MONTH)
    start, months = in_card(r"Later window \(PF0\):\*\* (\S+) to \S+: (\d+) months")
    assert (start, int(months)) == (tc.LATER_START, tc.LATER_MONTHS) and start.startswith(tc.LATER)


def test_what_the_checks_expect_is_what_the_card_says():
    months, sessions = in_card(r"close of 2025-11-28\. (\d+) months, ([\d,]+) sessions")
    assert (number(months), number(sessions)) == (tc.GRADED_MONTHS, tc.GRADED_SESSIONS)
    assert in_card(r"(\d+) circular shifts of the weights") == str(tc.SHIFTS)
    assert in_card(r"(\d+) closes and (\d+) first opens are from Yahoo") == (str(tc.MAX_YAHOO_CLOSES), str(tc.YAHOO_OPENS))


def test_the_records_of_the_audit_are_those_of_the_card():
    rows = re.findall(r"^\| `(experiments/\S+\.json)` \| `([0-9a-f]{64})` \|$", CARD, re.M)
    sealed = json.loads((REPO / "experiments" / "sealed-files.json").read_text(encoding="utf-8"))["whole"]
    assert len(rows) == 2 and all(sealed[path] == sha for path, sha in rows)
    assert len(seal_check.governing_documents(CARD.encode(), "card 39")) == 5


# =========================================================================================================
# b) The count (EK4, EK5)
# =========================================================================================================

def test_the_count_gives_five_things_and_no_more(data):
    shown = tc.count(data)
    held = bk.trend_signal(data.closes, data.cash, data.sessions, "2007-03")
    changes = sum(tuple(a) != tuple(b) for a, b in zip([[False] * 7, *held.to_numpy()[:-1].tolist()], held.to_numpy().tolist()))
    assert shown._asdict() == {"graded_months": 225, "graded_sessions": 4719, "years": pytest.approx(18.76, abs=0.005),
                               "change_months": changes, "enough": True}
    assert [type(x) for x in shown] == [int, int, float, int, bool]


LINES = (r"graded months: \d+", r"graded sessions: \d+", r"years: \d+\.\d\d", r"months with a change: \d+",
         r"PF8 met \(at least 10 years and 30 months with a change\): (yes|no: not evaluable \(not run — N5 by design\))")


@pytest.mark.parametrize("moving", [True, False])
def test_the_lines_name_no_fund_month_weight_or_price(moving):
    lines = tc.count_lines(tc.count(invented(moving=moving)))
    assert len(lines) == len(LINES) and all(re.fullmatch(p, x) for p, x in zip(LINES, lines)), lines
    assert not any(f in " ".join(lines) for f in FUNDS)


def test_the_count_uses_neither_the_cap_nor_the_opens(data, monkeypatch):
    expected = tc.count(data)

    def no(*args, **kwargs):
        raise AssertionError("not in the count")
    for module, name in ((bk, "volatility_cap"), (bk, "run_account"), (bg, "grade_basket")):
        monkeypatch.setattr(module, name, no)
    assert tc.count(replace(data, opens=None, open_sources=None, close_sources=None)) == expected


def test_a_short_count_is_not_run():
    flat = invented(moving=False)                                    # flat prices never beat cash: no change at all
    shown = tc.count(flat)
    assert (shown.change_months, shown.enough) == (0, False)
    label = tc.short_label(shown)
    assert label == bg.label_not_run(bk.Count(change_months=0, years=shown.years, enough=False))
    assert (label.label, label.verdict, label.run_status) == ("not evaluable", None, "not run — N5 by design")
    with stops("minimum sample"):
        tc.grade(flat, 0)


def test_a_count_that_is_enough_has_no_short_label(data):
    with pytest.raises(ValueError, match="meets the minimums"):
        tc.short_label(tc.count(data))


def test_the_count_is_read_from_the_card():
    line = "**Count before the run:** 87 months with a change; 225 graded months.\n"
    assert tc.recorded_count("## 6. Variants log\n\n" + line) == 87
    assert tc.recorded_count(("x\n" + line).replace("\n", "\r\n")) == 87
    for text in ("**Count before the run:** pending.\n", line + line, "", line.replace("87", "about 87")):
        with pytest.raises(ValueError, match="exactly one line"):
            tc.recorded_count(text)


# =========================================================================================================
# c) The grade and the four checks of EK6
# =========================================================================================================

def test_the_grade_is_that_of_the_card(data, recorded, result):
    """Against a call written here with the numbers of the card."""
    held = bk.trend_signal(data.closes, data.cash, data.sessions, "2007-03")
    cap = bk.volatility_cap(data.closes, data.cash, data.sessions, held)
    assert (cap.factor < 1).any()                                    # the cap does something, so leaving it out shows
    direct = bg.grade_basket(data.closes, data.opens, data.cash, data.sessions, held, cap.weights, later="2013-01",
                             rate=0.0034, n_trials=19, other_n=(21, 22, 26), seed_pass=39, seed_interval=139, seed_range=239)
    assert result.measured == direct.measured and result.label == direct.label and result.dsr_by_n == direct.dsr_by_n
    assert result.metrics == direct.metrics and result.equal_risk == direct.equal_risk
    assert result.accounts["rule"].balances.equals(direct.accounts["rule"].balances)
    assert np.array_equal(result.drawdown_range.depths, direct.drawdown_range.depths)
    assert result.measured.change_months == recorded >= 30


def shorter(account, months=0, sessions=0):
    return replace(account, paid=account.paid.iloc[months:], returns=account.returns.iloc[sessions:])


BROKEN = {
    "graded months": lambda g: {"accounts": {**g.accounts, "rule": shorter(g.accounts["rule"], months=1)}},
    "graded sessions": lambda g: {"accounts": {**g.accounts, "rule": shorter(g.accounts["rule"], sessions=1)}},
    "months of the later window": lambda g: {"later_start": pd.Timestamp("2013-02-01", tz="UTC")},
    "shifts": lambda g: {"shift_sharpes": g.shift_sharpes.iloc[1:]},
    "cost": lambda g: {"rate": 0.0029},
    "seeds": lambda g: {"seed_pass": 40},
    "seeds ": lambda g: {"seed_interval": 140},
    "seeds  ": lambda g: {"seed_range": 240},
    "first and last graded month": lambda g: {"first_month": pd.Period("2007-04", "M")},
    "first and last graded month ": lambda g: {"last_month": pd.Period("2025-10", "M")},
    "start of the later window": lambda g: {"later_start": pd.Timestamp("2013-01-01", tz="UTC")},
    "N of the DSR": lambda g: {"n_trials": 18},
    "N of the DSR ": lambda g: {"dsr_by_n": {19: 0.5, 21: 0.5}},
    "weights with the cap": lambda g: {"weights_are_capped": False},
}


@pytest.mark.parametrize("name", BROKEN)
def test_a_grade_that_is_not_that_of_the_card_stops(name, data, recorded, result, monkeypatch):
    broken = replace(result, **BROKEN[name](result))
    monkeypatch.setattr(bg, "grade_basket", lambda *args, **kwargs: broken)
    with stops(name.strip()):
        tc.grade(data, recorded)


def test_the_same_path_with_the_good_grade_passes(data, recorded, result, monkeypatch):
    monkeypatch.setattr(bg, "grade_basket", lambda *args, **kwargs: result)
    assert tc.grade(data, recorded) is result


@pytest.mark.parametrize("name, change", [
    ("first opens from Yahoo", lambda d: {"open_sources": sources(18, 225)}),
    ("first opens from Yahoo", lambda d: {"open_sources": sources(20, 225)}),
    ("closes from Yahoo", lambda d: {"close_sources": sources(127, 4971)})])
def test_other_sources_stop_before_the_grade(name, change, data, recorded, monkeypatch):
    monkeypatch.setattr(bg, "grade_basket", None)                    # calling it would be another error
    with stops(name):
        tc.grade(replace(data, **change(data)), recorded)


def test_fewer_closes_from_yahoo_are_accepted(data, recorded, result, monkeypatch):
    monkeypatch.setattr(bg, "grade_basket", lambda *args, **kwargs: result)
    assert tc.grade(replace(data, close_sources=sources(100, 4971)), recorded) is result


@pytest.mark.parametrize("wrong", [-1, 1, None, "same", 0.0])
def test_another_count_stops_before_the_grade(wrong, data, recorded, monkeypatch):
    monkeypatch.setattr(bg, "grade_basket", None)
    other = recorded + wrong if type(wrong) is int else {None: None, "same": str(recorded), 0.0: float(recorded)}[wrong]
    with stops("count recorded in the card"):
        tc.grade(data, other)


def test_markets_that_are_not_those_of_the_signal_stop(data, recorded):
    held = bk.trend_signal(data.closes, data.cash, data.sessions, "2007-03")
    tc._check_held(data, held, recorded)
    swapped = held.copy()
    swapped.iloc[:, [0, 1]] = held.iloc[:, [1, 0]].to_numpy()        # the same number of changes, other markets
    assert tc._count(swapped, data) == tc._count(held, data)
    with stops("markets held"):
        tc._check_held(data, swapped, recorded)


# =========================================================================================================
# d) What the module may not do, and the two notebooks
# =========================================================================================================

def test_the_module_reads_nothing_and_prints_nothing(data, recorded, result, monkeypatch, capsys):
    source = inspect.getsource(tc)
    assert "load_" + "basket_data" not in source
    called = {ast.unparse(n.func).split(".")[-1] for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Call)}
    assert not called & {"open", "print", "read_text", "read_bytes", "read_parquet", "Path", "getattr", "eval", "exec"}
    monkeypatch.setattr(bg, "grade_basket", lambda *args, **kwargs: result)
    tc.count_lines(tc.count(data)), tc.grade(data, recorded)
    out = capsys.readouterr()
    assert out.out == "" and out.err == ""


def notebook(name):
    return json.loads((REPO / "notebooks" / f"{name}.ipynb").read_text(encoding="utf-8"))


def code_of(name):
    return ["".join(c["source"]) for c in notebook(name)["cells"] if c["cell_type"] == "code"]


def calls(cells):
    """``(cell, call)`` of every call, in order."""
    return [(i, n) for i, text in enumerate(cells) for n in ast.walk(ast.parse(text)) if isinstance(n, ast.Call)]


def test_the_notebooks_are_committed_without_outputs():
    """While the card is a draft. Later each notebook keeps its outputs, and its own seal check refuses a second run."""
    if "- **Status:** draft" not in CARD:
        pytest.skip("the card is no longer a draft: seal_check looks at the outputs before each run")
    for name in (COUNT_NB, RUN_NB):
        code = [c for c in notebook(name)["cells"] if c["cell_type"] == "code"]
        assert code and all(c["outputs"] == [] and c["execution_count"] is None for c in code), name


@pytest.mark.parametrize("name, step", [(COUNT_NB, "tc.count"), (RUN_NB, "tc.grade")])
def test_each_notebook_checks_the_seal_loads_once_and_uses_the_module(name, step):
    cells = code_of(name)
    found = calls(cells)
    where = {}
    for i, n in found:
        where.setdefault(ast.unparse(n.func), []).append((i, n))
    loader = [k for k in where if k.split(".")[-1] == "load_basket_data"]
    assert loader == ["load_basket_data"] and len(where["load_basket_data"]) == 1
    loaded, load = where["load_basket_data"][0]
    assert ast.unparse(load) == "load_basket_data(REPO_ROOT, REPO_ROOT / 'data', tc.FIRST_SESSION)"
    assert "\n".join(cells).count("load_basket_data") == 2           # its import and its call
    # The seal before the data, and one step of the module, in the same cell as the data or later
    assert [i for i, _ in where["seal_check.check_seal"]] == [1] and loaded > 1
    assert ast.unparse(where["seal_check.check_seal"][0][1]) == (
        "seal_check.check_seal(REPO_ROOT, cards=[CARD], notebook=NOTEBOOK)")
    assert len(where[step]) == 1 and where[step][0][0] >= loaded
    assert f'NOTEBOOK = "notebooks/{name}.ipynb"' in cells[0] and 'CARD = "experiments/39_trend_seven_markets.md"' in cells[0]
    # Nothing is computed outside the module, and no price file is opened another way
    names = {k.split(".")[-1] for k in where}
    assert not names & {"trend_signal", "volatility_cap", "run_account", "grade_basket", "count_changes", "read_parquet",
                        "label_and_verdict"}
    assert not {"tc.count", "tc.grade"} - {step} & set(where)
    # No constant of the card is typed again
    typed = {n.value for text in cells for n in ast.walk(ast.parse(text)) if isinstance(n, ast.Constant)}
    assert not {tc.COST, tc.N_TRIALS, *tc.OTHER_N, tc.SEED_PASS, tc.SEED_INTERVAL, tc.SEED_RANGE, tc.LATER, tc.FIRST_MONTH,
                tc.FIRST_SESSION, tc.LATER_START, tc.LAST_MONTH, tc.GRADED_MONTHS, tc.GRADED_SESSIONS} & typed


def test_both_notebooks_make_the_same_seal_check():
    assert code_of(COUNT_NB)[1] == code_of(RUN_NB)[1]


def test_the_count_notebook_shows_only_the_five_lines_after_the_data():
    cells = code_of(COUNT_NB)
    loaded = next(i for i, n in calls(cells) if ast.unparse(n.func) == "load_basket_data")
    shown = [ast.unparse(n) for i, n in calls(cells) if i >= loaded and ast.unparse(n.func) in ("print", "display")]
    assert shown == ["print('\\n'.join(tc.count_lines(shown)))", "print(f'ended {now_utc()} (started {START_STAMP})')"]
    last = [ast.parse(text).body[-1] for text in cells[loaded:]]
    assert all(not isinstance(x, ast.Expr) or isinstance(x.value, ast.Call) for x in last)      # no bare value is displayed


def test_the_run_notebook_shows_nothing_before_the_checks_pass():
    cells = code_of(RUN_NB)
    graded = next(i for i, n in calls(cells) if ast.unparse(n.func) == "tc.grade")
    assert not any(ast.unparse(n.func) in ("print", "display") and "result" in {x.id for x in ast.walk(n) if isinstance(x, ast.Name)}
                   for i, n in calls(cells) if i <= graded)
    logged = [i for i, n in calls(cells) if ast.unparse(n.func) == "log" and "result shown" in ast.unparse(n)]
    assert logged == [graded + 1]                                    # written down before the first number appears


def test_the_run_notebook_shows_no_fund():
    """Not the parts of the accounts that go fund by fund, nor the data loaded."""
    text = "\n".join(code_of(RUN_NB))
    attributes = {n.attr for n in ast.walk(ast.parse(text)) if isinstance(n, ast.Attribute)}
    assert not attributes & {"drifted", "closes", "opens", "weights"}
    assert not any(re.search(rf"\b{f}\b", text) for f in FUNDS)


def test_the_grade_keeps_no_table_by_fund_but_the_drifted_weights():
    """If the grade gains another table, the test above must learn its name."""
    assert {f.name for f in fields(bk.Account)} == {"balances", "returns", "excess", "paid", "drifted", "costs"}


def test_an_attempt_of_the_count_is_a_start_line():
    """The line "counts shown" of an earlier seal also names its attempt, and it is not one more."""
    line = next(x for x in code_of(COUNT_NB)[2].splitlines() if x.startswith("ATTEMPT = "))
    start = "2026-01-01 00:00:00 UTC | attempt {} | HEAD " + "a" * 40 + " | seal 1 " + "b" * 40 + "\n"
    shown = "2026-01-01 00:00:09 UTC | counts shown | seal 1 | attempt 2\n"
    for history, expected in (("", 1), (start.format(1), 2), (start.format(1) + start.format(2) + shown, 3)):
        space = {"re": re, "history": history}
        exec(line, space)
        assert space["ATTEMPT"] == expected


# =========================================================================================================
# e) The cells that show the result work with very different results
# =========================================================================================================

def world(kind):
    """Daily log returns of seven invented markets."""
    n, rng = len(DAYS), np.random.default_rng(3939)
    noise, common = rng.standard_normal((n, 7)), rng.standard_normal((n, 1))
    if kind == "common":
        return invented()
    if kind == "calm rise":
        r = 0.0006 + 0.001 * noise
    elif kind == "fall":                                             # it rises, breaks in one day and never comes back
        r = np.where(np.arange(n)[:, None] < 1500, 0.0006, -0.0004) + 0.003 * noise
        r[1500] = np.log(0.5)
    elif kind == "wild":
        r = 0.0004 + 0.05 * common + 0.03 * noise
    elif kind == "crashes":                                          # three crashes, and no time to recover from the last one
        r = 0.0012 + 0.002 * noise
        r[[1000, 2700, 4700]] = np.log(0.55)
    else:                                                            # "flat": never held, no Sharpe ratio is defined
        r = 0 * noise
    return from_returns(r, rng, gap=0 if kind == "flat" else 0.002)


def packages_of_the_requirements():
    """Every package of ``requirements.txt`` and what those need on this machine, without optional extras."""
    todo = [Requirement(x.split("#")[0]) for x in (REPO / "requirements.txt").read_text(encoding="utf-8").splitlines()
            if x.split("#")[0].strip()]
    done = set()
    while todo:
        name = re.sub(r"[-_.]+", "-", todo.pop().name).lower()
        if name in done:
            continue
        done.add(name)
        todo += [r for r in map(Requirement, metadata.requires(name) or []) if not r.marker or r.marker.evaluate({"extra": ""})]
    return done


@pytest.fixture
def only_requirements(monkeypatch):
    """Importing a package that ``requirements.txt`` does not bring fails, even if it is installed here."""
    allowed = packages_of_the_requirements()
    for module, owners in metadata.packages_distributions().items():
        if not {re.sub(r"[-_.]+", "-", o).lower() for o in owners} & allowed:
            monkeypatch.setitem(sys.modules, module, None)
    monkeypatch.setitem(sys.modules, "jinja2", None)                 # what broke the first rehearsal


def show_everything(result, capsys):
    """Runs, as they are written, the cells after the one that grades. Returns ``(text and tables shown, figures drawn)``."""
    cells = code_of(RUN_NB)
    graded = next(i for i, n in calls(cells) if ast.unparse(n.func) == "tc.grade")
    tables, figures, logged = [], [], []

    def display(x):
        tables.extend([repr(x), x._repr_html_()])                    # the two forms that the notebook keeps

    def show():
        fig = plt.gcf()
        fig.savefig(io.BytesIO(), format="png")
        figures.append([t.get_text() for t in fig.findobj(matplotlib.text.Text)])
        plt.close(fig)
    space = {"result": result, "display": display, "log": logged.append, "ATTEMPT": 1, "HEAD": "a" * 40, "pd": pd, "np": np,
             "plt": SimpleNamespace(**{**vars(plt), "show": show}), "now_utc": lambda: "now", "START_STAMP": "before"}
    capsys.readouterr()
    with warnings.catch_warnings():
        warnings.simplefilter("error")                               # a warning would also be kept in the notebook
        for text in cells[graded + 1:]:
            exec(compile(text, "<cell of the run notebook>", "exec"), space)
    assert logged == [f"result shown | attempt 1 | HEAD {'a' * 40}"]
    return "\n".join([capsys.readouterr().out, *tables, *(" ".join(f) for f in figures)]), figures


WORLDS = {                                                           # what makes each one different from the others
    "common": lambda g: g.label.label == "pass" and g.measured.change_months >= 30,
    "calm rise": lambda g: g.alarm == [] and g.metrics["rule"]["max_drawdown"] < 0.02 and g.label.verdict == "inconclusive",
    "fall": lambda g: len(g.alarm) == 1 and not g.metrics["rule"]["recovered"],
    "wild": lambda g: g.metrics["basket"]["max_drawdown"] > 0.8 and g.metrics["rule"]["mean_total_weight"] < 0.2,
    "crashes": lambda g: len(g.alarm) == 3 and not g.metrics["rule"]["recovered"],
    "flat": lambda g: np.isnan(g.measured.sharpe_rule) and g.label.mixed is None and g.undefined_shifts == tc.SHIFTS,
}


@pytest.mark.parametrize("kind", WORLDS)
def test_the_cells_that_show_the_result_never_fail(kind, only_requirements, capsys):
    """A failure after "result shown" stops everything (EK8). The grade is called as in the module, without its checks, because
    some of these markets change too little to be run."""
    data = world(kind)
    held = tc._held(data)
    weights = bk.volatility_cap(data.closes, data.cash, data.sessions, held).weights
    got = bg.grade_basket(data.closes, data.opens, data.cash, data.sessions, held, weights, later=tc.LATER, rate=tc.COST,
                          n_trials=tc.N_TRIALS, other_n=tc.OTHER_N, seed_pass=tc.SEED_PASS, seed_interval=tc.SEED_INTERVAL,
                          seed_range=tc.SEED_RANGE)
    assert WORLDS[kind](got), (kind, got.label, got.alarm, got.metrics["rule"], got.metrics["basket"]["max_drawdown"])
    text, figures = show_everything(got, capsys)
    assert got.label.text in text and len(figures) == 1 and all(f"{d:%Y-%m-%d}" in text for d in got.alarm)
    assert not any(re.search(rf"\b{f}\b", text) for f in FUNDS)
