# Review of the study of rules with shorts or debt, before its run

Reviewed at commit `53164687e50980adaf9bc1b9dbc2e7d93f229c10`, branch `feat/phase-9-short-bar`. Paths are relative to the repository.
I used invented data only, no web, and changed no repository file (`git status` is clean at the end). Seeds: my own, plus root seed 1. I never used 20261230.

**Verdict: request changes. No STOP.**
- The code does what the design says, and my independent calculation agrees with it.
- The problems are in what the design claims to cover. Three of its answers do not hold for ideas it names (H1, H2, H3).
- The tests leave several fixed numbers of the study unguarded (M1). The study runs once, so fix these first.

## Blocking issues (fix before the run)

**H1 (high). The proposed "month with a change" leaves 6-9, 6-10 and probably 6-11 with no grade.**
- **Place:** `experiments/phase-9-short-design.md`, V3 (last bullet) and V2 (row "tilt"). G8 of `experiments/phase-9-amendment-4.md` asks the study to solve exactly this.
- **Why:** those sheets move the weight a little each month, over a range of 1.00. The proposed rule counts only moves of 0.25 or more.
- **Measured:** I simulated slow signals (assumed monthly memory 0.99; for 6-10, the average of 0.99 and 0.92). The median was **0 months** with a change in 225 and in 360 months, and no world reached 30. Counting the move since the last counted change gives a median of 4 to 11, still short.
- The study cannot show this, because its "tilt" jumps between 50 and 150 %.
- The text is also ambiguous: "moves by 0.25" does not say compared with what.
- **Fix:**
  1. Write "compared with the target weight of the month before".
  2. Either say that 6-9, 6-10 and 6-11 are expected to wait for "no grade", or propose another sample condition for rules that only change size.
  3. Add a kind "slow tilt" with a continuous weight, without skill and good, that uses that condition.
  4. Remove these ideas from the "tilt" row if the kind is not added.

**H2 (high). The good "neutral" rule is not a carry rule, so its recognition does not apply to 5-1 to 5-4.**
- **Place:** V2 (row "neutral", and "Good"); `src/short_bar.py`, lines 32 and 76-78.
- **Why:** in the study, every market has the same long-run mean, and skill means knowing changing seasons. A carry rule can earn because some markets pay more for years. Random timing (PF7) moves the whole table in time, so it treats a lasting premium as no skill.
- **Measured** (4,000 worlds, N = 34, DSR >= 0.50), with a premium fixed in each market and a net Sharpe ratio of 0.78:

| World | Passes without the percentile | Percentile >= 95 | Percentile >= 97.5 |
|---|---|---|---|
| Fixed premium, 19 years | 70 % | **5.7 %** | **3.5 %** |
| Fixed premium, 30 years | 82 % | 5.7 % | 3.4 % |
| Good "neutral" of the study, Sharpe about 0.40 | not measured | 34.0 % | 34.0 % |

- With a fixed premium, a rule twice as good is recognized about as often as one without timing skill.
- **Fix:** add good cases for "neutral" (and preferably "trend") with a fixed premium per market, set to about 0.40 net. Report them. Say in writing, before the run, whether they enter V5. Add to Limits: "Random timing rewards only changes in time; a lasting premium between markets is not recognized." The protocol version must decide whether PF7 suits these ideas.

**H3 (high). Cash is the wrong reference for 1-9.**
- **Place:** V2, row "trend", "in part 1-9".
- **Why:** 1-9 is 80 % in a 60/40 of stocks and bonds and 20 % in trend. It beats cash just by holding stocks and bonds.
- **Measured** with 80 % always held (market Sharpe 0.6 to 0.9) and 20 % in a random trend rule: 97.6 to 99.9 % met every condition except DSR and percentile, and 67 to 94 % also passed the DSR. Only the percentile stopped them: 4.4 to 5.6 % passed with 95, and 2.5 to 3.3 % with 97.5.
- **Fix:** take 1-9 out of the row and write that its reference is the 60/40 always held. Or add that kind with that reference.

**M1 (medium). The tests do not protect several fixed numbers of the design.**
- **Place:** `tests/test_short_bar.py`. The full list is in point 6.
- **Fix:** add these tests.
  1. The constants of the design in one literal check: `KINDS`, `YEARS`, `LIMIT`, `TRIALS`, `DOORS`, `ROOT_SEED`, `N_WORLDS`, the default years, noise and N of `recognized`, and the length and content of `cells()` (140 cases, no price signal in crisis).
  2. Crisis worlds: volatility and correlation measured in crisis months. Fat worlds: kurtosis well above 3. Correlation of "trend".
  3. `reference` for all five kinds.
  4. Ladder: "loses" and "half" by hand, good against bad, fat against crisis.
  5. `choose` with different counts by N, years and noise.
  6. The cells of `tables` against known counts.
  7. The runner: record the root and worlds passed, that `check_repo` is called, and that the ladder has both good and bad.
  8. `run_cell` at N = 26 with worlds between the DSR lines of N = 26 and N = 34.

