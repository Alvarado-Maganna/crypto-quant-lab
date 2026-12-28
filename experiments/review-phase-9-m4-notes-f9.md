# Review: Phase 9 M4, notes of the blind filter and of the rehearsals

Branch `feat/phase-9-m4-notes` (`54971d9`) against `origin/main` (`612e475`). The diff is only the two notes. The local `main` is behind (`3f5c992`), so `git diff main...HEAD` shows 22 files; I used `origin/main`.

I read the notes, the plan, the starting rules, both amendments, the M1 design and its tables, `src/team_bar.py`, `src/doors.py`, protocol sections 0, 2, 5, 6, 8.2-8.4 and 12-14, D10 of `experiments/phase-5-plan.md`, and the trial counter.

I also wrote a small throwaway program outside the repository that follows E2 to E4 with invented data only. It has my own choices where the note is open. Its figures are **mine, approximate, 1,000 to 5,000 worlds per value**. No repository file, `data/` file, notebook or card was touched or run, and I did not search the web.

**Result: 2 STOP, 9 medium, 7 low.**

## Blocking issues: STOP

### S1. The grade of coins is not the one in force
`experiments/phase-9-m5-rehearsal-note.md`, E4, "Coins"

E4 says "percentile >= 90 [...] and 30 round trips". The rules in force differ in three ways:

- **Percentile.** D10 of `experiments/phase-5-plan.md` asks for the percentile against the **maximum of N random strategies, with N = the counter** (protocol 6, point 4; directional BTC is at 69 or more). E4 does not say which percentile. The circular shifts of M1 are a different and easier test.
- **Round trips.** With several coins, PC2 counts a trip of a later coin only if it does not overlap one already counted. E4 does not say so, and it changes the answer. For five coins over 12 years with an advantage of 0.20, about 17 % are recognized if all trips are added and **0 %** with PC2 (38 raw trips on average, 13 effective).
- **"Not mixed"** (8.4.b) is missing.

There is also a problem of design. With one coin and a season that changes with probability 0.20 a month, the invented rule makes about 15 round trips in 12 years. It never reached 30 in my worlds, so every idea on one coin gets **0 % at every advantage**. That number comes from the invented rule, not from the idea.

The several-coin case also needs a limit. PC1 covers only one rule applied identically to each coin, in sleeves that are not rebalanced. A rule that picks the strongest coins has no grade.

**Proposed text for E4:**
> **Coins:** the open door does not cover them (OD1). Their own label is "indications" of D10 with 8.4.b and 8.4.c: DSR >= 0.80; percentile >= 90 against the maximum of N random strategies, N = the counter (protocol 6, point 4), each one shuffling the spells of the rule; Sharpe ratio with costs x 2 and without the best year above 0; Sharpe ratio above that of the coins always held, and not "mixed"; and 30 round trips, counted by PC2 if there are several coins. Several coins means one rule applied identically to each one, in sleeves that are not rebalanced (PC1); any other rule on several coins has no grade and waits. The page also gives the share that meets everything except the 30 round trips. If the share is 0 % only because of the round trips, the page says that the invented rule trades too little to measure it, and the idea goes after the ones that could be measured.

The last sentence adds to A6 and B2, so it belongs in the amendment of M1 below. A simpler option for the owner is that coin ideas get no rehearsal in this phase and wait, also by amendment.

### S2. A finalist can be removed with no reason, by someone who may know its result
`experiments/phase-9-m4-filter.md`, F3, step 5

"He may leave any of them waiting" has no criterion, no written reason and no question about what he already knew. The ideas of his own bench are among the finalists, and the plan (section 7) says that some of them are not blind. A remembered result could therefore choose the list. It also sits badly with D4 of the plan ("the ideas that meet the filter go on"). A2 already asks for this declaration when he settles a disagreement, but not here.

**Proposed text:**
> 5. **The owner reads the list of finalists before the commit,** still without results. He may leave some waiting only to limit how many results are read. For each one he writes the reason, taken from the sheet (Q1 to Q7), and whether he already knew its result. If he knew it, he does not leave it out: it stays in the list, marked "not blind".

## Medium

### M1. The crisis scaled by volatility needs a short amendment (changes a number)
Rehearsal note, E2

- **As economics it is fair.** Six months at -6 % is not a crisis of bonds, and it would be mild for coins. The arithmetic is right (-2.3 % and -23.3 %). It was fixed before the search, so no result chose it.
- **As a reading of the plan it is not enough.** Section 5 says "those of one world of M1 [...] They are the same for every idea", and T1 of M1 says "every market has a mean of -6 % a month". The note also says that the plan wins if they differ, so whoever programs it could rightly use -6 % for all.
- **It moves the queue.** My figures for one bond market, 19 years, open door:

| Advantage | Scaled | -6 % for all |
|---|---|---|
| 0.10 | 28 % | 20 % |
| 0.20 | 43 % | 31 % |
| 0.40 | 72 % | 55 % |

For one coin the difference was within the noise of my count.

