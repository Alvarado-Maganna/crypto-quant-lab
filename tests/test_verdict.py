"""Tests of src/verdict.py. Synthetic prices only (no file in data/ is read, no notebook is run).

Values marked HAND come from ``experiments/code-b-decisions-f5.md`` (computed outside the repo) or from
the §9 of cards 22-24 and the saved outputs of notebooks 23-24: they are fixed, with fixed tolerances.
"""

import numpy as np
import pandas as pd
import pytest

from src import report, search, verdict as vd
from src.long_flat import sma_signal
from src.verdict import Criterion

FRAC = 1e-9


# --- synthetic data -------------------------------------------------------------------------------

def gbm_bars(seed, n=900, sigma=0.03, start="2018-01-01"):
    rng = np.random.default_rng(seed)
    idx = pd.date_range(start, periods=n, freq="D", tz="UTC")
    close = 100 * np.exp(np.cumsum(rng.normal(0.0005, sigma, n)))
    open_ = np.r_[100.0, close[:-1]]
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close) * 1.01,
                         "low": np.minimum(open_, close) * 0.99, "close": close}, index=idx)


def every5_rule(bars):
    """Long 5 days, flat 5 days, by position only (causal, binary)."""
    return pd.Series(((np.arange(len(bars)) // 5) % 2).astype(float), index=bars.index)


START, END = "2018-01-25", "2020-06-01"
SEEDS = [31, 32]


@pytest.fixture(scope="module")
def small():
    bars = gbm_bars(5)
    rep = report.build_report(bars, every5_rule, START, END, seeds=SEEDS, n_trials_after=3, counter_is_floor=True,
                              sharpe_threshold=0.5, n_reps=6, name="every 5 days", now="2026-12-10 12:00:00+00:00")
    return bars, rep


SEARCH_FOLDS = [("2019-01-01", "2020-01-01"), ("2020-01-01", "2021-01-01"), ("2021-01-01", "2022-01-01")]
SEARCH_SEEDS = [41, 42]


@pytest.fixture(scope="module")
def small_search():
    bars = gbm_bars(4, n=1676, start="2017-06-01")
    variants = [search.Variant("SMA(20)", rule=lambda b: sma_signal(b["close"], window=20)),
                search.Variant("SMA(40)", rule=lambda b: sma_signal(b["close"], window=40))]
    rep = report.build_search_report(bars, variants, SEARCH_FOLDS, train_start="2017-09-01", seeds=SEARCH_SEEDS,
                                     n_trials_after=4, counter_is_floor=True, n_reps=4, name="small search",
                                     now="2026-12-10 12:00:00+00:00")
    return bars, rep


def crit(name, passed, margin=1.5, sens=None):
    return Criterion(name, passed, margin, {} if sens is None else sens)


N5_OK = report.min_sample_check(800, 40)
N5_FAIL = report.min_sample_check(500, 40)


# --- 1. cards 22-24 as test cases (B8) ------------------------------------------------------------

def test_card_22_known_answer():                                                       # HAND
    """v1.1 re-derivation used as a test case; the card keeps its own label (no re-grading)."""
    cs = [Criterion(n, True, None, {}) for n in ("A", "B", "C")]
    v = vd.verdict(cs, n5=None, mixed=None, known_answer=True)
    assert v.outcome == "confirmed"
    assert v.firmness == "not applicable (known-answer test)"
    assert v.mixed is None and v.inconclusive_reason is None and v.firm_by is None and v.known_answer
    assert v.text == "confirmed, firmness not applicable (known-answer test)"


def test_card_23_refuted_at_threshold_mixed():                                         # HAND
    """v1.1 re-derivation used as a test case; the card keeps its own label (no re-grading)."""
    cs = [Criterion("(i)", True, 1.10, {}),                                            # HAND
          Criterion("(ii)", False, 0.750, {"log returns": False, "costs x2": False}),  # HAND
          Criterion("(iii)", False, 0.024, {"log returns": True, "seed 123": False, "seed 223": False,  # HAND
                                            "seed 323": True, "seed 423": False})]
    n5 = report.min_sample_check(2160, 116)                                            # HAND
    mixed = report.is_mixed(0.115, 0.0, -2563.56, 0.0)                                 # HAND
    v = vd.verdict(cs, n5=n5, mixed=mixed)
    assert (v.outcome, v.firmness, v.mixed, v.firm_by) == ("refuted", "at threshold", True, None)
    assert v.text == "refuted, at threshold, mixed"


def test_card_24_refuted_firm_not_mixed():                                             # HAND
    """v1.1 re-derivation used as a test case; the card keeps its own label (no re-grading)."""
    # notebooks/24_f44_zscore.ipynb, saved outputs of cell index (0-based) 6: base block "Log returns
    # (sensitivity): DSR ≤ 0.041" and costs × 2 block "DSR ≤ 0.090"; both below the 0.95 threshold
    dsr_log, dsr_x2 = 0.041, 0.090                                                     # HAND
    cs = [Criterion("(i)", False, 0.969, {}),                                          # HAND
          Criterion("(ii)", False, 2.913, {"log returns": dsr_log >= 0.95, "costs x2": dsr_x2 >= 0.95}),  # HAND
          Criterion("(iii)", False, 1.694, {f"seed {s}": False for s in (124, 224, 324, 424)})]  # HAND
    n5 = report.min_sample_check(2160, 33)                                             # HAND
    mixed = report.is_mixed(-0.740, 0.0, -11428.31, 0.0)                               # HAND
    v = vd.verdict(cs, n5=n5, mixed=mixed)
    assert (v.outcome, v.firmness, v.mixed, v.firm_by) == ("refuted", "firm", False, "(ii)")
    assert v.text == "refuted, firm"


# --- 2. synthetic cases ---------------------------------------------------------------------------

def test_n5_forced_wins_over_everything():
    cs = [crit("a", True, 3.0, {"x": True})]
    v = vd.verdict(cs, n5=N5_FAIL, mixed=True, card_inconclusive=True)
    assert (v.outcome, v.inconclusive_reason, v.firmness) == ("inconclusive", "N5", None)
    assert v.text == "inconclusive (N5), mixed"


def test_card_inconclusive():
    v = vd.verdict([crit("a", False, 3.0)], n5=N5_OK, mixed=False, card_inconclusive=True)
    assert (v.outcome, v.inconclusive_reason, v.firmness, v.text) == ("inconclusive", "card", None,
                                                                      "inconclusive (card)")


def test_confirmed_firm():
    cs = [crit("a", True, 1.2, {"x": True, "y": True}), crit("b", True, 2.0, {"z": True})]
    v = vd.verdict(cs, n5=N5_OK, mixed=False)
    assert (v.outcome, v.firmness, v.text) == ("confirmed", "firm", "confirmed, firm")


def test_confirmed_at_threshold_by_an_undefined_sensitivity():
    cs = [crit("a", True, 1.2, {"x": True, "bootstrap seed 1": None}), crit("b", True, 2.0)]
    v = vd.verdict(cs, n5=N5_OK, mixed=False)
    assert (v.outcome, v.firmness) == ("confirmed", "at threshold")


def test_confirmed_at_threshold_by_a_small_margin():
    v = vd.verdict([crit("a", True, 0.99), crit("b", True, 5.0)], n5=N5_OK, mixed=False)
    assert v.firmness == "at threshold"


def test_margin_exactly_one_counts_as_firm():
    assert vd.verdict([crit("a", True, 1.0)], n5=N5_OK, mixed=False).firmness == "firm"
    v = vd.verdict([crit("a", False, 1.0, {"x": False})], n5=N5_OK, mixed=False)
    assert (v.firmness, v.firm_by) == ("firm", "a")


def test_refuted_at_threshold_by_an_undefined_sensitivity():
    v = vd.verdict([crit("a", False, 3.0, {"x": False, "y": None})], n5=N5_OK, mixed=False)
    assert (v.outcome, v.firmness, v.firm_by) == ("refuted", "at threshold", None)


def test_refuted_firm_by_is_the_first_in_order():
    cs = [crit("a", True, 3.0), crit("b", False, 2.0, {"x": False}), crit("c", False, 4.0, {"x": False})]
    assert vd.verdict(cs, n5=N5_OK, mixed=False).firm_by == "b"


def test_refuted_firm_needs_a_failing_criterion_with_a_firm_margin():
    cs = [crit("a", False, 0.5, {"x": False}), crit("b", True, 9.0)]
    assert vd.verdict(cs, n5=N5_OK, mixed=False).firmness == "at threshold"


@pytest.mark.parametrize("kwargs, match", [
    (dict(criteria=[], n5=N5_OK, mixed=False), "at least one criterion"),
    (dict(criteria=[crit("a", True), crit("a", False)], n5=N5_OK, mixed=False), "unique"),
    (dict(criteria=[crit("a", True)], n5=None, mixed=False), "min_sample_check"),
    (dict(criteria=[crit("a", True)], n5=N5_OK, mixed=None), "mixed must be a bool"),
    (dict(criteria=[Criterion("a", True, None, {})], n5=N5_OK, mixed=False), "finite number"),
    (dict(criteria=[crit("a", True, float("nan"))], n5=N5_OK, mixed=False), "finite number"),
    (dict(criteria=[crit("a", True, float("inf"))], n5=N5_OK, mixed=False), "finite number"),
    (dict(criteria=[crit("a", True, -0.1)], n5=N5_OK, mixed=False), "finite number"),
    (dict(criteria=[crit("a", True)], n5=N5_OK, mixed=False, known_answer=True), "known-answer"),
])
def test_verdict_validation(kwargs, match):
    cs = kwargs.pop("criteria")
    with pytest.raises(ValueError, match=match):
        vd.verdict(cs, **kwargs)


def test_criterion_validation():
    with pytest.raises(ValueError):
        Criterion("a", 1, 1.0, {})
    with pytest.raises(ValueError):
        Criterion("a", True, 1.0, {"x": 0.5})
    with pytest.raises(ValueError):
        Criterion("", True, 1.0, {})


# --- 3. criteria_from_report (B7) -----------------------------------------------------------------

def test_criteria_from_report_match_the_report(small):
    _, rep = small
    cs = vd.criteria_from_report(rep, sharpe_threshold=0.5, dsr_threshold=0.95, percentile_threshold=95,
                                 percentile_source="benchmark 3")
    c1, c2, c3 = cs
    b, x2 = rep.base, rep.x2
    sr, se = b["rows"]["strategy"]["sharpe"], b["rows"]["strategy"]["sharpe_se"]
    unc = b["uncertainty"]["strategy"]
    assert [c.name for c in cs] == ["Sharpe > threshold", "DSR ≥ threshold", "percentile ≥ threshold"]
    # (i)
    assert c1.passed == (sr > 0.5)
    assert c1.margin_se == pytest.approx(abs(b["margins"]["Sharpe vs card threshold"]["margin_se"]), abs=FRAC)
    assert c1.sensitivities["log returns"] == (unc["sharpe_log"] > 0.5)
    assert c1.sensitivities["costs x2"] == (x2["rows"]["strategy"]["sharpe"] > 0.5)
    for sd in SEEDS:
        assert c1.sensitivities[f"bootstrap seed {sd}"] == (unc["ci_bootstrap_by_seed"][sd][0] > 0)
    # (ii)
    assert c2.passed == (b["dsr"]["dsr_min"] >= 0.95)
    assert c2.margin_se == pytest.approx(b["margins"]["DSR vs threshold"]["margin_se"], abs=FRAC)
    assert c2.sensitivities == {"log returns": b["dsr_log"]["dsr_min"] >= 0.95,
                                "costs x2": x2["dsr"]["dsr_min"] >= 0.95}
    # (iii)
    b3 = b["random"]["benchmark 3"]
    assert c3.passed == (b3["percentile"] >= 95)
    assert c3.margin_se == pytest.approx(abs(sr - b3["threshold_sharpe"]) / se, abs=FRAC)
    by_seed = b["random"]["max of N, main (N = variants)"]["by_seed"]
    assert c3.sensitivities == {"log returns": b3["percentile_log"] >= 95,
                                f"seed {SEEDS[1]}": by_seed[SEEDS[1]]["percentile"] >= 95,
                                "costs x2": x2["random"]["benchmark 3"]["percentile"] >= 95}
    # with one variant "max of N, main" is benchmark 3 of each seed
    alt = vd.criteria_from_report(rep, sharpe_threshold=0.5, dsr_threshold=0.95, percentile_threshold=95,
                                  percentile_source="max of N, main")
    assert alt[2] == c3
    # the criteria feed verdict() directly
    v = vd.verdict(cs, n5=rep.n5, mixed=b["mixed"]["mixed"])
    assert v.outcome in vd.OUTCOMES


def test_criteria_from_report_refuses_another_threshold(small):
    _, rep = small
    for kw in (dict(sharpe_threshold=0.4, dsr_threshold=0.95, percentile_threshold=95),
               dict(sharpe_threshold=0.5, dsr_threshold=0.90, percentile_threshold=95),
               dict(sharpe_threshold=0.5, dsr_threshold=0.95, percentile_threshold=90)):
        with pytest.raises(ValueError, match="differs from the report"):
            vd.criteria_from_report(rep, percentile_source="benchmark 3", **kw)
    with pytest.raises(ValueError, match="percentile_source"):
        vd.criteria_from_report(rep, sharpe_threshold=0.5, dsr_threshold=0.95, percentile_threshold=95,
                                percentile_source="median")


def test_benchmark_3_refused_for_a_search(small_search):
    _, rep = small_search
    with pytest.raises(ValueError, match="single variant"):
        vd.criteria_from_report(rep, sharpe_threshold=None, dsr_threshold=0.95, percentile_threshold=95,
                                percentile_source="benchmark 3")
    cs = vd.criteria_from_report(rep, sharpe_threshold=0.0, dsr_threshold=0.95, percentile_threshold=95,
                                 percentile_source="max of N, main")
    cell = rep.base["random"]["max of N, main (N = variants)"]["by_seed"][SEARCH_SEEDS[0]]
    assert cs[2].passed == (cell["percentile"] >= 95)
    assert set(cs[2].sensitivities) == {"log returns", f"seed {SEARCH_SEEDS[1]}", "costs x2"}


# --- 4. phase_label (B9): the boundaries of the decisions file ------------------------------------

def a_verdict(outcome, mixed=False, n5=N5_OK):
    """A real Verdict from verdict(): confirmed (one passing criterion) or refuted (one failing)."""
    return vd.verdict([crit("a", outcome == "confirmed", 1.5)], n5=n5, mixed=mixed)


BASE = dict(run_status="run", n5_met=True, n_final=20, dsr_min=0.85, pct_max_n=93,          # HAND
            sharpe_costs_x2=0.4, sharpe_ex_best_year=0.3)                                    # HAND


@pytest.mark.parametrize("outcome, mixed, change, label", [
    ("refuted", False, {}, "indications"),                                                   # HAND base
    ("confirmed", False, {"dsr_min": 0.95}, "pass"),                                         # HAND
    ("confirmed", True, {"dsr_min": 0.95}, "nothing"),                                       # HAND
    ("confirmed", False, {"dsr_min": 0.949}, "indications"),                                 # HAND
    ("refuted", False, {"dsr_min": 0.80}, "indications"),                                    # HAND
    ("refuted", False, {"dsr_min": 0.7999}, "nothing"),                                      # HAND
    ("refuted", False, {"pct_max_n": 90}, "indications"),                                    # HAND
    ("refuted", False, {"pct_max_n": 89.9}, "nothing"),                                      # HAND
    ("refuted", False, {"sharpe_costs_x2": 0.0}, "nothing"),                                 # HAND
    ("refuted", False, {"sharpe_ex_best_year": 0.0}, "nothing"),                             # HAND
    ("refuted", False, {"sharpe_ex_best_year": -0.1}, "nothing"),                            # HAND
])
def test_phase_label_boundaries(outcome, mixed, change, label):
    out = vd.phase_label(verdict=a_verdict(outcome, mixed), **{**BASE, **change})
    assert out["label"] == label
    assert "DSR ≤" in out["text"] and "N = 20" in out["text"]
    assert out["text"] == f"{label} (DSR ≤ {out['dsr_min']:.3f}, N = 20)"
    assert set(out["checks"]["pass"]) == {"verdict is confirmed", "not mixed", "dsr_min ≥ 0.95"}
    assert set(out["checks"]["indications"]) == {"n5_met", "dsr_min ≥ 0.80", "pct_max_N ≥ 90", "sharpe_costs_x2 > 0",
                                                 "not mixed", "sharpe_ex_best_year > 0"}


def test_phase_label_not_run():                                                              # HAND
    out = vd.phase_label(run_status=vd.NOT_RUN_N5, verdict=None, n5_met=None, n_final=None, dsr_min=None,
                         pct_max_n=None, sharpe_costs_x2=None, sharpe_ex_best_year=None)
    assert vd.NOT_RUN_N5 == "not run — N5 by design"
    assert out["label"] == "not evaluable" and out["text"] == "not evaluable (not run — N5 by design)"


def test_phase_label_inconclusive_by_n5():                                                   # HAND
    v = a_verdict("confirmed", n5=N5_FAIL)
    out = vd.phase_label(verdict=v, **{**BASE, "n5_met": False})
    assert out["label"] == "not evaluable" and out["text"] == "not evaluable (DSR ≤ 0.850, N = 20)"
    out = vd.phase_label(verdict=v, **{**BASE, "n5_met": None, "dsr_min": None, "pct_max_n": None})
    assert out["label"] == "not evaluable" and out["text"] == "not evaluable (inconclusive: N5)"


@pytest.mark.parametrize("key", ["n_final", "dsr_min", "pct_max_n", "sharpe_costs_x2", "sharpe_ex_best_year"])
@pytest.mark.parametrize("bad", [float("nan"), None])
def test_phase_label_refuses_nan_and_none(key, bad):
    with pytest.raises(ValueError, match=key):
        vd.phase_label(verdict=a_verdict("refuted"), **{**BASE, key: bad})


def test_phase_label_errors():
    card = vd.verdict([crit("a", True)], n5=N5_OK, mixed=False, card_inconclusive=True)
    with pytest.raises(ValueError, match="owner decides"):
        vd.phase_label(verdict=card, **BASE)
    with pytest.raises(ValueError, match="n5_met is False"):
        vd.phase_label(verdict=a_verdict("refuted"), **{**BASE, "n5_met": False})
    with pytest.raises(ValueError, match="n5_met is True"):
        vd.phase_label(verdict=a_verdict("refuted", n5=N5_FAIL), **BASE)
    with pytest.raises(ValueError, match="run_status"):
        vd.phase_label(verdict=a_verdict("refuted"), **{**BASE, "run_status": "not run"})
    known = vd.verdict([Criterion("a", True, None, {})], n5=None, mixed=None, known_answer=True)
    with pytest.raises(ValueError, match="known-answer"):
        vd.phase_label(verdict=known, **BASE)
    with pytest.raises(ValueError, match="verdict"):
        vd.phase_label(verdict=None, **BASE)


def test_phase_label_never_changes_the_verdict():
    v = a_verdict("refuted")
    before = repr(v)
    vd.phase_label(verdict=v, **BASE)
    assert repr(v) == before


# --- 5. phase_label_inputs (B10) ------------------------------------------------------------------

@pytest.fixture(scope="module", params=["variant", "search"])
def any_report(request, small, small_search):
    return small if request.param == "variant" else small_search


def test_inputs_reuse_the_report_at_the_same_counter(any_report):
    bars, rep = any_report
    n = rep.settings["n_trials_after"]
    got = vd.phase_label_inputs(rep, bars, n_final=n)
    assert got["dsr_min"] == rep.base["dsr"]["dsr_min"]
    assert got["pct_max_n"] == rep.base["random"]["max of N, sensitivity (N = counter after)"]["percentile"]
    assert got["sharpe_costs_x2"] == rep.x2["rows"]["strategy"]["sharpe"]
    assert got["sharpe_ex_best_year"] == rep.base["ex_best_year"]["sharpe_ex_best_year"]
    assert got["n5_met"] == (not rep.n5["inconclusive_forced"]) and got["n_final"] == n


def test_pct_max_n_recomputes_the_report_sensitivity(any_report):
    """Same window, seed and N as the report: the recomputation gives the report's percentile."""
    bars, rep = any_report
    n = rep.settings["n_trials_after"]
    assert vd._pct_max_n(rep, bars, n) == rep.base["random"]["max of N, sensitivity (N = counter after)"]["percentile"]


def test_inputs_larger_counter_does_not_raise_the_dsr(any_report):
    bars, rep = any_report
    n = rep.settings["n_trials_after"]
    got = vd.phase_label_inputs(rep, bars, n_final=n + 6, n_reps=3)
    assert got["dsr_min"] <= rep.base["dsr"]["dsr_min"] + FRAC
    assert 0 <= got["pct_max_n"] <= 100 and got["n_final"] == n + 6


def test_inputs_smaller_counter_raises(any_report):
    bars, rep = any_report
    with pytest.raises(ValueError, match="never goes down"):
        vd.phase_label_inputs(rep, bars, n_final=rep.settings["n_trials_after"] - 1)


def test_inputs_feed_phase_label(small):
    bars, rep = small
    cs = vd.criteria_from_report(rep, sharpe_threshold=0.5, dsr_threshold=0.95, percentile_threshold=95,
                                 percentile_source="benchmark 3")
    v = vd.verdict(cs, n5=rep.n5, mixed=rep.base["mixed"]["mixed"])
    inputs = vd.phase_label_inputs(rep, bars, n_final=rep.settings["n_trials_after"])
    out = vd.phase_label(run_status="run", verdict=v, **inputs)
    assert out["label"] in vd.LABELS
