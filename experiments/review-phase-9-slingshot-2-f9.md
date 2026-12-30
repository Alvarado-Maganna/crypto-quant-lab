# Check of version 2 of the slingshot (commit 4114c6b70e2223f2870ace52b55eb8e631e05ba6 against 6b5e4f1587a99ca809dbd7ec56fd73571de72a7c)

**Verdict: the code can run as it is. Before the single run, change the text of the design (N1 and N2 below).** There is no STOP and no HIGH finding.

- H1, H2 and M1 are repaired in the code, and I checked each repair.
- Every pilot figure of S6 that I repeated came out the same.
- The main open point is not an error in the code. The choice between a limit of 10 % and one of 15 % very probably decides the line of the exam, and the text does not say so.

No real price was read, the full study was not started, and no repository file was changed. "Measured" means that I ran it myself, with invented data, in a temporary copy. I checked that `src` was imported from that copy. The clean copy passed the 37 tests before and after the planted errors.

## New findings

| # | Level | Where | In one sentence |
|---|---|---|---|
| N1 | MEDIUM | `experiments/phase-9-slingshot-design.md:34`, `:71`, `:74` | The design says that the 15 % is not used here, but not that with 15 % the pilot would leave the line at 1.645 (worst upper end 14.7), so the reader cannot see that this choice decides the result. |
| N2 | MEDIUM | `experiments/phase-9-slingshot-design.md:37`; `experiments/phase-9-slingshot-rule.md:3` | S4.4 only speaks of the prices of 2-3, but the sealed list already in `origin/main` says that 2-3 waits and that 6-12 and 2-7 run, so the prices that will be opened and that share funds with this rule are those of 2-7. |
| N3 | MEDIUM | `tests/test_slingshot_bar.py:34-41` | The test of the cases counts them but does not look at their names: I replaced the whole world `always` by `equal`, which removes the hardest world and could soften the line, and all the tests passed. |
| N4 | LOW | `tests/test_slingshot_bar.py:328-356`, `src/slingshot_bar.py:187` | Nothing checks that `grade` gives the right table of living funds to the new random timing, so the repair of H2 could be undone there without any warning. |
| N5 | LOW | `src/slingshot.py:143` | `twin` still uses 1.645 if nobody gives it a line, and the line will probably be 1.960, so a forgotten argument would make the exam easier in silence. |
| N6 | LOW | `experiments/phase-9-slingshot-rule.md:64` | The text gives the old error of random timing (17 to 25 %) but not the new one, which is about 5 to 6 % for ordinary rules and up to 8.8 % for rules that hold few funds. |
| N7 | LOW | `experiments/phase-9-slingshot-rule.md:64` | It does not say that the costs move with the table and do not change when weight is shared out; only the docstring says it. |
| N8 | LOW | `experiments/phase-9-slingshot-design.md:8` | "(C41)" is still there and is not defined anywhere in the repository. |
| N9 | LOW | `experiments/phase-9-slingshot-design.md:34` | "In the branch of the list" is out of date: that branch is now merged into `origin/main`, and this branch does not have it yet. |

**More about N1.** Amendment 5, in `origin/main`, raised the limit of the open door to 15 % for the four ideas of the list and kept 10 % for "indications". It also says that it wins over `phase-9-fallen-design.md`, the file that the design cites for its 10 %. Keeping 10 % is the stricter choice, and I see nothing wrong with it. But the owner should confirm it for this exam, in writing and before the run. One sentence is enough: "with 15 % the pilot would leave 1.645; the owner keeps 10 %".

## The earlier findings

| # | State | In one sentence |
|---|---|---|
| H1 | Solved | `always` is in the list with its five means, for long and short crises, and it is the world that decides. |
| H2 | Solved for the study, left for later in the protocol | The weight of dead funds is now shared among the living ones held; the protocol version that must accept this is still to be written, and the text says so. |
| M1 | Solved | A new top is no longer enough; the code, the second slow version and a new test agree with the text. |
| M2 | Solved | Section 4.3 says plainly that the open door does not cover this rule and that it cannot go to paper until a new version does. |
| M3 | Solved | The text now says that a crisis takes the same from all of them, on average, which is what the code does. |
| M4 | Solved in the text, left for later in the code | The preparation of real prices must mark such a fund as closed, and that code does not exist yet. |
| M5 | Left for later | The files are still not in the seal list; the text says that they enter with its next change and that the commit is the reference until then. |
| M6 | Solved | The ten gaps of the first review are now caught; I planted all ten again. |
| L1 | Partly | `twin` accepts the line, but 1.645 is still the default (N5). |
| L2 | Solved | The reason why the nine funds are out is given. |
| L3 | Solved | XLRE and XLC are among the known gaps. |
| L4 | Solved | A week ends at its last trading day, a Thursday if Friday is a holiday. |
| L5 | Solved | With two equal closes, the first one counts, as in the code. |
| L6 | Solved | The final value is written in the month in which trading stopped. |
| L7 | Partly | "C45" is gone and the source of the 10 % is named, but "C41" stays (N8). |
| L8 | Solved | The versions used and the wait of 4 weeks are written. |
| L9 | Solved | The good cases are shown for the three lines. |
| L10 | Solved | The text says that the 12 decisions count even if the market crashes in between. |
| L11 | Solved | The text says that 60 periods are 4.6 years and that the count comes out slightly high. |

