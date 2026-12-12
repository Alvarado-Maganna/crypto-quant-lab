# Independent review R5 of the F8.1 run (card 26)

- Date: 2026-12-11
- HEAD reviewed: 9762c25a78e9423a635e582a3c4d44c6b44c62ce (branch feat/phase-5-f81-run)
- Reviewer: independent reviewer R5, subagent without session context

The report below is reproduced verbatim.

---

## R5 review: card 26 (F8.1 ridge), branch feat/phase-5-f81-run, HEAD 9762c25

I found no high-severity issue: nothing that could change the verdict or the label, and no leak. Below is what I checked and how, then the findings.

**Checks that passed**
- **Pin.** `git diff --stat ed45919 9762c25 -- src/ tests/ requirements.txt` is empty. `git diff 748e45d 9762c25 -- experiments/26_f81_regression.md` is empty, so the card is unchanged since its seal.
- **Pre-run commit (2663f2b to 9762c25).** I checked the notebook JSON programmatically. 2663f2b has no outputs and every `execution_count` is null. All 12 cell sources and cell types are identical in both commits. The only changes are outputs, execution counts, per-cell `metadata.execution` timestamps and `language_info`. The notebook printed HEAD = 2663f2b, so the run used the pre-run commit, and it printed the pin diff as "(empty)".
- **Constants.** Every notebook constant matches card section 5c. The `card:line` references point to the correct lines. `REPORT_KW` matches 5c field by field; the extra `name=` argument is harmless. `numpy==2.5.4` matches requirements.txt.
- **Tests.** `pytest -q -p no:cacheprovider` gives 814 passed (46 of them in `tests/test_f81_ridge.py`).
- **Hand values.** A script compared every decimal with 6 or more digits in the "Hand-computed values" section of `experiments/f81-run-decisions-f5.md` against `tests/test_f81_ridge.py`: no differences in either direction. The CLOSE, HIGH and LOW fixtures are identical. Windows, `bars.iloc[:30]` and atol 1e-9 match.

**Code = card**
- `src/f81_ridge.py:79-87` builds the four features with row-counted windows: `rolling(n, min_periods=n)`, ddof 1 via `SIGMA_DDOF`, x4 against `high`, x3 against a 200-row max of close.
- `:99` builds the label as `ln(op.shift(-31)/op.shift(-1))`.
- `:219-225` fits the standardizer and the ridge only on rows of `train_bars` where all features and the label are defined. `:104-126` uses the closed form with `solve`, intercept ȳ, and a centered Z (fit on the same rows).
- `:131-153` decides on Sundays with strict `>`, forward-fills the position, keeps the previous position on a NaN Sunday, and leaves NaN before the first defined Sunday.
- `:243-256` are B1–B5. B1–B4 run OLS with an intercept on one standardized feature. B5 uses Pearson ρ, sign weights, the mean over all 4 features, and OLS with an intercept. Prediction applies the same transform.
- The column order is consistent between training (`params["columns"]`) and prediction.
- I found no difference that would change a position.

**Data each function sees**
- `make_rule` closes only over `lam`, `w` and `h`. The returned rule closes only over the fitted parameters (`a`, `b`, `wts`, `j`, `params`). There is no module-level mutable state and nothing is computed from data outside `train_bars`. Each `make_rule` call creates fresh locals, so there is no late-binding problem across folds.
- The prediction features come from the bars the rule receives (`bars.loc[:end]` in `stitch_target`). Training features come from `train_bars` only, as card section 4 and E5 require.
- The purge holds: training bars end before a_k − 31 days, and the label needs `open_{t+31}` inside them (fold 1 training window ends 2019-11-30).

**Verdict and label**
- `verdict()` checks N5 first (`src/verdict.py:191-200`). N5 shows 22 round trips (< 30) over 2,160 days, so the verdict is "inconclusive (N5)".
- The four criteria come from `criteria_from_report` plus `criterion_iv` with exactly the card's arguments.
- The label is `phase_label(run_status=RUN, verdict=v, **phase_label_inputs(rep, btc, n_final=32))`, as plan D10 says. Because `n_final` equals `n_trials_after`, it reuses the report's DSR and the max-of-N = 32 percentile. The result is "not evaluable (DSR ≤ 0.779, N = 32)", printed with criterion (iv) and "not evidence of edge". This is the pre-fixed outcome of card line 157.

