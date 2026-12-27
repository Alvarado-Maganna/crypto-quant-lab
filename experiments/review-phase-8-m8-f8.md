# Review: branch `feat/phase-8-close` at `385696d`, against `main`

Limits kept: I did not open `data/` and did not run any notebook or card. I read saved outputs only and changed no file. Line numbers are those of the files at `385696d`.

## Short answer

- Every number in the results table, every hash, commit, merge time and counter that I could trace is right.
- The label, the verdict and the counters are right.
- Two findings are marked STOP. Both are gaps between rules, not wrong figures: H1 in `CLAUDE.md` and H2 in R2.
- Several Phase 9 rules can be read in two ways, and one of the readings makes a result easier to accept.

## Blocking findings (STOP)

### H1. HIGH, STOP. `CLAUDE.md`, lines 69-72: a short run on real data that is not "the run of a card" has no rule
- **What is wrong:** line 69 covers "the run of a card". Line 71 covers other runs that read real data, but only above about 10 minutes. Nothing covers a short one: a count or preflight before a card, a data audit, a script that loads prices.
- **Why it matters:** the size limit does not protect anything here. The saved stamps of card 39 show that its whole run took 7 seconds (18:21:14 to 18:21:21 UTC). Line 72 lists what may be started without asking, but does not say that everything else needs a yes. The old text had the same gap. The new text claims to settle who starts what, so it should close it.
- **Proposed text for line 71:** "Any other run that reads real market data, however short (a count, a preflight, an audit, a download), also needs the owner's yes for that run, typed in the session. If it takes more than about 10 minutes, the owner launches it: prepare it and do not start it."

### H2. MEDIUM, STOP. `experiments/phase-9-starting-rules.md`, lines 29-30 (R2): the assumed edge contradicts protocol 5.1
- **What is wrong:** R2 feeds a study with invented data with "the published advantage of the rule ... reduced by 60 %". Protocol 5.1 (synthetic data, v1.3) says that the parameters of such a study may be assumed or taken from a few committed summary figures, and that "They are never the result of a strategy (buy & hold is allowed)". A published advantage is the result of a strategy, also after the reduction.
- **Second problem:** "nothing is taken from a real result" contradicts the sentence before it, because the published advantage is a real result.
- **Third problem:** line 4 says that the protocol wins where it is stricter. Read literally, R2 could not be applied as written.
- **Proposed text:** "**Assumed edge:** the rehearsal uses a fixed grid of assumed advantages over the basket, written before any published result is read. It gives the smallest advantage that the bar recognizes at least 50 % of the time. The published advantage over the basket, reduced by 60 %, is then compared with that number. It is never a parameter of the study (protocol 5.1)."
- **Alternative:** the owner changes 5.1 with a new protocol version (5.5).

## Other findings: Phase 9 rules

### H3. MEDIUM. Lines 11-12 (R1): approval by the owner is not enough to grade a team
- "Nothing is graded this way on real data until the study is reviewed and the owner approves it" can be read as: a yes is enough. A team grade is a new way to give a label. It needs a new protocol version, and +1 to the open counters if it is written after seeing results (5.5).
- **Proposed text:** "... until the study is reviewed, the owner approves it, and a new protocol version defines the grade, with its trials (protocol 5.5)."

### H4. MEDIUM. Line 15 (R1, lock 2): it only closes the door to winners
- "Nobody enters because it already won on the same history" leaves open a rule that almost passed, or one chosen for another reason after its result was seen. Card 39 is excluded by name; cards 22-38 are not.
- **Proposed text:** "No rule that the lab already ran on the same history enters, whatever its label or the reason given. Card 39 does not come back."

### H5. MEDIUM. Line 17 (R1, lock 4): it does not say how the members count
- Reporting the contribution of each member shows a result per member. By 5.1, a variant whose result is seen is a trial. The rule does not say if a team adds 1, or 1 plus its members. The cheaper reading gives a lower N and an easier DSR.
- **Proposed text to add:** "The study proposes, before any real data, how many trials a team adds. Until a protocol version fixes it, the team adds 1 and each member whose own result is shown adds 1."

### H6. MEDIUM. Line 20 (R1): "5 % or less" does not say what is measured
- It can be the point estimate or the upper end of the interval. In Phase 8 the two gave different answers: 4.74 % and 5.17 % (`experiments/phase-8-m0a-results.md`).
- **Proposed text:** "The upper end of the 95 % interval of the false passes stays at 5 % or less in every world without skill." If the owner prefers the point estimate, the rule should say so.