**Proposed amendment 3:**
> In the rehearsals, the crisis is that of the world "crisis" of M1 with its monthly mean in proportion to the volatility of each row: -6 % x (volatility of the row / 18 %). Start, length, 1.5 times the volatility and correlation of 0.8 do not change. The noise keeps the tails of the row. "The same for every idea" in section 5 of the plan is read this way.

### M2. The rehearsal of a team leaves decisions open (changes a number)
Rehearsal note, E5

- "Below the lowest value it takes an advantage of 0" has two readings: an amount of 0, or the amount that gives a difference of 0. They are not the same. With an amount of 0, the invented rule loses 0.14 (one stock market) to 0.24 (one bond market) of Sharpe ratio against its basket.
- The season probability of a one-market member inside a team is not said (0.20 as alone, or 0.10 as in the teams of M1).
- For two members on one market, it is not said whether each has its own season.

**Proposed text:**
> Below the lowest value, the amount is the one that gives a mean difference of 0, found in the same way. Each member keeps the season probability it had alone and has its own seasons, independent of the others, also when two members hold the same market.

### M3. The second helper is not blind and cannot answer Q5 or Q7 (changes a rule)
Filter, F3, step 3

- It gets only the filtered ideas, so it already knows that the first answer was "filtered". A2 asks for someone "who does not see the first answer".
- Q5 needs the cost table, and Q7 needs the rules already run and the other sheets. It receives none of these.
- Ideas that **wait** because of Q4 or Q5 are never checked again, although waiting also takes them out of this phase.

**Proposed text:**
> 3. **Second helper.** Gets, in mixed order and without being told which is which, the sheets of the filtered ideas, of the waiting ones and of at least as many that go on (all of them, if there are fewer). It also gets F1, the table of section 5 of the plan and the list of rules already run. It judges them all. Where they differ, the owner decides, and says if he already knew the result.

In step 4, also count the ideas that a question left **waiting**, not only those it stopped.

### M4. Q4 is harder than the protocol, and would lose good ideas (changes a rule)
Filter, F1, Q4

- **Ten years for coins.** PF8 is for baskets and section 14. The minimum for coins is 2 years and 30 round trips (4.3.b). The development block of coins starts on 2017-08-17, about 8.3 years, so under Q4 **every coin idea waits**, although section 5 of the plan says that rules on one coin are inside the scope.
- **"Decisions more often than once a month" waits.** The plan says that of baskets, not of one coin, which the protocol can grade daily. If the owner wants coins to wait, it should be said openly, as a decision.
- **"Leave out what disappeared"** is not defined for funds. Every list of funds that exist today leaves out the closed ones, so one reader would stop almost everything and another nothing.
- It does not say whose years count.

**Proposed text:**
> Years are those of the data that the lab could use, up to 2025-11-30. Under 10 years the idea waits; for a rule on coins the minimum is that of protocol 4.3.b. "What disappeared" matters only if the rule chooses among things that can disappear (single funds, companies, coins). A fund that follows a broad market, gold or government bonds meets it, and the sheet says that closed funds were not looked at. A rule on coins that decides more often than once a month does not wait for that reason; if the rehearsal cannot represent it, its page says so.

### M5. "The main version" loses many good ideas (changes a rule)
Filter, F1, "Q1, small gaps"

Many studies of the ten places have a long-short portfolio as their main version and also describe a long-only or long-or-cash one. Taking the main one sends the idea to wait because of shorts, although a version that the lab can grade is written in the same text. The choice can be made by form, never by result.

**Proposed text:**
> If a study gives several versions, first keep those that the lab can grade today (long or in cash, no debt, once a month), if there are any. Among them, take the one that the authors call the main one; if they name none, the first one that the text describes. Never the one that earned most. The sheet lists the versions that were not taken, without results.

### M6. Q7 counts as "already run" rules that never ran (changes a rule)
Filter, F1, "Q7"

`experiments/trial-counter.md` also lists published rules that were only **read**, protocol versions, and cards "not run" (28 to 30, 34 and 36). Taken literally, Q7 stops ideas that the lab never tried.

**Proposed text:**
> The rules already run are the rows of `experiments/trial-counter.md` for notebooks and experiments whose status says that they ran. Rows of published results read, of protocol versions and of cards that did not run are not included. "With other settings" means on the same history.

### M7. Two people can differ on Q1 (changes a rule)
Filter, F1, Q1

The table stops an idea if "when it enters or when it leaves" is missing. The note below fills in "decision at the last close of the month". The same gap can be a failure for one reader and a small gap for another.

**Proposed text:**
> Small gaps are only three: the day of the month, the weights, and what is done with money without a signal. If the markets, the signal, its length, or the condition to enter or leave are missing, the idea stops. "Leaves when the signal ends" counts as a condition. A group of markets named by kind ("developed countries") is enough if the study lists them.

### M8. Results may be read, and trials paid, for ideas that can only wait (changes a later step)
Filter, F3 and F1

