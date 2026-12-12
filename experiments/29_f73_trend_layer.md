Follows docs/evaluation-protocol.md v1.1 — complete its checklist.
# Experiment 29: F7.3 · MA200 trend filter on top of a passing signal (conditional layer)

<!--
Phase 5 card (plan D3, D4). Plan: `experiments/phase-5-plan.md` (`c2110b0`; Git blob sha256 `1998308758d0df911cb4df93bdfad6b4748d1ad7f8268bfc955e91c7b2fb8084`). Decisions: `experiments/cards-decisions-f5.md` (P1–P20).
Plan D4: (1) sections 0–4 are committed first and frozen: changing them afterwards = +1 trial and a deviation in
section 8; (2) preflight (counts only); (3) section 5 is written with the counts; the card is sealed after reviewer R4.
The pre-registration commit of protocol 8.1.c is the seal commit; after it only the header's Status and Related
notebook(s) and sections 6-9 may change.
-->

## 0. Header

- **Experiment ID:** 29
- **Title:** F7.3 · MA200 trend filter on top of a passing signal (conditional layer)
- **Date created:** 2026-12-11
- **Status:** not run — condition not met (no signal card labelled "pass": 25 and 27 not run — N5 by design; 26 not evaluable)
- **Related notebook(s):** `notebooks/25_30_phase5_preflight.ipynb` (preflight, counts only); run notebook: M7, only if the condition is met
- **Branch / PR:** `feat/phase-5-cards`
- **Governed by:** protocol v1.1; `experiments/phase-5-plan.md` (`c2110b0`; Git blob sha256 `1998308758d0df911cb4df93bdfad6b4748d1ad7f8268bfc955e91c7b2fb8084`); `experiments/cards-decisions-f5.md`.

## 1. Hypothesis and economic rationale

- **Claim:** on top of a signal that passed on its own, trading only when the close is above its 200-day mean improves
  that signal net of costs × 2 out of sample (refuted if with and without the filter are equal within the error).
- **Why the edge would exist:** reversal and carry suffer in strong down-trends; the filter switches them off there
  (model catalog, F7.3).

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3 and 4 written before any code or results?** yes — date: 2026-12-11 (plan D4 step 1, before the
  preflight and before `src/phase5_signals.py`). Section 5 is written after the preflight counts (plan D4 step 3).
  Nothing in sections 1–4 was chosen after seeing any count or result of this model.

## 3. Data

- Binance spot BTC/USDT 1d (`data/16_...`); the window, folds and `train_start` of the signal underneath (its card's
  section 3b), unchanged.
- **Condition:** this card runs **only** if a signal card (25, 26, 27 or 28) is labelled **"pass"** by
  `phase_label()` with its counter at the end of Phase 5, before any layer trial (plan M7). Otherwise it is logged as
  "not run — condition not met", 0 trials.
- **Preflight:** deferred until the condition is met (the signal underneath is unknown today; decisions P16), then
  done as plan D4 on the layered signal (counts only) before the run; < 30 round trips → "not run — N5 by design".
- **Counter:** the counter of the signal underneath; +2 for this card (plan D6: +4 per signal with both layers).
- **Code:** written in M7 (decisions P5), exactly as below.
- **Not the holdout:** "Development window only; the holdout (from 2026-12-01) and the seen block (2025-12-01 →
  2026-11-30) are not touched." Data files: only `data/16_btc_statistical_tour/` (decision P2), which has no row on or
  after 2025-12-01.

## 4. Method

- MA_t = mean(close_{t−199…t}) (day t included); NaN before 200 closes.
- **Variant V1 `ma200`:** layer_t = 1 if close_t > MA_t else 0.
- **Variant V2 `ma200_band2`:** layer_t = 1 if close_t > 1.02 · MA_t; 0 if close_t < 0.98 · MA_t; otherwise the
  previous state; the state starts at 0 at the first defined MA_t and the rule applies on that bar.
- **Layered signal:** signal_t × layer_t (NaN if either is NaN). The signal underneath is unchanged.
- **Graded:** as the signal's card (same thresholds, benchmarks and sensitivities) plus the comparison with the signal
  alone (informative); its own costs (the layer's switches pay trades).
- **Criterion (v), the layer's own claim (added before any run, R4 finding 7):** on the same out-of-sample days and
  costs, the daily net return difference d = layered − signal alone; **(v-a)** annual Sharpe(layered) − annual
  Sharpe(signal alone) > 1.645 × SE, with SE = 1/√(days/365) of the window; **(v-b)** "not from one period": the
  annual Sharpe of d without its best calendar year (as B11) > 0. Both enter `verdict()` as one extra
  `verdict.Criterion` ("layer beats the signal alone"; margin = |difference − threshold| / SE; sensitivities
  "costs x2" and "log returns"; passed only if (v-a) and (v-b) hold).
- Any other length or band = another trial (+1).

## 5. Success and failure criteria

- **Deferred (decisions P16):** written only if the condition of section 3 is met, before its own preflight and run,
  with the thresholds and sensitivities of the signal card underneath (decisions P3) and this card's own SR₀ (plan
  D14). If the condition is never met: "not run — condition not met", 0 trials.
- **State after the M3 preflight:** cards 25, 27 and 28 are "not run — N5 by design"; only card 26 (F8.1) can still
  meet the condition.

### 5b. Trials

- **Planned:** +2 (two variants) on the counter of the signal underneath, only if the condition is met (plan D6). Row
  "planned (conditional)", 0 trials today.

## 6. Variants log

> *Blocks hidden multiple testing. Every variant counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Pre-registered version (sections 1–4) | 2026-12-11 | plan D4 step 1 | — |

- **Total variants tried (n):** —

## 7. Results

*Not run yet.*

## 8. Deviations (post-inspection)

> *Blocks silent revisions: anything decided after seeing results is labeled, explained, and stays secondary.*

| Change | Reason | Effect on result |
|---|---|---|
| Section 5 and the preflight deferred until a signal is labelled "pass" (decisions P16), unlike plan D3/D4 (all cards' section 5 before any run) | The signal underneath is unknown today; section 5 will only instantiate the thresholds of decisions P3 and this card's SR₀ | None now |
| Criterion (v) added to section 4 after the §1–4 commit and before any run (R4 finding 7) | Section 1's claim ("with = without within the error") was not graded | Plan D4: +1 on the counter of the signal underneath, **only if this card runs** (its trials count only when run) |
| "M4", "M5", "M6", "M7" in this card are modules of the Phase 5 syllabus v2 (`05-temario-fase-5.md`, owner's notes), not labels of the plan (R4 finding 12); the plan's execution order is D3 | Clarity | None |

## 9. Conclusion

Not run — condition not met. The condition was "a signal card is labelled pass" (cards 25, 26, 27). Card 25 and card 27: not run — N5 by design. Card 26: not evaluable (DSR ≤ 0.779, N = 32). 0 trials; counter +0. See experiments/phase-5-summary.md.
