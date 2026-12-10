Follows docs/evaluation-protocol.md v1.0 — complete its checklist.
# Experiment 24: F4.4 short-term reversal, z-score −2 / 0

<!--
Pre-registration. Sections 1, 3, 4 and 5 were written before any code ran for this experiment.
No expected result is written here: only criteria. Phase 4 trio: a backtester test, not a bet.
-->

## 0. Header

- **Experiment ID:** 24
- **Title:** F4.4 z-score reversal (entry z ≤ −2, exit z ≥ 0), BTC/USDT spot 1d, long/flat
- **Date created:** 2026-12-09; revised after independent review (before any run), 2026-12-09
  (`experiments/review-m3-m4-f4.md`)
- **Status:** run (2026-12-10)
- **Related notebook(s):** `notebooks/24_f44_zscore.ipynb` (Phase 4, M7; run after experiment 22 ended in outcome 1)
- **Branch / PR:** feat/trio-cards

## 1. Hypothesis and economic rationale

> *Blocks HARKing (Hypothesizing After the Results are Known): the claim is fixed before the data speaks.*

- **Claim:** an "excessive" drop against the 20-day mean tends to revert. Testable form: the decision table of
  section 5 (net annual Sharpe > 0.677, DSR ≥ 0.95, percentile ≥ 95 against its own random benchmark).
- **Why the edge would exist:** liquidity provision to forced or impatient sellers. Who loses: the seller in a hurry
  (model catalog, F4.4).

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3, 4 and 5 written before any code or results?** yes — date: 2026-12-09

## 3. Data

> *Blocks data snooping: the out-of-sample window is fixed now, so it cannot be moved to where results look good.*

- **Source / exchange / symbols / quote currency:** Binance spot, BTC/USDT (USDT not treated as USD), daily candles,
  loaded as in notebooks 17–19.
- **Bars passed to the rule:** they start at **2017-08-17 00:00 UTC** (the first Binance candle); missing days are
  counted in rows (bars), not filled. This first bar is part of the rule's definition: the entry/exit state is carried
  from it (section 4).
- **Frequency and window (UTC):** 1d; section 3b.
- **Known data issues:** missing days are not filled; `meta["gap_days"]` is reported.
- **In-sample:** not applicable: thresholds −2 / 0 and the 20-day window are fixed in advance (conventional, ASSUMED,
  model catalog); nothing is fitted.
- **Out-of-sample (final test = the holdout, protocol section 10):** not touched in this experiment.
- **Validation inside in-sample:** none (fixed rule).

### 3b. Exact dates *(added in Phase 4)*

> *Blocks window shopping: the exact days are fixed before the run, so the start cannot be moved to where the result looks good.*

- **Start (UTC):** 2020-01-01 00:00
- **End (UTC):** 2025-11-30 00:00 (`backtest.run(..., end="2025-11-30")`)
- **Number of days:** 2,160 (calendar days, draft B8; rows = 2,160 if no day is missing)
- **Warm-up:** 20 bars (z needs the last 20 closes, day t included). The entry/exit state is carried from the first
  bar with a defined z (section 4), so the position at the start is the rule's state at the close of 2019-12-31.
- **The account starts in cash, with no position, at the start.** If the rule's state is long at the close of
  2019-12-31, the account buys at the open of 2020-01-01 and pays that entry (as for F4.1 and F4.2). **The report
  shows the rule's state at the close of 2019-12-31** (window line "Signal at the close before the start").
- **Not the holdout:** "Development window only; the holdout (from 2026-12-01) and the seen block (2025-12-01 →
  2026-11-30) are not touched."

## 4. Method

> *Blocks tuning after the fact: every parameter is written down before the first run.*

- **Rule:** buy the excessive drop, exit on the way back to the mean.
- **Exact variant** *(added in Phase 4; this card fixes the definition, the catalog is ambiguous)*:
  - SMA20_t = (1/20) · Σ_{i=0..19} close_{t−i} (the window includes day t, as `sma_signal`).
  - σ_t = standard deviation of close_{t−19..t} with ddof = 1 (σ of the **price**, not of the returns; day t included).
  - z_t = (close_t − SMA20_t) / σ_t.
  - State (the signal at the close of t): **entry** z_t ≤ −2 → 1 (long from t+1); **exit** z_t ≥ 0 → 0 (flat from
    t+1); otherwise (−2 < z_t < 0) the previous state is kept. If σ_t = 0 → no new signal (the previous state is kept).
  - The state starts at 0 (flat) at the first bar with a defined z (the 20th bar from 2017-08-17) and is carried
    forward bar by bar; before that bar the signal is NaN. Long/flat, size f = 1.
  - Any other definition (σ of returns, window excluding t, another ddof, other thresholds, another first bar) =
    another trial (+1).
  - A rule function `rule(bars) -> signal` with exactly this definition (no new function in `src/` is needed: the
    notebook defines it and checks it with `backtest.assert_causal`).
