# Review: protocol v2.1, open door and Phase 9 amendment 2

Branch `feat/phase-9-m3-protocol`, HEAD 5a97e65aaad9285843a43e74477791271aac2ef4, against `main` 3f5c9923050c769a1a516351d2741338b60ae9d8. Paths are relative to the repository. I changed no tracked file, did not open `data/`, and ran no notebook or card. My checks used only invented numbers and the committed `results.json`.

## Result in short

- **STOP: 1.** The total stop of the money (OD6) cannot be computed as written.
- **Medium: 9.** Two can change a grade (M1, M2). The other seven change a rule or a later step.
- **Low: 9.**
- The code in `src/doors.py` is correct. Every quoted figure, counter and version that I could check is right.
- **The test suite is red at HEAD.** `tests/test_check_seals.py::test_nothing_sealed_changed_in_this_repository` fails because the recorded sha256 of the protocol is still that of v2.0. Commit 4a902e6 says the hash changes in the seal commit, so this is expected. It must be green before the push and the merge.

## Blocking issue

### S1. "The whole amount falls to 50 % of the total limit" has no single meaning
- **Where:** `docs/evaluation-protocol.md`, section 14, OD6, fourth bullet.
- **Problem:** "the whole amount" can be read in two ways.
  - If it is the money in use, one strategy with 25 % of the limit is already below 50 %. The stop sounds on the first day.
  - If it includes money not yet used, new money or a new strategy can hide old losses, unless earlier losses are carried along.
  - "Highest value" of one strategy has the same gap: money added or taken out moves it.
- **Why STOP:** it is the last brake on real money, and two people would give different answers.
- **Second part, checking:** the limit is private, so the repository cannot show that the rules are met. Percentages can be published without the amount.
- **Proposed text:** "Everything stops, and the owner reviews, when the losses added up since the first day, of all strategies, closed or open, costs included, reach **50 % of the total limit**. It is checked with the same close as the limit of each strategy. Gains of one strategy do not raise the limit. The 25 % is measured on the money put into a strategy. Its highest value is measured without money added or taken out. The note of each strategy, committed before its first order, says that the total limit is already written in the notes of the owner, with its date. Each monthly record gives, as a percentage of that limit: the money in each strategy, its fall from the highest value and the losses added up."
- **For the owner to confirm:** whether gains of one strategy may offset losses of another. My text says no, which is the more careful option.

## Medium

### M1. It is not said whether the 10 % volatility cap of PF10 applies to the open door
- **Changes:** a grade.
- **Where:** OD1 ("Sections 1 and 13 apply"), PF10 and OD6.
- **Problem:**
  - Section 13 includes a volatility cap of 10 % a year. The study had no cap: each market was held at full weight or not at all.
  - With the cap, the rule being graded is another one, and it resizes.
  - PF10 says that changing the cap or the alarm means revisiting the other. OD6 moves the alarm from 30 % to 50 % and does not mention the cap.
  - The two do not fit together. In my count with invented accounts at 10 % volatility, a strategy with **no edge** touched the 50 % stop 0.03 % of the time in 3 years and 7.9 % in 10 years. For a capped rule the stop almost never works.
- **Proposed text (OD1):** "The cap of PF10 is not applied unless it is part of the published rule. The card says which, before the run, and the same weights are used for both grades, in paper and with money. The limit of OD6 was chosen without that cap. If a rule has it, the note of OD5 says how often a strategy without an edge would touch the 50 %."
- If the owner prefers to keep the cap, the text must say that the study did not measure it.

### M2. A team has no defined basket, and it is wider than what was measured
- **Changes:** a grade.
- **Where:** PF9, team line; OD1; OD2, last condition.
- **Problem:**
  - The study measured only teams of **4**, with 1/4 each and one different market per member.
  - The text allows two or more members, any weights, several markets per member and even the same market twice.
  - "Its basket" is then undefined. `grade_basket` in `src/basket_grade.py` always uses equal weights over all the markets, which is wrong for unequal teams.
  - OD2 names only one code gap, the later window. It should also name this one.
