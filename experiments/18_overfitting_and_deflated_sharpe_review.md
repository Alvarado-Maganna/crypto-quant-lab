# Review of experiment 18: overfitting and the Deflated Sharpe Ratio

- **Reviewer:** the `reviewer` subagent (`.claude/agents/reviewer.md`), read-only, did not write the code.
- **Date:** 2026-12-06
- **Commit reviewed:** `c6e52a6` on `feat/18-overfitting-dsr` (diff against `feat/17-performance-metrics`).
- **Verdict:** request changes, minor (text only). Code, numbers and verdicts are sound.
- **Follow-up:** every point below was applied in the next commit; see section 8 of
  `experiments/18_overfitting_and_deflated_sharpe.md`.

The report is kept as delivered, with light formatting.

---

## Review of c6e52a6 (notebook 18: overfitting and the Deflated Sharpe Ratio)

I reviewed only what this commit adds on top of `feat/17-performance-metrics`: `src/metrics.py`,
`tests/test_metrics.py`, `experiments/TEMPLATE.md`, `experiments/18_overfitting_and_deflated_sharpe.md`, the
notebook's stored outputs and `README.md`. I changed no files. `tests/test_metrics.py` passes in `.venv` (65 tests).

### Blocking issues

None. Nothing found that is wrong in the code, invalidates a verdict, or puts a wrong number in the docs.

### Should fix before merge (text only; numbers and verdicts stay the same)

