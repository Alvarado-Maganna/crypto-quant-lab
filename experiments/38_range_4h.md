Follows docs/evaluation-protocol.md v1.3 — complete its checklist.
# Experiment 38: H1 · Range on BTC, long/flat spot, 4h bars

<!--
Phase 7 card (M3), the only hypothesis of the sealed list. Order: decisions, code and tests -> sections 0-5 of this card
and the preflight notebook without outputs -> reviewer R3 -> corrections -> seal -> preflight run -> run notebook ->
reviewer R4 -> single run. After the seal only the Status, Related notebook(s) and the preflight lines of section 5
change in sections 0-5 (decisions file, section 4), each logged in section 8. Sections 6-9 are written after the seal.
-->

## 0. Header

- **Experiment ID:** 38
- **Protocol version:** v1.3
- **Title:** H1 · Range on BTC, long/flat spot, 4h bars
- **Date created:** 2026-12-22
- **Status:** sealed 2026-12-22 (seal 1); gates passed; run 2026-12-22 (attempt 1) → `verdict: refuted, firm`; `phase label: nothing (DSR ≤ 0.002, N = 67)`
- **Related notebook(s):** `notebooks/38_range_preflight.ipynb` (preflight, counts only; run once on 2026-12-22, run
  commit `41ff17bf84e46933fa22d063559281d7e6afb3bf`); `notebooks/38_range_4h.ipynb` (run, only if the gates pass; run
  once on 2026-12-22, attempt 1: pre-run commit `d2c0fa60bb461546fda0fb53748e6c3967f4ec61`, run commit
  `050d00cd065175144c390b9de32c40745d395416`)
- **Branch / PR:** `feat/phase-7-m3-range`
- **Governed by** (sha256 of the Git blob, `git show HEAD:<file> | sha256sum`). If this card differs from them, they win:

| File | sha256 |
|---|---|
| `docs/evaluation-protocol.md` | `76852be9bb3025e8f3ae42de3e8837582abfa6d8433f9c9a0dc2ebd0b50a84c9` |
| `experiments/phase-7-plan.md` | `b5c6c552f65bf84e67d00954d43c86e30ca56b72510240f4b242c39ee1d6b440` |
| `experiments/phase-7-amendment-1.md` | `cc55ea147c5af4ecec31d4043801f27ab5ca8f4c0bc570dad2e6ec01e1684ec0` |
| `experiments/phase-7-sealed-list.md` | `7ed76f03e53ca88e1b719eec4a9a09acd65eca3be17af922c126dadc1b42dee4` |
| `experiments/phase-5-plan.md` | `1998308758d0df911cb4df93bdfad6b4748d1ad7f8268bfc955e91c7b2fb8084` |
| `experiments/phase-7-m3-decisions.md` | `99a3be78d79438cadcd49b3e4d3fd41d902f11300270ef18cd2a7caa01135145` |

## 1. Hypothesis and economic rationale

> *Blocks HARKing (Hypothesizing After the Results are Known): the claim is fixed before the data speaks.*

- **Claim:** when BTC moves between a support and a resistance defined only with past bars, buying near the bottom
  of a range whose lower zone was already tested and exiting near the resistance, or on a break of the support, earns more after costs than
  chance would explain. Testable form: section 5.
- **Why the edge would exist:** buyers and sellers place orders around prices everyone watches; whoever sells in a hurry
  near the support pays for liquidity. This is an assumption, not a finding.
- **Origin of the idea:** the owner's block 3 of Phase 7, inspired by the videos of Nick Shawn (support and resistance
  zones), known here only through a summary written by an AI: published, not verified here. What is tested is **not** his
  method: no zones drawn by eye, no hedge, no short leg, no averaging down (plan, section 5).

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3, 4 and 5 written before any code or results?** Before any level, signal, count or result of H1 on
  market data: yes, 2026-12-22. The signal code and its tests (invented bars only) were written the same day, before
  this card, so that the card names the real function; as cards 31–33.
- **Seen before writing it:**
  - The results of experiments 22–36 and the relatives named in section 2 of the plan.
  - The myth kitchen (M2, invented data), where some rules that buy falls won in the market with rebound that we built.
    It was not used to choose anything here.
  - Synthetic counts of 14 entry filters (decisions file, section 2): round trips and time in the market only. The
    filter was chosen after them, so not blind to them. 0 trials.
  - **Reading of the sealed list:** its "before any count" is read as a count on **market data**. The synthetic counts
    were made before R3.
- **How H1 differs from its relatives:**
  - **Card 24** (z-score −2 / 0): same economic reason. It buys at a distance from a 20-day mean measured in standard
    deviations and exits at the mean. H1 buys near the bottom of a recent range that was already tested, and exits near
    the past high or at the first open after a close below the support. H1 may still be one more version of that family.
  - **Cards 27, 33 and 36** (Donchian): same kind of levels, opposite entry. They buy when the price breaks above the
    channel; H1 buys near the bottom. The exit on a break of the support resembles their exit channel.
  - **Features `x3 drawdown200` and `x4 dist_high20`** (cards 26, 32, 35): distances to past highs inside a regression, not
    a rule with a support.
  - **Variance ratio 0.881** (notebook 16): a hint of reversal inside the day; H1 works over days to weeks.

## 3. Data

> *Blocks data snooping: the out-of-sample window is fixed now, so it cannot be moved to where results look good.*

- **Source / exchange / symbols / quote currency:** Binance spot BTC/USDT; 4h bars built from 1h klines with
  `long_flat.resample_bars(h1, "4h")` and then `intraday.drop_incomplete_bars(bars, "4h")`. USDT not treated as USD.
- **Files** (sha256 of the bytes on disk; another file → the card is not run, gate (a)):

| Use | File | sha256 |
|---|---|---|
| 1h klines → 4h bars | `data/27_phase6_m1_audit_4h/binance_BTCUSDT_1h_dev_20170817_20251130_last.parquet` | `f84a0ccc3d85094f2321b50ecaad338dfcb9e054c6a65316c17ea7104643989e` |
| Native 1d candles, benchmarks 1–2, run only | `data/16_btc_statistical_tour/binance_BTCUSDT_1d_2017-08-17_2025-11-30_last.parquet` | `73e802e2cf52a535d96fd56f63845a5b4abb956d358b675ba79e49b1e2009520` |

