"""Tests of ``src/trend_card.py`` and of the two notebooks of card 39 (Phase 8 M4: EK2-EK6).

Invented prices only, on the real calendar of sessions. No test here loads a price file: the loader is named only to check, by
reading the notebooks, how they call it.
"""
import ast
import hashlib
import importlib.metadata as metadata
import inspect
import io
import json
import re
import subprocess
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


@pytest.mark.parametrize("name", [COUNT_NB, RUN_NB])
def test_no_cell_ends_in_a_value(name):
    """Jupyter shows the value of the last line of a cell, so a bare name there would show an object with weights by fund. The
    last line may only be a call that shows something on purpose."""
    last = [ast.parse(text).body[-1] for text in code_of(name)]
    shown = [ast.unparse(x.value.func) if isinstance(x.value, ast.Call) else ast.unparse(x) for x in last if isinstance(x, ast.Expr)]
    assert shown and set(shown) <= {"print", "display", "plt.show"}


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
    assert not attributes & {"drifted", "closes", "opens", "weights", "close_sources", "open_sources"}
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


# =========================================================================================================
# f) The guards inside the notebooks: their cells, run as they are written
# =========================================================================================================

@pytest.mark.parametrize("name, step", [(COUNT_NB, "tc.count"), (RUN_NB, "tc.grade")])
def test_the_data_go_only_to_the_module(name, step):
    """``data`` is loaded, given to one function, and never used again: no price, source or date of a fund can be shown."""
    trees = [ast.parse(text) for text in code_of(name)]
    uses = [n for tree in trees for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == "data"]
    given = [n for tree in trees for n in ast.walk(tree) if isinstance(n, ast.Call) and ast.unparse(n.func) == step]
    assert [type(n.ctx) for n in uses] == [ast.Store, ast.Load] and given[0].args[0] is uses[1]


LOGGED = {COUNT_NB: ["log(f'attempt {ATTEMPT} | HEAD {HEAD} | seal {seal.k} {seal.commit}')",
                     "log(f'counts shown | seal {seal.k} | attempt {ATTEMPT}')"],
          RUN_NB: ["log(f'attempt {ATTEMPT} | HEAD {HEAD} | seal {seal.k} {seal.commit}')",
                   "log(f'result shown | attempt {ATTEMPT} | HEAD {HEAD}')"]}


@pytest.mark.parametrize("name", LOGGED)
def test_each_notebook_writes_two_lines_in_its_log(name):
    cells = code_of(name)
    assert [ast.unparse(n) for _, n in calls(cells) if ast.unparse(n.func) == "log"] == LOGGED[name]
    writers = [ast.unparse(n.func) for _, n in calls(cells) if ast.unparse(n.func).split(".")[-1] in (
        "open", "write", "write_text", "write_bytes", "to_csv", "to_parquet", "to_json", "savefig", "dump")]
    assert sorted(writers) == ["fh.write", "open"]                   # both inside ``log``