- **Proposed text (PF9, team line):** "The basket of a team is the basket of each member, always held, with the weight of that member in the team; the weights of a market that appears twice are added. For random timing the whole table of the team moves together. The study measured teams of 4 with equal weights and one market each. The card of any other team says that it was not measured. Before the first card of a team, the code gets its basket, with tests."

### M3. No rule says how a team is formed inside B1
- **Changes:** a later step.
- **Where:** `experiments/phase-9-amendment-2.md`, B1; R1, lock 2.
- **Problem:**
  - B1 speaks only of ideas run one by one. By lock 2 of R1, a rule that already ran on the same history can never enter a team.
  - So the first card run alone removes that idea from every future team.
  - The study says a team is where the bar sees best: 74.2 % against 29.2 %. Good ideas could be lost by accident.
  - Whether a team gets a rehearsal, and where it goes in the queue, is not said either.
- **Proposed text (B1, step 3):** "In the same commit the owner says which ideas run alone and which form a team, with members, weights and reasons. An idea is in one of the two, not in both, because of lock 2 of R1. A team has its own rehearsal, with the settings of its members, and its place in the queue by the same rule. No team is formed after the first run of the phase."

### M4. The order of B1 is good, but the content of the sealed list is not fixed
- **Changes:** a rule.
- **Where:** B1, steps 3 and 4.
- **Problem:**
  - The rules of the doors are fixed before the search, and the finalists before their results. That part is enough.
  - But the second card is written after the result of the first is known. "Nothing of a card changes because of the result of another" cannot be checked if the first version of that card does not exist yet.
  - It is also not said whether the owner may drop or reorder the rest after seeing a result.
- **Proposed text (step 3):** "The sealed list fixes for each one, before the first run: the exact rule, markets, weights, costs, later window if there is one, and the first and last day. The list and its order do not change after the first run. An idea that is dropped stays in it with its reason. A card may differ from the list only because of its data audit, and it says so."

### M5. Paper has no "yes of the owner", and `CLAUDE.md` makes it unworkable as written
- **Changes:** a later step.
- **Where:** OD5; B1, steps 4 and 5.
- **Problem:**
  - Cards and money name the yes. Paper does not, although it reads holdout dates.
  - Nothing can start legally today, because `CLAUDE.md` asks for a yes for any run that reads real data. That is why this is not a STOP.
  - But there "one yes is one start". Paper reads prices every month for the signal and every trading day for the stop, so each reading would need a new yes.
  - Step 4 also puts the yes only next to the card, so the audit and the download look free.
- **Proposed text (OD5):** "Paper starts only with a written yes of the owner for that rule and that note. The yes covers the readings that the note lists (which prices, how often, until when) and nothing else. Any other reading needs another yes."
- **Proposed text (B1, step 4):** "data audit in which no rule is computed (its download and its run need their own yes, `CLAUDE.md`)".
- `CLAUDE.md` needs one line that accepts this kind of yes. That is a change for the owner to approve.

### M6. Paper and the holdout contradict each other for the best rules
- **Changes:** a rule.
- **Where:** section 10, rule 8, [v2.1] bullet; OD3; `experiments/holdout-log.md`.
- **Problem:**
  - A rule with "indications" or "pass" has a holdout window fixed when it is frozen, and that window "never changes".
  - If the rule goes to paper, and then to money without an end date, those same months become "seen" for it. Its window is then spent, or the two rules conflict. The best rules would lose their only final test.
  - The signal also needs prices from **before** the first day of paper, which fall in the seen block and the holdout. The text speaks only of "new prices". Rule 6 (`assert_no_holdout`) would stop that code.
  - Section 10 says that its rules are those of `experiments/holdout-log.md`. That file does not have the new bullet, and it is not in "Files touched by v2.1".
