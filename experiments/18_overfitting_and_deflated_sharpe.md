# Experiment 18: Overfitting and the Deflated Sharpe Ratio: a grid of 12 SMA lengths

<!--
Pre-registration template. Copy to experiments/<NN>_<short_name>.md.
Write sections 1, 3, 4 and 5 BEFORE writing any code or looking at any result.
Each section starts with the researcher bias it blocks; keep those lines when you copy the template.
-->

## 0. Header

- **Experiment ID:** 18
- **Title:** Overfitting and the Deflated Sharpe Ratio (Phase 2, M9): pick the best of 12 SMA lengths, then
  measure how much of its Sharpe the search alone explains
- **Date created:** 2026-12-06
- **Status:** done (pre-registered; H1 confirmed (firm), H2 refuted (at the threshold), H3 refuted (at the
  threshold), H4 confirmed (firm)). Reviewer: run 2026-12-06 on commit c6e52a6, "request changes, minor" (text only; no blocking issue); report in
  `experiments/18_overfitting_and_deflated_sharpe_review.md`, all points applied
- **Related notebook(s):** `notebooks/18_overfitting_and_deflated_sharpe.ipynb`; code in `src/metrics.py`
  (`expected_max_sharpe`, `deflated_sharpe`, `effective_n_trials`); tests in `tests/test_metrics.py`.
- **Branch / PR:** `feat/18-overfitting-dsr` (stacked on `feat/17-performance-metrics`, which is not merged yet)

## 1. Hypothesis and economic rationale

> *Blocks HARKing (Hypothesizing After the Results are Known): the claim is fixed before the data speaks.*

This phase builds **tools, not strategies**. The grid below is searched on purpose, to measure the bias of the
search; nothing is recommended for trading. The four hypotheses were fixed in the brief before any code ran
(translated from Spanish, wording kept):

- **H1:** The SMA(20) is NOT the winner of the grid on the common window. *Refuted if* the winner is the 20.
  Firmness: Sharpe difference winner − SMA(20) with a 95% CI from a paired circular block bootstrap (blocks of 20).
- **H2:** The main DSR of the winner is < 0.95. *Refuted if* DSR ≥ 0.95. Firmness: distance to 0.95 and how many
  sensitivities (a)–(c) change the verdict.
- **H3:** The real winner stays below the 95th percentile of the maximum of 12 random paths with exposure
  (section 8 of the brief). *Refuted if* percentile ≥ 95. Firmness: range of the percentile over the 5 seeds.
- **H4:** With N = 12, the median of the maximum of the 12 random paths with exposure is ≥ the Sharpe of buy &
  hold on the common window. *Refuted if* it is lower. Firmness: the difference and its range over the 5 seeds.

Mechanical verdict: "confirmed / refuted" by the rule, plus firmness ("firm" or "at the threshold") with numbers.

- **Why:** the maximum of N noisy Sharpe ratios grows with N even when no variant has an edge (Bailey & López de
  Prado 2014). Twelve SMA lengths on one asset and one window are highly correlated, but the best of them still
  carries a selection bonus. Notebook 17 found the SMA(20) at the edge of luck against random timing with the same
  exposure; picking the best length should push the winner's Sharpe up without adding information.

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3, 4, 5 and 5b written before any code or results?** yes — date: 2026-12-06 (hypotheses and every
  method choice fixed in the brief). Only the reproduction check of notebook 17's SMA(20) (17,617 USDT, Sharpe
  0.985, 166 round trips: a number already published) ran before this file was written.
- **Firmness rules (operational reading of the brief; written in this file before running, not post-inspection):**
  H1 firm if the paired 95% CI of the difference excludes 0; H2 firm if neither (a) nor (b) nor any cell of (c) with
  n_trials ≥ 12 flips the verdict (cells with N < 12 undercount trials already made; they are counted and reported
  but do not decide firmness); H3 and H4 firm if all 5 seeds fall on the same side of the threshold.