## Point 1. Does the code do what the design says?

Yes for V1 to V7. I checked:
- worlds, warm-up, crisis mean and season signals; the price signal uses only the 12 months before the one it trades, so there is no look-ahead;
- the six-month hold, costs, borrowing fee and interest;
- every condition, the shifts with their costs, seeds and blocks, V5, V6 and the runner.

`grade` counts any change of weight, not the 0.25 rule. The design admits this, but it means the 0.25 rule is **proposed and never tested** (H1).

I repeated the pilot of V8 (root seed 1, 4,000 worlds, 140 cases) and got its figures:

| Door | Worst upper end | Good recognized | Value of V5 |
|---|---|---|---|
| 0.50, 90 | 11.46 % | 31.1 % | 20.6 |
| 0.50, 95 | 6.86 % | 30.1 % | 24.05 |
| 0.50, 97.5 | 4.44 % | 28.9 % | 25.11 |

It chooses (0.50, 97.5). The 16 tests pass.

## Point 2. Independent calculation

I wrote it with plain loops, my own world generator and SciPy moments.

**Same worlds graded twice** (1,680 worlds, all 140 cases; 201 reached the percentile):

| Item | Largest difference |
|---|---|
| Weights of the five kinds | 0 |
| Costs, interest and fees | 1.7e-18 |
| Sharpe ratio | 5.6e-17 |
| Percentile | 0 |
| Conditions of the grade and fall of 50 % | 0 mismatches |
| DSR at 3 levels and 3 N | 0 mismatches |

**My own worlds against the code** (1,500 mine, 4,000 of the code, 19 years, 24 cases):
- Sharpe ratio: largest difference 0.018.
- Fall of 50 %: up to 2.4 points.
- Share that passes: up to 2.6 points ("twice", crisis). This is about the size of the sampling noise.
- Good ones, fat noise: 0.395 to 0.397, and 0.448 for "twice". With crises, 0.36 to 0.43.

**Ladder of V6** (4,000 worlds each, 16 rows): margin levels are identical (55.6, 33.3 and 11.1 %). Shares differ by up to 2.0 points. Medians of the good strategy differ by up to 8 %.

## Point 3. Do the five kinds stand for their ideas?

| Kind | Fits | Does not fit, and what would change |
|---|---|---|
| timing | 5-5: about 2 changes of side a year, against 1.8 in the study | **5-6 and 5-7** also have months with no position. With such months, false passes stay under 0.8 %. **5-9** changes side about once every 2 years by its sheet: about 25 changes in 49 years, so it would probably miss the 30 months |
| tilt | None exactly | **6-9, 6-10, 6-11:** see H1. **8-5** goes from 0 to 150 %, not from 50 to 150 % |
| trend | 5-8, but its sides change about 4 times more slowly | **1-8:** the sheet estimates 3 times the money and 7.3 % a year in costs. The study has 1 time, 1.2 % a year and no interest. **1-9:** see H3 |
| neutral | Two sides of equal size | **5-1 to 5-4** weight by rank, and see H2. Turnover here is 8.5 sides a year. The sheets estimate 4.8 (5-1), 7.2 (5-2), 24 (5-3) and 12 (5-4). **4-7** is scaled to equal beta with debt (1.29 long, 0.86 short), which the study never charges |
| twice | 2-5 | The random and price signals use 12 months; the rule uses 6. A small difference |

**M2 (medium).** V2 presents these as "ideas that it stands for". **Fix:** add a column "what it does not cover" with the points above.

## Point 4. Are the references fair, and is a world missing?

**M3 (medium). The condition "Sharpe ratio above cash" never decides anything.** DSR >= 0.50 already needs a ratio over its error of 2.01 or more. So "trend" and "neutral" rest on the percentile alone. **Fix:** say so in V3.

**M4 (medium). Rules without skill that are mostly long are missing.** I tried 30 variants outside the study, with 6,000 or 10,000 worlds each. The worst, with DSR >= 0.50 and N = 26:

| World without skill | No percentile | >= 90 | >= 95 | >= 97.5 |
|---|---|---|---|---|
| Trend, 80 % long, mean 0.9, slow (0.04) | 98 % | 11.6 % | 6.9 % | 4.3 % |
| Trend, 70 % long, mean 0.9, very slow (0.02), 30 years | 96 % | 12.3 % | 7.0 % | 4.4 % |
| 80 % always held plus 20 % random trend, very slow | 93 % | 11.9 % | 7.3 % | 5.3 % |

