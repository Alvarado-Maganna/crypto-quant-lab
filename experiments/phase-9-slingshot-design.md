# Phase 9: can the exam of the slingshot be fooled, and does it see a real one? (synthetic data only)

Version 3, written on 2026-12-29 after two reviews and before its run. The code is that of version 2, already reviewed. **0 trials** (protocol 5.1): invented markets, no real price, no verdict on any strategy, no evidence of an edge. It gives no permission to run anything on real data.
Rule and exam: `phase-9-slingshot-rule.md` and `src/slingshot.py`. Study: `src/slingshot_bar.py`; runner: `scripts/run_slingshot_bar.py`; tests: `tests/test_slingshot.py`, `tests/test_slingshot_bar.py`.

## S1. Question

Without any slingshot, the open door lets this rule through far too often in worlds with crises: leaving when a floor breaks avoids a piece of a long crisis. So the rule has an exam of its own idea, fallen and quiet against only quiet. Two numbers are needed: how often it passes when there is no slingshot, and how often when there is one.

## S2. Markets

Weekly returns from March 1996 to November 2025. The only real thing is the calendar: each world has the 49 funds with their dates of birth and closing. A month is 4 weeks. Volatility 18 % a year, correlation 0.7, Student t with 5 degrees of freedom with extreme weeks for all at once, and a common volatility that goes up and down (weekly memory 0.97). Cash at 2 % a year. All of it ASSUMED.

**Seven worlds without a slingshot,** each with mean Sharpe ratios of 0, 0.3, 0.6, 0.9 and 1.2:

- `equal`: markets alike. `vols`: volatilities from 9 to 27 %. `own`: each market has its own quiet and nervous times.
- `unequal`: some markets always pay more (deviation of 0.2 in the yearly Sharpe ratio).
- `loads`: some are more tied to the rest (0.35 to 0.90) and are paid for it. A crisis takes the same from all of them, on average.
- `uneven`: each crisis hits each market between 0 and 2 times the usual. Only with crises.
- `always`: the same, but drawn once: the same markets are hit harder in every crisis, and earn more the rest of the time, so the long-run mean of all is the same. Only with crises. The first review found it, and it is the hardest one.

**Crises:** none; long (26 weeks, about -36 %, that of M1) in the seven worlds; short (6 weeks, about -30 %) in `equal`, `loads`, `uneven` and `always`. One every six years or so, with 1.5 times the volatility and correlation 0.8. The other weeks pay what is missing, so the long-run mean does not change.

**Worlds with a slingshot:** a market that falls 1.0 × V or more wakes up between 0.25 and 1.5 times the length of the fall after its low (4 weeks at least), quiet or not, and rises 10, 20 or 40 % a year more during two years; the same for all, or less if it fell less than 2 × V. It does not depend on what the rule sees. Mean of 0.3; `equal` with none, long and short crises, and `unequal` and `always` with long ones. With short crises, and in `unequal` and `always`, only the version "less if it fell less".

101 cases: 80 without a slingshot and 21 with it.

## S3. What is measured

The rule decides every 4 weeks and trades at that close, with 0.34 % per side on the changes of the target weights. For each world: the exam; whether its Sharpe ratio is above that of the same funds always held; and the open door (OD2: DSR >= 0.50 with N = 40, percentile >= 95, and the rest). Random timing is that of 4.3 of the rule. The door is measured for information: it does not cover this rule yet. "A year" in the exam is 13 periods. The 60 months of the exam are here 60 periods of 4 weeks, 4.6 years and not 5, so "there are 60" comes out slightly high.

## S4. The decision, written before the run

1. The line of the exam is the first of **1.645, 1.960 and 2.326** (5, 2.5 and 1 %) whose worst case without a slingshot has an upper end of the 95 % interval (Wilson) of **10 % or less**, over all the worlds. It is the limit that the owner chose on 2026-12-28 for the rules that buy what fell (`phase-9-fallen-design.md`). On 2026-12-29 he raised it to 15 % for the open door of the four ideas of the list (`phase-9-amendment-5.md`; both files are in `main`). **It is not used here, and that choice very probably decides the line:** with 15 % the pilot would leave 1.645 (worst upper end, 14.7); with 10 % it goes to 1.960 or 2.326. The owner keeps 10 % for this exam, after seeing those figures and before the run.
2. If none does, the slingshot does not run with this exam. It waits, with its history unspent.
3. The good worlds decide nothing. Nothing of the rule changes for any result.
4. The line needs no real price, so this run may end after the prices of 2-7 are opened. What must be in Git before that is this text, the rule and the code.

## S5. Size

10,000 worlds per case, in blocks of 50. Root seed 20261230: `SeedSequence([root, case, block])`. Smoke runs use root seed 1. One run. `cases.json` is written first.

## S6. What the author had already seen

Everything below is outside the repository, with other seeds and not reviewed.