## 3. Data

> *Blocks data snooping: the out-of-sample window is fixed now, so it cannot be moved to where results look good.*

- **Source / exchange / symbols / quote currency:** Binance spot BTC/USDT, 1d candles (open time 00:00 UTC), through
  `src/data/ohlcv.py`, reusing notebook 16's cache. Quote USDT (not treated as USD).
- **Frequency and window (UTC, cut-off D3):** candles 2017-08-17 → 2025-11-30 only; assert that the latest date
  used is ≤ 2025-11-30. **Common window:** from the first day on which the SMA(200) can produce a signal AND have it
  executed at the next open, to 2025-11-30. Every variant, buy & hold and every random path use exactly these days.
- **Reproduction check (before everything):** the SMA(20) on notebook 17's window (2017-09-06 → 2025-11-30) must
  give ≈ 17,617 USDT, Sharpe ≈ 0.98 and 166 round trips; stop if the balance differs by > 0.5% or the Sharpe by > 0.01.
- **In-sample:** the whole window (a deliberate in-sample search, to measure its bias).
- **Seen block (2025-12-01 → 2026-11-30) and holdout (from 2026-12-01):** not used.

## 4. Method

> *Blocks tuning after the fact: every parameter is written down before the first run.*

- **Rule:** long if close > SMA(L) of closes, else flat (`sma_signal`), L in {5, 10, 15, 20, 25, 30, 40, 50, 75,
  100, 150, 200}. Signal at the close of day t, executed at the open of day t+1 (`build_segments(..., "next_open")`).
  Long/flat on spot, 1,000 USDT, 100% of equity while long (`fraction_all_in`).
- **Costs:** `src/costs.py`, spot taker: fee 0.10% per side (assumed, Binance VIP 0) plus measured spread + impact
  (notebook 07). Every position change pays; a position open on the last day is sold (`close_at_end`); buy & hold
  pays entry and exit. No funding (spot).
- **Metrics (M8 decisions):** simple daily returns of the net equity curve (main; log as a sensitivity column of the
  grid table); ddof = 1; rf = 0; annualized × √365. Sharpe error: analytic with skewness and kurtosis
  (`sharpe_standard_error`) as main; circular block bootstrap (20 days, 5,000 resamples) as a check, reporting the
  ratio bootstrap / analytic.
- **Selection criterion:** the highest net Sharpe (simple, √365) on the common window.
- **DSR (main):** `deflated_sharpe` with the winner's DAILY Sharpe, n_obs = days of the common window, the winner's
  skewness and kurtosis, n_trials = 12, sharpe_variance = variance (ddof = 1) of the 12 DAILY Sharpe ratios. Also
  SR₀ annualized. Sensitivities (reported, never replace the main): (a) n_trials = effective N = ρ̄ + (1 − ρ̄)·12
  from the correlations of the 12 daily net returns; (b) sharpe_variance = the winner's analytic error² (daily);
  (c) n_trials in {1, 5, 12, 20, 50, 100} with the main and (b) dispersions; (d) block-bootstrap error instead of
  the analytic one.
- **Noise curve:** a bank of 10,000 random paths = the SMA(20)'s long and flat spells shuffled on the common window
  (`shuffle_spells`, same trades and exposure), net of costs; for N in {1, 2, 5, 10, 12, 20, 50, 100, 200, 500,
  1000}, 1,000 random subsets of size N → max Sharpe → median and 5–95% band. Theory (DERIVED): bank median + bank
  standard deviation × expected max of N standard normals. Firmness: the curve with 5 seeds.
- **Empirical max of 12:** 1,000 repetitions; in each, every one of the 12 lengths shuffles its own spells (same
  trades and exposure as that length), net of costs → 12 Sharpe ratios → max. Percentile of the real winner; as a
  reference, the SMA(20) against its own random paths.
