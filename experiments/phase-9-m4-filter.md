# Phase 9, M4: the blind filter

Approved by the owner on 2026-12-27, before the first search, and completed the same day after its review (`review-phase-9-m4-notes-f9.md`). It completes section 6 of `phase-9-plan.md`, with R3 of `phase-9-starting-rules.md` and A2 of `phase-9-amendment-1.md`. It opens no data and adds 0 trials. If this
note differs from those texts or from amendments 2 and 3, they win.

## F1. The questions

Four can stop an idea. Three are only written down.

| # | Question | What stops the idea |
|---|---|---|
| Q1 | What is the exact rule? | The markets, the signal, its length, or the condition to enter or to leave are missing or left to the eye |
| Q2 | Who pays, and why? | The only reason given is that it worked before |
| Q3 | If it is public, why would it keep paying? | Nothing. The answer is written, also when it is "not known" |
| Q4 | What data does it need, how many years are there, and do they include what disappeared? | Nothing. If the data are missing, are under 10 years or leave out what disappeared, the idea **waits** |
| Q5 | What does it cost with little money? | Trading alone costs more than **10 % a year** |
| Q6 | How much money can it take? | Nothing. Being small is not a defect |
| Q7 | Is it different? | The lab already ran it on the same history, or it is that rule with other settings |

- **Q1, small gaps.** They are only three, they are filled with these values, and the sheet says so. The day of the month: decision at the last close and trade at the next open. The weights: equal. The money without a signal: cash.
  "Leaves when the signal ends" counts as a condition. A group of markets named by kind ("developed countries") is enough if the study lists them.
- **Q1, several versions.** First, those that the lab can grade today are kept (long or in cash, no debt, once a month), if there are any. Among them, the one that the authors call the main one; if they name none, the first one that the text describes. Never the one that
  earned most. The sheet lists the versions that were not taken, without results.
- **Q2.** A risk that others do not want, a habit of people, or a rule that forces someone to trade are all valid. It has to be a reason, not a proof.
- **Q4.** The years are those of the data that the lab could use, up to 2025-11-30. "What disappeared" matters only if the rule chooses among things that can disappear (single funds, companies, coins). A fund that follows a broad market, gold or government bonds
  meets it, and the sheet says that closed funds were not looked at.
- **Q5.** Yearly turnover, both sides added, times the cost per side of the table in section 5 of the plan. The turnover is the one that the study reports, doubled if it counts one side or does not say; if it reports none, the helper estimates it from the rule and writes the arithmetic. This is only for Q5: the costs of section 5 of the plan keep their own way. If no row fits, Q5
  does not stop it: the idea waits. The 10 % is a judgement of the author, not a measurement: it is about what a market with a volatility of 20 % and a Sharpe ratio of 0.5 earns above cash in a year.
- **Q7.** The rules already run are the rows of `experiments/trial-counter.md` for notebooks and experiments whose status says that they ran. Published results that were only read, protocol versions and cards that did not run are not included. "With other settings" means on the same history. The same signal on other markets is not the same rule: it goes on, marked "relative of". If two ideas of this search are the same rule on the same markets, the one with more years of data stays and
  the other is listed as its duplicate.
- **Waiting is not failing.** Shorts, debt, decisions more often than once a month, no grade in the protocol, no row in the table, or a text that could not be read: the idea waits, with what it needs. Ideas on coins wait in this phase (amendment 3, C2): they get their sheet and are kept.
- **Two reasons at once.** If one question stops the idea and another makes it wait, it is filtered, and both are written.
- **When should it earn?** Calm, trend, fall, or after a fall, by its reason and not by its results. It decides nothing. It is for a possible team whose members earn at different times.

## F2. The one search

Up to **three queries in each of these ten places, and up to six studies read in each one**, in the order in which they appear:

1. trend of each market, by itself;
2. the strongest markets or sectors against the others;
3. buying after a fall;
4. low risk and defensive markets;
5. interest, dividends and carry;
6. cheap against expensive markets;
7. calendar, and trades that someone is forced to make;
8. selling insurance: volatility and credit;
9. coins;
10. anything else, small or odd.

Studies with a rule that decides once a month, long or in cash, are looked for first, because they can be graded today; the rest are not left out. The ideas of the bench of the owner, which is outside the repository, enter as a list written before the first query, and go through the same questions. They are marked "not blind" when anyone who chooses knew their result.
The queries are written as they were made. No results are asked for in a query (no "best", "return" or "performance").

## F3. Who does what

1. **First helper.** Searches, reads, and writes one sheet per rule: source, rule, answers to Q1 to Q7, and when it should earn. No figure or phrase about how much it earned, not even "robust" or "successful". It also writes, only with yes or no: whether the study gives the advantage over its own basket or the four figures of section 5 of the plan, whether the mean is arithmetic, whether it reports turnover, and whether it takes out costs. An
   idea whose advantage cannot be worked out waits, and its results are not read. It also lists the studies that it left out for having no exact rule. It does not choose.
2. **The main session** sees only the sheets. Before opening them it runs a search for words of performance that prints only the sheet and the number of the line, never the text: return, Sharpe, alpha, outperform, profit, earned, performance, robust, successful, significant, drawdown, best, and any
   percentage outside Q5. The helper cleans those lines; what is part of the rule ("return of the last 12 months" as a signal) stays, and the helper says so. Then the session applies F1: goes on, waits or is filtered.
3. **Second helper.** Gets, in mixed order and without being told which is which, the sheets of the filtered ideas, of the waiting ones and of at least as many that go on (all of them, if there are fewer). It also gets F1, the table of section 5 of the plan and the list of rules already run. It judges them all. Where they differ, the owner decides, and says if he already knew the result.
4. **If one question stopped more than half of the ideas, or left more than half waiting,** the owner and the author review it before going on (A2).
5. **The owner reads the list of finalists before the commit,** still without results. Each one read adds 1 to the counter and makes the bar a little higher for all, so he may leave some waiting, only to limit how many results are read. For each one he writes the reason, taken from the sheet (Q1 to Q7), and whether he already knew its result. If he knew it, he does not leave it out: it stays in the list, marked "not blind".
6. **Commit of the finalists,** with the settings of section 5 of the plan for each one: row of each market, number of markets, years, and start of the later window. **It stops there.** No result is read before that commit and a yes of the owner.

A sheet that shows a result by accident adds 1 (R3, step 3) and the idea is marked "not blind".

## F4. What is saved

One file with the queries, the sheets, and four lists: finalists, waiting, filtered (question, reason, what would bring it back) and left out by the helper. With them, how many ideas each question stopped and how many it left waiting.

## F5. The two numbers of this filter

How many bad ideas it stops and how many good ones it loses **cannot be measured before the search**. The second helper and the review of any question that stops more than half are the brake. As a check, the author applied it by hand to five ideas already known: two with parts left to the eye and one without an
exact rule are stopped by Q1, card 39 by Q7, and an intraday rule with shorts waits.

## Limits

The author, the helpers and the reviewer are language models: they may remember published results that no one shows them. "Blind" means that no result was shown in this search, not that no one knew any. A search on the web finds what is popular, and what is popular has usually been published
because it worked.
