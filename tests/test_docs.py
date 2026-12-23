"""docs/backtester.md stays in step with the code (Phase 7 M6, MP9).

Two checks, both read only text and Python source (no data, no run):

- **Current version.** The document has exactly one line ``**Current protocol version:** vX.Y`` and X.Y equals
  ``report.PROTOCOL_VERSION``. Older versions may appear elsewhere as history.
- **Signatures.** A ``python`` code block whose first non-empty line is ``# src/<module>.py`` is an API block: it must be
  valid Python stubs, and every module comment inside it switches the module. For each top-level item of an API block:
  a ``def`` must match the real function (parameter names, their order and kind, and default values, compared as
  source text; the return annotation too, if the document writes one); a ``class`` must list the real fields
  (annotated names and defaults, in order) and its ``def`` lines must match the real methods; ``NAME = literal`` must
  equal the real value. Any other ``python`` block is a usage example and must not define functions or classes, at any
  depth; if it is not valid Python, a line that starts with ``def`` or ``class`` is enough to fail.

``problems(text)`` returns every mismatch as a message, so a test can also run it on a broken copy of the document.
"""
import ast
import importlib
import inspect
import re
import textwrap
from pathlib import Path

import pytest

from src import report

REPO = Path(__file__).resolve().parents[1]
DOC = REPO / "docs" / "backtester.md"
CURRENT = re.compile(r"^\*\*Current protocol version:\*\* v(\d+\.\d+)\b", re.M)
MODULE = re.compile(r"^# (src/[\w/]+)\.py\s*$")
BLOCK = re.compile(r"^```python\n(.*?)^```", re.M | re.S)
DEFINES = re.compile(r"^\s*(?:async\s+def|def|class)\s+\w", re.M)


def _signature(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> dict:
    a = fn.args
    return {
        "positional-only": [x.arg for x in a.posonlyargs],
        "positional": [x.arg for x in a.args],
        "*args": a.vararg.arg if a.vararg else None,
        "keyword-only": [x.arg for x in a.kwonlyargs],
        "**kwargs": a.kwarg.arg if a.kwarg else None,
        "defaults": [ast.unparse(d) for d in a.defaults],
        "keyword-only defaults": [None if d is None else ast.unparse(d) for d in a.kw_defaults],
    }


def _source_node(obj) -> ast.AST:
    return ast.parse(textwrap.dedent(inspect.getsource(obj))).body[0]


def _fields(cls: ast.ClassDef) -> list:
    return [(n.target.id, None if n.value is None else ast.unparse(n.value))
            for n in cls.body if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name)]


def _compare_def(doc: ast.FunctionDef, real: ast.FunctionDef, where: str) -> list:
    out = []
    ds, rs = _signature(doc), _signature(real)
    for key in ds:
        if ds[key] != rs[key]:
            out.append(f"{where}: {key} {ds[key]} in the document, {rs[key]} in the code")
    if doc.returns is not None and (real.returns is None or ast.unparse(doc.returns) != ast.unparse(real.returns)):
        out.append(f"{where}: returns {ast.unparse(doc.returns)} in the document, "
                   f"{None if real.returns is None else ast.unparse(real.returns)} in the code")
    return out


def _check_item(node, module, where) -> list:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        real = getattr(module, node.name, None)
        if real is None:
            return [f"{where}: {node.name} does not exist in {module.__name__}"]
        return _compare_def(node, _source_node(real), f"{where}: {module.__name__}.{node.name}")
    if isinstance(node, ast.ClassDef):
        real = getattr(module, node.name, None)
        if real is None:
            return [f"{where}: class {node.name} does not exist in {module.__name__}"]
        real_node = _source_node(real)
        name = f"{where}: {module.__name__}.{node.name}"
        out = []
        if _fields(node) != _fields(real_node):
            out.append(f"{name}: fields {_fields(node)} in the document, {_fields(real_node)} in the code")
        methods = {m.name: m for m in real_node.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))}
        for m in node.body:
            if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if m.name not in methods:
                    out.append(f"{name}: method {m.name} does not exist")
                else:
                    out += _compare_def(m, methods[m.name], f"{name}.{m.name}")
        return out
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
        key = node.targets[0].id
        if not hasattr(module, key):
            return [f"{where}: {key} does not exist in {module.__name__}"]
        try:
            value = ast.literal_eval(node.value)
        except ValueError:
            return [f"{where}: {key} must be written as a literal"]
        real = getattr(module, key)
        return [] if value == real else [f"{where}: {module.__name__}.{key} = {value!r} in the document, {real!r} in the code"]
    if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
        return []
    return [f"{where}: unexpected statement {ast.unparse(node)[:60]!r} in an API block"]