- **Proposed text:** "For the same frozen rule, without any change, the months in paper or with small money do not close its own holdout window: nothing can be chosen any more. The card of the opening says that those months had been watched. A new version cannot use them. The code of paper may load the earlier prices that the signal needs, only to compute the signal. No return, Sharpe ratio or balance of days before the first day of paper is computed. That code is the only one that does not call `assert_no_holdout`, and it refuses to grade."
- Add the same text as a dated note in `experiments/holdout-log.md`.
- **For the owner:** the other option is that paper spends the window. Either one works, but it must be written.

### M7. Coins and rules that are not monthly have no clear place
- **Changes:** a rule and a later step.
- **Where:** OD1; amendment 2, B2; section 0 (scope).
- **Problem:**
  - OD1 speaks of "each market". Section 13 has a trading-day calendar, 252 days and U.S. dollars, and PF6 leaves out baskets that hold a coin. It is not said whether one coin alone, with a monthly rule, can use the open door. The line "below that, N = 26 is used" would matter only for ETH, so it suggests yes.
  - B2 orders the queue by the open door. Rules on one coin that decide daily, and the carry, are inside the scope of the plan but have no open door. They have no place in the queue.
  - Section 0 says that the scope is "the same as that of v2.0" (baskets of funds), but OD1 adds a single market outside crypto.
- **Proposed text (OD1):** "Only markets outside crypto. A rule on a coin keeps the grade of its own sections."
- **Proposed text (B2):** "An idea that the open door does not cover is ordered by how often its own grade would recognize it, and its page says so."
- **Proposed text (section 0):** "the same as that of v2.0, and also a single exchange-traded fund, long only and without leverage (section 14)".
- If the owner wants coins in, OD1 must name the calendar, the cash, the costs (2.1), the annualization and the counter.

### M8. Nothing says what happens if paper does not end well
- **Changes:** a later step, and it is harder than it needs to be.
- **Where:** OD5.
- **Problem:**
  - One late order in three months means that paper did not end well. It is not said whether it can start again, so a good idea could be lost by a computer that was off.
  - The closeness to the simulation is written in the note but is not part of "it ends well". It would decide nothing.
- **Proposed text:** "It ends well if every order went out on its date, no rule was broken and the difference with the simulation stayed inside what the note fixed. If not, the cause is written and corrected, and a new paper of the same rule starts from zero, with a new note and a new yes. If OD6 stopped it, it does not start again without a new version."

### M9. Amendment 1 asked for the total limit "as a share of the savings", and B5 removes it without a substitute
- **Changes:** a rule.
- **Where:** amendment 2, B5; amendment 1, A1.
- **Problem:** B5 is valid, because it says that it wins, and the privacy reason is good. But A1 also said "Without them there is no real money", and now nothing in the repository shows that the limit exists.
- **Proposed text (B5):** "It replaces the share of savings of A1. Before the first order, a dated note in the repository says that the amount is written, without giving it. Without that note there is no real money." The second part of S1 covers the monthly record.

## Low (can wait)

