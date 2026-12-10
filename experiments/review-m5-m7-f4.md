Independent review of feat/trio-runs (HEAD 774aaae). This was a read-only review: I edited, committed and ran nothing. The only Python I ran recomputed synthetic and hand values. "nbNN cell k" means the 0-based cell index in notebooks/NN_*.ipynb.

**Summary.** I found no problem that changes a verdict. Every verdict, firmness label and mixed flag can be recomputed from the saved outputs. What needs fixing is mostly missing evidence and unfilled placeholders.

## Findings

1. **gap.** The "written before the run" claims can't be verified.
   - **Where:** nb22 cell 1, nb23 cell 1, nb24 cell 1; card 22:305, card 23:284, card 24:298.
   - **What:** each notebook first appears in git in the same commit that holds its outputs (1d5649f, 921c11f, 774aaae). No commit holds the notebook code before it ran. The reflog shows one commit per run, and the start/end times fit a single run each: 19:47→20:17, then commit 20:19 UTC; 20:25→20:42, commit 20:43; 20:48→21:01, commit 21:03. But nothing rules out earlier runs that were never committed. Several method choices rest only on the "before the run" label:
     - verdict-level firmness;
     - the margin used for criterion (iii);
     - the first-bar reading in 24;
     - rounding the Sharpe difference to 12 decimals in 22.
   - The two reflog entries "checkout: moving from feat/trio-runs to feat/trio-runs" (14:24:22 and 14:47:04 local time) do nothing, but they are unexplained.
   - **Fix:**
     - Add a sentence to each card's section 8 saying these claims rest on the author's word only.
     - From the next experiment on, commit the notebook without outputs before running it, and cite that commit in section 7.

2. **gap.** Card 24's first-bar reading claims "none on the run", but nothing shows it.
   - **Where:** experiments/24_f44_zscore.md:298; nb24 cell 4.
   - **What:** card line 76 says "The state starts at 0 (flat) at the first bar with a defined z". The most literal reading is that the signal at that bar is 0. The notebook instead applies the rule on that bar (hand case 2 expects signal 1 at the first bar). The card's own line 78 says "another first bar = another trial". The two readings differ only if z ≤ −2 on 2017-09-05, and even then the difference would end at the first z ≥ 0. So a verdict change is practically impossible, but no output shows that the window's positions are the same under both readings.
   - **Fix:** add one cell that computes both readings. Assert that their signals are identical from 2019-12-31 to 2025-11-30 (or report the first day they agree), and cite that output in the "Effect on result" column.

3. **adjustment / gap.** The z-score hand checks do not test the card's literal definition at the σ = 0 bar, and miss some cases.
   - **Where:** nb24 cell 4 (HAND_S1, `defined = sma.notna() & sd.notna()`).
   - **What I recomputed independently:**
     - case 1 z at indices 20–24: −4.2485, −1.7370, 0.3065, −0.0819, −3.6941. Signal: 1, keep 1, 0, keep 0, 1. All correct.
     - case 2: z = −4.2485, so signal 1 at the first bar. Correct under reading (b).
   - The hysteresis is tested in both directions (index 21 keeps 1, index 23 keeps 0).
   - **The discrepancy:** at index 19 of case 1, σ = 0, so z is undefined. Card line 77 says "before that bar the signal is NaN", where "that bar" is the first bar with a defined z, here index 20. The notebook expects and outputs 0.0 at index 19, because it starts the state at the first bar where SMA and σ exist, even if σ = 0. The notebook's markdown in cell 1 defines "defined" that way, which conflicts with the card's "first bar with a defined z".
   - **Not tested:**
     - σ = 0 while the state is 1 (the state should be kept at 1);
     - z exactly −2 and exactly 0 (the ≤ / ≥ ties).
   - There is no effect on BTC, where σ > 0 throughout.
   - **Fix:**
     - Log this "defined" convention in card 24 section 8, labelled.
     - Add synthetic cases: a σ = 0 run after an entry; z = −2 exactly; z = 0 exactly.

4. **gap.** Card 24 section 8 has no row for how firmness was computed.
   - **Where:** experiments/24_f44_zscore.md:292-298.
   - **What:** nb24 cell 1 says "Firmness is computed as in notebook 23": verdict-level reading, N5 evaluated once, the report's "Sharpe vs max-of-N threshold (main N, main seed)" used as the margin for (iii). Card 23 logs this at line 284. Card 24 does not.
   - **Fix:** copy the card 23:284 row into card 24 section 8, labelled "written in the notebook before the run, not post-inspection".

