Follows docs/evaluation-protocol.md v2.1 — complete its checklist.
# Experiment <ID>: <title>

<!--
Pre-registration template. Copy to experiments/<NN>_<short_name>.md.
Write sections 1, 3, 4 and 5 BEFORE writing any code or looking at any result.
Each section starts with the researcher bias it blocks; keep those lines when you copy the template.
Sealing (protocol 8.1.c): after the pre-registration commit, only the header's Status and Related notebook(s) and
sections 6-9 may change; any other change is logged as a deviation in section 8, with its reason.
Commit the notebook without outputs (every code cell outputs: [] and execution_count: null) before running it
(pre-run commit, protocol 8.1.b), then commit it with its outputs (run commit); section 7 cites both, and between
them only outputs, execution counts and metadata may change.
-->

## 0. Header

- **Experiment ID:** <NN>
- **Protocol version:** v2.1 *(the version this card follows)*
- **Title:**
- **Date created:** YYYY-MM-DD
- **Status:** draft | pre-registered | running | done | abandoned *(abandoned experiments are still logged, with the reason)*
- **Related notebook(s):** `notebooks/<NN>_....ipynb`
- **Branch / PR:**

## 1. Hypothesis and economic rationale

> *Blocks HARKing (Hypothesizing After the Results are Known): the claim is fixed before the data speaks.*

- **Claim:** *Testable, with direction and rough magnitude. E.g. "Strategy X earns > 5 bps per trade net of costs out-of-sample."*
- **Why the edge would exist:** *"I believe X happens because of economic/behavioral reason Y." Who is on the other side of the trade, and why do they pay us?*

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3, 4 and 5 written before any code or results?** yes / no — date: YYYY-MM-DD
- *If no: write exactly "No prior hypotheses were recorded" and mark the experiment as **EXPLORATORY**
  (its results generate ideas; they cannot confirm anything).*

## 3. Data

> *Blocks data snooping: the out-of-sample window is fixed now, so it cannot be moved to where results look good.*

- **Source / exchange / symbols / quote currency:** *(e.g. Binance spot BTC/USDT; state if USDT is treated as USD)*
- **Frequency and window (UTC):**
- **Known data issues** *(gaps, timestamp units, delistings / survivorship):*
- **In-sample:** YYYY-MM-DD → YYYY-MM-DD
- **Out-of-sample (test days inside the development block, protocol section 4):** YYYY-MM-DD → YYYY-MM-DD
- **Holdout (protocol section 10):** *not touched. Closed by default: only a frozen rule labelled "indications" or "pass", or one with an exception written in the commit that freezes it, may open it, once, inside the window fixed in that commit (rule 8).*
- **Validation inside in-sample** *(if anything is fitted: walk-forward / purged CV; label horizon in bars and embargo length):*

### 3b. Exact dates *(added in Phase 4)*

> *Blocks window shopping: the exact days are fixed before the run, so the start cannot be moved to where the result looks good.*

- **Start (UTC):** YYYY-MM-DD 00:00 *(first day the account can hold a position: the open of that day)*
- **End (UTC):** YYYY-MM-DD 00:00 *(last exit / valuation open; `backtest.run(..., end=...)`)*
- **Number of days:** *(end − start, in calendar days, missing days included; = `meta["n_days"]` rows when no day is missing)*
- **First bar passed to the rule:** *YYYY-MM-DD 00:00 UTC (fixed; a rule with memory depends on it); gaps counted in rows.*
- **Warm-up:** *days of data before the start that the rule uses (e.g. SMA(20): 20 bars).*
- **Non-candle inputs** *(protocol 1.2.c)*: *which series (funding, open interest, mark price, …), source and window
  (UTC); each enters as an extra column of `bars` aligned to the daily index, after
  `assert_no_holdout(obj, require_dev=True)`; the timestamp convention (which value is known at the close of day t,
  e.g. which 8-hourly funding print). "None" if the rule reads only the candles.*
