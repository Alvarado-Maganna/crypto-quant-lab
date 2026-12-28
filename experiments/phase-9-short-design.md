# Phase 9: design of the study of rules with shorts or debt (synthetic data only)

Written on 2026-12-28, before its run. It follows G5 and G8 of `phase-9-amendment-4.md`. **0 trials** (protocol 5.1): no real price, no verdict on any strategy, no evidence of an edge. It gives no permission: a later protocol version, approved by the owner, says what is graded and how. It does not change the rule on real money: no debt and no shorts.
Code: `src/short_bar.py`; runner: `scripts/run_short_bar.py`; tests: `tests/test_short_bar.py`. The code uses the noise, the crisis and the DSR of `src/team_bar.py`.

## Question

Could the open door grade rules with shorts, with some debt, or that decide twice a year? How many without skill would it let through, and how many good ones would it recognize? And how much does debt hurt a strategy that is really good?

## V1. Markets

Monthly returns in excess of cash, 18 % of volatility a year, 225 graded months ("19 years") and 360 ("30"), after 12 of warm-up. Two kinds of noise: **fat** (Student t with 4 degrees of freedom, extreme months for all at once) and **crisis** (the same, with the crises of T1 of M1: 6 months at -6 % a month, 1.5 times the volatility, correlation 0.8; calm months keep the mean).

## V2. Kinds of rule

| Kind | Markets, correlation | What it does | Ideas of the list that it stands for | It has to beat |
|---|---|---|---|---|
| timing | 1 | Long or short with all the money | 5-5, 5-6, 5-7, 5-9 | The market always held |
| tilt | 1 | 50 or 150 % of the money | 6-9, 6-10, 6-11, 8-5 | The market always held |
| trend | 10, 0.3 | Each market long or short, 1/10 each | 1-8, 5-8, and in part 1-9 | Cash |
| neutral | 10, 0.5 | The better half long and the other half short, 1 on each side | 4-7, 5-1, 5-2, 5-3, 5-4 | Cash |
| twice | 10, 0.7 | The better half, long, chosen every six months | 2-5 | The markets always held |

- **Without skill:** a signal that changes at random (probability 0.15 a month; 0.05 for "twice"), or the sign or order of the last 12 months, which says nothing about the future in these worlds. The second one is not used in the crisis worlds, where the past does say something, as in M1. Markets with a mean Sharpe ratio of 0, 0.3, 0.6 and 0.9.
- **Good:** each market has good and bad seasons and the rule knows them. Net Sharpe ratio of about 0.40 on markets of 0.3 (0.45 for "twice", whose basket has 0.35).
- A rule that repeats every year on the same months (4-5) is not studied: moving its table by 12 months gives the same table, so the random timing of PF7 cannot judge it. It needs another comparison.

## V3. Costs and grade

- 0.34 % on every change of weight; 1 % a year on what is sold short; the debt pays 1.5 % a year above cash. All ASSUMED.
- **Conditions of every candidate,** as in OD2: 30 months with a change; Sharpe ratio above its reference; above 0 with trading costs x 2; mean above 0 without the best 12 months; DSR; percentile against the circular shifts of the whole table with its costs. An account that loses everything in one month fails.
- **What a month with a change is, proposed to the protocol version:** a market enters, leaves or changes side, or its target weight moves by 0.25 or more. In this study every change is one of those.

## V4. Candidates

DSR >= 0.50, 0.65 or 0.80, with percentile >= 90, 95 or 97.5. N = 26, 34 and 60.

## V5. Choice

As T7 of M1, with one door for the five kinds. (1) It stays if the upper end of the 95 % interval (Wilson) of its false passes is 10 % or less, in every world without skill, for every kind and N. (2) Of those, the one with the largest difference between the good ones recognized (19 years, fat, N = 34, mean of the five kinds) and its worst rate of false passes. (3) Less than 1 point apart is a tie, and it goes to the most demanding: DSR first, then percentile. (4) If none stays, there is no door for these rules.

The choice is reported. It is in force only if the owner approves it and a protocol version defines it.

## V6. How much debt hurts

One market held for 19 years with 1, 1.5, 2 and 3 times the money, with a Sharpe ratio of 0.40 (a good strategy) and of 0. Reported: how often it touches a fall of 50 % (the stop of OD6), has a margin call (what is yours falls under 25 % of what you hold, inside a month measured from its start), ends below the start, or is left with nothing; and the median of 1,000.

## V7. Size, seeds and report

20,000 worlds per case, blocks of 1,000. Root seed 20261230: `SeedSequence([root, case, block])`; the ladder of V6 uses cases 9000 to 9003. Smoke runs use root seed 1 and are not reported. One run. Tables only, for every candidate and kind; the rest in `results.json`.

## V8. What the author had already seen

A pilot of this code, root seed 1, 4,000 worlds per case. The worst upper end was 11.5 % with percentile >= 90, 6.9 % with 95 and 4.4 % with 97.5, whatever the DSR. DSR >= 0.50 recognized 31, 30 and 29 % of the good ones. By V5, (0.50, 97.5) and (0.50, 95) were about one point apart, so either can win. A good strategy with 1.5 times the money touched a fall of 50 % 72 % of the time in 19 years, and 27 % with 1 time; with 3 times, almost always.
**Changed after a first pilot of 1,000 worlds:** the skill of the good ones was lowered, because they had 0.46 to 0.61 and not 0.40, and "twice" was added after the review of amendment 4. The candidates, the limit and the rule of V5 were not changed.

## Limits

Monthly data: a fall inside a month, a gap or a forced sale at a bad price is not seen, so V6 is optimistic. Fixed interest and fees; in a real crisis they rise, and a short may be impossible or be called back. One skill, that never fades. Real rules of the list hold up to 67 markets or change size little by little. Written and piloted by a language model; its pilot is outside the repository.
