"""Tests of scripts/run_notebook.py (Phase 6, M2, decision C20; R2 finding H1) with a fake kernel and a fake
clock: they do not need the kernelspec ``cql-venv`` (or any kernel) on the machine, and a "2 hour" silence
takes no real time. A failed smoke test runs no cell and leaves the notebook byte for byte unchanged; after a
passing smoke test no output of an earlier run survives, whatever happens to a cell."""

import importlib.util
import json
import queue
import sys
from pathlib import Path

import nbformat
import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("run_notebook", ROOT / "scripts" / "run_notebook.py")
rn = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rn)

PINNED = rn.expected_versions()                    # read from requirements.txt


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class FakeClient:
    """Answers ``execute`` like a kernel: the smoke code prints ``smoke``; every other code is recorded.

    ``scripts`` (code -> events) replaces the default answer of a cell: ``("out", text)`` prints text;
    ``("silence", seconds)`` prints nothing for that long (on the fake clock, advanced by each poll's
    timeout); ``("die",)`` kills the kernel (then silence); ``("ctrl_c",)`` raises KeyboardInterrupt."""

    def __init__(self, smoke, fail_on=None, scripts=None, clock=None):
        self.smoke, self.fail_on, self.executed, self._queue, self.stopped = smoke, fail_on, [], [], False
        self.scripts, self.clock, self.alive, self.polls = scripts or {}, clock or FakeClock(), True, []

    def _msg(self, parent, kind, content):
        return {"parent_header": parent, "msg_type": kind, "header": {"msg_type": kind}, "content": content}

    def execute(self, code, store_history=True):
        msg_id = f"m{len(self.executed)}"
        self.executed.append(code)
        parent = {"msg_id": msg_id}
        if code == rn.SMOKE_CODE:
            text = rn.SMOKE_TAG + json.dumps(self.smoke) + "\n"
            self._queue.append(self._msg(parent, "stream", {"name": "stdout", "text": text}))
        elif code in self.scripts:
            for ev in self.scripts[code]:
                if ev[0] == "out":
                    self._queue.append(self._msg(parent, "stream", {"name": "stdout", "text": ev[1]}))
                else:
                    self._queue.append(ev)
        elif self.fail_on is not None and self.fail_on in code:
            self._queue.append(self._msg(parent, "error", {"ename": "RuntimeError", "evalue": "boom",
                                                           "traceback": ["boom"]}))
        else:
            self._queue.append(self._msg(parent, "stream", {"name": "stdout", "text": f"ran {code}\n"}))
        self._queue.append(self._msg(parent, "status", {"execution_state": "idle"}))
        return msg_id

    def get_iopub_msg(self, timeout=None):
        self.polls.append(timeout)
        head = self._queue[0]
        if isinstance(head, tuple):
            if head[0] == "ctrl_c":
                self._queue.pop(0)
                raise KeyboardInterrupt
            if head[0] == "die":
                self.alive = False
            if head[0] == "silence" and head[1] > timeout:
                self._queue[0] = ("silence", head[1] - timeout)
            elif head[0] == "silence":
                self._queue.pop(0)
            self.clock.now += timeout
            raise queue.Empty
        return self._queue.pop(0)

    def stop_channels(self):
        self.stopped = True


class FakeManager:
    def __init__(self, client=None):
        self.shut, self.client = False, client

    def shutdown_kernel(self, now=False):
        self.shut = True

    def is_alive(self):
        return True if self.client is None else self.client.alive


def starter_for(client, managers=None):
    def start(kernel_name, cwd):
        assert kernel_name == rn.KERNEL_NAME
        km = FakeManager(client)
        if managers is not None:
            managers.append(km)
        return km, client
    return start


def good_smoke(python):
    return {"executable": str(python), **PINNED}


OLD = "OLD output of an earlier run"


@pytest.fixture
def notebook(tmp_path):
    """Three code cells, each with an output and an execution count of an earlier run."""
    nb = nbformat.v4.new_notebook()
    nb.cells = [nbformat.v4.new_markdown_cell("# t"), nbformat.v4.new_code_cell("x = 1"),
                nbformat.v4.new_code_cell("print(x)"), nbformat.v4.new_code_cell("y = 2")]
    for n, cell in enumerate(nb.cells[1:], start=101):
        cell.execution_count = n
        cell.outputs = [nbformat.v4.new_output("stream", name="stdout", text=f"{OLD}\n")]
    path = tmp_path / "nb.ipynb"
    nbformat.write(nb, str(path))
    return path


