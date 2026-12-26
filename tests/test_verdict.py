"""Tests of src/verdict.py. Synthetic prices only (no file in data/ is read, no notebook is run).

Values marked HAND come from ``experiments/code-b-decisions-f5.md`` (computed outside the repo) or from
the §9 of cards 22-24 and the saved outputs of notebooks 23-24: they are fixed, with fixed tolerances.
"""

import dataclasses
import math
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from src import pooled, report, search, verdict as vd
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
                                     n_trials_after=4, counter_is_floor=True, sharpe_threshold=0.0, n_reps=4,
                                     name="small search", now="2026-12-10 12:00:00+00:00")
    return bars, rep


def edge_bars(mu, sd, seed=0, n=900):
    """Synthetic opens whose open-to-open drift follows every5_rule's position: +mu on the days the rule is
    long, −mu/5 on the others, plus normal noise. The rule stays causal (it reads only the bar's position);
    the edge is built into the synthetic prices, so the report can show a high DSR or a mid percentile."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2018-01-01", periods=n, freq="D", tz="UTC")
    s = ((np.arange(n) // 5) % 2).astype(float)
    held = np.r_[0.0, s[:-1]]                         # the position held from open t to open t+1
    r = np.where(held == 1, mu, -mu * 0.2) + rng.normal(0, sd, n)
    opens = 100 * np.exp(np.r_[0.0, np.cumsum(r[:-1])])
    close = np.r_[opens[1:], opens[-1]]
    return pd.DataFrame({"open": opens, "high": np.maximum(opens, close) * 1.01,
                         "low": np.minimum(opens, close) * 0.99, "close": close}, index=idx)


def edge_report(mu, sd, *, counter_is_floor=True, n_reps=20):
    bars = edge_bars(mu, sd)
    rep = report.build_report(bars, every5_rule, START, END, seeds=SEEDS, n_trials_after=3,
                              counter_is_floor=counter_is_floor, sharpe_threshold=0.5, n_reps=n_reps,
                              name="edge", now="2026-12-10 12:00:00+00:00")
    return bars, rep


@pytest.fixture(scope="module")
def mid():
    """A strategy whose percentile against the max of N is neither 0 nor 100, at N and at N + 6."""
    return edge_report(0.002, 0.02, n_reps=40)


def crit(name, passed, margin=1.5, sens=None, **kw):
    """A criterion; without ``sens`` it declares that it has no sensitivities (R3 finding 10)."""
    if sens is None:
        return Criterion(name, passed, margin, {}, no_sensitivities=True, **kw)
    return Criterion(name, passed, margin, sens, **kw)


N5_OK = report.min_sample_check(800, 40)
N5_FAIL = report.min_sample_check(500, 40)


# --- 1. cards 22-24 as test cases (B8) ------------------------------------------------------------

def test_card_22_known_answer():                                                       # HAND
    """v1.1 re-derivation used as a test case; the card keeps its own label (no re-grading).

    Card 22 writes its outcome as "Confirms / Refutes" the hypothesis and records "outcome 1" (A, B and C
    reproduce); this test translates that into the verdict "confirmed" of ``verdict()``. Known-answer
    criteria have no margin in SE and no sensitivities (B4)."""
    cs = [Criterion(n, True, None, {}) for n in ("A", "B", "C")]
    v = vd.verdict(cs, n5=None, mixed=None, known_answer=True)
    assert v.outcome == "confirmed"
    assert v.firmness == "not applicable (known-answer test)"
    assert v.mixed is None and v.inconclusive_reason is None and v.firm_by is None and v.known_answer
    assert v.text == "confirmed, firmness not applicable (known-answer test)"


def test_card_23_refuted_at_threshold_mixed():                                         # HAND
    """v1.1 re-derivation used as a test case; the card keeps its own label (no re-grading).

    Sensitivities read from the saved outputs of notebooks/23_f42_tsmom20.ipynb, cell index (0-based) 6
    (threshold of (i) 0.677, of (iii) 95)."""
    sens_i = {"log returns": 0.916 > 0.677,          # cell 6, base "Sharpe uncertainty": Sharpe, log returns
              "costs x2": 1.030 > 0.677}             # cell 6, costs × 2 table: strategy Sharpe
    # cell 6, base block "Strategy, block bootstrap seed s: 95% CI [lo, hi]": lower bounds
    for sd, lo in ((23, 0.214), (123, 0.218), (223, 0.246), (323, 0.230), (423, 0.231)):   # HAND
        sens_i[f"bootstrap seed {sd}"] = lo > 0
    cs = [Criterion("(i)", True, 1.10, sens_i),                                        # HAND
          Criterion("(ii)", False, 0.750, {"log returns": False, "costs x2": False}),  # HAND
          Criterion("(iii)", False, 0.024, {"log returns": True, "seed 123": False, "seed 223": False,  # HAND
                                            "seed 323": True, "seed 423": False,
                                            # cell 6, costs × 2 block: benchmark 3, seed 23, percentile 94.3
                                            "costs x2": 94.3 >= 95})]                  # HAND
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
    sens_i = {"log returns": 0.067 > 0.677,          # cell 6, base "Sharpe uncertainty": Sharpe, log returns
              "costs x2": 0.237 > 0.677}             # cell 6, costs × 2 table: strategy Sharpe
    # cell 6, base block "Strategy, block bootstrap seed s: 95% CI [lo, hi]": lower bounds
    for sd, lo in ((24, -0.357), (124, -0.355), (224, -0.348), (324, -0.362), (424, -0.356)):   # HAND
        sens_i[f"bootstrap seed {sd}"] = lo > 0
    # cell 6: base benchmark 3 (seed 24) log-returns percentile 32.8; costs × 2 benchmark 3 percentile 39.9
    sens_iii = {"log returns": 32.8 >= 95, **{f"seed {s}": False for s in (124, 224, 324, 424)},   # HAND
                "costs x2": 39.9 >= 95}                                                # HAND
    cs = [Criterion("(i)", False, 0.969, sens_i),                                      # HAND
          Criterion("(ii)", False, 2.913, {"log returns": dsr_log >= 0.95, "costs x2": dsr_x2 >= 0.95}),  # HAND
          Criterion("(iii)", False, 1.694, sens_iii)]                                  # HAND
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
    (dict(criteria=[crit("a", True, None)], n5=N5_OK, mixed=False), "margin_se must be"),
    (dict(criteria=[crit("a", True, float("nan"))], n5=N5_OK, mixed=False), "margin_se must be"),
    (dict(criteria=[crit("a", True, -float("inf"))], n5=N5_OK, mixed=False), "margin_se must be"),
    (dict(criteria=[crit("a", True, -0.1)], n5=N5_OK, mixed=False), "margin_se must be"),
    (dict(criteria=[Criterion("a", True, 1.5, {})], n5=N5_OK, mixed=False), "no_sensitivities=True"),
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
    with pytest.raises(ValueError, match="non-empty"):
        Criterion("a", True, 1.0, {"x": True}, no_sensitivities=True)
    with pytest.raises(ValueError, match="upper_bound_only"):
        Criterion("a", True, 1.0, {"x": True}, upper_bound_only=1)


# --- R3 findings 1, 2, 3, 10 on synthetic criteria ------------------------------------------------

def test_upper_bound_only_cannot_make_a_confirmation_firm():
    """R3 finding 1 (protocol 5.3.g): with every margin ≥ 1 SE and every sensitivity True, an upper-bound
    DSR turns "confirmed, firm" into "confirmed, at threshold"."""
    sens = {"log returns": True, "costs x2": True}
    firm = [crit("(i)", True, 3.0, sens), crit("(ii)", True, 2.5, sens), crit("(iii)", True, 1.5, sens)]
    assert vd.verdict(firm, n5=N5_OK, mixed=False).text == "confirmed, firm"
    bound = [firm[0], crit("(ii)", True, 2.5, sens, upper_bound_only=True), firm[2]]
    v = vd.verdict(bound, n5=N5_OK, mixed=False)
    assert (v.outcome, v.firmness, v.text) == ("confirmed", "at threshold", "confirmed, at threshold")


def test_upper_bound_only_changes_nothing_in_a_refutation():
    sens = {"log returns": False, "costs x2": False}
    for flag in (False, True):
        v = vd.verdict([crit("(i)", True, 3.0, {"x": True}), crit("(ii)", False, 2.0, sens, upper_bound_only=flag)],
                       n5=N5_OK, mixed=False)
        assert (v.outcome, v.firmness, v.firm_by) == ("refuted", "firm", "(ii)")


def test_infinite_margin_counts_as_firm():
    """R3 finding 2: a DSR of exactly 0 or 1 gives an infinite margin; it is valid and ≥ 1 SE."""
    assert vd.verdict([crit("a", True, math.inf, {"x": True})], n5=N5_OK, mixed=False).text == "confirmed, firm"
    v = vd.verdict([crit("a", False, math.inf, {"x": False})], n5=N5_OK, mixed=False)
    assert (v.firmness, v.firm_by) == ("firm", "a")


def test_one_v_passing_keeps_a_refutation_at_threshold():
    """R3 finding 3 (8.3.a.1 "both V"): (ii) fails by ≥ 1 SE, but with V (a) it would pass."""
    sens = {"log returns": False, "costs x2": False, "V (a)": True, "V (b)": False}
    v = vd.verdict([crit("(i)", True, 2.0, {"x": True}), crit("(ii)", False, 2.0, sens)], n5=N5_OK, mixed=False)
    assert (v.outcome, v.firmness, v.firm_by) == ("refuted", "at threshold", None)
    both_fail = {**sens, "V (a)": False}
    v = vd.verdict([crit("(i)", True, 2.0, {"x": True}), crit("(ii)", False, 2.0, both_fail)], n5=N5_OK, mixed=False)
    assert (v.firmness, v.firm_by) == ("firm", "(ii)")


def test_empty_sensitivities_must_be_declared():
    """R3 finding 10: an empty dict is refused unless declared, or in a known-answer test."""
    with pytest.raises(ValueError, match="no_sensitivities=True"):
        vd.verdict([Criterion("a", False, 3.0, {})], n5=N5_OK, mixed=False)
    v = vd.verdict([Criterion("a", False, 3.0, {}, no_sensitivities=True)], n5=N5_OK, mixed=False)
    assert (v.firmness, v.firm_by) == ("firm", "a")
    assert vd.verdict([Criterion("a", True, None, {})], n5=None, mixed=None, known_answer=True).outcome == "confirmed"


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
        vd.criteria_from_report(rep, sharpe_threshold=0.0, dsr_threshold=0.95, percentile_threshold=95,
                                percentile_source="benchmark 3")
    cs = vd.criteria_from_report(rep, sharpe_threshold=0.0, dsr_threshold=0.95, percentile_threshold=95,
                                 percentile_source="max of N, main")
    cell = rep.base["random"]["max of N, main (N = variants)"]["by_seed"][SEARCH_SEEDS[0]]
    assert cs[2].passed == (cell["percentile"] >= 95)
    assert set(cs[2].sensitivities) == {"log returns", f"seed {SEARCH_SEEDS[1]}", "costs x2"}
    # a search adds both V to (ii) (R3 finding 3)
    d = rep.base["dsr"]
    assert cs[1].sensitivities["V (a)"] == (d["dsr_a"] >= 0.95) and cs[1].sensitivities["V (b)"] == (d["dsr_b"] >= 0.95)
    assert set(cs[1].sensitivities) == {"log returns", "costs x2", "V (a)", "V (b)"}


def test_criteria_from_report_needs_the_stored_threshold(small_search):
    """R3 finding 11: a threshold the report did not store cannot be checked: refused."""
    _, rep = small_search
    no_sharpe = dataclasses.replace(rep, settings={**rep.settings, "sharpe_threshold": None})
    for thr in (0.0, None):
        with pytest.raises(ValueError, match="build the report with the card's thresholds"):
            vd.criteria_from_report(no_sharpe, sharpe_threshold=thr, dsr_threshold=0.95, percentile_threshold=95,
                                    percentile_source="max of N, main")


def test_one_variant_has_no_v_sensitivities(small):
    _, rep = small
    cs = vd.criteria_from_report(rep, sharpe_threshold=0.5, dsr_threshold=0.95, percentile_threshold=95,
                                 percentile_source="benchmark 3")
    assert set(cs[1].sensitivities) == {"log returns", "costs x2"}            # V (a) not applicable (5.3.e)


# Wiring check (R3 finding 5): a fake report where every source has its own value. At each level of the
# thresholds the sources split differently, so a sensitivity that reads the wrong source flips its boolean
# at some level. In a real report dsr_min = min(dsr_a, dsr_b); here the five DSR values are kept distinct on
# purpose, only to tell the sources apart.

FAKE_SEEDS, FAKE_SE = [11, 12, 13], 0.4
SHARPE_LEVELS = [0.3, 0.5, 0.7, 0.9, 1.1, 1.3]        # base 1.0, log 0.6, × 2 0.8
DSR_LEVELS = [0.89, 0.91, 0.93, 0.95, 0.97, 0.99]     # base 0.90, log 0.92, × 2 0.94, V (a) 0.96, V (b) 0.98
PCT_LEVELS = [89, 91, 93, 95, 97, 99]                 # main 90, log 92, seed 12 94, seed 13 96, × 2 98


def _cell(pct, pct_log, thr_sharpe):
    return {"percentile": pct, "percentile_log": pct_log, "threshold_sharpe": thr_sharpe}


def fake_report(*, is_search, thresholds, upper_bound_only):
    decoy = _cell(10.0, 12.0, 2.0)                    # read by mistake → wrong booleans and margins
    main_cell = _cell(90.0, 92.0, 0.7)
    by_seed = {11: main_cell if is_search else _cell(50.0, 51.0, 1.9), 12: _cell(94.0, 0.0, 9.0),
               13: _cell(96.0, 0.0, 9.0)}
    x2_cell = _cell(98.0, 0.0, 3.0)
    x2_by_seed = {11: x2_cell if is_search else _cell(5.0, 0.0, 9.0), 12: _cell(1.0, 0.0, 9.0),
                  13: _cell(2.0, 0.0, 9.0)}
    base = {"rows": {"strategy": {"sharpe": 1.0, "sharpe_se": FAKE_SE}},
            "uncertainty": {"strategy": {"sharpe_log": 0.6,
                                         "ci_bootstrap_by_seed": {11: (0.1, 2.0), 12: (-0.2, 2.0),
                                                                  13: (float("nan"), float("nan"))}}},
            "dsr": {"dsr_min": 0.90, "dsr_a": 0.96, "dsr_b": 0.98},
            "dsr_log": {"dsr_min": 0.92},
            "margins": {"DSR vs threshold": {"upper_bound_only": upper_bound_only}},
            "random": {"benchmark 3": decoy if is_search else main_cell,
                       "max of N, main (N = variants)": {"by_seed": by_seed}}}
    x2 = {"rows": {"strategy": {"sharpe": 0.8}}, "dsr": {"dsr_min": 0.94},
          "random": {"benchmark 3": decoy if is_search else x2_cell,
                     "max of N, main (N = variants)": {"by_seed": x2_by_seed}}}
    sharpe_thr, dsr_thr, pct_thr = thresholds
    settings = {"sharpe_threshold": sharpe_thr, "dsr_threshold": dsr_thr, "percentile_threshold": pct_thr,
                "n_variants": 2 if is_search else 1, "seeds": FAKE_SEEDS, "main seed": 11}
    return SimpleNamespace(base=base, x2=x2, settings=settings, search={"variants": ["a", "b"]} if is_search else None)


@pytest.mark.parametrize("is_search", [False, True])
@pytest.mark.parametrize("level", range(6))
def test_criteria_from_report_wiring(is_search, level):
    t1, t2, t3 = SHARPE_LEVELS[level], DSR_LEVELS[level], PCT_LEVELS[level]
    ub = level % 2 == 0
    rep = fake_report(is_search=is_search, thresholds=(t1, t2, t3), upper_bound_only=ub)
    c1, c2, c3 = vd.criteria_from_report(rep, sharpe_threshold=t1, dsr_threshold=t2, percentile_threshold=t3,
                                         percentile_source="max of N, main" if is_search else "benchmark 3")
    # (i): base 1.0, log 0.6, × 2 0.8; bootstrap lower bounds by seed 0.1 / −0.2 / NaN
    assert c1.passed == (1.0 > t1)
    assert c1.margin_se == pytest.approx(abs(1.0 - t1) / FAKE_SE, abs=FRAC)
    assert c1.sensitivities == {"log returns": 0.6 > t1, "costs x2": 0.8 > t1, "bootstrap seed 11": True,
                                "bootstrap seed 12": False, "bootstrap seed 13": None}
    assert c1.upper_bound_only is False
    # (ii): base 0.90, log 0.92, × 2 0.94, V (a) 0.96, V (b) 0.98 (search only)
    assert c2.passed == (0.90 >= t2)
    assert c2.margin_se == pytest.approx(report.probability_margin(0.90, t2), abs=FRAC)
    want = {"log returns": 0.92 >= t2, "costs x2": 0.94 >= t2}
    if is_search:
        want.update({"V (a)": 0.96 >= t2, "V (b)": 0.98 >= t2})
    assert c2.sensitivities == want
    assert c2.upper_bound_only is ub
    # (iii): main 90 (log 92), seed 12 94, seed 13 96, × 2 98; margin from the main cell's Sharpe at the threshold
    assert c3.passed == (90.0 >= t3)
    assert c3.margin_se == pytest.approx(abs(1.0 - 0.7) / FAKE_SE, abs=FRAC)
    assert c3.sensitivities == {"log returns": 92.0 >= t3, "seed 12": 94.0 >= t3, "seed 13": 96.0 >= t3,
                                "costs x2": 98.0 >= t3}


def test_wiring_levels_separate_every_pair_of_sources():
    """The levels above tell every pair of sources apart: some level gives them different booleans."""
    for values, levels in (((1.0, 0.6, 0.8), SHARPE_LEVELS), ((0.90, 0.92, 0.94, 0.96, 0.98), DSR_LEVELS),
                           ((90, 92, 94, 96, 98), PCT_LEVELS)):
        for i, a in enumerate(values):
            for b in values[i + 1:]:
                assert any((a >= t) != (b >= t) for t in levels)


# End to end (R3 findings 1 and 2): synthetic prices with a built-in edge, a floor counter

def test_upper_bound_dsr_end_to_end_is_never_firm():
    """A high DSR with a floor counter (finite margin ≥ 1 SE): "confirmed, at threshold", never "firm".
    Based on tests/test_report.py::test_dsr_upper_bound_flag."""
    _, rep = edge_report(0.005, 0.015)
    m = rep.base["margins"]["DSR vs threshold"]
    assert rep.base["dsr"]["dsr_min"] >= 0.95 and m["upper_bound_only"] is True
    assert 1 <= m["margin_se"] < math.inf
    cs = vd.criteria_from_report(rep, sharpe_threshold=0.5, dsr_threshold=0.95, percentile_threshold=95,
                                 percentile_source="benchmark 3")
    assert cs[1].upper_bound_only is True
    # everything else would make it firm: every margin ≥ 1 SE and every sensitivity True
    assert all(c.margin_se >= 1 for c in cs) and all(v is True for c in cs for v in c.sensitivities.values())
    v = vd.verdict(cs, n5=rep.n5, mixed=rep.base["mixed"]["mixed"])
    assert (v.outcome, v.firmness) == ("confirmed", "at threshold")
    assert v.text == "confirmed, at threshold"


def test_saturated_dsr_end_to_end_does_not_raise():
    """A DSR of exactly 1.0 gives an infinite margin: verdict(criteria_from_report(...)) works."""
    _, rep = edge_report(0.01, 0.01)
    assert rep.base["dsr"]["dsr_min"] == 1.0
    cs = vd.criteria_from_report(rep, sharpe_threshold=0.5, dsr_threshold=0.95, percentile_threshold=95,
                                 percentile_source="benchmark 3")
    assert cs[1].margin_se == math.inf
    v = vd.verdict(cs, n5=rep.n5, mixed=rep.base["mixed"]["mixed"])
    assert v.outcome == "confirmed" and v.firmness == "at threshold"         # still an upper bound (floor counter)


# --- 4. phase_label (B9): the boundaries of the decisions file ------------------------------------

def a_verdict(outcome, mixed=False, n5=N5_OK):
    """A real Verdict from verdict(): confirmed (one passing criterion) or refuted (one failing)."""
    return vd.verdict([crit("a", outcome == "confirmed", 1.5)], n5=n5, mixed=mixed)


BASE = dict(run_status="run", n5_met=True, n_final=20, dsr_min=0.85, pct_max_n=93,          # HAND
            sharpe_costs_x2=0.4, sharpe_ex_best_year=0.3,                                    # HAND
            sharpe=0.9, sharpe_benchmark=0.7)                                                # protocol 8.4.c (v2.0)
WITHOUT_SHARPES = {"sharpe": None, "sharpe_benchmark": None}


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
    assert set(out["checks"]["pass"]) == {"verdict is confirmed", "not mixed", "dsr_min ≥ 0.95", "sharpe > benchmark"}
    assert set(out["checks"]["indications"]) == {"n5_met", "dsr_min ≥ 0.80", "pct_max_N ≥ 90", "sharpe_costs_x2 > 0",
                                                 "not mixed", "sharpe_ex_best_year > 0", "sharpe > benchmark"}
    old = vd.phase_label(verdict=a_verdict(outcome, mixed), rule="1.3", **{**BASE, **change, **WITHOUT_SHARPES})
    assert old["label"] == label and old["text"] == out["text"]              # the new condition is met: nothing else moved
    for checks in out["checks"].values():
        assert checks.pop("sharpe > benchmark") is True
    assert old == out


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


@pytest.mark.parametrize("key", ["n_final", "dsr_min", "pct_max_n", "sharpe_costs_x2", "sharpe_ex_best_year", "sharpe",
                                 "sharpe_benchmark"])
@pytest.mark.parametrize("bad", [float("nan"), None])
def test_phase_label_refuses_nan_and_none(key, bad):
    with pytest.raises(ValueError, match=f"^{key} must be a number"):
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


# protocol 8.4.c (v2.0), BK15 and BK16: the label also needs a Sharpe above that of the benchmark
@pytest.mark.parametrize("outcome, dsr, label", [("refuted", 0.85, "indications"), ("confirmed", 0.95, "pass")])
def test_a_rule_worse_than_its_benchmark_gets_no_label(outcome, dsr, label):
    """Known answer: worse in Sharpe (0.7 < 0.9) and in money (1,500 < 2,000 USDT) is not "mixed". Before 8.4.c it got the
    label; now it gets "nothing", and the new condition is the only one that fails."""
    mixed = report.is_mixed(0.7, 0.9, 1500.0, 2000.0)
    assert not mixed
    v, base = a_verdict(outcome, bool(mixed)), {**BASE, "dsr_min": dsr}
    out = vd.phase_label(verdict=v, **{**base, "sharpe": 0.7, "sharpe_benchmark": 0.9})
    assert out["label"] == "nothing"
    assert [k for k, met in out["checks"]["indications"].items() if not met] == ["sharpe > benchmark"]
    assert out["checks"]["pass"]["sharpe > benchmark"] is False
    if label == "pass":
        assert [k for k, met in out["checks"]["pass"].items() if not met] == ["sharpe > benchmark"]
    assert vd.phase_label(verdict=v, rule="1.3", **{**base, **WITHOUT_SHARPES})["label"] == label
    assert vd.phase_label(verdict=v, **base)["label"] == label                # the same, above its benchmark


@pytest.mark.parametrize("outcome, dsr, label", [("refuted", 0.85, "indications"), ("confirmed", 0.95, "pass")])
def test_equal_to_the_benchmark_is_not_above(outcome, dsr, label):
    base = {**BASE, "dsr_min": dsr, "sharpe_benchmark": 0.7}
    assert vd.phase_label(verdict=a_verdict(outcome), **{**base, "sharpe": 0.7})["label"] == "nothing"
    assert vd.phase_label(verdict=a_verdict(outcome), **{**base, "sharpe": math.nextafter(0.7, 1)})["label"] == label


def test_both_negative_and_above_the_benchmark_counts():
    """The condition compares two numbers; it does not ask for a positive one."""
    out = vd.phase_label(verdict=a_verdict("refuted"), **{**BASE, "sharpe": -0.1, "sharpe_benchmark": -0.2})
    assert out["label"] == "indications"


def test_the_rule_of_the_label_is_asked_by_name():
    v = a_verdict("refuted")
    for given in ({"sharpe": 0.9}, {"sharpe_benchmark": 0.7}, {"sharpe": 0.9, "sharpe_benchmark": 0.7}):
        with pytest.raises(ValueError, match="does not use sharpe"):
            vd.phase_label(verdict=v, rule="1.3", **{**BASE, **WITHOUT_SHARPES, **given})
    for rule in ("1.2", "2", 2.0, None, ""):
        with pytest.raises(ValueError, match="rule must be one of"):
            vd.phase_label(verdict=v, rule=rule, **BASE)
    without = {k: x for k, x in BASE.items() if k not in WITHOUT_SHARPES}
    with pytest.raises(ValueError, match="^sharpe must be a number"):        # v2.0 is the default and guesses nothing
        vd.phase_label(verdict=v, **without)


@pytest.mark.parametrize("rule", ["2.0", "1.3"])
def test_the_two_sharpes_may_be_missing_when_no_label_is_computed(rule):
    numbers = {k: None for k in BASE if k not in ("run_status", *WITHOUT_SHARPES)}
    out = vd.phase_label(run_status=vd.NOT_RUN_N5, verdict=None, rule=rule, **numbers)
    assert out["label"] == "not evaluable"
    out = vd.phase_label(run_status="run", verdict=a_verdict("confirmed", n5=N5_FAIL), rule=rule, **numbers)
    assert out["label"] == "not evaluable"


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
    rows = rep.base["rows"]
    assert got["sharpe"] == rows["strategy"]["sharpe"] and got["sharpe_benchmark"] == rows["buy & hold"]["sharpe"]
    both = [b["rows"]["buy & hold"]["sharpe"] for b in (rep.base, rep.x2)]
    assert both[0] != both[1] and rows["SMA(20) fixed"]["sharpe"] not in both     # the test tells them apart


def test_inputs_take_another_benchmark_by_its_name(any_report):
    bars, rep = any_report
    n = rep.settings["n_trials_after"]
    base, other = vd.phase_label_inputs(rep, bars, n_final=n), vd.phase_label_inputs(rep, bars, n_final=n,
                                                                                     benchmark="SMA(20) fixed")
    assert other.pop("sharpe_benchmark") == rep.base["rows"]["SMA(20) fixed"]["sharpe"] != base.pop("sharpe_benchmark")
    assert other == base
    for name in ("SMA(20)", "Buy & hold", "strategy", None):
        with pytest.raises(ValueError, match="benchmark must be one of"):
            vd.phase_label_inputs(rep, bars, n_final=n, benchmark=name)


def rising_bars(seed, n=1676):
    """Invented market that rises 0.6 % a day while ``every5_rule`` holds it and 0.3 % on the other days, plus noise. The
    rule picks its days well and still loses to holding always."""
    rng = np.random.default_rng(seed)
    held = np.r_[0.0, ((np.arange(n) // 5) % 2)[:-1]]
    opens = 100 * np.exp(np.r_[0.0, np.cumsum(np.where(held == 1, 0.006, 0.003) + rng.normal(0, 0.02, n))[:-1]])
    close = np.r_[opens[1:], opens[-1]]
    return pd.DataFrame({"open": opens, "high": np.maximum(opens, close) * 1.01, "low": np.minimum(opens, close) * 0.99,
                         "close": close}, index=pd.date_range("2017-06-01", periods=n, freq="D", tz="UTC"))


def one_coin():
    bars = rising_bars(3)
    rep = report.build_report(bars, every5_rule, START, END, seeds=[31], n_trials_after=3, counter_is_floor=True,
                              n_reps=8)
    return rep, vd.phase_label_inputs(rep, bars, n_final=3)


def two_coins():
    bars = {"BTC": rising_bars(3), "ETH": rising_bars(53)}
    lazy = search.Variant("5 of 40 days", rule=lambda b: pd.Series((np.arange(len(b)) % 40 < 5) * 1.0, index=b.index))
    rep = pooled.build_pooled_report(bars, [search.Variant("every 5", rule=every5_rule), lazy], SEARCH_FOLDS,
                                     train_start="2017-09-01", seeds=[41], n_trials_after=3, counter_is_floor=True, n_reps=8)
    return rep, pooled.phase_label_inputs(rep, bars, n_final=3)


@pytest.mark.parametrize("case", [one_coin, two_coins])
def test_the_gap_of_the_old_label_from_a_whole_report(case):
    """BK16 end to end: a real report that is worse than buy & hold in Sharpe and in money, and meets everything else."""
    rep, inputs = case()
    mixed = rep.base["mixed"]
    assert mixed["sharpe_diff"] < 0 and mixed["balance_diff"] < 0 and not mixed["mixed"]
    v = vd.verdict([crit("a", False)], n5=rep.n5, mixed=bool(mixed["mixed"]))
    out = vd.phase_label(run_status="run", verdict=v, **inputs)
    assert out["label"] == "nothing"
    assert [k for k, met in out["checks"]["indications"].items() if not met] == ["sharpe > benchmark"]
    old = {k: x for k, x in inputs.items() if k not in WITHOUT_SHARPES}
    assert vd.phase_label(run_status="run", verdict=v, rule="1.3", **old)["label"] == "indications"


def test_pct_max_n_recomputes_the_report_sensitivity(any_report):
    """Same window, seed and N as the report: the recomputation gives the report's percentile."""
    bars, rep = any_report
    n = rep.settings["n_trials_after"]
    assert vd._pct_max_n(rep, bars, n) == rep.base["random"]["max of N, sensitivity (N = counter after)"]["percentile"]