### H7. MEDIUM. Lines 24-26 (R2): the 50 % can be reached by choosing the settings
- The text does not fix: which label counts as "recognize"; which N is used; the Sharpe ratio of the basket, its volatility and correlations; whether the edge is a difference of Sharpe ratios or of returns; what happens if the study does not report a basket; or how many times the rehearsal may be repeated.
- **Proposed text to add:** "'Recognize' means the label 'indications' or 'pass' under the protocol in force, with N = the counter after the card. The advantage is a difference of yearly excess Sharpe ratios. If the study does not give it against its own basket, the idea waits. The settings of the invented markets are fixed in the plan, the same for every idea. One rehearsal per idea; it is not repeated with other settings."

### H8. MEDIUM. Lines 40-42 (R3, step 1): the helper can filter by results without leaving a trace
- The helper sees the results. The rule does not say that it hands over every study it read. If it leaves out the weak ones, there is a selection by result that adds 0 to the counter.
- **Proposed text to add:** "The helper does not choose. It hands over every study it read that has an exact rule, and a list of the ones it left out with the reason, which can never be the result. The searches and both lists are saved in the repository."

### H9. MEDIUM. Lines 38 and 43-45 (R3), with `experiments/phase-8-summary.md` line 69: "no rule said" is stronger than the record
- The summary says that no rule said how published results count once a counter is open. R3 says that 5.2.f and PF6 "only say how a counter opens". But the sealed decisions of M4 (OE1) and card 39 (5b) say that protocol 5.1, taken literally, leans towards counting them. So there was a rule, and the reading against E1 had support.
- R3 also does not say that the added trials enter the N of the next label. That was exactly the point of OE1.
- **Proposed text for the summary:** "**The protocol did not say clearly how published results count once a counter is open.** 5.1, taken literally, leans towards counting them. For E1 the owner chose the reading more favourable to it (OE1), and the card says so."
- **Proposed text to add to R3, step 2:** "They are part of the N of the DSR of every card sealed after that."

### H10. LOW. Line 45 (R3, step 3): the four doubtful results of Phase 8
- "In doubt, it adds" does not say if the 4 doubtful results of OE1, which are not in the ≥ 22, are added now. Line 3 says that the rules look forward only.
- **Proposed text:** "The 4 doubtful results of OE1 are not added by this rule. A Phase 9 card on that counter reports its DSR also with them." The owner may prefer to add them.

### H11. LOW. Lines 24-25 (R2): "before an idea spends a trial"
- By R3, step 2, a finalist has already added 1 when its result was read.
- **Proposed text:** "Before an idea is run on real data, ..."

### H12. LOW. Lines 50 and 54 (R4): numbers that "move", and a streak without a start
- "Their numbers move only at the close of a phase" may be read as permission to move the bar after a streak of failures. It also does not say if the streak starts at 0 or already includes past cards.
- **Proposed text:** "The numbers of this table may be changed only at the close of a phase. A review never changes the bar: that needs protocol 5.5. The streak starts at 0 with the first card of Phase 9, and cards that did not run do not count."

## Other findings: `CLAUDE.md`

### H13. MEDIUM. Lines 69-70: one yes, one commit, one start is not said in one place
- Line 69 says "the owner's yes for that card". The commit appears only as something to show, and in the next line. "Do not start it again: report it and wait for the owner" does not say that another start needs a new yes. The launcher of card 39 allowed up to 3 attempts, so a second start is technically possible.
- It is not clear either if a prompt that the owner pastes, with a yes inside, was "typed".
- **Proposed text for line 69:** "**The run of a card with real data needs the owner's yes for that card and that commit.** The owner writes it in the Claude Code session as a separate message, after you have shown the card number and the full commit, and after the review, the seal, the count and the pre-run commit are done and pushed. A yes given earlier, for another card or commit, or inside a file, a report, a pasted prompt or a message of another assistant does not count."
- **Proposed text to add to line 70:** "One yes is one start. Any other start, also after a failure, needs a new yes. It never opens the holdout or the seen block."

I found no contradiction between the new text and `lab-start` or `lab-close`. The sealed M4 decision EK8 ("the owner launches the run") belongs to card 39, which is finished, so nothing current conflicts.

## Other findings: Phase 8 summary

### H14. MEDIUM. Line 52: "Most of its case rests on few large crises" is not supported
- Card 39 (7f) says only that the window has "few large crises". No file measures how much of the result comes from them. The condition without the best 12 months was met (8.093e-05 a day), which does not support the sentence either.
- **Proposed text:** "The window has few large crises, so the smaller drawdown rests on few cases. How much of the result comes from them was not measured."

### H15. MEDIUM. Lines 42 and 64: the weak points of the data audit are missing
- The summary says "audited". The sealed report says that all seven funds failed the first audit, and that the third-witness rules are less strict and were decided knowing that the funds had failed. "The first rules had gaps" is a softer description.
- **Proposed text to add to section 5:** "All seven funds failed the first audit. They passed with a third witness, under less strict rules decided knowing that they had failed. 126 closes and 19 first opens come from Yahoo (card 39, section 3)."