class Stage:
    """An invented repository and home where the cells of a notebook run. The seal check and the loader are replaced: the first
    has its own tests, and the second gives invented data."""

    def __init__(self, root, monkeypatch, capsys, data, result):
        self.repo, self.down, self.capsys, self.loads = root / "repo", root / "home" / "Downloads", capsys, 0
        self.down.mkdir(parents=True)
        (self.repo / "experiments" / "phase-8-m1-audit").mkdir(parents=True)
        (self.repo / "CLAUDE.md").write_text("x")
        self.records = [self.repo / "experiments" / "phase-8-m1-audit" / x for x in ("run.json", "download.json")]
        for path in self.records:
            path.write_bytes(path.name.encode())
        rows = "\n".join(f"| `{p.relative_to(self.repo).as_posix()}` | `{hashlib.sha256(p.read_bytes()).hexdigest()}` |"
                         for p in self.records)
        months = result.measured.change_months
        (self.repo / "experiments" / "39_trend_seven_markets.md").write_text(
            f"{rows}\n\n## 6. Variants log\n\n**Count before the run:** {months} months with a change.\n")
        for order in (["init", "-q"], ["config", "user.name", "t"], ["config", "user.email", "t@example.invalid"]):
            subprocess.run(["git", *order], cwd=self.repo, check=True)
        self.commit()
        seal = seal_check.Seal(1, "2026-12-26", "b" * 40, dict.fromkeys("abcde", ""))

        def load(repo, folder, first):
            assert (repo, folder, first) == (self.repo, self.repo / "data", tc.FIRST_SESSION)
            self.loads += 1
            return data
        monkeypatch.setattr(seal_check, "check_seal", lambda *args, **kwargs: seal)
        monkeypatch.setattr("src.basket_data.load_" + "basket_data", load)
        monkeypatch.setattr(tc, "grade", lambda given, recorded: result)
        monkeypatch.setattr(plt, "show", lambda: plt.close("all"))
        monkeypatch.setattr("IPython.display.display", lambda x: print(x))
        monkeypatch.setattr(sys, "path", list(sys.path))
        monkeypatch.setenv("USERPROFILE", str(root / "home"))
        monkeypatch.setenv("HOME", str(root / "home"))
        monkeypatch.chdir(self.repo)

    def commit(self):
        subprocess.run(["git", "add", "-A"], cwd=self.repo, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "x", "--allow-empty"], cwd=self.repo, check=True)

    def play(self, name):
        """Every cell in order, in a new kernel. Returns what it printed."""
        self.capsys.readouterr()
        space = {"__name__": "__notebook__"}
        for text in code_of(name):
            exec(compile(text, f"<cell of {name}>", "exec"), space)
        return self.capsys.readouterr().out

    def refused(self, name, message):
        """It stops with this message before loading anything, and writes nothing in its log."""
        before, loads = self.log(name), self.loads
        with pytest.raises(AssertionError, match=re.escape(message)):
            self.play(name)
        assert self.loads == loads and self.log(name) == before

    def log(self, name):
        path = self.down / {COUNT_NB: "fase8-M4-bitacora-conteo-39.txt", RUN_NB: "fase8-M4-bitacora-corrida-39.txt"}[name]
        assert {p.name for p in self.down.iterdir()} <= {"fase8-M4-bitacora-conteo-39.txt", "fase8-M4-bitacora-corrida-39.txt"}
        return path.read_text(encoding="utf-8").splitlines() if path.exists() else []


@pytest.fixture
def stage(tmp_path, monkeypatch, capsys, data, result):
    return Stage(tmp_path, monkeypatch, capsys, data, result)


def fails(*args, **kwargs):
    raise tc.CheckFailed("planted")


STAMP = r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC"


def test_the_count_is_shown_once(stage, recorded):
    out = stage.play(COUNT_NB)
    assert f"months with a change: {recorded}\n" in out and stage.loads == 1
    log = stage.log(COUNT_NB)
    assert len(log) == 2 and re.fullmatch(STAMP + r" \| attempt 1 \| HEAD [0-9a-f]{40} \| seal 1 b{40}", log[0])
    assert re.fullmatch(STAMP + r" \| counts shown \| seal 1 \| attempt 1", log[1])
    stage.refused(COUNT_NB, "the count of this seal was already shown")


def test_a_count_that_failed_before_showing_can_be_made_again(stage, monkeypatch):
    with monkeypatch.context() as m, pytest.raises(tc.CheckFailed):
        m.setattr(tc, "count", fails)
        stage.play(COUNT_NB)
    assert len(stage.log(COUNT_NB)) == 1
    assert "attempt 2\n" in stage.play(COUNT_NB)


def test_the_count_is_written_down_before_it_is_shown(stage, monkeypatch):
    with monkeypatch.context() as m, pytest.raises(tc.CheckFailed):
        m.setattr(tc, "count_lines", fails)
        stage.play(COUNT_NB)
    assert stage.log(COUNT_NB)[-1].endswith("| counts shown | seal 1 | attempt 1")
    stage.refused(COUNT_NB, "the count of this seal was already shown")


def test_the_result_is_shown_once(stage, result):
    assert result.label.text in stage.play(RUN_NB)
    log = stage.log(RUN_NB)
    assert len(log) == 2 and re.fullmatch(STAMP + r" \| attempt 1 \| HEAD [0-9a-f]{40} \| seal 1 b{40}", log[0])
    assert re.fullmatch(STAMP + r" \| result shown \| attempt 1 \| HEAD [0-9a-f]{40}", log[1])
    stage.refused(RUN_NB, "a result was already shown")


@pytest.mark.parametrize("written", [7, 123])
def test_the_run_gives_the_grade_the_number_of_the_card(stage, written, result, monkeypatch):
    given, card = [], stage.repo / "experiments" / "39_trend_seven_markets.md"
    text, months = card.read_text(), result.measured.change_months
    assert written != months and text.count(f" {months} months") == 1
    card.write_text(text.replace(f" {months} months", f" {written} months"))
    stage.commit()
    monkeypatch.setattr(tc, "grade", lambda data, recorded: given.append(recorded) or result)
    stage.play(RUN_NB)
    assert given == [written]


