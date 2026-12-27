# Check review: branch `feat/phase-9-plan`, from `d9eda975a987d08a764c638b67cee2df234d62a6` to `8bc60c5`

Limits kept: text only. I did not open `data/`, did not run any notebook or card, and changed no file. I ran read-only Git commands, file hashes and `scripts/check_seals.py`. Paths are relative to the repository.

## Short answer

- **0 STOP, 0 high, 0 medium, 8 low.**
- P1 to P18 are solved. P2, P3, P6 and P14 leave small remainders, all low.
- The count is consistent: 22 + 2 = 24, then 25 after M3, N = 30 for a team of 4, and 34 with four new finalists.
- No old line changed in `experiments/trial-counter.md` (10 lines added, 0 removed) or in `experiments/holdout-log.md` (3 added, 0 removed). This holds against `d9eda97`. Against `main` the totals are the same.

## Blocking issues

None.

## P1 to P18

Unless another file is named, lines are those of `experiments/phase-9-plan.md`.

| # | State | Where | New gap or contradiction |
|---|---|---|---|
| P1 | solved | 110-111; `experiments/phase-9-starting-rules.md`, 58 | "of that search" leaves a second search open: C5 |
| P2 | solved | 80-82, 86-87 | no tie-break when two rows have the same cost: C6 |
| P3 | solved | 84-85, 100-102 | wrong reference, and one kind of idea is missing: C1. Ideas already known to wait can still spend a trial: C2 |
| P4 | solved | 95-98; `experiments/phase-9-starting-rules.md`, 37-38 | none. If the turnover is missing, the largest one allowed is used, which is the cautious side |
| P5 | solved | 45-47 | none. N = 30, 34, 40, 60 and 80, and the limit must hold at each |
| P6 | solved | 37, 45, 115-117; `experiments/trial-counter.md`, 35 and 66-72 | wording: C3 and C4 |
| P7 | solved | `README.md`, 128 | none |
| P8 | solved | 65 | none |
| P9 | solved | 83 | none |
| P10 | solved | 93 | none |
| P11 | solved | 53-54 | none |
| P12 | solved | 57 | none |
| P13 | solved | 48-49 | none. The figures are promised for the design of M1, so they cannot be checked yet |
| P14 | solved in the plan | 3 | the same phrase stays in the starting rules: C7 |
| P15 | solved | 61-62 | none |
| P16 | solved | 76 | none |
| P17 | solved | 30, 126-127 | none |
| P18 | solved | 121; `experiments/holdout-log.md`, 59-60 | the note does not say whether the look was used: C8 |

## The count

| Check | Result |
|---|---|
| New row | +2 to "traditional markets, long only", 22 to 24. The row has the 11 columns of the table |
| Other counters | 68, 14 and 3, unchanged |
| M3 | +1 to each: 69, 15, 4 and 25. Matches line 37 |
| Team of 4 | 25 + 4 + 1 = 30. Matches line 45 and R1, lock 4 |
| Four new finalists read | 34. Matches line 46 |
| Team with a coin | 69 + 5 = 74 before any reading, so N = 80 covers it with room for 6 more trials |
| R3 | "In doubt, it adds" is applied to the 2 new ones. The 4 doubtful results of OE1 stay out, as R3, step 3, says |
| OE1 | The 3 clear results were already in the 22. Card 39 keeps N = 19 and is not re-graded |
| PF6 | One counter for all long-only exposure outside crypto; long-short results are listed and not counted. Both are respected |

## Low findings (none needs to be settled before the seal)

### C1. LOW. `experiments/phase-9-plan.md`, lines 100-102: wrong reference, and one kind of idea is missing
- 5.2.e says which **counter** a BTC long/short or a carry uses. It does not give a grade. The scope is in section 0 and 2.2, and the label is in 8.4.c with D10 of `experiments/phase-5-plan.md`.
- Section 13 covers accounts that hold "several markets at once". A rule on one market outside crypto (for example, one stock fund) has no clear grade, and the list does not name it.
- These coin ideas do go to a rehearsal, but R2 compares with "its own basket". Nothing says what the basket of a one-market rule is. This can go in the note due before M4 (lines 88-89).
- **Proposed text:** "Rules on one coin at 1x and the delta-neutral carry are inside the scope (protocol 0 and 2.2; counters in 5.2.e) and are not in this group. A rule on a single market outside crypto is in this group. For a rule on one coin, 'its basket' is that coin always held; for the carry, the note before M4 says it."

### C2. LOW. `experiments/phase-9-plan.md`, lines 84-87 and 100-101: a trial can be spent for nothing
- Whether an idea lacks a row, a later window of 10 years or a grade is known from the blind sheet. The text does not say that its results stay unread. Reading them adds 1 for good and leads to no rehearsal.
- **Proposed text (section 6):** "The results of an idea that is already known to wait (no row, no data, no later window or no grade) are not read, so it adds 0."

