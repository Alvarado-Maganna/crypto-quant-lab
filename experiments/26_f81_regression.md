Follows docs/evaluation-protocol.md v1.1 — complete its checklist.
# Experiment 26: F8.1 · Ridge regression on four candle features, monthly label, weekly decisions

<!--
Phase 5 card (plan D3, D4). Plan: `experiments/phase-5-plan.md` (`c2110b0`; Git blob sha256 `1998308758d0df911cb4df93bdfad6b4748d1ad7f8268bfc955e91c7b2fb8084`). Decisions: `experiments/cards-decisions-f5.md` (P1–P20).
Plan D4: (1) sections 0–4 are committed first and frozen: changing them afterwards = +1 trial and a deviation in
section 8; (2) preflight (counts only); (3) section 5 is written with the counts; the card is sealed after reviewer R4.
The pre-registration commit of protocol 8.1.c is the seal commit; after it only the header's Status and Related
notebook(s) and sections 6-9 may change.
-->

## 0. Header

- **Experiment ID:** 26
- **Title:** F8.1 · Ridge regression on four candle features, monthly label, weekly decisions
- **Date created:** 2026-12-11
- **Status:** draft (sections 1–4 committed; section 5 after the preflight)
- **Related notebook(s):** `notebooks/25_30_phase5_preflight.ipynb` (preflight, counts only); run notebook: M4
- **Branch / PR:** `feat/phase-5-cards`
- **Governed by:** protocol v1.1; `experiments/phase-5-plan.md` (`c2110b0`; Git blob sha256 `1998308758d0df911cb4df93bdfad6b4748d1ad7f8268bfc955e91c7b2fb8084`); `experiments/cards-decisions-f5.md`.

## 1. Hypothesis and economic rationale

> *Blocks HARKing: the claim is fixed before the data speaks.*

- **Claim:** a linear combination (ridge regression) of four candle features predicts the sign of the next 30-day
  BTC return well enough that being long when the forecast is positive beats chance net of costs × 2 out of sample,
  **and** beats every single feature and the equal-weight combination (catalog refutation). Testable form: section 5.
- **Why the edge would exist:** those of its features (trend regime, volatility regime, drawdown, nearness to recent
  highs), combined in a straight line; who loses is whoever loses to each feature's effect (model catalog, F8.1).

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3 and 4 written before any code or results?** yes — date: 2026-12-11 (plan D4 step 1, before the
  preflight and before `src/phase5_signals.py`). Section 5 is written after the preflight counts (plan D4 step 3).
  Nothing in sections 1–4 was chosen after seeing any count or result of this model.

## 3. Data

- **Source / exchange / symbols / quote currency:** Binance spot BTC/USDT, daily candles (`data/16_...`). USDT not
  treated as USD.
- **Frequency and window (UTC):** 1d candles, **weekly decisions**; section 3b.
- **Known data issues:** missing days are not filled; features are computed on the rows that exist.
- **In-sample:** walk-forward with a refit in every fold (`Variant(make_rule=...)`); the ridge coefficients and the
  scaler are fitted only on the purged training bars (`search.purged_train_bars`).
- **Out-of-sample:** not touched in this experiment.
- **Validation inside in-sample:** walk-forward, annual calendar folds `[YYYY-01-01, YYYY+1-01-01)` from 2020-01-01 (6 folds), the
  last one `[2025-01-01, 2025-12-01)`; expanding training window from `train_start` (main), rolling 2 years
  (sensitivity, protocol 4.1.d). In each fold the variant with the highest in-sample net annual Sharpe (costs × 1)
  is chosen; exact tie → the first variant in the declared order; σ = 0 → not eligible (docs/backtester.md §3.4).
- **Purge:** `purge_days = label_horizon_days = 31` (label spans the opens t+1 → t+31; protocol 4.2.b, plan D7).
  Embargo: not applicable in walk-forward (docs/backtester.md §3.4).

### 3b. Exact dates

