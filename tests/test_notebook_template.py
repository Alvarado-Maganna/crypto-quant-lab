"""notebooks/TEMPLATE.ipynb runs and draws the path plots (Phase 7 M6, MP8).

The template's code cells are executed in order, in this process, on its own invented prices (no file in data/ is read),
with matplotlib's non-interactive backend. ``problems(nb)`` lists what is missing: a figure whose axes are the equity in
USDT and the drawdown in %, outputs left in the file, or the link to the protocol's checklist (section 11). A test runs it
on a copy without the plot cell to show that it fails.
"""
import copy
import json
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
TEMPLATE = REPO / "notebooks" / "TEMPLATE.ipynb"
CHECKLIST_LINK = "../docs/evaluation-protocol.md#11-report-checklist"


def _source(cell) -> str:
    s = cell["source"]
    return s if isinstance(s, str) else "".join(s)


def _path_plot(fig) -> bool:
    labels = [ax.get_ylabel().lower() for ax in fig.axes]
    return any("equity" in x for x in labels) and any("drawdown" in x for x in labels) and all(
        ax.lines for ax in fig.axes[:2])


def problems(nb: dict) -> list:
    out = []
    code = [c for c in nb["cells"] if c["cell_type"] == "code"]
    if any(c.get("outputs") or c.get("execution_count") is not None for c in code):
        out.append("the template has outputs or execution counts (it is committed without them)")
    if not any(CHECKLIST_LINK in _source(c) for c in nb["cells"] if c["cell_type"] == "markdown"):
        out.append(f"no link to the protocol's checklist ({CHECKLIST_LINK})")
    plt.close("all")
    namespace = {"__name__": "__template__"}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for k, cell in enumerate(code):
            try:
                exec(compile(_source(cell), f"<template code cell {k}>", "exec"), namespace)
            except Exception as e:                    # report it instead of stopping at the first error
                out.append(f"code cell {k} raised {type(e).__name__}: {e}")
                break
    if not any(_path_plot(plt.figure(n)) for n in plt.get_fignums()):
        out.append("no figure with the equity and the drawdown")
    plt.close("all")
    return out


def _template() -> dict:
    return json.loads(TEMPLATE.read_text(encoding="utf-8"))


def test_template_runs_and_draws_the_path_plots(monkeypatch):
    monkeypatch.chdir(REPO)
    found = problems(_template())
    assert not found, "\n".join(found)


def test_template_without_the_plot_cell_fails(monkeypatch):
    monkeypatch.chdir(REPO)
    nb = copy.deepcopy(_template())
    before = len(nb["cells"])
    nb["cells"] = [c for c in nb["cells"] if "plot_equity_drawdown" not in _source(c)]
    assert len(nb["cells"]) == before - 1
    assert "no figure with the equity and the drawdown" in problems(nb)
