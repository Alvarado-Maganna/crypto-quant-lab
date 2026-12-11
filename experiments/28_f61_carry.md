Follows docs/evaluation-protocol.md v1.1 — complete its checklist.
# Experiment 28: F6.1 · Delta-neutral funding carry (long spot + short perpetual), on/off by trailing funding

<!--
Phase 5 card (plan D3, D4). Plan: `experiments/phase-5-plan.md` (`c2110b0`; Git blob sha256 `1998308758d0df911cb4df93bdfad6b4748d1ad7f8268bfc955e91c7b2fb8084`). Decisions: `experiments/cards-decisions-f5.md` (P1–P20).
Plan D4: (1) sections 0–4 are committed first and frozen: changing them afterwards = +1 trial and a deviation in
section 8; (2) preflight (counts only); (3) section 5 is written with the counts; the card is sealed after reviewer R4.
The pre-registration commit of protocol 8.1.c is the seal commit; after it only the header's Status and Related
notebook(s) and sections 6-9 may change.
-->

## 0. Header

- **Experiment ID:** 28
- **Title:** F6.1 · Delta-neutral funding carry (long spot + short perpetual), on/off by trailing funding
- **Date created:** 2026-12-11
- **Status:** not run — N5 by design (preflight, plan D5); sealed 2026-12-11 after reviewer R4
- **Related notebook(s):** `notebooks/25_30_phase5_preflight.ipynb` (preflight, counts only); run notebook: M6 (after code C)
- **Branch / PR:** `feat/phase-5-cards`
- **Governed by:** protocol v1.1; `experiments/phase-5-plan.md` (`c2110b0`; Git blob sha256 `1998308758d0df911cb4df93bdfad6b4748d1ad7f8268bfc955e91c7b2fb8084`); `experiments/cards-decisions-f5.md`.

## 1. Hypothesis and economic rationale

- **Claim:** holding 500 USDT of BTC spot long and 500 USDT of the BTCUSDT perpetual short (delta-neutral) while the
  trailing 7-day funding is above θ earns funding net of both legs' costs × 2, with no single event erasing the
  accumulated gain, out of sample. Testable form: section 5.
- **Why the edge would exist:** a risk premium: leveraged longs pay funding for convenience and capital. It fades
  with less appetite for leverage or more competing capital (model catalog, F6.1).

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3 and 4 written before any code or results?** yes — date: 2026-12-11 (plan D4 step 1, before the
  preflight and before `src/phase5_signals.py`). Section 5 is written after the preflight counts (plan D4 step 3).
  Nothing in sections 1–4 was chosen after seeing any count or result of this model.

## 3. Data

- **Source / exchange / symbols / quote currency:** Binance spot BTC/USDT 1d and Binance USDⓈ-M BTCUSDT perpetual
  (funding prints; mark price from 2019-12-23, measured). Data files under `data/16_...` only (P2).
- **Frequency and window (UTC):** 1d decisions; section 3b.
- **Known data issues:** as card 25 for funding; mark price missing before 2019-12-23 (outside every window of this
  card: training starts 2020-01-01).
- **In-sample:** walk-forward; the only choice made in sample is which of the 2 variants trades each fold.
- **Out-of-sample:** not touched in this experiment.
- **Validation inside in-sample:** walk-forward, annual calendar folds `[YYYY-01-01, YYYY+1-01-01)` from 2021-01-01 (5 folds), the
  last one `[2025-01-01, 2025-12-01)`; expanding training window from `train_start` (main), rolling 2 years
  (sensitivity, protocol 4.1.d). In each fold the variant with the highest in-sample net annual Sharpe (costs × 1)
  is chosen; exact tie → the first variant in the declared order; σ = 0 → not eligible (docs/backtester.md §3.4).

### 3b. Exact dates

- **Start (UTC):** 2021-01-01 00:00 · **End (UTC):** 2025-11-30 00:00 · **Number of days:** 1,794
- **`train_start`:** 2020-01-01
- **First bar passed to the rule:** 2017-08-17 00:00 UTC.
- **Warm-up:** 7 defined `funding_day` values (first defined signal at the close of 2019-09-17).
- **Non-candle inputs (protocol 1.2.c):** `funding_day` exactly as card 25 (same convention: the funding of day t is
  known at the close of t). For the P&L (code C): the 8-hour prints themselves via `costs.funding_events`, valued at
  the mark price (ASSUMED: execution on last).
- **The account starts in cash, with no position, at the start.**
- **Not the holdout:** "Development window only; the holdout (from 2026-12-01) and the seen block (2025-12-01 →
  2026-11-30) are not touched." Data files: only `data/16_btc_statistical_tour/` (decision P2), which has no row on or
  after 2025-12-01.

## 4. Method

- **Rule:** carry on (both legs open) while the trailing funding is above θ; off (both legs closed) otherwise.
- **Exact variant** (`src/phase5_signals.f61_signal`, decisions P14):
  - m_t = mean(funding_day_{t−6…t}), defined only if all 7 values are defined.
  - signal_t = 1 if m_t > θ else 0; NaN before the first defined m_t; a NaN m_t afterwards → 0 (off).
  - **Variants (declared order):** V1 `carry_theta0` (θ = 0), V2 `carry_theta3bp` (θ = 0.0003 per day = the base
    rate 0.01% × 3 prints).
  - Any other definition (another window, θ, weights, tolerance) = another trial (+1).