def failed_runs(stage, monkeypatch, n):
    with monkeypatch.context() as m:
        m.setattr(tc, "grade", fails)
        for _ in range(n):
            with pytest.raises(tc.CheckFailed):
                stage.play(RUN_NB)
    assert len(stage.log(RUN_NB)) == n and not any("shown" in x for x in stage.log(RUN_NB))


def test_the_run_has_three_attempts(stage, monkeypatch):
    failed_runs(stage, monkeypatch, 3)
    stage.refused(RUN_NB, "the attempts are used up")


def test_the_third_attempt_is_allowed(stage, monkeypatch, result):
    failed_runs(stage, monkeypatch, 2)
    out = stage.play(RUN_NB)
    assert "attempt 3 of 3" in out and result.label.text in out


def test_every_attempt_uses_the_same_commit(stage, monkeypatch):
    failed_runs(stage, monkeypatch, 1)
    stage.commit()
    stage.refused(RUN_NB, "an earlier attempt used another commit")


@pytest.mark.parametrize("name", [COUNT_NB, RUN_NB])
@pytest.mark.parametrize("k", [0, 1])
def test_the_records_of_the_audit_are_compared_with_the_card(stage, name, k):
    stage.records[k].write_bytes(b"another record")
    stage.refused(name, f"{stage.records[k].relative_to(stage.repo).as_posix()} is not the one of the card")
    assert stage.log(name) == []


# =========================================================================================================
# g) Every number is shown under its own name and window
# =========================================================================================================

def known_grade(result):
    """A grade with a different value in every field that is shown. It is not a possible result: it only tells them apart."""
    measured = bg.Measured(change_months=41, years=17.11, dsr=0.111, percentile=12.3, sharpe_x2=0.222,
                           mean_without_best_year=3.333e-4, sharpe_rule=0.444, sharpe_basket=0.555, sharpe_rule_later=0.666,
                           sharpe_basket_later=0.777, bootstrap_share=0.888, mixed=True)
    metrics = {}
    for k, name in enumerate(("rule", "basket", "capped_basket")):
        a = 0.01 * (k + 1)                                           # 0.01, 0.02 and 0.03 apart from field to field
        metrics[name] = {
            "final_balance": 1100 + k, "cagr": 0.04 + a, "max_drawdown": 0.14 + a, "max_drawdown_usd": 210.0 + k,
            "peak_to_recovery": f"{300 + k} days", "recovered": True, "sharpe": 1.4 + a, "sharpe_se": 2.4 + a,
            "ci_analytic": (3.4 + a, 4.4 + a), "ci_bootstrap": (5.4 + a, 6.4 + a), "psr": 7.4 + a, "sortino": 8.4 + a,
            "calmar": 9.4 + a, "costs_usd": 500.0 + k, "change_months": 600 + k, "hit_rate": f"none {k}",
            "mean_total_weight": 0.24 + a, "sessions_invested": 0.34 + a}
    risk = {"whole": bg.EqualRisk("rule", 0.121, 1201.0, 1202.0), "later": bg.EqualRisk("basket", 0.131, 1301.0, 1302.0)}
    spread = bg.DrawdownRange(median=0.401, p95=0.402, real_order=0.403, depths=np.zeros(777), blocks=5)
    return replace(result, measured=measured, metrics=metrics, equal_risk=risk, drawdown_range=spread,
                   label=bg.label_and_verdict(measured, n_trials=tc.N_TRIALS), later_years=13.13, undefined_shifts=7,
                   dsr_by_n={19: 0.111, 21: 0.112, 22: 0.113, 26: 0.114}, later_start=pd.Timestamp("2014-05-06", tz="UTC"),
                   year_check=bg.YearCheck(mean=0.0, best=0, blocks=16, months_left_over=8),
                   alarm=[pd.Timestamp("2011-01-03", tz="UTC"), pd.Timestamp("2015-02-04", tz="UTC")])


METRICS = {                                                          # rule, basket, capped basket
    "final_balance": ["1,100.00", "1,101.00", "1,102.00"], "cagr": ["5.00%", "6.00%", "7.00%"],
    "max_drawdown": ["15.00%", "16.00%", "17.00%"], "max_drawdown_usd": ["210.00", "211.00", "212.00"],
    "peak_to_recovery": ["300 days", "301 days", "302 days"], "sharpe": ["1.410", "1.420", "1.430"],
    "sharpe_se": ["2.410", "2.420", "2.430"], "ci_analytic": ["3.410 to 4.410", "3.420 to 4.420", "3.430 to 4.430"],
    "ci_bootstrap": ["5.410 to 6.410", "5.420 to 6.420", "5.430 to 6.430"], "psr": ["7.410", "7.420", "7.430"],
    "sortino": ["8.410", "8.420", "8.430"], "calmar": ["9.410", "9.420", "9.430"], "costs_usd": ["500.00", "501.00", "502.00"],
    "change_months": ["600", "601", "602"], "hit_rate": ["none 0", "none 1", "none 2"],
    "mean_total_weight": ["25.0%", "26.0%", "27.0%"], "sessions_invested": ["35.0%", "36.0%", "37.0%"]}