5. **adjustment.** Card 23 does not mention that criterion (iii) passes under two sensitivities.
   - **Where:** experiments/23_f42_tsmom20.md:245, 296-297.
   - **What:**
     - With log returns the percentile is 95.4 ≥ 95, and with seed 323 it is 95.2 ≥ 95. So criterion (iii) itself flips under both.
     - The verdict does not flip, because the DSR (0.641 and 0.815) still fails.
     - Card 5a says "criteria (i)–(iii) recomputed …; a change → 'at threshold'", which can be read per criterion. Under that reading the firmness is still "at threshold", so the label stands.
     - The text "no sensitivity changes the verdict" is true but hides how close (iii) is.
   - **Fix:** add one sentence, e.g. "criterion (iii) alone passes under log returns (95.4) and seed 323 (95.2); the verdict does not change because (ii) fails".

6. **gap.** The "DSR ≤ x" placeholder was never filled in.
   - **Where:** experiments/23_f42_tsmom20.md:291 and experiments/24_f44_zscore.md:305.
   - **What:** section 9 still reads "DSR ≤ x". The notebooks give DSR ≤ 0.815 for 23 (0.814607) and DSR ≤ 0.102 for 24 (0.102409).
   - **Fix:** replace x with these values. Section 9 may be edited.

7. **gap.** "What would change my mind" says "pending: written after the guided reading" in both cards.
   - **Where:** experiments/23_f42_tsmom20.md:299 and experiments/24_f44_zscore.md:313.
   - **What:** section 9 is incomplete.
   - **Fix:** fill both in before the PR is approved, or mark the PR as waiting on them.

8. **gap.** None of the three notebooks ends with a "Key takeaways" section.
   - **Where:** nb22 cell 14, nb23 cell 10, nb24 cell 10.
   - **What:** CLAUDE.md requires every notebook to end with "Key takeaways" (3–5 items, each backed by a number). All three end with "The verdict is written in the card, section 9". The takeaways exist only in the cards.
   - **Fix:** add a "Key takeaways" markdown cell to each notebook, mirroring card section 9. A markdown cell doesn't need a re-run.

