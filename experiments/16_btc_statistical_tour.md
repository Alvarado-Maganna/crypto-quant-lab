# Experiment 16: A statistical tour of BTC (noise, autocorrelation, stationarity, volatility, co-movement)

<!--
Pre-registration template. Copy to experiments/<NN>_<short_name>.md.
Write sections 1, 3, 4 and 5 BEFORE writing any code or looking at any result.
Each section starts with the researcher bias it blocks; keep those lines when you copy the template.
-->

## 0. Header

- **Experiment ID:** 16
- **Title:** A statistical tour of BTC: sampling noise, autocorrelation, stationarity, volatility forecasts,
  correlation and cointegration (Phase 2, reorganized; replaces old notebooks 16–20 and 24)
- **Date created:** 2026-12-02
- **Status:** done (**exploratory, no hypotheses**; a descriptive notebook that builds tools, not a strategy)
- **Related notebook(s):** `notebooks/16_btc_statistical_tour.ipynb`; code in `src/metrics.py`
  (`standard_error`, `mean_ci`, `resample_indices`, `bootstrap_ci`, `years_needed`) and `src/volatility.py`
  (`ewma_variance_forecast`, `qlike_loss`, `mse_variance_loss`, `half_life`); tests in `tests/test_metrics.py`
  and `tests/test_volatility.py`. New dependency: `arch` 9.0.0 (GARCH).
- **Branch / PR:** `feat/16-btc-statistical-tour`

## 1. Hypothesis and economic rationale

> *Blocks HARKing (Hypothesizing After the Results are Known): the claim is fixed before the data speaks.*