1. **The earlier pilots of 2026-12-28** (24 markets with 30 full years) led the owner to the entry from 1.0 × V with a full ticket, to asking for the two things, and to more markets.
2. **The exam changed today, before any real price.** It used the volatility of the whole history, the future included; now it uses that of the decision. Months with few markets now weigh less: with a slingshot of 20 % and long crises, from about 34 to 53 % recognized (3,000 worlds, before point 3), with no more false passes. The real dates of the funds came in.
3. **The error of the exam was too small when crises are uneven,** because a market that is hit stays hit for months: in 2,000 worlds, t was above 1.645 in 9 to 10 % and below -1.645 in 9 %. The memory of 6 months comes from the half year of a crisis; lags of 3, 6, 9 and 12 were seen, and 6 is not the one that recognizes most. It costs 4 to 5 points of good ones.
4. **An idea that did not help:** asking both groups for exactly the same calm, without the 26 weeks after the low. Same false passes, fewer good ones. It is not used.
5. **Two details of the rule were measured and hardly matter** (3,000 worlds): not buying what is already half way up leaves less money in the market (from 63 to 54 %) and the same recognition; leaving with any weekly close below the exit instead of only that of the decision changes 0 to 6 points of the door, for the better (with the random timing of version 1). They were chosen because they follow the words of the hypothesis and of the rule. Adding the 9 funds left out does not raise the recognition (50 against 53 %, inside the noise).
6. **The first review of this study** (`review-phase-9-slingshot-f9.md`) measured `always` and found 10.5 to 12.5 % above 1.645 in three of its means (4,000 worlds each). It is in the list because it is plausible, and it can only make the line harder.
7. **Pilot of this code,** version 2, root seed 1, 2,000 worlds per case:

   | Without a slingshot, worst of the 80 cases, in % (upper end) | t > 1.645 | t > 1.960 | t > 2.326 |
   |---|---|---|---|
   | Exam | 13.1 (14.7) | 9.4 (10.7) | 6.3 (7.4) |
   | Exam and above always held | 9.4 (10.8) | 5.8 (6.9) | 3.8 (4.7) |
   | Exam and open door | 4.7 (5.7) | 3.5 (4.3) | 2.3 (3.1) |

   All of them in `always` with long crises. The open door alone reaches 40.0 %. The worst of the other worlds is still 6.8 (8.0) with 1.645.

   | With a slingshot of 20 % a year, passed in % | Exam, 1.645 | 1.960 | 2.326 | Open door alone | Exam 1.960 and open door |
   |---|---|---|---|---|---|
   | `equal`, no crises | 63 to 65 | 56 to 57 | 47 | 65 to 77 | 40 to 44 |
   | `equal`, long crises | 42 to 46 | 34 to 37 | 26 to 29 | 60 to 66 | 25 |
   | `equal`, short crises | 42 | 35 | 27 | 53 | 21 |
   | `always`, long crises | 46 | 38 | 29 | 66 | 28 |
   | `unequal`, long crises | 10 | 7 | 5 | 63 | 5 |

   So the line will most likely be 1.960 or 2.326, and it may be close: in the pilot the worst upper end at 1.960 is 10.7. The second review ran the mean of 0.9 with other seeds and 10,000 worlds: 8.7 (9.3) at 1.960. The run decides, with S4 as it is.
   In the worlds where a deeper fall does give more, `deeper` came out above 0 in 20 to 35 % of them in `equal`, 6 to 10 % in `unequal` and 32 to 51 % in `always`.
   Without a slingshot, 60 months with the two groups are there in 74 to 100 % of the worlds.
8. **Known and kept:** S4 asks the 10 % of the exam alone. Asking it only of "exam and open door", which is what opens paper, would leave the line at 1.645. That was seen after the pilot and would make the exam easier, so it is not done.

## Limits

- **`unequal` is the weak side.** If some markets pay more for ever, the fallen are more often the worse ones, and the exam misses most slingshots (with 20 % and long crises, 10 % recognized against 46 % in `equal`). It errs against the idea, not in favour.
- **Regions with good and bad years** also turn the exam against the idea: in 1,000 worlds of the first review it passed 2 % of the time without a slingshot, and it was below -1.645 in 45 %.
- **A risk that is paid looks like skill.** In `always`, the markets that fall more in a crisis earn more the rest of the time. With few crises in the history, the exam can take that pay for a slingshot.
- A push of 10 % a year is recognized about 1 time in 4 with 1.645, 1 in 6 with 1.960 and 1 in 10 with 2.326, with long crises. "Not passed" says little about a small slingshot.
- A rebound after a fall **without** any calm also passes: the exam compares fallen with not fallen, not quiet with restless.
- Extra gains that last, chosen by past losses, are not in any world without a slingshot, because that is the slingshot.
- Months of 4 weeks; trades at the close; no drift of the weights inside a month; no gap when Russia stops. Real markets have regions, currencies and wars. The worst invented world may not be the worst real one.
- Written and piloted by a language model.
