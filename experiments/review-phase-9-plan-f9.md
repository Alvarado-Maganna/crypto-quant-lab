# Review: branch `feat/phase-9-plan` at `d6fa874` against `main` (`1a7fb5b`)

Limits kept: text only. I did not open `data/`, did not run any notebook or card, and changed no file. I ran read-only Git commands, `scripts/check_seals.py` and one small arithmetic check of the correlation table. Paths are relative to the repository.

## Short answer

- **0 STOP, 0 high, 6 medium, 12 low.**
- N1 to N6 are solved as proposed. N1, N3 and N5 leave a remainder (P4, P7, P2).
- The +1 of the new protocol version and "a team of 4 adds 5" are right. What is weak is N = 28 as the main case, and a counter that leaves out results already read (P5, P6).
- The six medium findings each need a sentence or two. They matter now because the plan is about to be sealed.

## Blocking before the seal (medium)

### P1. MEDIUM. `experiments/phase-9-plan.md`, lines 30, 88-92: the list of finalists is not fixed before their results are read
- **Problem:** R3 (`experiments/phase-9-starting-rules.md`, lines 54-60) separates the blind filter from the reading of results. No text says that the finalists are committed to Git between the two. Finalists could be added or replaced after some results are read, and nobody could check the order. Phase 8 already had to declare this weakness (`experiments/phase-8-sealed-list.md`, lines 111-112 and 129-130).
- **Why it is not a STOP:** every result read still adds 1, chosen or not, and nothing runs on real data in this phase.
- **Proposed text (section 6):** "The list of finalists, with the answers to the questions, is committed before the first result of any finalist is read. After that commit no idea of that search is added or replaced. A finalist that is dropped later stays in the list with its reason."

### P2. MEDIUM. `experiments/phase-9-plan.md`, lines 58-71: nobody fixes when, or by what test, an idea gets its row, years and number of markets
- **Problem:** "An idea takes the rows of its markets" leaves cases open. A large single stock could go in "Broad stocks" (18 %, 0.34 %) or in "Small or hard-to-trade" (25 %, 0.68 %). The table does not say whether a row describes a fund or a single stock. "Years: those of the idea" can mean the years of the study or the years of data that the lab can get. R2 (line 27) means the second. If this is decided after reading the result, the easier choice can be taken.
- **Proposed text:** "The row of each market, the number of markets, the years (those of the data that the lab could use, up to 2025-11-30) and the start of the later window are written next to each finalist in the commit of the list, before its results are read. The rows describe funds, or baskets of a kind. A rule that picks single stocks has no row and waits for an amendment. If two rows fit, the one with the higher cost is used."

### P3. MEDIUM. `experiments/phase-9-plan.md`, lines 69-75 and 85-86: "recognize" cannot be computed for several kinds of idea, and one sentence is not exact
- **Later window:** "indications" for a basket needs the rule to beat its basket also in a later window of at least 10 years, which starts after the data of its main studies (`docs/evaluation-protocol.md`, PF0, lines 937-939; PF9, lines 1010-1011). The plan never mentions it, and does not assign it to the note of line 74. With development ending on 2025-11-30, a rule whose main study has data past November 2015 cannot have such a window. It could not get the label however good it is.
- **Kinds without a grade:** lines 85-86 name only shorts and leverage. The protocol also has no grade for a basket that holds a coin (PF6, line 981), or for a basket that does not trade monthly (PF4, lines 962-968).
- **Not exact:** "The protocol has no basket and no grade for them today" is too broad. The protocol does cover long/short BTC on the perpetual at 1x and the delta-neutral carry (5.2.e (a) and (b), lines 497-507; 2.2.a).
- **Proposed text:** "**Ideas that the protocol cannot grade.** Baskets with shorts, any leverage, baskets that hold a coin and baskets that do not trade once a month have no grade today. If M3 does not add one, they stay in the list marked 'needs a protocol version', without a rehearsal. The rehearsal of a basket includes the later window of PF0. An idea that cannot have one of 10 years is marked 'waits for more years'."

### P4. MEDIUM. `experiments/phase-9-plan.md`, lines 81-83; `experiments/phase-9-starting-rules.md`, lines 37-38: a study with very low costs of its own is accepted as it is
- **Problem:** a study without costs pays 0.34 % or 0.68 % per side. A study that already takes out, for example, 0.01 % counts as "after costs" and pays nothing more. The same rule would look better only because of the study it came from.
- **Proposed text:** "If the study takes out costs lower than those of the table, or does not say which ones, the difference is taken out too (the whole cost of the table if it does not say). If the figures needed for this are missing, the idea waits."