**Printed numbers agree with each other**
- The strategy's SE is 0.4075.
- (i): (1.169344 − 0.676) / 0.4075 = 1.2106 ✓
- (ii): |Φ⁻¹(0.779) − Φ⁻¹(0.95)| = 0.876 ✓
- (iii): |1.169 − 1.292| / 0.4075 = 0.301 ✓
- (iv): (1.169344 − 1.127427) / 0.4075 = 0.1029 ✓
- (iv) at costs × 2: 1.1554 > 1.1162 ✓. On log returns: 0.907 > 0.861 ✓.
- The yearly returns compound to 17,454, against a final balance of 17,467.70 ✓. Buy & hold: 12,594 ✓.
- Hit rate 54.5% = 12/22 ✓. 1,794 days without the best year = 2,160 − 366 ✓.
- Optimism 1.0671 − 1.1693 = −0.102 ✓. SR₀ reference 0.863 = card ✓.
- The phase label's percentile (11.0) equals the report's "N = 32" line (11.0) ✓.
- Round trips are 22 at costs × 1 and × 2, and 22.0 for the random benchmark with the same exposure ✓. Exposure 87% with 22 round trips means flat spells of about 13 days, which fits weekly decisions. The kill-switch strategy sale falls on a Monday (2021-05-17), as Sunday decisions should.
- The signal at the close of 2019-12-31 is 1. This is the 2019-12-29 Sunday decision of the fold-1 rule (trained on bars before 2019-12-01), as card line 161 expects. It is not a bug.

**Lab rules**
- Sections 1–4 of the card are untouched.
- The bars end 2025-11-30 and `assert_no_holdout(require_dev=True)` passed, so the holdout and the seen block are untouched.
- No new λ, feature or window is proposed anywhere. Experiments 22–24 are not touched.

---

### Findings

**1. Medium: card section 7, header and trial counter not yet updated for the run**
- **Where:** `experiments/26_f81_regression.md:17-18` (Status, Related notebook), `:227` and `:241` ("*Not run yet.*"); `experiments/trial-counter.md:17` (F8.1 row still says "planned (run in M4)").
- **Evidence:** card section 5c says the pin is "recorded in section 7". Protocol 8.1.b says section 7 "cites" the pre-run and run hashes. Protocol 8.1.d says the card takes its start and end stamps from the notebook output. None of this is in the card yet.
- **Fix:** write section 7 with:
  - pin `ed45919`, pre-run `2663f2b`, run `9762c25`;
  - stamps 2026-12-11 22:56:20 → 23:14:56 UTC;
  - the aborted first attempt (see finding 2);
  - the verdict "inconclusive (N5)", phase label "not evaluable (DSR ≤ 0.779, N = 32)", criterion (iv) and "mixed: no";
  - every item that section 5 marks as informative.

  Then update the Status and Related notebook lines. Set the counter row to "run (2026-12-11)": the 11 trials count because the results were seen (card line 158). Then write sections 8–9.
- **Re-run:** no. **+1 trial:** no.

**2. Medium: the aborted first attempt is recorded only in a commit message**
- **Where:** commit message of 9762c25 ("First execution attempt aborted in cell 1 by the numpy pin assertion (system kernel, numpy 2.3.3), 2026-12-11 22:53:20-22:53:30 UTC; no data loaded…"). The notebook's markdown cell 1 says "Post-inspection after the run: none".
- **Evidence:** the notebook's own code supports the claim. In cell 1 (code cell 2), the numpy assertion runs before any data is loaded (data is loaded in the next cell) and before any result exists. So no result was seen. This is handled correctly under the card's "one run" rule: it is not a second run and adds 0 trials (protocol 5.1). The `iopub` timestamps show the committed run started at 22:56:19. However, protocol 8.1.b says the pre-run commit "does not prove that no earlier run happened", so the attempt needs to be disclosed where the card's reader will see it.
- **Fix:** add a line to card section 7 (or section 8 if it is treated as a deviation in procedure) with the times, the cause, "no data loaded, no output seen, 0 trials", and the kernel used for the committed run. That kernel was `.venv\Scripts\python.exe` with numpy 2.5.4, as printed in the output.
- **Re-run:** no. **+1 trial:** no.

**3. Medium (test gap; no effect on this run): the leak test is weaker than it looks**
- **Where:** `tests/test_f81_ridge.py:264-300`.
- **Evidence:** the test multiplies prices by 10 from a₃ only. All four features and the label are ratios or log differences, so they do not change under a constant scale. Only rows whose windows straddle a₃ change: about 200 rows for x1 and x3, 30 for x2, 20 for x4, and labels in [a₃ − 31 rows, a₃). As a result the test would miss:
  - a leak that reads only bars more than about 200 rows after a₃;
  - any leak of data before a₃: the purge gap of each fold, or fold 1–2 test data reaching the fold 1–2 fits through a closure over the full sample. Only the structural assertion `last_received < a − 31 days` (line 286) covers those, and it only checks what `run_search` passes in, not what a closure might capture.

  The mutation test at lines 336-351 does fail as it should, but only because of the rows that straddle a₃.

  By reading the code (see "Data each function sees" above), there is no such closure or global, so the run is not affected.
