# Phase 6, amendment 3 (plan version 1.3)

> **Written** 2026-12-16 (M5, local time), after review R5 of the draft cards 34-36 and **before** the cards are sealed and
> any plan B signal, round trip, cost or result is computed on market data.
> **What it is.** `experiments/phase-6-plan.md` and amendments 1 and 2 are not edited. Plan version 1.3 = those three files
> plus this one. Where they differ, this file wins.
> **Why.** R5 (`experiments/review-pooled-cards-f6.md`, findings 1-6, 10 and 12) found that the seal check could move by
> itself and that some cases had no written outcome. This file only closes those gaps.
> **Adoption.** The assistant explains the changes to the owner in plain words; the owner adopts this file by sending the
> prompt that commits it.
> **Counter.** No rule of `docs/evaluation-protocol.md` changes, so there is no meta-trial.
> **What does not change:** models, variants, windows, gates (a)-(d), costs, thresholds, seeds, the order 34 → 35 → 36 and
> the rules of the phase label.

Numbering continues after AM9-AM13 of amendment 2.

## AM14. What "the seal" is

1. The Status line of a sealed card is exactly `- **Status:** sealed YYYY-MM-DD (seal K)`, with K = 1 for the first seal.
   Text such as "draft" or "to be sealed" is not a seal.
2. **Seal commit K** = the **first** commit in the history of HEAD in which the Status lines of the three cards all carry the
   same date and the same K. In its parent commit none of the three carries that K. Later commits never move it.
3. Before any data file is opened, the preflight checks that these are equal in the seal commit, in HEAD and on disk:
   - `src/`, `tests/` and `requirements.txt`;
   - the preflight notebook;
   - every governing document listed in section 0 of the cards, whose sha256 must also be the one written there;
   - each card from its first line up to the line before `## 6. Variants log` (sections 0-5, Status included).
4. Sections 6-9 may change after the seal, to log deviations. They do not move the seal.
5. The notebook prints K and the full hash of the seal commit.

## AM15. If the preflight stops, and how to seal again

This completes AM6. "Sealed file" = anything in AM14.3.

| Case | What is done |
|---|---|
| (a) It stops, no count was shown, and the fix touches no sealed file (environment, missing file, interruption) | Fix it, log it in section 8 of the three cards, run again. +0 |
| (b) It stops, no count was shown, and the fix touches a sealed file | **Stop; the owner decides.** If approved: the error is fixed and tested with invented data only, logged in section 8, and the three cards are sealed again in one commit with K + 1. +0 if no rule changes; a rule change follows S14 (+1 and a deviation) |
| (c) The known answer fails (BTC is not 28 / 13 or 30 / 16) | Case (a) or (b), according to the cause. The expected values, variants and windows are never changed to make it match |
| (d) A count was shown and the output is complete and correct | It is the result, even if a later line failed. It is not run again |
| (e) A count was shown and an error that could change it is found | **Stop; the owner decides.** Only the error is fixed, with invented data; no rule, variant, window or threshold changes. New seal K + 1. Both counts are reported and the second is declared "not blind" |

The preflight is **one** estimation (protocol 4.3.b). Once it has finished it is not run again, except in case (e). It
computes everything before it prints any count.

## AM16. Run rules of M6

This completes U19. T1, T3, T5, T9, T10 and T11 also apply to cards 34-36, as written for cards 31-33 and as corrected by
T13-T16, reading 34-36 where they say 31-33. In particular, the run notebooks of **all** the cards that pass the gates are
committed, without outputs, before the first one is run. If one of those rules depends on something that exists only in
plan A, M6 says so in its own decisions file, written before the first run.

## AM17. Runs that end without a label

This adds three outcomes to the closed list of section 5a. They apply where T11 does not already decide.

| Case | Outcome |
|---|---|
| (a) No variant is eligible in some fold (every in-sample Sharpe undefined), in the main walk-forward, in the rolling sensitivity or in the benchmarks B1-B5, and the report cannot be completed | **not evaluable — no eligible variant** |
| (b) There is a verdict but the phase label cannot be computed | **not evaluable — label undefined**; the verdict is reported |
| (c) The three attempts are used up, or the owner decides not to make a fix that touches `src/`, `tests/` or a rule | **not evaluable — technical** |

In the three cases the trials count (T4), the card is finished (T13), nothing is changed to obtain a label, and the next
card can start. "Not evaluable" does not mean "does not work".

## AM18. Which N_final counts

1. The **planned N_final** is fixed by the preflight: 54 plus the trials of every card that passes its gates. Each run
   computes its label with it.
2. If a card that passed never starts its main computation, the labels of the finished cards are **also** computed with the
   N_final of D13 and T15 (same seed and repetitions), and both are reported.
3. **The more severe label is the official one.** From more to less severe: nothing, not evaluable, indications, pass. So
   leaving a card out can never improve the label of another.
4. A card may be left out only for a technical reason (AM17 c), never because of the result of another card.

## AM19. Where the ETH trials are written

Every plan B row of `experiments/trial-counter.md` states both counters, for example "+2 → BTC ≥ 56; ETH ≥ 4". The note on
the ETH counter is updated in the same commit. The N of the DSR is still BTC's (PC3).
