# Review of notebook 19 (reviewer subagent)

- **Run on:** 2026-12-06, at the owner's request, on branch `feat/19-time-series-validation` against `main`
  (commits e0fce22 and bb57631).
- **Reviewer:** the `reviewer` subagent (`.claude/agents/reviewer.md`); it did not write the code it reviewed.
- **Outcome:** all points 1–9 applied (see section 8 of `experiments/19_time_series_validation.md`).

The full report follows, as returned.

---

## Review of `feat/19-time-series-validation` against `main` (commits e0fce22 and bb57631)

**Verdict: request changes.** There is one blocking item, and it is a one-line factual error. Everything else is minor. The method, the splitters, the holdout guard, the cost treatment and the verdict logic are sound.

The full test suite passes (469 tests). I compared the notebook outputs with the saved CSVs of stamp 20261206T232729Z (`K1_methods`, `H_verdicts`, `M1_money`, `W_*`). I recomputed the H1 and H4 numbers from the unrounded `K1_methods_20261206T232729Z.csv`:
- **H1:** 0.892610 − 0.892621 = −1.09e-5, so the tie is real.
- **H4:** 1.000046 − 0.971544 = +0.0285, which the notebook prints as +0.029.

### Blocking

1. **Key takeaway 3 states a wrong count.**
   - **Where:** `notebooks/19_time_series_validation.ipynb`, Key takeaways item 3 ("The rolling window chose five different lengths in six years"), and the same claim in `experiments/19_time_series_validation.md` line 224.
   - **Problem:** the rolling window chose 100, 30, 40, 100, 200, 40. That is **four** different lengths (30, 40, 100, 200) and **five switches**. A Key takeaway must be backed by a correct number, and this one is wrong.
   - **Fix:** write "four different lengths, switching five times in six years".

### Should fix

2. **Sample-specific numbers in Limitations.**
   - **Where:** the notebook's Limitations section, "the standard error of an annual Sharpe is about ±0.4". The next words, "walk-forward Sharpe ratios that differ by less than that…", interpret that measured number.
   - **Problem:** ±0.4 is a measured output. The repo convention (notebooks stay blank templates; only Key takeaways cite sample numbers) puts it outside the allowed place. The 5.9 years is fixed by the design dates, so it is borderline.
   - **Fix:** use a formula-based wording, e.g. "SE ≈ √(1/years) for an annual Sharpe near 1", or cite the table without the number.
   - **Related:** "the difference is small but not zero" (the precomputed series starting on 2018-03-05) is a claim about this sample with no measurement behind it. Either measure it or drop "small".
3. **H1's seed range is still shown with 4 decimals in the verdict table.**
   - **Where:** the verdict cell (`VERDICT`, column "seeds or CI") formats `d_h1.min()` with `:+.4f`, so the table shows "-0.0000 to +0.3221".
   - **Problem:** the deviation table in the experiment file says the H1 difference is printed with 5 decimals. The "distance" column uses 5, but this column does not, and "-0.0000" is exactly the confusing display that deviation was meant to remove.
   - **Fix:** use `:+.5f` for the minimum.
4. **The experiment file's status line will be stale.**
   - **Where:** `experiments/19_time_series_validation.md` line 15, "Reviewer: not run yet".
   - **Fix:** update it after this review and add a deviation row for any fixes made in response.

### Suggestions

5. **"Barely changed" undersells the shuffling effect.**
   - **Where:** Key takeaway 4, "Shuffling the days barely changed the grade here".
   - **Numbers:** across seeds the shuffled − purged differences are about 0.000, +0.151, +0.021, +0.322 and +0.007. The mean is +0.10 and the maximum (+0.32) is about 0.9 of a standard error.
   - **Fix:** "Shuffling changed the grade by 0.00 to +0.32 depending on the seed (median +0.02)" is more honest than "barely".
6. **Optimism is not comparable across methods.**
   - **Where:** the K1 table, the F7 figure and takeaways 2 and 5.
   - **Problem:** walk-forward in-sample Sharpe is the mean over folds of Sharpe on *earlier* windows, and the out-of-sample Sharpe is pooled from 2020. So walk-forward "optimism" mixes selection bias with regime change (it includes 2018–2019 on the choosing side). The k-folds measure on 2018–2025.
   - **Fix:** the prose already says the windows differ. One more sentence saying optimism is not purely a selection effect would help a beginner. This matters most for the rolling window's 0.58.
