# Short check: Phase 9 M4, notes corrected after their review and amendment 3

Branch `feat/phase-9-m4-notes`, commit `f731ff7170e9251f83b96e7f8e8b946b4715fc16`. I read:
- the saved review, the diff of the two notes since `54971d90acd3ccaa8ac6f76e791818acc1e4774d`, and `experiments/phase-9-amendment-3.md`;
- for comparison: the plan, the starting rules, amendments 1 and 2, the M1 design, the first part of `src/team_bar.py`, protocol sections 0, 4.3 and 14, some lines of section 13, and `experiments/trial-counter.md`.

Text only: no data, web, notebook or card, and no file changed.

**Result: 0 STOP, 0 medium, 5 low.**

## 1. Is each finding settled?

| Finding | Settled? | Where |
|---|---|---|
| S1 coins | Yes, by the choice of the owner: they wait. The wrong grade is gone from E4 | Amendment 3, C2; filter F1; rehearsal E3, E4 |
| S2 finalist removed with no reason | Yes. Only to limit readings, with a written reason from the sheet. An idea whose result he knew stays in | Filter F3, step 5 |
| M1 scaled crisis | Yes. -2.3 % for bonds is right (6 x 7 / 18) | Amendment 3, C1; rehearsal E2 |
| M2 rehearsal of a team | Yes. Lowest amount, season probability and independent seasons are fixed | Rehearsal E5 |
| M3 second helper | Yes. Mixed order, also the waiting ones, with the cost table and the rules already run | Filter F3, steps 3 and 4 |
| M4 Q4 | Yes, without its part on coins, as the owner chose | Filter F1, Q4 |
| M5 version of a study | Yes. One order of words can be clearer: N2 | Filter F1, Q1 |
| M6 rules already run | Yes. Outside crypto, the only row whose status says "run" is card 39. Notebooks 12 and 17 to 19 say "counted", but they are on coins, which wait | Filter F1, Q7 |
| M7 Q1 | Yes | Filter F1, Q1 |
| M8 missing figures | Yes. The second helper is not told about this wait: N1 | Filter F3, step 1 |
| M9 paths for a result | Yes. Line numbers only, a fixed list of words, and the bench marked "not blind" | Filter F2; F3, step 2 |
| L1 to L7 | Yes, all seven | Rehearsal header, E2, E5, E7, E8; filter F1; amendment 3, C3 |

The new figures of E8 for one stock market with 30 years (35 / 19 and 57 / 35) are now within about 1 point of those of the first review (35 / 19 and 56 / 34). The figures quoted in C1 and C2 match that review.

## 2. Does amendment 3 contradict the protocol, or leave a later step without a rule?

**No contradiction found.**
- **C1** changes only invented worlds. The protocol does not fix that crisis.
- **C2** is narrower than the protocol, which allows coins but does not oblige the lab to run them. It agrees with OD1 (the open door does not cover coins) and with B1 (an idea outside the list of finalists does not run in this phase). It says what would bring the coins back.
- **C3** moves the code earlier and changes nothing else.

No later step is left without a rule that would decide an idea. Two small gaps are N3 and N4.

## 3. Did the changes open a new hole?

**No path found for a result to reach whoever chooses.** The yes/no answers of F3, step 1 say whether figures exist, not whether they are good. The first helper does read results, but the version is taken by a written order that never looks at them.

**Decisions left for later:** the method is fixed before the published results are read. Only the repair of a mistake in the code has no rule (N3).

## Blocking issues

None.

## Low (can wait)

**N1. The second helper does not know one reason to wait.** `experiments/phase-9-m4-filter.md`, F1, "Waiting is not failing", and F3, step 3. An idea whose advantage cannot be worked out waits by F3, step 1, but the second helper gets F1, where that reason is missing. It could answer "goes on" and create a false disagreement. The rule itself is clear, so no result changes. In the same way, F3, step 4 and F4 count only the waits caused by a question, not those for shorts or missing figures.
> Add to the list of F1: "or an advantage that cannot be worked out (F3, step 1)". Add to F4: "and how many wait for each of the other reasons".

**N2. Which version, if the main one was not kept.** `experiments/phase-9-m4-filter.md`, F1, "Q1, several versions". If the authors call a long-short version the main one and it is not kept, "if they name none" does not fit exactly. The natural reading is the first of those kept.
> "Among them, the one that the authors call the main one; if that one is not among them, or they name none, the first of those kept that the text describes."

**N3. A mistake in the code found after the results are read.** `experiments/phase-9-amendment-3.md`, C3, and E6 of the rehearsal note ("One run for each idea"). Nothing says what happens then. Any correction would apply to all ideas, so it does not favour one, but it is better written before.
> "If a mistake appears in the code after that, it is corrected so that it does what the note says, with a dated note and a review, and all the ideas are rehearsed again with the same seeds. The first figures are kept."

**N4. "The carry" in C2.** `experiments/phase-9-amendment-3.md`, C2, and E3 of the rehearsal note. The title of C2 speaks of coins and the plan speaks of "the delta-neutral carry", so the meaning is clear in context. But place 5 of the search is "interest, dividends and carry". A long-only rule on currencies or bonds chosen by their interest has a row in the table and should not wait because of that word.
> "the carry" -> "the delta-neutral carry of coins (protocol 2.2)". Add: "A long-only rule that chooses currencies or bonds by their interest is not this carry: it takes its row."

**N5. Seed of the amounts of a team.** `experiments/phase-9-m5-rehearsal-note.md`, E5 and E6. The amount of each member is found again with the months of the team, but it is not said whether it uses the number of the idea or that of the team. It only moves the noise of the count.
> "The amount of a member is found with the number of its idea, also inside a team."

N1, N2 and N4 are worth a line before the three texts are sealed, or a dated note before the first query. None of them has to stop the merge.

## What looks good

- The owner's decision on coins is written openly, with its reason and what would bring them back.
- The three texts agree with each other on coins, on the crisis and on when the code is written.
- `scripts/check_seals.py` gives 115 entries and 0 problems. The sha256 of the three files, taken from Git, match those of the owner's prompt.
- Against `origin/main` the branch has only four text files: no data, no secrets, English everywhere.

## What I could not check

- The new counts of 10,000 worlds of E8: they are outside the repository and rest on the word of the author.
- The bench of the owner, and which of its results are known.
- I did not run the test suite.

**Verdict:** approve.

ready to merge