- **Frequency and window (UTC):** 4h bars, section 3b.
- **Known data issues:** 54 missing 4h bars of 18,167 (0.30 %), longest run 36 h (MEASURED, Phase 6 M1). Not filled: no
  decision at a missing bar, the position is held to the next open, and the levels count the bars that exist.
- **In-sample:** walk-forward; the only choice in sample is which of the 2 variants trades each fold.
- **Out-of-sample:** 2020-01-01 → 2025-11-30, inside the development block.
- **Holdout (protocol section 10):** not touched. Closed by default (rule 8).
- **Validation inside in-sample:** expanding walk-forward from `train_start`, annual folds (main); rolling 2 years
  (sensitivity). Nothing is fitted, so no label horizon and no embargo; the purge of 21 days in section 5c is the
  minimum of protocol 12, I5, and fixed rules do not use it.

### 3b. Exact dates *(added in Phase 4)*

> *Blocks window shopping: the exact days are fixed before the run, so the start cannot be moved to where the result looks good.*

- **Start (UTC):** 2020-01-01 00:00 · **End (UTC):** 2025-11-30 00:00 (that bar gives only the last price) ·
  **Number of days:** 2,160
- **`train_start`:** 2018-01-01
- **First bar passed to the rule:** 2017-08-17 04:00 UTC, the first complete 4h bar; the state is carried from it.
- **Warm-up:** L bars (90 = 15 days; 180 = 30 days).
- **Non-candle inputs:** none.
- **The account starts in cash, with no position, at the start.** If the rule is long at the close before the start, it
  buys at the open of the start day and pays that entry.
- **Not the holdout:** "Development window only; the holdout (from 2026-12-01) and the seen block (2025-12-01 →
  2026-11-30) are not touched."

## 4. Method

> *Blocks tuning after the fact: every parameter is written down before the first run.*

- **Rule:** buy near the support if the lower zone was already tested; exit near the resistance or on a break of the support. Long or flat, 0 or 1.
- **Exact variant:** `h1_range.h1_signal(bars, n_bars=L)`. For the decision bar t:
  - S = min(low_{t−L … t−1}), R = max(high_{t−L … t−1}), z(x) = (x − S) / (R − S). Bar t is excluded.
  - **Exit** if long: close_t < S, or z(close_t) ≥ 0.80.
  - **Entry** if flat: 0 ≤ z(close_t) ≤ 0.20, **and** the lower zone was tested: some bar i of the window has
    z(low_i) ≤ 0.20 and a later bar j of the window has z(close_j) ≥ 0.50; **and** the rule is not waiting.
  - **Waiting:** starts at any close_t < S, long or flat; ends at a bar with z(close_t) > 0.20.
  - Otherwise the previous state.
- **Variants (declared order):** V1 `range_90` (L = 90 bars, 15 days), V2 `range_180` (L = 180 bars, 30 days). Any other
  definition is another trial, and this season has no more.
- **Rules with memory / state:** flat and not waiting at bar index L (0-based), where the rule already applies; NaN
  before. An undefined price raises an error. R = S: no entry, the waiting does not end; close < S still exits and waits. No tolerance in comparisons.
- **Decision points:** every bar (`intraday.EVERY_BAR`).
- **Timing:** signal at the close of bar t; executed at the open of the next existing bar (protocol 2.1.e).
- **Execution convention:** the engine of card 33 on 4h bars: trade and value open to open, costs only when the exposure
  changes, `close_at_end` sells at the end, capital 1,000 USDT, f = 1. Equity is read once per calendar day at 00:00 UTC
  and every metric uses daily rows (12, I3). Code: `src/backtest.py` (`run_positions`), `src/long_flat.py`
  (`build_segments`, `positions`).
- **Costs** (spot): taker fee 0.10 % per side, Binance VIP 0 (ASSUMED, `costs.FEE_SOURCE`); spread + impact
  `costs.spread_impact_bps` (source in `costs.cost_components()`); additional slippage 0 (ASSUMED: the intraday spread
  may be larger); funding does not apply. **×2** = every part doubled. **×3** informative only (12, I8).
- **Sizing:** all in (f = 1). No leverage.
- **Risk controls:** kill switch at 30 % below the running peak, sensitivity only.
- **Benchmarks:** buy and hold and fixed SMA(20) on native 1d bars; random with the same exposure and maximum of N random
  on 4h bars. **"Mixed" is measured against buy and hold.**
- **Bias checks planned:** `assert_causal` in the preflight and inside `build_search_report`; levels exclude bar t;
  Deflated Sharpe with N = the directional BTC counter after this card.

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample.*

**Said before the run:**

- **"nothing" says little.** In the invented market of the power map, a rule with a true net Sharpe of 1.5 was labelled
  "nothing" 62.5 % of the time (amendment 1), and that rule was in the market 50 % of the time.
- **This rule is expected to be in the market much less**, about 15 % of the time in a random walk (measured on synthetic
  data). At 15 %, avoiding "mixed" against buy and hold needs a Sharpe of about 1.93 (DERIVED; costs ignored, constant
  volatility, exposure independent of returns; decisions file, RB9). The power of the bar at 15 % was never measured. So the card
  can end in "nothing" even with an edge, and "indications" is unlikely. The rule was not loosened for this reason.

### Gates before any run (plan TC7; decisions file RB11–RB13)

- **(a) File:** the sha256 of section 3.
- **(b) Count:** ≥ 730 out-of-sample days and ≥ 30 round trips. A position open at the end counts.
- **(c) Cost:** round trips / (days / 365) × 0.40 % ≤ 25 %, exact arithmetic; exactly 25 % passes.
- **One variant that fails (b) or (c) → the card is not run**, 0 trials, no redesign, label "not evaluable".
- An undefined position inside the window is a set-up error: it stops before any count is shown.

**Expected round trips (protocol 4.3.b), counted once from the signal alone; filled after the seal:**

| Variant | Out-of-sample days | Bars in window | Undefined bars | Round trips | Position changes | Annual cost (%) | (b) | (c) |
|---|---|---|---|---|---|---|---|---|
| V1 `range_90` | 2160 | 12940 | 0 | 74 | 148 | 5.0019 | True | True |
| V2 `range_180` | 2160 | 12940 | 0 | 42 | 84 | 2.8389 | True | True |

"Bars in window" are all the 4h bars of the window, not the time in the market.

