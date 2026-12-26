"""Mechanical verdict of ``docs/evaluation-protocol.md`` (8.2, 8.3.c, 8.4.b, 4.3.b) and the phase
label of ``experiments/phase-5-plan.md`` (``c2110b0``, D10).

Design decisions: ``experiments/code-b-decisions-f5.md`` (B1-B10). The engine's verdict never changes
because of the phase label: ``phase_label`` only reads it.

- ``verdict(criteria, *, n5, mixed, ...)`` is a pure function of the card's criteria (B2): the
  report gives margins and flags, never the verdict; the thresholds come from the card (8.1).
- ``criteria_from_report`` builds the three criteria of cards 23-24 from a ``report.ProtocolReport``
  (B7): (i) net annual Sharpe > threshold, (ii) minimum DSR ≥ threshold, (iii) percentile ≥ threshold.
- ``phase_label`` and ``phase_label_inputs``: the plan's label (B9, B10). Since protocol v2.0 (8.4.c; BK15 of
  ``experiments/phase-8-m2-decisions.md``) "indications" and "pass" also need a net Sharpe above that of the benchmark; the
  rule before it is asked for by name (``rule="1.3"``).

Order of the verdict (8.2): (1) N5 not met (4.3.b, 8.2.b) → "inconclusive", reason "N5", checked
first; (2) the card's own decision table says inconclusive → "inconclusive", reason "card"; (3) every
criterion passes → "confirmed"; (4) otherwise "refuted".

Firmness (8.3.c), with an undefined sensitivity (None) counted as a flip that never helps (B3):

- "confirmed" is "firm" only if every criterion has ``margin_se`` ≥ 1 and every sensitivity of every
  criterion is True; otherwise "at threshold". A passing criterion with ``upper_bound_only`` (a DSR
  computed with a floor counter is only an upper bound, protocol 5.3.g) counts as a margin < 1 here: an
  upper bound cannot show a firm pass (R3 finding 1). It changes nothing in a "refuted": if the upper
  bound fails, the real value fails too.
- "refuted" is "firm" if some failing criterion has ``margin_se`` ≥ 1 and is False in every one of its
  sensitivities (None is not a failure); ``firm_by`` names the first such criterion, in the given
  order. Otherwise "at threshold".
- A criterion with no sensitivities must say so with ``no_sensitivities=True`` (R3 finding 10); it then
  passes the "every sensitivity" test vacuously (Python ``all`` of an empty list). An empty dict without
  the flag raises ``ValueError``, except in a known-answer test.
- ``margin_se`` may be +inf (a DSR of exactly 0 or 1, ``report.probability_margin``): it counts as
  ≥ 1 SE (R3 finding 2). NaN and negative margins are refused.
- "inconclusive" has no firmness (8.3.c).

"mixed" (8.4.b, B6) is a required bool shown next to any outcome.

**Known-answer test (B4):** ``known_answer=True`` (card 22: the verdict is about the engine). Card 22
reproduces benchmark 1 (buy & hold) and benchmark 2 (SMA(20)), and:

- **no N5**: protocol 4.3.b applies "for strategies (not benchmarks)", and §6 says "the minimum sample
  of 4.3.b does not apply to them" (the benchmarks);
- **no "mixed"**: 8.4.b compares "the strategy" with a benchmark, and card 22 tests no strategy;
- **firmness "not applicable (known-answer test)"** *[owner]*: 8.3.a.2 measures margins in SE and card 22
  has no criterion in SE; protocol v1.1 8.3.c did not cover known-answer tests. Protocol v1.2 (TX2) now
  states it: a known-answer test checks the machinery, its firmness is "not applicable (known-answer test)",
  it gets no label and it adds 0 trials.

``run_status`` (Phase 6 plan D13; decision C14): "run", or one of the "not run — <reason>" values of
``NOT_RUN_STATUSES`` (data gate, N5 by design, cost gate, condition not met), which all give "not
evaluable"; any other text raises ``ValueError``. ``_pct_max_n`` reruns the random benchmark on the report's
own bar size with the per-bar exposure (C8), so an intraday report's percentile is reproduced too.

Synthetic data only in the tests. Times in UTC.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from src import report as rp

OUTCOMES = ("confirmed", "refuted", "inconclusive")
FIRM, AT_THRESHOLD = "firm", "at threshold"
KNOWN_ANSWER_FIRMNESS = "not applicable (known-answer test)"
REASON_N5, REASON_CARD = "N5", "card"
PERCENTILE_SOURCES = ("benchmark 3", "max of N, main")
FIRM_MARGIN_SE = 1.0                 # protocol 8.3.a, point 2: a margin of at least 1 SE

CRITERION_SHARPE = "Sharpe > threshold"
CRITERION_DSR = "DSR ≥ threshold"
CRITERION_PERCENTILE = "percentile ≥ threshold"


# --- 1. Criterion and Verdict ---------------------------------------------------------------------

@dataclass(frozen=True)
class Criterion:
    """One pre-registered criterion of a card (protocol 8.1, B3).

    - ``name``: unique inside a verdict;
    - ``passed``: the criterion is met on the main numbers;
    - ``margin_se``: absolute distance to the threshold in SE units (protocol 8.3.a, point 2), a finite
      number ≥ 0; None only in a known-answer test;
    - ``sensitivities``: name → True (still passes) / False (fails) / None (undefined, e.g. a NaN
      bootstrap CI). True / False say whether the criterion is MET under that sensitivity;
    - ``upper_bound_only``: the value is only an upper bound (a DSR with a floor counter, protocol
      5.3.g), so a pass can never be firm (R3 finding 1);
    - ``no_sensitivities``: the card pre-registered no sensitivity for this criterion; required when
      ``sensitivities`` is empty, outside a known-answer test (R3 finding 10).
    """
    name: str
    passed: bool
    margin_se: float | None
    sensitivities: dict
    upper_bound_only: bool = False
    no_sensitivities: bool = False

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("a criterion needs a non-empty name")
        if not isinstance(self.passed, (bool, np.bool_)):
            raise ValueError(f"criterion {self.name!r}: passed must be a bool")
        if not isinstance(self.sensitivities, dict):
            raise ValueError(f"criterion {self.name!r}: sensitivities must be a dict")
        for k, v in self.sensitivities.items():
            if v is not None and not isinstance(v, (bool, np.bool_)):
                raise ValueError(f"criterion {self.name!r}: sensitivity {k!r} must be True, False or None")
        for flag in ("upper_bound_only", "no_sensitivities"):
            if not isinstance(getattr(self, flag), (bool, np.bool_)):
                raise ValueError(f"criterion {self.name!r}: {flag} must be a bool")
        if self.no_sensitivities and self.sensitivities:
            # [post-inspection] a contradiction: the flag says there are none
            raise ValueError(f"criterion {self.name!r}: no_sensitivities=True with a non-empty sensitivities dict")


@dataclass(frozen=True)
class Verdict:
    """The mechanical verdict (protocol 8.2-8.4).

    ``outcome`` in ``OUTCOMES``; ``firmness`` "firm", "at threshold", "not applicable (known-answer
    test)" or None (inconclusive); ``mixed`` bool, None in a known-answer test; ``inconclusive_reason``
    "N5", "card" or None; ``firm_by`` the name of the criterion that makes "refuted, firm", else None;
    ``criteria`` the criteria, in the given order; ``text`` e.g. "refuted, at threshold, mixed".
    """
    outcome: str
    firmness: str | None
    mixed: bool | None
    inconclusive_reason: str | None
    firm_by: str | None
    known_answer: bool
    criteria: tuple
    text: str


def _valid_margin(x) -> bool:
    """A number ≥ 0; +inf is valid (a DSR of exactly 0 or 1, R3 finding 2), NaN is not."""
    return (isinstance(x, (int, float, np.integer, np.floating)) and not isinstance(x, bool)
            and not math.isnan(x) and x >= 0)


def _check_criteria(criteria, known_answer):
    cs = tuple(criteria)
    if not cs:
        raise ValueError("a verdict needs at least one criterion")
    if not all(isinstance(c, Criterion) for c in cs):
        raise ValueError("every criterion must be a verdict.Criterion")
    names = [c.name for c in cs]
    if len(set(names)) != len(names):
        raise ValueError(f"criterion names must be unique: {names}")
    for c in cs:
        if c.margin_se is None and known_answer:
            continue
        if not _valid_margin(c.margin_se):
            raise ValueError(f"criterion {c.name!r}: margin_se must be a number ≥ 0 (+inf allowed, not NaN), "
                             f"got {c.margin_se!r}" + ("" if known_answer else " (None only in a known-answer test)"))
        if not c.sensitivities and not c.no_sensitivities and not known_answer:
            raise ValueError(f"criterion {c.name!r} has no sensitivities: declare it with no_sensitivities=True "
                             "(R3 finding 10)")
    return cs


def _firm_margin(c: Criterion) -> bool:
    return c.margin_se is not None and c.margin_se >= FIRM_MARGIN_SE


def _firm_pass_margin(c: Criterion) -> bool:
    """A passing criterion's margin for "confirmed, firm": an upper bound never counts (protocol 5.3.g)."""
    return _firm_margin(c) and not c.upper_bound_only


