# Independent review of `feat/phase-8-m2-basket-engine` against `main`

Reviewed at HEAD `a4ce7a223717b16269b6ce9118b7f30c57936ade`. Only invented prices were used. Planted errors and extra code ran in a temporary copy. The repository was clean at the end.

**In short:** I found no way for a decision of E1 to use its future, and no error that changes the label or verdict of E1 when the functions are called as documented. There is one real boundary error in the alarm dates, which are information only. Two gaps could mislead a later caller. The rest are weak tests or inexact sentences.

**Letters:** (a) changes a number, a verdict or a label; (b) uses information from its future; (c) touches real data; (d) leaves a rule of section 13 or 8.4.c without a test; (e) none of these.

---

## Findings

### 1. LOW: the alarm can miss a fall of exactly 30 %
- **Where:** `src/basket_grade.py`, `alarm_dates` (line 261).
- **What is wrong:** the test is `balance / peak - 1 <= -0.30`. When the fall is exactly 30 %, floating-point rounding can give -0.2999999..., and the alarm does not sound. PF10 and O12 of the study count 30 % or more.
- **Example:** peak 1,000.10, close 700.07, which is exactly 30 %.
  - The code returns no date. The second version in `tests/basket_jury.py` does return one, so the two disagree.
  - I tried 10,000 peaks written in cents, with a fall of exactly 30 %. The code missed 4,400.
  - The hand test does not see it, because it uses 700 / 1,000, which happens to round the right way. Changing `<=` to `<` also survives all the tests.
- **When it matters:** almost never with real balances, which have many decimals. It never touches the label or the verdict.
- **Smallest fix:** add a tolerance (`<= -ALARM_DRAWDOWN + 1e-12`) and one test with 1,000.10 and 700.07.
- **Letter:** (a), only a reported date. Also (d) for the exact boundary.

### 2. MEDIUM: `grade_basket` accepts weights, a window or a cost that are not the declared ones, and its result does not show it
- **Where:** `src/basket_grade.py`, `grade_basket` and `Grade`.
- **What is wrong:**
  - It only checks that `weights > 0` matches `held`. It does not check that the weights come from `volatility_cap`.
  - `later` only has to leave 10 years.
  - `Grade` keeps `later_start` and `n_trials`, but not the cost rate or the seeds.
- **Example 1:** on the invented market of seed 22 in the tests, I passed `held / 3` instead of the capped weights. No error was raised:

  | | With the cap | Without the cap |
  |---|---|---|
  | Sharpe of the rule | 0.097 | -0.089 |
  | Sharpe of the basket | -0.087 | -0.087 |
  | "Above the basket, whole window" | met | not met |
  | Percentile | 85.5 | 58.0 |

- **Example 2:** `later="2015-06"` and `rate=0.0` are also accepted without a warning.
- **What already protects E1:** the loader returns opens for exactly the 225 months, so a wrong *first graded month* does raise an error in `run_account`.
- **Smallest fix:** store the rate, the seeds and the first and last graded month in `Grade`. The card of M4 should then assert them, and that `weights` equals the output of `volatility_cap`. A sentence in the docstring would also help.
- **Letter:** (a), but only if the caller makes a mistake.

### 3. MEDIUM: with a benchmark other than buy & hold, "mixed" and the new condition use two different benchmarks
- **Where:** `src/verdict.py`, `phase_label_inputs` (new argument `benchmark`); the same in `src/pooled.py`.
- **What is wrong:** 8.4.b defines "mixed" against the benchmark named in the hypothesis. The branch lets the caller name it for 8.4.c, but the report still computes "mixed" against buy & hold. The docstring and `docs/backtester.md` say so openly, but it is not what 8.4.b says.
- **Example (invented numbers):**

  | | Sharpe | Final balance |
  |---|---|---|
  | Rule | 0.9 | 1,500 |
  | SMA(20), the named benchmark | 0.8 | 1,700 |
  | Buy & hold | 1.0 | 2,500 |

  Against SMA(20) the rule is "mixed", so it should get no label. Against buy & hold it is not mixed. If everything else is met, it can get "indications".