- **Seeds:** main 18; firmness with 18, 19, 20, 21, 22.
- **Risk controls:** none (no trading; measurement only).
- **Benchmarks:** buy & hold on the common window; random timing with the same exposure (bank and max of 12).
- **Bias checks planned:** signal truncation test; D3 assert; same window and costs for every variant.

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample.*

| Hypothesis | Confirmed | Refuted |
|---|---|---|
| H1 | the winner is not SMA(20) | the winner is SMA(20) |
| H2 | main DSR of the winner < 0.95 | main DSR ≥ 0.95 |
| H3 | the winner's percentile in the max-of-12 random distribution < 95 | percentile ≥ 95 |
| H4 | median of the max of 12 random Sharpe ratios ≥ buy & hold's Sharpe | median < buy & hold's Sharpe |

## 5b. Trials

> *Blocks selection bias: the best of N tries looks good even with no edge. Count the tries BEFORE running, and keep
> counting across experiments that reuse the same data (the Deflated Sharpe Ratio needs this N).*

- **Written on:** 2026-12-06 *(before running)*
- **N (this experiment) and the variants tested:** N = 12: SMA lengths 5, 10, 15, 20, 25, 30, 40, 50, 75, 100, 150,
  200 (1d, long/flat, next-open execution, spot taker costs).
- **Selection criterion:** the highest net Sharpe (simple daily returns, rf = 0, √365) on the common window.
- **Cumulative trials on the SAME dataset** (Binance spot BTC/USDT, daily, overlapping dates):

