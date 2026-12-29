# Review of `feat/phase-9-slingshot` against `origin/main` (commit 6b5e4f1587a99ca809dbd7ec56fd73571de72a7c)

**Verdict: request changes.** There is no STOP finding. The rule code follows section 3. Three points should be settled before the text is treated as frozen, and before the prices of idea 2-3 are opened:

1. A plausible world without a slingshot is missing from the study. It fools the exam more than 10 % of the time at the line 1.645 (H1).
2. The random-timing test of 4.3 is biased in favour of the rule (H2).
3. One sentence of section 3 contradicts point 3 of the same section (M1).

No real price was read, the full study was not started, and no repository file was changed. "Measured" below means that I ran it myself, with invented data, in a temporary copy. I checked that `src` was imported from that copy, and the clean copy passed the 30 tests.

## Findings

| # | Level | Where | In one sentence |
|---|---|---|---|
| H1 | HIGH | `experiments/phase-9-slingshot-design.md:19`, `src/slingshot_bar.py:57-71, 95-99` | No world has the same markets hit harder in every crisis; in that world, with no slingshot, the exam passes 10.5 to 12.5 % of the time. |
| H2 | HIGH | `experiments/phase-9-slingshot-rule.md:63` (4.3), `src/rehearsal.py:246-252` as used by `src/slingshot_bar.py:170` | In random timing the shifted accounts are left partly in cash when a fund did not live, and the rule never is, so they are easier to beat. |
| M1 | MEDIUM | `experiments/phase-9-slingshot-rule.md:42` and `:47` | Point 3 buys the full ticket after "a new top since it bought", while line 47 says that to buy more the price must still be there on the day of the decision. |
| M2 | MEDIUM | `experiments/phase-9-slingshot-rule.md:63`; protocol OD1 and PF7.2 | OD1 covers rules that hold "each market or cash" and asks for a measurement and a later version for any other; this rule holds quarters of a ticket and changes how random timing is done. |
| M3 | MEDIUM | `experiments/phase-9-slingshot-design.md:18`, `src/slingshot_bar.py:88-99` | The text says that the markets in `loads` "fall with them", but the average fall of a crisis is the same for every market, whatever its tie. |
| M4 | MEDIUM | `experiments/phase-9-slingshot-rule.md:23, 49`, `src/slingshot.py:89` | "Still trades after that day" is checked with the week of the last close, so a fund that stopped earlier in the week of the decision still counts as alive. |
| M5 | MEDIUM | `experiments/sealed-files.json`; rule, section 5 | The text says that nothing changes after this commit, but none of its files is in the seal list, so nothing would warn of a change. |
| M6 | MEDIUM | `tests/test_slingshot.py:205`, `tests/test_slingshot_bar.py:96` | The tests do not check the names and dates of most funds, the exact limit of 60 months, or the waking time of the invented slingshot. |
| L1 | LOW | `src/slingshot.py:26, 165` | `passes` always uses 1.645, so if S4 chooses a harder line, the code of the exam would still say "passed" with the old one. |
| L2 | LOW | rule, line 21 | Nine funds are named as left out, but the reason is not given, and three of the five closed ones are among them. |
| L3 | LOW | rule, section 2 | "The sectors already are the United States" is no longer complete, because real estate (XLRE, 2015) and communication (XLC, 2018) have their own funds in the inventory; they are not among the known gaps. |
| L4 | LOW | rule, lines 27-28 | If the last trading day of the month is a Thursday before a holiday, two people can disagree on whether that week "had ended". |
| L5 | LOW | rule, "Words" | Ties are not covered; the code keeps the first top and the first low when two closes are equal. |
| L6 | LOW | rule, line 49 | If a fund stops trading while it is held, the text does not say in which month the final value, or the zero, is written. |
| L7 | LOW | design, lines 8 and 33 | "C41" and "C45" are not defined in any Markdown file of `docs/` or `experiments/`, so a reader cannot check that the owner chose the 10 % for this. |
| L8 | LOW | design, line 23 | Short crises with a slingshot, and `unequal`, use only the version "more if it fell more", and a wait of at least 4 weeks is in the code; the text says neither. |
| L9 | LOW | design, S6 | It gives the false passes at 1.960 but not the good ones recognized there, which is what is lost if the line moves. |
| L10 | LOW | `src/slingshot.py:120-123` | A market that was "only quiet" and then crashes stays in the comparison group for up to 12 decisions; the text allows it, but it should be said. |
| L11 | LOW | rule 4.1, `src/slingshot_bar.py:21` | The study counts 60 periods of 4 weeks (4.6 years) and the real exam 60 months (5 years), so "60 months are there" is slightly optimistic. |