def problems(text: str) -> list:
    """Every mismatch between ``text`` (a version of docs/backtester.md) and the code, as messages."""
    out = []
    found = CURRENT.findall(text)
    if found != [report.PROTOCOL_VERSION]:
        out.append(f"'**Current protocol version:** vX.Y' lines found: {found}; "
                   f"expected exactly one, v{report.PROTOCOL_VERSION} (report.PROTOCOL_VERSION)")
    for k, block in enumerate(BLOCK.findall(text), start=1):
        lines = block.splitlines()
        first = next((line for line in lines if line.strip()), "")
        if not MODULE.match(first):
            try:
                defines = any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                              for n in ast.walk(ast.parse(block)))
            except SyntaxError:                             # not valid Python: look for def/class lines in the text
                defines = DEFINES.search(block) is not None
            if defines:
                out.append(f"python block {k}: defines functions or classes but does not start with '# src/<module>.py'")
            continue
        segments, module, current = [], None, []
        for line in lines:
            m = MODULE.match(line)
            if m:
                if module is not None:
                    segments.append((module, "\n".join(current)))
                module, current = m.group(1).replace("/", "."), []
            else:
                current.append(line)
        segments.append((module, "\n".join(current)))
        for name, code in segments:
            where = f"python block {k} ({name})"
            try:
                tree = ast.parse(code)
            except SyntaxError as e:
                out.append(f"{where}: not valid Python stubs ({e.msg}, line {e.lineno})")
                continue
            module = importlib.import_module(name)
            for node in tree.body:
                out += _check_item(node, module, where)
    return out


def test_backtester_doc_matches_the_code():
    found = problems(DOC.read_text(encoding="utf-8"))
    assert not found, "docs/backtester.md is out of step with the code:\n- " + "\n- ".join(found)


def test_doc_has_api_blocks():
    """Guard against a document whose API blocks silently stopped being checked."""
    text = DOC.read_text(encoding="utf-8")
    api = [b for b in BLOCK.findall(text) if MODULE.match(next((x for x in b.splitlines() if x.strip()), ""))]
    assert len(api) >= 4


def _mutate(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, old
    return text.replace(old, new)


def test_problems_catches_planted_errors():
    """An old version, a missing argument and a different default are each caught."""
    text = DOC.read_text(encoding="utf-8")
    assert not problems(text)
    v = report.PROTOCOL_VERSION
    old_version = _mutate(text, f"**Current protocol version:** v{v}", "**Current protocol version:** v1.1")
    assert any("Current protocol version" in p for p in problems(old_version))
    run_line = 'def run(bars, rule, start, end=DEV_END, *, initial=1_000.0, cost_scale=1.0, bar_size="1d") -> BacktestResult: ...'
    missing = _mutate(text, run_line, run_line.replace(', bar_size="1d"', ""))
    assert any("backtest.run:" in p and "keyword-only" in p for p in problems(missing))
    default = _mutate(text, run_line, run_line.replace("cost_scale=1.0", "cost_scale=2.0"))
    assert any("backtest.run:" in p and "defaults" in p for p in problems(default))


@pytest.mark.parametrize("block", [
    "def run(bars, rule) -> BacktestResult: ...\n",                 # valid Python, no module line
    "def run(bars, rule, ...) -> BacktestResult: ...\n",            # not valid Python, no module line
    "class BacktestResult:\n    equity: pd.Series = ...\n    returns: ???\n",
    "if True:\n    def helper(x):\n        return x\n",              # nested, not top level
])
def test_a_block_that_defines_without_a_module_line_is_caught(block):
    text = DOC.read_text(encoding="utf-8") + "\n```python\n" + block + "```\n"
    assert any("does not start with '# src/<module>.py'" in p for p in problems(text))