- **Timing:** Signal computed at the close of bar t; executed at the open of bar t+1 (protocol 2.1.e).
- **Execution convention with file and line** *(added in Phase 4; from the module docstring of `src/backtest.py`)*:
  - Signal with data up to the close of day t: `src/long_flat.py:88-89`.
  - Exposure of segment t = signal of t−1 (`timing="next_open"`): `src/long_flat.py:97-98`, `:120`.
  - Execution and valuation open to open: `src/long_flat.py:115-116`, `:228`, `:281`.
  - Account: cash + quantity; qty = notional / price: `src/long_flat.py:239`, `:256`, `:281`.
  - Costs only when the exposure changes; notional = min(f·E, E/(1 + c)): `src/long_flat.py:225-247`, `src/costs.py:150`.
  - End: `close_at_end` sells at the last exit price and pays the sale: `src/long_flat.py:338-343`.
  - Capital 1,000 USDT, f = 1: notebook 17, cell index (0-based) 2, line 35.
  - Daily return = equity_t / equity_{t−1} − 1: notebook 17, cell index (0-based) 12; notebook 19, cell index (0-based) 6, line 9.
  - First and last candle dropped by `build_segments`: `src/long_flat.py:122`; missing days not filled: `src/long_flat.py:112`.
- **Costs** *(mark each as measured or assumed, and give the source):*
  - Fees (maker/taker): taker on both sides, 0.10% per side, Binance VIP 0, no BNB discount (ASSUMED, `costs.FEE_SOURCE`).
  - Spread: half spread + impact by notional, `costs.spread_impact_bps` (source in `costs.cost_components()`).
  - Slippage: additional slippage beyond spread + impact = 0 (ASSUMED).
  - Funding: not applicable (spot).
- **Costs ×1 and ×2** *(added in Phase 4)*: ×1 = `costs.per_side_parts`, spot, taker. ×2 = every part doubled
  (protocol 2.3.a, `cost_scale=2`); used for firmness (2.3.b, 8.3). At ×2 the random benchmarks use only the main seed.
- **Sizing:** all in (f = 1).
- **Risk controls:** none in this backtest (no live account; the kill switch belongs to Phase 6).
- **Benchmarks:** buy & hold, fixed SMA(20), random with the same exposure, max of N random (protocol 6; same costs,
  same days; all in the `build_report` output). The position is binary, so the 20-day block shuffle (B3) is not used.
- **Bias checks planned:** `backtest.assert_causal` on the rule (several dates inside the window, including days
  while the state is long); σ computed only from past and current closes (no whole-sample σ); `assert_no_holdout`
  (inside every call); Deflated Sharpe with N = 20 (floor).

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample.*

Decision table (protocol 8.2, 5.3.g, 6), written before running. Evaluated in this order:

| Outcome | Criterion |
|---|---|
| **Inconclusive** | the minimum sample fails (protocol 4.3.b, draft B8): < 730 calendar days of test or < 30 round trips (the forced exit counts). Evaluated first. "Inconclusive" is not "refuted", and **"inconclusive" is not "does not work"**: with rare signals the sample can be too small to tell, and that is all it says. |
| **Confirmed** | all three at once, with costs × 1: **(i)** net annual Sharpe > **0.677**; **(ii)** DSR ≥ **0.95**, the minimum over the available V (with one variant, only V (b)), N = the counter after this experiment = 20; written "DSR ≤ x" because the counter is a floor; **(iii)** percentile ≥ **95** against its own random benchmark (benchmark 3, main N = 1, main seed 24). |
| **Refuted** | any other case with the minimum sample met. |

