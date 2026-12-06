# Experiment 17: Performance metrics: three drivers graded with the same scorecard

<!--
Pre-registration template. Copy to experiments/<NN>_<short_name>.md.
Write sections 1, 3, 4 and 5 BEFORE writing any code or looking at any result.
Each section starts with the researcher bias it blocks; keep those lines when you copy the template.
-->

## 0. Header

- **Experiment ID:** 17
- **Title:** Performance metrics (Phase 2, M8): buy & hold, SMA(20) and a random benchmark graded with the same
  metrics, on the same window, after costs
- **Date created:** 2026-12-05
- **Status:** done (pre-registered; 4 hypotheses: 4 confirmed, H1 and H4 at the edge of simulation noise; H4 "at the threshold"). Reviewer report: `experiments/17_performance_metrics_review.md`
- **Related notebook(s):** `notebooks/17_performance_metrics.ipynb`; code in `src/metrics.py` (`annualize_sharpe`,
  `sharpe`, `sortino`, `downside_deviation`, `cagr`, `drawdown_series`, `max_drawdown`, `drawdown_durations`,
  `calmar`, `sharpe_standard_error`, `psr`) and `src/long_flat.py` (`close_at_end`); tests in
  `tests/test_metrics.py` and `tests/test_long_flat.py`.
- **Branch / PR:** `feat/17-performance-metrics`

## 1. Hypothesis and economic rationale

> *Blocks HARKing (Hypothesizing After the Results are Known): the claim is fixed before the data speaks.*

This phase builds **tools, not strategies**. Nothing is optimized and nothing is recommended for trading. The
four hypotheses were fixed in the brief before any code ran (translated from Spanish, wording kept):

- **H1:** The net SMA(20) does not beat the random benchmark with the same exposure and the same trades.
  *Refuted if* the SMA's net Sharpe is at or above the 95th percentile of the random runs.
- **H2:** With simple returns, the PSR (SR* = 0) of buy & hold passes 0.95; with log returns, it does not.
  *Refuted if* both land on the same side of 0.95. (Simple answers "does the average day win?"; log answers
  "does the balance grow?")
- **H3:** The SMA has a shallower maximum drawdown than buy & hold, but the Sharpe difference between the two
  fits inside their errors. *Refuted if* the SMA's drawdown is equal or worse, or if the Sharpe difference is
  clear (95% CI of the difference excludes 0; paired circular block bootstrap on the same days).
- **H4:** The analytic error and the bootstrap error agree (±20%) for buy & hold and differ more for the SMA.
  *Refuted if* the opposite happens or if they agree for both.

- **Why:** a trend rule that sits out part of the market should cut the deepest falls (H3), but its timing may
  be no better than luck once the time in the market and the number of trades are held fixed (H1). Daily
  returns of a volatile asset have a mean of simple returns above the mean of log returns by about σ²/2, so the
  two can tell different stories (H2). The SMA's returns switch between "zero" and "BTC" in long runs, which is
  the kind of dependence the i.i.d. analytic error ignores and the block bootstrap keeps (H4).

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3, 4 and 5 written before any code or results?** yes — date: 2026-12-05 (hypotheses and every
  method choice fixed in the brief).

## 3. Data

> *Blocks data snooping: the out-of-sample window is fixed now, so it cannot be moved to where results look good.*

- **Source / exchange / symbols / quote currency:** Binance spot BTC/USDT, 1d candles (open time 00:00 UTC),
  through `src/data/ohlcv.py`, reusing notebook 16's cache. Quote USDT (not treated as USD).
- **Frequency and window (UTC, cut-off D3):** candles 2017-08-17 → 2025-11-30. Common start = first day on
  which the SMA(20) has a valid signal and can trade; every driver starts and ends on the same days with
  1,000 USDT. Asserts: no row ≥ 2026-12-01 (holdout) is loaded; the analysis frame ends on or before 2025-11-30.