| Experiment | Dataset (exchange, symbol, frequency) | Dates (UTC) | Variants (N) | Cumulative N |
|---|---|---|---|---|
| Phase 1 · 12 | Binance spot BTC/USDT, 1d built from 1h | 2018-01-08 → 2026-11-16 | SMA(20) 1d, **N unknown** (the rule was inherited, not logged as a search; 12 also ran it at 1h, 4h and 1w) | unknown (≥ 1) |
| 17 | Binance spot BTC/USDT, 1d | 2017-09-06 → 2025-11-30 | SMA(20), N = 1 (re-evaluation of the same rule) | unknown (≥ 2 tests, ≥ 1 distinct rule) |
| 18 | Binance spot BTC/USDT, 1d | common window (from the SMA(200)'s first tradeable day) → 2025-11-30 | 12 (SMA lengths above; the 20 is one of them) | unknown (≥ 14 tests, ≥ 12 distinct rules) |

## 6. Variants log

> *Blocks hidden multiple testing. With n independent variants and no edge, P(at least one looks significant at 5%) = 1 − 0.95^n
> (n = 10 → 40%, n = 20 → 64%). Correlated variants inflate this less, but every variant still counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Pre-registered grid of 12 SMA lengths | 2026-12-06 | brief | see section 7 |

- **Total variants tried (n):** 12 (section 5b).

## 7. Results

Common window: **2018-03-05 00:00 → 2025-11-30 00:00 UTC**, 2,827 daily returns (7.75 years; first SMA(200) signal at
the close of 2018-03-04), 0 missing candles, signal truncation test 12 lengths × 9 cuts / 0 mismatches. Reproduction
of notebook 17: 17,617.32 USDT (+0.002%), Sharpe 0.985 (+0.005), 166 round trips: passed. Simulated 1,000 USDT
accounts, net of costs.

### Findings

| Question | Figure | Window (UTC) | Measured / assumed / DERIVED |
|---|---|---|---|
| Grid winner (highest net Sharpe of 12) | SMA(40): Sharpe 1.21 ± 0.35; 29,295 USDT; CAGR 54.7%; max DD −50.5%; 92 round trips, 1,928 USDT of costs | common | measured |
| SMA(20) on the common window | Sharpe 0.76 ± 0.35 (rank 10 of 12); 6,204 USDT; max DD −66.8%, not recovered (≥ 1,742 days) | common | measured |
| Buy & hold on the common window | Sharpe 0.74 ± 0.36; 7,870 USDT; max DD −76.6% | common | measured |
| Spread of the 12 Sharpe ratios | 0.58 (SMA(5)) to 1.21 (SMA(40)); sd 0.196 annual | common | measured |
| Correlation of the 12 lengths | ρ̄ = 0.792 (pairs 0.587–0.973); effective N = 3.29 | common | measured / DERIVED |
| Noise bank (10,000 shuffles of the SMA(20)'s spells) | median Sharpe 0.44, sd 0.25, median σ 46.4%; best of 12: median 0.84 [p5 0.63, p95 1.13]; median best-of-N reaches B&H at N ≈ 6 and the winner at N ≈ 528 | common | measured (simulated) |
| SR₀ (N = 12, V of the 12 daily Sharpes) | 0.327 annual | common | DERIVED |
| DSR of the winner: main; (a) N_eff; (b) V = SE²; (d) bootstrap SE | 0.994; 0.998; 0.962; 0.987 (PSR 1.000; bootstrap / analytic SE 1.126) | common | DERIVED |
| (c) DSR vs n_trials (main V / V (b)) | N = 20: 0.9914 / 0.9377; N = 50: 0.9851 / 0.8770; N = 100: 0.9789 / 0.8175 | common | DERIVED |
| First N with DSR < 0.95 | winner: 904 (main V), 16 (V (b)); SMA(20): 4 (main V), 2 (V (b)); SMA(20) on 17's window, V (b): 6 | common; 17: 2017-09-06 → 2025-11-30 | DERIVED |
| Winner vs the best of 12 random (each length its own spells) | 95.5th percentile (seeds 18–22: 94.6–96.6); median of the max 0.92 (0.90–0.92), p95 1.21. Stricter than fair: the random strategies are shuffled independently (sharing only BTC's price) while the real SMAs have ρ̄ = 0.79, so 95.5 is probably a floor | common | measured (simulated) |
| SMA(20) vs its own random (reference) | 89.3rd percentile (seeds 88.2–90.2) | common | measured (simulated) |
| USDT on 1,000, winner (mean daily return × 365, not compounded) | 531 = 143 explained by the search + 388 ± 155 left (95%: 85 to 691); σ 43.7% | common | DERIVED |

### In-sample (common window; no out-of-sample in this notebook)

| Metric | Winner SMA(40) | Buy & hold | SMA(20) | Random (best of 12, median) |
|---|---|---|---|---|
| Net final equity | 29,295 USDT | 7,870 USDT | 6,204 USDT | — |
| Sharpe | 1.21 | 0.74 | 0.76 | 0.92 |
| Max drawdown | −50.5% | −76.6% | −66.8% | — |

### Out-of-sample

- Not run: the seen block (2025-12-01 → 2026-11-30) and the holdout (from 2026-12-01) are untouched.

### Bias checks done

- [x] No look-ahead (signal truncation: 12 lengths × 9 cuts, 0 mismatches; execution at the next open)
- [x] No survivorship bias (one asset chosen in advance)
- [x] Costs realistic (fee 0.10%/side assumed, measured spread; no funding on spot)
- [x] Variants counted (section 5b) and Deflated Sharpe computed (N = 12, plus sensitivities)

## 8. Deviations (post-inspection)

| Change (post-inspection) | Reason | Effect on result |
|---|---|---|
| Notebook order: the grid (brief section 7) runs before the noise curve (brief section 6) | the curve draws the winner's line, so the winner must exist first | none (same computations) |
| Extra rows: "N at which the noise median reaches the winner / buy & hold" (log-interpolated), and "share of subsets with max ≥ winner / buy & hold" | added when coding, to read the curve | none on any verdict |
| `psr` refactored to share `_psr_from_moments` / `_sharpe_se_from_moments` with `deflated_sharpe` | the DSR takes summary numbers, not returns; avoids duplicating the formula | none: every earlier test passes unchanged |
| Branch stacked on `feat/17-performance-metrics` | notebook 17's code (`psr`, `close_at_end`) is not on `main` yet | none; the PR should be merged after #22 |
| **After review:** `expected_max_sharpe` clipped at 0 (the raw formula turns negative just above N = 1) | reviewer: a DSR above the PSR for an effective N near 1 | none: every N used is 1 or ≥ 2, where the raw formula is positive (asserted in the notebook); the re-run reproduces every saved table |
| **After review:** wording of the empirical max-of-12 test: it drops normality but keeps the random strategies (near-)independent (they share only BTC's price), while the real SMAs move together (ρ̄ = 0.79), so the test is stricter than fair and the 95.5th percentile is probably a floor | reviewer point 1 | none on the verdict (H3 refuted, at the threshold, by the rule); not re-run with correlated random strategies |
| **After review:** "the DSR tests against a Sharpe of 0" reworded: the DSR assumes skill-less trials are centered at 0, while random timing with the same exposure is centered at about 0.44 (bank median) | reviewer point 2 | wording |
| **After review:** caveats added: H1's interval is computed after the selection (leans upward); the noise bank carries the SMA(20)'s 161 round trips vs the winner's 92, so "N ≈ 528" flatters the winner; the main V (correlated trials, small) and N = 12 (independent) pull in opposite directions | reviewer suggestions | wording |
| **After review:** `deflated_sharpe`'s first parameter renamed `sharpe` → `sr` (it hid the module's `sharpe()`) | reviewer suggestion | none |

## 9. Conclusion

- **Verdict:** H1 confirmed, firm (winner SMA(40); Sharpe − SMA(20) = 0.45, paired CI [0.08, 0.85], computed after the selection, so it leans upward); H2 refuted, at the
  threshold (DSR 0.994 ≥ 0.95; V (b) at N ≥ 20 flips it); H3 refuted, at the threshold (95.5th percentile; seeds
  94.6–96.6); H4 confirmed, firm (median max of 12 random 0.917 vs B&H 0.741; seeds +0.159 to +0.176).
- **Multiple testing:** N = 12 on this dataset (cumulative ≥ 14 tests, Phase 1's N unknown); DSR main 0.994 but it
  rests on the "kind" spread of 12 similar rules; the empirical max-of-12 test puts the winner at the edge of luck,
  and that test is stricter than fair (independent random strategies vs real SMAs with ρ̄ = 0.79), so its 95.5th
  percentile is probably a floor.
- **Key takeaways** *(max 5, each backed by a number):*
  1. The search picks SMA(40) (Sharpe 1.21, 29,295 USDT), not SMA(20) (0.76, rank 10 of 12); paired difference 0.45 [0.08, 0.85].
  2. The best of 12 random strategies has a median Sharpe of 0.92, above buy & hold's 0.74; with the SMA(20)'s 161 round trips shuffled, the median best-of-N reaches the winner only at N ≈ 528 (flattering the winner, which trades 92 times).
  3. DSR 0.994 (passes) and only the 95.5th percentile against the best of 12 random (edge of luck): the DSR assumes skill-less trials are centered at a Sharpe of 0, while random timing with the same exposure is centered at about 0.44 on the common window (bank median); the random test is stricter than fair (independent shuffles vs ρ̄ = 0.79), so 95.5 is probably a floor.
  4. The SMA(20)'s DSR falls below 0.95 from N = 4 (common window) or N = 6 (17's window, V (b)).
  5. In USDT on 1,000 (not compounded): 531 = 143 explained by the search + 388 ± 155 left; measured: 29,295 USDT, 1,928 USDT of costs.
- **What would change my mind:** the SMA(40) keeping a Sharpe clearly above the best of 12 random on the seen block.
- **Next step:** walk-forward selection of the length (pick on the past, grade on the next block), so the search is
  paid for out of sample instead of being deflated after the fact.
