# Phase 9: the slingshot, frozen rule and exam

Version 3, written on 2026-12-29. Version 1 is commit `6b5e4f1587a99ca809dbd7ec56fd73571de72a7c` and version 2 is `4114c6b70e2223f2870ace52b55eb8e631e05ba6`; their reviews are `review-phase-9-slingshot-f9.md` and `review-phase-9-slingshot-2-f9.md`. No real price of these funds was seen in between. **Frozen before the prices of idea 2-7 are opened**: it runs in this phase and shares fifteen countries with this rule. Idea 2-3, which shares the nine sectors, waits; its prices are not opened before this either. What changed is in section 6. An idea of the owner; words and code by a language model. It is **not** in the sealed list of Phase 9 and **does not run in this phase**: its run needs a later plan, its data audit, its card and a yes of the owner. This file gives no permission.
Code of the rule and the exam: `src/slingshot.py`. Study of the exam, with invented markets: `phase-9-slingshot-design.md`.

## 1. Hypothesis *[owner]*

I believe that a strong market that fell a lot and went quiet rises more than one that is only quiet, because the scared and the forced have already sold, and large, patient buyers buy cheap while most people do not dare to wait. Who pays: those who sold out of fear or because they had to.

**It falls if** the fallen and quiet do not beat the just as quiet that had not fallen. The owner also wrote "or if a deeper fall gives no more advantage": see 4.4.

## 2. Markets

49 funds, one per market, listed in `FUNDS` with their dates (from `phase-9-m4-data-inventory.md`): 9 sectors of the United States, 23 developed countries (Portugal's fund is closed) and 17 emerging ones (Russia's is closed). In symbols:

- Sectors: XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY.
- Developed: EWA, EWC, EWD, EWG, EWH, EWI, EWJ, EWK, EWL, EWN, EWO, EWP, EWQ, EWS, EWU, EIS, EIRL, ENZL, NORW, GREK, EDEN, EFNL, PGAL (closed 2024-02-16).
- Emerging: EWM, EWW, EWY, EWT, EWZ, EZA, FXI (China), ECH, EPI (India), TUR, THD, IDX (Indonesia), COLO (Colombia, before GXG), EPU, EPOL, EPHE, RSX (Russia, stopped 2022-03-04).

When a country has several funds, the oldest of the inventory stays; exchange-traded notes are out. SPY is not here because the sectors cover the United States. The markets come from the lists of ideas already in the repository plus the two closed funds that the owner added on 2026-12-28, never from a past return.
**Known gaps:** Egypt, Pakistan and Nigeria (closed) and Argentina, Vietnam, Qatar, the Emirates, Saudi Arabia and Kuwait (alive) are in the inventory and are left out: they were not in those lists, and in invented worlds adding them did not help to recognize a slingshot. Real estate (XLRE, 2015) and communication (XLC, 2018) are out too, so the nine sectors are not the whole United States since they were born apart. EPU is now "Peru and Global Exposure". Without the prices of PGAL and RSX, they leave and the card says that the two dead ones are missing.

A fund is **alive** at a decision if it has 157 weekly closes (3 years of weekly returns) and, as known that day, it can still be traded at the next open. The code counts in weeks: if a fund stopped between the last week that had ended and the day of the decision, the preparation of the prices gives that week as its last one, and the fund is not alive. **Ticket** = 1 / number of funds alive that day.

## 3. The rule

**Prices.** With dividends. Everything is measured with **weekly closes** (last trading day of each week), in logarithms, and only with weeks that had ended by the day of the decision. A week ends at the close of its last trading day: a Thursday, if Friday is a holiday. A fund that has not traded in a week is a finding of the audit, never filled in silence.
**When.** It decides at the last close of each month and trades at the next open (PF4). The price of the decision is the last weekly close. The account returns to its target weights every month. No debt, no shorts, no volatility cap. What is not used is in cash (PF3).

Words, for each market and decision:

- **Top:** highest weekly close since the fund was born. **Low:** lowest one since the top. **Length** of the fall: weeks from the top to the low. With two equal closes, the first one counts. **Half way:** the middle between low and top.
- **V, normal move:** standard deviation (n − 1) of the last 156 weekly returns, times the square root of 52.
- **Fell:** top − low >= 1.0 × V.
- **N:** half of the length of the fall, in blocks of 13 weeks (rounded down), from 13 to 52. It is worked out again at each decision until point 3 or point 5 buys; then it stays fixed until the market is sold.
- **Quiet:** highest minus lowest close of the last N weeks <= 0.5 × V × √(N / 26).

Each decision goes through these points, in this order:

1. **Leave.** Sell everything if **any** weekly close since the last decision is below the exit; or if more than 260 weeks have passed since the first part without reaching the full ticket; or if the fund is no longer alive.
2. **Break up.** With 3 parts, if the price is above the ceiling: 4 parts. The exit does not change.
3. **Short cut.** With 1 part, if the price is half way or higher: 4 parts. A new top inside the month is not enough if the price has fallen again below half way. The exit rises to the lowest close of the last N weeks, if that is higher.
4. **Ladder.** With 4 parts and quiet: the exit rises to the lowest close of the last N weeks, if that is higher. It never goes down.
5. **Calm.** With 1 part, quiet, and N weeks or more since the low: 3 parts. Ceiling and exit: highest and lowest close of those N weeks.
6. **Stopped falling.** With nothing: it fell, the price is **below half way**, and since the low (and since the last sale, if there was one) a quarter of the length of the fall has passed, 4 weeks at least: 1 part. Exit: the low.