- **Known data issues:** none expected on 1d (notebook 16: no missing daily candles); checked again.
- **In-sample:** the whole window (descriptive grading, nothing is fitted).
- **Seen block (2025-12-01 → 2026-11-30) and holdout (from 2026-12-01):** not used.

## 4. Method

> *Blocks tuning after the fact: every parameter is written down before the first run.*

- **Drivers:** (1) buy & hold; (2) SMA(20): exactly notebook 12's rule (`sma_signal`: long if close > SMA(20) of
  closes, else flat), signal at the close of day t, position from day t+1 (`build_segments(..., "next_open")`:
  traded at the open of t+1); (3) random: 1,000 paths, seed 17, the SMA's long spells and flat spells
  shuffled separately and interleaved from the same first state (`shuffle_spells`), so the number of trades and
  the time in the market are exactly the SMA's.
- **Costs:** `src/costs.py`, spot taker: fee 0.10% per side (assumed, Binance VIP 0) plus the measured spread +
  impact at the traded size (notebook 07; ≤ ~0.1 bps per side at the traded sizes, negligible). Buy & hold pays
  the entry on the first day and the exit on the last; the SMA and the random paths pay on every position
  change, and a position open on the last day is sold then (`close_at_end`). No funding (spot).
- **Sizing:** 100% of equity while long (`fraction_all_in`), 1x, no leverage.
- **Metrics (fixed in advance):** rf = 0; annualization with 365 days (mean × 365, σ × √365); σ with ddof = 1.
  Sharpe and Sortino from **simple** daily returns of the **net** equity curve (main); log returns as
  sensitivity. Sortino threshold 0, downside deviation = sqrt(mean(min(r, 0)²)) over all days. CAGR =
  (final / initial)^(365 / days) − 1. Drawdown from the running peak of the equity curve; durations
  peak → trough and peak → recovery, "not recovered" (censored) if still open at the end. Calmar = CAGR /
  |max drawdown| over the whole window. Sharpe error: analytic with skewness and kurtosis (PSR formula,
  Mertens 2002 / Bailey & López de Prado 2012), daily and annualized × √365 (main); Lo (2002) i.i.d. normal as
  reference; circular block bootstrap with notebook 16's block of 20 days, 5,000 resamples, seed 17, as a check
  (flag when it differs from the analytic error by more than 20%). PSR with SR* = 0.
- **Risk controls:** none (no trading; grading only).
- **Benchmarks:** buy & hold and the random benchmark are part of the design.
- **Bias checks planned:** signal truncation test (no look-ahead); holdout assert; same window and same costs
  for every driver.

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample.*

| Hypothesis | Confirmed | Refuted | Inconclusive |
|---|---|---|---|
| H1 | SMA net Sharpe < 95th percentile of the random runs | SMA net Sharpe ≥ 95th percentile | — |
| H2 | B&H PSR(simple) > 0.95 and PSR(log) ≤ 0.95 | both on the same side of 0.95; *(post-inspection: added when coding, not in the brief)* also the opposite split (simple ≤ 0.95 < log) | — |
| H3 | SMA max DD shallower **and** paired 95% CI of the Sharpe difference contains 0 | SMA DD equal or worse, or CI excludes 0 | — |
| H4 | analytic vs bootstrap within ±20% for B&H **and** > 20% apart for the SMA | the opposite, or within ±20% for both | *(post-inspection: added when coding, not in the brief)* > 20% apart for both |

## 6. Variants log

> *Blocks hidden multiple testing. With n independent variants and no edge, P(at least one looks significant at 5%) = 1 − 0.95^n
> (n = 10 → 40%, n = 20 → 64%). Correlated variants inflate this less, but every variant still counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Pre-registered version (SMA length 20 only, no other lengths searched) | 2026-12-05 | brief | see section 7 |

- **Total variants tried (n):** 1 rule (the SMA(20) of notebook 12, inherited, not re-tuned).

## 7. Results

