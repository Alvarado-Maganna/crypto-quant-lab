# Phase 9 plan, amendment 6

Dated 2026-12-29, after the sealed list; corrected the same day after its first review. Decided by the owner. It opens no data and adds no trial.

## F1. The count of PF8 may come before the card

B1 of amendment 2 fixed this order for each idea: audit of the data, in which no rule is computed; card; review; seal; count; commit before the run; yes of the owner; run. **For the ideas of `phase-9-sealed-list.md`, the count of months with a change may be done before the card,** if:

1. every point of the signal is already fixed in the sealed list and, where it leaves something open, in a note that was reviewed and committed before;
2. the code of the signal and of the count, with its tests, was reviewed and committed before;
3. **the audit of the data of the signal is finished.** The audit of the prices of the market that is bought may come later, and the first month of the window may change only for what that audit finds, as the sealed list says. If it changes, the count is done again and both numbers are shown;
4. the owner says yes to that count;
5. it opens **no price or return of the markets that the idea buys, unless the signal needs them.** 6-12 does not need those of SPY, but its signal uses the monthly average price of the index that SPY follows, which is almost the same thing. 2-7 does need them, because it ranks the markets by their own returns: its count shows only the number of months with a change, and no return, no rank and no account;
6. it saves and shows only: the number of months with a change, whether it reaches 30, the first and the last month **of the window**, and the checks of the data. Not the months in which it changes, nor the position of any month;
7. it is the turn of that idea: the count of 2-7 waits until the outcome of 6-12 is written.

After it nothing of the rule, the note or the markets changes.

- **With fewer than 30,** the idea is not run, its label is "not evaluable", its study is not read, and the next one starts. There is no card: the outcome is written in the folder of the count, in a dated text. **The count is not repeated with another version of the files.**
- **With 30 or more,** the card is written and the count is done again after its seal, where B1 puts it, with the same files (same sha256). If the two differ, everything stops until it is known why.
- An error of the code is corrected with review, and both numbers are shown.

**Why.** The card, its review and its seal take most of the time of an idea, and 6-12 is expected to be at the edge: about 31 months and 30 are needed.

**What it could cost.** Whoever writes the card already knows the number of changes. It says nothing about gains, and the rule is sealed, so there is nothing left to choose with it.
**Its two numbers:** none. It decides nothing that PF8 did not decide: the same count, earlier.

## F2. What does not change

The rest of B1, one card at a time, PF8, the percentiles of amendment 5, the counters, and the yes that each download, count and run needs. A count is not a trial (it shows no result).

## F3. One exception to "no later price is downloaded", only for the signal of 6-12

PF1 and the sealed list say that no price after 2025-11-30 is downloaded. The file of Shiller comes whole, without a choice of dates, and is expected to bring monthly averages of the index after that day. **The owner accepts that it is downloaded, only for the signal of 6-12, if a program removes everything after October 2025 in memory, before anything is checked, shown or saved** (note of the signal, S5). The same is done with the rates.

- Nobody opens the whole file, and no copy of it stays. If the site gives it only to a browser, the owner saves it without opening it, the program reads it, and he deletes it.
- It is not an opening of the holdout: no rule is computed or graded with those months, and nobody sees them. PF1 stays for everything else, prices of SPY included.

**What it could cost.** For a moment the computer of the owner has prices that the lab must not see. What protects them is the program, reviewed before the download, and not that they do not exist.