- **Run status:** `run_status: 'run' | (b) fails: none | (c) fails: none`
- **Preflight stamps:** start: 2026-12-22 20:28:28 UTC · end: 2026-12-22 20:28:30 UTC
- **Pre-run commit and run commit of the preflight:** pre-run (seal 1) `6ca9107457b425477af39c6c15c2da2dc4ec60d2`; run `41ff17bf84e46933fa22d063559281d7e6afb3bf`

### Decision table (only if the card runs)

`verdict.verdict` from `verdict.criteria_from_report(rep, sharpe_threshold=0.676, dsr_threshold=0.95,
percentile_threshold=95, percentile_source="max of N, main")`, in this order:

| Outcome | Criterion |
|---|---|
| **Inconclusive** | < 730 days or < 30 round trips of the stitched strategy. It is not "refuted" |
| **Confirmed** | all three, costs × 1, stitched out-of-sample strategy, daily rows: **(i)** net annual Sharpe > **0.676** (1.645 × 0.411, SE = 1/√(2,160/365), as card 33); **(ii)** minimum DSR over V (a) and V (b) ≥ **0.95** with N = **67**; **(iii)** percentile ≥ **95** against the maximum of N random with N = 2, seed 38 |
| **Refuted** | any other case with the minimum sample met |

- **Preflight against run:** the walk-forward picks one variant per fold, so the run can have a different number of round
  trips. Fewer than 30 → "inconclusive (N5)", "not evaluable", and the 2 trials still count.
- **Firmness** (protocol 8.3.c): from `verdict()`, with all the sensitivities `criteria_from_report` builds.
- **Mixed** (8.4.b): against buy and hold; shown next to any outcome.
- **Phase label** (TC9): `verdict.phase_label(run_status=verdict.RUN, verdict=v, **verdict.phase_label_inputs(rep, bars,
  n_final=67))`, rules of `phase-5-plan.md` D10 unchanged.
- **Informative only:** SR₀ reference ≈ 0.981 (N = 67, SE 0.411, DERIVED); effective N; rolling walk-forward; optimism;
  kill switch; Sharpe without the best year; return per year; largest fall inside a day; costs × 3; each variant without
  selection; time in the market.
- **Every outcome is labelled "not evidence of edge"; no outcome authorizes real money.**

### 5a. Pre-fixed outcomes and tolerance *(added in Phase 4)*

> *Blocks deciding after the fact: the list of possible outcomes is closed before the run.*

- **Closed list:** not run — data gate; not run — N5 by design; not run — cost gate; inconclusive (N5); confirmed;
  refuted; each run outcome with its "mixed" flag and phase label (pass / indications / nothing / not evaluable); not
  evaluable — no eligible variant; not evaluable — label undefined; not evaluable — technical.
- **What follows:** "indications" or "pass" → paper trading is discussed, never real money directly; the variant of the
  last fold may be frozen under rule 8. Any other outcome → the idea stops here in this season; no other L, filter or
  window. In every case the season's list is finished (TC15).
- **Tolerance:** not applicable.

## 5b. Trials

> *Blocks selection bias: the best of N tries looks good even with no edge. Count the tries BEFORE running, and keep
> counting across experiments that reuse the same data (the Deflated Sharpe Ratio needs this N).*

- **Written on:** 2026-12-22 *(before the preflight and before any run)*
- **Unit:** trial = one variant evaluated once; trades = round trips and, apart, position changes.
- **N (this experiment):** **2** if it runs (`range_90`, `range_180`); **0** if not. No refitted benchmark.
- **Selection criterion:** in each fold, the highest in-sample net annual Sharpe (costs × 1, daily rows); exact tie → the
  first in the declared order.
- **Cumulative counter before:** ≥ 65. **After:** **≥ 67**, the N of the DSR (a floor, so "DSR ≤ x").
- **Counter** (5.2.e (a)): directional BTC.
- **Cumulative trials on the SAME dataset:** `experiments/trial-counter.md`.

## 5c. Seeds and report settings *(added in Phase 4)*

> *Blocks seed shopping and setting tuning: seeds and report parameters are fixed before the run.*

- **Seeds:** main = 38; sensitivity = 138, 238, 338, 438.
- **Report settings:**

```python
from src import intraday, report
from src.h1_range import h1_signal
from src.search import Variant

variants = [Variant(name, rule=lambda b, n=n: h1_signal(b, n_bars=n), decision_points=intraday.EVERY_BAR)
            for name, n in (("range_90", 90), ("range_180", 180))]
rep = report.build_search_report(
    bars, variants,
    test_periods=[("2020-01-01", "2021-01-01"), ("2021-01-01", "2022-01-01"), ("2022-01-01", "2023-01-01"),
                  ("2023-01-01", "2024-01-01"), ("2024-01-01", "2025-01-01"), ("2025-01-01", "2025-12-01")],
    train_start="2018-01-01", seeds=[38, 138, 238, 338, 438], n_trials_after=67, counter_is_floor=True,
    purge_days=21, rolling_years=2, sharpe_threshold=0.676, dsr_threshold=0.95, percentile_threshold=95,
    n_reps=1000, bar_size="4h", daily_bars=daily_bars)
```

- **Code pin:** the full pre-run commit, recorded in section 7; its `src/`, `tests/` and `requirements.txt` equal the seal.
- **Definitions:** B1–B9 of the template apply, on daily rows (12, I3).

## 6. Variants log

> *Blocks hidden multiple testing. With n independent variants and no edge, P(at least one looks significant at 5%) = 1 − 0.95^n
> (n = 10 → 40%, n = 20 → 64%). Correlated variants inflate this less, but every variant still counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Pre-registered version (sections 0–5): `range_90`, `range_180` | 2026-12-22 | sealed list, amendment 1 | — |
| 1 | Run (single, attempt 1; seal `6ca9107`, pre-run commit `d2c0fa6`, run commit `050d00c`) | 2026-12-22 | M3 | 2 trials counted (results seen) |

- **Total variants tried (n):** 2 (2 variants), as planned in section 5b; directional BTC counter after this card: **≥ 67**.

## 7. Results

> *Blocks cherry-picking: every question gets a figure, a sample size, and an honest source label.*