1. **The brute-force check is called assumption-free, but it treats the 12 trials as independent.**
   - Where: notebook cell 38 (Limitations, first bullet: "the empirical max of 12 (section 6) is the check without
     that assumption"), Key takeaway 3 (cell 37), and the experiment log section 9 ("the empirical max-of-12 test
     puts the winner at the edge of luck").
   - Why: in `max_of_12`, each length's spells are shuffled with independent random draws over one fixed market
     path. So the 12 random Sharpe ratios are close to independent draws of each other, while the real 12 lengths
     are strongly correlated (mean correlation 0.792, effective N 3.29). The random "best of 12" therefore gets a
     selection bonus of about 12 independent tries, more than the real search earned.
   - Effect: the test is conservative (harder to pass). The 95.5th percentile is if anything a low estimate for the
     winner, so "at the edge of luck" overstates how much luck explains.
   - Fix: say that the check drops the normality assumption but keeps the 12 trials (near-)independent, and say
     which way that biases it. The mechanical verdict on H3 does not change.

2. **Takeaway 3 (cell 37) and experiment log section 9, item 3, say "the DSR tests against a Sharpe of 0".**
   - The DSR's bar is SR₀ = 0.33 (annual), not 0. What is centered at 0 is the formula's model of a trial with no
     skill.
   - Suggested wording: "the DSR assumes skill-less trials are centered at Sharpe 0, while random timing with the
     same exposure is centered at about 0.44".

### Non-blocking suggestions

- **The H1 confidence interval is biased upward by the search.** The interval for SMA(40) − SMA(20),
  [0.078, 0.850] (cell 34), is computed after SMA(40) was picked as the maximum. "Firm" follows the pre-registered
  rule, but a one-line caveat would help a beginner.
- **The noise bank uses SMA(20)'s trades, and the winner trades differently.** The bank shuffles SMA(20)'s 161
  round trips. The winner SMA(40) has 92 round trips (so less cost drag) and its own exposure. "N ≈ 528 to reach
  the winner" (takeaway 2, README, log) compares against noise with a heavier cost load. This is labeled ("With the
  SMA(20)'s trades shuffled") but worth one sentence. Section 6 is the like-for-like comparison.
- **The V used in the main DSR comes from correlated trials.** V is the spread of 12 strongly correlated Sharpe
  ratios, yet N = 12 is used as if the trials were independent. Limitations mention the "kind" spread; it may be
  worth saying that the two choices pull in opposite directions.
- **`expected_max_sharpe` is discontinuous just above N = 1.** It returns 0 at exactly N = 1 but a negative value
  for N slightly above 1. An effective N near 1 would then give a DSR above the PSR. The docstring says so; consider
  clipping at 0, or raising for 1 < N < ~1.5.
- **Parameter name hides a function.** `deflated_sharpe(sharpe, ...)` names a parameter `sharpe`, which hides the
  module's `sharpe()` inside the function. It is harmless today; renaming it (e.g. `sr`) would read better.
- **Experiment log, small fixes:**
  - The header still says "Reviewer: not run yet".
  - The H2/H3/H4 firmness rules sit in the "Deviations (post-inspection)" table while also being described as
    written before running. If they were written before running, they are not post-inspection deviations; move
    them or relabel.
  - The value 0.8175 is quoted as 0.818; the notebook shows 0.8175 at 4 decimals, so it is a rounding edge, not an
    error.
- **README wording.** "DSR 0.994 (N = 12) **but** the winner sits at the 95.5th percentile" reads as a
  contradiction, though both results clear their thresholds. "and only just" would be more accurate.

### What looks good

- **Formulas are correct.**
  - I recomputed the expected-maximum formula by hand: z(12) = 1.665, SR₀ daily = 0.0171, annual 0.327.
  - The analytic SE (0.0185 daily) and the DSR (Φ(2.51) = 0.994) also check out.
  - Effective N = ρ̄ + (1 − ρ̄)·N is applied correctly (0.792 + 0.208·12 = 3.29).
  - Recomputing the spread of the 12 annual Sharpes from the table gives sd ≈ 0.196, matching the stored 0.1963.
- **No daily/annual mixing in the DSR.** Daily Sharpe, n = 2,827 days and V from the 12 daily Sharpes are used
  consistently; annual values appear only for display. Sensitivity (d) uses a daily bootstrap SE, and its ratio of
  1.126 matches the grid's annual ratio.
- **No look-ahead.**
  - Signal at the close of day t, executed at the open of t+1; the truncation test finds 12 × 9 cuts with 0
    mismatches.
  - The common window starts the first day SMA(200) can trade (asserted).
  - There is a date assert at 2025-11-30 and a holdout assert; the seen block and the holdout are untouched.
  - All strategies start flat on the same day.
- **Costs.** Spot taker fee plus the measured spread on every change; the open position is closed at the end; buy &
  hold pays entry and exit (8.9 USDT); a gross run checks that net ≤ gross.
- **Verdicts follow the pre-registered rules mechanically.**
  - H1: winner ≠ SMA(20) and the CI excludes 0, so confirmed, firm.
  - H2: DSR 0.994 ≥ 0.95, so refuted. Sensitivity (c) with V (b) flips at N = 20, 50 and 100, so "at the
    threshold" is correct.
  - H3: 95.5 ≥ 95, so refuted. Seed 20 gives 94.6, so "at the threshold" is correct.
  - H4: the gap is +0.159 to +0.176 across all seeds, so confirmed, firm.
- **Quoted numbers match the stored outputs.** I checked Key takeaways, the README and the experiment log against
  tables G1, G2, N1/N2, D1–D4, E1, U1 and H: 1.21, 0.76, 0.74, 29,295, 6,204, 7,870, rank 10, 0.45 [0.08, 0.85],
  0.92 (0.90–0.92), N ≈ 6 / 528, 0.994 / 0.998 / 0.962 / 0.987, first-fail N 904 / 16 / 4 / 2 / 6, percentiles
  95.5 (94.6–96.6) and 89.3 (88.2–90.2), and 531 = 143 + 388 ± 155 (85 to 691). The reproduction of notebook 17
  passes within tolerance.
- **Honest labeling.** Labels (measured / assumed / DERIVED, "not compounded", "USDT is not USD", "fee assumed")
  are applied consistently. USDT-per-Sharpe conversions are flagged as not annual gains.
- **Tests and refactor.** New tests cover N = 1 (DSR equals PSR), monotonicity, scaling, a hand-computed value, a
  Monte Carlo check of the expected maximum, effective-N edge cases (including clipping) and input errors. The `psr`
  refactor keeps the earlier tests passing.
- **Security and data.** The notebook contains no secrets, no user paths and no data files; outputs go to the
  gitignored `data/`. Everything is in English.
- **Template.** The new "5b. Trials" section is a good addition: it makes counting tries across experiments
  explicit.

### Verdict

Request changes, minor: fix the two text points above (Limitations, takeaway 3 and the log). Code, numbers and
verdicts are sound.
