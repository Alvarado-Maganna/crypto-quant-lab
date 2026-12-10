Follows docs/evaluation-protocol.md v1.0 — complete its checklist.
# Experiment 22: F4.1 fixed SMA(20), known-answer test of the backtester

<!--
Pre-registration. Sections 1, 3, 4 and 5 were written before any code ran for this experiment.
This is a calibration of the scale: the verdict is about the ENGINE (src/backtest.py + src/report.py),
not about the strategy.
-->

## 0. Header

- **Experiment ID:** 22
- **Title:** F4.1 fixed SMA(20) reproduction (known-answer test of the backtester)
- **Date created:** 2026-12-09; revised after independent review (before any run), 2026-12-09
  (`experiments/review-m3-m4-f4.md`)
- **Status:** run (2026-12-10)
- **Related notebook(s):** `notebooks/22_f41_sma20_reproduction.ipynb` (Phase 4, M5); known answers from `notebooks/17_performance_metrics.ipynb`,
  `notebooks/18_overfitting_and_deflated_sharpe.ipynb`, `notebooks/19_time_series_validation.ipynb`
- **Branch / PR:** feat/trio-cards

## 1. Hypothesis and economic rationale

> *Blocks HARKing (Hypothesizing After the Results are Known): the claim is fixed before the data speaks.*

- **Claim:** The new engine (`backtest.run` / `run_positions` + `report.build_report`) reproduces figures already
  known from notebooks 17, 18 and 19, within the tolerances of section 5a: (A) buy & hold, (B) the fixed SMA(20) on
  the same days as notebook 19, (C) the SMA(20) and buy & hold on notebook 18's common window, and the SMA(20)'s
  percentile against its random benchmark.
- **Why the edge would exist:** not applicable: this is a test of the measuring instrument, not a strategy. Same rule,
  same data, same conventions → the same numbers, unless the engine (or the old notebook) has a bug.

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3, 4 and 5 written before any code or results?** yes — date: 2026-12-09
  (the known answers below were seen in notebooks 17–19; they are the weights of the scale, not new results).

## 3. Data

> *Blocks data snooping: the out-of-sample window is fixed now, so it cannot be moved to where results look good.*

- **Source / exchange / symbols / quote currency:** Binance spot, BTC/USDT (USDT not treated as USD), daily candles,
  loaded as in notebooks 17–19.
- **Bars passed to the rule:** they start at **2017-08-17 00:00 UTC** (the first Binance candle) for every run;
  missing days are counted in rows (bars), not filled.
- **Frequency and window (UTC):** 1d; three windows, one per run (section 3b).
- **Known data issues:** missing days are not filled; `meta["gap_days"]` is reported for every run.
- **In-sample:** not applicable (no rule is chosen; nothing is fitted).
- **Out-of-sample (final test = the holdout, protocol section 10):** not touched.
- **Validation inside in-sample:** none (fixed rule).

### 3b. Exact dates *(added in Phase 4)*

> *Blocks window shopping: the exact days are fixed before the run, so the start cannot be moved to where the result looks good.*

| Run | Start (UTC) | End (UTC) | Days | Warm-up | Source of the window |
|---|---|---|---|---|---|
| A, buy & hold | 2017-09-06 00:00 | 2025-11-30 00:00 | 3,007 | 1 bar (buy & hold); the window starts where notebook 17's SMA(20) could first trade | notebook 17, cell index (0-based) 6 and 32 |
| B, fixed SMA(20), same days | 2020-01-01 00:00 | 2025-11-30 00:00 | 2,160 | 20 bars (SMA(20)) | notebook 19, cell index (0-based) 16 |
| C, notebook 18's common window | 2018-03-05 00:00 | 2025-11-30 00:00 | 2,827 | 200 bars (notebook 18's common window starts after the SMA(200) warm-up) | notebook 18, cell index (0-based) 8 and 36 |