- **Claim:** None. The notebook measures; it tests no claim. The two open questions it inherits (notebook 10's
  next-day return after near-ATH days; notebook 15's σ 1h vs 1d gap) are **measured, not resolved**.
- **Why the edge would exist:** Not applicable: no strategy and no edge are studied.

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3, 4 and 5 written before any code or results?** no — date: 2026-12-02
- No prior hypotheses were recorded → **EXPLORATORY**. The parameters in section 4 were fixed in the brief
  before running (not tuned).

## 3. Data

> *Blocks data snooping: the out-of-sample window is fixed now, so it cannot be moved to where results look good.*

- **Source / exchange / symbols / quote currency:** Binance spot BTC/USDT (1d main series; 1h in section 2 only)
  and ETH/USDT (1d), Binance USDⓈ-M perpetual BTCUSDT (1d last-trade and mark-price candles, funding rate) in
  sections 3 and 5 only; via `src/data/ohlcv.py` and `src/data/funding.py` (public endpoints). Quote USDT (not
  treated as USD).
- **Frequency and window (UTC, cut-off D3):** everything ends on **2025-11-30** (1d: last candle opens
  2025-11-30; 1h: 2025-11-30 23:00). Spot from 2017-08-17 (3,028 daily candles; 72,540 hourly from 04:00); perp
  from 2019-09-08 (2,276 daily candles; mark-price candles only from 2019-12-23, 2,170); funding 2019-09-10 08:00
  → 2025-11-30 16:00 (6,821 payments, all 8 h apart, 0 "Special" rows). Requests stop at 2025-12-01 00:00
  (excluded); an `assert` after **each** load checks max(timestamp) ≤ 2025-11-30 23:59 UTC.
- **Known data issues:** hourly: 28 gaps, 128 missing hours, last one ending 2023-03-24 (same as notebook 15);
  daily and perp: none.
- **In-sample:** 2017-08-17 → 2025-11-30 (3,027 daily / 72,511 hourly log returns).
- **Seen block (2025-12-01 → 2026-11-30) and holdout (from 2026-12-01):** not downloaded, not used.
- **Validation inside in-sample:** GARCH is fitted on a growing window that ends before each month it forecasts
  (asserted); EWMA and rolling σ use only earlier returns.

## 4. Method

> *Blocks tuning after the fact: every parameter is written down before the first run.*

- **Rule:** none (no trading rule). Parameters fixed in the brief: bootstrap block 20 days (sensitivity 5 and
  60), 5,000 resamples, seed 16; ACF lags 1–50; EWMA λ = 0.94; rolling correlation 90 days; level 95%
  (z = 1.96); target t = 2. Money: 1,000 USDT reference; log ℓ → 1,000 × (e^ℓ − 1); simple r → 1,000 × r;
  losses L → 1,000 × (1 − e^(−L)); 1 bp = 0.10 USDT.
  1. Noise vs signal: mean daily log return per year with SE, analytic, i.i.d. and circular block bootstrap
     intervals (percentile); years needed = (2 / Sharpe)²; notebook 10's near-ATH condition reproduced exactly
     (drawdown from the running max of closes ≥ −10%, next-day **simple** return) against two nulls (mean 0;
     mean equal to all days); yearly VaR / ES 99% with block intervals and exceedance counts.
  2. ACF of r, |r|, r² (1d, 1h) with ±1.96/√n and the clustering-robust band; Ljung-Box at 10 and 20 lags;
     lag-1 by year; σ 1h vs 1d decomposed with the variance ratio of 24-hour sums and the ACF identity
     VR = 1 + 2 Σ (1 − k/24) ρ_k.
  3. ADF and KPSS (statsmodels, AIC / automatic lags) on log price, log returns and funding; mean and σ by year;
     z-score look-ahead demo (whole window vs growing window).
  4. One-step σ forecasts: rolling 30 d, EWMA 0.94, GARCH(1,1) (`arch`, normal, constant mean) refitted
     monthly on a growing window (first fit after 365 returns); QLIKE and MSE against r² by year; QLIKE
     difference with a block interval; sizing 1,000 × 0.02 / σ̂ capped at 1,000.
  5. Rolling 90-day BTC–ETH return correlation; worst 5% of BTC days vs the rest, with a bivariate-normal
     benchmark (500 simulations); 1,000 pairs of independent random walks; Engle-Granger on log prices (both
     directions) whole window and fixed sub-periods; perp vs spot basis.
- **Timing:** not applicable. Returns are dated by their second candle; forecasts for day t use data up to t−1.
- **Costs:** none charged. The sizing tool's turnover is reported, not costed (stated in the notebook).
- **Sizing / risk controls / benchmarks:** not applicable (no strategy).
- **Bias checks planned:** D3 asserts; GARCH train window < forecast month (asserted); past-only forecasts; the
  near-ATH condition flagged as data-snooped.

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample.*

Not applicable: exploratory, no hypotheses. Nothing is judged against a criterion.

## 6. Variants log

> *Blocks hidden multiple testing. With n independent variants and no edge, P(at least one looks significant at 5%) = 1 − 0.95^n
> (n = 10 → 40%, n = 20 → 64%). Correlated variants inflate this less, but every variant still counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Brief as given (sections 0–6) | 2026-12-02 | — | run |
| 1 | Perp vs spot: Engle-Granger replaced by ADF on the log basis with β = 1 | 2026-12-02 | statsmodels `coint` returned t = −∞ (collinear pair, "not reliable") | perp rows now have finite statistics; BTC–ETH rows unchanged |
| 2 | Layout and formatting only (legend positions, tiny p-values as "< 1e-10", 1c wording) | 2026-12-02 | readability after a run | no number changed |
| 3 | Reviewer fixes: VR block intervals (20 / 5 / 60); GARCH − EWMA and MSE differences with block intervals; normal-simulation range in C1; half-lives "n/a" with p where not rejected; `years_needed` returns NaN for Sharpe ≤ 0; Findings strings computed; notes on multiple intervals, Ljung-Box, near-ATH n; Limitations made general (+ measured `arch` `.fix()` leak); takeaways 3–5, README reworded | 2026-12-03 | review of the branch | no earlier number changed; new intervals added; wording no longer claims a higher tail correlation than on other days, nor GARCH beating EWMA |

- **Total variants tried (n):** 1 analysis. The near-ATH condition (section 1c) comes from notebook 10, where it
  was one of 13 label rows chosen after looking: that multiple testing is inherited and stated, not corrected.

## 7. Results

> *Blocks cherry-picking: every question gets a figure, a sample size, and an honest source label.*

### Findings

Window = 2017-08-18 → 2025-11-30 (3,027 daily log returns) unless stated.

| Question | Figure | n (observations or episodes) | Measured vs. assumed |
|---|---|---|---|
| Window / D3; seen block or holdout used? | all series end ≤ 2025-11-30 23:59 UTC (asserted after each load); no | 6 downloads | assumption (D3) / measured |
| 1a Mean daily log return, whole window | 10.1 bps (1.01 USDT/day on 1,000), SE 6.6, t 1.53; 95% analytic −2.9 … 23.0, block-20 −3.1 … 23.5 bps | 3,027 days | measured |
| 1a Years whose block-20 interval excludes 0 | 1 of 9 (2023); 0.45 expected by chance if every mean were 0 | 136–366 days per year | measured |
| 1b BTC Sharpe; years needed for t = 2 | 0.53 → 14.2 years; 8.29 available | 3,027 days | DERIVED (no risk-free, no costs, i.i.d.) |
| 1c (i) Next-day simple return after near-ATH vs 0 | 34.7 bps (3.47 USDT); p 0.010 i.i.d., 0.028 block-20 (4.4 … 66.2 bps); block-60 −1.1 … 71.6 | 607 days, 42 episodes | measured (data-snooped condition) |
| 1c (ii) Near-ATH minus all days | 18.1 bps (1.81 USDT); p 0.140 i.i.d.; block-20 −8.2 … 45.4 bps | 607 of 3,027 days | measured |
| 1d ES 99% 2020 with block-20 interval; days beyond whole-window VaR 99% (10.45%) | 20.2% (7.3 … 40.6%); 2017–2025: 3, 10, 4, 2, 5, 7, 0, 0, 0 (≈ 3.7 expected per full year) | one year each | measured |
| 2a Daily ACF of r: lags outside band (robust band); Ljung-Box p(10) | 6 of 50 (4) vs 2.5; lag 1 −0.051; p 0.0057 | 3,027 days | measured |
| 2a ACF of \|r\|: lags outside band, 1d / 1h | 50 / 50 of 50; lag 1 0.168 / 0.315 | 3,027 / 72,511 | measured |
| 2a Hourly ACF of r | 20 of 50 outside (7 robust); lag 1 −0.044 | 72,511 hours | measured |
| 2c σ 1h 73.9% vs 1d 69.4% | VR 0.881, block-20 interval 0.798–0.978 (block 5: 0.796–0.980; block 60: 0.779–1.004); ACF-implied 0.888 (same data: locates the gap, not independent evidence); of the −4.48 pp gap: hourly ACF lags 1–23 95%, gaps / window 1%, unexplained 7%, other days −3% | 2,998 complete days | measured (ACF part DERIVED) |
| 3 ADF / KPSS at 5% | log price non-stationary by both (ADF p 0.66); returns stationary by both; funding: ADF stationary, KPSS not | 3,028 / 3,027 days; 6,821 payments | measured |
| 3 Look-ahead z: opposite sign whole-window vs growing window | log price 32.9% of days; returns 0.9% | 2,998 / 2,997 days | measured |
| 4 Mean QLIKE rolling / EWMA / GARCH; differences with block-20 intervals | 3.497 / 3.387 / 3.338; GARCH − rolling −0.158 (−0.279 … −0.050); GARCH − EWMA −0.049 (−0.125 … 0.019); MSE differences: every interval contains 0; best by year GARCH 5, EWMA 3 of 8 | 2,648 days, 2018-09-01 → 2025-11-30 | measured |
| 4 GARCH persistence, last monthly fit | α + β 0.9717, half-life 24.2 days; range 0.940–0.998 over 87 refits | 2,997 returns to 2025-10-31 | measured (model fit) |
| 4 Sizing to 20 USDT per forecast σ: realized daily P&L σ by year | GARCH 15.0–22.0 USDT; fixed 1,000: 22.0–42.4 USDT | 2,648 days | measured (no costs) |
| 5 BTC–ETH return correlation: all / worst 5% BTC days / normal-implied | 0.793 / 0.800 / 0.429 (middle 95% of 500 sims 0.297–0.555); worst − other days +0.093, block-20 −0.106 … +0.197 (contains 0); rolling 90 d 0.03–0.96 | 3,027 / 152 days | measured / DERIVED |
| 5 Independent random walks with \|corr\| > 0.5: levels vs steps | 40.2% vs 0.0% | 1,000 pairs × 3,027 steps | simulated |
| 5 Engle-Granger BTC–ETH (both directions) | whole p 0.32 / 0.30; sub-periods 0.16–0.79 / 0.39–0.71; no half-life reported (null not rejected) | 3,028 days | measured (in-sample β) |
| 5 Perp vs spot basis; ADF on log basis (β = 1) | mean −1.18 bps (σ 6.77; −0.12 USDT on 1,000); p 8.4e-09 whole, rejected in 2019–2021 and 2024–2025, not in 2022–2023 (p 0.20; mark 0.64); half-life 1.1 d (mark: 2.8 d) | 2,276 days (mark 2,170) | measured (post-inspection test) |

Tables and figures: `data/16_btc_statistical_tour/outputs/*_20261203T024543Z.*` (gitignored; earlier stamps are
development runs, kept, not overwritten).

### In-sample / Out-of-sample

Not applicable: no strategy, no benchmark comparison.

### Bias checks done

- [x] No look-ahead in forecasts *(rolling σ shifted by 1; EWMA uses rows before t; GARCH fit ends before its
      month, asserted)*; whole-window statistics labelled descriptive; look-ahead demo in section 3
- [x] Seen block and holdout not requested *(D3 assert after every load)*
- [x] No survivorship bias *(assets fixed in advance; not a cross-section)*
- [ ] Costs realistic — not applicable (no trades; sizing turnover shown, not costed)
- [x] Variants counted (section 6); inherited data snooping of the near-ATH condition stated

## 8. Deviations (post-inspection)

> *Blocks silent revisions: anything decided after seeing results is labeled, explained, and stays secondary.
> The pre-specified version remains the primary result.*

| Change (post-inspection) | Reason | Effect on result |
|---|---|---|
| Hourly ACF on the series joined across the 28 dropped gap returns | Gaps found in notebook 15; ACF needs a series without NaN | 28 of 72,510 lag-1 pairs are more than 1 hour apart |
| Perp vs spot tested with ADF on ln perp − ln spot (β fixed at 1) instead of Engle-Granger | `coint` returned t = −∞ on a near-collinear pair | Finite test statistics; BTC–ETH unaffected |
| Half-lives shown only where the test rejects at 5%, otherwise "n/a" with the p-value | A spread with a unit root has no half-life (review) | All BTC–ETH rows and perp P2 now "n/a" |
| Intervals added for VR and for GARCH − EWMA; normal-simulation range in C1 | Review: point estimates were read as conclusions | VR < 1 holds with blocks of 5 and 20 days, not 60; GARCH vs EWMA not distinguishable; tail correlation above the normal, not above other days |

## 9. Conclusion

> *Blocks recency and narrative bias: the verdict is judged against section 5 only, not against how the results feel.*

- **Verdict:** not applicable (exploratory; no hypotheses).
- **Multiple testing:** no selection among variants here; the near-ATH condition carries notebook 10's.
- **Key takeaways** *(max 5, each backed by a number):*
  1. Mean daily log return 10.1 bps (t 1.53; block interval −3.1 … 23.5 bps); 1 of 9 years excludes 0; Sharpe
     0.53 needs 14.2 years for t = 2 vs 8.3 available.
  2. Near-ATH next-day mean 34.7 bps: p 0.010 i.i.d., 0.028 block-20; the block-60 interval contains 0;
     vs all days +18.1 bps, p 0.14. Open, and snooped.
  3. Strong memory in the size of moves (|r|: 50 of 50 lags), much weaker in the sign (r: 6, 4 robust). The
     1h vs 1d σ gap matches a small within-day cancellation: VR 0.881, block-20 interval 0.798–0.978 (block 60
     reaches 1.004); stability not tested.
  4. Price non-stationary, returns stationary; GARCH persistence 0.972 (half-life 24 d). By QLIKE, GARCH and
     EWMA beat the rolling σ but are close to each other (GARCH − EWMA −0.049, interval −0.125 … 0.019); sizing
     keeps daily P&L σ at 15–22 USDT vs 22–42 fixed.
  5. BTC–ETH return correlation 0.79; on BTC's worst 5% days 0.80 vs 0.43 normal-implied (sims 0.30–0.56), but
     not higher than on other days (gap interval contains 0); no cointegration (p 0.30–0.32); perp basis −1.18 bps,
     half-life 1.1 d, unit root not rejected in 2022–2023.
- **What would change my mind:** not applicable.
- **Next step:** use these tools (block bootstrap, years needed, GARCH σ, past-only z) in the first
  pre-registered experiments; the near-ATH question needs a fresh, pre-registered test on data not yet seen.