Every number is copied from the outputs saved in `notebooks/38_range_4h.ipynb` (run commit `050d00c`); none is computed
afterwards. Labels as protocol 9.b: backtest figures MEASURED; SE, CIs, PSR, DSR, USDT decomposition, effective N,
optimism and random benchmarks DERIVED; fees and the additional slippage of 0 ASSUMED. Window of every figure, unless
said otherwise: 2020-01-01 → 2025-11-30 (UTC), 2,160 days, out of sample.

Headings of the template, in the order of card 33:

- **Findings:** the table below.
- **In-sample:** not applicable as a table. Nothing is fitted: the in-sample step only picks one of the 2 variants in
  each fold, and the notebook prints only the in-sample Sharpe of the chosen variant per fold (7e). It prints no
  in-sample net return or drawdown for the strategy or the benchmarks.
- **Out-of-sample:** 7a (run record) and 7d (tables at costs × 1 and × 2).
- **Bias checks done:** 7f.

### Findings

| Question | Figure | n (observations or episodes) | Measured vs. assumed |
|---|---|---|---|
| Net annual Sharpe of the stitched strategy, costs × 1 | -0.212755 (-0.213 ± 0.411) | 2,160 daily rows; 67 round trips | MEASURED (SE DERIVED) |
| Minimum DSR over V (a) and V (b), N = 67 | 0.001844 (DSR ≤ 0.002) | 2,160 daily rows | DERIVED |
| Percentile against the max of N = 2 random, seed 38 | 0.7 | 1,000 reps | DERIVED |
| Percentile against random with the same exposure, seed 38 | 8.5 (median Sharpe 0.332) | 1,000 runs | DERIVED |
| Final balance from 1,000 USDT, costs × 1 | 628.82 USDT (buy & hold 12,594.54; random median 1,355.19) | 2,160 days | MEASURED (random DERIVED) |
| Hit rate of the round trips | 25.4 % (random median 49.3 %) | 67 round trips | MEASURED (random DERIVED) |

### 7a. Run record

- **Run on:** 2026-12-22 (once, attempt 1), branch `feat/phase-7-m3-range`.
- **Pre-run commit** (notebook without outputs, protocol 8.1.b; the code pin):
  `d2c0fa60bb461546fda0fb53748e6c3967f4ec61`. Its `src/`, `tests/` and `requirements.txt` are equal to the seal
  (`6ca9107457b425477af39c6c15c2da2dc4ec60d2`); the notebook checked it before loading any data (check (b)).
- **Run commit** (notebook with outputs): `050d00cd065175144c390b9de32c40745d395416`. Between the two commits only the
  outputs and execution counts of the notebook changed.
- **Stamps (protocol 8.1.d, from the notebook output):** run started 2026-12-22 22:23:54 UTC, ended 2026-12-22 23:50:49 UTC;
  duration 5,215 s (1.45 h). Card section 5c finished in 5,213 s. Stamp of RB16: 2026-12-22 22:23:56 UTC.
- **Interpreter:** python 3.13.7 of `.venv`, numpy 2.5.4, pandas 3.1.1.
- **Checks before any data (a)–(h):** all passed (seal 1, code equal to the seal, the 6 governing documents, preflight
  cells, sections 0–5 equal to the fill commit `37f6c57`, HEAD = the pre-run commit, the 12 lines of section 5c, the log).
- **Seeds and repetitions:** [38, 138, 238, 338, 438], main 38; 1,000 repetitions of the random benchmarks; block bootstrap with
  blocks of 20 and 5,000 resamples.
- **Data:** 18,113 complete 4h bars, 2017-08-17 04:00 → 2025-11-30 20:00 UTC; 54 of 18,167 expected bars missing (not
  filled); 3,028 native 1d candles for benchmarks 1-2. The sha256 of both files matched section 3 and
  `assert_no_holdout(require_dev=True)` passed: development window only. In the window: 12,940 4h bars; missing bars 20
  (bar rows spanning > 1 bar: 15); days with no bar 0; days whose first bar is not at 00:00 7.
- **Preflight reproduced (RB28 b):** round trips of `h1_signal` on these bars: `range_90` 74, `range_180` 42, as section 5.
- **Signal at the close before the start (2019-12-31):** 0. Warm-up (bars): `range_90` 91, `range_180` 181.

### 7b. Minimum sample, criteria and verdict

- **Minimum sample (evaluated first):** 2,160 calendar days of test (≥ 730: yes) and **67 round trips** of the stitched
  strategy (≥ 30: yes; the forced exit counts). The verdict is not forced to "inconclusive".

**Criteria table** (costs × 1, stitched out-of-sample strategy, daily rows; margins in SE, without sign):

| Criterion | Threshold | Value | Margin (SE) | Passes | Sensitivities | `upper_bound_only` |
|---|---|---|---|---|---|---|
| (i) Sharpe > threshold | > 0.676 | -0.212755 | 2.160782 | **no** | log returns: False, costs x2: False, bootstrap seed 38: False, bootstrap seed 138: False, bootstrap seed 238: False, bootstrap seed 338: False, bootstrap seed 438: False | False |
| (ii) DSR ≥ threshold | ≥ 0.95 (DSR ≤ 0.002, N = 67) | 0.001844 | 4.548455 | **no** | log returns: False, costs x2: False, V (a): False, V (b): False | False |
| (iii) percentile ≥ threshold | ≥ 95 (max of N = 2, seed 38, 1,000 reps) | 0.700000 | 3.143866 | **no** | log returns: False, seed 138: False, seed 238: False, seed 338: False, seed 438: False, costs x2: False | False |

- **Verdict:** `verdict: refuted, firm` (`outcome refuted | firmness firm | firm_by Sharpe > threshold | inconclusive reason None`).
- **Mixed (8.4.b, RB8, against buy & hold on native 1d bars):** no (Sharpe difference -1.219742; final-balance difference
  -11,965.73 USDT).
- **Firmness (8.3.c):** `firm_by Sharpe > threshold`, as printed: (i) fails by 2.160782 SE (≥ 1 SE) and is False under
  every sensitivity of its row.

### 7c. Phase label (TC9, N_final = 67)

- `phase label: nothing (DSR ≤ 0.002, N = 67)`
- `inputs: n5_met = True, n_final = 67, dsr_min = 0.001844489677439498, pct_max_n = 0.0, sharpe_costs_x2 = -0.30656010145918305, sharpe_ex_best_year = -0.2834192934637548`