- `backtest.run(..., start=<start>, end="2025-11-30")`: the last candle (2025-11-30) is only the exit / valuation
  open of the last day, so days = end − start.
- **The account starts in cash, with no position, at each start.** If the rule is long at the close before the start,
  it buys at the open of the start day and pays that entry (as notebooks 18 and 19 did: a new account at the start).
- **Not the holdout:** "Development window only; the holdout (from 2026-12-01) and the seen block (2025-12-01 →
  2026-11-30) are not touched." `assert_no_holdout(bars, require_dev=True)` runs inside every `backtest` call, and
  `build_report` checks the bars before the rule is called.

## 4. Method

> *Blocks tuning after the fact: every parameter is written down before the first run.*

- **Rule:** A: buy & hold (target position 1 on every day). B and C: fixed SMA(20), long/flat.
- **Exact variant** *(added in Phase 4)*: `long_flat.sma_signal(close, window=20)`:
  signal_t = 1 if close_t > (1/20) · Σ_{i=0..19} close_{t−i}, else 0; NaN for the first 19 bars. Long/flat, size f = 1.
  Buy & hold: signal_t = 1 for every t.
- **Timing:** Signal computed at the close of bar t; executed at the open of bar t+1 (protocol 2.1.e).
- **Execution convention with file and line** *(added in Phase 4; from the module docstring of `src/backtest.py`)*:
  - Signal computed with data up to the close of day t: `src/long_flat.py:88-89`.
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
  (protocol 2.3.a, `cost_scale=2`). The known answers are at ×1; ×2 is reported by the report, not tested. At ×2 the
  random benchmarks use only the main seed.
- **Sizing:** all in (f = 1, `sizing.fraction_all_in`).
- **Risk controls:** none (a known-answer test; no live account).
- **Benchmarks:** inside the report: buy & hold, fixed SMA(20) (= the strategy: the row says "= strategy"),
  random with the same exposure, max of N random (protocol 6).
- **Bias checks planned:** `backtest.assert_causal` on the SMA(20) rule; `assert_no_holdout` (inside every call);
  Deflated Sharpe in the report (N = 18, floor).

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample.*

| Outcome | Criterion |
|---|---|
| **Confirms** the hypothesis | every criterion of A, B and C within tolerance (section 5a) |
| **Refutes** the hypothesis | any criterion of A, B or C outside its tolerance |
| **Inconclusive** | not used: a known-answer test either reproduces or it does not |

### 5a. Pre-fixed outcomes and tolerance *(added in Phase 4)*

> *Blocks deciding after the fact: the list of possible outcomes is closed before the run.*

**Tolerance (known answers).** Every weight below was copied from an output already saved in the notebook; nothing was
re-run. The balance (± 1 USDT) is the strictest criterion; the Sharpe criterion is symmetric: |Sharpe − weight| ≤ 0.001
against the weight with 3 decimals (exact reproduction is expected: same `run_long_flat` / `close_at_end`, same window).

**A. Buy & hold, 0 trials.**

- Weight: final equity **20,753.56 USDT** (shown rounded as 20,754 USDT), net Sharpe **0.884**, simple daily returns,
  annual ×√365; window 2017-09-06 → 2025-11-30 (3,007 days).
- Cells: notebook 17, cell index (0-based) **12** (scorecard: "final equity (USDT) 20,753.56"; "Sharpe (rf = 0,
  simple, annual) 0.88"); cell index (0-based) **14** and **20** ("0.884"); cell index (0-based) **32** (summary:
  "20,754 USDT", "0.88 ± 0.35").
- Criterion: final equity in [20,752.56, 20,754.56]; |Sharpe − 0.884| ≤ 0.001; the run pays the entry and the exit
  (protocol 2.1.d: exactly 2 trades, one buy and the `close_at_end` sell).

**B. F4.1 fixed SMA(20), same days as notebook 19 (produces the full report: `build_report`).**

