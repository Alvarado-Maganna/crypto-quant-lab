# Experiment 14: Simple vs. log returns (BTC/USDT, Binance spot, daily)

<!--
Pre-registration template. Copy to experiments/<NN>_<short_name>.md.
Write sections 1, 3, 4 and 5 BEFORE writing any code or looking at any result.
Each section starts with the researcher bias it blocks; keep those lines when you copy the template.
-->

## 0. Header

- **Experiment ID:** 14
- **Title:** Simple vs. log returns: conversions, aggregation over time and across assets, volatility drag (Phase 2, M1)
- **Date created:** 2026-11-30
- **Status:** done (**exploratory, no hypotheses**; a tools notebook, not a strategy)
- **Related notebook(s):** `notebooks/14_log_returns.ipynb`; code in `src/metrics.py` (tests in `tests/test_metrics.py`)
- **Branch / PR:** `feat/14-log-returns`

## 1. Hypothesis and economic rationale

> *Blocks HARKing (Hypothesizing After the Results are Known): the claim is fixed before the data speaks.*

- **Claim:** None. The notebook measures how two definitions of return behave on real data; it tests
  no claim.
- **Why the edge would exist:** Not applicable: no strategy and no edge are studied.

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3, 4 and 5 written before any code or results?** no — date: 2026-11-30
- No prior hypotheses were recorded → **EXPLORATORY**. Nothing is presented as confirmed.

## 3. Data

> *Blocks data snooping: the out-of-sample window is fixed now, so it cannot be moved to where results look good.*

- **Source / exchange / symbols / quote currency:** Binance spot BTC/USDT (quote USDT; USDT is not
  treated as USD), via `src/data/ohlcv.py` (ccxt, public endpoint).
- **Frequency and window (UTC):** daily candles (open 00:00 UTC, close = last trade of the UTC day),
  2017-08-17 → 2026-11-29 downloaded (3,392 candles). The 2026-11-30 candle was still open and is excluded.
- **Known data issues:** none found: 0 missing days, 0 duplicates, 0 out-of-order timestamps,
  0 prices ≤ 0, 0 candles with high < low (table Q1).
- **In-sample (main window):** 2017-08-17 → 2025-11-30 (closes; 3,027 daily returns 2017-08-18 → 2025-11-30).
- **Seen block:** 2025-12-01 → 2026-11-29 (364 returns): **seen — descriptive only, not a clean
  holdout** (earlier notebooks looked at it).
- **Out-of-sample (final test):** from 2026-12-01 — not downloaded, not used.
- **Validation inside in-sample:** not applicable (nothing is fitted).

## 4. Method

> *Blocks tuning after the fact: every parameter is written down before the first run.*

- **Rule:** none (no trading rule). Measures: simple return r = P_t/P_{t−1} − 1, log return
  ln(1 + r); σ with ddof = 1, annualized with √365; arithmetic mean of r vs geometric mean exp(mean log) − 1;
  σ²/2 with σ of the simple returns; simple − log per day vs r²/2. Per calendar year and whole window.
- **Timing:** not applicable. A day's return uses the closes of t − 1 and t and is dated t.
- **Costs:** none. The 1,000 USDT paths are arithmetic on prices, not a backtest (stated in the notebook).
- **Sizing / risk controls / benchmarks:** not applicable (no strategy).
- **Bias checks planned:** no look-ahead possible (no decisions); the holdout from 2026-12-01 is never
  requested (`END_UTC` excluded, asserted in the notebook).

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample.*

Not applicable: exploratory, no hypotheses. The only hard checks are identities that must hold up to
floating-point error (sum of logs = ln(P_end/P_start); ∏(1 + r) − 1 = true return); they did (≤ 1.3e-13).

## 6. Variants log

> *Blocks hidden multiple testing. With n independent variants and no edge, P(at least one looks significant at 5%) = 1 − 0.95^n
> (n = 10 → 40%, n = 20 → 64%). Correlated variants inflate this less, but every variant still counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Brief as given (sections a–e, five figures) | 2026-11-30 | — | run |
| 1 | Added a linear drag column (365 × daily gap) next to the specified one | 2026-11-30 | the specified drag mixes compounding with the drag (see section 8) | both shown |
| 2 | Removed the specified drag (arithmetic × 365 − compounded rate); kept only 365 × daily gap | 2026-11-30 | owner's decision: the specified version mixes compounding with the drag | one drag column |

- **Total variants tried (n):** 2 (no performance metric is selected among them; no multiple-testing issue).

## 7. Results

> *Blocks cherry-picking: every question gets a figure, a sample size, and an honest source label.*

### Findings

Main window = 2017-08-18 → 2025-11-30 (3,027 daily returns) unless stated.