| Label | Condition | Met |
|---|---|---|
| pass | verdict is confirmed | no |
| pass | not mixed | yes |
| pass | dsr_min ≥ 0.95 | no |
| indications | n5_met | yes |
| indications | dsr_min ≥ 0.80 | no |
| indications | pct_max_N ≥ 90 | no |
| indications | sharpe_costs_x2 > 0 | no |
| indications | not mixed | yes |
| indications | sharpe_ex_best_year > 0 | no |

- In this card the N of the DSR and N_final are both 67 (as printed: n_trials_after 67, N of the DSR 67, N_final 67).

### 7d. Base costs and costs × 2

Strategy and benchmarks on the same daily rows, every amount on 1,000 USDT. The random row is the median of each column
over its runs (B2). Exposure (%) = share of the time in the market.

| Row | Costs | Final balance (USDT) | CAGR (%) | Max drawdown (%) | Max drawdown (USDT) | Peak → recovery | Sharpe ± SE | Sortino | Calmar | Round trips | Costs (USDT) | Hit rate (%) | Exposure (%) | Label |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| strategy | × 1 | 628.82 | -7.54 | 43.95 | 484.49 | not recovered, ≥ 1666 days | -0.213 ± 0.411 | -0.299 | -0.172 | 67 | 113.30 | 25.4 | 17.2 | MEASURED |
| buy & hold | × 1 | 12,594.54 | 53.43 | 76.63 | 7,184.31 | 847 days | 1.007 ± 0.420 | 1.472 | 0.697 | 1 | 13.64 | 100.0 | 100.0 | MEASURED |
| SMA(20) fixed | × 1 | 4,149.00 | 27.18 | 66.80 | 3,910.76 | not recovered, ≥ 1742 days | 0.782 ± 0.406 | 1.223 | 0.407 | 127 | 744.12 | 25.2 | 54.2 | MEASURED |
| random, same exposure (median of 1000) | × 1 | 1,355.19 | 5.27 | 45.54 | 730.75 | 1450 days (median; open episodes counted to the end) | 0.332 ± 0.409 | 0.495 | 0.122 | 67.0 | 168.98 | 49.3 | 17.1 | DERIVED |
| strategy | × 2 | 549.95 | -9.61 | 50.14 | 546.69 | not recovered, ≥ 1666 days | -0.307 ± 0.411 | -0.427 | -0.192 | 67 | 212.80 | 25.4 | 17.2 | MEASURED |
| buy & hold | × 2 | 12,569.34 | 53.38 | 76.63 | 7,177.14 | 847 days | 1.006 ± 0.420 | 1.472 | 0.697 | 1 | 27.25 | 100.0 | 100.0 | MEASURED |
| SMA(20) fixed | × 2 | 3,218.27 | 21.84 | 69.35 | 3,866.06 | not recovered, ≥ 1742 days | 0.679 ± 0.406 | 1.058 | 0.315 | 127 | 1,289.96 | 25.2 | 54.2 | MEASURED |
| random, same exposure (median of 1000) | × 2 | 1,185.22 | 2.91 | 47.54 | 741.13 | 1501 days (median; open episodes counted to the end) | 0.242 ± 0.409 | 0.357 | 0.064 | 67.0 | 315.06 | 46.3 | 17.1 | DERIVED |

Sharpe uncertainty (protocol 3.3; DERIVED):

| Row | Costs | Sharpe (annual) | ± 1 SE (annual) | 95% CI analytic | 95% CI block bootstrap (main seed) | PSR (SR* = 0) | Sharpe, log returns | PSR, log returns |
|---|---|---|---|---|---|---|---|---|
| strategy | × 1 | -0.213 | 0.411 | [-1.019, 0.593] | [-0.919, 0.461] | 0.302 | -0.331 | 0.210 |
| buy & hold | × 1 | 1.007 | 0.420 | [0.185, 1.829] | [0.187, 1.876] | 0.992 | 0.678 | 0.945 |
| SMA(20) fixed | × 1 | 0.782 | 0.406 | [-0.013, 1.578] | [-0.181, 1.684] | 0.973 | 0.579 | 0.921 |
| strategy | × 2 | -0.307 | 0.411 | [-1.113, 0.499] | [-1.020, 0.368] | 0.228 | -0.425 | 0.150 |
| buy & hold | × 2 | 1.006 | 0.420 | [0.184, 1.829] | [0.186, 1.875] | 0.992 | 0.677 | 0.945 |
| SMA(20) fixed | × 2 | 0.679 | 0.406 | [-0.117, 1.476] | [-0.293, 1.594] | 0.953 | 0.475 | 0.877 |

- Strategy, block bootstrap 95% CI at costs × 1 by seed: 38 [-0.919, 0.461]; 138 [-0.911, 0.484]; 238 [-0.918, 0.469];
  338 [-0.905, 0.437]; 438 [-0.927, 0.485]; NaN resamples 0 of 5,000 in each; lower bound > 0: no in each.
- DSR ≤ 0.001 at costs × 2; DSR ≤ 0.001 on log returns at costs × 1 (N = 67).
- The max of N random benchmark has no row in the table: the notebook prints only its percentiles and the Sharpe at the
  threshold (7e).

### 7e. Informative items (card section 5; none of them changes the verdict or the label)

- **Costs × 3 (I8, informative only):** strategy annual Sharpe -0.399463; final balance 480.98 USDT.
- **Percentile against chance, random with the same exposure** (benchmark 3, seed 38, 1,000 runs): **8.5** at costs × 1
  (Sharpe at the threshold 0.988; median 0.332); 8.4 at costs × 2 (Sharpe at the threshold 0.894; median 0.242).
- **Percentile against the max of N random, costs × 1:** N = 2, seed 38: 0.7 (Sharpe at the threshold 1.080); N = 2, seed
  138: 0.8 (1.068); N = 2, seed 238: 0.4 (1.092); N = 2, seed 338: 0.3 (1.061); N = 2, seed 438: 0.3 (1.085); N = 67
  (sensitivity: counter after), seed 38: 0.0 (1.510). Costs × 2: N = 2, seed 38: 0.6 (0.992); N = 67, seed 38: 0.0 (1.417).
- **Sharpe without the best year:** -0.283 (best year 2023, net return 5.0%, dropped; 1,795 days left); -0.369 at costs × 2
  (best year 2023, net return 2.5%).