The plan makes an idea wait if one of four figures is missing (mean and volatility of the rule and of its basket). As the note stands, this is discovered only after reading the results: it adds 1 and raises the bar for all. The helper can say whether the figures **exist** without giving them.

**Proposed text for F3, step 1:**
> It also writes, only with yes or no: whether the study gives the advantage over its own basket or the four figures of section 5 of the plan, whether the mean is arithmetic, whether it reports turnover, and whether it takes out costs. An idea whose advantage cannot be worked out waits, and its results are not read.

### M9. Two paths for a result to reach whoever chooses (changes a rule)
Filter, F2 and F3, step 2

- The main session runs the search for words of performance itself. If it prints the lines found, it shows the result it was meant to hide. The list of words is not fixed either.
- F2 lets the ideas of the bench in, but does not repeat that section 7 of the plan has them marked "not blind".

**Proposed text:**
> The search prints only the sheet and the line number, never the text. Its words, written before the first query: return, Sharpe, alpha, outperform, profit, earned, performance, robust, successful, significant, drawdown, best, and any percentage outside Q5. The ideas of the bench are marked "not blind" when anyone who chooses knew their result.

## Low (can wait)

- **L1. Pilot figures of E8.** My count agrees within about 3 points for 19 years, gold, and ten markets. One stock market with 30 years gave me 35 / 19 at 0.10 and 56 / 34 at 0.20, against 40 / 21 and 60 / 36. It decides nothing, and I cannot say which is closer. Text: "approximate; the M5 code gives the good ones".
- **L2. Short histories (E4, Limits).** With one market and 12 years, only 46 % of the invented worlds reach the 30 months with a change, so PF8 explains much of the low share for gold. Text for E7: "the share of worlds that fail only for the 30 months with a change".
- **L3. Start of a world (E2, E3).** Say "the first month is drawn from the long run, for crises and for seasons, as in `src/team_bar.py`; the crisis moves all the markets at once".
- **L4. Turnover in Q5.** Studies often report one side only. Text: "if the study counts one side, it is doubled; if it does not say, it is doubled". The plan uses the largest possible turnover for costs when it is missing, and Q5 uses an estimate. Say that they are two different uses.
- **L5. Several reasons at once (F1).** Text: "if one question stops the idea and another makes it wait, it is filtered, and both are written".
- **L6. Number of teams (E5, E6).** Teams are numbered from 101, but it is not said how many may be rehearsed. Text: "every team rehearsed is reported, also those not chosen".
- **L7. When the code is written.** M5 comes after the results are read. It would be safer to commit and review the generator before that. Text: "the code is committed and reviewed before the first result of a finalist is read".

## Answers to the questions

1. **Contradictions or omissions.** Yes: S1 (D10, PC2, 8.4.b), S2 (D4), M1 (section 5 of the plan), M3 (A2), and M4 (scope of coins in the plan). The generator, seeds, number of worlds, how the advantage is obtained and the basket of the carry are all there, as section 5 asks. Section 6 is covered: every question says what stops an idea, or that nothing does.
2. **Can two people reach the same answer with F1?** On Q2, Q3 and Q6, yes in practice. Not yet on Q1, Q4 and Q7 (M4 to M7); Q5 only once L4 is settled.
3. **Can a result reach whoever chooses, or decide the version?** The version rule is sound: it never looks at what earned most. A result can still enter through S2 and M9.
4. **Questions harder than needed.** Q4 (M4), the version rule of Q1 (M5) and Q7 (M6). The 10 % of Q5 is not hard: a monthly rule in broad markets pays at most about 8 % a year (24 x 0.34 %), so it only bites in expensive markets.
5. **Can E2 to E6 be programmed without another decision?** For ideas outside crypto graded alone, almost: only L3 is missing. For coins and for teams, no (S1, M2). What stays open could be decided after seeing published results, because M5 comes later.
6. **Is the scaled crisis a fair reading?** It is a fair idea, but it needs an amendment (M1).
7. **Grades.** One idea or a team outside crypto: they follow PF9, OD1 and OD2 (percentile >= 95 for a team, smallest N of OD1, no later window in the open door). Carry: correct; it has no row, so it waits. Coins: no (S1).

## What looks good

- Results stay unread until the finalists are committed, and an accident adds 1.
- "Waiting is not failing", and four lists are saved with the count of each question.
- Turning a grid value into an advantage uses worlds that are not used to count, with separate seeds.
- The notes say what cannot be measured, that language models may remember results, and that the pilot rests on the word of the author.
- No secrets, no data, English everywhere. Both sha256 match the prompt, and `scripts/check_seals.py` gives 115 entries and 0 problems.

## What I could not check

- The pilot of E8 as it was run, and the five ideas the author filtered by hand (F5): neither is in the repository.
- The bench of the owner, and which of its results are already known.
- How many good ideas the filter will lose, and how many studies have only a long-short version. M5 rests on general knowledge, not on a count.
- The percentile of coins against the maximum of N random strategies: I did not program it, so my 17 % for five coins uses circular shifts.
- I did not run the test suite.

**Verdict:** request changes.

ready after changes
