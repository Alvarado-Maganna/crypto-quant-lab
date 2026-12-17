# Phase 6, amendment 4 (plan version 1.4)

> **Written** 2026-12-16 (M5, local time), after amendment 3 was committed and compared with T1-T16, and **before** the
> cards are sealed and any plan B signal, round trip, cost or result is computed on market data.
> **What it is.** The plan and amendments 1-3 are not edited. Plan version 1.4 = those four files plus this one. Where they
> differ, this file wins.
> **Why.** Two cases had two answers: T11 against AM17 (b), and T4 / T15 against AM17.
> **Adoption.** The assistant explains the changes to the owner in plain words; the owner adopts this file by sending the
> prompt that commits it. **Counter.** No rule of the protocol changes, so there is no meta-trial.
> **What does not change:** models, variants, windows, gates, costs, thresholds, seeds, the order of the cards and the rules
> of the phase label.

## AM20. A verdict whose label cannot be computed

For cards 34-36, **AM17 (b) decides the label**: "not evaluable — label undefined", and the verdict is reported. The
sentence of T11 that sends the label to the owner does not apply to plan B. The rest of T11 (how the notebook warns, shows
everything else and lets the other cards continue) applies as written. The words "where T11 does not already decide" in AM17
no longer have any effect.

## AM21. When the trials of a card without a label count

**T4 decides**, also in the three cases of AM17: the trials count from the start of the main computation on real data.

- Main computation started → the trials count in full.
- Main computation never started, even after three attempts → the card adds **0**, its outcome is "not evaluable —
  technical", it is finished and not run again, and AM18.2 and AM18.3 apply to the other cards.

The N of the DSR of a later card includes only the trials that count by this rule.

## AM22. Two more run rules

T8 and T16 also apply to cards 34-36, read as AM16 reads the others. T2 is replaced by AM18. T12 does not apply (U15: no
layers).