- **Kill switch at 30% below the running peak (sensitivity only, plan D9):** triggered on 2021-07-20 (equity 768.04 USDT,
  peak 1,102.49 USDT at 2021-05-08); exit 2021-07-22 at 32,144.51 (kill switch sale, caused by the switch); final 827.90
  USDT against 628.82 USDT without the kill switch.
- **Walk-forward:** optimism main / rolling 0.156758 / 0.207655; rolling 2 years, out-of-sample Sharpe -0.084784.
- **SR₀ reference** (N = 67, annual SE 0.411; DERIVED): 0.981; the report's SR₀ × √365 with V (a) / V (b): 0.558200 / 0.981530.
- **DSR detail (costs × 1):** V (a) = 0.000149907, SR0 daily 0.0292, DSR 0.030; V (b) = 0.0004635, SR0 daily 0.0514,
  DSR 0.002; raw kurtosis 26.58, skewness -0.01.
- **Effective N:** 1.5327206784627945 against the counter N = 67 (the DSR uses the counter, 5.3.g).
- **USDT decomposition** (on 1,000, mean daily return × 365, uncompounded, costs × 1): V (b): total -50.34; explained by the
  search 232.25; rest -282.59 ± 97.32 (95%: -473.34 to -91.83). V (a): total -50.34; explained by the search 132.08; rest
  -182.42 ± 97.32 (95%: -373.17 to 8.33).
- **Largest fall inside a day** (card name; RB32: the largest fall from the running peak measured at the opens of the 4h bars
  over the whole window, not the fall of one day): 44.44% = 494.00 USDT; 50.62% = 556.60 USDT at costs × 2.
- **Warnings during the main computation:** 148036 (1 kind): `UserWarning: 12 4h row(s) span more than one bar (32 missing
  bar(s)): no decision at a missing bar, the position is held to the next open (C6)` (the example printed).
- **Not applicable (report):** random benchmark with non-binary position (binary position); funding (spot); position
  agreement with the SMA(20) (the strategy runs on 4h bars and the SMA(20) on 1d bars, protocol I6).

Net return per calendar year, % (costs × 1):

| Year | Strategy | Buy & hold |
|---|---|---|
| 2020 | -0.3 | 301.6 |
| 2021 | -8.4 | 59.8 |
| 2022 | -1.7 | -64.2 |
| 2023 | 5.0 | 155.6 |
| 2024 | -19.9 | 121.3 |
| 2025 | -16.8 | -3.1 |

Per fold, main walk-forward (expanding):

| Fold | Test | Training window | Chosen variant | Sharpe in sample (annual) | Sharpe OOS of the fold (annual, informative) |
|---|---|---|---|---|---|
| 1 | 2020-01-01 → 2020-12-31 | 2018-01-01 → 2019-12-30 | range_180 | -0.106364 | 0.049158 |
| 2 | 2021-01-01 → 2021-12-31 | 2018-01-01 → 2020-12-30 | range_180 | -0.075394 | -0.017489 |
| 3 | 2022-01-01 → 2022-12-31 | 2018-01-01 → 2021-12-30 | range_90 | -0.040849 | 0.046265 |
| 4 | 2023-01-01 → 2023-12-31 | 2018-01-01 → 2022-12-30 | range_90 | -0.030349 | 0.472388 |
| 5 | 2024-01-01 → 2024-12-31 | 2018-01-01 → 2023-12-30 | range_90 | 0.005943 | -0.895376 |
| 6 | 2025-01-01 → 2025-11-30 | 2018-01-01 → 2024-12-30 | range_90 | -0.088971 | -0.960394 |

Per fold, rolling walk-forward (2 years):

| Fold | Test | Training window | Chosen variant | Sharpe in sample (annual) | Sharpe OOS of the fold (annual, informative) |
|---|---|---|---|---|---|
| 1 | 2020-01-01 → 2020-12-31 | 2018-01-01 → 2019-12-30 | range_180 | -0.106364 | 0.049158 |
| 2 | 2021-01-01 → 2021-12-31 | 2019-01-01 → 2020-12-30 | range_90 | 0.286791 | 0.441041 |
| 3 | 2022-01-01 → 2022-12-31 | 2020-01-01 → 2021-12-30 | range_90 | 0.443316 | 0.050600 |
| 4 | 2023-01-01 → 2023-12-31 | 2021-01-01 → 2022-12-30 | range_90 | 0.285992 | 0.472388 |
| 5 | 2024-01-01 → 2024-12-31 | 2022-01-01 → 2023-12-30 | range_90 | 0.179559 | -0.895376 |
| 6 | 2025-01-01 → 2025-11-30 | 2023-01-01 → 2024-12-30 | range_90 | -0.352072 | -0.960394 |

- Variant of the last fold of the main walk-forward (RB6; protocol section 10, rule 8, only if the label allows it): range_90.

Each variant out of sample without selection (costs × 1):

| Variant | Sharpe OOS (annual) | Sharpe OOS (daily) | Round trips | Time in the market (%) |
|---|---|---|---|---|
| range_90 | -0.028057 | -0.001469 | 74.0 | 16.774691 |
| range_180 | -0.358862 | -0.018784 | 42.0 | 19.197531 |

### 7f. Bias checks

- [x] No look-ahead: `backtest.assert_causal` runs inside `build_search_report` on dates of every fold and stops the run if
  it fails; the run finished. The levels read only earlier bars (bar t excluded, section 4).
- [ ] No survivorship bias: not ruled out. BTC is studied because it survived; buy & hold carries the same bias.
- [x] Costs as section 4: fees, spread and impact at × 1 and × 2 (× 3 informative); additional slippage 0 is ASSUMED; no
  funding (spot).
- [x] Variants counted: 2 trials; DSR with N = 67 (the cumulative counter after this card, a floor: "DSR ≤ x").

### 7g. Limitations

- One asset, one exchange and about six years. BTC is studied because it survived; buy and hold carries the same bias.
- The grade is for **this exact rule** (RB2–RB5, L = 90 and 180, 4h bars, long or flat). It says nothing about supports drawn
  by eye, other markets, other bar sizes, short positions or hedges.
