# Phase 9: do rules that follow what rose get through our doors by luck? (synthetic data only)

Written on 2026-12-29, before its run and before the sealed list. Version 3: changed after the review `review-phase-9-strong-design-f9.md` and its check `review-phase-9-strong-design-check-f9.md`, also before the run; S8 says what changed and what had been seen. The check changed only this text and the tests, not the code that runs. All the times are local (UTC-6). **0 trials** (protocol 5.1): invented markets, no real price, no verdict on any strategy, no evidence of an edge. It gives no permission to run anything on real data. It can make a door harder. The only thing here that is easier than before is the limit of the open door, a decision of the owner (S6).
Code: `src/strong_bar.py`; runner: `scripts/run_strong_bar.py`; tests: `tests/test_strong_bar.py`. It uses the grade of `src/fallen_bar.py`, already reviewed, and the markets of the table of `src/rehearsal.py`.

## S1. Question

2-3 and 2-4 choose by past prices. M1 did not use rules of that kind in worlds with crises, because there the past does say something. A rehearsal of another idea of the owner, outside the repository and not reviewed, saw rules of price pass the open door often in worlds with crises of 6 months.
Two things can cause that, and they are not the same: the rule gets out of a long fall, which is a **merit**; or it was **lucky**. With their own months and markets, how often would our grades let through a rule like these two in a world where it gives no advantage? And how much of what they gain in a crisis depends on the crisis being long?

**[owner]** On 2026-12-29 at 12:21, before any figure of 2-3 or 2-4: getting out of a crisis counts in favour and is not punished; long and short crises are tried; a rule is "bad" when it passes in a world where, on average, it does not beat holding all its markets always; and up to 10 % of those are accepted, as for 6-12 and 2-7.
**[owner]** The same day at 13:44, after the review and its figures: "long" includes falls of one year, and what comes out for 2-4 is accepted. The limit changed at 12:58 (S6).

## S2. Markets

Monthly returns in excess of cash, with the rows of the table of the plan (volatility, tails and correlation) and extreme months for all at once.

- **2-3:** nine sectors, 320 graded months. Worlds: **equal**; **unequal** (some always pay more: the yearly Sharpe ratio of each one moves with a deviation of 0.2); **vols** (volatilities from 12 to 27 %).
- **2-4:** three stock markets, 10-year bonds and commodities, 231 graded months. Worlds: **equal** (the same Sharpe ratio for all; the volatilities are those of the table) and **unequal**.

Mean Sharpe ratio of the markets: 0, 0.3, 0.6, 0.9 and 1.2. Kinds of noise:

| Name | Crisis | Mean return of its months, for a market with 18 % of volatility |
|---|---|---|
| fat | none | - |
| long | 6 months, that of M1 | -6 % each |
| short | 2 months | -12 % each |
| rebound | 2 months and then 2 of rise | -12, -12, +8 and +8 % |
| shelter (only 2-4) | as "long", but bonds stay calm | -6 % each; bonds, their usual mean |
| year | 12 months; in 2-4, bonds stay calm | -4 % each; bonds, their usual mean |

Each calm month a crisis starts with probability 1/72. In all its months: 1.5 times the volatility and correlation 0.8. The fall is in proportion to the volatility of each market, as in amendment 3 (C1). The calm months earn what keeps the long-run mean. **All these numbers are ASSUMED.**
"year" was added after the review. Its size is that of the reviewer. Its months add up to a fall of about 39 %; the two great falls of stocks of this century lasted more than a year and took about half (general knowledge, not checked here). It comes as often as the other crises, which is hard: about once every 7 years.

## S3. The two rules

Weights are decided with the months before the one they trade. 0.34 % per side.

- **2-3:** if the market closes above the mean of its last 10 month-end closes, that of the decision included, one third in each of the three sectors that rose most in 3 months. If not, cash. SPY is not simulated: the nine sectors in equal parts take its place.
- **2-4:** all the money in the one of the five with the highest return of the last month.

The signals use returns in excess of cash. The sheets use prices without dividends (2-3) and total returns (2-4). For the order of the markets the cash rate changes nothing; for the filter of 2-3 the difference is the cash rate less the dividends, and it is ignored.

## S4. The grades

