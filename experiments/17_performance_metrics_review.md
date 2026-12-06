# Experiment 17: reviewer report

Output of the `reviewer` subagent (`.claude/agents/reviewer.md`) on branch `feat/17-performance-metrics` vs
`origin/main` (3 commits: 9ec60c1, 5b810db, 46da644), run on 2026-12-05. Kept verbatim; the fixes applied are
listed at the end.

---

## Review: `feat/17-performance-metrics` vs `origin/main` (3 commits)

Tests: **416 passed**. The notebook was executed top to bottom in order (execution counts 1–16), with no errors
and no stderr output.

**Hand checks (all agree with the code):**
- CAGR: 20,753.56 over 3,007 days gives 44.5%, and ln(CAGR) equals the mean log return × 365 (36.81%).
- Lo standard error: 0.3487 annual.
- PSR for buy & hold: Φ(0.884 / 0.351) = 0.994.
- Mertens / Bailey–López de Prado formula: uses raw kurtosis with (γ4−1)/4, and the −γ3·SR sign is correct.
- Paired difference: 0.985 − 0.884 = 0.101.
- Volatility drag: 60.66% − 36.81% ≈ σ²/2 = 23.5%.
- Net returns in the experiment file: +1,662%, +1,975% and +260%.

### Blocking
None. I found no look-ahead, no leakage, no missing costs, no wrong formula and no wrong verdict.

### Should fix

1. **"Mean annual gain" is mislabeled and easy to misread.** Location: notebook cell 13 (markdown) and cell 14
   (`sharpe_row`, the "mean annual gain …" rows).
   - The value Sharpe × σ × 1,000 equals the mean daily simple return × 365. That is an arithmetic,
     non-compounded sum. It is not the average gain of a year.
   - For buy & hold it gives 607 USDT, while the CAGR gives 445 USDT. A beginner will read 607 as "what I earn
     in an average year".
   - The 95% range also treats σ as known and varies only the Sharpe.
   - Fix: rename the rows to "mean daily return × 365 (not compounded, USDT on 1,000)". In cell 13, say that
     this is not a yearly P&L and point to the CAGR row for compounded growth. Alternatively, drop the rows.

2. **"±0.35" reads like a 95% interval, but it is one standard error.** Location: Key takeaway 2 (notebook cell
   33), `README.md:57`, `experiments/17_performance_metrics.md:173`.
   - The 95% interval is about ±0.69.
   - Fix: write "a standard error of about 0.35 (95% interval ≈ ±0.69)".

3. **The random benchmark's recovery figures mix censored and real durations.** Location: notebook cell 12
   (`scorecard` applied to the random paths), rows "max DD peak → recovery (days)" and "longest time under
   water (days)", random median / p5 / p95.
   - About 39% of the random paths never recover from their deepest drawdown.
   - For those paths the duration is only a lower bound, yet it enters the median and the percentiles as if it
     were exact.
   - Fix: label these random cells "(includes censored lower bounds for N% of paths)", or compute them on
     recovered paths only and report how many paths that is.

4. **The buy & hold exit cost is understated in the experiment file.** Location:
   `experiments/17_performance_metrics.md:161`.
   - The file says "≈ 20.75 USDT". The actual exit cost is ≈ 20.95 USDT: a fee of 20.77 plus ≈ 0.18 of
     spread/impact, since `spread_impact_bps(20,774)` ≈ 0.086 bps. This is why the total cost is 21.95 and not
     ≈ 21.77.
   - Fix: write "≈ 20.95 USDT", or take the value from the run.
   - Lines 76 and 162 quote "0.0008 bps at 1,000 USDT", but trades reach ≈ 25k USDT, where the cost is
     ≈ 0.1 bps. Write "≤ ~0.1 bps per side at the traded sizes (negligible)". The conclusion does not change.

### Nits

5. **`close_at_end` books the exit cost on the last row of `costs`.** Location: `src/long_flat.py:343`.
   - The `Run` docstring says costs are "paid at each segment start", but this cost is paid at the segment end.
   - Totals are correct. However, a reader that uses `costs` by timestamp would place the exit one day early.
   - Fix: add a line to the `Run.costs` docstring or to `close_at_end`.

6. **The Mertens standard error can silently return NaN.** Location: `src/metrics.py:450`.
   - `var` can be negative when skew is strongly positive and the per-period Sharpe is high. `np.sqrt` then
     returns NaN without any message.
   - Fix: add `if var <= 0: raise ValueError(...)`.