- The lower zone was tested, not the exact support, and the resistance was not required to be touched twice (RB2).
- Fees and an additional slippage of 0 are ASSUMED. A larger intraday spread would only make the result worse.
- The entry filter was chosen after synthetic counts of round trips, without any return (decisions file, section 2).
- The 95 % interval of the Sharpe (−1.019 to 0.593) still includes small positive values. The run does not prove that the
  true Sharpe is negative.
- The warnings of block 3 (148,036, one kind) are the expected notice about missing 4h bars, repeated in each simulation.

## 8. Deviations (post-inspection)

### 8.0 Corrections before the seal (reviewer R3, 2026-12-22; 0 trials)

Sections 0–5 changed after R3 (`experiments/review-card-38-f7.md`) and before the seal and any count on market data.
No rule, window, variant, threshold, gate or seed changed.

| Where | What changed | Finding |
|---|---|---|
| §0 | sha256 of the decisions file (version 1.1) | process |
| §1, §2, §4 | "tested support" → the lower zone was tested; the reading of "before any count"; the difference with card 24 | 1, 5, 7 |
| §3 | why the purge is 21 days | 16 |
| §4 | an undefined price raises an error | 11 |
| §5 | labels and assumptions of the 15 % and the 1.93; the power at 15 % was never measured; "Bars in window" | 13, 14, answer 11 |

### 8.1 After the seal

> *Blocks silent revisions: anything decided after seeing results is labeled, explained, and stays secondary.
> The pre-specified version remains the primary result.*

| Change (post-inspection) | Reason | Effect on result |
|---|---|---|
| §0 Related notebook(s): date and run commit of the preflight (`41ff17b`) | fill commit, RB13 paragraph | none: line foreseen before the seal |
| §5 count table, row V1 `range_90`: copied from the preflight output | fill commit, RB13 paragraph | none: line foreseen before the seal |
| §5 count table, row V2 `range_180`: copied from the preflight output | fill commit, RB13 paragraph | none: line foreseen before the seal |
| §5 Run status: copied from the preflight output | fill commit, RB13 paragraph | none: line foreseen before the seal |
| §5 Preflight stamps: copied from the preflight output | fill commit, RB13 paragraph | none: line foreseen before the seal |
| §5 Pre-run commit (`6ca9107`, seal 1) and run commit (`41ff17b`) of the preflight | fill commit, RB13 paragraph | none: line foreseen before the seal |
| §0 Status: "gates passed; run 2026-12-22 (attempt 1)" with the verdict and the phase label as printed | after the single run (RB23) | none: line foreseen before the seal |
| §0 Related notebook(s): pre-run commit (`d2c0fa6`) and run commit (`050d00c`) of `notebooks/38_range_4h.ipynb` | after the single run (RB23) | none: line foreseen before the seal |

### 8.2 Decisions, reviews and rehearsal before the run (0 trials beyond section 5b)

No rule, variant, parameter, threshold, window, seed, cost or counter of sections 0–5 changed.

| What | When and why | Effect on result |
|---|---|---|
| `experiments/phase-7-m3-decisions-2.md` (RB24–RB33) | After review R4 and before the pre-run commit; closes gaps of procedure | None |
| Review R4 (`experiments/review-run-card-38-f7.md`: 0 high, 4 medium, 10 low) | On the first draft of the notebook and the launcher. All 14 attended | None: checks, display and launcher |
| Review R4b (`experiments/review-run-card-38-2-f7.md`: 0 high, 0 medium, 5 low) | On the changes only. The 5 low findings were not applied | None |
| Regular expression of the "variance term" error accepts a number ≤ 0, not "nan" | `src/` reaches that line only with such a number; RB26 already names zero. Accepted by the owner before the run | None: not used |

Known before the run and not needed: RB24 reads "a finished card is never run again" (RB17) with one exception, an error
shown by a failing test (protocol 5.1); two messages of `src/metrics.py` (lines 154 and 330) are not in the list of data
errors; the message "fold k" does not say which walk-forward failed.

### 8.3 The run

Single run, attempt 1, finished. No interruption, no error, no repeated run: RB17, RB18, RB24 and RB25 were not used.

### 8.4 Note on the hit rate (2026-12-22, after the run; 0 trials)

Key takeaway 2 of section 9 puts the hit rate of the rule (25.4 %) next to that of random entries (49.3 %). Both numbers
are correct, but the gap does not measure skill: the random entries do not use the exits of this rule, which cuts a loss
near the support and waits for a gain far away. On invented random walks, where no timing rule has an edge, this same rule
wins 24.5 % (L = 90) and 25.0 % (L = 180) of its round trips when the mean return is 0, and 28.3 % and 29.7 % when buy and
hold has a Sharpe of 1.007 (medians of 150 markets each); its average gain is about 3 times its average loss. The 25.4 % is
inside the 5th to 95th percentile range of the four cases. Script and output: `experiments/phase-7-m6-hit-rate/`.

So the hit rate alone shows neither a failure nor an edge. **The verdict, the label and every number of this card stay the
same:** they rest on the Sharpe, the DSR and the percentile against random entries, not on the hit rate.

## 9. Conclusion

> *Blocks recency and narrative bias: the verdict is judged against section 5 only, not against how the results feel.*

- **Verdict:** refuted · **Firmness:** firm · **Mixed:** no · **Phase label:** "nothing" (DSR ≤ 0.002, N = 67).
- **Reading against section 5:** the sample is sufficient (2,160 days, 67 round trips), so this is a graded result. None of
  the three criteria is met: Sharpe −0.213 (needs > 0.676), DSR ≤ 0.002 (needs ≥ 0.95), percentile 0.7 against the maximum
  of 2 random (needs ≥ 95). "Firm" comes from the Sharpe: it fails by 2.16 SE and under every sensitivity.
- **"nothing says little" weighs less here than the card feared.** The card warned that a good rule could end in "nothing"
  because it spends little time in the market. That is not what happened: the rule lost money, ended below the median of
  random entries with the same exposure (percentile 8.5), and "mixed" played no part. The 95 % interval of the Sharpe leaves
  out the threshold of 0.676.
- **What it does not show:** that the opposite rule works. Percentile 8.5 is not evidence of an inverse edge, and testing the
  inverse because of this result would be a new variant chosen after seeing it.