### C3. LOW. `experiments/trial-counter.md`, line 68: one date does not match the repository
- "The readings below were made on 2026-12-25" covers every bullet. But "intraday trend on Nasdaq and SPY" is already in `experiments/phase-8-sealed-list.md`, sealed on 2026-12-23, and the Nasdaq one is in `experiments/phase-7-summary.md`, line 98, dated 2026-12-22. The count does not change.
- **Proposed text (dated note, old lines stay):** "Note: the intraday trend on Nasdaq and SPY was read before 2026-12-25; the sealed list of Phase 8 already names it. No counter changes."

### C4. LOW. `experiments/trial-counter.md`, line 70, against R3, step 3: readings left out that R3 does not name
- R3 names only the 4 doubtful results of OE1 as not added. The new note leaves out three more groups: stocks removed from an index, drift after earnings surprises, and the 1932 and 2009 groups.
- This is not a contradiction. R3 rules "later readings", and the note says that the owner had already decided it. But that decision is in notes outside the repository, and OE1 does not mention these groups. The first bullet says so only in general.
- A Phase 9 card that reports its DSR "with the 4" would not show these groups.
- **Proposed text (section 7 of the plan):** "The decision not to count the other groups of that note is in the notes of the owner, so the repository does not prove it. A Phase 9 card on that counter names them next to its DSR."
- Also, line 115 says that the published results read before this plan "are in" three places. Card 39, section 2, and `experiments/phase-7-summary.md` list other looks. **Proposed text:** "are mainly in". Line 116 should name the note as "Phase 9 plan, 2026-12-27", because the card 39 note has the same date.

### C5. LOW. `experiments/phase-9-plan.md`, lines 110-111: a second search is not ruled out or defined
- The list is closed for "that search". A second search, started after reading the results of the first, would be possible without a written reason. Every reading would still count.
- **Proposed text:** "M4 has one search. Another one needs a dated amendment, reviewed before it starts."

### C6. LOW. `experiments/phase-9-plan.md`, line 80: tie between rows
- "The one with the higher cost" does not decide between rows that both cost 0.34 %. Foreign government bonds could be bonds or currencies.
- **Proposed text:** "If the cost is the same, the one with the higher volatility."

### C7. LOW. `experiments/phase-9-starting-rules.md`, lines 3-4: the phrase corrected by P14 remains here
- It still says "before any Phase 9 idea was searched". Section 7 of the plan declares a bench already read and an extract seen the same day. The file also does not say that R2 and R3 were completed after a review.
- **Proposed text:** "before the search of M4 (what had already been seen is in section 7 of the plan). R2 and R3 were completed the same day, after the review of the plan."

### C8. LOW. `experiments/holdout-log.md`, lines 59-60: it does not say whether the look was used
- The note of 2026-12-26 says "None was used to choose anything". The new one says nothing about it.
- **Proposed text (dated note, only if true):** "The look of 2026-12-25 was not used to choose anything. If its rule enters the search of Phase 9, it is marked 'not blind'."

## Sentences that claim too much

- The date of C3 is the only new statement that the repository contradicts.
- The repository cannot show the bench of the owner, the 2026-12-25 readings, the 2026-12-26 decision on the extra groups, or the earlier rehearsal with N = 23. The texts say "outside the repository" for the bench, the notes and the rehearsal. For the extra groups it is less clear (C4).
- I found no new claim of profit, of an edge or of a measurement that was not made. The grid and the table are labelled ASSUMED.

## What looks good

- The stricter choice was taken where there was doubt: the 2 unclear readings add, the false-pass limit must hold at every N, and N = 30 is never quoted alone.
- The settings of each idea are fixed in a commit before its results are read, so the order can be checked in Git.
- No real data and no rule computed (D1). The holdout stays closed.
- The diff touches five text files. It has no code, data, secrets or local paths with a user name.
- `scripts/check_seals.py`: 107 entries, 0 problems.

## What I could not check

- The notes and the bench of the owner. I cannot say whether 2 is the full number of uncounted readings; the note itself calls it a floor.
- Whether other readings listed in the note include months after 2025-11-30.
- The published studies: I did not look any of them up.
- Whether the assumed values and the grid up to 0.60 are reasonable. That needs a simulation.
- The test suite: I did not run it.

## Verdict

Approve. The eight low findings can wait. C1, C2, C5, C6 and C7, and the plan text of C4, touch files that are about to be sealed, so changing them later would need a dated amendment. The owner may prefer to settle them now, but none requires it.

ready to seal
