Follows docs/evaluation-protocol.md v1.1 — complete its checklist.
# Experiment 25: F6.2 · Extreme negative funding as a contrarian spot signal

<!--
Phase 5 card (plan D3, D4). Plan: `experiments/phase-5-plan.md` (`c2110b0`; Git blob sha256 `1998308758d0df911cb4df93bdfad6b4748d1ad7f8268bfc955e91c7b2fb8084`). Decisions: `experiments/cards-decisions-f5.md` (P1–P20).
Plan D4: (1) sections 0–4 are committed first and frozen: changing them afterwards = +1 trial and a deviation in
section 8; (2) preflight (counts only); (3) section 5 is written with the counts; the card is sealed after reviewer R4.
The pre-registration commit of protocol 8.1.c is the seal commit; after it only the header's Status and Related
notebook(s) and sections 6-9 may change.
-->

## 0. Header

- **Experiment ID:** 25
- **Title:** F6.2 · Extreme negative funding as a contrarian spot signal
- **Date created:** 2026-12-11
- **Status:** not run — N5 by design (preflight, plan D5); sealed 2026-12-11 after reviewer R4
- **Related notebook(s):** `notebooks/25_30_phase5_preflight.ipynb` (preflight, counts only); run notebook: M4
- **Branch / PR:** `feat/phase-5-cards`
- **Governed by:** protocol v1.1; `experiments/phase-5-plan.md` (`c2110b0`; Git blob sha256 `1998308758d0df911cb4df93bdfad6b4748d1ad7f8268bfc955e91c7b2fb8084`); `experiments/cards-decisions-f5.md`.

## 1. Hypothesis and economic rationale

> *Blocks HARKing (Hypothesizing After the Results are Known): the claim is fixed before the data speaks.*

- **Claim:** after a day whose funding is extremely negative relative to its own past (crowded leveraged shorts),
  holding BTC spot for a fixed number of days earns more than chance, net of costs × 2, out of sample. Testable form:
  the decision table of section 5 (thresholds fixed in decisions P3).
- **Why the edge would exist:** crowded positions are fragile; very negative funding means shorts pay to stay short,
  and their forced covering (liquidations, squeezes) pushes the price up. Who loses: late leveraged shorts (model
  catalog, F6.2).

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3 and 4 written before any code or results?** yes — date: 2026-12-11 (plan D4 step 1, before the
  preflight and before `src/phase5_signals.py`). Section 5 is written after the preflight counts (plan D4 step 3).
  Nothing in sections 1–4 was chosen after seeing any count or result of this model.

## 3. Data

> *Blocks data snooping: the out-of-sample window is fixed now, so it cannot be moved to where results look good.*

- **Source / exchange / symbols / quote currency:** trades on Binance spot BTC/USDT, daily candles; the signal reads
  Binance USDⓈ-M BTCUSDT perpetual funding (8-hourly prints). USDT not treated as USD.
- **Frequency and window (UTC):** 1d; section 3b.
- **Known data issues:** missing candle days are not filled (`meta["gap_days"]`); funding prints carry millisecond
  offsets (2,862 of 6,821 development prints are not on an exact minute, measured), absorbed by rounding to the minute
  in `daily_funding_signal`; 2019-09-10 has 2 prints → NaN. Development prints: 2,273 / 2,274 / 2,274 at 00 / 08 /
  16 UTC, none at other hours (measured, read-only collection, timestamps only).
- **In-sample:** walk-forward (below); the only choice made in sample is which of the 2 variants trades each fold.
- **Out-of-sample (final test = the holdout, protocol section 10):** not touched in this experiment.
- **Validation inside in-sample:** walk-forward, annual calendar folds `[YYYY-01-01, YYYY+1-01-01)` from 2021-01-01 (5 folds), the
  last one `[2025-01-01, 2025-12-01)`; expanding training window from `train_start` (main), rolling 2 years
  (sensitivity, protocol 4.1.d). In each fold the variant with the highest in-sample net annual Sharpe (costs × 1)
  is chosen; exact tie → the first variant in the declared order; σ = 0 → not eligible (docs/backtester.md §3.4).

