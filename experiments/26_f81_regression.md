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
- **Status:** pre-registered (sections 0–5); sealed after reviewer R4; run in M4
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

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample.*

Decision table (protocol 8.2, 5.3.g, 6), written before running; computed with `verdict.verdict` from
`verdict.criteria_from_report(rep, sharpe_threshold=0.676, dsr_threshold=0.95, percentile_threshold=95,
percentile_source="max of N, main")` plus criterion (iv). Evaluated in this order:

| Outcome | Criterion |
|---|---|
| **Inconclusive** | the minimum sample fails in the run (protocol 4.3.b, `rep.n5`): < 730 calendar days of test or < 30 round trips of the stitched strategy (the forced exit counts). Evaluated first. "Inconclusive" is not "refuted" and not "does not work". |
| **Confirmed** | all four at once, costs × 1, on the stitched out-of-sample strategy: **(i)** net annual Sharpe > **0.676**; **(ii)** minimum DSR over V (a) and V (b) ≥ **0.95**, N = the directional counter after this card = **31** (floor: written "DSR ≤ x"); **(iii)** percentile ≥ **95** against the max of N random with N = 5 (the variants; main seed 26); **(iv)** net annual Sharpe > the highest net annual Sharpe of the 5 benchmarks of section 4 (B1–B4 single features, B5 equal weights). |
| **Refuted** | any other case with the minimum sample met. |

- **Criterion (iv) as a `verdict.Criterion`:** name "beats every benchmark (catalog refutation)"; `passed` = sr >
  max_b; `margin_se` = |sr − max_b| / se (se = the strategy's annual SE in the report); sensitivities
  {"costs x2": sr at costs × 2 > max_b at costs × 2}; `upper_bound_only` False.
- **Firmness (protocol 8.3.c):** from `verdict()`: "confirmed, firm" needs every margin ≥ 1 SE and every sensitivity
  True — with the floor counter criterion (ii) is `upper_bound_only`, so **a "confirmed" here can only be "at
  threshold"**; "refuted, firm" needs a failing criterion with margin ≥ 1 SE that fails under every sensitivity.
  Sensitivities: everything `criteria_from_report` builds (log returns, costs × 2, seeds 126–426, bootstrap version
  of (i), V (a), V (b)) and (iv) at costs × 2. An undefined sensitivity never helps firmness.
- **Mixed (8.4.b):** `rep.base["mixed"]["mixed"]`, against buy & hold; shown next to any outcome.
- **Informative only (they do not change the verdict):** the SR₀ reference ≈ **0.858** (N = 31, annual SE 0.411 =
  1/√(2,160/365), DERIVED; plan D14; the report's own SE governs (ii)); the effective N; the rolling 2-year
  walk-forward; the walk-forward optimism; the kill switch (30%); the Sharpe without the best year; net return per
  calendar year; each variant's out-of-sample Sharpe without selection.
- **Phase label (plan D10):** `phase_label(**phase_label_inputs(rep, bars, n_final=N_final))` with N_final = the
  directional counter at the end of Phase 5 before any layer (31 if nothing else is added).
- **Expected round trips (protocol 4.3.b; plan D4 proxy, decisions P9–P10):** 308 weekly decisions in
  [2020-01-01, 2025-11-30) × switching rate 0.25 (**ASSUMED**) / 2 = **38** (≥ 30) (notebook `notebooks/25_30_phase5_preflight.ipynb`, pre-run commit `86cfbed`, run commit `67ba077`, counts only (plan D4)). An upper-bound proxy, not
  a count of this model's positions (no fitted preflight, plan D4); the run's real count decides N5.
- **Every outcome is labelled "not evidence of edge".**

### 5a. Pre-fixed outcomes and tolerance

- **Pre-fixed outcomes (closed list):** inconclusive (N5); confirmed (at threshold); refuted (firm or at threshold);
  each with the "mixed" flag and its phase label (pass / indications / nothing / not evaluable). Nothing is decided
  after seeing the results.
- **Tolerance:** not applicable (no known answer).
- **Source of 0.676:** 1.645 × 0.411, with 0.411 = 1/√(2,160/365) (decisions P3; as card 24's 0.677 for 2,154 days).
- **Bootstrap and log-return sensitivities:** as `criteria_from_report` builds them (B7 of
  `experiments/code-b-decisions-f5.md`); a NaN bootstrap CI → None → never firm.

## 5b. Trials

> *Blocks selection bias: count the tries BEFORE running.*

- **Written on:** 2026-12-11 *(before running)*
- **Unit:** trial = one variant evaluated once; trades = round trips (the forced exit counts) and position changes.
- **N (this experiment):** **10** = 5 variants (ridge λ ∈ {0.001, 0.01, 0.1, 1, 10}) + 5 benchmarks of the
  refutation (plan D6).
- **Selection criterion:** in each fold, the highest in-sample net annual Sharpe among the 5 variants (benchmarks not
  eligible).
- **Cumulative counter before:** ≥ 21 (directional BTC spot 1d development; card 25 not run, 0).
- **Cumulative counter after:** **≥ 31** (the N of the DSR; the DSR is an upper bound).
- **Counter (protocol 5.2.e (a)):** directional BTC.
- **Cumulative trials on the SAME dataset:**

| Experiment | Dataset | Dates (UTC) | Variants (N) | Cumulative N |
|---|---|---|---|---|
| Phases 2–3 (inherited floor) | Binance BTC/USDT spot 1d, development | 2017-08-17 → 2025-11-30 | ≥ 18 | ≥ 18 |
| 22, F4.1 reproduction | same | 2017-09-06 → 2025-11-30 | 0 | ≥ 18 |
| 23, F4.2 TSMOM(20) | same | 2020-01-01 → 2025-11-30 | 1 | ≥ 19 |
| 24, F4.4 z-score | same | 2020-01-01 → 2025-11-30 | 1 | ≥ 20 |
| Protocol v1.1 (meta-rule) | same | — | 1 | ≥ 21 |
| 25, F6.2 (not run — N5 by design) | same | — | 0 | ≥ 21 |
| 26 (this) | same | 2020-01-01 → 2025-11-30 | 10 | ≥ 31 |
| 27, F4.3 (not run — N5 by design) | same | — | 0 | ≥ 31 |

## 5c. Seeds and report settings

- **Seeds:** main = 26; sensitivity = 126, 226, 326, 426 (decisions P4).
- **Report settings:** `report.build_search_report(bars, variants, test_periods=[("2020-01-01", "2021-01-01"),
  ("2021-01-01", "2022-01-01"), ("2022-01-01", "2023-01-01"), ("2023-01-01", "2024-01-01"), ("2024-01-01",
  "2025-01-01"), ("2025-01-01", "2025-12-01")], train_start="2018-04-01", seeds=[26, 126, 226, 326, 426],
  n_trials_after=31, counter_is_floor=True, purge_days=31, label_horizon_days=31, rolling_years=2,
  sharpe_threshold=0.676, dsr_threshold=0.95, percentile_threshold=95, n_reps=1000)`.
- **Code pin:** the full repo commit that adds this card's rule code in M4 (it must change only the notebook and
  the F8.1 code, not the engine); recorded in section 7 and asserted in the notebook (`git diff --stat <pin> HEAD --
  src/ tests/ requirements.txt` empty), as notebook 24.
- **Definitions (protocol v1.1):** B1–B9 of the template apply as rules.

## 6. Variants log

> *Blocks hidden multiple testing. Every variant counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Pre-registered version (sections 1–5) | 2026-12-11 | plan D4 | — |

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
