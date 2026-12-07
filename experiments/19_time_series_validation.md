# Experiment 19: Time-series validation: walk-forward, purged k-fold and the shuffled k-fold mistake

<!--
Pre-registration template. Copy to experiments/<NN>_<short_name>.md.
Write sections 1, 3, 4 and 5 BEFORE writing any code or looking at any result.
Each section starts with the researcher bias it blocks; keep those lines when you copy the template.
-->

## 0. Header

- **Experiment ID:** 19
- **Title:** Time-series validation (Phase 2, M10): choose the best SMA length on some days, grade it on others,
  with three splitters (shuffled k-fold, purged k-fold with embargo, walk-forward)
- **Date created:** 2026-12-06
- **Status:** done (pre-registered; H1, H2, H3 and H4 refuted, all at the threshold). Reviewer: run 2026-12-06 on commits e0fce22 + bb57631, "request changes" (1 blocking: a wrong count in takeaway 3; the rest minor); report in `experiments/19_time_series_validation_review.md`, all points 1–9 applied
- **Related notebook(s):** `notebooks/19_time_series_validation.ipynb`; code in `src/validation.py`; tests in
  `tests/test_validation.py`; holdout policy in `experiments/holdout-log.md`.
- **Branch / PR:** `feat/19-time-series-validation`

## 1. Hypothesis and economic rationale

> *Blocks HARKing (Hypothesizing After the Results are Known): the claim is fixed before the data speaks.*

This phase builds **tools, not strategies**. Notebook 18 picked the best of 12 SMA lengths on the whole window and
then deflated its Sharpe after the fact. Here the choice is **paid for out of sample**: a "meta-rule" (each period,
pick the length with the highest net Sharpe on the days it is allowed to see) is graded only on days it did not
see. The four hypotheses were fixed in the brief before any code ran (translated from Spanish, wording kept):

- **H1:** The shuffled k-fold gives a HIGHER out-of-sample Sharpe than the purged k-fold (embargo 20; same days).
  *Refuted if* shuffled ≤ purged. *Firmness:* firm if the 5 seeds fall on the same side; the difference and its
  range are reported.
- **H2:** The expanding-window walk-forward (annual tests) gives an out-of-sample Sharpe at least one standard error
  below notebook 18's winner, i.e. < (1.2147 − 0.3535) = 0.8612 (using the values reproduced in §1). *Refuted if*
  ≥ that threshold. *Firmness:* distance to the threshold in standard errors (its own analytic error); firm if
  > 0.5 errors.
- **H3:** The SMA(40) is NOT the length chosen in most folds of the expanding walk-forward (chosen in ≤ 2 of 6).
  *Refuted if* chosen in ≥ 3. *Firmness:* firm if the distance to the threshold is ≥ 2 folds.
- **H4:** The rolling-window walk-forward (2 years) gives a LOWER out-of-sample Sharpe than the expanding window
  (annual tests, same days). *Refuted if* rolling ≥ expanding. *Firmness:* firm if the paired 95% CI of the
  difference excludes 0.

Mechanical verdict ("confirmed / refuted") plus firmness with numbers.

- **Why:** (H1) shuffled days put the neighbours of every test day in the training set; with autocorrelated
  trend-following returns (positions held for weeks) the training set "knows" the test days, so the full-sample
  winner is chosen almost every time and graded on days it effectively saw. (H2) Notebook 18's 1.21 is an in-sample
  maximum of 12; choosing on the past only removes the selection bonus and the future knowledge. (H3) With few
  years of past data, the best length should move from period to period (regimes change). (H4) A 2-year window
  sees fewer regimes, so its choice is noisier.

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3, 4, 5 and 5b written before any code or results?** yes — date: 2026-12-06 (hypotheses and every
  method choice fixed in the brief). `src/validation.py` and its tests (synthetic indexes, no data) were written
  first; no result on BTC data had been computed when this file was written. The values 1.2147 and 0.3535 in H2
  are notebook 18's published numbers (to be reproduced in §1).
- **Operational reading of the firmness rules (written here before running, not post-inspection):**
  H1: firm if all 5 seeds give shuffled > purged (or all ≤). H2: distance = (threshold − Sharpe) / SE in analytic
  standard errors of the walk-forward's own out-of-sample Sharpe; firm if |distance| > 0.5. H3: distance = the
  number of folds that would have to change to flip the verdict (3 − count if confirmed, count − 2 if refuted);
  firm if ≥ 2. H4: paired circular block bootstrap (blocks of 20, 5,000 resamples, seed 19) of the Sharpe
  difference rolling − expanding on the same days; firm if the 95% CI excludes 0.