Those of F4 of `phase-9-fallen-design.md`, with the same code, among the worlds that have 30 months with a change (PF8). N = 31: the counter of today, 29, plus a reading and a run. The later window of 2-4 has 191 months.
**2-3 has no later window,** so it can only have the open door today. Its "indications" are measured without that condition. The condition can only take passes away, so the percentile found here also holds if its window is dated one day; the share of good ones shown for it is too high.

## S5. Luck, merit and the good ones

- **Advantage of a world:** mean difference of yearly Sharpe ratio between the rule, after costs, and its basket, in 10,000 worlds that are not used for the count.
- A world is of **merit** if the lower end of the 95 % interval of that mean is above 0. If not, it is of **luck**. When in doubt, luck.
- **Only the worlds of luck decide.** Those of merit are shown with their advantage, and the card says how much each kind of crisis helps.
- **The good ones,** to know what a harder door loses: in "equal", mean 0.3, each market gets a slow drift of its own that nobody sees (memory of 0.90 a month). Its size is the one that gives the rule a mean advantage of 0.20. The rule only catches a part of it with its signal, so a higher percentile costs what it would cost a real skill of this kind. They decide nothing. Noises: fat, short and rebound; in "long" the rule could have a part of the advantage without any skill.

This is not the way of counting of the study of what fell, where every world decided. In the three worlds that decided there, a rule has no advantage (measured outside the repository: -0.025 and, for "indications", -0.047 for 6-12; -0.014 for 2-7), so that decision would be the same. `tables.md` also shows what would be chosen here if every world counted, and if an advantage of up to 0.05 counted as none. **Both are for information.**

## S6. The decision, written before the run

For each idea and each grade, on its own:

1. The percentile goes up a ladder: 95, 97.5, 99 for the open door; 90, 95, 97.5, 99 for "indications". The first step stays if the upper end of the 95 % interval (Wilson) is at the limit or less in **every** world of luck of that idea. **The limit is 15 % for the open door and 10 % for "indications".**
   *[owner]* He raised the first one from 10 to 15 % on 2026-12-29 at 12:58. It makes the door easier, and he did it after seeing the result of 6-12 and 2-7 and the pilot of S8, before the review of this study and before any real price of the four ideas. His reason: the open door only allows practice and small money of his own that he can lose whole (OD5, OD6); "indications" is for serious amounts and money of others, and it stays at 10 %. It is the same for the four ideas and it does not move again, whatever comes out here. What it does to 6-12 and 2-7 is written with the sealed list. `tables.md` also shows what 10 % would give.
2. If no step of the open door does, the idea does not run in this phase. It waits, its data are not opened and its history is not spent. What would bring it back: a new measurement with its rules written before, more years, or another grade in a later protocol version.
3. If no step of "indications" does, the idea cannot use that label nor "pass". If it needs a percentile above 90, "pass" needs that one too.
4. A case decides only if 1,000 of its worlds or more have 30 months with a change. `tables.md` names those that do not.
5. In the card: point 6 of F6 of `phase-9-fallen-design.md`, unchanged. The card also says the advantage that each kind of crisis gave here, and that crises that are shorter than these, or that turn sooner, help less.

**What this does to 6-12 and 2-7.** Only the limit of the open door is easier than before. By the tables already saved (`phase-9-fallen-bar/tables.md`), with 10 % no percentile of the open door was enough for either of them, and they waited. With 15 %, that of 6-12 is 99 and that of 2-7 would be 97.5, both with an upper end of 12.51 %. *[owner]* So both stop waiting, and he keeps 2-7 at 99, which is stricter and is what he was shown. For "indications" nothing changes: none for 6-12 and 99 for 2-7. The new limit is applied to a study that had already finished; this study does not decide it, and the sealed list and its amendment say it openly. Until they are sealed, nothing runs.

## S7. Size, seeds and report

141 cases: 75 without skill of 2-3, 60 of 2-4, and 6 good ones. The 25 of "year" are the last ones, so the others keep the seed that they had. 20,000 worlds per case to count, in blocks of 1,000, and another 10,000 to measure the advantage. Root seed 20261232: `SeedSequence([root, case, 1 to measure or 2 to count, block])`. Smoke runs and pilots use root seed 1. One run. `cases.json` is written first, then `run.json`, `decision.json` and `tables.md`.

## S8. What the author had already seen

S1 to S7 of version 1 were written before any figure of 2-3 or 2-4 without skill; only the time of a smoke run was known. Then a pilot outside the repository, root seed 1, with 4,000 worlds per case to count and 4,000 to measure, not reviewed. **Nothing of S1 to S7, nor of the calculation, changed between that pilot and the review.** Worst world of luck and its upper end, in %:

