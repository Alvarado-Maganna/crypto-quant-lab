# Phase 9, M4: the blind filter

Approved by the owner on 2026-12-27, before the first search. It completes section 6 of `phase-9-plan.md`, with R3 of `phase-9-starting-rules.md` and A2 of `phase-9-amendment-1.md`. It opens no data and adds 0 trials. If this
note differs from those texts or from amendment 2, they win.

## F1. The questions

Four can stop an idea. Three are only written down.

| # | Question | What stops the idea |
|---|---|---|
| Q1 | What is the exact rule? | An important part is missing or left to the eye: what is bought, the signal and its length, when it enters or when it leaves |
| Q2 | Who pays, and why? | The only reason given is that it worked before |
| Q3 | If it is public, why would it keep paying? | Nothing. The answer is written, also when it is "not known" |
| Q4 | What data does it need, how many years are there, and do they include what disappeared? | Nothing. If the data are missing, are under 10 years or leave out what disappeared, the idea **waits** |
| Q5 | What does it cost with little money? | Trading alone costs more than **10 % a year** |
| Q6 | How much money can it take? | Nothing. Being small is not a defect |
| Q7 | Is it different? | The lab already ran it on the same history, or it is that rule with other settings |

- **Q1, small gaps.** They are filled with these values and nothing else, and the sheet says so: decision at the last close of the month and trade at the next open; equal weights; cash when there is no signal. If a study gives several versions, the one that its authors
  call the main one is taken; if they name none, the first one that the text describes. Never the one that earned most.
- **Q2.** A risk that others do not want, a habit of people, or a rule that forces someone to trade are all valid. It has to be a reason, not a proof.
- **Q5.** Yearly turnover, both sides added, times the cost per side of the table in section 5 of the plan. The turnover is the one that the study reports; if it does not, the helper estimates it from the rule and writes the arithmetic. If no row fits, Q5
  does not stop it: the idea waits. The 10 % is a judgement of the author, not a measurement: it is about what a market with a volatility of 20 % and a Sharpe ratio of 0.5 earns above cash in a year.
- **Q7.** The rules already run are those of `experiments/trial-counter.md`. The same signal on other markets is not the same rule: it goes on, marked "relative of". If two ideas of this search are the same rule on the same markets, the one with more years of data stays and
  the other is listed as its duplicate.
- **Waiting is not failing.** Shorts, debt, decisions more often than once a month, no grade in the protocol, no row in the table, or a text that could not be read: the idea waits, with what it needs.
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

Studies with a rule that decides once a month, long or in cash, are looked for first, because they can be graded today; the rest are not left out. The ideas of the bench of the owner, which is outside the repository, enter as a list written before the first query, and go through the same questions.
The queries are written as they were made. No results are asked for in a query (no "best", "return" or "performance").

## F3. Who does what

1. **First helper.** Searches, reads, and writes one sheet per rule: source, rule, answers to Q1 to Q7, and when it should earn. No figure or phrase about how much it earned, not even "robust" or "successful". It also lists the studies that it left out for having no exact rule. It does not choose.
2. **The main session** sees only the sheets. Before using them it runs a search for words of performance, and the helper cleans what appears. It applies F1: goes on, waits or is filtered.
3. **Second helper.** Gets the sheets of the filtered ideas and F1, without the first answer or the question that stopped them, and judges them again. Where they differ, the owner decides, and says if he already knew the result.
4. **If one question stopped more than half of the ideas,** the owner and the author review it before going on (A2).
5. **The owner reads the list of finalists before the commit,** still without results. Each one read adds 1 to the counter and makes the bar a little higher for all, so he may leave any of them waiting.
6. **Commit of the finalists,** with the settings of section 5 of the plan for each one: row of each market, number of markets, years, and start of the later window. **It stops there.** No result is read before that commit and a yes of the owner.

A sheet that shows a result by accident adds 1 (R3, step 3) and the idea is marked "not blind".

## F4. What is saved

One file with the queries, the sheets, and four lists: finalists, waiting, filtered (question, reason, what would bring it back) and left out by the helper. With them, how many ideas each question stopped.

## F5. The two numbers of this filter

How many bad ideas it stops and how many good ones it loses **cannot be measured before the search**. The second helper and the review of any question that stops more than half are the brake. As a check, the author applied it by hand to five ideas already known: two with parts left to the eye and one without an
exact rule are stopped by Q1, card 39 by Q7, and an intraday rule with shorts waits.

## Limits

The author, the helpers and the reviewer are language models: they may remember published results that no one shows them. "Blind" means that no result was shown in this search, not that no one knew any. A search on the web finds what is popular, and what is popular has usually been published
because it worked.