## 3. Data

> *Blocks data snooping: the out-of-sample window is fixed now, so it cannot be moved to where results look good.*

- **Source / exchange / symbols / quote currency:** Binance spot BTC/USDT, 1d candles (open time 00:00 UTC), through
  `src/data/ohlcv.py`, from notebook 16's cache (no download). Quote USDT (not treated as USD).
- **Frequency and window (UTC):** candles 2017-08-17 → 2025-11-30 only (`assert_no_holdout(..., require_dev=True)`
  and an explicit assert that the latest date ≤ `DEV_END`). Universe = notebook 18's common window,
  2018-03-05 → 2025-11-30, 2,827 daily returns. Signals may use prices from 2017-08-17 (causal).
- **Reproduction check (before everything):** on the common window, Sharpe SMA(40) ≈ 1.215, SMA(20) ≈ 0.760, buy &
  hold ≈ 0.741; SMA(40) final equity ≈ 29,295 USDT. Stop if any Sharpe differs by > 0.005 or the balance by > 0.5%.
- **In-sample / out-of-sample:** defined by each splitter inside the development block (section 4).
- **Seen block (2025-12-01 → 2026-11-30) and holdout (from 2026-12-01):** not used.

## 4. Method

> *Blocks tuning after the fact: every parameter is written down before the first run.*