- Weight: final equity **4,149.0 USDT**, net Sharpe **0.782**, **127 round trips**; window 2020-01-01 → 2025-11-30
  (2,160 days); a new account with no position at the start.
- Cells: notebook 19, cell index (0-based) **16** (money table, row "SMA(20) fixed": "Sharpe 0.782",
  "final equity, net (USDT) 4,149.0", "round trips 127"); also cell index (0-based) 35 ("Sharpe 0.78 ± 0.41; 4,149 USDT").
- Criterion: final equity in [4,148.0, 4,150.0]; |Sharpe − 0.782| ≤ 0.001; exactly 127 round trips
  (`report.round_trips`, the forced exit counted); the same window (start, end, 2,160 days).

**C. Notebook 18's common window: deterministic figures and the percentile against the random benchmark.**

- Run: `build_report` on window C with the settings of section 5c.
- **Deterministic criteria (strict)**, notebook 18, cell index (0-based) **10** (table of the 12 lengths, rows
  "SMA(20)" and "Buy & hold"), copied as shown there:
  - SMA(20): final equity **6,203.8 USDT** → [6,202.8, 6,204.8]; |Sharpe − **0.760**| ≤ 0.001; exactly **161** round trips.
  - Buy & hold: final equity **7,869.8 USDT** → [7,868.8, 7,870.8]; |Sharpe − **0.741**| ≤ 0.001.
