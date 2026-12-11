"""Mechanical verdict of ``docs/evaluation-protocol.md`` v1.1 (8.2, 8.3.c, 8.4.b, 4.3.b) and the phase
label of ``experiments/phase-5-plan.md`` (``c2110b0``, D10).

Design decisions: ``experiments/code-b-decisions-f5.md`` (B1-B10). The engine's verdict never changes
because of the phase label: ``phase_label`` only reads it.

- ``verdict(criteria, *, n5, mixed, ...)`` is a pure function of the card's criteria (B2): the
  report gives margins and flags, never the verdict; the thresholds come from the card (8.1).
- ``criteria_from_report`` builds the three criteria of cards 23-24 from a ``report.ProtocolReport``
  (B7): (i) net annual Sharpe > threshold, (ii) minimum DSR ≥ threshold, (iii) percentile ≥ threshold.
- ``phase_label`` and ``phase_label_inputs``: the plan's label (B9, B10).

Order of the verdict (8.2): (1) N5 not met (4.3.b, 8.2.b) → "inconclusive", reason "N5", checked
first; (2) the card's own decision table says inconclusive → "inconclusive", reason "card"; (3) every
criterion passes → "confirmed"; (4) otherwise "refuted".

Firmness (8.3.c), with an undefined sensitivity (None) counted as a flip that never helps (B3):

- "confirmed" is "firm" only if every criterion has ``margin_se`` ≥ 1 and every sensitivity of every
  criterion is True; otherwise "at threshold".
- "refuted" is "firm" if some failing criterion has ``margin_se`` ≥ 1 and is False in every one of its
  sensitivities (None is not a failure); ``firm_by`` names the first such criterion, in the given
  order. Otherwise "at threshold".
- A criterion with no sensitivities passes the "every sensitivity" test vacuously (Python ``all`` of
  an empty list) *[post-inspection]*.
- "inconclusive" has no firmness (8.3.c).

"mixed" (8.4.b, B6) is a required bool shown next to any outcome.

**Known-answer test (B4) [owner]:** ``known_answer=True`` (card 22: the verdict is about the engine)
means N5 does not apply, firmness is "not applicable (known-answer test)" and there is no "mixed".
This fills a gap of protocol v1.1 8.3.c, which does not cover known-answer tests; it is pending for
the next protocol version.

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
      bootstrap CI). True / False say whether the criterion is MET under that sensitivity.
    """
    name: str
    passed: bool
    margin_se: float | None
    sensitivities: dict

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


def _finite_nonneg(x) -> bool:
    return (isinstance(x, (int, float, np.integer, np.floating)) and not isinstance(x, bool)
            and math.isfinite(x) and x >= 0)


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
        if not _finite_nonneg(c.margin_se):
            raise ValueError(f"criterion {c.name!r}: margin_se must be a finite number ≥ 0, got {c.margin_se!r}"
                             + ("" if known_answer else " (None only in a known-answer test)"))
    return cs


def _firm_margin(c: Criterion) -> bool:
    return c.margin_se is not None and c.margin_se >= FIRM_MARGIN_SE


def verdict(criteria, *, n5, mixed, card_inconclusive=False, known_answer=False) -> Verdict:
    """The protocol verdict of a card's criteria (8.2, 8.3.c, 8.4.b; B2-B6).

    ``n5``: the dict of ``report.min_sample_check`` (its ``inconclusive_forced`` decides N5);
    ``mixed``: bool (8.4.b, against the card's benchmark). Both are required unless ``known_answer``,
    where both must be None *[post-inspection: refused rather than ignored]*. ``card_inconclusive``:
    the card's own decision table says "inconclusive".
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
            firm = all(_firm_margin(c) for c in cs) and all(v is True for c in cs for v in c.sensitivities.values())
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
    if have is not None and have != value:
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
      ``report.probability_margin(dsr_min, threshold)``; sensitivities "log returns" and "costs x2".
    - (iii) "percentile ≥ threshold" from ``percentile_source``: "benchmark 3" (only with one variant)
      or "max of N, main" (N = the variants, main seed). Margin ``|sr − Sharpe at the threshold| / se``
      (8.3.a, point 2); sensitivities "log returns", "seed <s>" for each non-main seed (max of N with
      that seed; with N = 1 it is benchmark 3 of that seed) and "costs x2" (same source, main seed).

    Every threshold must equal the report's setting when the report has one (else ``ValueError``).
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
    c2 = Criterion(CRITERION_DSR, bool(dsr_min >= dsr_threshold), rp.probability_margin(dsr_min, dsr_threshold),
                   {"log returns": bool(base["dsr_log"]["dsr_min"] >= dsr_threshold),
                    "costs x2": bool(x2["dsr"]["dsr_min"] >= dsr_threshold)})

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
