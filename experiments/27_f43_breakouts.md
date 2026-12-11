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
- **Status:** not run — N5 by design (preflight, plan D5); sealed 2026-12-11 after reviewer R4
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

> *Blocks moving the goalposts: "good enough" is defined before the result is known.*

- **Expected round trips (protocol 4.3.b; plan D4, D5):** from the signal alone (notebook `notebooks/25_30_phase5_preflight.ipynb`, pre-run commit `86cfbed`, run commit `67ba077`, counts only (plan D4)):

| Variant | Out-of-sample days | Round trips (estimated) | Position changes | D5 met |
|---|---|---|---|---|
| V1 `donchian_20_10` | 2,160 | 30 | 60 | yes |
| V2 `donchian_55_20` | 2,160 | 16 | 32 | no |

- **Plan D5 (decisions P7, per card):** at least one variant has fewer than 30 estimated round trips → the card is
  **"not run — N5 by design"**: 0 trials, no backtest, no report, no verdict. V1 reaches exactly 30, V2 does not; the card is graded as a search over both, so it does not run.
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
| Plan D5 ("any variant < 30 → not run") applied **per card** (decisions P7, fixed in `ae62a06` before the counts): V1 = 30 does not run alone (R4 finding 10) | Running only the variant that reached 30 would select with the counts | The card is "not run — N5 by design" although V1 alone met D5 |
| The catalog's refutation "almost the same as F4.1/F4.2 (adds nothing)" is not a criterion; overlap is informative only | Plan D13 (protocol 6.a, G1), recorded in the plan before this card | None on the verdict |

## 9. Conclusion

- **Verdict:** none (not run — N5 by design, plan D5). **Phase label:** not evaluable (plan D10, rule 1).
- **What would change my mind:** a larger sample of events (more years, or pooling coins under a protocol version
  that defines it: a candidate for the pivot question at the end of Phase 5).
- **Next step:** none in Phase 5.
