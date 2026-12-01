# Experiment 15: Return distributions and fat tails (BTC/USDT and ETH/USDT, Binance spot, 1d and 1h)

<!--
Pre-registration template. Copy to experiments/<NN>_<short_name>.md.
Write sections 1, 3, 4 and 5 BEFORE writing any code or looking at any result.
Each section starts with the researcher bias it blocks; keep those lines when you copy the template.
-->

## 0. Header

- **Experiment ID:** 15
- **Title:** Return distributions and fat tails: moments, tail counts, concentration, historical VaR / ES (Phase 2, M2)
- **Date created:** 2026-12-01
- **Status:** done (**exploratory, no hypotheses**; a descriptive notebook, not a strategy)
- **Related notebook(s):** `notebooks/15_return_distributions.ipynb`; code in `src/metrics.py`
  (`moments`, `normal_tail_probability`, `historical_var_es`, `normal_var_es`, `consecutive_log_returns`;
  tests in `tests/test_metrics.py`)
- **Branch / PR:** `feat/15-return-distributions`

## 1. Hypothesis and economic rationale

> *Blocks HARKing (Hypothesizing After the Results are Known): the claim is fixed before the data speaks.*

- **Claim:** None. The notebook measures how the return distribution departs from a normal; it tests
  no claim.
- **Why the edge would exist:** Not applicable: no strategy and no edge are studied.

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3, 4 and 5 written before any code or results?** no — date: 2026-12-01
- No prior hypotheses were recorded → **EXPLORATORY**. Nothing is presented as confirmed.

## 3. Data

> *Blocks data snooping: the out-of-sample window is fixed now, so it cannot be moved to where results look good.*

- **Source / exchange / symbols / quote currency:** Binance spot BTC/USDT and ETH/USDT (quote USDT;
  USDT is not treated as USD), via `src/data/ohlcv.py` (ccxt, public endpoint). Only closed candles.
- **Frequency and window (UTC):** 1d (3,393 candles each, 2017-08-17 → 2026-11-30) and 1h (81,300
  candles each, 2017-08-17 04:00 → 2026-11-30 23:00; the hourly series starts at 04:00).
- **Known data issues:** daily: none (0 gaps, duplicates, out-of-order, prices ≤ 0). Hourly: **28 gaps,
  128 missing hours** (longest 33 h, 2018-02-09), at the same hours for BTC and ETH, all between 2017 and
  2023-03-24 (Binance maintenance). Not filled (section 8).
- **In-sample (main window):** 2017-08-17 → 2025-11-30 (hourly: up to the candle opening 2025-11-30
  23:00); 3,027 daily / 72,511 hourly returns per asset.
- **Seen block:** 2025-12-01 → 2026-11-30 (365 daily / 8,760 hourly returns): **seen — descriptive only,
  not a clean holdout**.
- **Out-of-sample (final test):** every candle opening on or after 2026-12-01 00:00 UTC — not downloaded,
  not used (`END_UTC` excluded; asserted in the notebook).
- **Validation inside in-sample:** not applicable (nothing is fitted).

## 4. Method

> *Blocks tuning after the fact: every parameter is written down before the first run.*