- **The account starts in cash, with no position, at the start.** If the rule is long at the close before the
  start, it buys at the open of the start day and pays that entry.
- **Not the holdout:** "Development window only; the holdout (from 2026-12-01) and the seen block (2025-12-01 →
  2026-11-30) are not touched."

## 4. Method

> *Blocks tuning after the fact: every parameter is written down before the first run.*

- **Rule:** *Entry, exit, and ALL parameters with their values.*
- **Exact variant** *(added in Phase 4)*: *the signal function and every parameter, and the definition written as a
  formula (e.g. `long_flat.sma_signal(close, window=20)`: 1 if close_t > mean(close_{t-19..t}), else 0).*
- **Rules with memory / state** *(lesson of card 24)*: *the initial state, the first bar passed to the rule, and what
  happens when an input is undefined (e.g. σ = 0 keeps the previous state). Any other choice = another trial (+1).*
- **Timing:** *Signal computed at the close of bar t; executed at the open of bar t+1 (protocol 2.1.e).*
- **Execution convention with file and line** *(added in Phase 4; from the module docstring of `src/backtest.py`)*:
  - Signal computed with data up to the close of day t: `src/long_flat.py:88-89`.
  - Exposure of segment t = signal of t−1 (`timing="next_open"`): `src/long_flat.py:97-98`, `:120`.
  - Execution and valuation open to open: entry at open[t], exit / valuation at open[t+1]; trades happen at
    open[t]: `src/long_flat.py:115-116`, `:228`, `:281`.
  - Account: cash + quantity; qty = notional / price: `src/long_flat.py:239`, `:256`, `:281`.
  - Costs only when the exposure changes, `costs.per_side_parts(notional, SPOT, TAKER)` per side; notional =
    min(f·E, E/(1 + c)), c guessed at f·E and recomputed at the final notional: `src/long_flat.py:225-247`,
    `src/costs.py:150`.
  - End: `close_at_end` sells the open position at the last exit price and pays that sale: `src/long_flat.py:338-343`.
  - Capital 1,000 USDT, f = 1 (100% of equity): notebook 17, cell index (0-based) 2, line 35.
  - Daily return = equity_t / equity_{t−1} − 1: notebook 17, cell index (0-based) 12; notebook 19, cell index
    (0-based) 6, line 9.
  - `build_segments` drops the first and the last candle: `src/long_flat.py:122`. Missing days are not filled
    (a row spans until the next available open): `src/long_flat.py:112`; see `meta["gap_days"]`.
- **Costs** *(mark each as measured or assumed, and give the source):*
  - Fees (maker/taker):
  - Spread:
  - Slippage:
  - Funding (perpetuals; interval and sign: who pays whom):
- **Costs ×1 and ×2** *(added in Phase 4)*: ×1 = `costs.per_side_parts`, spot, taker on both sides (fees: Binance
  VIP 0, no BNB discount, ASSUMED, `costs.FEE_SOURCE`; spread + impact: `costs.spread_impact_bps`, source in
  `costs.cost_components()`). ×2 = every part doubled (`fee`, `spread_impact`, `stress`), protocol 2.3.a,
  `cost_scale=2`. Additional slippage beyond spread + impact = 0 (ASSUMED). Funding: not doubled (perpetuals only).
- **Sizing:** *Scheme and parameters (`src/sizing.py` if used).*
- **Risk controls:** *Max drawdown limit and kill-switch rule (what stops the strategy, and when).*
- **Benchmarks:** *Buy & hold, fixed SMA(20), random with the same exposure, and max of N random (protocol section 6; same costs, same days).* *Name the benchmark used for "mixed" (protocol 8.4.b; buy & hold if none is named).*
- **Bias checks planned:** *Look-ahead test (recompute on truncated data), survivorship, Deflated Sharpe (always; N = cumulative counter after this experiment).*

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample.*

