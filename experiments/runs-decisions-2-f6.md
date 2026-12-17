# Run decisions, part 2 — Phase 6 M4 (cards 31, 32, 33)

Written on 2026-12-16, after review R4 (`experiments/review-runs-f6.md`) and **before any run of cards 31-33 and before
any of their returns was seen**. It adds T13-T16 to `experiments/runs-decisions-f6.md` (T1-T12, not edited). Where the two
differ, this file governs. It changes **no** rule, variant, threshold, window, seed, cost or counter of the sealed cards,
the plan, amendment 1 or the protocol.

| # | Question | Fixed | Why |
|---|---|---|---|
| T13 | What happens to the finished cards when a later one is fixed (R4 findings 1 and 2; narrows T7 and T9) | **A finished card is never run again.** A card is "finished" if the log says it finished at a commit that is an ancestor of HEAD, and since then its own cells, `src/`, `tests/` and `requirements.txt` have not changed. Its outputs stay, committed or not. After a fix (T7) the chain continues at the first card that is not finished. If the error could also have changed the numbers of a finished card, or if a card would have to run after a later one has finished: **stop, the owner decides**, and no output is deleted. | One run per card; a bug in one card is not a reason to look at another one twice. Written before any result is seen. |
| T14 | What counts as an attempt (R4 finding 3; narrows T7) | Each start of the card's cells, for that card only. A failure of the smoke test, before any cell runs, does not count. The limit stays at 3. Trials are a different count and follow T4. | Three environment failures must not block a card that never ran. |
| T15 | N if a card never starts its main computation (R4 finding 7; narrows T2) | The chain stops at the first technical failure, so no later card runs before the earlier ones finish. If the owner abandons a card before its main computation starts, the N of the later cards and N_final follow AM2 and plan D13. The owner writes it down before any later card runs. If the three cards run, 42 / 52 / 54 and N_final = 54 stand. | D13 counts the cards that run; it governs over T2. |
| T16 | Changes to the notebooks after R4 (findings 4, 5 and 6; warnings) | Display only: no text is cut; a line explains why the full report shows N = 42 / 52 while the label uses N = 54; the label's inputs are printed when the label is pending. The warnings of block 3 are kept as a count and one example per kind, not one by one. | None of them changes a computed number. Storing every warning makes memory grow with the repetitions. |

**R4 findings 8-10:** 8 is fixed in the launcher. 9 is an instruction to the owner: lid open, charger connected. 10 needs no
change: T6 and T7 already say what to do.

**No outcome authorizes real money.**