- **Rule:** none (no trading rule). Measures on log returns ln(P_t/P_{t−1}) between consecutive candles:
  - Moments: n, mean, σ (ddof = 1; annualized √365 daily, √8760 hourly), skewness g1 = m3/m2^1.5, excess
    kurtosis g2 = m4/m2² − 3 (normal = 0) and raw kurtosis g2 + 3 (normal = 3).
  - Histogram with a normal of the same mean and σ (log y) and QQ-plot against the normal.
  - Tail counts |z| > 3, 4, 5 (and per side) vs n × normal probability, with z from (1) whole-window mean
    and σ (descriptive) and (2) past-only mean and σ: 365 daily / 720 hourly returns, shifted by 1.
  - BTC 1d days with log ≤ −12% and simple ≤ −12%: z with σ = 2.4% (assumption, notebook 13; mean 0) and
    with the whole-window mean and σ; normal frequency as "once every X years" (365 days/year); count per
    calendar year. σ = 2.4% = notebook 13's 30-day σ of simple daily returns ending 2026-11-29 (2.37%;
    inside the seen block; percentile p32, a calm period).
  - Concentration (1d): share of the total log return from the N best / worst days (N = 5, 10, 20, 50),
    totals excluding them (log and USDT on 1,000), counts per calendar year, contribution of each year
    (2020 highlighted; total with and without 2020), share of the 20 best days within ±7 days of one of
    the 20 worst.
  - Historical VaR / ES 95% and 99% (1d and 1h; empirical quantile with linear interpolation, ES = mean at
    or below it) vs a normal with the same mean and σ (DERIVED); BTC 1d VaR / ES 99% by calendar year.
    USDT on 1,000: VaR = 1,000 × (1 − e^(−VaR)); ES = average money loss 1,000 × (1 − e^ℓ) over the tail
    (normal: lognormal partial mean).
- **Timing:** not applicable. A return is dated by its second candle.
- **Costs:** none. USDT figures are arithmetic on prices, not a backtest (stated in the notebook).
- **Sizing / risk controls / benchmarks:** not applicable (no strategy).
- **Bias checks planned:** the whole-window z and moments use the whole window (descriptive, stated);
  the past-only z uses only earlier returns (rolling window shifted by 1). The holdout is never requested.

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample.*

Not applicable: exploratory, no hypotheses. Nothing is judged against a criterion.

## 6. Variants log

> *Blocks hidden multiple testing. With n independent variants and no edge, P(at least one looks significant at 5%) = 1 − 0.95^n
> (n = 10 → 40%, n = 20 → 64%). Correlated variants inflate this less, but every variant still counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Brief as given (sections a–g, six figures) | 2026-12-01 | — | run |
| 1 | Chart layout only (figure 3 y axes not shared; legends moved); Q1 row label merged; D2 small probabilities in scientific notation; text fix "3–4" → "2–4 days" in a Findings row | 2026-12-01 | readability after the first run | no number changed (tables identical across runs) |
| 2 | Reviewer fixes: ES in USDT as the average money loss (was the log ES converted); added D3 (−12% days per year) and T2 (past mean vs mean 0 centre); DERIVED tags on T1 expected columns; σ = 2.4% source stated; takeaways 3 and 5 and Limitations reworded | 2026-12-01 | review of the branch | ES in USDT lower (BTC 1d ES 99%: 135.2 → 133.3); every other number unchanged |

- **Total variants tried (n):** 1 analysis (no performance metric is selected among variants; no
  multiple-testing issue).

## 7. Results

> *Blocks cherry-picking: every question gets a figure, a sample size, and an honest source label.*

### Findings

Main window = 2017-08-18 → 2025-11-30 (3,027 daily returns) / 2017-08-17 05:00 → 2025-11-30 23:00
(72,511 hourly returns), per asset, unless stated.