| Idea | Grade | Percentile of today | 99 | Where |
|---|---|---|---|---|
| 2-3 | open | 46.4 (47.9) | 38.8 (40.4) | equal, long, mean 1.2 |
| 2-3 | indications | 46.0 (47.5) | 38.4 (39.9) | equal, long, mean 1.2 |
| 2-4 | open | 8.4 (9.3) | 8.2 (9.1) | unequal, shelter, mean 1.2 |
| 2-4 | indications | 5.6 (6.4) | 5.5 (6.3) | unequal, shelter, mean 1.2 |

So, without "year", it was expected that 2-3 waits and that 2-4 keeps the percentiles of today. The other two ways of counting of `tables.md` gave the same.

**Why 2-3 passes so often in "long".** There the rule and its basket tie on average (advantage between -0.045 and +0.028): what it saves in the long falls is about what it loses by its costs, by holding three sectors and by being out in rises. In that tie, whether a history passes depends mostly on how many long crises it had. In "equal", "long", mean 1.2, with 6,000 worlds: with 0 or 1 crisis 2 % pass, and with 6 or more, 77 %. So the door mostly sees the number of long crises, and not an advantage that can be expected again. With short crises the rule loses to its basket (-0.219 to -0.067), and more so with a rebound (-0.284 to -0.162).

**A doubt that was checked:** a mean of yearly Sharpe ratios over many histories could hide an advantage of the long run. The Sharpe ratio of 10,000 histories put together gives nearly the same difference (from -0.024 to +0.009 in four worlds "equal", "long").

**What changed after the review:** "year" and its 25 cases, the limit of S6, these texts and some tests. The review had found that a crisis of 12 months lets 2-4 pass by luck up to 15.4 % (upper end 16.5) with percentile 95 and about 15 % with 99, with 4,000 worlds. The author repeated it with 8,000 worlds and root seed 77, before the owner decided to add it: open door, 14.9 % (15.7) with 95 and 14.3 % (15.1) with 99; "indications", 10.0 % (10.6) with 90 and 9.8 % (10.4) with 99. With -3 % a month the worst was 6.7 % (7.3) with 95. The owner had these figures when he said yes. **So 2-4 is a coin toss for the open door,** and with the limit of 10 % it would almost surely wait. "Indications" is a coin toss too. The check measured the worst world again with 20,000 worlds and another seed: open door, 15.3 % (upper end) with 95 and 14.7 % with 99; "indications", 10.3 % with 90 and 10.0 % with 99. The 20,000 worlds per case did not change.

**The same crisis for 6-12 and 2-7,** outside the repository and not reviewed, so that the four are treated alike: with the code of `phase-9-fallen-design.md` and 12 months at -4 %, the worst upper ends with percentile 99 were 10.4 % for 2-7 (5,000 worlds; the crisis of 6 months gave the same; the check got 9.9 %, and 11.7 % with 97.5) and 3.9 % for 6-12 (30,000 worlds, under 1,000 with 30 changes). It does not change what they have.

**About 2-3:** 6 months is almost its point of balance. With "year" it has an advantage in most worlds (the reviewer measured +0.08 to +0.18 in five). It is still expected to wait, because of the crises of 6 months. When a rule ties with its basket and the markets pay much, the other conditions hardly stop it, so "none" speaks of our grade as much as of the idea. The line between merit and luck also falls among cases that are almost equal: to leave out those that are barely of merit could leave out passes by luck. The column of `tables.md` with a margin of 0.05 shows whether that would change something.

## Limits

Monthly data and monthly decisions. Crises, their size, their length and how often they come are ASSUMED, and the results of 2-3 and of 2-4 depend on them: real falls have been both long and short. For 2-4 the size, the length and how often they come all matter; crises of 6 months with calm bonds that come more often (1/48) also give about 20 % (reviewer). The nine sectors in equal parts are not SPY. Bonds never rise in a crisis here: that would help 2-4, and would also give more passes by luck (reviewer). "short" and "rebound" with calm bonds were not added: they give 0.6 to 1.4 % (reviewer). The good ones have a slow drift that never fades. The drift of the weights between two months is ignored. "Waits" does not mean that an idea is bad: it means that our grade could not tell an advantage from a history with many long crises. Written and piloted by a language model.
