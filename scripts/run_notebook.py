"""Run a notebook top to bottom on a fresh kernel and write its outputs back into the file.

Used for notebook 20 (nbconvert / nbclient are not installed; ``jupyter_client`` comes with
``ipykernel``, already in requirements.txt). Every code cell runs in order on a new kernel, so
the saved outputs have no hidden state; the run stops at the first error, which is saved too.

Usage (repo root, .venv active)::

    python scripts/run_notebook.py notebooks/20_data_availability_audit.ipynb
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from jupyter_client.manager import start_new_kernel


def run(path: Path, timeout_s: int = 3600) -> bool:
    """Execute every code cell of ``path`` in order; return True if no cell raised."""
    nb = json.loads(path.read_text(encoding="utf-8"))
    km, kc = start_new_kernel(kernel_name="python3", cwd=str(path.parent))
    count, ok = 0, True
    try:
        for i, cell in enumerate(nb["cells"]):
            if cell["cell_type"] != "code":
                continue
            count += 1
            source = cell["source"] if isinstance(cell["source"], str) else "".join(cell["source"])
            t0 = time.time()
            msg_id = kc.execute(source)
            outputs, error = [], None
            while True:
                msg = kc.get_iopub_msg(timeout=timeout_s)
                if msg["parent_header"].get("msg_id") != msg_id:
                    continue
                kind, content = msg["msg_type"], msg["content"]
                if kind == "status" and content["execution_state"] == "idle":
                    break
                if kind == "stream":
                    last = outputs[-1] if outputs else None
                    if last and last["output_type"] == "stream" and last["name"] == content["name"]:
                        last["text"] += content["text"]
                    else:
                        outputs.append({"output_type": "stream", "name": content["name"], "text": content["text"]})
                elif kind in ("execute_result", "display_data"):
                    out = {"output_type": kind, "data": content["data"], "metadata": content.get("metadata", {})}
                    if kind == "execute_result":
                        out["execution_count"] = count
                    outputs.append(out)
                elif kind == "error":
                    error = content
                    outputs.append({"output_type": "error", "ename": content["ename"],
                                    "evalue": content["evalue"], "traceback": content["traceback"]})
            cell["outputs"], cell["execution_count"] = outputs, count
            print(f"cell {i} [{count}] {time.time() - t0:7.1f} s", flush=True)
            if error:
                print("ERROR:", error["ename"], error["evalue"])
                ok = False
                break
    finally:
        kc.stop_channels()
        km.shutdown_kernel(now=True)
        path.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return ok


if __name__ == "__main__":
    sys.exit(0 if run(Path(sys.argv[1])) else 1)