7. **Explain why the label horizon is 1.**
   - **Where:** `src/validation.py`, `purged_kfold_detail`, and the notebook definition "spans [t, t + 1]".
   - **Problem:** in position units, day t's return (open t → open t+1) ends exactly when day t+1's starts, so the labels only touch.
   - **Fix:** say that h = 1 is a conservative choice (it treats touching endpoints as overlap). This is not a bug, just a missing explanation.
8. **Test gaps (optional).**
   - **Where:** `tests/test_validation.py`.
   - **Missing tests:** `walk_forward_splits` with a `train_start` later than the first index value, in expanding mode; `purged_kfold_detail` rejecting a non-integer embargo; a rolling window across a 29 February test start (`DateOffset(years=2)` behaviour).
9. **Tie-breaking in the choice.**
   - **Where:** `choose()` in the notebook.
   - **Problem:** it breaks ties by grid order (`max` over a dict). This has no practical effect.
   - **Fix:** a one-line comment saying so, for reproducibility.

### What looks good

- **No look-ahead in the walk-forward:** every train position comes before every test position, both in the code and through an assert in every fold; the choice reads only train-day returns (the return of 31 December is known at the 1 January open, so this is causal); stitched positions are each length's own causal position (signal at the close of t, execution at the open of t+1), and the truncation test passes (12 × 9 cuts, 0 mismatches); the continuous account is re-simulated from the positions and pays switching costs at fold boundaries, and costs per fold add up to the run total (asserted).
- **Purge and embargo:** the purge matches the label-overlap definition on both sides, the embargo comes after the purged zone, and the fold counts in the S1 table are consistent: 1 or 2 purged days, embargo 20, and 0 in the last block.
- **Limits of the k-folds are stated:** the purged k-fold "still chooses with the future" and the missing k-fold switching costs both appear in Limitations.
- **Holdout guard (`src/validation.py`):** a plain `raise`, not `assert`, so it still runs under `python -O`; it requires UTC, and `require_dev` rejects any timestamp on or after `SEEN_START`; tests cover intraday edge cases; the notebook guards both the loaded candles and the index it uses, and stops rather than downloading if the cache is missing; the policy in `experiments/holdout-log.md` is clear.
- **Verdicts follow the pre-registered rules mechanically:** H1 refuted on seed 19, "at the threshold" because the 5 seeds are not all on one side; H2 0.972 ≥ 0.8612, distance −0.27 standard errors, under the 0.5 firmness limit; H3 3 of 6, 1 fold from flipping; H4 point estimate +0.0285 (`bootstrap_ci` returns the statistic on the original sample), 95% CI [−0.341, +0.432] contains 0.
- **The H2 threshold** is rebuilt from the reproduced values and matches the pre-registered 0.8612.
- **Numbers match:** every other figure in Key takeaways and in experiment file §7 and §9 matches the notebook outputs (Sharpe ratios, 7,310 / 12,595 / 4,149 / 27,166 USDT, the 19,856 gap, optimism 114 and 253 USDT, 23 of 30 and 4 of 6, DSR 0.962 / 0.943, −1.77 for 2022). Takeaway 3 is the one exception (blocking item 1).
- **Honest labels:** the oracle is always labelled as look-ahead, USDT conversions are marked DERIVED and "not compounded", and it is stated that the k-folds pay no switching costs.
- **Benchmarks:** buy & hold, fixed SMA(20) and the oracle are on the same days with the same costs; the walk-forward does not beat buy & hold (0.97 vs 1.01), and the notebook says so.
- **Costs:** spot taker fees plus measured spread and impact; no funding, correct for spot.
- **Time and market:** everything UTC, millisecond kline unit stated, Binance spot BTC/USDT with "USDT is not USD" stated.
- **Trials:** +4 meta-rules, cumulative ≥ 18, Phase 1's unknown N acknowledged.
- **Security and language:** no secrets or data files committed (5 files: src, tests, notebook and two experiment files); everything in English.
