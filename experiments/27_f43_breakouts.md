Follows docs/evaluation-protocol.md v1.1 — complete its checklist.
# Experiment 27: F4.3 · Donchian breakouts, long/flat spot

<!--
Phase 5 card (plan D3, D4). Plan: `experiments/phase-5-plan.md` (`c2110b0`; Git blob sha256 `1998308758d0df911cb4df93bdfad6b4748d1ad7f8268bfc955e91c7b2fb8084`). Decisions: `experiments/cards-decisions-f5.md` (P1–P20).
Plan D4: (1) sections 0–4 are committed first and frozen: changing them afterwards = +1 trial and a deviation in
section 8; (2) preflight (counts only); (3) section 5 is written with the counts; the card is sealed after reviewer R4.
The pre-registration commit of protocol 8.1.c is the seal commit; after it only the header's Status and Related
notebook(s) and sections 6-9 may change.
-->

## 0. Header

- **Experiment ID:** 27
- **Title:** F4.3 · Donchian breakouts, long/flat spot
- **Date created:** 2026-12-11
- **Status:** draft (sections 1–4 committed; section 5 after the preflight)
- **Related notebook(s):** `notebooks/25_30_phase5_preflight.ipynb` (preflight, counts only); run notebook: M4
- **Branch / PR:** `feat/phase-5-cards`
- **Governed by:** protocol v1.1; `experiments/phase-5-plan.md` (`c2110b0`; Git blob sha256 `1998308758d0df911cb4df93bdfad6b4748d1ad7f8268bfc955e91c7b2fb8084`); `experiments/cards-decisions-f5.md`.

## 1. Hypothesis and economic rationale

- **Claim:** buying when the close breaks the highest high of the previous n_entry days and exiting when it breaks
  the lowest low of the previous n_exit days beats chance net of costs × 2 out of sample. Testable form: section 5.
- **Why the edge would exist:** anchoring to recent highs and clustered stop orders make breakouts continue. Who
  loses: whoever sells at the high and forced shorts (model catalog, F4.3).

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3 and 4 written before any code or results?** yes — date: 2026-12-11 (plan D4 step 1, before the
  preflight and before `src/phase5_signals.py`). Section 5 is written after the preflight counts (plan D4 step 3).
  Nothing in sections 1–4 was chosen after seeing any count or result of this model.

## 3. Data

- **Source / exchange / symbols / quote currency:** Binance spot BTC/USDT, daily candles (`data/16_...`).
- **Frequency and window (UTC):** 1d; section 3b.
- **Known data issues:** missing days are not filled; windows count rows.
- **In-sample:** walk-forward; the only choice made in sample is which of the 2 variants trades each fold.
- **Out-of-sample:** not touched in this experiment.
- **Validation inside in-sample:** walk-forward, annual calendar folds `[YYYY-01-01, YYYY+1-01-01)` from 2020-01-01 (6 folds), the
  last one `[2025-01-01, 2025-12-01)`; expanding training window from `train_start` (main), rolling 2 years
  (sensitivity, protocol 4.1.d). In each fold the variant with the highest in-sample net annual Sharpe (costs × 1)
  is chosen; exact tie → the first variant in the declared order; σ = 0 → not eligible (docs/backtester.md §3.4).

### 3b. Exact dates

- **Start (UTC):** 2020-01-01 00:00 · **End (UTC):** 2025-11-30 00:00 · **Number of days:** 2,160
- **`train_start`:** 2018-01-01
- **First bar passed to the rule:** 2017-08-17 00:00 UTC; the state is carried from it (section 4).
- **Warm-up:** max(n_entry, n_exit) bars (20 or 55).
- **Non-candle inputs:** none.
- **The account starts in cash, with no position, at the start.**
- **Not the holdout:** "Development window only; the holdout (from 2026-12-01) and the seen block (2025-12-01 →
  2026-11-30) are not touched." Data files: only `data/16_btc_statistical_tour/` (decision P2), which has no row on or
  after 2025-12-01.

## 4. Method

- **Rule:** long after an upside breakout, flat after a downside breakout.
- **Exact variant** (`src/phase5_signals.f43_signal`, decisions P13):
  - H_t = max(high_{t−n_entry … t−1}), L_t = min(low_{t−n_exit … t−1}) — **today's candle excluded**.
  - State at the close of t: close_t > H_t → 1; close_t < L_t → 0 (both strict); otherwise the previous state.
  - The state starts at 0 at bar index max(n_entry, n_exit) (0-based, from 2017-08-17) and the rule already applies
    on that bar; NaN before.
  - **Variants (declared order):** V1 `donchian_20_10` (n_entry 20, n_exit 10), V2 `donchian_55_20` (55, 20)
    (conventional lengths, ASSUMED).
  - Any other definition (today included in the channel, close vs high trigger, other lengths, another first bar) =
    another trial (+1).
- **Rules with memory / state:** initial state 0 at the first defined bar; carried bar by bar.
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
- **Twins (plan D13, protocol 6.a):** position agreement with the fixed SMA(20) (report) and with TSMOM(20)
  (computed in the run notebook) — **informative only**; ≥ 99% → "check".
- **Bias checks planned:** `assert_causal` (3 dates per fold); the channel excludes day t; Deflated Sharpe with N =
  the directional counter after this card (floor).
- **Counter (protocol 5.2.e (a)):** directional BTC.

## 5. Success and failure criteria

*Pending: written after the preflight counts (plan D4 step 3), with the thresholds already fixed in decisions P3 and
the card's own SR₀ (plan D14). Sections 5a, 5b and 5c likewise.*

## 6. Variants log

> *Blocks hidden multiple testing. Every variant counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Pre-registered version (sections 1–4) | 2026-12-11 | plan D4 step 1 | — |

- **Total variants tried (n):** —

## 7. Results

*Not run yet.*

## 8. Deviations (post-inspection)

> *Blocks silent revisions: anything decided after seeing results is labeled, explained, and stays secondary.*

| Change | Reason | Effect on result |
|---|---|---|
| The catalog's refutation "almost the same as F4.1/F4.2 (adds nothing)" is not a criterion; overlap is informative only | Plan D13 (protocol 6.a, G1), recorded in the plan before this card | None on the verdict |

## 9. Conclusion

*Not run yet.*