COLUMNS = {"rule": "rule", "basket": "basket, always held", "capped_basket": "basket with the cap, no signal"}


def test_every_number_is_under_its_name(result, monkeypatch, capsys):
    got = known_grade(result)
    tables, lines = [], {}

    def show():
        for axis, ax in zip(("equity", "drawdown"), plt.gcf().axes):
            assert axis in ax.get_ylabel()
            for name in COLUMNS.values():
                line, = [x for x in ax.lines if x.get_label() == name]
                lines[axis, name] = np.asarray(line.get_ydata(), dtype=float)
        plt.close("all")
    cells = code_of(RUN_NB)
    graded = next(i for i, n in calls(cells) if ast.unparse(n.func) == "tc.grade")
    monkeypatch.setattr(plt, "show", show)
    space = {"result": got, "display": tables.append, "log": lambda text: None, "ATTEMPT": 1, "HEAD": "a" * 40, "pd": pd,
             "np": np, "plt": plt, "now_utc": lambda: "END", "START_STAMP": "START"}
    capsys.readouterr()
    for text in cells[graded + 1:]:
        exec(compile(text, "<cell of the run notebook>", "exec"), space)

    conditions, passes, metrics, windows = tables
    assert dict(zip(conditions.index, zip(conditions["measured"], conditions["met"]))) == {
        "change months >= 30": ("41", "yes"), "years >= 10": ("17.11", "yes"), "DSR >= 0.80": ("≤ 0.111", "no"),
        "percentile >= 90": ("12.3", "no"), "Sharpe with costs x 2 > 0": ("0.222", "yes"),
        "mean without the best 12 months > 0": ("3.333e-04 a day", "yes"),
        "Sharpe above the basket, whole window": ("0.444 against 0.555", "no"),
        "Sharpe above the basket, later window": ("0.666 against 0.777", "no")}
    assert dict(zip(passes.index, zip(passes["measured"], passes["met"]))) == {
        "DSR >= 0.95": ("≤ 0.111", "no"), "bootstrap share >= 0.95": ("0.888", "no")}
    assert metrics.T.to_dict("list") == METRICS and list(metrics.columns) == list(COLUMNS.values())
    assert windows.T.to_dict() == {
        "whole": {"years": "17.11", "Sharpe, rule": "0.444", "Sharpe, basket": "0.555", "mixed with cash": "rule", "k": "0.121",
                  "final balance, rule": "1,201.00", "final balance, basket": "1,202.00"},
        "later": {"years": "13.13", "Sharpe, rule": "0.666", "Sharpe, basket": "0.777", "mixed with cash": "basket", "k": "0.131",
                  "final balance, rule": "1,301.00", "final balance, basket": "1,302.00"}}
    assert capsys.readouterr().out.splitlines() == [
        "label:   nothing (DSR ≤ 0.111, N = 19)",
        "verdict: refuted",
        "capped basket without signal: excess Sharpe 1.430 (rule 0.444, basket 0.555)",
        "without the best 12 months: 16 blocks, 8 months left over at the end",
        "mixed (Sharpe and final balance against the basket have opposite signs): True",
        "excess Sharpe of the rule with costs x 2: 0.222",
        "the later window starts on 2014-05-06",
        "percentile against 201 circular shifts: 12.3 (undefined: 7)",
        "N = 19: DSR ≤ 0.111  <- the label", "N = 21: DSR ≤ 0.112", "N = 22: DSR ≤ 0.113", "N = 26: DSR ≤ 0.114",
        "alarm, first date of each episode: 2011-01-03, 2015-02-04",
        "worst drawdown over 777 reorderings: median 40.10%, 95th percentile 40.20%",
        "real order, month-end balances: 40.30% | daily closes: 15.00%",
        "ended END (started START)"]
    for key, name in COLUMNS.items():
        balance = got.accounts[key].balances.to_numpy()
        assert np.array_equal(lines["equity", name], balance)
        assert lines["drawdown", name] == pytest.approx(100 * (balance / np.maximum.accumulate(balance) - 1), abs=1e-9)