## Does `always` do what its text says?

**Yes.** I measured 600 worlds with long crises and a mean of 0.6, and grouped the markets by how hard they are hit:

| Hit, times the usual | Return in a crisis, % a year | Return the rest of the time | Whole life |
|---|---|---|---|
| 0 to 0.5 | -13.9 | 15.1 | 12.9 |
| 0.5 to 1 | -50.2 | 18.1 | 12.9 |
| 1 to 1.5 | -85.7 | 21.0 | 12.9 |
| 1.5 to 2 | -120.9 | 24.2 | 13.0 |

The expected value for the whole life is 12.8. So the ones hit harder earn more in calm times, and the long-run mean is the same for all.

**Against the pilot of S6.** Root seed 1, 2,000 worlds per case, exam passed in %, upper end in brackets:

| `always`, long crises | t > 1.645 | t > 1.960 | t > 2.326 |
|---|---|---|---|
| Mean 0 | 7.9 (9.2) | 4.8 (5.8) | 2.2 (2.9) |
| Mean 0.3 | 10.1 (11.4) | 7.0 (8.1) | 3.8 (4.7) |
| Mean 0.6 | **13.1 (14.7)** | 8.2 (9.5) | 5.0 (6.0) |
| Mean 0.9 | 13.1 (14.6) | **9.4 (10.7)** | **6.3 (7.4)** |
| Mean 1.2 | 10.8 (12.2) | 7.3 (8.5) | 3.9 (4.8) |

The three worst figures are those of S6. The rows "exam and above always held" (9.4, 5.8 and 3.8) and "exam and open door" (4.7, 3.5 and 2.3) also match.

**Which line to expect.** I ran the mean of 0.9 again with other seeds and 10,000 worlds:

| Mean 0.9, 10,000 worlds | t > 1.645 | t > 1.960 | t > 2.326 |
|---|---|---|---|
| Exam | 12.7 (13.4) | 8.7 (9.3) | 5.4 (5.9) |

So 1.960 is the most likely line. This is only one case and not the seed of the study: the single run decides.

## Does the new random timing do what 4.3 says?

**Yes.** The code gives the weight of the dead funds to the living ones that the shifted account holds, in proportion, and to cash if there are none.

How often a rule reaches percentile 95. All the funds have their real lives. There are 1,200 worlds per cell, with the 95 % interval in brackets. A fair test gives about 5 %.

| Rule without skill | Sharpe 0.6, no crises | Sharpe 1.2, no crises | Sharpe 0.6, long crises | Sharpe 1.2, long crises |
|---|---|---|---|---|
| Holds half of the funds at random | 5.3 (4.2-6.8) | 5.7 (4.5-7.1) | 4.9 (3.8-6.3) | 6.0 (4.8-7.5) |
| The same, with the old timing | 15.8 (13.9-18.0) | 22.4 (20.1-24.9) | 14.8 (12.9-16.9) | 17.7 (15.6-19.9) |
| Quarters of a ticket at random | 5.3 (4.2-6.8) | 6.3 (5.1-7.9) | 6.4 (5.2-7.9) | 6.2 (5.0-7.8) |
| Few funds at a time (11 % of the money) | 6.2 (4.9-7.7) | **8.8 (7.3-10.5)** | 7.2 (5.9-8.9) | 7.7 (6.3-9.3) |
| The slingshot itself, in worlds where it does not exist | 9.4 (7.9-11.2) | 9.3 (7.8-11.1) | 25.8 (23.4-28.3) | 31.6 (29.0-34.3) |

- **The repair works.** The large bias is gone. A smaller one stays when few funds are held; I did not study its cause.
- **The last row is not a failure of the repair.** The slingshot chooses by past prices, so it is not a random rule. With long crises, leaving when a floor breaks avoids part of the fall. S1 says this, and it is why the exam exists.
- **For later:** the protocol version must measure this with rules that hold few funds, not only half of them.

## Is S4 mechanical, and is S6 fair?