### 3b. Exact dates

> *Blocks window shopping: the exact days are fixed before the run.*

- **Start (UTC):** 2021-01-01 00:00 (first out-of-sample day)
- **End (UTC):** 2025-11-30 00:00
- **Number of days:** 1,794 (calendar days)
- **`train_start`:** 2020-04-01 (after the warm-up below)
- **First bar passed to the rule:** 2017-08-17 00:00 UTC (all spot candles of `data/16_...`).
- **Warm-up:** `funding_day` is defined from 2019-09-11; the percentile needs 180 past defined days, so the first
  defined signal is at the close of 2020-03-09 (DERIVED, assuming no missing print after 2019-09-10, consistent with
  6,821 = 2 + 3 × 2,273 prints).
- **Non-candle inputs (protocol 1.2.c):** `funding_day` = `features.daily_funding_signal(rates)["funding_day"]`, the
  sum of the 00:00, 08:00 and 16:00 UTC prints of day t (NaN with fewer than 3), joined with
  `features.join_non_candle(bars, series, "funding_day")` after `assert_no_holdout(series, require_dev=True)`.
  **Timestamp convention:** the funding of day t is known at the close of day t (its last print is 16:00); the 00:00
  print of t+1 belongs to t+1 (plan D8). Window of the series: 2019-09-10 → 2025-11-30.
- **The account starts in cash, with no position, at the start.**
- **Not the holdout:** "Development window only; the holdout (from 2026-12-01) and the seen block (2025-12-01 →
  2026-11-30) are not touched." Data files: only `data/16_btc_statistical_tour/` (decision P2), which has no row on or
  after 2025-12-01.

## 4. Method

> *Blocks tuning after the fact: every parameter is written down before the first run.*

- **Rule:** buy spot after an extreme-negative funding day and hold for H days; otherwise flat.
- **Exact variant** (`src/phase5_signals.f62_signal`, decisions P8):
  - p_t = `features.expanding_percentile(funding_day, min_periods=180)`: 100 × share of the past defined values
    (s < t) strictly below funding_day_t; NaN if funding_day_t is NaN or fewer than 180 past values.
  - trigger_t = (p_t ≤ 10); a NaN p_t is no trigger.
  - signal_t = 1 if a trigger happened at any close in [t − H + 1, t], else 0; NaN before the first defined p_t.
  - **Variants (declared order):** V1 `f62_h10` (H = 10), V2 `f62_h30` (H = 30). q = 10 and `min_periods` = 180 fixed
    (ASSUMED, conventional decile; half a year of history).
  - Any other definition (another q, H, `min_periods`, a rolling percentile, the 00:00 print of t+1 inside day t) =
    another trial (+1).
- **Rules with memory / state:** none (stateless given p); `expanding_percentile` reads only the past.
- **Timing:** signal computed at the close of bar t; executed at the open of bar t+1 (protocol 2.1.e).
- **Execution convention with file and line:** the engine of card 24 section 4 (decide at the close of t, trade and
  value open to open, costs only when the exposure changes, `close_at_end` sells at the end, capital 1,000 USDT,
  f = 1); `backtest.run` / `run_positions` via `report.build_search_report` (docs/backtester.md §3.4). Reviewer R4
  re-checks the file:line references of card 24 against HEAD.
- **Costs** (spot, as card 24): fees taker 0.10% per side, Binance VIP 0, no BNB discount (ASSUMED,
  `costs.FEE_SOURCE`); spread + impact `costs.spread_impact_bps` (source in `costs.cost_components()`); additional
  slippage 0 (ASSUMED); funding not applicable (spot). **Costs × 2** = every part doubled (protocol 2.3.a,
  `cost_scale=2`); the selection stays at × 1 (docs/backtester.md §3.4).
- **Sizing:** all in (f = 1), long/flat.
- **Risk controls:** kill switch at 30% below the running peak, **sensitivity only** (plan D9, `docs/kill-switch.md`):
  no verdict, DSR or label.
