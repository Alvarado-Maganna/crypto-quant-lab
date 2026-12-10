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
- **Date created:** 2026-12-09
- **Status:** pre-registered
- **Related notebook(s):** to be created in Phase 4 (M5); known answers from `notebooks/17_performance_metrics.ipynb`,
  `notebooks/18_overfitting_and_deflated_sharpe.ipynb`, `notebooks/19_time_series_validation.ipynb`
- **Branch / PR:** feat/trio-cards (no PR yet)

## 1. Hypothesis and economic rationale

> *Blocks HARKing (Hypothesizing After the Results are Known): the claim is fixed before the data speaks.*

- **Claim:** The new engine (`backtest.run` / `run_positions` + `report.build_report`) reproduces three figures
  already known from notebooks 17, 18 and 19, within the tolerances of section 5a: (A) buy & hold, (B) the fixed
  SMA(20) on the same days as notebook 19, (C) the SMA(20)'s percentile against its random benchmark.
- **Why the edge would exist:** not applicable: this is a test of the measuring instrument, not a strategy. Same rule,
  same data, same conventions → the same numbers, unless the engine (or the old notebook) has a bug.

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3, 4 and 5 written before any code or results?** yes — date: 2026-12-09
  (the known answers below were seen in notebooks 17–19; they are the weights of the scale, not new results).

## 3. Data

> *Blocks data snooping: the out-of-sample window is fixed now, so it cannot be moved to where results look good.*

- **Source / exchange / symbols / quote currency:** Binance spot, BTC/USDT (USDT not treated as USD), daily candles
  from the first day of data (2017-08-17), loaded as in notebooks 17–19.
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
| C, percentile against its random | 2018-03-05 00:00 | 2025-11-30 00:00 | 2,827 | 200 bars (notebook 18's common window starts after the SMA(200) warm-up) | notebook 18, cell index (0-based) 8 and 36 |

- `backtest.run(..., start=<start>, end="2025-11-30")`: the last candle (2025-11-30) is only the exit / valuation
  open of the last day, so days = end − start.
- **The account starts in cash, with no position, at each start.** If the rule is long at the close before the start,
  it buys at the open of the start day and pays that entry (as notebook 19 did: a new account at 2020-01-01).
- **Not the holdout:** "Development window only; the holdout (from 2026-12-01) and the seen block (2025-12-01 →
  2026-11-30) are not touched." `assert_no_holdout(bars, require_dev=True)` runs inside every `backtest` call.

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
  (protocol 2.3.a, `cost_scale=2`). The known answers are at ×1; ×2 is reported by the run B report, not tested.
- **Sizing:** all in (f = 1, `sizing.fraction_all_in`).
- **Risk controls:** none (a known-answer test; no live account).
- **Benchmarks:** inside the run B report: buy & hold, fixed SMA(20) (= the strategy: the row says "= strategy"),
  random with the same exposure, max of N random (protocol 6).
- **Bias checks planned:** `backtest.assert_causal` on the SMA(20) rule; `assert_no_holdout` (inside every call);
  Deflated Sharpe in the run B report (N = 18, floor).

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample.*

| Outcome | Criterion |
|---|---|
| **Confirms** the hypothesis | A, B and C all within tolerance (section 5a) |
| **Refutes** the hypothesis | any of A, B or C outside its tolerance |
| **Inconclusive** | not used: a known-answer test either reproduces or it does not |

### 5a. Pre-fixed outcomes and tolerance *(added in Phase 4)*

> *Blocks deciding after the fact: the list of possible outcomes is closed before the run.*

**Tolerance (known answers).** Every weight below was copied from an output already saved in the notebook; nothing was
re-run.

**A. Buy & hold, 0 trials.**

- Weight: final equity **20,753.56 USDT** (shown rounded as 20,754 USDT), net Sharpe **0.884** (shown as 0.88), simple
  daily returns, annual ×√365; window 2017-09-06 → 2025-11-30 (3,007 days).
- Cells: notebook 17, cell index (0-based) **12** (scorecard: "final equity (USDT) 20,753.56"; "Sharpe (rf = 0,
  simple, annual) 0.88"); cell index (0-based) **14** and **20** ("0.884"); cell index (0-based) **32** (summary:
  "20,754 USDT", "0.88 ± 0.35").
- Criterion: final equity within ± 1 USDT of 20,753.56, i.e. [20,752.56, 20,754.56]; Sharpe equal to 0.88 at 2 decimals;
  the run pays the entry and the exit (protocol 2.1.d: exactly 2 trades, one buy and the `close_at_end` sell).

**B. F4.1 fixed SMA(20), same days as notebook 19 (produces the full report: `build_report`).**

- Weight: final equity **4,149.0 USDT**, net Sharpe **0.782** (shown as 0.78), **127 round trips**; window
  2020-01-01 → 2025-11-30 (2,160 days); a new account with no position at the start.