| Question | Figure | n (observations or episodes) | Measured vs. assumed |
|---|---|---|---|
| Main window | 2017-08-17 → 2025-11-30 (1h: last candle opens 2025-11-30 23:00) | 3,027 daily / 72,511 hourly returns | assumption (cut-off D3) |
| Seen block | 2025-12-01 → 2026-11-30; seen — descriptive only, not a clean holdout | 365 daily / 8,760 hourly returns | assumption (cut-off D3) |
| Holdout downloaded? | no: 0 candles on or after 2026-12-01 00:00 UTC (asserted) | 4 series | measured |
| Hourly gaps; returns dropped | 28 gaps, 128 missing hours (longest 33); 28 returns dropped per hourly series; daily 0 gaps | 81,300 hourly candles per asset | measured (not filled: post-inspection) |
| Excess kurtosis (normal = 0): BTC 1d / BTC 1h / ETH 1d / ETH 1h | 15.5 / 35.5 / 11.9 / 27.4 | 3,027 / 72,511 / 3,027 / 72,511 | measured |
| Skewness: BTC 1d / BTC 1h / ETH 1d / ETH 1h | −0.97 / −0.47 / −0.90 / −0.58 | same | measured |
| σ daily (annualized √365): BTC / ETH | 3.63% (69.4%) / 4.68% (89.5%) | 3,027 | measured (√365: assumption) |
| BTC 1d \|z\| > 4: observed vs normal (whole-window / past-only z) | 17 vs 0.19 / 8 vs 0.17 | 3,027 / 2,662 days | measured vs DERIVED |
| BTC 1h \|z\| > 5: observed vs normal (whole-window / past-only z) | 341 vs 0.042 / 325 vs 0.041 | 72,511 / 71,791 hours | measured vs DERIVED |
| BTC days with log ≤ −12% / simple ≤ −12% | 16 / 15 (once every 0.52 / 0.55 years on average); log ≤ −12% by year 2017–2025: 3, 3, 3, 1, 3, 3, 0, 0, 0 | 3,027 days (8.29 years) | measured |
| Normal, BTC log ≤ −12%: once every X years (σ = 2.4%, mean 0 / whole-window) | ~9,558 / 6.4 years (threshold z −5.00 / −3.33) | σ = 2.4%: nb 13, 30-day σ (simple) ending 2026-11-29, seen block, p32 | DERIVED (σ = 2.4%: assumption) |
| BTC: share of total log return (3.05) from 10 best / 10 worst days | 51% / −66% | 3,027 | measured |
| 1,000 USDT of BTC: all / excl. 10 best / excl. 10 worst / excl. both (no costs) | 21,087 / 4,498 / 157,697 / 33,637 | 3,027 | measured (arithmetic) |
| ETH: share of total log return (2.29) from 10 best / 10 worst days | 85% / −114% | 3,027 | measured |
| BTC: 2020 share of total; total without 2020 | 46%; 3.05 → 1.66 (1,000 → 21,087 vs 5,246 USDT) | 366 of 3,027 days | measured |
| Best 20 days within ±7 d of a worst-20 day: BTC / ETH (reference: share of all days) | 35% (8.2%) / 25% (8.9%) | 20 days each | measured (reference: post-inspection) |
| BTC 1d VaR 95% / ES 95%: historical vs normal | VaR 5.67% vs 5.87%; ES 8.71% vs 7.39% (ES ratio 1.18; 1.18–1.20 in all four series) | 3,027 | measured vs DERIVED |
| BTC 1d VaR 99% / ES 99%: historical vs normal | VaR 10.45% vs 8.35%; ES 14.53% vs 9.58% (average loss 133 vs 91 USDT per 1,000) | 3,027 | measured vs DERIVED |
| ETH 1d VaR 99% / ES 99%: historical vs normal | VaR 13.37% vs 10.82%; ES 19.16% vs 12.40% | 3,027 | measured vs DERIVED |
| BTC 1h ES 99%: historical vs normal | 3.68% vs 2.10% per hour | 72,511 | measured vs DERIVED |
| BTC 1d VaR 99% by calendar year: lowest / highest | 5.29% (2023) / 14.86% (2017, partial) | 2–4 days in each yearly tail | measured |
| Seen block: BTC 1d σ, excess kurtosis, VaR 99% historical | 2.31%, 6.6, 5.87% | 365 days, 2025-12-01 → 2026-11-30 | measured (seen — descriptive only) |

Tables and figures: `data/15_return_distributions/outputs/*_20261201T220237Z.*` (gitignored; earlier
stamps 215130Z, 215243Z, 215333Z and 220156Z are runs before the layout and review fixes, kept, not
overwritten).