- **Benchmarks:** buy & hold, fixed SMA(20), random with the same exposure, max of N random (protocol 6; all in
  `build_search_report`); "mixed" against buy & hold (8.4.b).
- **Bias checks planned:** `backtest.assert_causal` on every rule (inside `build_search_report`, 3 dates per fold);
  percentile past-only (no whole-sample percentile, catalog bias); `join_non_candle` holdout check; the rule reads the
  funding only from the `funding_day` column of `bars` (R4 checks the closure limit by reading the rule); Deflated
  Sharpe with N = the directional counter after this card (floor).
- **Counter (protocol 5.2.e (a)):** directional BTC (spot 1d development): the P&L comes from the BTC price, whatever
  the signal reads.

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known.*

- **Expected round trips (protocol 4.3.b; plan D4, D5):** from the signal alone (notebook `notebooks/25_30_phase5_preflight.ipynb`, pre-run commit `86cfbed`, run commit `67ba077`, counts only (plan D4)):

| Variant | Out-of-sample days | Round trips (estimated) | Position changes | D5 met |
|---|---|---|---|---|
| V1 `f62_h10` | 1,794 | 28 | 56 | no |
| V2 `f62_h30` | 1,794 | 13 | 26 | no |

- **Plan D5 (decisions P7, per card):** at least one variant has fewer than 30 estimated round trips → the card is
  **"not run — N5 by design"**: 0 trials, no backtest, no report, no verdict. Funding days with fewer than 3 prints, 2019-09-10 → 2025-11-30: 1 (2019-09-10, as expected).
- No redesign (plan D5 allows one, by the owner's decision after the counts): decided on 2026-12-11, the owner delegating the call to the assistant, because keeping only the variants that reached 30 would choose with the counts (decisions P7), and forcing more round trips would change the hypothesis. **Owner confirmation (2026-12-11, chat 4, after R4 finding 5):** the owner asked for the assistant's opinion and, under the owner's standing rule for these chats ("if I ask what you think, you give your opinion and fix it as is"), adopted it: no redesign.
- Preflight stamps (protocol 8.1.d, from the notebook's own output): started 2026-12-11 21:39:42 UTC, ended 2026-12-11 21:39:43 UTC.
- **Phase label (plan D10, rule 1: run status "not run — N5 by design"):** **not evaluable**.
  "Not evaluable" is not "nothing": the sample would be too small to tell.

### 5b. Trials

- **Written on:** 2026-12-11. **Trials added:** 0 (not run). The counter row is visible in
  `experiments/trial-counter.md` with this card's commit.

## 6. Variants log

> *Blocks hidden multiple testing. Every variant counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Pre-registered version (sections 1–4) | 2026-12-11 | plan D4 step 1 | not run — N5 by design (preflight) |

- **Total variants tried (n):** 0 (none run; the preflight reads positions only)

## 7. Results

*Not run (plan D5). Preflight counts in section 5.*

## 8. Deviations (post-inspection)

> *Blocks silent revisions: anything decided after seeing results is labeled, explained, and stays secondary.*

| Change | Reason | Effect on result |
|---|---|---|
| First out-of-sample fold starts 2021-01-01, not 2020-01-01 as protocol 4.1.b says (R4 finding 8) | Forced by data availability: funding from 2019-09-10 plus warm-up and a training year; the window was fixed in sections 3–3b before any count | None (the card does not run) |
| BTC only (plan D1); the catalog row pools BTC and ETH | Phase decision D1, recorded in the plan before this card | Fewer events than the catalog assumed; decided by the preflight (plan D5) |

## 9. Conclusion

- **Verdict:** none (not run — N5 by design, plan D5). **Phase label:** not evaluable (plan D10, rule 1).
- **What would change my mind:** a larger sample of events (more years, or pooling coins under a protocol version
  that defines it: a candidate for the pivot question at the end of Phase 5).
- **Next step:** none in Phase 5.