def test_inputs_larger_counter_recomputes_the_dsr(any_report):
    """R3 finding 4: with N + 6 the DSR is recomputed with N_final (it must go strictly down), and it equals
    the report's own DSR function called with N_final."""
    bars, rep = any_report
    n = rep.settings["n_trials_after"]
    got = vd.phase_label_inputs(rep, bars, n_final=n + 6, n_reps=3)
    assert got["dsr_min"] < rep.base["dsr"]["dsr_min"]
    strat = rep.base["results"]["strategy"]
    if rep.search is None:
        want = report.dsr_block(strat, n_trials_after=n + 6, counter_is_floor=True)["dsr_min"]
    else:
        want = report.search_dsr_block(strat, rep.search["variant_returns"], n_trials_after=n + 6,
                                       counter_is_floor=True)["dsr_min"]
    assert got["dsr_min"] == pytest.approx(want, abs=1e-12)
    assert 0 <= got["pct_max_n"] <= 100 and got["n_final"] == n + 6


def test_inputs_larger_counter_recomputes_the_percentile(mid):
    """R3 finding 4: the percentile uses N = N_final, the report's window and seeds[0]. The fixture's
    percentile is neither 0 nor 100, and it differs between N and N + 6, so reusing the report's counter
    would fail."""
    bars, rep = mid
    n = rep.settings["n_trials_after"]
    got = vd.phase_label_inputs(rep, bars, n_final=n + 6)
    expo = rep.base["results"]["strategy"].daily["executed_position"]
    sims = report.random_sharpes(bars, expo, rep.window["start"], rep.window["end"], n_strategies=n + 6,
                                 n_reps=rep.settings["n_reps"], seed=rep.settings["seeds"][0])
    want = report.percentile_below(rep.base["rows"]["strategy"]["sharpe"], report.max_of_n(sims))
    assert got["pct_max_n"] == want
    assert 0 < want < 100
    at_n = rep.base["random"]["max of N, sensitivity (N = counter after)"]["percentile"]
    assert want != at_n and 0 < at_n < 100
    assert got["dsr_min"] < rep.base["dsr"]["dsr_min"]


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
