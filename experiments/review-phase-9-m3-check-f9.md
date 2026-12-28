# Check review: protocol v2.1, open door and Phase 9 amendment 2

Branch `feat/phase-9-m3-protocol`, diff from 49d5ef7 to HEAD c2c2344. Paths are relative to the repository. I changed no file, did not open `data/`, and ran no notebook or card.

## Result in short

- **STOP: 1.** The *total* stop now has one reading. The 50 % stop of *one strategy* still has more than one when money is added or taken out (C1).
- **Medium: 2** (C2, C3). Both change a later step. Neither changes a number, opens data or opens money.
- **Low: 4.**
- `src/doors.py` is correct.
- `scripts/check_seals.py`: 115 entries, 0 problems. `tests/test_doors.py`, `tests/test_check_seals.py` and `tests/test_basket_grade.py`: 171 passed. I did not run the full suite.

## Blocking issue

### C1 (STOP). "Without counting money added or taken out" gives different answers for the same account
- **Where:** `docs/evaluation-protocol.md`, section 14, OD6, third bullet (line 1122). The phrase comes from the text proposed for S1 in the first review, so that proposal was not precise enough.
- **Problem:** the sentence says that new money must not count, but not how to take it out. Invented case: 20 is put in, it falls to 14, 5 is added (19), and it falls to 13.

| Way to leave the 5 out | Fall | Does it stop at 50 %? |
|---|---|---|
| Follow the return, like the price of a share: 0.70 × 13/19 = 0.479 | 52.1 % | Yes |
| Add the 5 to the highest value: 13 against 25 | 48.0 % | **No** |
| Take the 5 out of today's value: 8 against 20 | 60.0 % | Yes |

- **Why STOP:** it decides when real money is sold, and two careful people would act differently. It is not urgent, because no money can move before a paper that ended well and a written yes. But the protocol is sealed, so it is cheaper to fix now.
- **Proposed text:** "a strategy **stops at a fall of 50 % from its highest value**. The fall is measured on an index that starts at 100 and moves only with the daily return of the strategy, costs included. Money added or taken out changes neither the index nor its highest value."

## The total stop of OD6: two examples

Rule used: loss of a strategy = money put in, minus money taken out, minus its value today; never below 0. The losses are added up. Total limit = 100, so the stop is at 50.

**Example 1: one wins, two lose.**

| Strategy | Put in | Today | Counts |
|---|---|---|---|
| A | 25 | 40 | 0 (it gains 15) |
| B, closed by its own stop | 25 | 12 | 13 |
| C | 25 | 14 | 11 |
| **Sum** | | | **24: it does not stop** |

The gain of A is not subtracted (24 − 15 = 9 would be wrong). Later D (25 to 11, loss 14) and E (20 to 8, loss 12) also fail: 24 + 14 + 12 = **50: everything stops**, although A is still winning.

**Example 2: new money after a loss.** B gets 20 and falls to 14: loss **6**. The owner adds 5: put in 25, value 19, loss still **6**, so new money does not hide it. It falls to 13: loss **12**. The sum has one answer. The stop of B itself does not (C1).

**Answer:** yes, when the total stop sounds has one reading. What happens after it is C2.

## Medium

### C2. It is not written what "everything stops" does, or how the lab starts again
- **Changes:** a later step, before the first money. It does not change when the stop sounds.
- **Where:** OD6, fourth bullet.
- **Problem:** the bullet for one strategy says that it sells at the next open. This one only says "everything stops, and the owner reviews". The losses are added up since the first day and never go down, so after the review the sum is still at 50 % or more. Read literally, nothing could start again.
- **Proposed text:** "Everything stops means that all the strategies sell at the next open and none buys. Nothing starts again until the owner writes, in a dated note, the result of the review and a new total limit. The losses are then counted from zero against that limit."
- For the owner to confirm: the restart from zero.

