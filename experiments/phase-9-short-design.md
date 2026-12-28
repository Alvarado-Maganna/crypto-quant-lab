# Phase 9: design of the study of rules with shorts or debt (synthetic data only)

Written on 2026-12-28, before its run. Version 2: changed after the review `review-phase-9-short-design-f9.md`, also before the run. It follows G5 and G8 of `phase-9-amendment-4.md`. **0 trials** (protocol 5.1): no real price, no verdict on any strategy, no evidence of an edge. It gives no permission: a later protocol version, approved by the owner, says what is graded and how. It does not change the rule on real money: no debt and no shorts.
Code: `src/short_bar.py`; runner: `scripts/run_short_bar.py`; tests: `tests/test_short_bar.py`. The code uses the noise, the crisis and the DSR of `src/team_bar.py`.

## Question

Could the open door grade rules with shorts, with some debt, or that decide twice a year? How many without skill would it let through, and how many good ones would it recognize? And how much does debt hurt a strategy that is really good?

## V1. Markets

Monthly returns in excess of cash, 18 % of volatility a year, 225 graded months ("19 years") and 360 ("30"), after 12 of warm-up. Two kinds of noise: **fat** (Student t with 4 degrees of freedom, extreme months for all at once) and **crisis** (the same, with the crises of T1 of M1: 6 months at -6 % a month, 1.5 times the volatility, correlation 0.8; calm months keep the mean).

## V2. Kinds of rule

| Kind | Markets, correlation | What it does | It has to beat |
|---|---|---|---|
| timing | 1 | Long or short with all the money | The market always held |
| tilt | 1 | 50 or 150 % of the money | The market always held |
| trend | 10, 0.3 | Each market long or short, 1/10 each | Cash |
| neutral | 10, 0.5 | The better half long and the other half short, 1 on each side | Cash |
| twice | 10, 0.7 | The better half, long, chosen every six months | The markets always held |
| slow (only reports) | 1 | Between 50 and 150 % of the money, moved a little each month (monthly memory of its signal 0.99) | The market always held |
| mix (only reports) | 1 + 10, 0.3 | 80 % always in the first market, 20 % in "trend" with the other ten | The first market always held |

**What each of the 16 ideas gets.** Fixed here, before the run. The protocol version may be stricter, not easier, without a new reason written before any price.

| Ideas | Kind | What the kind does not cover |
|---|---|---|
| 5-5 | timing | - |
| 5-6, 5-7 | timing | They also have months with no position |
| 5-9 | timing | It changes side about once every 2 years by its sheet, so it would probably miss the 30 months and wait |
| 6-9, 6-10, 6-11 | slow | The memory of the real signals is not known; 0.99 is ASSUMED |
| 8-5 | tilt | It goes from 0 to 150 %, not from 50 to 150 % |
| 1-8 | trend | It holds about 3 times the money, and its sheet estimates 7.3 % a year in costs; here, 1 time and about 1.2 % |
| 5-8 | trend | Its sides change about 4 times more slowly |
| 5-1, 5-2, 5-3, 5-4 | neutral | They weight by rank, and may earn because some markets always pay more: see V3b. The turnover here is 8.5 sides a year; by their sheets, 4.8, 7.2, 24 and 12 |
| 4-7 | neutral | It uses debt to give both sides the same beta (1.29 long, 0.86 short); here that debt is not charged |
| 1-9 | mix | The real first part is 60 % stocks and 40 % bonds, and that is its reference |

"twice" stands for 2-5, which is not one of the 16: it waits by G5 of amendment 4. Its signal looks at 6 months; here, 12.