| Outcome | Criterion |
|---|---|
| **Confirms** the hypothesis | *e.g. lower bound of the 95% CI of net return per trade > 0 bps, beats every benchmark, and Deflated Sharpe > 0.95 (always; N = cumulative counter after this experiment)* |
| **Refutes** the hypothesis | *e.g. upper bound of the 95% CI of net return per trade < X bps, or mean ≤ 0 bps* |
| **Inconclusive** | *anything in between, or fewer than N trades* |

- **Firmness** *(protocol 8.3.c, v1.1)*: judged at the verdict level. Confirmed, firm = every criterion passes with a
  margin ≥ 1 SE and none flips under any pre-registered sensitivity; refuted, firm = at least one failing criterion
  fails by ≥ 1 SE and keeps failing under every sensitivity; otherwise "at threshold"; "inconclusive" has no firmness.
- **Expected round trips** *(protocol 4.3.b, v1.1; every card)*: *the expected number of round trips, written before
  running (DERIVED), computed once from the signal alone (positions, never returns or P&L); a parameter changed after
  it = +1 trial; below 30 → say so and get the owner's go-ahead before the run; fewer than 30 in the run →
  "inconclusive". Two-leg round trip = both legs opened and closed. [v1.3] A resize is not a round trip and never counts towards the 30 (protocol 2, 4.3.b).*

### 5a. Pre-fixed outcomes and tolerance *(added in Phase 4)*

> *Blocks deciding after the fact: the list of possible outcomes is closed before the run.*

- **Pre-fixed outcomes:** *a closed list of every possible outcome and what follows from each. "Decide after
  seeing" is not an allowed outcome.*
- **Tolerance** *(known-answer tests only)*: *for each known figure: the figure, its window, the notebook and cell
  index (0-based) where it appears, and the numeric criterion (e.g. balance ± 1 USDT; Sharpe equal to 2 decimals).*

## 5b. Trials

> *Blocks selection bias: the best of N tries looks good even with no edge. Count the tries BEFORE running, and keep
> counting across experiments that reuse the same data (the Deflated Sharpe Ratio needs this N).*

- **Written on:** YYYY-MM-DD *(before running)*
- **Unit** *(added in Phase 4)*: **trial** = one variant (rule + parameters + dataset) evaluated once. **Trades** =
  round trips (buy + sell; the forced exit at the end counts) and, reported apart, position changes (sides).
  The same variant re-run after a bug fix adds 0 but is logged; any other variant adds +1. [v1.3] Each refitted benchmark adds +1; work with synthetic data only adds 0 (protocol 5.1).
- **Trials added by this experiment, counter before / after:** *also add the row to `experiments/trial-counter.md`.*
- **N (this experiment) and the variants tested:** *e.g. N = 12: SMA lengths 5, 10, ..., 200.*
- **Selection criterion:** *how the winner is picked, e.g. "highest net Sharpe on the common window".*
- **Cumulative counter before:** *trials on this dataset before this experiment (write "≥" if it is a floor).*
- **Cumulative counter after:** *before + N; this is the N of the DSR. If it is a floor ("≥"), the DSR is an upper bound.*
- **Counter** *(protocol 5.2.e, by the return stream being graded)*: *which counter this card uses and why:
  directional BTC exposure (any exchange, instrument and bar size, whatever the signal reads) → directional BTC;
  delta-neutral spot + perpetual carry → "BTCUSDT delta-neutral carry, development"; partly hedged or mixed → the
  higher; another coin → its own counter (5.2.f); pooled coins → the highest. Current values:
  `experiments/trial-counter.md` only.*
- **Cumulative trials on the SAME dataset** *(every earlier test on these data counts, including inherited ones;
  "N unknown" is allowed but must be written):*

| Experiment | Dataset (exchange, symbol, frequency) | Dates (UTC) | Variants (N) | Cumulative N |
|---|---|---|---|---|
| | | | | |

## 5c. Seeds and report settings *(added in Phase 4)*

> *Blocks seed shopping and setting tuning: seeds and report parameters are fixed before the run.*