Window: **2017-09-06 00:00 → 2025-11-30 00:00 UTC**, 3,007 daily returns (3,007 calendar days, 8.24 years), 0
missing candles, signal truncation test 9 cuts / 0 mismatches. Simulated 1,000 USDT accounts, net of costs.

### Findings

| Question | Figure | n (observations or episodes) | Measured vs. assumed |
|---|---|---|---|
| Buy & hold: final equity, CAGR | 20,754 USDT; 44.5% | 3,007 days | measured |
| SMA(20): final equity, CAGR | 17,617 USDT; 41.7% | 3,007 days | measured |
| Buy & hold: max DD | −83.2% (3,640 USDT lost from a 4,374 peak, 2017-12-17 → 2018-12-16); 364 days to the trough, 1,074 to recovery | 1 episode | measured |
| SMA(20): max DD | −66.8% (16,621 USDT lost from a 24,879 peak, 2021-02-22 → 2023-01-06); 683 days to the trough, **not recovered** (≥ 1,742 days, censored) | 1 episode | measured |
| Sharpe (rf = 0, simple) ± analytic SE; PSR | B&H 0.88, standard error 0.35 (95% interval ±0.69), PSR 0.994; SMA 0.98, standard error 0.34, PSR 0.998 | 3,007 days | measured; SE DERIVED |
| Sortino; Calmar | B&H 1.30, 0.53; SMA 1.58, 0.62 | 3,007 days / 1 episode | measured |
| Costs paid | B&H 21.95 USDT (2 sides); SMA 3,421.02 USDT (332 sides) | sides | measured (fee assumed) |
| Final equity before costs (same runs at cost 0; post-inspection) | B&H 20,795 USDT; SMA 24,574 USDT; random median 5,019 [p5 886, p95 29,248] | 3,007 days | measured |
| Random: median Sharpe [p5, p95] | 0.56 [0.15, 1.00]; SMA at the 94.6th percentile, 5.4% of random ≥ SMA | 1,000 paths | measured (simulated) |
| Sharpe SMA − B&H, paired block bootstrap 95% | 0.10 [−0.41, 0.59] | 3,007 days, 5,000 resamples | measured |
| SE bootstrap / analytic | B&H 1.054; SMA 1.201 | 5,000 resamples | measured |
| B&H PSR simple (does the average day win?) vs log (does the balance grow?) | 0.994 vs 0.933 (Sharpe 0.88 vs 0.53) | 3,007 days | DERIVED |

### In-sample (the whole window; no out-of-sample in this notebook)

| Metric | SMA(20) | Buy & hold | Simple model | Random (median) |
|---|---|---|---|---|
| Net return | +1,662% (17,617 USDT) | +1,975% (20,754 USDT) | — | +260% (3,601 USDT) |
| Sharpe | 0.98 | 0.88 | — | 0.56 |
| Max drawdown | −66.8% | −83.2% | — | −75.0% |

### Out-of-sample

- Not run: the seen block (2025-12-01 → 2026-11-30) and the holdout (from 2026-12-01) are untouched.

### Bias checks done