- **No world I found lets more than 10 % through with percentile >= 95 or 97.5.** The likely choice survives. Percentile >= 90 fails more clearly than in the pilot.
- Negative market means, slow neutral signals and different means per market did not beat these.
- **Fix:** add the 80 % long case, with changes at 0.04, to the worlds without skill of "trend".

**M5 (medium). The 0.05 % of false passes of "neutral" comes from its costs, not from a strict grade.** Random neutral rules pay 2.9 % a year and end at a Sharpe ratio of about -0.50. **Fix:** say it next to the table, so nobody reads "neutral" as the safest kind.

For "timing", "tilt" and "twice", the market always held is a fair reference.

## Point 5. Is V5 mechanical?

**Yes.** `choose` leaves no judgement after the results. The tie rule and the case "none" are fixed.

**M6 (medium). Decisions that V5 leaves open and that should be written now:**
- Which kind and which reference each of the 16 ideas gets.
- What replaces PF8 (H1).
- Which N applies. The study covers 26 to 60. A new counter could open below 26, and the shared one (27 today) could pass 60. **Fix:** "below 26, 26 is used, as in OD1; above 60 false passes can only fall, and recognition was not measured".
- Whether one kind can be refused if the common door barely recognizes it.

**L1 (low).** V8 says that "either can win". By the tie rule, 95 wins only if it leads by 1 point or more. In the pilot it is 1.06 behind. **Fix:** say that 97.5 is the expected choice.

## Point 6. Planted errors

I planted 49 in temporary copies. The tests caught 25 and missed 24. Two of the missed ones change nothing in practice (percentile with "<=", and a repeated row in `choose`). **The other 22 are real gaps:**
- **Worlds (5):** correlation of "trend" at 0.5; crisis correlation ignored; crisis volatility ignored; fat tails removed; price signal used in crisis.
- **Grade (3):** reference of "tilt" set to cash; reference of "neutral" set to the basket; percentile skipped for worlds that pass only at N = 26.
- **Settings and choice (6):** limit of 12 %; 30 years turned into 20; another root seed; choice made at N = 26, on 30 years, or on crisis worlds.
- **Ladder and tables (5):** bad strategy given 0.40; "ends below the start" counting winners; fall of 30 % instead of 50 %; crisis ignored; columns of 19 and 30 years swapped.
- **Runner (3):** the smoke seed used in the full run; the repository check skipped; the ladder with only good strategies.

**Caught:** look-ahead, window shifted by one month, fees, interest, first purchase, costs x 2, best year, ruin, shifts, tie rule, margin level, six-month hold, crisis mean, and others.

## Non-blocking suggestions

- **M7 (medium), V6 against G8.** G8 asks what interest, borrowing costs, margin calls and jumps do to these ideas. V6 studies only one market held long. No short has a margin call, and the effect of fees is not shown separately. **Fix:** report the good ones with and without interest and fees, and add a short position to the ladder. Or list it in Limits.
- **L2 (low), V6.** Returns are in excess of cash, so "ends below the start" means "earned less than cash", and the median of 1,000 is not a balance. After a margin call the account goes on as if nothing had been sold. **Fix:** say both under the table.
- **L3 (low), Limits.** M1 said that the drift of weights and monthly rebalancing are ignored. This design does not, and with debt it matters more. **Fix:** add the sentence.
- **L4 (low), V2.** Good "timing" and "tilt" rules have about 35 months with a change on average, and "twice" about 33. Some good ones therefore fail only because of the minimum of 30. **Fix:** report that share.
- **L5 (low), `tables`.** The value that V5 maximizes is not printed. **Fix:** add one row per door with worst upper end, mean of the five kinds and value.

## What looks good

- No look-ahead, no leakage, no real data and no secrets. Costs, borrowing and interest are charged and move with the shifts.
- The candidates and the choice rule are written before the run, and V8 honestly tells what was seen and changed.
- The code is short and matches a separate calculation almost to the last digit.

## What I could not check

- The real run and its seed, by instruction. By scaling my pilot (356 s with 5 workers), the full run should take about 30 minutes (estimated).
- The author's claim that candidates, limit and V5 did not change after the first pilot of 1,000 worlds. It left no output in the repository.
- The published studies behind the 16 ideas. I used only the sheets in `experiments/phase-9-m4-finalists.md`, whose turnovers are estimates.
- The real persistence of the signals of 6-9 to 6-11. The monthly memory in H1 is my assumption. With 0.95 the median is still 1 month in 225 and 3 in 360.
- The full test suite. I ran only `tests/test_short_bar.py`.
- The rest of the branch (`src/rehearsal.py`, `scripts/run_rehearsals.py` and the finalists), which was outside this request.