- **Seeds:** main = *...*; sensitivity = *... (4 more; protocol 8.3.a asks for 5 seeds)*.
- **Report settings:** full repo commit = *hash* (not only `src/report.py`; a re-pin is logged as a deviation); `build_report(..., sharpe_threshold=..., dsr_threshold=0.95,
  percentile_threshold=95, n_variants=..., n_trials_after=..., counter_is_floor=..., seeds=[...], n_reps=1000)`.
- **Definitions (protocol v1.1)** (drafts under v1.0, rules since v1.1; the protocol section in brackets):
  - B1 hit rate: net_ret > 0 strictly; the forced exit counts (3.2).
  - B2 random row = median of each column (6, benchmark 3).
  - B3 non-binary random: consecutive 20-day blocks; the last, shorter block also enters; provisional (6, benchmark 3).
  - B4 percentile strictly below; Sharpe at the threshold = `np.quantile`, default method (6).
  - B5 drawdown as a positive magnitude (USDT and %); the running peak starts at the initial balance; the USDT
    drawdown is the same fall as the deepest % drawdown, from its peak (3.2.b, 9.e).
  - B6 effective N = 1 with a single variant; counter unadjusted (5.3.f).
  - B7 walk-forward optimism = not applicable without selection (4.3.a).
  - B8 minimum sample (N5) in calendar days: 2 years = 2 × 365 = 730 days, missing days included (4.3.b).
  - B9 Sharpe includes the days out of the market (3.1.g).

## 6. Variants log

> *Blocks hidden multiple testing. With n independent variants and no edge, P(at least one looks significant at 5%) = 1 − 0.95^n
> (n = 10 → 40%, n = 20 → 64%). Correlated variants inflate this less, but every variant still counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Pre-registered version | | | |

- **Total variants tried (n):**

## 7. Results

> *Blocks cherry-picking: every question gets a figure, a sample size, and an honest source label.*

### Findings

| Question | Figure | n (observations or episodes) | Measured vs. assumed |
|---|---|---|---|
| | | | |

### In-sample

| Metric | Strategy | Buy & hold | Simple model | Random |
|---|---|---|---|---|
| Net return | | | | |
| Sharpe | | | | |
| Max drawdown | | | | |

### Out-of-sample

- **Run on:** YYYY-MM-DD *(once)*; pre-run commit *(notebook without outputs, protocol 8.1.b)*: *hash*; run commit
  *(notebook with outputs)*: *hash*; branch: *name*; start and end (UTC): *as printed by the notebook's own output
  (8.1.d)*

| Metric | Strategy | Buy & hold | Simple model | Random |
|---|---|---|---|---|
| Net return | | | | |
| Sharpe | | | | |
| Max drawdown | | | | |

### Bias checks done

- [ ] No look-ahead *(result, e.g. "truncation test: 0 differences")*
- [ ] No survivorship bias
- [ ] Costs realistic (all four in section 4)
- [ ] Variants counted; Deflated Sharpe (always; N = cumulative counter after)

## 8. Deviations (post-inspection)

> *Blocks silent revisions: anything decided after seeing results is labeled, explained, and stays secondary.
> The pre-specified version remains the primary result.*

| Change (post-inspection) | Reason | Effect on result |
|---|---|---|
| | | |

## 9. Conclusion

> *Blocks recency and narrative bias: the verdict is judged against section 5 only, not against how the results feel.*

- **Open door** *(protocol 14, if it applies)*: fit for practice | not fit for practice, with its DSR and N. *It is not a label.*
- **Verdict:** confirmed | refuted | inconclusive · **Firmness:** firm | at threshold (not for inconclusive; protocol
  8.3.c) · **Mixed:** yes | no (8.4.b) — *cite the section 5 criterion it meets.*
- **Multiple testing:** *n variants from section 6, and how it was accounted for (e.g. Deflated Sharpe = ...).*
- **Key takeaways** *(max 5, each backed by a number):*
  1.
- **What would change my mind:**
- **Next step:**
