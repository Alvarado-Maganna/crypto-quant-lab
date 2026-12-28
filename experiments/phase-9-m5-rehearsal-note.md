# Phase 9, M5: how the rehearsals are done

Written on 2026-12-27, before the search of M4, and completed the same day after its review (`review-phase-9-m4-notes-f9.md`). It completes section 5 of `phase-9-plan.md`, with R2, A6 of amendment 1, B1 to B3 of amendment 2, and amendment 3. Synthetic data only: 0 trials, no verdict on any strategy. If this note differs from those texts, they win. The code does what this note says. It is written with
its tests, reviewed and committed **before the first result of a finalist is read**.

## E1. Question

With the years and markets that an idea has, how often would the bar recognize it, for each advantage over its basket of the grid (0.05 to 0.60)?

## E2. Invented markets

Monthly returns in excess of cash, one series per market, with the rows of the table in section 5 of the plan. The number of months is that of the data of the idea. The first month is drawn from the long run, for crises and for seasons, as in `src/team_bar.py`. A crisis moves all the markets at once.

- **Calm months:** Student t noise with the degrees of freedom of the row, scaled to its volatility. Chi-squared draws are nested (the first 3 to 6 squares of the same normal draws), so extreme months are extreme for all. Correlations of the table.
- **Crises:** those of the world "crisis" of M1 (`phase-9-m1-design.md`, T1): start with probability 1/72 a calm month, last 6 months, 1.5 times the volatility, correlation of 0.8 between all the markets. The noise keeps the tails of the row.
  The mean of -6 % a month belonged to markets with 18 % of volatility. It is kept **in proportion to the volatility of each row** (amendment 3, C1): -6 % for broad stocks, -2.3 % for government bonds. Calm months earn what keeps the mean Sharpe ratio at 0.3.
  Why: -6 % a month for six months is not a crisis of bonds, it is another market. It is the same crisis for every idea, measured in volatilities.
- Returns below -99 % are set to -99 %.

## E3. The invented rule and its advantage

- Each market alternates good and bad seasons, independent of the others, and the rule knows which one it is: it holds the market at its base weight in the good ones and stays in cash in the bad ones. The season changes with probability **0.20 a month if the idea has one market, and
  0.10 if it has several**, as in M1.
- A good season adds, and a bad one takes away, the same amount of yearly Sharpe ratio. That amount is found by bisection, for each value of the grid, so that the **mean difference between the excess Sharpe ratio of the rule, after costs, and that of its basket** is that value, within 0.005. It is found with worlds
  that are not used for the count.
- Costs: those of the row, on every change of weight, first purchase included. Drift inside the month and monthly rebalancing are ignored, as in M1.
- **Base weights:** equal, unless the rule fixes others.

The basket is the same markets always held at those weights. **Coins** have no rehearsal in this phase (amendment 3, C2).
**For the carry,** its basket is the same carry always open. The table has no row for it, so a carry idea has no rehearsal and waits until a dated amendment adds one.

## E4. The grades

Two for each idea, on the same worlds, with N = the counter after all the finalists were read, plus what its card adds:

1. **Open door** (OD2 of the protocol), with the smallest N of OD1 if the counter were below it. **It orders the queue.**
2. **Today's grade:** "indications" of PF9, with percentile >= 95 if it is a team and the later window of the idea. If it cannot have one of 10 years, the page says "not possible".

They are measured on monthly returns, as in T3 of M1.

## E5. A team

It is rehearsed after the owner names it (B1, step 3), with the markets and years of its members together, over the years that all of them have.
Each member takes the largest value of the grid that is not above its own published advantage already reduced by 60 %, with the amount found for it alone with the months of the team. Below the lowest value, the amount is the one that gives a mean difference of 0, found in the same way. Each member keeps the season probability it had alone and has its own seasons, independent of the others, also when two members hold the same market: then both amounts are added to it. The share of teams recognized gives its place. The whole grid is reported too, with the same value for all the members. Every team rehearsed is reported, also those not chosen.

## E6. Size and seeds

20,000 worlds for each value of the grid, the same worlds for all the values; another 10,000 to find the amounts. Root seed **20261229**: `SeedSequence([root, number of the idea in the list of finalists, 1 to find or 2 to count, block])`, in blocks of 1,000. Teams are numbered from 101 in the order in which they
are named. Smoke runs use root seed 1 and are not reported. One run for each idea.

**Order:** by the share recognized, rounded to whole percent; a tie goes to more years of data and then to the order of the list (A6).

## E7. What is reported, for each idea

The whole grid with both grades; the published advantage, the one reduced by 60 % and the value used; whether it reaches 50 %; the share of worlds that fail only for the 30 months with a change; and in plain words, what "nothing" would mean for it.

## E8. What the author had already seen

A pilot outside the repository with root seed 1, 1,000 worlds to count and 4,000 to find the amounts, N = 30, before this text. It changed nothing of the method. Share recognized by the open door / by today's grade, in %:

| Case | Advantage 0.10 | 0.20 | 0.40 |
|---|---|---|---|
| One stock market, 19 years (10,000 worlds) | 25 / 12 | 41 / 22 | 70 / 48 |
| One stock market, 30 years (10,000 worlds) | 35 / 19 | 57 / 35 | 87 / 68 |
| Stocks, bonds, gold and a currency, 19 years | 30 / 19 | 47 / 31 | 73 / 56 |
| Ten stock markets, 30 years | 45 / 29 | 69 / 46 | 88 / 73 |
| Gold, 12 years | 8 / 4 | 12 / 6 | 25 / 14 |

The two rows of one stock market were repeated after the review, with other seeds: with 1,000 worlds the second one had come out up to 5 points higher. These figures are approximate and rest on the word of the author; the code gives the good ones.

## Limits

An invented rule that times its markets half of the time is not the rule of the idea: one that trades more or less often, or holds only a few of its markets, would be recognized more or less often. Monthly data. A skill that never fades. In a crisis bonds fall too, which is hard on ideas that rely on them. The rehearsal orders
the queue; it says nothing about whether an idea is good.