- **Informative only (they do not change the verdict):** the Sharpe against the SR₀ bar (≈ 0.78 with N = 20; the
  Sharpe at which the DSR = 0.5); the "mixed" flag against buy & hold (8.4.b); the max of N random with N = the
  counter (sensitivity); the net return per calendar year (the catalog's "only in one period" criterion).
- **Which SR₀ is which:** the ≈ 0.78 of this card is an ex-ante reference with an annual SE of 0.412: daily
  V = (0.412 / √365)², SR₀ daily = `metrics.expected_max_sharpe(20, V)`, annual SR₀ = SR₀ daily × √365 (DERIVED by
  hand). The report's DSR uses the strategy's own SE, and **that one governs** criterion (ii).
- **Firmness** (protocol 8.3), from the report: firm only if the verdict does not change under any pre-registered
  sensitivity — log returns, the 5 seeds (random benchmarks and bootstrap), costs × 2, and the bootstrap version of
  criterion (i) — and the margin to each threshold is ≥ 1 SE; otherwise "at threshold". With one variant there is no
  V (a) (not applicable).
- **Every outcome is labelled "not evidence of edge".** Nothing enters the Phase 5 shortlist or the holdout without
  a Phase 5 card.

### 5a. Pre-fixed outcomes and tolerance *(added in Phase 4)*

> *Blocks deciding after the fact: the list of possible outcomes is closed before the run.*

- **Tolerance:** not applicable (no known answer).
- **Pre-fixed outcomes (closed list):** inconclusive, confirmed or refuted, each with firm / at threshold, the
  "mixed" flag when it applies, and "not evidence of edge". Nothing is decided after seeing the results.
- **Source of 0.677:** 0.677 = 1.645 × 0.412, `experiments/costs-and-evaluability.md` Table 3, row 5.9 years /
  2,154 days / (a) normal; a fixed ex-ante number, not recomputed with this window.
- **Bootstrap sensitivity (protocol 3.3.c), pre-registered:** criterion (i) is repeated as "the lower bound of the
  95% block-bootstrap CI of the Sharpe > 0" (main seed, then the other 4 seeds); if it differs from the main result,
  the firmness is "at threshold". A NaN bootstrap CI (a resample with σ = 0, likely if the rule is rarely in the
  market) → firmness "at threshold"; the report gives the number of NaN resamples.
- **Log-return sensitivity:** criteria (i)–(iii) recomputed with the report's log-return Sharpe, DSR and percentile;
  a change → "at threshold".

## 5b. Trials

> *Blocks selection bias: the best of N tries looks good even with no edge. Count the tries BEFORE running, and keep
> counting across experiments that reuse the same data (the Deflated Sharpe Ratio needs this N).*

- **Written on:** 2026-12-09 *(before running)*
- **Unit** *(added in Phase 4)*: **trial** = one variant (rule + parameters + dataset) evaluated once. **Trades** =
  round trips (buy + sell; the forced exit at the end counts) and, reported apart, position changes (sides).
- **N (this experiment) and the variants tested:** N = 1: z-score of the price on 20 days, entry −2, exit 0.
- **Selection criterion:** none (one fixed variant).
- **Cumulative counter before:** ≥ 19 (after experiment 23; BTCUSDT spot, 1d, development block; floor).
- **Cumulative counter after:** ≥ 20 (this is the N of the DSR; the DSR is an upper bound). Row in
  `experiments/trial-counter.md`.
- **Cumulative trials on the SAME dataset:**

| Experiment | Dataset (exchange, symbol, frequency) | Dates (UTC) | Variants (N) | Cumulative N |
|---|---|---|---|---|
| Phases 2–3 (inherited floor) | Binance, BTC/USDT spot, 1d, development | 2017-08-17 → 2025-11-30 | ≥ 18 | ≥ 18 |
| 22, F4.1 reproduction | same | 2017-09-06 → 2025-11-30 | 0 | ≥ 18 |
| 23, F4.2 TSMOM(20) | same | 2020-01-01 → 2025-11-30 | 1 | ≥ 19 |
| 24 (this) | same | 2020-01-01 → 2025-11-30 | 1 | ≥ 20 |

## 5c. Seeds and report settings *(added in Phase 4)*

> *Blocks seed shopping and setting tuning: seeds and report parameters are fixed before the run.*

- **Seeds:** main = 24; sensitivity = 124, 224, 324, 424 (random benchmarks and bootstrap; at costs × 2 the random
  benchmarks use only the main seed).
- **Report settings:** full repo commit **`ccb66d9`** (the last commit that changes code); `build_report(bars, rule,
  "2020-01-01", "2025-11-30", sharpe_threshold=0.677, dsr_threshold=0.95, percentile_threshold=95, n_variants=1,
  n_trials_after=20, counter_is_floor=True, seeds=[24, 124, 224, 324, 424], n_reps=1000)`. A re-pin after a
  diagnosis of experiment 22 is logged as a deviation in section 8.
- **Drafts in use** (pending protocol v1.1): B1 hit rate: net_ret > 0 strictly, the forced exit counts · B2 random
  row = median of each column · B3 non-binary random: consecutive 20-day blocks, the last shorter block also enters
  (not applicable: binary position) · B4 Sharpe at the threshold = `np.quantile`, default method · B5 drawdown as a
  positive magnitude (USDT and %), running peak from the initial balance; the USDT drawdown is the same fall as the
  deepest % drawdown · B6 effective N = 1 with a single variant; counter unadjusted · B7 walk-forward optimism = not
  applicable without selection · B8 minimum sample (N5) in calendar days: 2 years = 730 days, missing days included ·
  B9 Sharpe includes the days out of the market.

## 6. Variants log

> *Blocks hidden multiple testing. With n independent variants and no edge, P(at least one looks significant at 5%) = 1 − 0.95^n
> (n = 10 → 40%, n = 20 → 64%). Correlated variants inflate this less, but every variant still counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Pre-registered version | 2026-12-09 | | |
| 1 | run of variant #0 (the pre-registered version), not a new variant | 2026-12-10 | — | refuted, at threshold; not evidence of edge |

- **Total variants tried (n):** 1

## 7. Results

> *Blocks cherry-picking: every question gets a figure, a sample size, and an honest source label.*

- **Run:** `notebooks/24_f44_zscore.ipynb`, run once top to bottom on a fresh kernel with `scripts/run_notebook.py`,
  2026-12-10 20:48:37 → 21:01:47 UTC (latest timestamp in the saved outputs; report 790 s = 13.2 min); run on
  branch feat/trio-runs, commit 774aaae. HEAD `921c11fe14fa18882b959874ee04ada3cac4c6d7`;
  `git diff --stat ccb66d9 HEAD -- src/ tests/ requirements.txt` empty (the pinned code); numpy 2.5.4, pandas 3.1.1.
- **Data:** Binance BTC/USDT spot 1d from notebook 16's cache (no download): 3,028 candles, 2017-08-17 00:00 →
  2025-11-30 00:00 UTC, 0 missing days; `assert_no_holdout(require_dev=True)` passed. First bar with a defined z:
  2017-09-05 (bar 20). Window 2020-01-01 → 2025-11-30: 2,160 rows, 2,160 calendar days, gap_days 0; the rule's state
  at the close of 2019-12-31: 0 (flat at the start); warm-up 20 bars.
- **Checks:** synthetic hand checks passed (case 1: z at indices 20–24 = −4.2485, −1.737, 0.3065, −0.0819, −3.6941;
  signal at 19–24 = 0, 1, 1, 0, 0, 1; case 2: z = −4.2485, signal 1 on the first defined bar). `backtest.assert_causal`
  passed at 6 dates picked from the rule's own signal: state 1 on 2021-12-09, 2022-07-04, 2024-07-07; state 0 on
  2021-04-10, 2023-01-28, 2024-05-24.
- **Labels:** backtest figures MEASURED; DSR, SE, CIs DERIVED; random benchmarks DERIVED (simulated, seeded).

**Verdict table** (card section 5, in the card's order, costs × 1)

| Criterion | Threshold | Computed | Result | Label |
|---|---|---|---|---|
| N5: calendar test days (B8) | ≥ 730 | 2,160 | PASS | MEASURED |
| N5: round trips (forced exit counted) | ≥ 30 | 33 | PASS | MEASURED |
| (i) net annual Sharpe, costs × 1 | > 0.677 | 0.267479 | FAIL | MEASURED |
| (ii) DSR, N = 20 (counter after, floor): DSR ≤ 0.102 | ≥ 0.95 | 0.102409 | FAIL | DERIVED |
| (iii) percentile vs own random (benchmark 3, seed 24, 1,000 paths) | ≥ 95 | 38.7 | FAIL | DERIVED (simulated) |

Verdict (closed list): **refuted** — not evidence of edge.

**Firmness table** (card section 5 "Firmness" and 5a; verdict recomputed under each pre-registered sensitivity)

| Sensitivity | Sharpe | DSR | Percentile | Note | Verdict | Changes the verdict |
|---|---|---|---|---|---|---|
| main (costs × 1, simple returns, seed 24) | 0.267479 | 0.102409 | 38.7 | | refuted | no |
| log returns (5a) | 0.066971 | 0.040939 | 32.8 | | refuted | no |
| seed 24: percentile | 0.267479 | 0.102409 | 38.7 | bootstrap 95% CI [−0.357, 1.069], NaN resamples 0 | refuted | no |
| seed 124: percentile | 0.267479 | 0.102409 | 38.9 | bootstrap 95% CI [−0.355, 1.016], NaN resamples 0 | refuted | no |
| seed 224: percentile | 0.267479 | 0.102409 | 35.9 | bootstrap 95% CI [−0.348, 1.035], NaN resamples 0 | refuted | no |
| seed 324: percentile | 0.267479 | 0.102409 | 39.7 | bootstrap 95% CI [−0.362, 1.029], NaN resamples 0 | refuted | no |
| seed 424: percentile | 0.267479 | 0.102409 | 40.3 | bootstrap 95% CI [−0.356, 1.024], NaN resamples 0 | refuted | no |
| costs × 2 (main seed) | 0.237100 | 0.090454 | 39.9 | | refuted | no |
| bootstrap version of (i), seed 24 | CI low −0.356651 | 0.102409 | 38.7 | lower bound > 0: no; NaN resamples 0 | refuted | no |
| bootstrap version of (i), seed 124 | CI low −0.355100 | 0.102409 | 38.7 | lower bound > 0: no; NaN resamples 0 | refuted | no |
| bootstrap version of (i), seed 224 | CI low −0.348486 | 0.102409 | 38.7 | lower bound > 0: no; NaN resamples 0 | refuted | no |
| bootstrap version of (i), seed 324 | CI low −0.362014 | 0.102409 | 38.7 | lower bound > 0: no; NaN resamples 0 | refuted | no |
| bootstrap version of (i), seed 424 | CI low −0.356065 | 0.102409 | 38.7 | lower bound > 0: no; NaN resamples 0 | refuted | no |

NaN bootstrap resamples per seed (card 5a): 0 of 5,000 for each of seeds 24, 124, 224, 324, 424.

| Margin (protocol 8.3) | Threshold | Margin (SE) | ≥ 1 SE | upper_bound_only |
|---|---|---|---|---|
| (i) Sharpe vs card threshold | 0.677 | −0.968785 | no | — |
| (ii) DSR vs threshold (absolute distance, z units) | 0.95 | 2.912800 | yes | no |
| (iii) Sharpe vs max-of-N threshold (main N = 1, main seed) | 0.98345 | −1.693739 | yes | — |

Firmness: **at threshold**. Reason: no sensitivity changes the verdict, but the margin of (i) is below 1 SE
(−0.97 SE).

**Informative only (does not change the verdict)**

| Item | Value | Label |
|---|---|---|
| strategy net annual Sharpe (costs × 1) | 0.267479 | MEASURED |
| ex-ante SR₀ bar of the card (annual SE 0.412, N = 20) | 0.783092 | DERIVED |
| report's SR₀ (strategy's own SE), sr0_daily × √365 | 0.803460 | DERIVED |
| mixed flag vs buy & hold (8.4.b) | no (Sharpe diff −0.739508; final-balance diff −11,428.31 USDT) | MEASURED |
| max of N random, N = 20 (counter after), seed 24, 1,000 reps | percentile 0.0; Sharpe at the threshold 1.422; log: percentile 0.0, threshold 1.307 | DERIVED (simulated) |
| position agreement with the fixed SMA(20) | 24.77% of 2,160 days; differ on 1,625 days | MEASURED |
| exposure (% of days long) | 21.06% (455 of 2,160 days); report (duration-weighted) 21.06% | MEASURED |
| entries (buys) | 33 | MEASURED |

Net return per calendar year, % (informative; MEASURED):

| Year | Strategy | Buy & hold |
|---|---|---|
| 2020 | −23.3 | 301.6 |
| 2021 | 19.0 | 59.8 |
| 2022 | −39.5 | −64.2 |
| 2023 | 45.3 | 155.6 |
| 2024 | 27.4 | 121.3 |
| 2025 (to 2025-11-30) | 14.1 | −3.1 |

Main rows of the report (base costs; MEASURED): strategy final balance 1,166.23 USDT, max drawdown 52.63%
(564.80 USDT), 33 round trips, costs 58.73 USDT, hit rate 69.7%; buy & hold 12,594.54 USDT, Sharpe 1.007; fixed
SMA(20) 4,149.00 USDT, Sharpe 0.782; random with the same exposure (median of 1,000) 1,448.30 USDT, Sharpe 0.372.
The strategy's daily returns have skewness −3.71 and raw kurtosis 102.91 (DSR block; DERIVED).

## 8. Deviations (post-inspection)

> *Blocks silent revisions: anything decided after seeing results is labeled, explained, and stays secondary.
> The pre-specified version remains the primary result.*

| Change | Reason | Effect on result |
|---|---|---|
| **Pre-registered deviation (before any run, not post-inspection) from the catalog's refutation criteria.** Catalog F4.4: "Refuted if: the return after an extreme drop is not higher than normal with costs ×2, or only in one period". Replaced by the numeric decision table of section 5 (costs × 2 enter through firmness); "only in one period" made informative (net return per calendar year) | it has no numeric definition in protocol v1.0; the decision table above is closed and numeric | none on the run; written before running |
| The entry/exit state starts flat at the first bar with a defined z, from bars that start on 2017-08-17 (post-inspection, fixed before any run) | the plan did not say where the state starts; this keeps the signal a function of the data up to t only, and the fixed first bar removes the dependence on what the notebook loads | none on the run; written before running |
| Minimum sample in calendar days, 2 years = 730 days (draft B8) | protocol 3.1.e (years = days / 365); this corrects the planner's earlier 731 | none on the run; written before running |
| First-bar reading of "the state starts at 0 at the first bar with a defined z": the previous state is 0 and the rule is applied on that bar (written before the run, not post-inspection) | the card's sentence admits two readings; this one treats every bar with a defined z alike | none on the run: both readings give identical signals from 2019-12-31 to 2025-11-30 (notebook 24b, cell 6) (checked after the run, independent review M5–M7, finding 2) |
| The state starts at the first bar where SMA20 and σ are defined, and a bar with σ = 0 keeps the previous state (no new signal); the card's line "the first bar with a defined z" would start one bar later when σ = 0 there (post-inspection, independent review M5–M7, finding 3) | the notebook's cell 1 defined it this way before the run; the hand check expects 0 at a σ = 0 first bar | none on BTC: σ > 0 on every bar (notebook 24b, cell 5: minimum 55.78 USDT) |
| Implementation of the firmness check (written in the notebook before the run, not post-inspection; row copied after the run, independent review M5–M7, finding 4): a sensitivity "changes the verdict" when the closed-list outcome recomputed with its figures differs; N5 evaluated once (same positions and days under every sensitivity); the margin of criterion (iii) is the report's "Sharpe vs max-of-N threshold (main N, main seed)" | the card lists the sensitivities and the ≥ 1 SE rule but not how each is computed from the report | none on the verdict; firmness "at threshold" comes from the margin of (i) |
| Claims labelled "written before the run" (in this card and in the notebook's cell 1) rest on the author's word: the notebook was first committed together with its outputs, so git cannot show its code before the run (post-inspection, independent review M5–M7, finding 1) | the commit times and the printed run times fit a single run, but earlier uncommitted runs cannot be ruled out by git | none on the result; from Phase 5 on, the notebook is committed without outputs before it runs (to be fixed in the template in M8) |

## 9. Conclusion

> *Blocks recency and narrative bias: the verdict is judged against section 5 only, not against how the results feel.*

- **Verdict:** refuted, at threshold (not mixed) — not evidence of edge.
- **Multiple testing:** N = 1; counter ≥ 20; DSR ≤ 0.102.
- **Key takeaways:**
  - The minimum sample was met: 2,160 calendar days (≥ 730) and 33 round trips (≥ 30); exposure 21.06% of days.
  - (i) failed: net annual Sharpe 0.267479 ≤ 0.677 (margin −0.97 SE).
  - (ii) failed: DSR ≤ 0.102409 < 0.95 with N = 20.
  - (iii) failed: percentile 38.7 < 95 against its own random benchmark (seed 24); the seeds gave 35.9–40.3.
  - No sensitivity changed the verdict (log returns, 5 seeds, costs × 2, bootstrap version of (i); 0 NaN resamples);
    against buy & hold both the Sharpe (−0.740) and the final balance (−11,428.31 USDT) were lower: not mixed.
- **What would change my mind:** Only a new pre-registered variant or dataset with its own Phase 5 card (each +1).
  Criteria (ii) and (iii) fail by a wide margin (DSR ≤ 0.10; percentile 38.7, below the median of its own random);
  the "at threshold" label comes only from criterion (i) (−0.97 SE). The rule had 33 round trips, close to the N5
  minimum of 30.
- **Next step:** Phase 4 closing review of the trio.
