# Review of the changes bc70517e0c4fd3cc27b92e2239c87d46547bd479..HEAD (e0c3541) on feat/phase-8-m0a, checked against experiments/phase-8-m0a-decisions.md and experiments/phase-8-m0a-decisions-addendum-1.md

**Summary: 0 high, 0 medium, 4 low.** The code does what A1 to A4 ask. Two of the new tests have gaps, but they do not change any number the run will produce.

**How I checked:**
- I read the full diff of src/portfolio_bar.py, scripts/run_portfolio_bar.py and tests/test_portfolio_bar.py, plus the two decision files.
- I ran 23 planted errors ("mutants") in a temporary copy made with `git archive HEAD`, outside the repository. The copy was deleted afterwards and the working tree is still clean.
- `scripts/check_seals.py` reports "76 sealed entries checked, 0 problem(s)."
- I loaded no real data, did not run the study and printed no acceptance shares.

## 1. Does the code do what A1 to A4 say, item by item?

**A1 (tie and 5 % limit in whole worlds): yes.**
- src/portfolio_bar.py:115-116 replaces the float constants with whole-number percentages.
- `choose_form` (src/portfolio_bar.py:462-487):
  - keeps a form only if `100 * k <= FALSE_PASS_MAX_PCT * n` in all four N worlds;
  - treats it as a tie if `100 * abs(k_a - k_b) < TIE_MARGIN_PCT * n_a`, with n_a the number of S3 worlds;
  - otherwise picks `"a" if k_a > k_b else "b"`.
- `summarize` (src/portfolio_bar.py:552) now passes the counts k and n from `_ci`, not the shares. A gap of exactly 1 point (40 of 4,000) is not a tie. The shares are still reported, for information only.

**A2: no code is needed.** The requirement is a sentence in the future results note: "a false pass in N4 can come from the cap and not from the signal." No code or template enforces it yet (see L4).

**A3 (floor at -99 %): yes.**
- `floor_returns` (src/portfolio_bar.py:205-209) changes only returns strictly below -0.99.
- `draw_world` applies it directly to `drift + noise * scale` (line 225), before any other use, warm-up months included.
- The count goes from `evaluate_world` (line 442) to `summarize`, where it is summed per world type, and into a new "Counts" table.
- The P11 alarm accounts are not asset returns. With volatility at most 20 %, they would need a t value below about -78 to reach -99 %, so the floor cannot matter there.

**A4: yes.**
- Every OPEN_POINTS entry now starts with "Confirmed, addendum 1", and a "percentile" entry was added (strictly below, `report.percentile_below`).
- O7: `mean_total_weight` is the mean, over graded months, of the sum of the 7 weights. It is computed per world, averaged per type and shown in the table next to the time in the market.
- O11: `undefined_shift_sharpes` counts the NaN shift Sharpes. A NaN shift counts as "not below" (NaN < x is False) and stays in the denominator, which is what the addendum says. The strategy count `undefined_sharpe_strategy` was already there. Both are reported per world type.
- O1-O6, O8-O10, O12: the logic is unchanged. Only the text changed.

## 2. Did anything change that the addendum does not ask for?

The diff touches no method code: rule_weights, costs, shifts, bootstrap, DSR, best year, P6 and P11 logic are all unchanged. The changes the addendum does not name are these:
- **From the owner's prompt, not the addendum** (scripts/run_portfolio_bar.py):
  - strict JSON through `strict()` / `write_strict_json` (lines 57-80), also used for run.json;
  - the smoke run deletes its temporary folder (`shutil.rmtree`) and no longer prints peak memory or the folder path.
- **Small additions of the author's own:**
  - `_counts` refuses counts that are not whole numbers or not in 0 <= k <= n (line 455);
  - `choose_form` refuses different S3 sizes for the two forms (line 472);
  - `choose_form` also returns a `counts` field.

  They are cautious and neutral, and change no outcome on valid input.

