# Phase 9: do rules that buy what fell get through our doors too easily? (synthetic data only)

Written on 2026-12-28, before its run and before the sealed list. **0 trials** (protocol 5.1): invented markets, no real price, no verdict on any strategy, no evidence of an edge. It gives no permission to run anything on real data. It can only make a door harder.
Code: `src/fallen_bar.py`; runner: `scripts/run_fallen_bar.py`; tests: `tests/test_fallen_bar.py`. It uses the crises and the DSR of `src/team_bar.py` and the random timing of `src/rehearsal.py`.

## F1. Question

6-12 and 2-7 hold more of what fell. The review of the study of shorts and debt found that random timing (PF7) is kind to signals that move against past prices: rules without skill passed far more often than the 4.9 % measured for the open door (`phase-9-short-bar/tables.md`, "slow" with "value": 21.45 % with DSR >= 0.50 and percentile >= 95, without asking for 30 months with a change).
With their own months and markets, how often would our two grades let through a rule like these two that knows nothing? The other two ideas of the list, 2-3 and 2-4, are not studied here: they buy what rose.

## F2. Markets

Monthly returns in excess of cash, Student t with 4 degrees of freedom, extreme months for all at once. Two kinds of noise, as in the earlier studies: **fat**, and **crisis** (T1 of `phase-9-m1-design.md`: 6 months at -6 % a month, 1.5 times the volatility, correlation 0.8; the calm months keep the long-run mean). Mean Sharpe ratio of the markets: 0, 0.3, 0.6 and 0.9. Volatility of 18 % a year.

- **2-7** has three worlds: **equal** (16 markets alike, correlation 0.7), **unequal** (some always pay more: the yearly Sharpe ratio of each one moves with a deviation of 0.2) and **vols** (volatilities from 9 to 27 %).

## F3. The two rules, without skill

- **2-7 is the rule of the sheet, exact:** each month one part out of 36 buys the five markets with the lowest compounded return of 54 months and keeps them for 36 months. 267 graded months, after 54 + 35. In "equal" the past says nothing about the future; in "unequal" the rule prefers markets that pay less. In the crisis worlds the past says a little, for all the markets at once.
- **6-12:** one market or cash, 394 graded months. The real signal, earnings yield minus bill yield, is not used. It is replaced by a slow signal that falls when the price rises: memory of 0.99, 0.97 or 0.90 a month, and correlation of -0.9 or -0.5 between its news and the surprise of the return of the same month; also one with memory 0.97 and correlation 0, for comparison. It trades the month after. The threshold is that of the sheet: the 10th percentile of all its values since January 1962, that of the decision included.
  The memories and the correlations are **ASSUMED**. Those of the real signal have not been measured.

## F4. The grades

On the same worlds, monthly returns, 0.34 % per side:

- **Open door** (OD2): DSR >= 0.50, percentile of 95 today.
- **"Indications"** (PF9): DSR >= 0.80, percentile of 90 today, and above its basket also in the later window (299 months for 6-12, 203 for 2-7).

Both with the rest of their conditions: above the basket, above 0 with costs x 2, above 0 without the best 12 months. N = 31 for both: the counter of today, 29, plus a reading and a run. The card of 2-7 will have more if the ideas before it are read or run, and then the false passes can only fall.

**The rate is measured among the worlds that have 30 months with a change (PF8).** Without them the idea does not run, so the others say nothing about the risk of one that does. M1 measured the open door over all the worlds. The difference is large for 6-12, because few of its worlds reach 30. *[owner]* He chooses this way of counting by sending the prompt of this study, after seeing in the pilot where each one led (F8).

## F5. The good ones

To know what a harder door loses: the same rules, with a skill that gives a mean advantage of 0.20 of yearly Sharpe ratio over the basket (the common value of amendment 4, G2). Market of 0.3, both kinds of noise. In 6-12, with the three memories and correlation -0.9, the market earns more in the months held and less in the others. In 2-7, in "equal", a market earns more the more of it is held. The skill is added after the signal is worked out, so the signal does not see it. They decide nothing.

## F6. The decision, written before the run

The limit was chosen by the owner on 2026-12-28 at 20:22, before any figure of this study: **10 %**, the same that chose the open door (T7 of M1). For each idea and each grade, on its own:

1. The percentile goes up a ladder: 95, 97.5, 99 for the open door; 90, 95, 97.5, 99 for "indications". The first step stays if the upper end of the 95 % interval (Wilson) is 10 % or less in **every** world without skill of that idea.
2. If no step of the open door does, the idea does not run in this phase, whatever happens with "indications". It waits, its data are not opened and its history is not spent. The rest of the list keeps its order.
3. If no step of "indications" does, the idea cannot receive that label nor "pass". It may still run with the open door of step 1.
4. If "indications" needs a percentile above 90, "pass" needs that one too.
5. A case decides only if 1,000 of its worlds or more have 30 months with a change.

The sealed list copies the result. Nothing here makes a door easier, and the protocol does not change for any other idea.

## F7. Size, seeds and report

88 cases: 56 without skill of 6-12, 24 of 2-7, and 8 good ones. 60,000 worlds per case of 6-12, where few reach 30 months with a change, and 20,000 of 2-7, in blocks of 1,000; another 10,000 to find each skill. Root seed 20261231: `SeedSequence([root, case, 1 to find or 2 to count, block])`. Smoke runs use root seed 1. One run. `tables.md` has the decision, the two numbers of each step and every case, also over all the worlds and without asking for the 30 months; the rest is in `results.json`.

## F8. What the author had already seen

A pilot outside the repository, root seed 1, with 40,000 worlds per case of 6-12 and 4,000 of 2-7, not reviewed. It used N = 35 for 2-7; 31 is a little easier to pass, so 2-7 may come out slightly worse. Worst share without skill, and its upper end, in %:

| Idea | Grade | 95 | 97.5 | 99 |
|---|---|---|---|---|
| 6-12, among those with 30 changes | open | 25.8 (27.6) | 19.0 (20.6) | 11.2 (12.5) |
| 6-12, over all the worlds | open | 2.6 | 1.6 | 0.8 |
| 2-7 | open | 14.0 (15.1) | 11.4 (12.5) | 9.4 (10.4) |

So it is expected that 6-12 waits, and 2-7 is on the edge. **What was fixed before the pilot:** the limit, the ladder and what happens at its end (points 1 to 3 of F6). **What was not:** point 4, how the rate is counted, the N of 2-7, the 60,000 worlds of 6-12 and this text. The way of counting was already in the code of the first pilot, but the owner confirmed it after seeing these figures. The worlds and signals did not change after the pilot.

**A question of the owner:** if every rule of 6-12 had enough history, would 1 in 4 still pass? No. In four of the worst cases (memory 0.99 or 0.97, correlation -0.9, fat, means 0.3 and 0.6), without asking for the 30 months, 4.5 to 7.3 % pass with 33 years. With six times as many months (4,000 worlds per case), 85 to 99 % reach 30 changes and 4.0 to 6.1 % of those pass. So those that reach 30 changes in 33 years are an unusual group that passes more often; why was not measured. The real idea has only its 33 years.

## Limits

Monthly data. Signals of 6-12 that are ASSUMED: the worst world decides, and it may be harsher than the real one; it may also miss something worse. Few worlds of the slowest signals reach 30 changes. The real threshold uses interest rates, which have long trends of their own. The drift of the weights between two months and the rebalancing are ignored. The good ones have one skill that never fades and that the signal does not see. "Waits" does not mean that an idea is bad: it means that our grade could not tell it from a lucky one. Written and piloted by a language model.