- Cells: notebook 19, cell index (0-based) **16** (money table, row "SMA(20) fixed": "Sharpe 0.782",
  "final equity, net (USDT) 4,149.0", "round trips 127"); also cell index (0-based) 35 ("Sharpe 0.78 ± 0.41; 4,149 USDT").
- Criterion (the strictest of the three): final equity within ± 1 USDT of 4,149.0, i.e. [4,148.0, 4,150.0]; Sharpe
  equal to 0.78 at 2 decimals (×√365); exactly 127 round trips (`report.round_trips`, the forced exit counted);
  the same window (start, end, 2,160 days).

**C. F4.1 percentile against its random benchmark.**

- Weight: **89.3**, notebook 18, cell index (0-based) **28** (column "SMA(20) percentile among its own random
  (% < SMA(20))", seed 18); common window 2018-03-05 → 2025-11-30 (2,827 days); 1,000 paths; seed 18; strict `<`.
  Seeds 19–22 in the same cell: 89.8 / 90.2 / 88.2 / 89.1.
- **Required note:** in notebook 18 each repetition shuffled the 12 SMA lengths with one generator, so the SMA(20)
  used interleaved random numbers; the new report shuffles only the SMA(20). There is no exact reproduction by design.
- Run: `build_report` on the window of C with the settings of section 5c; the figure read is the benchmark 3
  percentile (seed 18) and, as a sensitivity, the N = 1 percentiles of seeds 19–22.
- Criterion: ± 3σ with n = 1,000: σ = √(0.893 · 0.107 / 1,000) ≈ 0.98 points (DERIVED by hand) → accepted if the
  seed-18 percentile is in **[86.4, 92.2]**. Seeds 19–22: sensitivity only, reported, not part of the criterion.

**Pre-fixed outcomes (closed list):**

1. A, B and C reproduce → the scale is calibrated; F4.2 (experiment 23) may run.
2. Any of A, B or C does not reproduce → diagnosis D2.d below; F4.2 does not run until it is closed.

**Diagnosis if it does not reproduce (D2.d, as fixed):** with real data, only F4.1 and the same variant; compare
positions and trades against the old notebook; each difference is attributed to a line of code with a synthetic test
before re-running. An engine error → it is fixed, 0 trials. An error in the old notebook → the new number rules, 0
trials, the failure is logged together with the list of affected figures. A convention changed without a test → +1
trial. Moving a convention until the known figure comes out = snooping, forbidden.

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

- **Seeds:** main = 18; sensitivity = 19, 20, 21, 22.
- **Report settings:** commit of `src/report.py` = `0b0a010`; `build_report(bars, rule, start, end="2025-11-30",
  sharpe_threshold=0.677, dsr_threshold=0.95, percentile_threshold=95, n_variants=1, n_trials_after=18,
  counter_is_floor=True, seeds=[18, 19, 20, 21, 22], n_reps=1000)`, for run B and for run C (each on its window).
- **Drafts in use** (pending protocol v1.1): B1 hit rate net_ret > 0 strictly, forced exit counts · B2 random row =
  median of each column · B3 non-binary random: 20-day blocks, last shorter block included (not applicable here:
  binary position) · B4 Sharpe at the threshold = `np.quantile`, default method · B5 drawdown as a positive magnitude ·
  B6 effective N = 1 with a single variant; counter unadjusted · B7 walk-forward optimism not applicable without
  selection · B9 Sharpe includes the days out of the market.

## 6. Variants log

> *Blocks hidden multiple testing. With n independent variants and no edge, P(at least one looks significant at 5%) = 1 − 0.95^n
> (n = 10 → 40%, n = 20 → 64%). Correlated variants inflate this less, but every variant still counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Pre-registered version | 2026-12-09 | | |

- **Total variants tried (n):** 0 new (known answer).

## 7. Results

> *Blocks cherry-picking: every question gets a figure, a sample size, and an honest source label.*

*Not run yet.*

## 8. Deviations (post-inspection)

> *Blocks silent revisions: anything decided after seeing results is labeled, explained, and stays secondary.
> The pre-specified version remains the primary result.*

| Change (post-inspection) | Reason | Effect on result |
|---|---|---|
| Weights A and B taken unrounded (20,753.56; 4,149.0; Sharpes 0.884 and 0.782) from the saved outputs | the ± 1 USDT tolerance is centred on the exact figure, not on its rounded display | none on the run; written before running |
| Run C also uses `build_report` (on its own window) | it is the only function that runs the random benchmark with the report's settings | none on the run; written before running |

## 9. Conclusion

> *Blocks recency and narrative bias: the verdict is judged against section 5 only, not against how the results feel.*

- **Verdict:** *(after the run)*
- **Multiple testing:** N = 0 new; counter ≥ 18.
- **Key takeaways:** *(after the run)*
- **What would change my mind:** a reproduction that depends on a convention changed without a test.
- **Next step:** outcome 1 → experiment 23 (F4.2); outcome 2 → diagnosis D2.d.