**S4: yes.** The three lines, their order, the 10 %, "all the worlds" and "if none, it does not run" leave no choice after the run. The code does the same. The list of worlds is now fixed in Git, which was the open point of the first review.

**S6: yes, with the gap of N1.** I repeated these cases with 2,000 worlds each, and all match:

| Case, root seed 1 | t > 1.645 | t > 1.960 | t > 2.326 | Open door alone |
|---|---|---|---|---|
| `uneven`, long crises, mean 0 (worst of the other worlds) | 6.8 (8.0) | 3.5 | 1.4 | 3.1 |
| `equal`, long crises, push of 20 % | 45.7 | 37.5 | 28.6 | 59.9 |
| `equal`, short crises, push of 20 % | 42.3 | 35.2 | 27.4 | 53.1 |
| `always`, long crises, push of 20 % | 46.1 | 37.9 | 29.1 | 66.3 |
| `unequal`, long crises, push of 20 % | 9.7 | 7.3 | 4.5 | 62.9 |
| `equal`, long crises, push of 10 % | 23.7 | 16.5 | 10.0 | 37.4 |

**Point 8 is fair.** "Exam and open door" has a worst upper end of 5.7 % at 1.645, so asking the 10 % only of that would leave the line at 1.645. The text says that this was seen after the pilot, that it would make the exam easier, and that it is not done. The same honesty is missing for the 15 % (N1).

## Did the changes bring new errors?

- **In the code, none that I found.** The new cases are at the end of the list, so the earlier ones keep their number and their seed. The counts of the text are correct: 101 cases, 80 without a slingshot and 21 with it.
- **In the text:** N1, N2, N8 and N9.
- **With `origin/main`:** a trial merge gave no conflicts. The seal check of this branch gave 136 entries and 0 problems. I did not run the tests on the merged version.

**Planted errors: 31, of which 19 were caught and 12 got through.**

Caught:

1. A new top is enough again.
2. The line of `twin` is ignored.
3. `always` draws again in each crisis.
4. `always` is not paid in calm times.
5. The hits of `always` go from 0.5 to 1.5.
6. Dead weight stays in cash.
7. Dead weight is shared among all the living funds.
8. Random timing has one shift less.
9. PGAL closes a week earlier.
10. The ten gaps of the first review (ten errors).

Got through:

| Error | Does it matter? |
|---|---|
| The whole world `always` replaced by `equal` | Yes (N3) |
| `always` with short crises replaced by `uneven` | Yes (N3) |
| The good cases of `always` replaced by `equal` | Yes (N3) |
| `always` only with the mean of 0.3 | Yes (N3) |
| `always` without extra volatility in a crisis | Yes, a little |
| `always` with the same draw for all the worlds of a block | Yes: the worlds would not be independent |
| `grade` treats all the funds as alive | Yes (N4) |
| `grade` takes the living funds of other worlds | Little today: in this study all the worlds share the same lives |
| Random timing with costs that do not move | A little |
| EPI replaced by INP with the date of INP | A little: the test accepts any symbol of the inventory |
| The slingshot without its wait of 4 weeks | Almost nothing |
| Ties count as "below" in the percentile | Nothing |

None of these errors is in the code today. They show what the tests would not see if someone changed it.

## What must change before the study runs once

1. **N1:** the owner confirms the 10 % in writing, and the design says what 15 % would do.
2. **N2:** S4.4 names 2-7, and the texts say that 2-3 waits.

**Advisable at the same time:** one line in the tests that fixes the full list of cases (N3), and one that checks the table of living funds in `grade` (N4). They do not change any result.

**Can wait for the card:** M4 and M5, N5 to N9, the protocol version of 4.3, the filter of PF13, and the code that prepares real prices.

## What looks good

- The hardest world went into the list although it makes the exam harder.
- The version, what changed and why are written, and no real price was opened in between.
- The rule says without excuses that it cannot go to paper today.
- The pilot can be repeated exactly.
- No keys, data files or local paths in the changes, and everything is in English. Costs are still 0.34 % per side.

## What I measured and what I did not

- **Measured:** the groups of `always` (600 worlds); eleven cases of the pilot (2,000 worlds each); the mean of 0.9 with other seeds (10,000 worlds); random timing (4,800 worlds, 1,200 per cell); and 31 planted errors.
- **Time:** 100 worlds took about 20 seconds per process with four processes on a busy machine, against 8 in the first review. The full run has 1,010,000 worlds, so with 4 workers it would take between 6 and 14 hours. This is an extrapolation.
- **Not checked:** the other 90 cases of the pilot (so not the 40.0 % of the open door alone, nor the 74 to 100 % with 60 months), the pilots outside the repository, the dates of the funds against their original sources, and any real price.