def no_old_output(path):
    """Nothing of the earlier run is left in the written notebook."""
    nb = nbformat.read(str(path), as_version=4)
    nbformat.validate(nb)
    code = [c for c in nb.cells if c.cell_type == "code"]
    return OLD not in path.read_text(encoding="utf-8") and all(c.execution_count not in (101, 102, 103) for c in code)


@pytest.fixture
def python(tmp_path):
    p = tmp_path / "venv_python.exe"
    p.write_bytes(b"")
    return p


@pytest.mark.parametrize("bad", [{"numpy": "2.3.3"}, {"pandas": "2.2.0"}, {"executable": sys.executable + "x"}])
def test_failed_smoke_test_runs_no_cell_and_leaves_the_file_unchanged(notebook, python, bad):
    before = notebook.read_bytes()
    client = FakeClient({**good_smoke(python), **bad})
    logs = []
    assert rn.run(notebook, starter=starter_for(client), python=python, log=logs.append) is False
    assert client.executed == [rn.SMOKE_CODE]                       # only the smoke test, no cell
    assert notebook.read_bytes() == before                          # byte for byte
    assert "No cell was run" in logs[-1] and client.stopped


def test_missing_kernel_stops_with_how_to_create_it(notebook, python):
    before = notebook.read_bytes()

    def no_kernel(kernel_name, cwd):
        raise rn.SmokeTestFailed(f"kernel {kernel_name!r} not found. Create it once, from the repo root:\n    "
                                 f"{rn.CREATE_KERNEL}")
    logs = []
    assert rn.run(notebook, starter=no_kernel, python=python, log=logs.append) is False
    assert "ipykernel install --user --name cql-venv" in logs[-1]
    assert notebook.read_bytes() == before


def test_start_kernel_turns_a_missing_kernelspec_into_a_clear_message(monkeypatch):
    import jupyter_client.manager as jm

    def raise_no_such(**kw):
        raise rn.NoSuchKernel(kw["kernel_name"])
    monkeypatch.setattr(jm, "start_new_kernel", raise_no_such)
    with pytest.raises(rn.SmokeTestFailed, match="ipykernel install"):
        rn.start_kernel("cql-venv-missing", ROOT)


def test_passing_smoke_test_runs_every_cell_and_writes_a_valid_notebook(notebook, python):
    client = FakeClient(good_smoke(python))
    assert rn.run(notebook, starter=starter_for(client), python=python, log=lambda *_: None) is True
    assert client.executed == [rn.SMOKE_CODE, "x = 1", "print(x)", "y = 2"]
    nb = nbformat.read(str(notebook), as_version=4)
    nbformat.validate(nb)
    code = [c for c in nb.cells if c.cell_type == "code"]
    assert [c.execution_count for c in code] == [1, 2, 3]
    assert code[1].outputs[0].text == "ran print(x)\n"
    assert no_old_output(notebook)


def test_cell_error_stops_and_is_saved(notebook, python):
    client = FakeClient(good_smoke(python), fail_on="x = 1")
    managers = []
    assert rn.run(notebook, starter=starter_for(client, managers), python=python, log=lambda *_: None) is False
    assert client.executed == [rn.SMOKE_CODE, "x = 1"]
    nb = nbformat.read(str(notebook), as_version=4)
    assert nb.cells[1].outputs[0].output_type == "error" and nb.cells[1].execution_count == 1
    for cell in nb.cells[2:]:                                        # the cells after the error are empty
        assert cell.outputs == [] and cell.execution_count is None
    assert no_old_output(notebook) and managers[0].shut and client.stopped


def test_smoke_only_touches_no_file(notebook, python):
    before = notebook.read_bytes()
    client = FakeClient(good_smoke(python))
    assert rn.run(None, smoke_only=True, starter=starter_for(client), python=python, log=lambda *_: None) is True
    assert client.executed == [rn.SMOKE_CODE] and notebook.read_bytes() == before


def test_versions_come_from_requirements(tmp_path):
    req = tmp_path / "requirements.txt"
    req.write_text("pandas==9.9.9   # x\nnumpy==1.2.3\n", encoding="utf-8")
    assert rn.expected_versions(req) == {"pandas": "9.9.9", "numpy": "1.2.3"}
    req.write_text("pandas==9.9.9\n", encoding="utf-8")
    with pytest.raises(ValueError, match="numpy"):
        rn.expected_versions(req)
    assert set(PINNED) == {"numpy", "pandas"}
    assert rn.check_smoke({"executable": "a", "numpy": "1", "pandas": "2"}, {"numpy": "1", "pandas": "2"}, Path("b"))