### In-sample / Out-of-sample

Not applicable: no strategy, no benchmark comparison.

### Bias checks done

- [x] No look-ahead in the past-only z *(rolling mean and σ shifted by 1)*; the whole-window z and the
      moments are labelled descriptive
- [x] Holdout not requested *(0 candles on or after 2026-12-01 00:00 UTC — asserted)*
- [x] No survivorship bias *(two assets chosen in advance; not a cross-section)*
- [ ] Costs realistic — not applicable (no trades; stated in the notebook)
- [x] Variants counted (section 6)

## 8. Deviations (post-inspection)

> *Blocks silent revisions: anything decided after seeing results is labeled, explained, and stays secondary.
> The pre-specified version remains the primary result.*

| Change (post-inspection) | Reason | Effect on result |
|---|---|---|
| Hourly gaps not filled; a return only between consecutive hourly candles (28 returns dropped per series) | Brief's rule after the gaps were found (28 holes, 128 hours) | 72,511 instead of 72,539 hourly returns in the main window |
| Past-only z centred on the past window's mean (not 0); hourly window = 720 returns (count), so across a gap it spans a few hours more than 30 days | The brief fixed σ only; the centre and the gap handling had to be chosen | Measured in table T2: largest \|past mean\| = 0.18 σ (daily); BTC 1d \|z\| > 3/4/5 = 36/8/1 with the past mean vs 39/9/1 with mean 0; hourly counts move by ≤ 5 |
| σ = 2.4% case uses mean 0 | The assumption gives σ only | z of −12% = −5.00 |
| ES in USDT computed as the average money loss over the tail (not the log ES converted) | Reviewer: the conversion is exact for VaR, not for ES | BTC 1d ES 99%: 133.3 instead of 135.2 USDT; ETH 171.8 instead of 174.3 |
| Added a reference column to the ±7-day check: share of all main-window days within ±7 days of a worst-20 day | Needed to read the share against how much of the calendar the windows cover | BTC 35% vs 8.2%, ETH 25% vs 8.9% |
| Calendar years 2017 (from 2017-08-18) and 2025 (to 2025-11-30) flagged as partial, not dropped | Window edges | 2017 yearly VaR / ES 99% rests on 2 days |

## 9. Conclusion

> *Blocks recency and narrative bias: the verdict is judged against section 5 only, not against how the results feel.*

- **Verdict:** not applicable (exploratory; no hypotheses).
- **Multiple testing:** none (no selection among variants).
- **Key takeaways** *(max 5, each backed by a number):*
  1. Far from normal: excess kurtosis 15.5 (BTC 1d), 35.5 (BTC 1h), 11.9 (ETH 1d), 27.4 (ETH 1h);
     skewness negative in all four.
  2. BTC 1d |z| > 4: 17 vs 0.19 expected (whole-window z), 8 vs 0.17 (past-only z); BTC 1h |z| > 5:
     341 vs 0.04.
  3. 16 BTC days ≤ −12% log (once every 0.52 years on average), all in 2017–2022 and none from 2023 to
     2025-11-30; a normal with the whole-window σ expects one every 6.4 years, and with σ = 2.4%
     (assumption: a calm 30-day σ from notebook 13) one every ~9,558 years.
  4. BTC's 10 best days = 51% of the total log return (1,000 → 4,498 instead of 21,087 USDT without
     them); 2020 = 46% (5,246 USDT without it); 35% of the best 20 days within ±7 days of a worst-20 day
     vs 8.2% of all days.
  5. VaR 95% is close to the normal (BTC 5.67% vs 5.87%) but ES is already × 1.18 at 95% and × 1.52 at
     99% (14.53% vs 9.58%; 133 vs 91 USDT per 1,000); yearly VaR 99% from 5.29% to 14.86%.
- **What would change my mind:** not applicable.
- **Next step:** Phase 2 continues; why 2020 weighs as it does was measured here, not answered.
