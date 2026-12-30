# Phase 9, idea 2-7: how its signal is worked out and counted

Dated 2026-12-30; corrected the same day after its first review (`review-phase-9-2-7-count-f9.md`). It closes what `phase-9-sealed-list.md` leaves open for the signal of 2-7. Written before any price of its 16 funds was opened for this idea and before the signal was worked out. (SPY was already used in experiment 39, from 2006.) **Nothing of this note changes once it is reviewed, approved and committed.** It is not a yes for a download, a count or a run.

The rule is the one of the sealed list. No result and no number of changes was looked at, and the study was not opened.

## W1. Source and download

- **Funds:** EWA, EWC, EWD, EWG, EWH, EWI, EWJ, EWK, EWL, EWN, EWO, EWP, EWQ, EWS, EWU and SPY.
- **Main source, Tiingo;** witness, **Yahoo.** They are those of the audit of Phase 8 (`phase-8-m1-audit-rules.md`, A1), chosen there by completeness and adjustment and never by a return. The requests are the same code (`src/data/funds.py`), from 1996-03-01 and not from 2006-01-01.
- **Every request states both dates,** the last one 2025-11-30. A row, a dividend or a split after that day stops the program and nothing is saved. Yahoo adds the current price of the fund to every answer: see amendment 7, G2.
- **An incomplete answer is not saved** (B1 of `phase-8-m1-audit-rules-addendum-1.md`): a table with a valid close in fewer than 95 % of the sessions since 1996-03-12, or a source without any dividend of a fund, is a technical failure. In Phase 8 the four prices of the day were asked for; here only the close, because the count uses nothing else.
- There is one download. It may be repeated only if it fails before saving. `data/` keeps the rows, never in Git, with the sha256 of each file.

## W2. Value of a fund at the end of a month

- **Close with dividends and splits,** worked out by us with the formula of A3 of Phase 8, in each source with its own dividends. The closes and the dividends of Yahoo already come in the units of today, so its splits are not applied again.
- **End of the month:** the last valid close of the month, if it is of its last session or of one of the three before. If not, the step stops.
- **From March 1996 to October 2025.** The 15 country funds began on 1996-03-12, so March 1996 is their first month end.

## W3. Signal and count

- **Return of 54 months** at the end of month d = value of d divided by that of d - 54, minus 1. The first one is that of September 2000.
- **The five lowest of the 16 are bought** for month d + 1 and held for 36 months, d + 1 to d + 36. A tie goes to the first symbol in alphabetical order.
- **A market is held** in a month if some of its 36 live parts has it.
- **Count of PF8:** months, from September 2003 to November 2025 (267), in which some market enters or leaves against the month before. In September 2003 the month before counts as cash, as PF8 says for the first graded month. A market that only changes its weight does not count.
- What the parts do between October 2000 and August 2003 is warm-up and is not counted.

## W4. The light check of the data, before the count

The whole audit of Phase 8 took about half a day for seven funds. Here it would come before knowing whether the idea can be graded. So, for the count only (amendment 7, G1):

1. The count is done **twice**, once with each source.
2. A monthly return that differs by more than 0.5 percentage points between the two sources is counted. If they are more than 5 % of the months of the 16 funds, the sources differ too much. Both numbers were fixed without opening a price; they are a judgement, not a measurement.

**The rows are read from top to bottom, and the first that is met decides.**

| What comes out | What is done |
|---|---|
| The count stops, because the saved data are not as W2 says | It decides nothing: the whole audit comes first |
| The sources differ too much | It decides nothing: the whole audit comes first |
| One count is under 30 and the other is not | It decides nothing: the whole audit comes first |
| Both under 30 | **"Not evaluable".** 2-7 does not run |
| Both 30 or more | It goes on: whole audit, study, card, seal, and the count again with the audited prices |

**What this check cannot see:** an error that both sources share, one that is small in each month, and a large one in a few months of one source, such as a split that is missing. Against the last two there is only the count with the other source. If both counts were 28 or 29, such an error could change the outcome, and it would still be "not evaluable": that is decided now.

## W5. What is shown

The two counts, the outcome, the first and the last month of the window, how many monthly returns differ and in how many funds, and the rows and dates of the files. **Not** a return, a rank, the markets of any month, or the months in which the signal changes.

An error of the code is corrected with review, and both numbers are shown. Nothing else of the rule or of this note changes after the count.