### C3. The permissions written for paper do not cover small money
- **Changes:** a later step. It blocks a permitted action and opens nothing.
- **Where:** `docs/evaluation-protocol.md`, section 10, rule 8, [v2.1] bullet; the last note of `experiments/holdout-log.md`; `CLAUDE.md`, line "Paper trading".
- **Problem:** small money also needs new prices every month and every trading day. Only "the code of paper" may skip `assert_no_holdout`, and only the yes for paper covers repeated readings. For small money each reading would need its own yes, which is the problem that M5 solved for paper.
- **Proposed text (protocol and a new dated note in the log):** "What is said here of the code of paper is also valid for the code of small money (OD6)."
- **Proposed text (`CLAUDE.md`):** "The written yes for small money (OD6) works in the same way: it covers the readings that its note lists, and nothing else."

## Low (can wait)

- **C4. The order of B1 and the rehearsal of a team.** Rehearsals and the queue are step 2, but teams are named in step 3 and need their own rehearsal and place. B1 says "in this order and no other". Text: "The rehearsal of a team is done after it is named and before the list is sealed, and the queue is committed again with it."
- **C5. The 25 % and money taken out.** It is not said whether money taken out frees room, or whether all strategies together may go over the limit (five at 25 % would be 125 %). Text: "The 25 % counts all the money ever put into the strategy, without subtracting what was taken out. All the strategies together never have more than the total limit put in."
- **C6. The formula of the loss is only implied.** Text for OD6: "loss = money put in, minus money taken out, minus value today; never below 0".
- **C7. `docs/kill-switch.md`, 2.1, is still titled "not adopted",** but OD6 now uses that trigger for paper and small money. The introduction of the document says it; the section does not. Text under the title: "[v2.1] Adopted for paper and the first small money (protocol, OD6). B15 stays for the backtest reports."

## Are the earlier findings settled?

| Finding | State |
|---|---|
| S1 | **Partly.** Total stop: yes. Highest value of one strategy: no (C1) |
| M1 cap | Yes. OD1 says that it is not applied unless the published rule has it |
| M2 basket of a team | Yes. The missing code is named and must come before the first card of a team |
| M3 teams in B1 | Yes, with a small question of order (C4) |
| M4 sealed list | Yes |
| M5 yes for paper | Yes for paper, in OD5, B1 and `CLAUDE.md`. Small money is C3 |
| M6 paper and holdout | Yes for paper. The log and the protocol say the same. Small money is C3 |
| M7 coins | Yes, in OD1, B2 and section 0 |
| M8 paper that ends badly | Yes |
| M9 total limit | Yes. B5 and OD6 agree |
| L1 to L5 | Yes. 5.21 % (5.53 %) matches `tables.md` |
| L6 `n_trials` | Left as a warning in the docstring. The check is still needed when a runner is connected |
| L7 template, L8 contents | Yes |
| L9 seals | Yes. Both amendments, the M1 design and its three outputs are in the list and in the deny list |

## New contradictions?

- **Protocol:** C1 is an unclear rule. C4, C5 and C7 are small gaps.
- **`CLAUDE.md`:** the new line agrees with OD5 and is stricter, because the yes must be typed in the session. The gap is C3.
- **Holdout log:** the note is added at the end, no old line changed, and it matches section 10. The gap is C3.
- **Phase 9 texts:** I found only C4. The amendment says that it wins where it differs.

## Does `src/doors.py` do what the rules say?

Yes.
- **OD1:** it refuses N below 26 alone and below 30 in a team. `team` has to be given, so it cannot be forgotten.
- **OD2:** the seven conditions and their limits are exact, NaN never passes, and the later window is not asked.
- **PF9, team:** the same conditions with percentile ≥ 95; a single strategy keeps ≥ 90.
- **Limits:** no runner calls it yet. The basket of a team and the case without a later window are still to be written, as the protocol says.

## What looks good

- The corrections follow the proposed texts closely and changed no threshold of a grade.
- The tests cover the new N of 30 and both sides of the limit.
- The new code reads no data and fits nothing, so I found no look-ahead or leakage. The diff has no keys or data files.

## What I could not check

- The private notes and the approvals of the owner.
- The full test suite.

**Verdict:** request changes. C1 is required. C2 and C3 would best go in the same edit, because the protocol is sealed; if not, they must be settled before the first paper or money.

ready after changes