- **When it matters:** no card of Phase 8 uses this path, because E1 is a basket. The report's "mixed" was already like this before the branch.
- **Smallest fix:** compute "mixed" against the same row. Otherwise, refuse a benchmark other than buy & hold until that exists.
- **Letter:** (a), for a future card only.

### 4. LOW: not every refusal of the loader is a `DataRefused`
- **Where:** `src/basket_data.py`, module docstring: "anything unexpected raises `DataRefused` (or `HoldoutViolation`...)".
- **What is wrong:** the sentence is not true. I checked three cases:
  - a rate older than 5 days gives a plain `ValueError`;
  - a rate without a time zone gives a plain `ValueError`;
  - a sealed `download.json` without `files` gives a `KeyError`.
- **When it matters:** the loader still stops every time. It matters only if a caller catches `DataRefused` alone.
- **Smallest fix:** correct the sentence, or wrap those errors.
- **Letter:** (e).

### 5. LOW: some reported numbers have no test
- **Where:** `src/basket_grade.py`, `metrics_row`, `grade_basket` and `_is_mixed`; `src/basket.py`, `_check_held` and `SIGMA_ZERO`.
- **What is wrong:** these planted errors survive (table below):
  - the metrics row of the capped basket built with uncapped weights, which gives a wrong mean total weight;
  - `recovered` inverted;
  - `later_years` measured on the whole window;
  - "mixed" computed from the account at costs x 2;
  - the start date of the first peak left out;
  - `SIGMA_ZERO` a million times larger;
  - a `held` table with only one true/false column.
- **Example:** the card could print 18.8 years for the later window instead of 12.9, and no test would fail.
- **Smallest fix:** one assertion for each.
- **Letter:** (e). The code is correct today, and none of these numbers decides the label.

### 6. LOW: the comparison with the "second version" of the grade is less independent than the text suggests
- **Where:** `docs/backtester.md`, section 14 ("a second, slower version that shares no code with it"); header of `tests/test_basket_grade.py`.
- **What is wrong:** it is true of the three helper files. But the tests take some pieces from `src/metrics.py`, the same module the grade uses:
  - the months of each bootstrap sample (`resample_indices`);
  - the skewness, kurtosis and expected maximum of the DSR;
  - the standard error and the PSR.
- **Example:** an error in `expected_max_sharpe` would be on both sides of the DSR test.
- **What I did about it:** I computed the DSR with my own formulas and it agrees (case 3 below).
- **Smallest fix:** say it in the document, or add one DSR value worked out by hand.
- **Letter:** (e).

### 7. LOW: the label text can look as if a threshold was met when it was not
- **Where:** `src/basket_grade.py`, `_dsr_text`. The old label in `src/verdict.py` has the same format.
- **Example:** a DSR of 0.79996 prints `nothing (DSR ≤ 0.800, N = 19)`. The decision is right, but the text confuses.
- **Smallest fix:** show more decimals near a threshold, or print the list of conditions next to the label.
- **Letter:** (e).

### 8. LOW: nothing stops a new card from asking for the old label rule
- **Where:** `src/verdict.py`, `phase_label(rule="1.3")`.
- **What is wrong:** `docs/backtester.md` says "Only closed studies ask for it". That is true today: in `src/` and `scripts/`, only `src/power_map.py` does. No test keeps it true.
- **Example:** a future card with `rule="1.3"` would avoid 8.4.c.
- **Smallest fix:** a test that searches `src/`, `scripts/` and new notebooks for `rule="1.3"`.
- **Letter:** (e). 8.4.c itself is tested.

### 9. LOW: the decisions file of M2 is not in the seal list
- **Where:** `experiments/phase-8-m2-decisions.md` and `experiments/sealed-files.json`.
- **What is wrong:** the file says "Status: fixed", and the decisions of M0a and the audit rules are sealed, but this one is not. Git shows one commit for it (`13ca111`), before the code, so it has not changed.
- **Smallest fix:** the owner decides whether to add it.
- **Letter:** (e).