### P5. MEDIUM. `experiments/phase-9-plan.md`, lines 45-46: N = 28 is a floor that a real team will almost surely exceed, and the larger values are not named
- **Problem:** the arithmetic is right: 23 + 1 + 4 = 28. But the members are chosen "by published evidence" (R1, lock 1), and each published result read adds 1 (R3, step 2). Four new finalists on that counter would give at least 23 + 4 + 5 = 32. With N = 28 the study would show a team as easier to recognize than it will be. "Also larger values" does not say which ones, or which N decides.
- **Proposed text:** "The study uses N = 28, 32, 40 and 60. The limit on false passes must hold at every one of them. The share of good teams recognized is reported for each, and N = 28 is never quoted alone: four new finalists whose results are read already take it to 32."

### P6. MEDIUM. `experiments/phase-9-plan.md`, lines 36-37, 45 and 100-101: results already read and not counted are left until M5
- **Problem:** the plan admits that the bench has ideas "whose results were already read", and that some may not be counted. R3, step 3, says that a result seen adds 1 and that in doubt it adds. Waiting until "before M5" means that "≥ 23" (M3) and "N = 28" (M1) are written knowing that they may be short.
- **Why it is not a STOP:** the counters are floors, no card is graded in between, and R2 uses the counter of its moment.
- **Proposed text:** "Before the design of M1 is committed, the results of the bench that were already read and not counted are listed by rule and added by R3 with a dated note in `experiments/trial-counter.md`. The figures ≥ 23 and N = 28 of this plan do not include them and go up by that number."

## Non-blocking (low)

- **P7. `README.md`, line 128.** The correction of N3 broke the sentence: "(windows, costs, metrics, ...)" now seems to describe the new version. **Proposed text:** "what every experiment of Phases 4–8 must report (windows, costs, metrics, validation, trials and DSR, benchmarks, verdicts, holdout policy) and a one-page checklist. Phase 9 needs a version that extends it."
- **P8. `experiments/phase-9-plan.md`, line 56, and R2, lines 32-35.** Nothing says what happens if no value up to 0.60 reaches 50 %. **Proposed text:** "If no value of the grid is recognized at least 50 % of the time, the idea waits. The grid is not extended."
- **P9. Line 72.** "Those of the world of M1" is ambiguous, because M1 will have several worlds. **Proposed text:** "Crises: those of one world of M1, named in the design of M1 before it runs."
- **P10. Lines 77-79.** Many studies give only the compounded return. It is lower than the mean, and more so for the more volatile account, usually the basket. Using it as the mean can inflate the advantage. **Proposed text:** "Mean return is the arithmetic one. If the study gives only the compounded return, that figure is missing."
- **P11. Lines 48-50.** Stricter demands are compared, but the plan does not ask for a written way to choose among them, as P9 of `experiments/phase-8-m0a-decisions.md` did. **Proposed text:** "The design of M1 says how one is chosen and what happens if none qualifies: no door for a team."
- **P12. Line 28.** M2 has no section saying what it must answer. The owner decides after seeing the results, without written criteria. **Proposed text:** "The design of M2 says, before it runs, which results would keep the prohibition."
- **P13. Line 46.** The author has already seen an earlier rehearsal of the team. **Proposed text to add:** "Its figures are published in the design of M1, which uses other seeds and its own code." Phase 8 did the same with its pilot.
- **P14. Line 3 against lines 98-101.** "Before any Phase 9 idea was searched" sits badly with a search extract seen the same day and a bench of ideas already read. **Proposed text:** "before the search of M4. Section 7 lists what had already been seen."
- **P15. Line 54.** "Without looking at any price or return" cannot be checked. The author knew the results of card 39 and the table of Phase 8, and 0.34 % comes from PF5. **Proposed text:** "by judgement, not fitted to any price or return. The author knew the results of Phase 8. The 0.34 % is that of PF5; 0.68 % is twice that."
- **P16. Line 67.** "That of protocol 2.1" gives two costs, spot and perpetual (2.1.b and 2.1.c). **Proposed text:** "that of protocol 2.1 for the instrument of the idea; spot if it does not say."
- **P17. Lines 30, 103-107.** Two small gaps in M4 and M6. The M4 row omits the long-short exception of R3, step 4. Section 8 does not ask for a record of the ideas that failed or wait, which lab rule 6 needs. **Proposed text:** in the table, "+1 for each published rule whose result is read (R3, steps 2 to 4)"; in section 8, "The summary also lists every finalist that waits or was dropped, with the reason."
- **P18. Section 7 or 6.** A published study may show results after 2025-11-30. The plan does not say what to do. **Proposed text:** "Published figures that include months after 2025-11-30 are declared in `experiments/holdout-log.md`. They are not an opening."

