# Short check of the fixes: `c258a9a312cf82fb423848fa05b56b64362ab026` to `d8f1b82059c6f28997930899453757f482b5e678`

Only invented prices were used. All extra code and planted errors ran in temporary copies made without `data/`. At the end the repository was clean, and `scripts/check_seals.py` gave 102 entries, 0 problems.

**In short:** findings 1, 2, 3 and 5 are closed. I found no change to any number, label or verdict that was right before. There are three LOW remarks, and none meets a condition of "What stops M2".

## 1. Are the findings closed?

| Finding | Closed? | What I ran |
|---|---|---|
| 1, alarm at exactly 30 % | Yes | 1,000.10 to 700.07: no date before, one date now. 700.08: no date. For 10,000 random peaks with an exact 30 % fall, the old code missed 4,505 and the new code misses 0. With one cent less of fall, there are 0 false alarms. |
| 2, the result does not show what it was run with | Yes | `Grade` returns the rate, the three seeds and the first and last graded month that were given. On seeds 22 and 34, `weights_are_capped` is `True` with the capped weights and `False` with `held / 3`. |
| 3, two different benchmarks | Yes, as the owner decided | Neither `phase_label_inputs` has a `benchmark` argument now, and passing one raises `TypeError`. The value comes from the "buy & hold" row, which `src/report.py` also uses for "mixed". |
| 5, numbers without a test | Yes | The seven errors that had survived are now all caught (table below). |

**Planted errors: 17, one at a time, all caught.** The three basket test files pass without any planted error (295 tests).

| Planted error | Caught by |
|---|---|
| Alarm with `<` instead of `<=` | `test_the_alarm_includes_its_exact_limit` |
| Alarm without the tolerance | `test_alarm_sounds_at_exactly_30_percent` |
| Alarm tolerance of 1e-5 | `test_alarm_sounds_at_exactly_30_percent` |
| Finding 5: capped basket row with uncapped weights | `test_each_row_uses_the_weights_of_its_own_account` |
| Finding 5: `recovered` inverted | `test_metrics_against_plain_formulas` |
| Finding 5: start date of the first peak left out | `test_the_first_peak_is_dated_at_the_close_before_the_first_purchase` |
| Finding 5: `later_years` on the whole window | `test_the_length_of_the_later_window` |
| Finding 5: "mixed" from the account at costs x 2 | `test_mixed_compares_the_accounts_at_costs_x_1` |
| Finding 5: `SIGMA_ZERO` = 1e-6 | `test_only_rounding_noise_is_taken_as_a_deviation_of_0` |
| Finding 5: `held` with only one true/false column accepted | `test_refuses_a_table_that_is_not_true_or_false` |
| Stored rate doubled | `test_the_result_shows_what_it_was_run_with` |
| First and last month swapped | `test_the_result_shows_what_it_was_run_with` |
| Cap compared with the always-held basket | `test_the_result_shows_what_it_was_run_with` |
| One equal weight is enough for `weights_are_capped` | `test_the_result_shows_other_values_and_weights_without_the_cap` |
| Weights tolerance of 1e-9 | `test_one_different_weight_is_enough` |
| Two seeds swapped | `test_second_version_range` |
| Label benchmark taken from the SMA(20) row | `test_inputs_reuse_the_report_at_the_same_counter` |

## 2. Did anything else change?

I found nothing else.

- **Grade:** I graded the invented markets of seeds 22 and 34, with and without the cap, using the old and the new code. These are identical: labels, conditions, metrics, DSR, shifts, best year, later window, equal risk, alarm dates, range and all daily balances.
- **Alarm:** only falls within 1e-12 of 30 % change, which is what finding 1 asked for. The alarm does not enter the label or the verdict.
- **Label:** `phase_label` is not in the diff. With the other conditions met, a Sharpe of 0.9 against 1.0 or 0.9 gives "nothing", and against 0.8 gives "indications".
- **Callers:** no script or notebook passed `benchmark`, so removing it breaks none.
- **Files:** the diff does not touch the protocol, the decisions, `src/basket.py`, `src/basket_data.py` or any sealed file.
- **Look-ahead, costs, data leakage:** the diff adds no decision and no fit. The extra call to `volatility_cap` is only used for the comparison.

## 3. Are the new sentences true?

I compared the new comments, docstrings and document lines with the code. I found no false sentence. Remark B is about one that is incomplete.

## Remarks

**A. LOW: the second version of the alarm has no tolerance**
- **Where:** `tests/basket_jury.py`, `alarms`.
- **Example:** in the same 10,000 exact 30 % falls, the second version misses 2,034 and the corrected code misses none. A future comparison test with exact balances could fail although the code is right. Today's comparison tests pass.
- **Meets a condition of "What stops M2"?** No. It is a test helper, and the exact boundary has its own tests.

**B. LOW: the docstring does not say where to see the later window, or that `held` is not checked**
- **Where:** `src/basket_grade.py`, `grade_basket`; the same paragraph in `docs/backtester.md`, section 14.
- **Example 1:** with `later="2009-07"` instead of `"2009-06"`, the first and last graded months are the same. Only `later_start` and `later_years` show the difference. Both were already in the result, but the text does not name them.
- **Example 2:** `weights_are_capped` is measured on the `held` table received. If `held` did not come from `trend_signal` but the weights were capped from it, the value would still be `True`. The text says "for `held`", so it is not false.
- **For M4:** the card should also assert `later_start` and that `held` equals the output of `trend_signal`.
- **Meets a condition of "What stops M2"?** No.

**C. LOW: a card that names another benchmark is stopped only by the document**
- **Where:** `src/verdict.py`, `phase_label_inputs`; the same in `src/pooled.py`.
- **Example:** a card whose hypothesis names SMA(20) can call the function without a warning and get a label against buy & hold. The function cannot know what the hypothesis says. The docstring and `docs/backtester.md` do say that such a card needs a different report first.
- **Meets a condition of "What stops M2"?** No. It follows the owner's decision, and E1 does not use this path.

## What I did not check

- The full test suite. I ran seven files: `test_verdict`, `test_pooled`, `test_basket`, `test_basket_grade`, `test_basket_rule`, `test_basket_data` and `test_power_map`, with no failure. The joint run reached my time limit during the last file, so I ran `test_basket_data` (93 passed) and `test_power_map` (78 passed) again to the end. For the other five I saw every test pass, but not a final summary line from that joint run.
- Findings 4, 6, 7, 8 and 9, which are outside this change.
- Anything in `data/`, and any result of E1.

ready to merge