- **Fix:** add a post-run test that replaces the log returns after each a_k with an independent GBM path (a change of shape, not of scale). For each k, it should check that the fits of folds ≤ k and the positions up to a_k are bit-identical. Commit it after the run, labelled post-inspection in card section 8.

  Note that once committed, `git diff ed45919 HEAD -- tests/` will no longer be empty, so the notebook's pin assertion will fail if the notebook is ever re-executed. Record that, but do not re-run.
- **Re-run:** no. **+1 trial:** no (the rule does not change).

**4. Low: the in-run causality checks are weak for a weekly rule**
- **Where:** `src/search.py:291-297` and `:363` (engine, unchanged). Each `rule_k` is checked on the first, middle and last day of its fold.
- **Evidence:** for a rule that only decides on Sundays, a look-ahead shows up in `assert_causal` only if a check date is a Sunday. On other days both calls carry forward the same earlier Sunday decision. Among the six fold start dates only 2023-01-01 is a Sunday.

  The unit test `test_mutation_feature_read_with_shift_minus_1_is_caught` (tests:325-333) does pick Sundays where the signal changes (`check_dates`, tests:219-227), so the code is covered on synthetic data. The real-data check inside the run is close to toothless.
- **Fix:** state this limitation in card section 7. Optionally add a post-run check that runs `assert_causal` on the Sundays where each fold rule changes position, using the saved rules. It only reads; nothing changes.
- **Re-run:** no. **+1 trial:** no.

**5. Low: the criteria table shows `upper_bound_only = False` for (ii)**
- **Where:** notebook cell 5 (`notebooks/26_f81_regression.ipynb:771`) and `src/report.py:798`: `upper_bound_only = bool(counter_is_floor and dsr_min >= dsr_threshold)`.
- **Evidence:** the table prints `False` on the "DSR ≥ threshold" row. Card line 139 says "(ii) is `upper_bound_only`". The engine sets the flag only when the DSR passes, because it only matters for firmness. The behaviour is correct, but the printout contradicts the card's wording.
- **Fix:** add one sentence in card section 7 explaining this. Do not change code.
- **Re-run:** no. **+1 trial:** no.

**6. Low: (i) and (iv) show "passes = yes" under an inconclusive verdict**
- **Where:** notebook cell 5, outputs of the criteria table.
- **Evidence:** the table shows "passes = yes" for (i) and (iv) even though the verdict is "inconclusive (N5)". Under card section 5, N5 is evaluated first. The criteria are therefore informative and graded nothing; they are neither a confirmation nor a passed refutation.
- **Fix:** say this explicitly in card section 7, section 9 and the guided reading. In particular, "criterion (iv) passes (margin 0.103 SE)" must not be read as the catalog refutation being passed.
- **Re-run:** no. **+1 trial:** no.

**7. Low: the notebook's kill-switch line drops the "not caused by the switch" clause**
- **Where:** `notebooks/26_f81_regression.ipynb:1456-1457` (cell 7; output at line 1338).
- **Evidence:** the line prints "exit 2021-05-17 … (kill switch sale)". The report's markdown says "(kill switch sale, a sale the strategy makes anyway, not caused by the switch)". The exit on trigger + 2 days is by design (`src/kill_switch.py` docstring).
- **Fix:** quote the full text from the markdown in card section 7. The notebook cannot change.
- **Re-run:** no. **+1 trial:** no.

**8. Low: two different max-of-N percentiles appear (70.9 and 11.0)**
- **Where:** notebook cells 5 and 6.
- **Evidence:** criterion (iii) uses N = 5 (the variants), seed 26, percentile 70.9. The phase label input `pct_max_n` is 11.0, which uses N = N_final = 32 (plan D10). Both are correct, but a reader could take them for a contradiction.
- **Fix:** explain both in card section 7.
- **Re-run:** no. **+1 trial:** no.