## 1. Does `decide` do what section 3 says?

**Yes, point by point and in that order.** I compared each line of the code with the text:

- **State.** One step per decision is respected. N is fixed when point 3 or 5 buys. A sale cannot be followed by a purchase in the same decision.
- **Dates.** An exit raised today is only tested against later closes. A quarter of the fall, with a minimum of 4 weeks, is counted from the later of the low and the last sale. The 157 closes are correct.
- **Second version.** The slow version in the tests agrees with it on 210 invented markets.

**What can be read in two ways:**

- **M1.** I built an example with one market. It holds one part, makes a new top inside the month, and then falls 0.42 in logarithm below that top, under half way. The code goes from 1 part to 4. That follows point 3 and breaks line 47. Either the condition or the sentence has to change. If the behaviour is wanted, line 47 could say "except the new top of point 3".
- **L4 and L5**, above.

**Cases asked about:**

| Case | Covered? |
|---|---|
| Fund born late | Yes: top since birth, 157 closes |
| Fund that closes | Partly (M4, L6) |
| Month of five weeks | Yes: "since the last decision", and tested with months of 4 and 5 weeks |
| Ties | Not in the text (L5) |
| New top while holding | Covered with 1 part, but contradictory (M1); with 3 or 4 parts nothing special happens, which is consistent |

The code that turns real daily prices into weekly closes, monthly decisions and opens does not exist yet. The later card needs it, with tests for M4 and L4.

## 2. Information later than its decision

- **Rule and exam:** I found no use of later prices. The normal move, the top, the low, the groups and the weights use closes up to the decision. An error that used the normal move of the next month was caught by the tests.
- **"Still trades after that day"** is a small look at the future. It only matters in the last week of a fund. It should be written as "it can still be traded at the next open, as known that day".
- **The value of the Russian fund** comes from a document written later. The text says so openly, which is acceptable.

## 3. The exam twin

- **Same as 4.1:** yes. The groups, the 12 decisions, "counts as fallen if in both", and V / √12 all match.
- **Weights:** correct.
- **Error:** correct as Newey and West with 6 lags. Months without the two groups keep their place in time. The factor m / (m − 1) is harmless.
- **Minimum of months:** coded as written (60 or more). It counts months, not separate episodes. A few long episodes can fill 60 months, and the text could say so.

**Bias.** In my worlds the average t was near zero or negative, so I saw no clear push in favour of the first group. The problem in H1 is different: the error is too small, so t is too spread out (standard deviation about 1.3 to 1.4, not 1). In worlds where a region does well or badly for years, the bias is strongly **against** the idea.

## 4. The worlds of S2, and what is missing

The numbers match the text: 88 cases, 70 without and 18 with a slingshot, 49 funds with their dates, and the crises. The exceptions are M3 and L8.

**H1, measured.** In `uneven`, each crisis draws again which markets are hit. In my world the draw (0 to 2 times the usual) is made **once per market**, and each market keeps the same long-run mean, so the ones hit harder earn more in calm times. This is plausible: some countries fall more in every world crisis. All rows have long crises, 4,000 worlds each and their own seed. Shares in %, upper end of the 95 % interval in brackets.