- [x] No look-ahead (signal truncation: 9 cuts, 0 mismatches; execution at the next open, notebook 12's `next_open`)
- [x] No survivorship bias (one asset chosen in advance, BTC/USDT)
- [x] Costs realistic (fee 0.10%/side assumed, measured spread; slippage ≈ impact ≈ 0 at 1,000 USDT; no funding on spot)
- [x] Variants counted: 1 rule (SMA length 20, inherited from notebook 12, not tuned); no Deflated Sharpe needed

## 8. Deviations (post-inspection)

| Change (post-inspection) | Reason | Effect on result |
|---|---|---|
| Section 7b: binomial band of the share of random ≥ SMA; after review, sensitivity only, the bootstrap / analytic ratio with 5 additional seeds (18–22) | H1 and H4 landed next to their thresholds | None on the verdicts (they stay as pre-registered). H1 band 4.0%–6.8% straddles 5%. SMA ratio 1.142–1.217: 1 seed above 1.20, 4 at or below (buy & hold 1.018–1.055: 0 above). H4 labeled "at the threshold" in Findings. |
| Verdict branches H2 "refuted (opposite split)" and H4 "inconclusive" | added when coding, not in the brief (reviewer point 8) | None: neither branch applies |
| Random benchmark recovery durations: median / percentiles from recovered paths only, with the share not recovered (38.6% for the max DD, 50.3% for the longest time under water) | reviewer point 3: unrecovered durations are only lower bounds | Labeled "optimistic bias"; no verdict uses them |
| `close_at_end` added to `src/long_flat.py` (not a post-inspection change: written before the first run) | `run_long_flat` marks an open position without an exit cost; the brief asks buy & hold to pay its exit on the last day | Buy & hold pays ≈ 20.95 USDT more (fee + spread at ≈ 20.8k USDT); the SMA and random paths pay their exit if long on the last day |
| Table A1: final equity before costs (same runs, cost 0) | owner's post-inspection request: show what costs took, compounded | None on any figure or verdict. SMA 24,574 → 17,617 USDT net; B&H 20,795 → 20,754 |
| Findings: firmness column (computed from section 7b) | owner's post-inspection request | None on the verdicts: H2 and H3 firm; H1 and the SMA part of H4 at the threshold |
| Limitations: reconciliation with notebook 12 | owner's post-inspection request: 12 reported B&H 34.67% and SMA 23.1% | None. Same costs per side; different windows: 12's 34.67% is spot B&H on its perp window (2020-01-27 → 2026-11-16), its 23.1% the 1d SMA on its spot full window (2018-01-08 → 2026-11-16, B&H 17.03% there); here 2017-09-06 → 2025-11-30 |
| Key takeaway 1: USDT lost from the peak | owner's post-inspection request | None: wording; the SMA lost more USDT (16,621 vs 3,640) despite a shallower % drawdown |
| Spread + impact included next to the 0.10% fee (choice before running) | `src/costs.py` spot taker, as in notebook 12 | ≤ ~0.1 bps per side at the traded sizes (up to ≈ 25k USDT): negligible |

## 9. Conclusion

- **Verdict:** H1 confirmed (SMA Sharpe 0.985 < random p95 0.997); H2 confirmed (B&H PSR 0.994 simple vs 0.933
  log); H3 confirmed (max DD −66.8% vs −83.2%, Sharpe difference CI [−0.41, 0.59] contains 0); H4 confirmed (ratio
  1.054 for B&H, 1.201 for the SMA: **at the threshold**). H1 and H4 sit inside their simulation noise (section 8).
- **Multiple testing:** one rule, no search; the four hypotheses are descriptive checks, not trading claims.
- **Key takeaways** *(max 5, each backed by a number):*
  1. Buy & hold ended richer (20,754 vs 17,617 USDT) with a deeper drawdown in % (−83.2% vs −66.8%) but a smaller
     one in USDT lost from the peak (3,640 vs 16,621, from a 4,374 vs a 24,879 USDT peak); the SMA paid
     3,421 USDT of costs over 332 sides and its max drawdown is not recovered after ≥ 1,742 days.
  2. Sharpe ratios have a standard error of 0.35 on 3,007 days (95% interval ±0.69); the paired difference (0.10, CI −0.41 to 0.59) is noise.
  3. The SMA's timing is at the 94.6th percentile of random timing with the same exposure: at the edge of luck.
  4. Simple vs log returns change buy & hold's Sharpe from 0.88 to 0.53 and its PSR from 0.994 to 0.933.
  5. The analytic and bootstrap errors agree for buy & hold (1.05) and less for the SMA (1.20), but that last gap
     is at the threshold: 4 of 5 additional seeds (18–22) give 1.20 or less (range 1.14–1.22).
- **What would change my mind:** an SMA Sharpe clearly above the random 95th percentile on the seen block, or a
  paired Sharpe difference whose interval excludes 0.
- **Next step:** reuse these metrics in the Phase 4 backtester; grade any future rule against the same three
  drivers.