- **Multiple testing:** 2 trials; DSR with N = 67 for the verdict and the label.
- **Key takeaways:**
  1. 1,000 USDT became 628.82 in almost six years, against 12,594.54 for buy and hold and 1,355.19 for the median of random
     entries with the same exposure.
  2. It won 25.4 % of its 67 round trips; random entries with the same exposure won 49.3 % (median).
  3. Costs do not explain the loss: they add up to 113.30 USDT and the account lost 371.18 USDT.
  4. Its maximum drawdown (43.95 %) is far below that of buy and hold (76.63 %), but close to that of random entries with the
     same exposure (45.54 %, median): being out of the market explains it, not the rule.
  5. No variant or training window rescues it: out of sample without selection, −0.028 (`range_90`) and −0.359 (`range_180`);
     the in-sample Sharpe chosen by the main walk-forward was between −0.106 and 0.006.
- **What would change my mind:** nothing in this season. A different idea about supports, with its own reason and published
  evidence, in a new sealed list and paying its trials.
- **Next step:** none for this card. No other L, filter, window or exit; L = 60 and 42 are not run (amendment 1). The sealed
  list of Phase 7 is finished (TC15). The holdout stays closed to this rule (protocol section 10, rule 8).
- **Not evidence of edge; no outcome authorizes real money.**

## Report checklist (protocol v1.3, section 11)

Each item of protocol section 11 with yes, no or not applicable, and where the evidence is. An unticked item ("no") means
the experiment does not meet that point of the checklist; it is not hidden here.

**Before running**

| Item | Met | Evidence |
|---|---|---|
| The previous notebook's key numbers reproduce | yes | 7a: the preflight round trips (74 and 42) reproduce on the run bars (RB28 b), and again from the rules of the variants (RB28 c) |
| `assert_no_holdout` on every loaded DataFrame, before any computation | yes | 7a: `assert_no_holdout(require_dev=True)` passed on every file and on the 4h bars |
| Windows stated: start, end, number of days and warm-up (UTC) | yes | section 3b; 7a (2,160 days; warm-up 91 / 181 bars) |
| Hypotheses (with benchmark), parameters and seeds written before running | yes | sections 1, 4, 5 and 5c, seal 1 `6ca9107` |
| Card sealed; later changes outside Status, Related notebook(s) and sections 6–9 logged in section 8 | yes | section 8.1 (preflight lines, Status, Related notebook(s)); check (e) of the notebook: sections 0–5 equal the fill commit `37f6c57` |
| Notebook committed without outputs before running; pre-run and run commits cited; between them only outputs, execution counts and metadata change | yes | 7a and section 0: pre-run `d2c0fa6` (no outputs, execution counts null), run `050d00c`; between them only `outputs` and `execution_count` change |
| Every non-candle input enters as extra columns of `bars`, passes `assert_no_holdout`, window declared | not applicable | section 3b: non-candle inputs: none |
| Expected round trips written in section 5 from the signal alone; below 30 → owner's go-ahead | yes | section 5 count table: 74 and 42 (≥ 30) |
| Counter chosen by the return stream being graded | yes | section 5b: directional BTC |
| Runs start with 1,000 USDT | yes | 7d; report settings `initial (USDT): 1000.0` |

**Costs and metrics**

| Item | Met | Evidence |
|---|---|---|
| Costs at the base case and at × 2 | yes | 7d (× 1 and × 2); × 3 informative in 7e |
| Perpetuals: 1x, `from_position`; funding on mark price | not applicable | spot only (section 3) |
| Full metrics table (section 3.2) for every strategy and benchmark | no | 7d has the full row for the strategy, buy & hold, SMA(20) and random with the same exposure; the max of N random benchmark has no row, only its percentiles and the Sharpe at the threshold (7e) |
| Sharpe ± SE + 95% CI (analytic and block bootstrap), annualized; PSR with SR* = 0 | yes | 7d, Sharpe uncertainty table |

**Validation and trials**

| Item | Met | Evidence |
|---|---|---|
| Expanding walk-forward (+ rolling 2 years), with the optimism | yes | 7e: both fold tables; optimism 0.156758 / 0.207655 |
| Minimum sample: ≥ 2 years and ≥ 30 round trips out of sample | yes | 7b: 2,160 days, 67 round trips |
| Trials: N of this experiment, counter before and after | yes | section 5b (≥ 65 → ≥ 67); section 6; `experiments/trial-counter.md` |
| DSR with both V, raw kurtosis, effective N; verdict on the minimum DSR with N = counter after ("≤") | yes | 7b and 7e: V (a) and V (b), raw kurtosis 26.58, effective N 1.5327206784627945, DSR ≤ 0.002 with N = 67 |
| USDT decomposition (search vs. rest ± SE) with both V | yes | 7e |

**Benchmarks and verdict**

| Item | Met | Evidence |
|---|---|---|
| 4 benchmarks: buy & hold, fixed SMA(20), random with the same exposure, max of N random (+ percentile) | yes | 7d and 7e |
| Same days for everything, thresholds included | yes | 7d: same daily rows; the report compares benchmarks 1-2 on the same daily dates (I6, C7) |
| Verdict + firmness + "mixed" | yes | 7b: refuted, firm, mixed: no |

**Presentation**

| Item | Met | Evidence |
|---|---|---|
| Every USDT amount on 1,000 and labelled MEASURED / ASSUMED / DERIVED | yes | 7d and the opening paragraph of section 7 |
| Path plots: equity curve and drawdown | no | the notebook has no plot (its outputs contain no image) |
| Outputs stamped with the start and end time in UTC: the first code cell and the last cell print `now_utc()` | yes | 7a: the first code cell prints the start; the last code cell prints the start and the end. The last cell of the notebook is a markdown cell (it points to this card for the Key takeaways) |
| Findings table, each finding with its window | yes | section 7, Findings (window stated in the opening paragraph) |
| ≤ 5 Key takeaways, each with a number | yes | section 9: 5 takeaways |
| Limitations section | yes | 7g |
| [v1.2] Bars other than 1d: every metric on daily returns valued at 00:00 UTC | yes | section 4; the report notes (I3, C1) |
| [v1.2] Pooled coins: N5 uses effective round trips | not applicable | one coin |
| [v1.3] The card states the protocol version it follows | yes | first line and section 0 (v1.3) |
| [v1.3] Resizes are not counted as round trips and are reported apart | not applicable | position 0 or 1 (f = 1): there are no resizes |
| [v1.3] Synthetic-only study: no real series, seed declared, 0 trials, no label | not applicable | the card runs on market data |