| Mean Sharpe ratio | t > 1.645 | t > 1.960 | t > 2.326 | Exam and above always held (1.645) | Exam and open door (1.645) |
|---|---|---|---|---|---|
| 0.0 | 7.7 (8.6) | 4.6 (5.3) | 2.3 (2.8) | 5.5 (6.2) | 0.1 (0.3) |
| 0.3 | **10.5 (11.5)** | 6.9 (7.7) | 3.8 (4.4) | 8.2 (9.0) | 2.2 (2.8) |
| 0.6 | **12.5 (13.6)** | 8.6 (9.5) | 5.3 (6.0) | 9.1 (10.1) | 4.9 (5.6) |
| 1.2 | **10.5 (11.5)** | 7.0 (7.9) | 4.2 (4.9) | 5.8 (6.5) | 3.9 (4.6) |

A separate first run with mean 0.3 (1,000 worlds, another seed) gave 10.4 (12.4).

**Consequence:** by the rule of S4, this world would move the line from 1.645 to 1.960. The sentence "the line of 1.645 is expected to stay" would no longer hold. The mean of 0.9 was not measured.

**What it costs:** I repeated two good cases with the study code (2,000 worlds each, root seed 1).

| Good case, long crises, push of 20 % | t > 1.645 | t > 1.960 |
|---|---|---|
| `equal`, more if it fell more | 45.7 | 37.5 |
| `unequal`, more if it fell more | 9.7 | 7.3 |

**Other worlds without a slingshot, measured (none goes over 10 % at 1.645):**

| World | Worlds | t > 1.645 | t < −1.645 |
|---|---|---|---|
| My version of `uneven`, mean 0 | 1,000 | 6.6 (8.3) | 6.9 |
| Same, crises of 52 weeks | 1,000 | 7.2 (9.0) | 7.3 |
| Same, crises of 78 weeks | 1,000 | 6.6 (8.3) | 9.5 |
| Crises by region (4 regions) | 1,000 | 6.3 (8.0) | 10.8 |
| Always the same markets hit, with a common rebound of half the fall | 1,000 | 6.4 (8.1) | 6.6 |
| Always the same markets hit, and paid with a higher mean | 1,000 | 7.6 (9.4) | 21.8 |
| Same, milder (0.5 to 1.5 times, mean 0.6) | 1,000 | 6.4 (8.1) | 16.8 |
| Always the same markets hit, milder (0.5 to 1.5 times), mean 0.3 | 2,000 | 7.1 (8.3) | 6.9 |
| Always the same markets hit, short crises | 2,000 | 8.0 (9.2) | 7.6 |
| Regions with good and bad years (4 on average) | 1,000 | 1.8 (2.8) | 45.2 |

The last row belongs in "Limits": if regions do well or badly for years, the exam will usually point against the idea.

## 5. Random timing (H2), measured

I used rules with **no skill at all**, which hold each living fund at random. In a fair test about 5 % of them reach percentile 95. Each figure uses 800 worlds without crises.

| Mean Sharpe ratio | Funds with their real lives, dead ones as cash (rule 4.3) | All funds alive the whole time | Real lives, weight of the dead ones shared among the living ones that the shifted account holds |
|---|---|---|---|
| 0.6 | **16.8 %** | 5.1 % | 6.0 % |
| 1.2 | **24.8 %** | 5.5 % | 6.4 % |

So the percentile condition of the open door is much weaker for this rule than the protocol thinks. The exam is not affected, but "exam and open door" is, and so are the open-door figures of S6. The third column shows that a simple repair works almost completely. Any version chosen changes PF7.2, so it needs a protocol version.

## 6. S4 and S6

- **S4 is mechanical.** The three lines, their order, the 10 %, "all the worlds" and "if none, it does not run" leave no room for choice. The code does the same. What remains open is **which worlds** are in the list, so H1 must be decided before the run and not after it. Also fix L1.
- **S4.4** (the run may end after the 2-3 prices are opened) is acceptable, because the line uses no real price. The list of worlds must be final in Git before that.
- **S6 is a fair account, as far as I can check.** Repeating its worst case (2,000 worlds, root seed 1) gave exactly the published 6.8 %, 3.7 → 3.5 % in that same case at 1.960 (the 3.7 is the worst of all cases), and 4.4 % with "above always held". The good cases gave 45.7 % and 9.7 %, against its 46 % and 10 %. The earlier pilots are outside the repository and cannot be checked. It admits the weak side of `unequal` and the failure of `deeper`.