- **Rule family:** long if close > SMA(L), else flat (`sma_signal`), L in {5, 10, 15, 20, 25, 30, 40, 50, 75, 100,
  150, 200} (notebook 18's grid). Signal at the close of day t → execution at the open of t+1. Long/flat on spot,
  100% of equity while long.
- **Meta-rule (the thing validated):** in each fold, choose the L with the highest net Sharpe (simple daily returns,
  ddof = 1, rf = 0, × √365) computed ONLY on that fold's choosing ("train") days; grade it on the fold's test days.
- **Series:** computed ONCE per length on the common window (daily position, causal; daily net simple return of a
  1,000 USDT account that starts flat on 2018-03-05). The splitters only decide which days choose and which grade.
- **Walk-forward (main):** test = calendar years 2020, 2021, 2022, 2023, 2024, 2025 (to 2025-11-30). Expanding window
  from 2018-03-05. Comparison: rolling window of 2 calendar years (2020's train is 2018-03-05 → 2019-12-31).
  Sensitivity: 6-month tests (12 folds), both windows.
- **Walk-forward continuous account:** 1,000 USDT, flat on 2020-01-01; in each fold the position is that of the
  chosen length; every change of position (including at fold boundaries) is traded and pays `src/costs.py` costs;
  the position open at the end is sold. Returns are rebuilt from the positions (no pasting of precomputed series).
- **Purged k-fold:** k = 6 contiguous blocks of the common window; label_horizon = 1; embargo 20 days (main), 200 days
  (sensitivity).
- **Shuffled k-fold:** k = 6; seeds 19, 20, 21, 22, 23 (main 19).
- **k-fold grading:** out-of-sample Sharpe on the union of the test days, using the precomputed series of the length
  chosen in each fold (switching costs between folds not included).
- **Comparators on the walk-forward days (each flat with 1,000 USDT on 2020-01-01):** buy & hold, fixed SMA(20), and
  the "oracle" fixed SMA(40) (notebook 18's winner, chosen with look-ahead; always labelled so).
- **Costs:** `src/costs.py`, spot taker: fee 0.10% per side (assumed, Binance VIP 0) + measured spread/impact
  (notebook 07). No funding (spot).
- **Uncertainty (M8):** analytic Sharpe error with skewness and kurtosis (`sharpe_standard_error`) as main; circular
  block bootstrap (20 days) as a check. Paired block bootstrap of 20 days, 5,000 resamples, seed 19.
- **Risk controls:** none (no trading; measurement only).
- **Bias checks planned:** `assert_no_holdout` + DEV_END assert; train-before-test assert in every walk-forward fold;
  no train/test overlap in any splitter (tests); signal truncation test.

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample.*

| Hypothesis | Confirmed | Refuted |
|---|---|---|
| H1 | shuffled k-fold OOS Sharpe > purged k-fold (embargo 20) OOS Sharpe | shuffled ≤ purged |
| H2 | expanding walk-forward (annual) OOS Sharpe < 0.8612 (reproduced SR(40) − its SE) | ≥ the threshold |
| H3 | SMA(40) chosen in ≤ 2 of the 6 expanding folds | chosen in ≥ 3 |
| H4 | rolling (2 years) walk-forward OOS Sharpe < expanding, same days | rolling ≥ expanding |

## 5b. Trials

> *Blocks selection bias: the best of N tries looks good even with no edge. Count the tries BEFORE running, and keep
> counting across experiments that reuse the same data (the Deflated Sharpe Ratio needs this N).*

- **Written on:** 2026-12-06 *(before running)*
- **N (this experiment) and the variants tested:** no new trading rule. "Choose the best SMA each period" is a
  meta-rule; it counts **+4**: expanding / rolling × annual / 6-month walk-forward. The k-folds (shuffled, purged)
  grade the same meta-rule as a demonstration of the splitters and are not counted as new trials.
- **Selection criterion:** highest net Sharpe (simple, √365) on the choosing days only.
- **Cumulative trials on the SAME dataset** (Binance spot BTC/USDT, daily, overlapping dates):

| Experiment | Dataset (exchange, symbol, frequency) | Dates (UTC) | Variants (N) | Cumulative N |
|---|---|---|---|---|
| Phase 1 · 12 | Binance spot BTC/USDT, 1d built from 1h | 2018-01-08 → 2026-11-16 | SMA(20) 1d, **N unknown** | unknown (≥ 1) |
| 17 | Binance spot BTC/USDT, 1d | 2017-09-06 → 2025-11-30 | SMA(20), N = 1 | unknown (≥ 2 tests) |
| 18 | Binance spot BTC/USDT, 1d | 2018-03-05 → 2025-11-30 | 12 SMA lengths | unknown (≥ 14 tests, ≥ 12 distinct rules) |
| 19 | Binance spot BTC/USDT, 1d | 2018-03-05 → 2025-11-30 (tests from 2020-01-01) | 4 meta-rules (walk-forward: expanding / rolling × annual / 6-month) | unknown (≥ 18 tests) |

As **data only** (notebook 18's verdict stays as pre-registered with N = 12): the DSR of notebook 18's winner with
V (b) and n_trials = 18 is reported in the notebook (section 8).

## 6. Variants log

> *Blocks hidden multiple testing. With n independent variants and no edge, P(at least one looks significant at 5%) = 1 − 0.95^n
> (n = 10 → 40%, n = 20 → 64%). Correlated variants inflate this less, but every variant still counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Pre-registered design (section 4) | 2026-12-06 | brief | see section 7 |

- **Total variants tried (n):** 4 walk-forward meta-rules (section 5b).

## 7. Results

Run 2026-12-06 (UTC). Common window **2018-03-05 → 2025-11-30 UTC**, 2,827 daily returns; walk-forward days
**2020-01-01 → 2025-11-30 UTC**, 2,160 daily returns. `assert_no_holdout(require_dev=True)` and the DEV_END assert
passed; signal truncation test 12 × 9 cuts, 0 mismatches. Reproduction of notebook 18: SMA(40) 1.215 (−0.0003),
SMA(20) 0.760 (+0.0003), buy & hold 0.741 (+0.0003), SMA(40) 29,295.19 USDT (+0.001%): passed. H2 threshold rebuilt
from the reproduced values: 1.2147 − 0.3535 = 0.8612. Simulated 1,000 USDT accounts, net of costs.

### Findings

| Question | Figure | Window (UTC) | Measured / assumed / DERIVED |
|---|---|---|---|
| Walk-forward expanding, annual | Sharpe 0.97 ± 0.41; 7,310 USDT (before costs 8,209); CAGR 40.0%; max DD −65.4%; 58 round trips, 482 USDT of costs | WF days | measured (simulated) |
| Walk-forward rolling 2y, annual | Sharpe 1.00 ± 0.41; 7,606 USDT; max DD −53.7%; 512 USDT of costs | WF days | measured (simulated) |
| Walk-forward 6-month (expanding / rolling) | Sharpe 0.99 / 1.00; 7,650 / 7,572 USDT | WF days | measured (simulated) |
| Buy & hold (same days, flat on 2020-01-01) | Sharpe 1.01 ± 0.42; 12,595 USDT; max DD −76.6% | WF days | measured (simulated) |
| Walk-forward expanding (annual) − buy & hold, Sharpe [paired 95% CI] | −0.035 [−0.628, +0.513] (CI includes 0); −5,284 USDT on 1,000 | WF days | measured (simulated; table K3, added post-inspection) |
| Fixed SMA(20) | Sharpe 0.78 ± 0.41; 4,149 USDT; max DD −66.8%, not recovered (≥ 1,742 days) | WF days | measured (simulated) |
| "Oracle" fixed SMA(40) (chosen with look-ahead) | Sharpe 1.53 ± 0.40; 27,166 USDT; max DD −50.5% | WF days | measured (simulated, look-ahead) |
| Lengths chosen | expanding 100, 150, 40, 100, 40, 40; rolling 100, 30, 40, 100, 200, 40 | WF days | measured |
| Optimism (in − out), Sharpe / USDT on 1,000 (not compounded) | shuffled (5 seeds) 0.00–0.34; purged emb. 20: 0.32 / 147; emb. 200: 0.30 / 136; WF expanding annual 0.25 / 114; rolling annual 0.58 / 253 | k-fold: common; WF: WF days | measured / DERIVED |
| k-fold out-of-sample Sharpe | shuffled seeds 19–23: 0.893, 1.044, 0.914, 1.215, 0.900; purged (emb. 20 and 200): 0.893 | common | measured |
| SMA(40) chosen | shuffled: 23 of 30 folds (5 seeds); purged: 4 of 6; expanding WF: 3 of 6 | — | measured |
| DSR of notebook 18's winner, V (b) | N = 12: 0.962 (= 18's (b)); N = 18 (cumulative): 0.943 | common | DERIVED (data, not a verdict) |
| Precomputed series (start 2018-03-05) vs fresh accounts (start 2020-01-01), Sharpe difference [paired 95% CI] | oracle SMA(40) −0.00002 [−0.00003, −0.00001]; SMA(20) +0.00040 [−0.00000, +0.00130]; buy & hold +0.00027 [−0.00000, +0.00088] | WF days | measured (table K2, added after review) |

### In-sample vs out-of-sample (the meta-rule)

| Method | Mean in-sample Sharpe of the chosen | Out-of-sample Sharpe |
|---|---|---|
| Shuffled k-fold, seed 19 | 1.24 | 0.89 |
| Purged k-fold, embargo 20 | 1.21 | 0.89 |
| Walk-forward expanding, annual | 1.23 | 0.97 |
| Walk-forward rolling, annual | 1.58 | 1.00 |

### Out-of-sample

- The walk-forward and the k-folds are out-of-sample **inside the development block**. The seen block
  (2025-12-01 → 2026-11-30) and the holdout (from 2026-12-01) were not used.

### Bias checks done

- [x] No look-ahead (truncation test 0 mismatches; train-before-test asserted in every walk-forward fold; the oracle
  row is labelled as look-ahead)
- [x] No survivorship bias (one asset chosen in advance)
- [x] Costs realistic (fee 0.10%/side assumed, measured spread; the walk-forward account pays switching costs; the
  k-folds do not, noted in Limitations)
- [x] Variants counted (section 5b: +4, cumulative ≥ 18)

## 8. Deviations (post-inspection)

| Change (post-inspection) | Reason | Effect on result |
|---|---|---|
| H1's difference printed with 5 decimals (and the count of seeds above 0) | at 3 decimals the seed-19 difference showed as "−0.000"; checked: the two out-of-sample series differ on 737 days and their Sharpe ratios differ by −0.00001 (a real tie, not a bug) | display only; the verdict follows the rule (shuffled ≤ purged → refuted) |
| Figure layout (legends below the plots, shorter tick labels) | labels overlapped | none |
| Data load stops instead of downloading if the cache is missing | the brief says "do not download" | none (the cache was present) |
| **After review (1, blocking):** takeaway 3 corrected: the rolling window chose 100, 30, 40, 100, 200, 40 = four different lengths, switching five times (it said "five different lengths"); also in section 9 here | reviewer point 1 | wording; no number in any table changes |
| **After review (2):** Limitations: the "±0.4" error replaced by the formula SE ≈ 1/√years (Lo, daily data, annual Sharpe near 1); "the difference is small" (precomputed series starting 2018-03-05) replaced by a measurement: new table K2, Sharpe difference precomputed − fresh account on the walk-forward days for the three fixed comparators, paired block bootstrap (20 days, 5,000, seed 19) | reviewer point 2; owner: measure it if it is a Sharpe difference | K2: differences ≤ 0.0004 Sharpe, every CI within ±0.0014; no verdict changes |
| **After review (3):** H1's seed range in the verdict table printed with 5 decimals (−0.00001 to +0.32211) | reviewer point 3 | display only; seed 19 stays ≤ 0, so H1's firmness stays "at the threshold" (pre-registered: firm only if the 5 seeds fall on the same side); verdict unchanged (refuted) |
| **After review (4):** status line updated; this table; full review saved in `experiments/19_time_series_validation_review.md` | reviewer point 4 | none |
| **After review (5):** takeaway 4 reworded: shuffling moved the grade by 0.00 to +0.32 depending on the seed (median +0.02; the largest ≈ 0.9 standard errors), instead of "barely changed" | reviewer point 5 | wording |
| **After review (6):** a paragraph in section 5 and sentences in takeaways 2 and 5: walk-forward optimism mixes the selection bonus with a change of regime (choosing days are earlier, 2018–2019 never measured), so it is not comparable one-to-one with k-fold optimism, least of all for the rolling window | reviewer point 6 | wording |
| **After review (7):** `purged_kfold_detail` docstring and the notebook's definition explain that label horizon 1 is conservative (consecutive labels only touch at one endpoint) | reviewer point 7 | none |
| **After review (8):** three tests added: a later `train_start` in expanding mode, a rolling window whose test starts on 29 February (2 years back = 28 February), and non-integer embargo / label horizon rejected | reviewer point 8 (optional; owner asked for them) | test cases 29 → 31 (all pass) |
| **After review (9):** comment in `choose()`: an exact tie goes to the earlier length in the grid | reviewer point 9 | none (no tie occurred) |
| **Owner, post-inspection (1):** new table K3: Sharpe difference walk-forward expanding (annual) − buy & hold on 2020-01-01 → 2025-11-30, paired circular block bootstrap (blocks of 20, 5,000 resamples, seed 19); a row in Findings; takeaway 1 reworded to the result | the takeaway said "no more than buy & hold" from two point values (0.97 vs 1.01) without testing the gap | −0.035, 95% CI [−0.628, +0.513]: includes 0, so the two cannot be told apart in Sharpe; the walk-forward ends with 5,284 USDT less (7,310 vs 12,595). No verdict changes (not a pre-registered hypothesis) |
| **Owner, post-inspection (2):** Limitations: H2's threshold (0.8612) was pre-registered against SMA(40)'s in-sample Sharpe on 2018-03-05 → 2025-11-30, a different window from the walk-forward's; the like-for-like comparison is the oracle SMA(40) on the same days: 1.525 vs 0.972 (≈ 1.4 standard errors) | the threshold and the value it is compared to come from different windows | wording; the mechanical verdict of H2 does not change |

## 9. Conclusion

- **Verdicts:** H1 refuted, at the threshold (shuffled 0.8926 vs purged 0.8926 with seed 19, difference −0.00001;
  4 of 5 seeds > 0, range −0.00001 to +0.322). H2 refuted, at the threshold (0.972 ≥ 0.8612; +0.11 = 0.27 standard
  errors above). H3 refuted, at the threshold (SMA(40) chosen in 3 of 6; one fold from the other verdict). H4
  refuted, at the threshold (rolling 1.000 vs expanding 0.972; paired 95% CI of the difference [−0.341, +0.432]).
- **Multiple testing:** +4 meta-rules → cumulative ≥ 18 tests on these data (Phase 1's N unknown). With N = 18 and
  V (b), notebook 18's winner has a DSR of 0.943 (data only; 18's verdict stays with N = 12).
- **Key takeaways:**
  1. Out of sample the meta-rule gets a Sharpe of 0.97 ± 0.41 (expanding, annual), against 1.21 in-sample for
     SMA(40) and 1.53 for the oracle SMA(40) on the same days. It cannot be told apart from buy & hold in Sharpe
     (difference −0.035, paired 95% CI [−0.63, +0.51]) and ends with 5,284 USDT less (7,310 vs 12,595).
  2. In USDT on 1,000 from 2020-01-01: walk-forward 7,310, buy & hold 12,595, fixed SMA(20) 4,149, oracle SMA(40)
     27,166. Optimism (DERIVED, not compounded): 114 USDT (expanding) and 253 USDT (rolling).
  3. The best length moves: 100, 150, 40, 100, 40, 40 (expanding); 100, 30, 40, 100, 200, 40 (rolling): four different lengths, switching five times in six years.
  4. Shuffled vs purged: the grade moved by 0.00 to +0.32 depending on the seed (median +0.02; a tie with seed 19);
     shuffling picks SMA(40) in 23 of 30 folds.
  5. Rolling vs expanding: indistinguishable (CI [−0.34, +0.43]); the rolling window flatters itself more in-sample
     (1.58 vs 1.23).
- **What would change my mind:** a walk-forward Sharpe clearly above buy & hold's on the same days, across other
  fold boundaries.
- **Next step:** protocol for freezing a rule (Chat 6), using `src/validation.py` and the holdout policy.