---

## Section 13 and the rule of E1, sentence by sentence

**Differences between the text and the code:** only finding 1 (PF10, exactly 30 %). In addition, "with several variants, each shift keeps the best" (PF7.2) is not programmed. A basket card has one variant, so it does not apply.

**Sentences that two careful people could read in two ways**

| Sentence | Reading of the code | Other reading | Fixed in writing? |
|---|---|---|---|
| PF5, "difference between the target weight and the drifted weight" | Weights measured on the account before the cost | Dollars really traded after the cost. The difference is tiny | Yes, BK4 |
| PF8, "at least 10 years" | 10 x 365 = 3,650 days | Ten calendar years, 2 or 3 days more. Irrelevant for E1 | BK8 |
| PF7.2, percentile when a shift has no Sharpe | Stays in the denominator, counts as "not below" | Leave it out | BK12 |
| PF7.1, final balances in the later window | Start again from 1,000 USD | Continue from the real balance | Only in the docstring of `EqualRisk` |
| PF0, first day of the later window | Its return includes the night before with the old weights, and the cost of that open | Start after the trade | BK11 ("the same accounts") |
| PF9, "mean daily excess return" without the best year | Mean over all sessions of the blocks that stay | Mean of the blocks' means | Only in the code |
| PF4, dividends | Reinvested through the adjustment factor | Paid in cash and kept | PF4 and the audit |

**Correct as written:** the signal (strict, compounded, same sessions for the fund and for cash), 1/7 per market held, the cap window (three calendar months, ddof 0, 252), factor 1 when s is 0, the drift, first purchase paid and no exit cost, the double cost, the shifts 12 to T - 13 (201 for E1), the blocks of 12 and 3 months, the 500 and 1,000 samples, and every threshold of PF9.

## Use of the future

- **Signal and cap:** they use closes up to the last session of month m. Neither receives an open.
- **Cash:** uses the value dated on or before the *previous* session.
- **Execution:** at the next open, with the old weights during the night.
- **Adjusted prices:** the factor contains later dividends, but it cancels in every ratio, so no decision sees it beyond rounding.
- **Dates:** after 2025-11-30 they are refused in every table.

I found no look-ahead.

## Ways to a wrong result without an error

Findings 1, 2 and 3. Also, `cash_returns` and `run_account` cannot tell a wrong unit: a rate of 0.05 meaning 5 % is accepted as 0.05 %. For E1 this is covered, because the rate file is fixed by its sha256 and the audit reports no value outside its limits.

Missing values, repeated or missing dates and markets in another order raise errors. An undefined Sharpe ratio becomes NaN and fails its conditions.

## Cases worked out by hand

1. **Account:** two funds, a gap at the open, a weekend, one fund sold completely, cost 0.34 %. With exact fractions: 987.162667372, 1,056.309301071 and 996.583265598. The code gives the same, and the same two payments (0.00272 and 0.0026313995).
2. **Rule and count:** three funds, 15 sessions of cash at 0.2 %, so cash grows 3.0424 %.
   - A fund with +7.99 % is held, one with +3.00 % is not, and one with 0 % is not. The code agrees.
   - Volatility by hand 0.157762 and factor 0.633866. The code agrees.
   - A table of six months with four changes: the code counts 4.
3. **Grade:**
   - DSR with my own formulas: 0.0745550569 (N = 19) and 0.0685375358 (N = 21). The code agrees.
   - Equal risk: k = 0.25, balances 1,002.936906 and 1,023.132. The code agrees.
   - Range of five months: 0.28 in the real order and 0.20 in the other. The code agrees.
   - Alarm: my example ended with a fall of exactly 30 % (1,251 to 875.70). **The code missed it** (finding 1).

## Independence of the second versions

