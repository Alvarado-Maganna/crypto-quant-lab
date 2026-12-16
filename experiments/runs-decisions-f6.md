# Run decisions — Phase 6 M4 (cards 31, 32, 33)

Fixed on 2026-12-15 (21:04, America/Mexico_City), **before any run of cards 31-33 and before any of their returns was
seen**. The owner delegated the choice to Claude ("lo dejo a tu consideración, confío en ti") after reading the table.

These decisions fill procedural gaps listed in section 7.3 of the M4 timing report. They change **no** rule, variant,
threshold, window, seed, cost or counter of the sealed cards (seal `82bd8047f09dea659b6b13f179fb8fee93cc6712`), of
`phase-6-plan.md`, of `phase-6-amendment-1.md` or of the protocol v1.2. If anything here contradicts one of them, the
sealed text governs and the work stops until the owner decides.

| # | Question | Fixed | Why |
|---|---|---|---|
| T1 | How many notebooks | Three, one per card: `notebooks/31_f62_extreme_funding_4h.ipynb`, `notebooks/32_f81_regression_4h.ipynb`, `notebooks/33_f43_breakouts_4h.ipynb`. All three are committed without outputs **before the first one runs** (8.1.b). | No notebook can be adjusted because of what another one showed. |
| T2 | Phase label of cards 31 and 32 | Each notebook computes its own label with **N_final = 54**. This value is never lowered, even if a later card does not finish. | Plan D13: the counter after every plan A card that runs. All three are committed to run. A larger N only makes the label harder to reach. |
| T3 | Repetitions and seed of the label's extra simulation (`phase_label_inputs`, cards 31 and 32) | `n_reps` = 1,000 and the card's main seed (31, 32): the values the code already uses. | Only writes down the default of the sealed code. |
| T4 | When a card "runs" (AM2) and its trials count | From the moment the main computation starts on the real data, even if it is interrupted or fails later. N of the DSR stays 42 / 52 / 54. | No attempt can be discounted. |
| T5 | When results are shown | Every computation comes first; its cells print only stamps and stage names. Results are printed only after all the computations of that notebook have finished. | An interrupted run shows no partial result. |
| T6 | External interruption (power, sleep, dead kernel, restart, 12 h cap) | The same notebook is run again at the **same commit, with the same seeds**: +0. Section 8 of the card logs the time, the cause and whether any result had been seen. If any had, the new numbers must be equal to them; if they are not, stop. | Same code and seeds give the same numbers, so it is not a second look. |
| T7 | Error in a notebook or in the launcher | Fix only the error, in a new commit, +0 (protocol 5.1), logged in section 8, with the same rule for numbers already seen as in T6. If the fix touches `src/`, `tests/` or any rule of a card: **stop, the owner decides** (S14). At most 3 attempts per card, counting T6 and T7; then stop. | A bug fix is not a trial; a rule change is. |
| T8 | Rehearsal | Before the pre-run commit, a temporary copy of each notebook is run from start to end on **synthetic data** with few repetitions, outside the repo. Its results are not reported. | Finds errors before the real data is used. |
| T9 | Order and launch | One launcher runs 31, then 32, then 33. The result of a card never stops the chain. A technical failure does. All three run from the same commit; afterwards there is one run commit per notebook, in order. | Plan section 4, step 4 and D3 order. |
| T10 | Data and code checks | Before loading, each notebook checks the sha256 of every data file it uses, including the native 1d candles. It asserts that `src/`, `tests/` and `requirements.txt` are equal to the seal, and prints HEAD (the pre-run commit, recorded in section 7 as the code pin). After loading, it asserts the development window. | Avoids the wrong file and the wrong code. |
| T11 | The label cannot be computed (`phase_label` raises `ValueError`) | The notebook prints "label pending" with the reason and the rest of the results. The label goes to the owner. The other cards still run and N_final stays 54. | The last step must not destroy hours of computation, and the label is never guessed. |
| T12 | Layers F7.3 / F7.2 (plan D3.2) | They open only if card 31, 32 or 33 is labelled **"pass"** with N_final = 54; "indications" does not open them. They would be new 4h cards, reviewed and sealed before any count or run, after M4 and before M8, with the same numbers in bars (200 bars; `min_periods` 365 bars), +4 per signal on the directional counter. They do not change N_final of cards 31-33. | The Phase 5 condition applied to the Phase 6 cards; D13 fixes N_final before layers. |

**Reviewer:** R4 reviews the three notebooks, the launcher and this file **before** the runs, when the owner sends its
prompt.

**No outcome authorizes real money.**