- **Start (UTC):** 2020-01-01 00:00 · **End (UTC):** 2025-11-30 00:00 · **Number of days:** 2,160
- **`train_start`:** 2018-04-01
- **First bar passed to the rule:** 2017-08-17 00:00 UTC.
- **Warm-up:** the 200-day mean needs 200 closes (first defined around 2018-03-04 if no day is missing); every
  feature must be defined for a row to enter training or prediction.
- **Non-candle inputs:** none.
- **The account starts in cash, with no position, at the start.**
- **Not the holdout:** "Development window only; the holdout (from 2026-12-01) and the seen block (2025-12-01 →
  2026-11-30) are not touched." Data files: only `data/16_btc_statistical_tour/` (decision P2), which has no row on or
  after 2025-12-01.

## 4. Method

- **Rule:** every Sunday close, predict the next 30-day log return with a ridge regression fitted in the current
  fold; long from the Monday open if the prediction > 0, else flat; the position is carried until the next Sunday
  close.
- **Features at the close of t** (all from candles up to t; decisions P11):
  - x1 `dist_ma200` = close_t / mean(close_{t−199…t}) − 1;
  - x2 `sigma30` = standard deviation (ddof 1) of the 30 daily log returns ln(close_s / close_{s−1}), s = t−29…t;
  - x3 `drawdown` = close_t / max(close_{first bar…t}) − 1;
  - x4 `dist_high20` = close_t / max(high_{t−19…t}) − 1.
- **Label of row t:** y_t = ln(open_{t+31} / open_{t+1}) (30 days held from the open after the decision). A training
  row enters only if every feature and its label are defined **inside the training bars** given to `make_rule`.
- **Fit (`make_rule(train_bars)`):** standardize x1–x4 with `search.fit_standardizer` on the training rows; ridge
  with unpenalized intercept: b = (ZᵀZ/n + λI)⁻¹ Zᵀ(y − ȳ)/n, intercept ȳ; prediction ŷ_t = ȳ + z_t·b with z_t from
  `search.apply_standardizer`. Numpy closed form (no new dependency).
- **Signal:** at a Sunday close, 1 if ŷ_t > 0 else 0; on other days the value of the most recent Sunday close; NaN
  before the first Sunday with every feature defined.
- **Variants (declared order):** V1–V5 `ridge_l0.001`, `ridge_l0.01`, `ridge_l0.1`, `ridge_l1`, `ridge_l10`
  (λ ∈ {0.001, 0.01, 0.1, 1, 10}).
- **Benchmarks of the refutation (plan D6, +1 trial each; decisions P12):** refitted per fold, weekly, same windows:
  B1–B4 OLS (λ = 0) of y on one standardized feature (x1, x2, x3, x4); B5 equal weights: s_t = mean_j sign(ρ_j)·z_j,t
  with ρ_j the training correlation of z_j with y, then OLS of y on s. Long if the prediction > 0. Each benchmark's
  out-of-sample series = its own fold rules stitched (as `search.variant_oos_results`), costs × 1 and × 2. They are
  **not** eligible for selection.
- **Code:** written in M4 (decisions P5), exactly as above; any other definition (another feature, lag, label,
  scaler, λ, decision day) = another trial (+1).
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
- **Bias checks planned:** the leak test of code A (prices × 10 from a fold start) applies to `make_rule`; the scaler
  is fitted inside `make_rule` (no whole-sample normalization, catalog bias); purge 31 ≥ label horizon; overlapping
  daily labels are only used to fit, never to grade; Deflated Sharpe with N = the directional counter after this card
  (floor), benchmarks included.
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
| BTC only (plan D1); the catalog row pools BTC and ETH | Phase decision D1, recorded in the plan before this card | Fewer events than the catalog assumed; decided by the preflight (plan D5) |
| Weekly decisions instead of the "monthly rebalances" of plan D4's proxy text; the monthly label is kept | Arithmetic before any data (decisions P9): 71 monthly decisions in 2020-01-01 → 2025-11-30 allow at most 35 round trips, and 30 would need a change in ≥ 85% of months: the card would be "not evaluable" by design | The proxy uses 308 weekly decisions × an ASSUMED rate 0.25 (P10); the run's real N5 decides |

## 9. Conclusion

*Not run yet.*
