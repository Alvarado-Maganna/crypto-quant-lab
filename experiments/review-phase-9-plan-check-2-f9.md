# Second check review: branch `feat/phase-9-plan`, from `5cb2875c79ec0b69141cd0d545ad60a12acb04cf` to `202e4fc79fa2bba10d35e5034afd11e65b69a0eb`

Text only. I did not open `data/`, did not run any notebook, card or test suite, and changed no file. I ran read-only Git commands, text searches and `scripts/check_seals.py`. Paths are relative to the repository.

## Short answer

- **0 STOP, 0 medium, 5 low.**
- C1 to C8 are solved. C7 leaves a small remainder (L1).
- No old line changed in `experiments/trial-counter.md` or `experiments/holdout-log.md`.

## Blocking issues

None.

## C1 to C8

Unless another file is named, lines are those of `experiments/phase-9-plan.md`.

| # | State | Where | Check |
|---|---|---|---|
| C1 | solved | 101-104 | Agrees with protocol 0, 2.2 and 5.2.e, and with section 13 ("several markets at once"). "That coin always held" agrees with the default benchmark of 8.4.b |
| C2 | solved | 115 | Agrees with R2 and R3. A result seen by accident still adds 1 (R3, step 3) |
| C3 | solved | `experiments/trial-counter.md`, 75 | True: `experiments/phase-8-sealed-list.md`, lines 97-98, names it, and its only commit is of 2026-12-24 |
| C4 | solved | 121-127 | Says openly what the repository cannot prove. Wording: L4 |
| C5 | solved | 117 | None |
| C6 | solved | 80-81 | Decides every pair of rows with the same cost: no two of them have the same volatility |
| C7 | solved, small remainder | `experiments/phase-9-starting-rules.md`, 3-5 | L1 |
| C8 | solved | `experiments/holdout-log.md`, 62-63 | Says that the look did weigh in an opinion, which is more honest than the text proposed. Consequence: L2 |

## Old lines

| File | Added | Removed | Check |
|---|---|---|---|
| `experiments/trial-counter.md` | 2 | 0 | The old version is, byte by byte, the start of the new one |
| `experiments/holdout-log.md` | 3 | 0 | The same |

Against `main`, both files also have 0 lines removed. No counter changes in this commit: 68, 14, 3 and 24.

## Low findings (they can wait)

### L1. `experiments/phase-9-starting-rules.md`, line 4: R1 was also changed
The new sentence says that R2 and R3 were completed after the review. On this branch lock 4 of R1 also changed ("own result" became "own result or contribution"). The rule itself is clear and the plan uses it correctly (N = 30), so no number changes. Git shows the change. More exact: "R1 (lock 4), R2 and R3 were completed".

### L2. `experiments/holdout-log.md`, lines 62-63: what follows from the look
The look included months of the seen block and days of the holdout, and it weighed in an opinion about an idea. Protocol 1.1.b, as section 10 quotes it, forbids choosing a rule on the seen block. This is not a breach today: nothing has been chosen, and the idea is marked "not blind". If it becomes a finalist, its page in M6 should say that this look weighed in, and that the reasons for choosing it do not rest on it. The older sentence "None was used to choose anything" belongs to another list of looks, so there is no contradiction.

### L3. `experiments/phase-9-plan.md`, lines 103-104: rules that pool several coins
The text gives the basket of a rule on one coin and leaves that of the carry to the note before M4. It does not name a rule applied to several coins (protocol 12, PC1). That same note can add it before any result is read.

### L4. `experiments/phase-9-plan.md`, lines 126-127: which groups
"The groups of that note that OE1 does not name" can also be read as including the long-short group, which is left out by PF6 and not by a decision in the notes of the owner. The wide reading only makes a card report more, so it is the cautious side.

### L5. `experiments/phase-9-plan.md`, lines 115 and 139-141: ideas that wait before being finalists
Section 8 promises a list of "every finalist that waits or was dropped". An idea known to wait from the blind sheet may never be a finalist, so section 8 does not clearly cover it. It is not lost: D3 and section 5 keep it in the list, and R3 saves the lists of the helper. The summary of M6 can simply include these ideas. The same summary should say whether they count in the "Search" signal of R4, which only asks for a review.

## What looks good

- No new sentence contradicts the protocol, and I found none that the repository proves false. The only inexact one is that of L1.
- The new rules are on the strict side: one search, no reading without a purpose, and more groups named next to the DSR.
- The diff touches four text files. It has no code, data, secrets or local paths with a user name.
- `scripts/check_seals.py`: 107 entries, 0 problems. The two new files are not in the list yet, as expected.

## What I could not check

- The notes of the owner outside the repository, including how much the look of C8 weighed and the exact date on which the intraday result was read.
- That the closed-end fund idea "has not been run on any data": I found no run of it in a text search of the repository (notebooks left out), but the repository cannot prove it for work done elsewhere.

## Verdict

Approve. None of the five low findings needs to be settled before the seal. L1 and L4 are in files about to be sealed, so correcting them later would need a dated amendment, but neither changes what a rule does.

ready to seal