| Question | Figure | n (observations or episodes) | Measured vs. assumed |
|---|---|---|---|
| Main window | 2017-08-17 → 2025-11-30 (closes) | 3,027 returns | assumption (cut-off D3) |
| Seen block | 2025-12-01 → 2026-11-29; seen — descriptive only, not a clean holdout | 364 returns | assumption (cut-off D3) |
| Data quality: gaps / duplicates / out of order / prices ≤ 0 | 0 / 0 / 0 / 0 | 3,392 candles, 2017-08-17 → 2026-11-29 | measured |
| Daily σ simple vs log (annualized √365) | 3.593% vs 3.631% (68.6% vs 69.4%); log +1.07% relative | 3,027 | measured (√365: assumption) |
| Sum of logs vs ln(P_end/P_start); compounded simple vs true | \|error\| ≤ 1.3e-15 / ≤ 1.3e-13 | main window + 9 calendar years | measured |
| Naive sum of simple returns vs true return | 502.7% vs 2,008.7% (1,000 → 6,027 vs 21,087 USDT) | 3,027 | measured |
| Volatility drag, 365 × daily gap | 23.84 pp of annual log growth = 238 USDT per 1,000 per year at a linear rate (post-inspection) | 3,027 | measured (×365: convention) |
| Daily gap arithmetic − geometric vs σ²/2 | 6.53 vs 6.45 bps/day | 3,027 | measured / DERIVED |
| Largest \|r\| day | 2020-03-12: −39.50% simple vs −50.26% log (10.76 pp) | 1 day | measured |
| Share of cumulative simple − log from \|r\| > 5% / > 10% days | 72.1% (377 days, 12.5%) / 34.6% (72 days, 2.4%) | 3,027 | measured |
| r²/2 vs exact simple − log, worst error | 0.0043 pp on \|r\| ≤ 5% days / 2.95 pp overall (2020-03-12) | 2,650 / 3,027 | DERIVED (approximation) |
| Seen block: σ simple (annualized), drag | 2.311% (44.2%); drag 365 × daily gap 9.75 pp = 97 USDT per 1,000 per year (post-inspection) | 364 | measured (seen — descriptive only) |

Tables and figures: `data/14_log_returns/outputs/*_20261201T025840Z.*` (gitignored; earlier stamps are
partial or superseded runs and are kept, not overwritten).

### In-sample / Out-of-sample

Not applicable: no strategy, no benchmark comparison.

### Bias checks done

- [x] No look-ahead *(no decisions are made; no candle on or after 2026-12-01 is requested — asserted)*
- [x] No survivorship bias *(one asset chosen in advance; not a cross-section)*
- [ ] Costs realistic — not applicable (no trades; stated in the notebook)
- [x] Variants counted (section 6)

## 8. Deviations (post-inspection)

> *Blocks silent revisions: anything decided after seeing results is labeled, explained, and stays secondary.
> The pre-specified version remains the primary result.*

| Change (post-inspection) | Reason | Effect on result |
|---|---|---|
| Added "drag, linear = 1,000 × 365 × daily gap" next to the specified drag 1,000 × (arithmetic × 365 − (exp(365 · mean log) − 1)) | The specified version compares a linear rate with a compounded one, so it mixes compounding with volatility drag; it is negative in 7 of 9 calendar years | Linear: 23.84 pp = 238 USDT per 1,000 per year (main window). The specified column was later removed (next row) |
| Removed the specified drag from tables C1 and E2, Findings and the takeaways; renamed the remaining column "drag, 365 × daily gap (pp of annual log growth; USDT per 1,000 at a linear rate)" | Owner's decision after review: comparing the arithmetic mean × 365 with the compounded rate mixes the drag with compounding, so it is not used | No other figure changed (re-run 20261201T025840Z, all other tables identical) |
| Partial calendar years 2017 (from 2017-08-18) and 2025 (to 2025-11-30) flagged, not dropped | They are the window edges | None on the window totals |

## 9. Conclusion

> *Blocks recency and narrative bias: the verdict is judged against section 5 only, not against how the results feel.*

- **Verdict:** not applicable (exploratory; no hypotheses).
- **Multiple testing:** none (no selection among variants).
- **Key takeaways** *(max 5, each backed by a number):*
  1. Log returns add over time and simple returns compound (errors ≤ 1.3e-13); the naive sum of simple
     returns gives 502.7% vs a true 2,008.7% (1,000 → 6,027 vs 21,087 USDT).
  2. Daily σ barely depends on the choice: 3.631% log vs 3.593% simple (+1.07%).
  3. Arithmetic − geometric = 6.53 bps/day vs σ²/2 = 6.45 (DERIVED); 365 × the daily gap = 23.84 pp of
     annual log growth, i.e. 238 USDT per 1,000 per year at a linear rate (post-inspection).
  4. The divergence is concentrated: |r| > 5% days (12.5% of days) carry 72.1% of the cumulative
     simple − log difference; r²/2 is off by 2.95 pp on 2020-03-12 but ≤ 0.0043 pp when |r| ≤ 5%.
- **What would change my mind:** not applicable.
- **Next step:** Phase 2 continues on log returns for time-series work (statsmodels now in the
  environment); performance metrics go into `src/metrics.py` in M8.