## Answers to the eight questions

**1. Contradictions.**
- No direct contradiction with `CLAUDE.md` or the lab rules.
- With the protocol: the sentence of lines 85-86 is not exact, and PF0 is not taken into account (P3).
- With the starting rules: small mismatches at line 30 (P17) and lines 100-101 (P6). Line 5 says that the starting rules win.
- Leverage agrees with the protocol: its scope excludes leverage until a later version (section 0), and the plan only studies it.
- Section 10 (holdout): nothing in the plan opens it.

**2. N1 to N6.**

| # | State | Where | Remainder |
|---|---|---|---|
| N1 | solved as proposed | `experiments/phase-9-starting-rules.md`, lines 37-38 and 42-43 | the study's own low costs: P4 |
| N2 | solved | same file, line 19 | none |
| N3 | solved in content | `README.md`, line 128 | broken sentence: P7 |
| N4 | solved | `CLAUDE.md`, line 71 | none |
| N5 | solved as proposed | `experiments/phase-9-starting-rules.md`, lines 40-41 | who assigns the row, and when: P2 |
| N6 | solved | `experiments/phase-8-summary.md`, line 64 | none; 0.456 and 0.427 match card 39, line 257 |

**3. Counts.**
- Current values are 68, 14, 3 and 22 (`experiments/trial-counter.md`, line 63). With +1 each they are 69, 15, 4 and 23, as the plan says.
- Adding to all four is right: a change of scope applies to every experiment (5.5, line 588), as versions 1.3 and 2.0 did.
- A team of 4 with contributions shown adds 5: right by R1, lock 4.
- The highest counter for a team with a coin is right (5.2.e, lines 501-502). Such a basket also needs a protocol version (P3).
- Invented data adds 0: right (5.1).
- Weak points: P5 and P6.

**4. Order.** Sound: team and leverage, then the protocol, then the two notes, then the search, then the rehearsals. The grid and the table are fixed before the search. Three things can still be decided late: the finalists (P1), the rows and years of each idea (P2) and the count of the bench (P6).

**5. Room to choose after a result.**
- Grid: fixed; the case above 0.60 is missing (P8).
- Table: the values are fixed, the row of an idea is not (P2).
- Advantage: one way, and the idea waits if a figure is missing; see P10.
- Costs: P4.
- M1 and M2: P11 and P12.

**6. Figures.**

| Figure | Source | Result |
|---|---|---|
| 68, 14, 3, 22 and their +1 | `experiments/trial-counter.md` | match |
| 0.34 % per side | PF5 | match |
| 5 %, 50 %, 60 % | starting rules, R1 and R2 | match |
| Table and grid | plan, line 54 | labelled ASSUMED; see P15 |
| 16 to 28 hours | sum of the parts | adds up; labelled ESTIMATED |
| N = 23 of an earlier rehearsal | outside the repository, and the plan says so | not checkable; see P13 |

**7. Table of invented markets.**
- The correlations can be used together: the matrix is valid (no negative eigenvalue) with 1, 8 and 50 markets of each kind.
- The generator, seeds, number of worlds and the origin of the advantage are assigned to a note before M4 (lines 74-75).
- Still undefined and unassigned: the later window (P3), which crises (P9), the row for single stocks and the meaning of "years" (P2), and spot or perpetual for coins (P16).

**8. Claims not measured.** Three sentences go too far: line 3 (P14), line 54 (P15) and lines 85-86 (P3). I found no claim of profit or of an edge.

## What looks good

- No real data, no download and no rule computed (D1). The candidate list does not authorize a run (lines 106-107).
- An empty list is a valid result, and there is no quota.
- A less strict bar is ruled out beforehand (line 49).
- Missing data makes an idea wait. Costs come out of the rule and not out of the basket, which is the cautious side.
- Ideas that are not blind are declared as such.
- The diff touches only five text files. I found no code, data, secrets or local paths with a user name.
- `scripts/check_seals.py`: 107 entries, 0 problems.

## What I could not check

- When D2 to D4 were decided, the bench of the owner, how many of its results are not counted, and the earlier rehearsal: all are outside the repository.
- The Hurst, Ooi and Pedersen extract, and the figures of McLean and Pontiff: I did not look them up. The text says that the second were not verified.
- Whether the assumed values resemble real markets, and whether the grid up to 0.60 is wide enough. The second needs a simulation.
- The test suite: I did not run it.

## Verdict

Request changes. No STOP and no high finding, but P1 to P6 should be settled before the plan and the starting rules are sealed.

ready after changes