- **Without skill:** a signal that changes at random (probability 0.15 a month; 0.05 for "twice"), or the sign or order of the last 12 months, which says nothing about the future in these worlds. The second one is not used in the crisis worlds, where the past does say something, as in M1. Markets with a mean Sharpe ratio of 0, 0.3, 0.6 and 0.9. Two more: "trend" that is long 80 % of the time and changes in 4 % of the months ("long"), and "neutral" in a world where some markets always pay more and the rule always prefers some of them, but not the right ones ("fixed"). One more for "slow" ("value"): its signal moves against the return of the month before (correlation -0.9, ASSUMED), as earnings divided by price does. It knows nothing about the future. In the crisis worlds it does worse than nothing: it buys more while a crisis goes on, so there it passes less often.
- **Good:** each market has good and bad seasons and the rule knows them. Net Sharpe ratio of about 0.40 on markets of 0.3 (0.45 for "twice", whose basket has 0.35, and 0.34 for "mix", whose skill is in only 20 % of the money). "neutral" has a second good rule, "premium": some markets always pay more and it knows which, also about 0.40 net. It only reports.
- A rule that repeats every year on the same months (4-5) is not studied: moving its table by 12 months gives the same table, so the random timing of PF7 cannot judge it. It needs another comparison.

## V3. Costs and grade

- 0.34 % on every change of weight; 1 % a year on what is sold short; the debt pays 1.5 % a year above cash. All ASSUMED.
- **Conditions of every candidate,** as in OD2: 30 months with a change; Sharpe ratio above its reference; above 0 with trading costs x 2; mean above 0 without the best 12 months; DSR; percentile against the circular shifts of the whole table with its costs. An account that loses everything in one month fails.
- **What a month with a change is, proposed to the protocol version:** a market enters, leaves or changes side, or its target weight moves by 0.25 or more **against its target weight of the month before**. The code uses this definition.
- **"slow" has almost no month like that** (0 in the pilot). With this definition 6-9, 6-10 and 6-11 could never be graded. So the study reports them twice: with the condition, and without it (`count_free`). Without it, the question is whether the rest of the grade is enough to stop the bad ones. **If its worst upper end is over 10 % with the door chosen, these three wait for "no grade".** "value" is included in that worst upper end. If it is 10 % or less, the owner may accept a grade without that condition for them, and only for them. It would be an exception to PF8, so a protocol version has to say it.
- **The condition "Sharpe ratio above cash" never decides anything** for "trend" and "neutral": DSR >= 0.50 already asks for more. Their only other judge is the percentile.

## V3b. A second comparison for "neutral"

PF7 moves the whole table in time. It asks: does the rule know WHEN? A rule that buys the markets that always pay more knows WHICH, and moving it in time hardly changes it. The review measured that PF7 recognizes about 5 % of them.

So the study also measures another percentile, only for "neutral": the same table, with its columns given to other markets, the same exchange for all the months, 200 random exchanges, with its costs. It asks: does the rule know WHICH market? **It does not choose the door and it is not in force.** It is reported next to PF7 with the same worlds, good and bad. If, with the door chosen, it recognizes 10 % or more of the good ones of "premium" (19 years, fat, N = 34) and its worst upper end is 10 % or less, it is a proposal to the owner for 5-1 to 5-4, for a protocol version written before any price of them. Each idea would have only one of the two, fixed before its data are opened, never the better of both.
It is fair only if the markets could be exchanged with each other: here they all have the same volatility and correlation. The short check measured what happens if they differ: with volatilities from 9 to 27 %, a rule without skill that always prefers the markets that move more passed 15 to 19 % of the time. So whatever this study says, the comparison cannot be used on real markets until an adjusted version (for example, returns at equal volatility and without the exposure to the whole group) has its own study with invented markets that differ. 4-7, which chooses by beta, is out of this proposal until then.

## V4. Candidates

DSR >= 0.50, 0.65 or 0.80, with percentile >= 90, 95 or 97.5. N = 26, 34 and 60. Below 26, 26 is used, as in OD1. Above 60 the false passes can only fall, and what is recognized was not measured.

## V5. Choice