# --- R2 finding H1: no 3,600 s silence limit, a wall-clock limit per cell, no stale output ----------------

def run_fake(notebook, python, client, logs=None, **kw):
    managers = []
    kw.setdefault("poll_s", 5.0)
    ok = rn.run(notebook, starter=starter_for(client, managers), python=python, clock=client.clock,
                log=(logs.append if logs is not None else lambda *_: None), **kw)
    return ok, managers[0]


def aborted_cell(notebook, idx, ename):
    """Cell ``idx`` holds an error output named ``ename``; every later code cell is empty."""
    nb = nbformat.read(str(notebook), as_version=4)
    err = [o for o in nb.cells[idx].outputs if o.output_type == "error"]
    assert len(err) == 1 and err[0].ename == ename
    for cell in nb.cells[idx + 1:]:
        assert cell.outputs == [] and cell.execution_count is None
    return err[0]


def test_long_silence_that_ends_well_is_not_cut(notebook, python):
    """Two hours without any output (the old limit cut at 3,600 s), then the cell ends normally."""
    client = FakeClient(good_smoke(python), scripts={"print(x)": [("silence", 2 * 3600 + 7), ("out", "late\n")]})
    logs = []
    ok, km = run_fake(notebook, python, client, logs, progress_s=600.0)
    assert ok is True and km.shut
    nb = nbformat.read(str(notebook), as_version=4)
    assert nb.cells[2].outputs[0].text == "late\n" and nb.cells[2].execution_count == 2
    assert nb.cells[3].outputs[0].text == "ran y = 2\n"
    assert no_old_output(notebook)
    assert max(client.polls) <= 5.0                                     # short waits, never one long wait
    running = [x for x in logs if "still running" in x]
    assert len(running) >= 10 and "cell 2" in running[-1]               # which cell, and for how long


def test_cell_timeout_saves_an_error_and_empties_the_rest(notebook, python):
    client = FakeClient(good_smoke(python), scripts={"print(x)": [("silence", 10 ** 9)]})
    ok, km = run_fake(notebook, python, client, cell_timeout_s=3 * 3600)
    assert ok is False and km.shut and client.stopped
    err = aborted_cell(notebook, 2, "CellTimeout")
    assert "3.0 h" in err.evalue
    assert client.clock.now == pytest.approx(3 * 3600, abs=10)          # cut at the limit, measured on the clock
    assert no_old_output(notebook)


def test_dead_kernel_saves_an_error_and_keeps_the_partial_output(notebook, python):
    client = FakeClient(good_smoke(python), scripts={"print(x)": [("out", "partial\n"), ("die",)]})
    ok, km = run_fake(notebook, python, client)
    assert ok is False and km.shut
    aborted_cell(notebook, 2, "KernelDied")
    nb = nbformat.read(str(notebook), as_version=4)
    assert nb.cells[2].outputs[0].text == "partial\n"
    assert no_old_output(notebook)


def test_ctrl_c_saves_an_error_and_empties_the_rest(notebook, python):
    client = FakeClient(good_smoke(python), scripts={"x = 1": [("ctrl_c",)]})
    ok, km = run_fake(notebook, python, client)
    assert ok is False and km.shut
    aborted_cell(notebook, 1, "KeyboardInterrupt")
    assert client.executed == [rn.SMOKE_CODE, "x = 1"]
    assert no_old_output(notebook)


def test_failed_smoke_test_with_old_outputs_leaves_the_file_byte_for_byte(notebook, python):
    before = notebook.read_bytes()
    client = FakeClient({**good_smoke(python), "numpy": "0.0.1"})
    ok, _ = run_fake(notebook, python, client)
    assert ok is False and notebook.read_bytes() == before


def test_command_line_cell_timeout_and_exit_code(monkeypatch, notebook):
    seen = {}

    def fake_run(path, **kw):
        seen.update(kw)
        return False
    monkeypatch.setattr(rn, "run", fake_run)
    assert rn.main([str(notebook)]) == 1
    assert seen["cell_timeout_s"] == 12 * 3600                          # default: 12 hours
    assert rn.main([str(notebook), "--cell-timeout-hours", "0.5"]) == 1
    assert seen["cell_timeout_s"] == 1800
    monkeypatch.setattr(rn, "run", lambda path, **kw: True)
    assert rn.main([str(notebook)]) == 0