- **Percentile (statistical criterion).** Weight: notebook 18, cell index (0-based) **28** (column "SMA(20) percentile
  among its own random (% < SMA(20))"): seeds 18 / 19 / 20 / 21 / 22 = 89.3 / 89.8 / 90.2 / 88.2 / 89.1; 1,000 paths
  per seed; strict `<`.
  - **Required note:** in notebook 18 each repetition shuffled the 12 SMA lengths with one generator, so the SMA(20)
    used interleaved random numbers; the new report shuffles only the SMA(20). There is no exact reproduction by
    design, only a statistical one.
  - The reference is itself a Monte Carlo estimate, so the range must hold the noise of both estimates: centre =
    **89.32** (mean of the 5 seeds of notebook 18), σ = 0.98 · √(1 + 1/5) ≈ **1.07** points, where 0.98 =
    √(0.893 · 0.107 / 1,000) is the noise of one 1,000-path estimate and 1/5 the noise of the 5-seed mean
    (DERIVED by hand). Criterion: the seed-18 percentile (benchmark 3) is in **[86.1, 92.5]** (± 3σ).
  - Seeds 19–22 of the new report: sensitivity only, reported, not part of the criterion.

**Pre-fixed outcomes (closed list):**

1. A, B and C reproduce → the scale is calibrated; F4.2 (experiment 23) may run.
2. Any criterion of A, B or C does not reproduce → diagnosis below; F4.2 does not run until it is closed.

**Diagnosis if it does not reproduce (D2.d, tightened after the review):**

- With real data, only F4.1 and the same variant; compare positions and trades against the old notebook.
- A difference is a **bug only if the code violates its documented convention** (docstring, protocol or this card).
  The synthetic test that shows the violation is written **from that documentation before re-running**.
- An engine error → it is fixed, 0 trials. An error in the old notebook → the new number rules, 0 trials, the failure is
  logged together with the list of affected figures.
- **Any change to a documented convention = a new protocol version + 1 trial, whatever the outcome.** Moving a
  convention until the known figure comes out = snooping, forbidden.
- **Every attempt is logged** in section 6 of this card (date, change, test, result). **At most 3 attempts**; if the
  third does not reproduce, the work stops and is logged as a failure.
- The three cards pin the full repo commit (section 5c); a re-pin after a diagnosis is logged as a deviation in
  experiments 23 and 24.

## 5b. Trials

> *Blocks selection bias: the best of N tries looks good even with no edge. Count the tries BEFORE running, and keep
> counting across experiments that reuse the same data (the Deflated Sharpe Ratio needs this N).*

- **Written on:** 2026-12-09 *(before running)*
- **Unit** *(added in Phase 4)*: **trial** = one variant (rule + parameters + dataset) evaluated once. **Trades** =
  round trips (buy + sell; the forced exit at the end counts) and, reported apart, position changes (sides).
- **N (this experiment) and the variants tested:** N = 0: the same rule (fixed SMA(20)) on the same data, already
  counted (notebook 17). Re-running the same variant after a fix: 0, logged.
- **Selection criterion:** none (no selection).
- **Cumulative counter before:** ≥ 18 (BTCUSDT spot, 1d, development block; floor).
- **Cumulative counter after:** ≥ 18. Row in `experiments/trial-counter.md`.
- **Cumulative trials on the SAME dataset:**

| Experiment | Dataset (exchange, symbol, frequency) | Dates (UTC) | Variants (N) | Cumulative N |
|---|---|---|---|---|
| Phases 2–3 (inherited floor) | Binance, BTC/USDT spot, 1d, development | 2017-08-17 → 2025-11-30 | ≥ 18 | ≥ 18 |
| 22 (this) | Binance, BTC/USDT spot, 1d, development | 2017-09-06 → 2025-11-30 | 0 | ≥ 18 |

## 5c. Seeds and report settings *(added in Phase 4)*

> *Blocks seed shopping and setting tuning: seeds and report parameters are fixed before the run.*

- **Seeds:** main = 18; sensitivity = 19, 20, 21, 22 (random benchmarks and bootstrap; at costs × 2 the random
  benchmarks use only the main seed).
- **Report settings:** full repo commit **`ccb66d9`** (the last commit that changes code: `src/` and `tests/`; later
  commits on the branch change documents only); `build_report(bars, rule, start, end="2025-11-30",
  sharpe_threshold=0.677, dsr_threshold=0.95, percentile_threshold=95, n_variants=1, n_trials_after=18,
  counter_is_floor=True, seeds=[18, 19, 20, 21, 22], n_reps=1000)`, for runs B and C (each on its window).
- **Source of 0.677:** 0.677 = 1.645 × 0.412, `experiments/costs-and-evaluability.md` Table 3, row 5.9 years /
  2,154 days / (a) normal; a fixed ex-ante number, not recomputed with this window. Here it only fills the report's
  margins (this card's verdict is about reproduction).
- **Bootstrap:** a NaN bootstrap CI (a resample with σ = 0) means firmness "at threshold" (pre-registered).
- **Drafts in use** (pending protocol v1.1): B1 hit rate: net_ret > 0 strictly, the forced exit counts · B2 random
  row = median of each column · B3 non-binary random: consecutive 20-day blocks, the last shorter block also enters
  (not applicable here: binary position) · B4 Sharpe at the threshold = `np.quantile`, default method · B5 drawdown as
  a positive magnitude (USDT and %), running peak from the initial balance; the USDT drawdown is the same fall as the
  deepest % drawdown · B6 effective N = 1 with a single variant; counter unadjusted · B7 walk-forward optimism = not
  applicable without selection · B8 minimum sample (N5) in calendar days: 2 years = 730 days, missing days included ·
  B9 Sharpe includes the days out of the market.

## 6. Variants log

> *Blocks hidden multiple testing. With n independent variants and no edge, P(at least one looks significant at 5%) = 1 − 0.95^n
> (n = 10 → 40%, n = 20 → 64%). Correlated variants inflate this less, but every variant still counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Pre-registered version | 2026-12-09 | | |
| 1 | run of the pre-registered version (no change) | 2026-12-10 | known-answer test | outcome 1 |

- **Total variants tried (n):** 0 new (known answer). Diagnosis attempts, if any, are logged here (maximum 3).

## 7. Results

> *Blocks cherry-picking: every question gets a figure, a sample size, and an honest source label.*

- **Run:** `notebooks/22_f41_sma20_reproduction.ipynb`, run once top to bottom on a fresh kernel with
  `scripts/run_notebook.py`, 2026-12-10 19:47:53 → 20:17:50 UTC; run on branch feat/trio-runs, commit 1d5649f. HEAD `ae0fee9d7694e94f3859ea10e86d6725966de570`;
  `git diff --stat ccb66d9 HEAD -- src/ tests/ requirements.txt` empty (the pinned code); numpy 2.5.4, pandas 3.1.1.
- **Data:** Binance BTC/USDT spot 1d from notebook 16's cache (no download): 3,028 candles, 2017-08-17 00:00 →
  2025-11-30 00:00 UTC, 0 missing days; `assert_no_holdout(require_dev=True)` passed. `backtest.assert_causal` passed
  on the SMA(20) rule at 8 dates (2018-03-20 … 2025-11-29).
- **Labels:** backtest figures MEASURED; percentile DERIVED (simulated, seeded).
- **Wall time:** run A < 0.1 s; run B report 849 s (14.1 min); run C report 946 s (15.8 min).

**Run A, buy & hold, 2017-09-06 → 2025-11-30** (rows 3,007; gap_days 0)

| Criterion | Card value | Computed | Tolerance | Result |
|---|---|---|---|---|
| final equity (USDT) | 20,753.56 | 20,753.56 | [20,752.56, 20,754.56] | PASS |
| net Sharpe (simple, annual) | 0.884 | 0.883975 | \|diff\| ≤ 0.001 (diff −0.000025) | PASS |
| trades (sides) | 2 | 2 | exact | PASS |
| buys | 1 | 1 | exact | PASS |
| sells (close_at_end) | 1 | 1 | exact | PASS |
| calendar days, window check (3b; not a 5a criterion) | 3,007 | 3,007 | exact | PASS |

**Run B, fixed SMA(20), 2020-01-01 → 2025-11-30** (`build_report`, settings of 5c; rows 2,160; gap_days 0)

| Criterion | Card value | Computed | Tolerance | Result |
|---|---|---|---|---|
| final equity (USDT) | 4,149.00 | 4,149.00 | [4,148.00, 4,150.00] | PASS |
| net Sharpe (simple, annual) | 0.782 | 0.782352 | \|diff\| ≤ 0.001 (diff +0.000352) | PASS |
| round trips (forced exit counted) | 127 | 127 | exact | PASS |
| window start | 2020-01-01 | 2020-01-01 | exact | PASS |
| window end | 2025-11-30 | 2025-11-30 | exact | PASS |
| calendar days (B8) | 2,160 | 2,160 | exact | PASS |

**Run C, notebook 18's common window, 2018-03-05 → 2025-11-30** (`build_report`, settings of 5c; rows 2,827;
gap_days 0)

| Criterion | Card value | Computed | Tolerance | Result |
|---|---|---|---|---|
| SMA(20): final equity (USDT) | 6,203.80 | 6,203.75 | [6,202.80, 6,204.80] | PASS |
| SMA(20): net Sharpe (simple, annual) | 0.760 | 0.760334 | \|diff\| ≤ 0.001 (diff +0.000334) | PASS |
| SMA(20): round trips (forced exit counted) | 161 | 161 | exact | PASS |
| buy & hold: final equity (USDT) | 7,869.80 | 7,869.82 | [7,868.80, 7,870.80] | PASS |
| buy & hold: net Sharpe (simple, annual) | 0.741 | 0.741322 | \|diff\| ≤ 0.001 (diff +0.000322) | PASS |
| SMA(20) percentile vs own random, seed 18, 1,000 paths (% <), DERIVED | 89.32 (centre; the notebook table shows it rounded to 89.3) | 89.7 | [86.1, 92.5] | PASS |
| calendar days, window check (3b; not a 5a criterion) | 2,827 | 2,827 | exact | PASS |

**Sensitivity only (card 5a): not part of the criterion.** N = 1, so each seed is benchmark 3 with another seed;
1,000 paths each; DERIVED (simulated).

| Seed | Percentile, new report (% < SMA(20)) | Notebook 18, cell 28 |
|---|---|---|
| 19 | 88.7 | 89.8 |
| 20 | 90.3 | 90.2 |
| 21 | 89.8 | 88.2 |
| 22 | 88.7 | 89.1 |

**Totals:** criteria of section 5a: 17 PASS, 0 FAIL; window checks (3b, outside the outcome): 2 PASS, 0 FAIL.

## 8. Deviations (post-inspection)

> *Blocks silent revisions: anything decided after seeing results is labeled, explained, and stays secondary.
> The pre-specified version remains the primary result.*

| Change | Reason | Effect on result |
|---|---|---|
| Weights A and B taken unrounded (20,753.56; 4,149.0; Sharpes 0.884 and 0.782) from the saved outputs (post-inspection) | the ± 1 USDT tolerance is centred on the exact figure, not on its rounded display | none on the run; written before running |
| Run C uses `build_report` on its own window (post-inspection) | it is the only function that runs the random benchmark with the report's settings | none on the run; written before running |
| Pre-registered after the independent review (before any run): symmetric Sharpe criterion, percentile range centred on 89.32 with the noise of both estimates, deterministic window-C criteria, tightened diagnosis, full repo commit pinned | findings 6, 7 and 10 of `experiments/review-m3-m4-f4.md` | none on the run; written before running |
| Trials: the model catalog's F4.1 card says "Own trials 1 (fixed)"; this card counts 0 | the Phase 4 trio table ("0 new if the rule and the data are identical") and D3.d (the same variant re-run adds 0) rule; the catalog text is corrected in protocol / catalog v1.1 | none |
| Runs A and C also report a window-days check against section 3b (3,007 and 2,827 days), outside the outcome; ranges are inclusive and the Sharpe difference is rounded to 12 decimals before the ≤ 0.001 test (written in the notebook before the run, not post-inspection) | section 5a lists the window as a criterion only for run B; the run prompt asked for window days in C as well, and the card rules | none: both checks passed and they do not enter the outcome |
| Claims labelled "written before the run" (in this card and in the notebook's cell 1) rest on the author's word: the notebook was first committed together with its outputs, so git cannot show its code before the run (post-inspection, independent review M5–M7, finding 1) | the commit times and the printed run times fit a single run, but earlier uncommitted runs cannot be ruled out by git | none on the result; from Phase 5 on, the notebook is committed without outputs before it runs (to be fixed in the template in M8) |

## 9. Conclusion

> *Blocks recency and narrative bias: the verdict is judged against section 5 only, not against how the results feel.*

- **Verdict:** outcome 1: "A, B and C reproduce → the scale is calibrated; F4.2 (experiment 23) may run." The
  verdict is about the engine (`src/backtest.py` + `src/report.py`), not the strategy.
- **Multiple testing:** N = 0 new; counter ≥ 18.
- **Key takeaways:**
  - All 17 criteria of section 5a passed; none failed.
  - Final balances: A 20,753.56 (weight 20,753.56), B 4,149.00 (4,149.0), C SMA(20) 6,203.75 (6,203.8),
    C buy & hold 7,869.82 (7,869.8) USDT; the largest gap is 0.05 USDT (C SMA(20)), inside ± 1 USDT.
  - Sharpe ratios: A 0.883975, B 0.782352, C SMA(20) 0.760334, C buy & hold 0.741322; the largest |diff| is
    0.000352 (B), inside 0.001.
  - Trades: A 2 (1 buy, 1 sell); round trips B 127 and C 161, both exact.
  - Seed-18 percentile in C: 89.7, inside [86.1, 92.5] (0.38 points above the centre 89.32).
- **What would change my mind:** a reproduction that depends on a convention changed without a documented reason.
- **Next step:** outcome 1 → experiment 23 (F4.2); outcome 2 → diagnosis (section 5a).