7. **Some input checks and tests are missing.** Location: `src/metrics.py:332-338` and the test files.
   - `sortino` and `downside_deviation` do not guard against empty input. An empty array gives NaN with only a
     warning.
   - No test covers a non-zero Sortino threshold.
   - No test covers `cagr` returning −1 when the final equity is ≤ 0.
   - No test covers `close_at_end` refusing a run with funding.

8. **Two verdict branches extend the brief.** Location: notebook cell 28 and the table in section 5 of the
   experiment file.
   - H2 "refuted (opposite split)" and H4 "inconclusive" are additions to the owner's rules. Neither was
     triggered, so no result changes.
   - Fix: mark them as "interpretation added when coding (not in the brief)" in the experiment table, so the
     pre-registration stays literal.

9. **Display glitches.**
   - Cell 20: `show(RANDOM, 3)` prints "random paths (n)" as 1,000.000.
   - Cell 12: integer day counts in the random columns print as 493.00.
   - Cell 28: the `VERDICT` evidence column is truncated. Use `pd.option_context("display.max_colwidth", 200)`,
     as cell 32 does.

10. **The H4 verdict depends on the fourth decimal.** The ratio is 1.2007 against a threshold of 1.20. No change
    is needed: it is handled honestly in section 7b (labeled post-inspection), in Key takeaway 5 and in section 8
    of the experiment file ("with 8 of 10 other seeds it would read refuted"). That claim is consistent with the
    edge table (20% of seeds over the threshold).

### What looks good

- **No look-ahead.**
  - The signal at the close of t is traded at the open of t+1 (`next_open`).
  - The truncation test (9 cuts, 0 mismatches) is asserted.
  - The last segment ends at the 2025-11-30 open, so the close of that candle is never traded.
- **Window and holdout are protected.**
  - There are asserts for the holdout (no data ≥ 2026-12-01) and for the 2025-11-30 cut-off, and a check that
    the index is UTC.
  - The kline unit (ms, open time) is stated.
  - No data files are committed (`data/` holds only `.gitkeep`), and there are no secrets.
- **Costs are complete.**
  - The taker fee plus spread/impact is charged on every side.
  - `close_at_end` makes buy & hold pay its exit, as the brief asks, and refuses perpetual runs that have
    funding.
  - It is tested against a hand calculation, including `round_trips`.
- **The random benchmark is fair.** Its round trips and days in the market are asserted equal to the SMA's, with
  the same costs and the same window.
- **The paired bootstrap is correct.** It resamples shared day indices (`np.arange(n)`), so both drivers see the
  same days, as `bootstrap_ci` documents.
- **The formulas follow the brief.**
  - rf = 0, annualization with 365, ddof = 1.
  - Sortino over all days.
  - CAGR over calendar days (3,007, verified).
  - Censored drawdown durations.
  - The n−1 choice for Lo is documented.
- **The verdict code applies the pre-registered rules mechanically.**
- **The numbers match.** The Key takeaways, the README and the experiment file match the notebook outputs, except
  for points 1–4 above.
- **The limitations are honest:** effective sample size, a single window, Calmar resting on one episode, and
  USDT ≠ USD.

### Verdict

**Request changes.** The changes are minor and are about wording and labels (points 1–4). Nothing financial or
statistical blocks the merge. I would approve once those are fixed.

---

## Fixes applied (owner's instructions, 2026-12-05)

| # | Fix |
|---|---|
| 1 | Rows renamed to "mean daily return × 365 (not compounded, USDT on 1,000)"; cell text points to the CAGR for real (compounded) growth and says the range treats σ as known. |
| 2 | "standard error 0.35; 95% interval ±0.69" in Key takeaway 2, the README and the experiment file. |
| 3 | Random recovery durations: % of paths not recovered reported; median / percentiles from recovered paths only, labeled "optimistic bias". |
| 4 | Buy & hold exit cost ≈ 20.95 USDT; spread + impact "≤ ~0.1 bps per side at the traded sizes". |
| 5 | `close_at_end` and `Run.costs` docstrings say the exit cost sits on the last row but is paid at its end. |
| 6 | `sharpe_standard_error` raises when the variance term is ≤ 0. |
| 7 | Tests: empty input for `sortino` / `downside_deviation`, non-zero Sortino threshold, `cagr` = −1 at final equity ≤ 0, `close_at_end` refuses funding. |
| 8 | H2 "opposite split" and H4 "inconclusive" labeled "post-inspection: added when coding, not in the brief". |
| 9 | Integer rows printed as integers; verdict table shown without truncation. |
| 10 | H4 verdict unchanged; sensitivity only: the ratio with 5 additional bootstrap seeds (18–22), counted on each side of 1.20; H4 labeled "at the threshold" in Findings. |