- **Legs and weights (plan D7-C):** when on, 0.5 / 0.5 of equity: spot long notional = perp short notional = equity / 2
  at the open of t+1, perp at 1x (margin = its notional). Both legs open together and close together.
- **Rebalancing / delta tolerance:** at each decision close, if |spot notional − perp notional| / equity > 5%, both
  legs go back to 0.5 / 0.5 at the next open, paying the trades. A rebalance is not a round trip.
- **Round trip (protocol 4.3.b, two-leg):** opening and closing **both** legs.
- **Timing:** signal at the close of t; trades at the open of t+1 (protocol 2.1.e).
- **Funding P&L:** the short receives rate × notional when funding > 0 and pays when < 0, on the prints that fall
  inside the holding segment (`costs.assign_funding_to_segments`: (start, end]); notional at the mark price
  (ASSUMED); hand-computed test in code C (plan D7-C).
- **Costs:** spot as cards 25–27; perp taker per `costs.per_side_parts(notional, PERP, TAKER)`; costs × 2 doubles the
  trading costs of both legs **without doubling funding** (protocol 2.3.a).
- **Sizing:** 1,000 USDT, two legs of 500 at 1x; no leverage beyond the margin of the short leg.
- **Risk controls:** kill switch at **10%** below the running peak (owner's ASSUMPTION, decisions P15; plan D9 asks the
  carry for its own threshold), sensitivity only. Liquidation of the short at 1x: reported (catalog bias).
- **Benchmarks:** carry always on (from the start, both legs), and random on/off with the same spells (protocol 6,
  benchmarks 3–4 applied to the on/off state); buy & hold reported for information. "Mixed" against carry always on.
- **Bias checks planned:** funding net of **both** legs; mark vs last alignment; `assert_causal`; Deflated Sharpe with
  N = the carry counter after this card (floor).
- **Counter (protocol 5.2.e (b)):** "BTCUSDT delta-neutral carry, development" (≥ 1 before this card).
- **Preflight now (plan D4):** round trips counted from the signal alone; code C is written only if this card passes
  D5 (plan M5).

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known.*

- **Expected round trips (protocol 4.3.b; plan D4, D5):** from the signal alone (notebook `notebooks/25_30_phase5_preflight.ipynb`, pre-run commit `86cfbed`, run commit `67ba077`, counts only (plan D4)):

| Variant | Out-of-sample days | Round trips (estimated) | Position changes | D5 met |
|---|---|---|---|---|
| V1 `carry_theta0` | 1,794 | 20 | 40 | no |
| V2 `carry_theta3bp` | 1,794 | 18 | 36 | no |

- **Plan D5 (decisions P7, per card):** at least one variant has fewer than 30 estimated round trips → the card is
  **"not run — N5 by design"**: 0 trials, no backtest, no report, no verdict. Funding days with fewer than 3 prints: 1 (2019-09-10). Code C (two legs + funding) is postponed (plan M5): to Phase 6 or the pivot.
- No redesign (plan D5 allows one, by the owner's decision after the counts): decided on 2026-12-11, the owner delegating the call to the assistant, because keeping only the variants that reached 30 would choose with the counts (decisions P7), and forcing more round trips would change the hypothesis. **Owner confirmation (2026-12-11, chat 4, after R4 finding 5):** the owner asked for the assistant's opinion and, under the owner's standing rule for these chats ("if I ask what you think, you give your opinion and fix it as is"), adopted it: no redesign.
- Preflight stamps (protocol 8.1.d, from the notebook's own output): started 2026-12-11 21:39:42 UTC, ended 2026-12-11 21:39:43 UTC.
- **Phase label (plan D10, rule 1: run status "not run — N5 by design"):** **not evaluable** (carry counter unchanged, ≥ 1).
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
| "M4", "M5", "M6", "M7" in this card are modules of the Phase 5 syllabus v2 (`05-temario-fase-5.md`, owner's notes), not labels of the plan (R4 finding 12); the plan's execution order is D3 | Clarity | None |
| BTC only (plan D1); the catalog row pools BTC and ETH | Phase decision D1, recorded in the plan before this card | Fewer events than the catalog assumed; decided by the preflight (plan D5) |

## 9. Conclusion

- **Verdict:** none (not run — N5 by design, plan D5). **Phase label:** not evaluable (plan D10, rule 1; carry counter unchanged, ≥ 1).
- **What would change my mind:** a larger sample of events (more years, or pooling coins under a protocol version
  that defines it: a candidate for the pivot question at the end of Phase 5).
- **Next step:** none in Phase 5.
- **Open for a future version (R4 finding 21):** define "equity" in the 5% delta rule (spot value + perp margin +
  unrealized P&L + funding received); reconcile "liquidation of the short at 1x: reported" with protocol 2.2.b (written
  for longs); align "random on/off with the same spells" with plan D7-C's "random on/off blocks".
