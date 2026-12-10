Follows docs/evaluation-protocol.md v1.0 — complete its checklist.
# Experiment 24: F4.4 short-term reversal, z-score −2 / 0

<!--
Pre-registration. Sections 1, 3, 4 and 5 were written before any code ran for this experiment.
No expected result is written here: only criteria. Phase 4 trio: a backtester test, not a bet.
-->

## 0. Header

- **Experiment ID:** 24
- **Title:** F4.4 z-score reversal (entry z ≤ −2, exit z ≥ 0), BTC/USDT spot 1d, long/flat
- **Date created:** 2026-12-09
- **Status:** pre-registered
- **Related notebook(s):** to be created in Phase 4 (M5), after experiment 22 reproduces (outcome 1)
- **Branch / PR:** feat/trio-cards (no PR yet)

## 1. Hypothesis and economic rationale

> *Blocks HARKing (Hypothesizing After the Results are Known): the claim is fixed before the data speaks.*

- **Claim:** an "excessive" drop against the 20-day mean tends to revert. Testable form: the net annual Sharpe on the
  window of section 3b is **> 0.677** (one-sided threshold).
- **Why the edge would exist:** liquidity provision to forced or impatient sellers. Who loses: the seller in a hurry
  (model catalog, F4.4).

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3, 4 and 5 written before any code or results?** yes — date: 2026-12-09

## 3. Data

> *Blocks data snooping: the out-of-sample window is fixed now, so it cannot be moved to where results look good.*

- **Source / exchange / symbols / quote currency:** Binance spot, BTC/USDT (USDT not treated as USD), daily candles
  from 2017-08-17, loaded as in notebooks 17–19.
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
- **Number of days:** 2,160
- **Warm-up:** 20 bars (z needs the last 20 closes, day t included). The entry/exit state is carried from the first
  bar with a defined z (section 4), so the position at the start is the rule's state at the close of 2019-12-31.
- **The account starts in cash, with no position, at the start.** If the rule's state is long at the close of
  2019-12-31, the account buys at the open of 2020-01-01 and pays that entry (as for F4.1 and F4.2).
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
  - The state starts at 0 (flat) at the first bar with a defined z (the 20th bar of data) and is carried forward bar by
    bar; before that bar the signal is NaN. Long/flat, size f = 1.
  - Any other definition (σ of returns, window excluding t, another ddof, other thresholds) = another trial (+1).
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
  (protocol 2.3.a, `cost_scale=2`); the verdict is checked at ×2 (protocol 2.3.b, 8.3).
- **Sizing:** all in (f = 1).
- **Risk controls:** none in this backtest (no live account; the kill switch belongs to Phase 6).
- **Benchmarks:** buy & hold, fixed SMA(20), random with the same exposure, max of N random (protocol 6; same costs,
  same days; all in the `build_report` output). The position is binary, so the 20-day block shuffle (B3) is not used.
- **Bias checks planned:** `backtest.assert_causal` on the rule (several dates inside the window, including days
  while the state is long); σ computed only from past and current closes (no whole-sample σ); `assert_no_holdout`
  (inside every call); Deflated Sharpe with N = 20 (floor).

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample.*

| Outcome | Criterion |
|---|---|
| **Confirms** the hypothesis | net annual Sharpe > 0.677 and the minimum sample of 4.3.b is met |
| **Refutes** the hypothesis | net annual Sharpe ≤ 0.677 and the minimum sample of 4.3.b is met |
| **Inconclusive** | forced when the minimum sample is not met: < 731 test days or < 30 round trips (protocol 4.3.b; the forced exit counts) |

### 5a. Pre-fixed outcomes and tolerance *(added in Phase 4)*

> *Blocks deciding after the fact: the list of possible outcomes is closed before the run.*

- **Tolerance:** not applicable (no known answer).
- **Pre-fixed outcomes (closed list).** First the minimum sample, then the two comparisons:
  - **(c)** minimum sample not met (`report.min_sample_check`: < 731 test days or < 30 round trips) → **"inconclusive"**,
    whatever the Sharpe. **"Inconclusive" is not "does not work":** with rare signals the sample can be too small to
    tell, and that is all it says.
  - Otherwise, the net annual Sharpe (`build_report`, base costs) against:
    - **(a)** the one-sided threshold **0.677**: above → confirmed; at or below → refuted;
    - **(b)** the DSR bar with N = 20: SR₀ annual ≈ **0.78** (DERIVED by hand: `metrics.expected_max_sharpe(20, V)`
      with V = SE², SE annual 0.412, × √365); the report also gives "DSR ≤ x" with N = 20 (floor) and its distance to
      0.95.
  - Each verdict carries its firmness (protocol 8.3: firm / at threshold, including costs × 2 and the 5 seeds) and
    "mixed" if the Sharpe and final-balance differences against buy & hold have opposite signs (8.4.b).
- **Every outcome is labelled "not evidence of edge".** Nothing enters the Phase 5 shortlist or the holdout without
  a Phase 5 card.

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

- **Seeds:** main = 24; sensitivity = 124, 224, 324, 424.
- **Report settings:** commit of `src/report.py` = `0b0a010`; `build_report(bars, rule, "2020-01-01", "2025-11-30",
  sharpe_threshold=0.677, dsr_threshold=0.95, percentile_threshold=95, n_variants=1, n_trials_after=20,
  counter_is_floor=True, seeds=[24, 124, 224, 324, 424], n_reps=1000)`.
- **Drafts in use** (pending protocol v1.1): B1 hit rate net_ret > 0 strictly, forced exit counts · B2 random row =
  median of each column · B3 non-binary random: 20-day blocks, last shorter block included (not applicable: binary
  position) · B4 Sharpe at the threshold = `np.quantile`, default method · B5 drawdown as a positive magnitude ·
  B6 effective N = 1 with a single variant; counter unadjusted · B7 walk-forward optimism not applicable without
  selection · B9 Sharpe includes the days out of the market.

## 6. Variants log

> *Blocks hidden multiple testing. With n independent variants and no edge, P(at least one looks significant at 5%) = 1 − 0.95^n
> (n = 10 → 40%, n = 20 → 64%). Correlated variants inflate this less, but every variant still counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Pre-registered version | 2026-12-09 | | |

- **Total variants tried (n):** 1

## 7. Results

> *Blocks cherry-picking: every question gets a figure, a sample size, and an honest source label.*

*Not run yet. Runs only after experiment 22 ends in outcome 1.*

## 8. Deviations (post-inspection)

> *Blocks silent revisions: anything decided after seeing results is labeled, explained, and stays secondary.
> The pre-specified version remains the primary result.*

| Change (post-inspection) | Reason | Effect on result |
|---|---|---|
| The entry/exit state starts flat at the first bar with a defined z and is carried through the warm-up | the plan did not say where the state starts; this keeps the signal a function of the data up to t only (the same day gets the same position whatever the window), as for F4.1 and F4.2 | none; written before running |
| Minimum sample written as ≥ 731 whole days | 2 years = 2 × 365.25 = 730.5 days (`report.min_sample_check`) | none; written before running |

## 9. Conclusion

> *Blocks recency and narrative bias: the verdict is judged against section 5 only, not against how the results feel.*

- **Verdict:** *(after the run)* — with "not evidence of edge".
- **Multiple testing:** N = 1; counter ≥ 20; DSR ≤ x.
- **Key takeaways:** *(after the run)*
- **What would change my mind:** *(after the run)*
- **Next step:** Phase 4 closing review of the trio.
