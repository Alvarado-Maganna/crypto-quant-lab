"""Tests of the myth kitchen launcher (``scripts/run_myths.py``; MK12-MK14) with a tiny toy run (root seed 4242)."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO / "scripts"))

import run_myths as R  # noqa: E402

COMMIT = "a" * 40
PROGRESS = re.compile(r"blocks done: \d+ / \d+")
REFERENCE_SPEC = R.reference_spec            # kept before any monkeypatch (tiny must not call a patched one)


def tiny(**over):
    spec = REFERENCE_SPEC()
    spec.update(root=4242, n_markets=4, block=2, n_steps=12)
    spec.update(over)
    return spec


def _npz(path):
    with np.load(path, allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def _same_results(a: Path, b: Path):
    ra, rb = (json.loads((p / "results.json").read_text(encoding="utf-8")) for p in (a, b))
    for key in ("summary", "filter", "checks", "floored", "seed", "per_market_npz"):
        assert ra[key] == rb[key], key
    na, nb = _npz(a / "per_market.npz"), _npz(b / "per_market.npz")
    assert na.keys() == nb.keys()
    for k in na:
        np.testing.assert_array_equal(na[k], nb[k])


def test_reference_specification():
    spec = R.reference_spec()
    assert spec["root"] == 20261222 and spec["n_markets"] == 2_000 and spec["block"] == 100
    assert spec["n_steps"] == 12_960 and spec["kinds"] == ["fair", "rebound", "streaks"]
    assert spec["cost_scales"] == [0.0, 1.0, 2.0] and len(spec["accounts"]) == 23
    assert R.n_blocks(spec) == 20


def test_one_and_several_processes_and_a_cut_give_the_same_run(tmp_path):
    lines = []
    p1, _ = R.run_myths(tmp_path / "one", tiny(), commit=COMMIT, workers=1, progress=lines.append)
    R.run_myths(tmp_path / "many", tiny(), commit=COMMIT, workers=2, progress=lines.append)
    assert R.run_myths(tmp_path / "cut", tiny(), commit=COMMIT, workers=1, progress=lines.append,
                       stop_after=2) is None
    assert len(list((tmp_path / "cut" / "blocks").rglob("*.npz"))) == 2
    assert not list((tmp_path / "cut").rglob("*.tmp"))
    R.run_myths(tmp_path / "cut", tiny(), commit=COMMIT, workers=2, progress=lines.append)
    _same_results(tmp_path / "one", tmp_path / "many")
    _same_results(tmp_path / "one", tmp_path / "cut")
    assert all(PROGRESS.fullmatch(x) for x in lines)                    # only progress, no result
    manifest = json.loads((tmp_path / "cut" / "run.json").read_text(encoding="utf-8"))
    assert len(manifest["launches_utc"]) == 2
    res = json.loads(p1.read_text(encoding="utf-8"))
    assert res["per_market_npz"]["sha256"] == R.sha256(tmp_path / "one" / "per_market.npz")
    assert res["seed"]["root"] == 4242 and set(res["floored"]) == {"fair", "rebound", "streaks"}
    assert "not BTC" in res["limits"] and set(res["filter"]) == set(R.M.MYTHS)
    assert set(res["checks"]) == {"mk12a", "mk12b", "pass"}
    assert res["checks"]["mk12a"]["max_rel_diff"] <= 1e-9
    assert "martingale_10x" not in res["checks"]["mk12b"]["accounts"]   # only the 1x accounts
    assert len(res["checks"]["mk12b"]["accounts"]) == 22


def test_a_block_does_not_depend_on_the_run(tmp_path):
    """Market i is the same whatever block it falls in (MK1): blocks of 2 and of 4 give the same markets."""
    R.run_myths(tmp_path / "a", tiny(), commit=COMMIT, workers=1, progress=lambda s: None)
    R.run_myths(tmp_path / "b", tiny(block=4), commit=COMMIT, workers=1, progress=lambda s: None)
    na, nb = _npz(tmp_path / "a" / "per_market.npz"), _npz(tmp_path / "b" / "per_market.npz")
    for k in na:
        np.testing.assert_array_equal(na[k], nb[k])


def test_run_refuses_another_commit_specification_or_environment(tmp_path, monkeypatch):
    R.run_myths(tmp_path, tiny(), commit=COMMIT, workers=1, progress=lambda s: None, stop_after=1)
    with pytest.raises(R.RunRefused, match="commit"):
        R.run_myths(tmp_path, tiny(), commit="b" * 40, workers=1, progress=lambda s: None)
    with pytest.raises(R.RunRefused, match="specification"):
        R.run_myths(tmp_path, tiny(root=1), commit=COMMIT, workers=1, progress=lambda s: None)
    real = R.versions()
    monkeypatch.setattr(R, "versions", lambda: {**real, "python": "0.0.0"})
    with pytest.raises(R.RunRefused, match="started with"):
        R.run_myths(tmp_path, tiny(), commit=COMMIT, workers=1, progress=lambda s: None)


def test_finish_refuses_a_block_missing_extra_or_renamed(tmp_path):
    out = tmp_path / "run"
    R.run_myths(out, tiny(), commit=COMMIT, workers=1, progress=lambda s: None)
    first = R.block_path(out, "fair", 0)
    data = first.read_bytes()
    first.unlink()
    with pytest.raises(R.RunRefused, match="missing"):
        R.finish(out, tiny(), commit=COMMIT)
    first.write_bytes(data)
    extra = R.block_path(out, "fair", 7)
    extra.write_bytes(data)
    with pytest.raises(R.RunRefused, match="not in the specification"):
        R.finish(out, tiny(), commit=COMMIT)
    extra.unlink()
    R.block_path(out, "fair", 1).write_bytes(data)                     # block 0 saved under the name of block 1
    with pytest.raises(R.RunRefused, match="does not match"):
        R.finish(out, tiny(), commit=COMMIT)


def test_main_prints_only_progress_checks_and_the_path(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(R, "reference_spec", tiny)
    monkeypatch.setattr(R, "check_repo", lambda repo, commit: commit)
    assert R.main(["--run", "--commit", COMMIT, "--out", str(tmp_path / "out"), "--workers", "1"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == R.START_MESSAGE
    assert re.fullmatch(r"checks: (PASS|FAIL)", lines[-2]) and lines[-1].startswith("written: ")
    assert all(PROGRESS.fullmatch(x) for x in lines[1:-2])


def test_main_refuses_an_out_folder_inside_the_repo_and_a_short_commit(monkeypatch):
    with pytest.raises(R.RunRefused):
        R.check_out_dir(REPO / "experiments" / "x")
    with pytest.raises(R.RunRefused):
        R.check_repo(REPO, "abc")
    with pytest.raises(SystemExit):
        R.main(["--run", "--commit", COMMIT])


def test_checks_fail_on_a_broken_identity_or_a_mean_far_from_zero():
    n = 50
    res = {"fair": {(a, s): {"mean_daily": np.r_[np.full(n // 2, 1e-4), np.full(n // 2, -1e-4)]}
                    for a in R.M.ACCOUNTS for s in R.M.COST_SCALES}}
    ok = R.checks(res, {"fair": [1e-12]})
    assert ok["pass"]
    assert not R.checks(res, {"fair": [1e-8]})["pass"]
    res["fair"][("grid", 0.0)]["mean_daily"] = np.full(n, 1e-4) + np.linspace(0, 1e-6, n)
    bad = R.checks(res, {"fair": [0.0]})
    assert not bad["pass"] and not bad["mk12b"]["accounts"]["grid"]["pass"]


def test_time_prints_no_result(capsys):
    got = R.time_myths(workers=2, spec=tiny())
    text = capsys.readouterr().out
    assert got["one"] > 0 and got["wall"] > 0
    for name in R.M.ACCOUNTS:
        assert name not in text
    assert "sharpe" not in text.lower() and "final" not in text.lower()