`tests/basket_ledger.py`, `tests/basket_rule.py` and `tests/basket_jury.py` import nothing from `src/` and use other methods (units and dollars, plain loops). They follow the same written decisions, so they would share a wrong reading of the protocol. For that I compared the text with the code directly. The shared pieces are in finding 6.

## Planted errors: 34, one at a time

**Caught: 24.** They include the signal one session short, the cap window one session short, 360 days for cash, "mixed" always false, sampling with replacement in the range, the open with the factor of the day before, the loader without the date check, 8.4.c missing in "pass", the benchmark taken at costs x 2, and `>=` in the later window.

**Survive: 10**

| Error | Comment |
|---|---|
| Alarm with `<` instead of `<=` | Finding 1 |
| Capped basket row with uncapped weights | Finding 5 |
| `recovered` inverted | Finding 5 |
| Start date of the first peak left out | Finding 5 |
| `later_years` on the whole window | Finding 5 |
| "Mixed" from the account at costs x 2 | Finding 5 |
| `SIGMA_ZERO` = 1e-6 | Finding 5 |
| `held` with one true/false column accepted | Finding 5 |
| Equal risk with ddof 0 | Same result: k is a ratio. Not a gap |
| Noise guard of equal risk removed | Only matters if both accounts are almost constant |

## `phase_label` and 8.4.c

It does what 8.4.c says: strictly above the benchmark, for "indications" and for "pass", and "not mixed" stays as it was. The one weak point is finding 3. The label is not computed if either Sharpe is missing.

`src/power_map.py` asks for the v1.3 rule by name, and its tests pass. No finished card or sealed file changed (102 entries, 0 problems). The sealed notebooks 26, 31, 32, 33, 35 and 38 mention `phase_label`. If someone ran one again at HEAD, a call without `rule` would use the new rule. The repository already says that they reproduce from their run commit.

## The loader

I found no way to make it accept files other than the audited ones while the seal list is intact. The hash and the table come from the same bytes. The limit is that it trusts `experiments/sealed-files.json` as it is on disk, so someone who changed the list, the record and the files together would pass. `scripts/check_seals.py` and Git cover that.

It returns only the 225 opens that trade, and it refuses an empty close, factor or open. I also checked the committed records without touching `data/`: `run.json` and `download.json` match their seals, the 14 names are the expected ones, and both records have the same sha256 for the rate.

## Before merging, the owner should also know

- The new code has no caller yet: the first use with real prices is M4. The protection against finding 2 must therefore be in that card.
- The loader's output had only been tested up to the account. I passed the audit-written invented files through `grade_basket` too, and it works: 201 shifts, 18.76 years, and a later window of 12.92 years from 2013-01-02.

## Checked and found correct

- The account, cash, signal, cap, count, label, verdict, shifts, bootstrap, equal risk, best year and range (except finding 1).
- **Tests:** in the copy, all the basket tests pass, and so does the rest of the suite except one. `tests/test_check_seals.py::test_nothing_sealed_changed_in_this_repository` fails there only because the copy has no Git history. In the repository, `scripts/check_seals.py` gives 0 problems.
- **Security:** no keys, no data files and no local paths with a user name in the diff.
- **Language:** the code, comments and documents of the diff are in English.
- The decisions were committed before the code.

## Not checked

- Anything in `data/`: whether the real files match their sha256, or whether the real tables have the expected shape.
- Any result of E1, and whether 0.34 % per side or the official open are realistic. They are assumptions of the protocol.
- That the prototype named in the decisions file graded no rule: Git does not show it.

**Declared about my own work:** I ran `git ls-files data | wc -l`, which counts tracked names in Git's index (1) and does not read the folder. My temporary copy, made with `git archive`, briefly had the tracked `data/` entry; I deleted it without listing or opening it. One of my commands left a Python process in a loop, and I stopped that process only.

**ready after changes** (finding 1 is one line and one test; findings 2 and 3 need a decision by the owner; the rest can wait)