def verdict(criteria, *, n5, mixed, card_inconclusive=False, known_answer=False) -> Verdict:
    """The protocol verdict of a card's criteria (8.2, 8.3.c, 8.4.b; B2-B6).

    ``n5``: the dict of ``report.min_sample_check`` (its ``inconclusive_forced`` decides N5);
    ``mixed``: bool (8.4.b, against the card's benchmark). Both are required unless ``known_answer``,
    where both must be None *[post-inspection: refused rather than ignored]*. ``card_inconclusive``:
    the card's own decision table says "inconclusive".

    Known-answer tests (B4): no N5 because protocol 4.3.b applies "for strategies (not benchmarks)" and §6
    says the minimum sample of 4.3.b does not apply to the benchmarks (card 22 reproduces benchmarks 1
    and 2); no "mixed" because 8.4.b compares "the strategy" with a benchmark. Only the firmness "not
    applicable (known-answer test)" was an *[owner]* gap of protocol v1.1 8.3.c; protocol v1.2 (TX2) now defines it.
    """
    known_answer = bool(known_answer)
    cs = _check_criteria(criteria, known_answer)
    if known_answer:
        if n5 is not None or mixed is not None:
            raise ValueError("a known-answer test has no N5 and no 'mixed' (B4): pass n5=None, mixed=None")
    else:
        if not isinstance(n5, dict) or "inconclusive_forced" not in n5:
            raise ValueError("n5 must be the dict of report.min_sample_check")
        if not isinstance(mixed, (bool, np.bool_)):
            raise ValueError("mixed must be a bool (protocol 8.4.b)")
        mixed = bool(mixed)

    reason = None
    if not known_answer and n5["inconclusive_forced"]:
        reason = REASON_N5
    elif card_inconclusive:
        reason = REASON_CARD

    firm_by = None
    if reason is not None:
        outcome, firmness = "inconclusive", None
    elif all(c.passed for c in cs):
        outcome = "confirmed"
        if known_answer:
            firmness = KNOWN_ANSWER_FIRMNESS
        else:
            firm = all(_firm_pass_margin(c) for c in cs) and all(v is True for c in cs for v in c.sensitivities.values())
            firmness = FIRM if firm else AT_THRESHOLD
    else:
        outcome = "refuted"
        if known_answer:
            firmness = KNOWN_ANSWER_FIRMNESS
        else:
            for c in cs:
                if not c.passed and _firm_margin(c) and all(v is False for v in c.sensitivities.values()):
                    firm_by = c.name
                    break
            firmness = FIRM if firm_by is not None else AT_THRESHOLD

    if outcome == "inconclusive":
        parts = [f"inconclusive ({reason})"]
    elif firmness == KNOWN_ANSWER_FIRMNESS:
        parts = [outcome, f"firmness {KNOWN_ANSWER_FIRMNESS}"]
    else:
        parts = [outcome, firmness]
    if mixed is True:
        parts.append("mixed")
    return Verdict(outcome=outcome, firmness=firmness, mixed=mixed, inconclusive_reason=reason, firm_by=firm_by,
                   known_answer=known_answer, criteria=cs, text=", ".join(parts))