9. **adjustment.** The run end times in cards 23 and 24 don't appear in the saved outputs.
   - **Where:** experiments/23_f42_tsmom20.md:199 and experiments/24_f44_zscore.md:206.
   - **What:** card 23 says the run ended at 20:42:27, but the latest timestamp in nb23 is 20:42:26 (cell 6 and the report's run time). Card 24 says 21:01:48, but nb24's latest is 21:01:47. Unlike nb22 (cell 13, 20:17:50, which matches), these notebooks print no final timestamp. The card times probably come from the runner or file times.
   - **Fix:** use 20:42:26 and 21:01:47, or say where the end time came from. Add a final `now_utc()` print in future notebooks.

10. **adjustment.** All three cards still name the old branch.
    - **Where:** experiments/22_f41_sma20_reproduction.md:19, experiments/23_f42_tsmom20.md:17, experiments/24_f44_zscore.md:17.
    - **What:** "Branch / PR: feat/trio-cards", but the runs are on feat/trio-runs. This header field isn't among those allowed to change after sealing.
    - **Fix:** leave the header and add "run on branch feat/trio-runs, commit …" to section 7's Run line.

11. **adjustment.** The TSMOM hand check doesn't test the "t − 20 counts rows, not time" rule.
    - **Where:** nb23 cell 4.
    - **What:** the 25-bar expected values are correct (returns +0.01, 0.0, −0.01, +0.005, 0.0 give 1, 0, 0, 1, 0, with NaN at indices 0–19). The exact-zero case appears twice (indices 21 and 24, where 100/100 − 1 is exactly 0.0). But the toy series has no missing days, so rows vs time is not tested. There is no effect here, since BTC has 0 missing days.
    - **Fix:** add a toy series with one missing day, or note that the convention is covered by 0 gap days.

12. **adjustment.** Card 23's variants log can be misread.
    - **Where:** experiments/23_f42_tsmom20.md:190 and experiments/24_f44_zscore.md:197.
    - **What:** the "#1 run of the pre-registered version (no change)" row, next to "Total variants tried (n): 1", could be read as two variants.
    - **Fix:** say "#1 = the run of variant #0, not a new variant".

## Areas checked with no finding

**Sealing**
- `git diff --stat ccb66d9 HEAD -- src/ tests/ requirements.txt` is empty, and each notebook asserts this.
- The card diffs against 0211121, 8d3412a and e8fc731 touch only the allowed places: Status and Related notebook(s) in the header, and sections 6, 7, 8 and 9.
- The counter diff against 5c8dd70 changes only three Status cells, from "planned" to "run (2026-12-10)".
- Every new section 8 row carries a "before the run / not post-inspection" label. Finding 1 covers whether that label can be checked.

**Notebook ↔ card fidelity**
- TSMOM: `c / c.shift(20) − 1 > 0`, a return of exactly 0 gives 0, and the first 20 bars are NaN.
- z-score: 20-bar windows including day t, ddof = 1, σ of the price, entry ≤ −2, exit ≥ 0, otherwise keep the state, σ = 0 keeps the state. Findings 2–3 cover the first bar.
- Windows, seeds and every `build_report` argument match card 5c (22: [18..22] with N = 18; 23: [23..423] with N = 19; 24: [24..424] with N = 20; n_reps 1000; thresholds 0.677 / 0.95 / 95; n_variants 1; counter_is_floor True).
- Thresholds match card 5. The `verdict()` function checks N5 first in both 23 and 24.
- Every card:line citation in the notebooks matches the sealed text.

**Mechanical verdicts**
- 23: N5 passes (2,160 days ≥ 730; 116 round trips ≥ 30). (i) 1.122331 > 0.677 passes, (ii) 0.814607 < 0.95 fails, (iii) 94.7 < 95 fails, so the verdict is "refuted".
- 24: N5 passes (2,160; 33). (i) 0.267479, (ii) 0.102409 and (iii) 38.7 all fail, so the verdict is "refuted".
- Margins, recomputed:
  - 23: SE = 0.40473. (i) is +1.100 SE, (iii) is −0.0239 SE against 1.131991. For (ii), |Φ⁻¹(0.8146) − Φ⁻¹(0.95)| = 0.750.
  - 24: SE = 0.42272. (i) is −0.969 SE, (iii) is −1.694 SE. (ii) is 2.913.
- The report's |margin| ≥ 1 test makes 23 "at threshold" (because of (ii) and (iii)) and 24 "at threshold" (because of (i)). Both are correct.
- Mixed: 23 has a Sharpe difference of +0.115 and a balance difference of −2,563.56 USDT, opposite signs, so it is mixed. 24 has −0.740 and −11,428.31, same signs, so it is not mixed. Both are correct.
- The margin used for (iii) is the Sharpe value at the percentile threshold from the max-of-N benchmark with N = 1, which matches protocol 8.3.a.
- No bootstrap CI is NaN: 0 of 5,000 resamples for every seed.

**Copying**
- Every figure in sections 7 and 9 and in the counter matches the saved outputs, including the report markdown. This covers balances, drawdowns, round trips, costs, hit rate and exposure; Sharpe, DSR and percentiles by seed; CIs; yearly returns; skewness and kurtosis; SR₀; position agreement; and wall times.
- The only mismatches are the end times in finding 9.

**Look-ahead and holdout**
- Each notebook loads notebook 16's cache through a fetch function that raises, so nothing is downloaded. `load_or_fetch_window` does not call the fetch function when the cache exists.
- `assert_no_holdout(require_dev=True)` runs, as does a check that the last candle is no later than 2025-11-30 00:00.
- `assert_causal` dates:
  - 23: 8 dates inside the window, the last one 2025-11-29, not the final candle.
  - 24: 6 dates inside the window, three in state 1 and three in state 0, picked from the rule's own signal and not from any P&L.
  - 22: 8 dates inside windows A and C.

**Experiment 22**
- All 17 criteria of section 5a are entered correctly:
  - A: 5 (final equity, Sharpe, 2 trades as 1 buy and 1 sell);
  - B: 6 (equity, Sharpe, 127 round trips, window start, end and days);
  - C: 6 (5 deterministic, plus the seed-18 percentile).
- Window checks for A and C are kept out of the outcome.
- Percentile range, recomputed: centre 89.32; σ = 0.9775 × √1.2; ±3σ = ±3.22, which gives [86.10, 92.54] → [86.1, 92.5]. The seed-18 value is 89.7, inside.
- Seeds 19–22 are reported as a sensitivity only.

**Wording**
- The labels MEASURED / DERIVED / ASSUMED are used throughout.
- "Not evidence of edge" appears on every outcome of 23 and 24.
- No claim of edge and no recommendation appear.
- "Inconclusive" is never described as "does not work".
- The counter goes ≥ 18 → ≥ 19 → ≥ 20, and DSR values are written "DSR ≤" (apart from finding 6).

**Hidden state**
- Execution counts run 1..n in order.
- There are no error or stderr outputs, and the plots are saved.
- scripts/run_notebook.py runs the notebook on a fresh kernel.

**Totals:** 0 problem, 7 gap (1, 2, 3, 4, 6, 7, 8), 5 adjustment (5, 9, 10, 11, 12); finding 3 is both gap and adjustment.
