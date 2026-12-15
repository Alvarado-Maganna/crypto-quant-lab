"""Tests of scripts/run_notebook.py (Phase 6, M2, decision C20) with a fake kernel: they do not need the
kernelspec ``cql-venv`` (or any kernel) on the machine. A failed smoke test runs no cell and leaves the
notebook byte for byte unchanged."""

import importlib.util
import json
import sys
from pathlib import Path

import nbformat
import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("run_notebook", ROOT / "scripts" / "run_notebook.py")
rn = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rn)

PINNED = rn.expected_versions()                    # read from requirements.txt


class FakeClient:
    """Answers ``execute`` like a kernel: the smoke code prints ``smoke``; every other code is recorded."""

    def __init__(self, smoke, fail_on=None):
        self.smoke, self.fail_on, self.executed, self._queue, self.stopped = smoke, fail_on, [], [], False

    def execute(self, code, store_history=True):
        msg_id = f"m{len(self.executed)}"
        self.executed.append(code)
        parent = {"msg_id": msg_id}
        if code == rn.SMOKE_CODE:
            text = rn.SMOKE_TAG + json.dumps(self.smoke) + "\n"
            self._queue.append({"parent_header": parent, "msg_type": "stream", "header": {"msg_type": "stream"},
                                "content": {"name": "stdout", "text": text}})
        elif self.fail_on is not None and self.fail_on in code:
            self._queue.append({"parent_header": parent, "msg_type": "error", "header": {"msg_type": "error"},
                                "content": {"ename": "RuntimeError", "evalue": "boom", "traceback": ["boom"]}})
        else:
            self._queue.append({"parent_header": parent, "msg_type": "stream", "header": {"msg_type": "stream"},
                                "content": {"name": "stdout", "text": f"ran {code}\n"}})
        self._queue.append({"parent_header": parent, "msg_type": "status", "header": {"msg_type": "status"},
                            "content": {"execution_state": "idle"}})
        return msg_id

    def get_iopub_msg(self, timeout=None):
        return self._queue.pop(0)

    def stop_channels(self):
        self.stopped = True


class FakeManager:
    def __init__(self):
        self.shut = False

    def shutdown_kernel(self, now=False):
        self.shut = True


def starter_for(client):
    def start(kernel_name, cwd):
        assert kernel_name == rn.KERNEL_NAME
        return FakeManager(), client
    return start


def good_smoke(python):
    return {"executable": str(python), **PINNED}


@pytest.fixture
def notebook(tmp_path):
    nb = nbformat.v4.new_notebook()
    nb.cells = [nbformat.v4.new_markdown_cell("# t"), nbformat.v4.new_code_cell("x = 1"),
                nbformat.v4.new_code_cell("print(x)")]
    path = tmp_path / "nb.ipynb"
    nbformat.write(nb, str(path))
    return path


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
    assert client.executed == [rn.SMOKE_CODE, "x = 1", "print(x)"]
    nb = nbformat.read(str(notebook), as_version=4)
    nbformat.validate(nb)
    code = [c for c in nb.cells if c.cell_type == "code"]
    assert [c.execution_count for c in code] == [1, 2]
    assert code[1].outputs[0].text == "ran print(x)\n"


def test_cell_error_stops_and_is_saved(notebook, python):
    client = FakeClient(good_smoke(python), fail_on="x = 1")
    assert rn.run(notebook, starter=starter_for(client), python=python, log=lambda *_: None) is False
    assert client.executed == [rn.SMOKE_CODE, "x = 1"]
    nb = nbformat.read(str(notebook), as_version=4)
    assert nb.cells[1].outputs[0].output_type == "error" and nb.cells[2].execution_count is None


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