# --- 2. Criteria from a report (B7) ---------------------------------------------------------------

def _check_threshold(settings, key, value):
    have = settings.get(key)
    if have is None:
        raise ValueError(f"the report has no {key} in its settings: build the report with the card's thresholds "
                         "(R3 finding 11)")
    if have != value:
        raise ValueError(f"{key} = {value!r} differs from the report's {have!r}: the thresholds come from "
                         "the card and the report must have been built with them (8.1)")


def _nan_to_none(flag, x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else bool(flag)


def criteria_from_report(report, *, sharpe_threshold, dsr_threshold, percentile_threshold,
                         percentile_source) -> list:
    """The three criteria of cards 23-24 from a ``report.ProtocolReport`` (B7).

    With ``sr`` = the strategy's net annual Sharpe and ``se`` its annual SE (base costs):

    - (i) "Sharpe > threshold": passes if ``sr > sharpe_threshold``; margin ``|sr − threshold| / se``;
      sensitivities "log returns" (log-return Sharpe > threshold), "costs x2" (Sharpe at costs × 2 >
      threshold) and "bootstrap seed <s>" per declared seed (lower bound of the 95% block-bootstrap CI
      > 0; a NaN CI gives None).
    - (ii) "DSR ≥ threshold": passes if the minimum DSR ≥ threshold; margin
      ``report.probability_margin(dsr_min, threshold)`` (+inf when the DSR is exactly 0 or 1);
      ``upper_bound_only`` copied from the report's "DSR vs threshold" margin (a floor counter, 5.3.g);
      sensitivities "log returns" and "costs x2", and in a search (``report.search`` not None) also
      "V (a)" (``dsr_a`` ≥ threshold) and "V (b)" (``dsr_b`` ≥ threshold): protocol 8.3.c points to the
      sensitivities of 8.3.a.1, which include "both V" (R3 finding 3). With one variant they are not
      added: V (a) is not applicable (5.3.e).
    - (iii) "percentile ≥ threshold" from ``percentile_source``: "benchmark 3" (only with one variant)
      or "max of N, main" (N = the variants, main seed). Margin ``|sr − Sharpe at the threshold| / se``
      (8.3.a, point 2); sensitivities "log returns", "seed <s>" for each non-main seed (max of N with
      that seed; with N = 1 it is benchmark 3 of that seed) and "costs x2" (same source, main seed).

    Every threshold must equal the report's setting; a threshold the report did not store (None) also
    raises ``ValueError``: build the report with the card's thresholds (R3 finding 11).
    """
    st = report.settings
    _check_threshold(st, "sharpe_threshold", sharpe_threshold)
    _check_threshold(st, "dsr_threshold", dsr_threshold)
    _check_threshold(st, "percentile_threshold", percentile_threshold)
    if percentile_source not in PERCENTILE_SOURCES:
        raise ValueError(f"percentile_source must be one of {PERCENTILE_SOURCES}")
    if percentile_source == "benchmark 3" and st["n_variants"] != 1:
        raise ValueError("'benchmark 3' needs a single variant: use 'max of N, main' for a search")

    base, x2 = report.base, report.x2
    seeds, main = list(st["seeds"]), st["main seed"]
    sr = float(base["rows"]["strategy"]["sharpe"])
    se = float(base["rows"]["strategy"]["sharpe_se"])
    if not se > 0:
        raise ValueError("the strategy's annual SE must be > 0")
    unc = base["uncertainty"]["strategy"]

    sens_i = {"log returns": bool(unc["sharpe_log"] > sharpe_threshold),
              "costs x2": bool(x2["rows"]["strategy"]["sharpe"] > sharpe_threshold)}
    for sd in seeds:
        lo = unc["ci_bootstrap_by_seed"][sd][0]
        sens_i[f"bootstrap seed {sd}"] = _nan_to_none(lo > 0, float(lo))
    c1 = Criterion(CRITERION_SHARPE, bool(sr > sharpe_threshold), abs(sr - sharpe_threshold) / se, sens_i)

    dsr_min = float(base["dsr"]["dsr_min"])
    sens_ii = {"log returns": bool(base["dsr_log"]["dsr_min"] >= dsr_threshold),
               "costs x2": bool(x2["dsr"]["dsr_min"] >= dsr_threshold)}
    if report.search is not None:                    # both V (8.3.a.1); with one variant V (a) is not applicable
        sens_ii["V (a)"] = bool(base["dsr"]["dsr_a"] >= dsr_threshold)
        sens_ii["V (b)"] = bool(base["dsr"]["dsr_b"] >= dsr_threshold)
    c2 = Criterion(CRITERION_DSR, bool(dsr_min >= dsr_threshold), rp.probability_margin(dsr_min, dsr_threshold),
                   sens_ii, upper_bound_only=bool(base["margins"]["DSR vs threshold"]["upper_bound_only"]))

    def source(block, seed):
        rnd = block["random"]
        if percentile_source == "benchmark 3":
            if seed == main:
                return rnd["benchmark 3"]
            return rnd["max of N, main (N = variants)"]["by_seed"][seed]      # N = 1: benchmark 3 of that seed
        return rnd["max of N, main (N = variants)"]["by_seed"][seed]

    cell = source(base, main)
    pct, thr_sharpe = float(cell["percentile"]), float(cell["threshold_sharpe"])
    sens_iii = {"log returns": bool(cell["percentile_log"] >= percentile_threshold)}
    for sd in seeds:
        if sd != main:
            sens_iii[f"seed {sd}"] = bool(source(base, sd)["percentile"] >= percentile_threshold)
    sens_iii["costs x2"] = bool(source(x2, main)["percentile"] >= percentile_threshold)
    c3 = Criterion(CRITERION_PERCENTILE, bool(pct >= percentile_threshold), abs(sr - thr_sharpe) / se, sens_iii)
    return [c1, c2, c3]


# --- 3. Phase label (plan D10; B9) ----------------------------------------------------------------

NOT_RUN_N5 = "not run — N5 by design"          # plan D5 / D10, with the long dash of the plan
NOT_RUN_DATA = "not run — data gate"           # phase 6 plan gate (a); decision C14
NOT_RUN_COST = "not run — cost gate"           # phase 6 plan D5, gate (c)
NOT_RUN_CONDITION = "not run — condition not met"   # layers (phase 5 plan; phase 6 D3.2)
NOT_RUN_STATUSES = (NOT_RUN_DATA, NOT_RUN_N5, NOT_RUN_COST, NOT_RUN_CONDITION)   # all -> "not evaluable"
RUN = "run"
LABELS = ("not evaluable", "pass", "indications", "nothing")
PASS_DSR, INDICATIONS_DSR, INDICATIONS_PCT = 0.95, 0.80, 90      # plan D10, rules 2 and 3
LABEL_RULES = ("2.0", "1.3")         # protocol version whose label rule is applied: 2.0 adds 8.4.c
ABOVE_BENCHMARK = "sharpe > benchmark"      # name of the condition of 8.4.c in the checks
BUY_AND_HOLD = "buy & hold"          # the benchmark of 8.4.b if the hypothesis names none; a row of the report


def _number(name, x) -> float:
    if x is None or isinstance(x, bool) or not isinstance(x, (int, float, np.integer, np.floating)) \
            or math.isnan(x):
        raise ValueError(f"{name} must be a number, got {x!r} (plan D10: an error instead of a guess)")
    return float(x)


def phase_label(*, run_status, verdict, n5_met, n_final, dsr_min, pct_max_n, sharpe_costs_x2,
                sharpe_ex_best_year, sharpe=None, sharpe_benchmark=None, rule="2.0") -> dict:
    """The phase label of ``experiments/phase-5-plan.md`` D10, in its order (B9). It reads the verdict
    and never changes it.

    1. **not evaluable**: ``run_status`` is one of ``NOT_RUN_STATUSES`` ("not run — data gate", "not run — N5
       by design", "not run — cost gate", "not run — condition not met"; phase 6 plan D13, C14; the other
       arguments may be None), or the verdict is "inconclusive" by N5 (4.3.b). "Inconclusive" for any other reason raises
       ``ValueError``: the owner decides (R3/R8).
    2. **pass**: "confirmed" (firm or at threshold), not "mixed", ``dsr_min`` ≥ 0.95; ``sharpe`` > ``sharpe_benchmark``.
    3. **indications**: not pass, and ``n5_met``; ``dsr_min`` ≥ 0.80; ``pct_max_N`` ≥ 90;
       ``sharpe_costs_x2`` > 0; not "mixed"; ``sharpe_ex_best_year`` > 0; ``sharpe`` > ``sharpe_benchmark``.
    4. **nothing**: everything else.

    ``sharpe`` and ``sharpe_benchmark``: net annual Sharpe (costs × 1) of the strategy and of its benchmark, on the same days.
    The first must be strictly above the second (protocol 8.4.c, v2.0). They may be missing only when the label is not
    computed (rule 1). ``rule="1.3"`` is the label before 8.4.c, for studies that were closed with it: the last condition of
    rules 2 and 3 does not exist, and giving either number is an error, so that no one believes it was used.

    ``ValueError`` for: another ``run_status``; a missing or known-answer verdict; ``n5_met`` that
    contradicts the verdict (False with a verdict that is not inconclusive by N5, True with one that is);
    a NaN or None number, or ``mixed`` None, when the label is computed; a ``rule`` that is not in ``LABEL_RULES``.

    Returns ``label``, ``text`` ("<label> (DSR ≤ x, N = n)"; "not evaluable (<run_status>)", e.g. "not
    evaluable (not run — cost gate)", when not run; "not evaluable (inconclusive: N5)" when the numbers are missing for an inconclusive-by-N5
    run *[post-inspection]*), ``checks`` (yes/no of every condition of rules 2 and 3, with the plan's
    names; None when not evaluable *[post-inspection]*), ``n_final`` and ``dsr_min``.
    """
    if rule not in LABEL_RULES:
        raise ValueError(f"rule must be one of {LABEL_RULES}, got {rule!r}")
    if rule == "1.3" and not (sharpe is None and sharpe_benchmark is None):
        raise ValueError("the rule of v1.3 does not use sharpe or sharpe_benchmark: do not give them")
    if isinstance(run_status, str) and run_status in NOT_RUN_STATUSES:
        return {"label": "not evaluable", "text": f"not evaluable ({run_status})", "checks": None,
                "n_final": n_final, "dsr_min": dsr_min}
    if run_status != RUN:
        raise ValueError(f"run_status must be {RUN!r} or one of {list(NOT_RUN_STATUSES)}, got {run_status!r}")
    if not isinstance(verdict, Verdict):
        raise ValueError("a run model needs its verdict (verdict.Verdict)")
    if verdict.known_answer:
        raise ValueError("a known-answer test has no phase label")
    n5_inconclusive = verdict.outcome == "inconclusive" and verdict.inconclusive_reason == REASON_N5
    if verdict.outcome == "inconclusive" and not n5_inconclusive:
        raise ValueError(f"verdict inconclusive for a reason other than N5 ({verdict.inconclusive_reason!r}): "
                         "phase_label does not guess; the owner decides (R3/R8)")
    if n5_met is False and not n5_inconclusive:
        raise ValueError("n5_met is False but the verdict is not inconclusive by N5")
    if n5_met is True and n5_inconclusive:
        raise ValueError("n5_met is True but the verdict is inconclusive by N5")
    if n5_inconclusive:
        try:
            text = f"not evaluable (DSR ≤ {_number('dsr_min', dsr_min):.3f}, N = {int(_number('n_final', n_final))})"
        except ValueError:
            text = "not evaluable (inconclusive: N5)"
        return {"label": "not evaluable", "text": text, "checks": None, "n_final": n_final, "dsr_min": dsr_min}

    if not isinstance(n5_met, (bool, np.bool_)):
        raise ValueError("n5_met must be a bool")
    if verdict.mixed is None:
        raise ValueError("the verdict's 'mixed' is None: it is required for the phase label")
    n = _number("n_final", n_final)
    dsr = _number("dsr_min", dsr_min)
    pct = _number("pct_max_n", pct_max_n)
    x2 = _number("sharpe_costs_x2", sharpe_costs_x2)
    ex = _number("sharpe_ex_best_year", sharpe_ex_best_year)
    if n != int(n) or n < 1:
        raise ValueError("n_final must be a positive integer")
    n = int(n)

    not_mixed = not verdict.mixed
    pass_checks = {"verdict is confirmed": verdict.outcome == "confirmed", "not mixed": not_mixed,
                   "dsr_min ≥ 0.95": dsr >= PASS_DSR}
    ind_checks = {"n5_met": bool(n5_met), "dsr_min ≥ 0.80": dsr >= INDICATIONS_DSR,
                  "pct_max_N ≥ 90": pct >= INDICATIONS_PCT, "sharpe_costs_x2 > 0": x2 > 0,
                  "not mixed": not_mixed, "sharpe_ex_best_year > 0": ex > 0}
    if rule == "2.0":                                                # 8.4.c: strictly above
        above = _number("sharpe", sharpe) > _number("sharpe_benchmark", sharpe_benchmark)
        pass_checks[ABOVE_BENCHMARK] = ind_checks[ABOVE_BENCHMARK] = above
    if all(pass_checks.values()):
        label = "pass"
    elif all(ind_checks.values()):
        label = "indications"
    else:
        label = "nothing"
    return {"label": label, "text": f"{label} (DSR ≤ {dsr:.3f}, N = {n})",
            "checks": {"pass": pass_checks, "indications": ind_checks}, "n_final": n, "dsr_min": dsr}


# --- 4. Inputs of the phase label (B10) -----------------------------------------------------------

def _pct_max_n(report, bars, n, *, n_reps=None) -> float:
    """Percentile of the strategy's annual Sharpe against the max of ``n`` random strategies with the
    same spells (protocol 6, benchmark 4), seed ``seeds[0]``, on the report's window and base costs.
    With ``n`` = the report's counter it reproduces the report's sensitivity percentile. On an intraday report
    the spells are the per-bar exposure, run on the report's bar size (C8)."""
    st = report.settings
    strat = report.base["results"]["strategy"]
    expo = strat.bars["executed_position"]
    sims = rp.random_sharpes(bars, expo, report.window["start"], report.window["end"], n_strategies=int(n),
                             n_reps=st["n_reps"] if n_reps is None else n_reps, seed=st["seeds"][0],
                             bar_size=st.get("bar_size", "1d"))
    return rp.percentile_below(report.base["rows"]["strategy"]["sharpe"], rp.max_of_n(sims))


def phase_label_inputs(report, bars, *, n_final, n_reps=None, pct_max_n=None, benchmark=BUY_AND_HOLD) -> dict:
    """The numbers ``phase_label`` needs, from a report and its bars (plan D10; B10), for the rule of v2.0.

    ``n_final`` (the model's counter at the end of Phase 5) below the report's ``n_trials_after`` →
    ``ValueError`` (the counter never goes down). Equal: the report's minimum DSR and its
    "max of N, sensitivity (N = counter after)" percentile are reused. Larger: both are recomputed with
    N = ``n_final``: the minimum DSR with ``report.dsr_block`` (one variant) or ``report.search_dsr_block``
    with the variants' out-of-sample returns (a search), always ``counter_is_floor=True``; the percentile
    with ``_pct_max_n`` (``n_reps`` defaults to the report's). ``sharpe_costs_x2`` is the strategy's
    Sharpe at costs × 2; ``sharpe_ex_best_year`` comes from the base block (B11) and a "not applicable"
    there raises ``ValueError``. ``sharpe`` and ``sharpe_benchmark`` are the net annual Sharpe at costs × 1 of the rows
    "strategy" and ``benchmark`` (8.4.c). ``benchmark`` is the name of a row of the report: buy & hold, or the one that the
    hypothesis names (8.4.b); a name that is not there, or the strategy itself, raises ``ValueError``. The "mixed" of the
    report is always against buy & hold.

    ``pct_max_n``: the function that recomputes the percentile, default ``_pct_max_n`` (one coin). A pooled report
    (``report.pooled`` not None) is refused without it: its random benchmark moves two coins, so use
    ``pooled.phase_label_inputs``, which passes its own.
    """
    if pct_max_n is None:
        if getattr(report, "pooled", None) is not None:
            raise ValueError("a pooled report needs pooled.phase_label_inputs (the random benchmark moves two coins)")
        pct_max_n = _pct_max_n
    rows = report.base["rows"]
    if benchmark == "strategy" or benchmark not in rows:
        raise ValueError(f"benchmark must be one of {[r for r in rows if r != 'strategy']}, got {benchmark!r}")
    st = report.settings
    after = int(st["n_trials_after"])
    if n_final < after:
        raise ValueError(f"n_final = {n_final} is below the report's counter {after}: the counter never goes down")
    base = report.base
    if n_final == after:
        dsr_min = float(base["dsr"]["dsr_min"])
        pct = float(base["random"]["max of N, sensitivity (N = counter after)"]["percentile"])
    else:
        strat = base["results"]["strategy"]
        if report.search is None:
            dsr_min = float(rp.dsr_block(strat, n_trials_after=n_final, counter_is_floor=True)["dsr_min"])
        else:
            dsr_min = float(rp.search_dsr_block(strat, report.search["variant_returns"], n_trials_after=n_final,
                                                counter_is_floor=True)["dsr_min"])
        pct = pct_max_n(report, bars, n_final, n_reps=n_reps)
    eb = base["ex_best_year"]
    if not isinstance(eb, dict):
        raise ValueError(f"Sharpe without the best year: {eb}")
    return {"n5_met": not report.n5["inconclusive_forced"], "n_final": int(n_final), "dsr_min": dsr_min,
            "pct_max_n": pct, "sharpe_costs_x2": float(report.x2["rows"]["strategy"]["sharpe"]),
            "sharpe_ex_best_year": float(eb["sharpe_ex_best_year"]), "sharpe": float(rows["strategy"]["sharpe"]),
            "sharpe_benchmark": float(rows[benchmark]["sharpe"])}