**9. Low: kernelspec metadata does not match the commit message**
- **Where:** `notebooks/26_f81_regression.ipynb` metadata: `"kernelspec": {"display_name": ".venv (3.13.7)", "name": "python3"}`. The 9762c25 message says "kernel .venv via kernelspec cql-venv".
- **Evidence:** the printed `sys.executable` confirms the run used `.venv`. The saved kernelspec name, however, points at the default `python3` kernel. Re-opening the notebook could pick the system kernel; the numpy assertion would then stop it, so this is safe but confusing.
- **Fix:** record the interpreter path and the kernelspec in card section 7. Do not change the notebook.
- **Re-run:** no. **+1 trial:** no.

**10. Low: no "Key takeaways" section in the notebook**
- **Where:** last cell of the notebook (`notebooks/26_f81_regression.ipynb:1497`): "Key takeaways: see card 26, sections 7–9".
- **Evidence:** CLAUDE.md requires every notebook to end with a "Key takeaways" section. Notebooks 23 and 24 have one in the notebook itself. Under protocol 8.1.b, adding a cell after the run would break "every cell source identical". The pointer to the card is a reasonable way out, but it departs from a CLAUDE.md rule.
- **Fix:** the owner should decide (card only, or a later markdown-only commit labelled as such) and note the choice.
- **Re-run:** no. **+1 trial:** no.

**11. Low: the round-trip proxy assumption did not hold, and the card should say so (informative only)**
- **Where:** card line 153 (proxy: 38 round trips at an ASSUMED rate of 0.25).
- **Evidence:** the run produced 22 round trips, so the realised switching rate is roughly 0.14 position changes per Sunday decision (about 44 changes over 308 decisions). The card's backstop (N5 → "not evaluable") worked as pre-registered.
- **Fix:** record the realised count next to the proxy in card section 7 as a fact. This must not lead to any redesign: plan D5's "one redesign per model" applies only before a run.
- **Re-run:** no. **+1 trial:** no.

**12. Low: each fold trains on fewer rows than `train_start` suggests (informative)**
- **Where:** `src/f81_ridge.py:158-165`.
- **Evidence:** the features are computed only from the training bars, which start at 2018-04-01. So the first about 199 rows of every training set are warm-up, and fold 1 trains on roughly 2018-10-17 → 2019-10-30 (about 380 rows). In rolling mode each fold also loses its first about 200 rows. This matches card section 4 ("defined inside the training bars"), so it is not a deviation. However, the notebook does not print `rule.fit["n_rows"]` per fold.
- **Fix:** state it in card section 7 in words. No re-execution is needed to do that.
- **Re-run:** no. **+1 trial:** no.

**13. Low: the hand values' independent check cannot be verified from the repo**
- **Where:** `experiments/f81-run-decisions-f5.md:46-49`.
- **Evidence:** the file says "two independent implementations agree", but neither script is in the repo. The tests and the hand file do match exactly.
- **Fix:** either leave it as is (it is labelled DERIVED), or attach the two scripts as a non-code appendix in `experiments/`. That would not touch `src/` or `tests/`, so the pin stays intact.
- **Re-run:** no. **+1 trial:** no.

### Post-inspection code decisions
I looked at the decisions listed in notebook cell 1: `rule.predict`, the B5 error on a NaN ρ, the atol of 1e-12 in the features-equality test, and the leak-test fixture. All are harmless: none changes a feature, the label, the fit, λ, the decision day, the window or the costs. Two unlisted details are also harmless:
- `_sharpe_or_zero` treats a benchmark as flat (Sharpe 0) when the standard deviation (ddof 1) of its daily returns is exactly 0;
- `_check_int` validates the window arguments.

### Summary
`src/f81_ridge.py` matches card 26 section 4 exactly. The fitted objects see only the purged training bars, and the rules see only the bars passed to them. The tests use the hand values exactly, and each mutation test really fails under the mutation it names. The pin is clean, and between the pre-run and run commits only outputs and metadata change. The verdict was computed in the card's order, N5 first: 22 round trips out of the required 30 over 2,160 days give "inconclusive (N5)". The phase label "not evaluable (DSR ≤ 0.779, N = 32)" was computed as plan D10 says, and criterion (iv) is reported with it. Every printed number I cross-checked agrees with the others.

The aborted first attempt (stopped by the numpy assertion before any data was loaded) is not a second run and adds 0 trials, but it must be disclosed in the card. Nothing requires a re-run or +1 trial. What remains is mostly reporting: card sections 7–9, Status, Related notebook and the counter row. There is also one test gap to close with a post-run test: the leak test is blind to a constant price scale, so it only sees data near a₃.

**Count:** high 0, medium 3 (findings 1, 2, 3), low 10 (findings 4–13).
