"""Protocol v2.1: the grade of a team (PF9, team line) and the open door (section 14, OD1-OD3).

Pure functions over ``basket_grade.Measured``: they measure nothing and read no file.

- ``team_label``: PF9 for a team. The same conditions as ``basket_grade.label_and_verdict``, with percentile >= 95.
- ``open_door``: "fit for practice" or not (OD2). It is never a label, and it changes none.

NaN never meets a condition.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from src import basket as bk
from src import basket_grade as bg

TEAM_PERCENTILE = 95
OPEN_DSR = 0.50
OPEN_PERCENTILE = 95
OPEN_MIN_TRIALS = {False: 26, True: 30}      # OD1: the smallest N with which the door was measured, alone and in a team
FIT, NOT_FIT = "fit for practice", "not fit for practice"


@dataclass(frozen=True)
class Door:
    fit: bool
    text: str
    conditions: dict                 # condition -> met or not


def team_label(m: bg.Measured, *, n_trials: int) -> bg.Label:
    """Label and verdict of a team that was run."""
    alone = bg.label_and_verdict(m, n_trials=n_trials)
    conditions = {name: met for name, met in alone.indications.items() if not name.startswith("percentile")}
    conditions[f"percentile >= {TEAM_PERCENTILE}"] = bool(m.percentile >= TEAM_PERCENTILE)
    if alone.label in ("indications", "pass") and not all(conditions.values()):
        text = alone.text.replace(alone.label, "nothing", 1)
        return replace(alone, label="nothing", verdict="refuted", text=text, indications=conditions)
    return replace(alone, indications=conditions)


def open_door(m: bg.Measured, *, n_trials: int, team: bool, percentile: int = OPEN_PERCENTILE) -> Door:
    """OD2. ``m.dsr`` must have been computed with ``n_trials``: the counter of the card, or the smallest N of OD1 if that is
    larger (26 alone, 30 in a team). This function cannot see it: the caller reads both from the same place.
    ``percentile``: that of the card, if it is stricter (amendment 5)."""
    percentile = bg.stricter(percentile, OPEN_PERCENTILE)
    least = OPEN_MIN_TRIALS[bool(team)]
    if isinstance(n_trials, bool) or not isinstance(n_trials, int) or n_trials < least:
        raise ValueError(f"the open door needs an N of {least} or more (OD1)")
    conditions = {name: bool(met) for name, met in {
        f"change months >= {bk.MIN_CHANGE_MONTHS}": m.change_months >= bk.MIN_CHANGE_MONTHS,
        f"years >= {bk.MIN_YEARS}": m.years >= bk.MIN_YEARS,
        f"DSR >= {OPEN_DSR:.2f}": m.dsr >= OPEN_DSR,
        f"percentile >= {percentile}": m.percentile >= percentile,
        "Sharpe with costs x 2 > 0": m.sharpe_x2 > 0,
        "mean without the best 12 months > 0": m.mean_without_best_year > 0,
        "Sharpe above the basket, whole window": m.sharpe_rule > m.sharpe_basket}.items()}
    fit = all(conditions.values())
    bound = "undefined" if m.dsr != m.dsr else f"≤ {m.dsr:.3f}"             # the counter is a floor (5.3.g)
    return Door(fit=fit, text=f"{FIT if fit else NOT_FIT} (DSR {bound}, N = {n_trials}); not a label", conditions=conditions)