- **L1. "The door was measured with N of 26 or more" is true only for a strategy alone.** Teams were measured from N = 30. Text: "with N of 26 or more alone, and 30 or more in a team; below that, those values are used". `src/doors.py` would then need the 30 for teams.
- **L2. The "Why" of OD2 mixes settings.** The figure alone uses N = 30, the one for teams N = 34, both with normal noise. A "good" strategy had a Sharpe ratio of about 0.40 against 0.30 for its basket. Text: add "(N = 30 alone, 34 in a team; a good member has about 0.40 against 0.30 for its basket)".
- **L3. Today's grade alone also goes above 5 % in its worst world:** 5.21 % (upper end 5.53 %). The review of M1 asked for this to be said (its L7). Text for PF9: "The 5 % holds for a team; the grade of a single strategy reached 5.21 % (5.53 %) in its worst world."
- **L4. The signal "Search" of R4 does not say which door it uses now.** Text for B2: "The 50 % of R4 is also read with the open door."
- **L5. `KS1` says 00:00 UTC and OD6 says the close of the trading day.** Text for OD6: "For these rules it takes the place of the hour of KS1. The trigger is the one at the close (`docs/kill-switch.md`, 2.1)."
- **L6. `open_door` cannot see whether `m.dsr` was computed with the same `n_trials`.** Only the docstring asks for it. When it is connected to `grade_basket`, it should read `dsr_by_n[n]`, with a test in which the two N differ.
- **L7. `experiments/TEMPLATE.md` changed only its version.** It has no place for the second grade, although the new item of section 11 asks for both side by side. Text: "**Open door (section 14, if it applies):** fit for practice | not fit for practice. It is not a label."
- **L8. The contents list of the protocol jumps from section 12 to 14.** Section 13 was already missing before this branch.
- **L9. Amendments 1 and 2 and the design of M1 are not in `experiments/sealed-files.json`.** The first two override sealed files. The owner should add them, or a note should say why not. The deny list in `.claude/settings.json` has the same gap.

## Your questions

| Question | Answer |
|---|---|
| Does section 14 define what the study measured? | The seven conditions, yes, exactly. The scope is wider: the cap (M1), other teams (M2), coins (M7), team N below 30 (L1) |
| Does the code do what PF9 (team) and OD2 say? | Yes. The exact limits, NaN and N below 26 behave as written. The tests cover each broken condition. No runner calls it yet |
| Contradictions with other rules? | PF10 (M1), rule 8 and the holdout log (M6), scope of section 0 (M7), KS1 (L5) |
| Later steps without a rule? | Teams in the queue (M3), paper that ends badly (M8), ideas without an open door (M7) |
| Is the order of B1 enough? | For the search, yes. Between cards, only with M4 |
| Can anything run, or money be used, without the yes? | Not today, because `CLAUDE.md` stops it. Money needs a written yes in OD6. Paper does not name it (M5) |
| Can the open door be read as evidence of an edge? | I found no place. Section 14, OD3, the text of the code and its test all prevent it |
| Can the limits be checked? | 25 % and 50 % per strategy, yes, with the text of S1. The total stop, no (S1) |
| Is any rule harder than needed? | M3 and M8 can lose good ideas. At 60 % volatility the 50 % stop would close 84 % of healthy strategies in 3 years. The text says it, and it is a decision of the owner |

## What looks good

- **Study figures.** I repeated the choice of both doors from `results.json` with the code of the study and got the same two. The figures quoted in PF9, OD2 and B6 match `tables.md`: 5.97 (6.31), 4.16 (4.45), 49.4, 48.9, 29.2, 11.1, 74.2, 6.0, 4.9, 46.4, 30.2, 31.8 and 9.33.
- **Stop figures.** My own count (8,000 accounts) gave 35.6 %, 2.2 % and 83.5 %. The text says 36, 2 and 84.
- **Counters.** 68 to 69, 14 to 15, 3 to 4 and 24 to 25 agree in the V5 row, section 5.5, the table and the note of `experiments/trial-counter.md`. Old lines were not rewritten.
- **Version.** 2.1 is the same in the protocol, the template, `src/report.py`, `docs/backtester.md`, the README and the tests.
- **Honesty.** B6 says that the change of T7 decided the open door, and what the old rule would have chosen.
- **Look-ahead, leakage and security.** The new code reads no data and fits nothing. The diff has no keys or data files.
- **Tests that I ran.** The tests of doors, docs, report and basket grade: 211 passed. The seal, basket data and trend card tests: 187 passed, 1 skipped, 1 failed (the seal, explained above).

## What I could not check

- The approvals of the owner, his private notes and the total limit.
- The original count of the author for the stop, which is outside the repository. I repeated only its result.
- How often the door passes teams of 2 or 3, unequal weights, capped weights or daily data. The study did not measure them.
- The full test suite. I ran only the files listed above.

**Verdict:** request changes.

ready after changes