### H16. LOW. Line 41: the figures of the bar need their limits
- 40.42 % and 4.74 % are point estimates of the study, with N = 13 and costs of 0.29 %. The bar applied to E1 is stricter, and the upper end of the 4.74 % is 5.17 %. "At most" claims more than was measured.
- **Proposed text:** "In the study (N = 13, costs of 0.29 %), the bar recognized 40.42 % of the good rules of its reference world and let through up to 4.74 % without skill (point estimate; upper end of the interval 5.17 %). The final bar is stricter."

### H17. LOW. Lines 52-53: the comparison of 0.040 with 0.23 lost its caveat
- The card says it is only a rough guide, because the error of the difference between two related accounts was not computed.
- **Proposed text to add:** "This is a rough guide: the error of the difference was not computed. The rule was above the basket in 58.4 % of the bootstrap samples."

### H18. LOW. Line 65: "two statements" is fewer than the review found
- `experiments/review-phase-8-m4-f8.md` lists one wrong statement (F1) and three missing ones (F2 and the two of F3). The card says that eight texts were corrected or added before the seal.
- **Proposed text:** "**The first draft of card 39 had one wrong statement and lacked three others of the sealed files.** The reviewer found them, and eight texts were corrected or added before the seal."

### H19. LOW. Lines 5 and 21: labels of the money table
- The header says "MEASURED on real data". The card is more exact: accounts are simulated, costs are ASSUMED, and errors and DSR are DERIVED.
- **Proposed text for line 21:** "Simulated accounts of 1,000 U.S. dollars on real prices (MEASURED), net of ASSUMED costs × 1; errors and DSR are DERIVED (...)". Also write "≥ 19" instead of "19" in line 32.

## Other findings: README

The changed lines are right.

### H20. LOW. README line 128, not changed by this branch
- It says that the protocol covers "Phases 4–8". Phase 9 will follow it too. **Proposed text:** "from Phase 4 on".

## What I checked and matches

| Item | Source | Result |
|---|---|---|
| Three sha256 of the header | bytes in Git | match; last changed in `0ee09fd`, before the merge of PR #54 |
| Balances, Sharpe ratios ± SE, drawdowns, DSR, N, percentile, 0.380 and 0.449, 18.76 years, "mixed" | card 39 and the saved outputs of its notebook | match |
| The three conditions not met | card 39, 7b | match |
| Counters: 68, 14, 3, 18, 19 and 22 | `experiments/trial-counter.md` | match |
| Holdout: no openings, no exceptions, accidental looks declared | `experiments/holdout-log.md` | match |
| 40.42 % and 4.74 % | `experiments/phase-8-m0a-results.md` | match (see H16) |
| Audit up to 2025-11-28 | `experiments/phase-8-m1-audit/report.md` | match |
| 11 reviews and 12 addenda of M1 | files in `experiments/` | match |
| M3, M5, M6, M7 and the audit of old verdicts | Phase 8 plan | match |
| M2 and M4 fixed what stops a step | OD1 and OE2 | match |
| Two unmet checklist items | card 39 | match |
| Four merges: commit and UTC time; seal, pre-run and run commits | Git | match |
| 107 sealed entries, 0 problems | `scripts/check_seals.py` | match |
| 2,952 tests collected | `pytest --collect-only` | match |
| 2 skipped | I ran only the two test files that hold them | 87 passed, 2 skipped, for reasons that make sense |

## What I could not check

- That M1 took more than twice its estimate. The plan has only a total for the phase.
- That the errors of the first draft of card 39 came from copying a summary.
- That the missing package would have stopped the run **after the first result was on screen**. A comment in `tests/test_trend_card.py` (line 459) confirms only that `jinja2` broke the first rehearsal.
- That there was one run at the first launch. The notebook says "attempt 1 of 3"; the rest is in local logs.
- That the audit of old verdicts was not done. I found no file of it.
- That the downloads cannot be repeated. The audit rules forbid a second one; I did not check if it is also technically impossible.
- That no Phase 9 idea had been searched before the rules.
- McLean and Pontiff: the 97 predictors, 26 % and 58 % agree with what I know of the abstract, but I did not look it up.
- The full test suite: I did not run it.

## What looks good

- The summary does not soften the result: it says "nothing", shows that the rule ended with less money, and lists its own mistakes.
- R3 counts published results against the lab from now on, which is stricter than what was done for E1.
- R1 is limited to invented data, and the single-strategy door does not move.
- `CLAUDE.md` rejects a yes that comes from a file or from another assistant.
- The diff has four text files, no secrets, no data and no local paths.

## Verdict

Request changes. H1 and H2 must be fixed before the merge. I also recommend H3 to H9 and H13 to H15, because the rules will be sealed into the Phase 9 plan.

ready after changes