## 3. Do the new and changed tests fail when the code is broken?

**Caught (the suite fails):**
- Tie with `<=`.
- The old float tie (`abs(share_a - share_b) < 0.01`), caught by test_p9_tie_in_whole_worlds.
- 5 % limit with `<`.
- The two forms swapped after a tie.
- Floor removed, floor at -1.0, floor with `<=`.
- The count summed as a mean instead of a sum.
- Drift divided by 250, drift with the wrong volatility (test_drift_matches_p1 now goes through draw_world, so it catches both).
- P6 counting weight changes instead of changes in the held set (test_cap_change_alone_is_not_a_switch).
- P11 seed tag 101, P11 seed order swapped.
- Undefined shift count forced to 0.
- mean_total_weight replaced by the time in the market.
- No NaN-to-null conversion, NaN allowed in the JSON.
- Smoke folder kept, smoke printing its folder.

**Not caught:**
- `k / n <= 0.05` instead of the whole-number test. This is not a gap: 500/10000 is exactly the same float as 0.05, so the two rules always give the same answer.
- Swapping the sign draws and the regime draws. Also not a gap: no world type draws both, so the order cannot matter.
- **L1** and **L2** below are real gaps.

## 4. Is the addendum ambiguous, contradictory, or biased toward one form?

- **A1** only turns the existing P9 rule into whole numbers. The tie still goes to (b), as before. Neutral.
- **A3** changes the asset returns that both forms and the basket see in the same way. "Below -99 %" is clear (strict), and the code follows it.
- **O11** makes the percentile condition harder. That condition is shared by (a) and (b), so it is neutral between them.
- **A2 and A5** are disclosures. They contradict nothing in the decisions.
- The addendum says its author had seen the pilot figures. Every reason it gives rests on the text or the protocol. I saw nothing that leans toward (a) or (b).
- See L3 for a small mismatch between the addendum's table and the code's OPEN_POINTS text.

## Findings

- **L1 (low): a floor applied before the drift is added would go unnoticed** (tests/test_portfolio_bar.py:108-118).
  - The planted error: floor only `noise * scale` and add the drift afterwards. All 51 tests still passed.
  - The test uses N1, whose drift is 0, so it cannot see whether the drift was added before the floor.
  - Fix: use a world with drift, such as N3 or S3. The code itself is correct (line 225).
- **L2 (low): the floored-day count travelling to the results is only tested when it is 0** (tests/test_portfolio_bar.py:118 and 568).
  - The planted error: `evaluate_world` always reports `floored_asset_days: 0` (src/portfolio_bar.py:442). All tests still passed.
  - The reason: on the real noise both sides of the check equal 0.
  - I checked by hand with the noise scale multiplied by 50 in S3. `evaluate_world` and `draw_world` both gave 2627, so the code is correct. Only the test is weak.
- **L3 (low): OPEN_POINTS says "Confirmed, addendum 1" for sub-details the addendum's table does not mention** (src/portfolio_bar.py:138 and 157-158).
  - O3: a tie between two best years goes to the earliest block.
  - O11: a bootstrap sample with sigma 0 counts as "not > 0". This makes (b) slightly harder, only in the rare samples where the strategy holds nothing.
  - These details were in the original reading and in the first review, so they are not new. But the addendum does not state them.
- **L4 (low, a reminder for later):** nothing yet makes sure the results note will contain the N4 sentence A2 asks for. Expected, since P12 says "tables only".

**Verdict: approve.** No high or medium findings. L1 and L2 can be fixed after the run, because they only strengthen tests and change no output.

Files reviewed:
- experiments/phase-8-m0a-decisions-addendum-1.md
- experiments/phase-8-m0a-decisions.md
- experiments/review-phase-8-m0a-f8.md (checked: no paths with a user name)
- src/portfolio_bar.py
- scripts/run_portfolio_bar.py
- tests/test_portfolio_bar.py