## 7. Protocol, plan and amendments

- **Consistent with them:** it does not run in this phase (B1), long only, no debt, no price after 2025-11-30, one trial, forward only, and not in a team and alone.
- **Needs a fix:** M2 and H2. Section 4.3 should say that a protocol version is needed first, for partial tickets and for random timing with funds that are born and die.
- **Should be mentioned:** PF13 asks every candidate to go through the filter of published evidence, and this idea did not come from the search of M4. The rule lists a later plan, a data audit, a card and a yes, but not the filter.
- **Security and language:** no keys, no data files, English everywhere, no local paths.
- **Costs:** 0.34 % per side, also ×2, as PF5. Taxes and currency are for the card.

## 8. Planted errors

The clean copy passed first (30 tests). I planted **74**: 31 in the rule, 15 in the exam and 28 in the study and its runner. **57 were caught and 17 got through.**

**Real gaps in the tests (10):**

1. The birth date of a fund changed by ten years (EZA).
2. A fund replaced by another symbol (EPI by INP).
3. More than 60 months asked, instead of 60 or more.
4. `depth` taken from today's fall instead of that of its last calm (only for information).
5. The slingshot wakes after a fixed time, whatever the length of the fall.
6. The slingshot wakes between 0.25 and 3 times the length, instead of 1.5.
7. In a crisis, the most tied markets of `loads` become less tied (0.80 instead of up to 0.90).
8. The table shows "exam and door" in the column "exam and beats".
9. The smoke run uses the seed of the full run.
10. `twin` ignores the number of periods in a year (it changes `gap`, not t).

**No practical effect, or almost none (7):** the top moves with an equal close; "fell" strictly above 1.0; half way strictly above; buying exactly at half way; the closes since the last decision include that decision; the ladder allowed to go down (I found no realistic path in which it would); and the first weeks of the common volatility.

## 9. What to change now, and what can wait

**Before it is frozen (and before the 2-3 prices are opened):**

1. **H1:** add the world in which the same markets are always hit harder, with its means, to S2 and to the code. Then S4 chooses the line. Update S6 to say that this review measured it.
2. **H2:** choose a random timing that does not leave dead weight in cash, or state that 4.3 waits for a protocol version. Measure the open door again with it.
3. **M1:** make point 3 and line 47 agree.
4. **M2:** say in 4.3 that section 14 does not cover this rule yet.
5. **M3:** correct the text of `loads`, or make the crisis hit according to the tie.
6. **M4, L4, L5, L6:** one short sentence each.
7. **M5:** put the rule, the design and the code in the seal list.
8. **M6:** tests for the ten gaps, above all the funds, the 60 months and the waking time.

**Can wait for the card or the next version:** L1 (before any real use), L2, L3, L7 to L11, and the code that prepares real prices.

## What looks good

- The rule is short, ordered, and tested against a second slow version.
- The exam cancels what moves all markets alike.
- The decision was written before the run.
- The limits are honest: a small slingshot is rarely seen, and "not passed" does not mean that it does not exist.
- The cases are saved before the tables, so the single run would not be lost.

## What I measured and what I did not

- **Measured:** every figure in sections 4 and 5, the repeats in section 6, and the 74 planted errors. The worlds with 1,000 give rough figures; H1 rests on 16,000.
- **Time of the study:** 100 worlds took 8 seconds in one process, so 880,000 worlds with 4 workers would take about 5 hours. This is an extrapolation. The machine was shared, and later runs were up to three times slower.
- **Not checked:** the 88 cases together, the pilots outside the repository, the dates of the funds against their original sources (only against the inventory), and any real price.