As T7 of M1, with one door for the five kinds. (1) It stays if the upper end of the 95 % interval (Wilson) of its false passes is 10 % or less, in every world without skill of the five kinds, for every N, "long" and "fixed" included. (2) Of those, the one with the largest difference between the good ones recognized (19 years, fat, N = 34, mean of the five kinds) and its worst rate of false passes. (3) Less than 1 point apart is a tie, and it goes to the most demanding: DSR first, then percentile. (4) If none stays, there is no door for these rules. (5) "slow" and "mix" do not choose, but the door chosen is only for them if their own worst upper end is 10 % or less with it. (6) A kind for which the door recognizes under 10 % of the good ones (19 years, fat, N = 34) is told to the owner as "almost never answers"; he decides.

The choice is reported. It is in force only if the owner approves it and a protocol version defines it.

## V6. How much debt and shorts hurt

One market for 19 years, always held with 1, 1.5, 2 and 3 times the money, or always sold short with 1 and 2 times. A good position has a Sharpe ratio of 0.40 before its fees (for a short, the market falls), a bad one 0. Reported: how often it touches a fall of 50 % (the stop of OD6), has a margin call (what is yours falls under 25 % of the position, inside a month measured from its start), ends below the start, or is left with nothing; and the median of 1,000, with and without interest and fees.

## V7. Size, seeds and report

20,000 worlds per case, blocks of 1,000. Root seed 20261230: `SeedSequence([root, case, block])`; the ladder of V6 uses cases 9000 to 9003, with one more number (1) for the shorts. The first 140 cases are those of version 1, with the same numbers. Smoke runs use root seed 1 and are not reported. One run. Tables only, for every candidate and kind; the rest in `results.json`.

## V8. What the author had already seen

**Version 1:** a pilot of 1,000 and another of 4,000 worlds per case, root seed 1. After the first one, the skill of the good ones was lowered (they had 0.46 to 0.61 and not 0.40). The reviewer repeated the second one and got the same figures.

**Version 2:** a pilot of 4,000 worlds per case, root seed 1, before this text was finished. Worst upper end with DSR >= 0.50: 12.9 % with percentile >= 90, 8.1 % with 95 and 5.4 % with 97.5, all in "trend" with "long". The good ones recognized: 31, 30 and 29 %. **By V5, (0.50, 97.5) wins by 1.4 points, so it is the choice expected.** With it, "slow" without the condition of changes had a worst upper end of 6.1 % and "mix" 3.7 %. PF7 recognized 3 % of the good "premium" and the comparison with other markets 41 %, with a worst upper end of 1.6 %. A good position with 1.5 times the money touched a fall of 50 % about 70 % of the time. The short check then measured "slow" with a signal that moves against past prices: worst upper end 17.6 % with (0.50, 97.5), and over 15 % with every candidate. So 6-9, 6-10 and 6-11 are expected to wait for "no grade". The sentence of V2 on "value" in the crisis worlds was added after a new test failed, before the run: there its timing loses about 0.75 % a year, and not 0. That change did not touch the doors, the limit, the cases or the rule to choose.

**Changed by the review, or while writing version 2:** the kinds "slow" and "mix", the worlds "long", "fixed" and "premium", the second percentile, the definition of a month with a change (now in the code), the shorts in V6, the points (5) and (6) of V5, and the table of the 16 ideas. The amount of skill of "slow" and "premium" was set to reach 0.40. **The candidates, the limit of 10 % and the points (1) to (4) of V5 did not change.** The points (5) and V3b were written after the pilot of 4,000 worlds had shown the figures above: they are not blind.

## Limits

Monthly data: a fall inside a month, a gap or a forced sale at a bad price is not seen, so V6 is optimistic. Fixed interest and fees; in a real crisis they rise, and a short may be impossible or be called back. The crises here are falls: they help a short. The jump upwards that hurts it is only in the fat tails. The drift of the weights between two months and the rebalancing are ignored, and with debt that matters more. One skill, that never fades. Real rules of the list hold up to 67 markets. Random timing rewards only changes in time: a premium that lasts is not recognized by it. Written and piloted by a language model; its pilot is outside the repository. The good "slow" rule needs a very strong signal: one deviation of it moves the yearly Sharpe ratio of the market by 1.00.