A part is a quarter of the ticket. A market moves one step per decision, except that the exit may rise in the same one. To leave, one close is enough; to buy more, the price must still be there on the day of the decision. After leaving it comes back only by point 6. No limit of attempts, and never a larger ticket.

**A fund that closes:** sold at its last trade. If trading stops with the fund inside (Russia), it is worth what its holders were later paid, by a document read in the audit; without one, zero. That value is written in the month in which trading stopped.

## 4. How it will be graded

**4.1. The exam of the idea** (`twin`). Every month there are two groups. Both had a calm of 26 weeks (range <= 0.5 × V) in the last 12 decisions, this one included:

- **Fallen and quiet:** on the day of the calm it had fallen (1.0 × V) and its low was 26 weeks old or more.
- **Only quiet:** on that day it had not fallen. If a market is in both, it counts as fallen.

The groups do not depend on what the account holds. Return of a market = from the open after the decision to the open after the next one, minus cash, divided by V / √12, with the V of that decision. Gap of the month = mean of the first group minus mean of the second. The gaps are averaged with the weight 1 / (1 / markets in the first + 1 / markets in the second), and t is that average over its own error (`twin`). The error lets the gaps of 6 months go together (Newey and West), because a crisis that hits some markets harder lasts for months. What moves all the markets alike cancels out. The 12 decisions count even if the market crashes in between. The 60 months below are months, not separate falls: a few long ones can fill them.
**Passed** if t is above the line (1.645, or the harder one that S4 of the design chooses; whoever runs `twin` gives it that line, because the code uses 1.645 if nobody does) and there are **60 months or more** with the two groups. With fewer it is "cannot be judged".

**4.2. The two things of the owner** (2026-12-28, 23:31). "The idea holds" needs both: the exam of 4.1, and a Sharpe ratio after costs above that of the same funds always held (PF7.1), with tickets of 1 / funds alive. The second one alone proves little: it happens in about half to two thirds of the invented worlds with long crises and no slingshot.

**4.3. Practice.** Paper needs the open door of the protocol (section 14) **and** the exam. The exam is one more lock on that door; it opens nothing by itself. **Today that door does not cover this rule** (OD1): it holds quarters of a ticket, and its funds are born and close. Before the card, a version of the protocol must cover both, with its measurement and its yes of the owner. Until then the rule cannot go to paper, whatever its result.
Random timing proposed for that version (`percentile` in `src/slingshot_bar.py`): when a shift leaves weight on a fund that did not live that month, it goes to the living funds that the shifted account holds, in proportion; without any, to cash. Leaving it always in cash made the test too easy: rules without skill passed 17 to 25 % of the time instead of 5 %. With this one, in invented worlds, they pass 5 to 6 %, and 6 to 9 % if they hold few funds at a time (second review); the version of the protocol must measure those too. Costs move with the table and do not change when weight is shared out.
No label of PF9 is possible: this rule comes from no study, so it has no dated later window (PF0).

**4.4. "The deeper, the better"** is reported (`deeper`) and **decides nothing**. In invented worlds where it is true, that number comes out with the wrong sign most of the time: a longer fall also takes longer to wake up, and it wakes up after the exam has stopped looking. So today this part of the hypothesis cannot be judged.

**4.5. Also reported:** costs × 2; the parts that came by the short cut apart from those of the calm; money in the market; worst fall; months with the two groups.

If the exam is not passed, it means that this exam did not see a slingshot in these funds, not that there is none.

## 5. What stays closed

- After the commit of this version, no number, fund, order of the points or line changes for any result, of this idea or of another one. A change is another idea, with its own trial.
- One run, one variant, **one trial** in "traditional markets, long only". The exam and the door are conditions of the same hypothesis.
- No price after 2025-11-30 is downloaded to grade it.
- It cannot be in a team and alone (B1).

**Not blind.** The history of these countries and sectors is public, and the owner and the model know its great crises. Seven broad funds were already used in card 39. The owner says that the idea was born from supports and resistances in BTC and in some companies; those are out. What has not been seen is any result of this rule, or of a similar one read for it: 0 real prices, 0 published results.

**Still to do before its card,** besides the plan and the yes: the filter of published evidence of PF13, the version of the protocol of 4.3, the data audit, and code with tests that turns daily prices into weekly closes, decisions and opens. These files go into the seal list with its next change; until then, the reference is the commit.

## 6. What changed from version 1

1. **Short cut** (point 3): a new top is no longer enough by itself. It contradicted the sentence "the price must still be there".
2. **Random timing** (4.3), and the plain statement that the open door does not cover this rule yet.
3. **Study:** a world in which the same markets are hit harder in every crisis.
4. **Clearer words:** weeks, ties, funds that stop, funds left out.

From version 2 to version 3 only words and tests changed: neither the rule, nor the exam, nor a number, nor the code.

**Ideas for later, each one a new trial:** decide every week; more money when it breaks up; companies whose directors buy; coins, only forward and on paper.
