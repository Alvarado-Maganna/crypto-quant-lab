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
- **Status:** pre-registered (sections 0–5); sealed 2026-12-11 after reviewer R4; run 2026-12-11 (M4): inconclusive (N5) → phase label "not evaluable"
- **Related notebook(s):** `notebooks/25_30_phase5_preflight.ipynb` (preflight, counts only); `notebooks/26_f81_regression.ipynb` (run; pre-run `2663f2b`, run `9762c25`)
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
  - x3 `drawdown200` = close_t / max(close_{t−199…t}) − 1 (redefined before any run: section 8, R4 finding 1);
  - x4 `dist_high20` = close_t / max(high_{t−19…t}) − 1.
  - Every window counts rows (bars), as pandas `rolling`; the same definitions in `make_rule` and in `rule_k`.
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
| **Confirmed** | all four at once, costs × 1, on the stitched out-of-sample strategy: **(i)** net annual Sharpe > **0.676**; **(ii)** minimum DSR over V (a) and V (b) ≥ **0.95**, N = the directional counter after this card = **32** (floor: written "DSR ≤ x"); **(iii)** percentile ≥ **95** against the max of N random with N = 5 (the variants; main seed 26); **(iv)** net annual Sharpe > the highest net annual Sharpe of the 5 benchmarks of section 4 (B1–B4 single features, B5 equal weights). |
| **Refuted** | any other case with the minimum sample met. |

- **Criterion (iv) as a `verdict.Criterion`:** name "beats every benchmark (catalog refutation)"; `passed` = sr >
  max_b; `margin_se` = |sr − max_b| / se (se = the strategy's annual SE in the report); sensitivities
  {"costs x2": sr at costs × 2 > max_b at costs × 2, "log returns": log-return Sharpe > max_b on log returns};
  `upper_bound_only` False. A benchmark flat out of sample (σ = 0) counts with Sharpe 0 in max_b.
- **Benchmarks B1–B5 (reading of section 4):** B5's OLS has an intercept, like B1–B4 (λ = 0); every benchmark rule
  goes through `backtest.assert_causal` and the code-A leak test, like the variants.
- **Costs × 2** enter through firmness (protocol 2.3.b): a "confirmed" at × 1 that fails at × 2 is "confirmed, at
  threshold", not "refuted"; section 1's "net of costs × 2" is read that way.
- **Firmness (protocol 8.3.c):** from `verdict()`: "confirmed, firm" needs every margin ≥ 1 SE and every sensitivity
  True — with the floor counter criterion (ii) is `upper_bound_only`, so **a "confirmed" here can only be "at
  threshold"**; "refuted, firm" needs a failing criterion with margin ≥ 1 SE that fails under every sensitivity.
  Sensitivities: everything `criteria_from_report` builds (log returns, costs × 2, seeds 126–426, bootstrap version
  of (i), V (a), V (b)) and (iv) at costs × 2. An undefined sensitivity never helps firmness.
- **Mixed (8.4.b):** `rep.base["mixed"]["mixed"]`, against buy & hold; shown next to any outcome.
- **Informative only (they do not change the verdict):** the SR₀ reference ≈ **0.863** (N = 32, annual SE 0.411 =
  1/√(2,160/365), DERIVED; plan D14; the report's own SE governs (ii)); the effective N; the rolling 2-year
  walk-forward; the walk-forward optimism; the kill switch (30%); the Sharpe without the best year; net return per
  calendar year; each variant's out-of-sample Sharpe without selection.
- **Phase label (plan D10):** `phase_label(**phase_label_inputs(rep, bars, n_final=N_final))` with N_final = the
  directional counter at the end of Phase 5 before any layer (32 if nothing else is added). Plan D10's "indications"
  does not read criterion (iv): the label is always reported **together with criterion (iv)** (R4 finding 19).
- **Expected round trips (protocol 4.3.b; plan D4 proxy, decisions P9–P10):** an **assumption-driven estimate**, not a
  count of this model's positions (no fitted preflight, plan D4): 308 weekly decisions in [2020-01-01, 2025-11-30) ×
  switching rate **0.25 (ASSUMED)** / 2 = **38**; break-even rate 0.195; hard upper bound floor(308 / 2) = 154
  (notebook `notebooks/25_30_phase5_preflight.ipynb`, pre-run `86cfbed`, run `67ba077`; preflight stamps (protocol 8.1.d, from the notebook's own output): started 2026-12-11 21:39:42 UTC, ended 2026-12-11 21:39:43 UTC.)
  The rate was fixed knowing the gate it had to clear: it is an assumption, not an independent check (R4 finding 3).
  **Owner confirmation (2026-12-11, chat 4, after R4 finding 5):** the owner asked for the assistant's opinion and, under the owner's standing rule for these chats ("if I ask what you think, you give your opinion and fix it as is"), adopted it: P9 (weekly decisions) and P10 (rate 0.25) are kept.
- **If the run gets fewer than 30 round trips:** "inconclusive (N5)" → phase label "not evaluable"; its 11 trials
  still count.
- **Known details (R4 findings 4, 20):** turnover is expected to fall as λ grows (λ = 10 shrinks the slopes about
  1/11, so the forecast is close to the training mean and the position nearly constant within a fold), while the
  proxy is uniform across variants; the decision of Sunday 2019-12-29 sets the position for 2020-01-01…05, and a
  new fold's rule can change the position mid-week at the 5 fold boundaries. The grid is kept as pre-registered.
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
- **N (this experiment):** **11** = 5 variants (ridge λ ∈ {0.001, 0.01, 0.1, 1, 10}) + 5 benchmarks of the
  refutation (plan D6) + 1 for the pre-run change of section 4 (plan D4; section 8).
- **Selection criterion:** in each fold, the highest in-sample net annual Sharpe among the 5 variants (benchmarks not
  eligible).
- **Cumulative counter before:** ≥ 21 (directional BTC spot 1d development; card 25 not run, 0).
- **Cumulative counter after:** **≥ 32** (the N of the DSR; the DSR is an upper bound).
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
| 26 (this) | same | 2020-01-01 → 2025-11-30 | 11 | ≥ 32 |
| 27, F4.3 (not run — N5 by design) | same | — | 0 | ≥ 32 |

## 5c. Seeds and report settings

- **Seeds:** main = 26; sensitivity = 126, 226, 326, 426 (decisions P4).
- **Report settings:** `report.build_search_report(bars, variants, test_periods=[("2020-01-01", "2021-01-01"),
  ("2021-01-01", "2022-01-01"), ("2022-01-01", "2023-01-01"), ("2023-01-01", "2024-01-01"), ("2024-01-01",
  "2025-01-01"), ("2025-01-01", "2025-12-01")], train_start="2018-04-01", seeds=[26, 126, 226, 326, 426],
  n_trials_after=32, counter_is_floor=True, purge_days=31, label_horizon_days=31, rolling_years=2,
  sharpe_threshold=0.676, dsr_threshold=0.95, percentile_threshold=95, n_reps=1000)`.
- **Code pin:** the full repo commit that adds this card's rule code in M4 (it must change only the notebook and
  the F8.1 code, not the engine); recorded in section 7 and asserted in the notebook (`git diff --stat <pin> HEAD --
  src/ tests/ requirements.txt` empty), as notebook 24.
- **Definitions (protocol v1.1):** B1–B9 of the template apply as rules.

## 6. Variants log

> *Blocks hidden multiple testing. Every variant counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Pre-registered version (sections 1–4, `59e8f2f`) | 2026-12-11 | plan D4 step 1 | — |
| 1 | x3 = drawdown from the 200-day maximum; windows count rows (section 4) | 2026-12-11 | R4 finding 1, before any run | +1 (N = 32) |
| 2 | Run (single) | 2026-12-11 | M4 | 11 trials counted (results seen) |

- **Total variants tried (n):** 5 variants + 5 benchmarks evaluated; 11 trials with the pre-run change of section 4

## 7. Results

All numbers are copied from the outputs of `notebooks/26_f81_regression.ipynb` (run commit `9762c25`) or from the
independent review R5 (`experiments/review-f81-run-f5.md`); none is computed afterwards. Labels as protocol 9.b:
backtest figures MEASURED; SE, DSR, effective N, optimism, random benchmarks DERIVED; fees and the additional slippage
of 0 ASSUMED.

### 7a. Run record

- **Commits:** code decisions E1–E17 `467ddd5`; code pin `ed45919` (`src/f81_ridge.py`, `tests/test_f81_ridge.py`);
  pre-run (notebook without outputs) `2663f2b`; run `9762c25`; independent review R5 `34f08ff`. The notebook printed
  HEAD `2663f2b…` and `git diff --stat ed45919… HEAD -- src/ tests/ requirements.txt: (empty)`.
- **Stamps (protocol 8.1.d, from the notebook output):** run started 2026-12-11 22:56:20 UTC, ended 2026-12-11
  23:14:56 UTC; total run time 1,115 s (18.6 min).
- **Interpreter:** `C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\.venv\Scripts\python.exe` (python 3.13.7), numpy
  2.5.4, pandas 3.1.1. The kernelspec saved in the notebook metadata reads `python3`, but the printed executable is
  the one of `.venv` (R5 finding 9).
- **Data:** 3,028 daily candles, 2017-08-17 → 2025-11-30 UTC, 0 missing days; `assert_no_holdout(require_dev=True)`
  passed. First Sunday with every feature defined: 2018-03-04.
- **Aborted first attempt:** see section 8 (0 trials).

### 7b. Minimum sample and verdict

- **N5 (evaluated first, card section 5):** test days 2,160 (≥ 730: yes); round trips 22 (≥ 30: no) → **verdict
  forced to "inconclusive (N5)"**.
- **Round-trip proxy vs measured (R5 finding 11):** the card's proxy was 38 round trips at an ASSUMED switching rate
  of 0.25; the run measured 22, a realised rate of about 0.14 (DERIVED, R5: about 44 position changes over 308
  Sunday decisions). This fact opens no redesign: plan D5's "one redesign per model" applies only before a run.

**Criteria table (informative under N5):**

| Criterion | Threshold | Value | Passes | Margin (SE) | Sensitivities | `upper_bound_only` |
|---|---|---|---|---|---|---|
| (i) Sharpe > threshold | > 0.676 | 1.169344 | yes | 1.210559 | log returns: True, costs x2: True, bootstrap seed 26: True, bootstrap seed 126: True, … | False |
| (ii) DSR ≥ threshold | ≥ 0.95 (DSR ≤ 0.779, N = 32) | 0.779187 | no | 0.875404 | log returns: False, costs x2: False, V (a): True, V (b): False | False |
| (iii) percentile ≥ threshold | ≥ 95 (max of N = 5, seed 26, 1,000 reps) | 70.900000 | no | 0.300626 | log returns: False, seed 126: False, seed 226: False, seed 326: False, seed 426: False … | False |
| (iv) beats every benchmark (catalog refutation) | > max of B1–B5 = 1.127427 | 1.169344 | yes | 0.102856 | costs x2: True, log returns: True | False |

Under card section 5, N5 is evaluated first: criteria (i)–(iv) are informative only and grade nothing; '(iv) passes'
is not a passed catalog refutation (R5 finding 6).

- **Verdict:** `inconclusive (N5)`; firmness None.
- **Why `upper_bound_only` is False on (ii) (R5 finding 5):** the engine (`src/report.py`, `upper_bound_only =
  counter_is_floor and dsr_min >= dsr_threshold`) sets the flag only when the DSR passes, because it only matters for
  firmness; the DSR here is below the threshold, so the flag is False. The counter is still a floor, so the DSR is
  written "DSR ≤ 0.779".
- **Mixed (8.4.b, against buy & hold):** no (Sharpe difference +0.162357; balance difference +4,873.16 USDT).

### 7c. Phase label (plan D10)

- `phase label: not evaluable (DSR ≤ 0.779, N = 32) | criterion (iv): passes (margin 0.103 SE) | N = 32`;
  inputs: n5_met = False, n_final = 32, dsr_min = 0.7791866474880451, pct_max_n = 11.0, sharpe_costs_x2 =
  1.1554410021876753, sharpe_ex_best_year = 0.6571238154105407. "not evidence of edge".
- **Two max-of-N percentiles (R5 finding 8):** criterion (iii) uses N = 5 (the variants), seed 26: percentile
  **70.9** (Sharpe at the threshold 1.292). The phase label's `pct_max_n` uses N = N_final = 32 (plan D10), seed 26:
  percentile **11.0** (Sharpe at the threshold 1.436). Both are correct; they answer different questions.

### 7d. Base costs and costs × 2 (MEASURED)

| Row | Costs | Final balance (USDT) | CAGR (%) | Max drawdown (%) | Max drawdown (USDT) | Sharpe ± SE | Round trips | Costs (USDT) | Hit rate (%) | Exposure (%) |
|---|---|---|---|---|---|---|---|---|---|---|
| strategy | × 1 | 17,467.70 | 62.15 | 69.67 | 11,084.51 | 1.169 ± 0.408 | 22 | 395.40 | 54.5 | 87.0 |
| buy & hold | × 1 | 12,594.54 | 53.43 | 76.63 | 7,184.31 | 1.007 ± 0.420 | 1 | 13.64 | 100.0 | 100.0 |
| SMA(20) fixed | × 1 | 4,149.00 | 27.18 | 66.80 | 3,910.76 | 0.782 ± 0.406 | 127 | 744.12 | 25.2 | 54.2 |
| random, same exposure (median of 1000; DERIVED) | × 1 | 9,007.42 | 44.98 | 75.06 | 5,788.03 | 0.935 ± 0.420 | 22.0 | 218.87 | 59.1 | 87.0 |
| strategy | × 2 | 16,715.20 | 60.95 | 70.10 | 10,985.61 | 1.155 ± 0.408 | 22 | 771.53 | 54.5 | 87.0 |
| buy & hold | × 2 | 12,569.34 | 53.38 | 76.63 | 7,177.14 | 1.006 ± 0.420 | 1 | 27.25 | 100.0 | 100.0 |
| SMA(20) fixed | × 2 | 3,218.27 | 21.84 | 69.35 | 3,866.06 | 0.679 ± 0.406 | 127 | 1,289.96 | 25.2 | 54.2 |
| random, same exposure (median of 1000; DERIVED) | × 2 | 8,619.66 | 43.91 | 75.27 | 5,751.97 | 0.923 ± 0.420 | 22.0 | 426.03 | 59.1 | 87.0 |

- Strategy Sharpe on log returns 0.907 (× 1), 0.893 (× 2); DSR ≤ 0.769 at costs × 2; log returns DSR ≤ 0.543.
- Signal at the close of 2019-12-31 (before the start): 1 — the Sunday 2019-12-29 decision of the fold-1 rule, as
  section 5 expects (R5: not a bug).

### 7e. Informative items (card section 5; they do not change the verdict)

- **SR₀ reference** (N = 32, annual SE 0.411): 0.863046 (DERIVED). The report's SR₀ × √365 with V (a) / V (b):
  0.083470 / 0.855767.
- **Effective N:** 1.37 against the counter N = 32 (the DSR uses the counter, 5.3.g). V (a) = 4.32893e-06, V (b) =
  0.000455024; DSR with V (a) 0.996, with V (b) 0.779.
- **Walk-forward:** main (expanding) OOS Sharpe 1.169344, optimism −0.102272 (mean in-sample Sharpe of the chosen
  variants 1.067 − 1.169); rolling 2 years OOS Sharpe 0.945498, optimism 0.280059.

Per fold, main walk-forward (expanding):

| Fold | Test | Training window | Chosen variant | λ | Sharpe in sample | Sharpe OOS of the fold |
|---|---|---|---|---|---|---|
| 1 | 2020-01-01 → 2020-12-31 | 2018-04-01 → 2019-11-30 | ridge_l0.1 | 0.1 | 0.640 | 3.355 |
| 2 | 2021-01-01 → 2021-12-31 | 2018-04-01 → 2020-11-30 | ridge_l0.001 | 0.001 | 1.510 | 1.269 |
| 3 | 2022-01-01 → 2022-12-31 | 2018-04-01 → 2021-11-30 | ridge_l0.1 | 0.1 | 1.462 | −1.181 |
| 4 | 2023-01-01 → 2023-12-31 | 2018-04-01 → 2022-11-30 | ridge_l1 | 1 | 0.728 | 1.663 |
| 5 | 2024-01-01 → 2024-12-31 | 2018-04-01 → 2023-11-30 | ridge_l0.1 | 0.1 | 1.059 | 1.494 |
| 6 | 2025-01-01 → 2025-11-30 | 2018-04-01 → 2024-11-30 | ridge_l0.001 | 0.001 | 1.004 | 0.223 |

Per fold, rolling walk-forward (2 years):

| Fold | Test | Training window | Chosen variant | λ | Sharpe in sample | Sharpe OOS of the fold |
|---|---|---|---|---|---|---|
| 1 | 2020-01-01 → 2020-12-31 | 2018-04-01 → 2019-11-30 | ridge_l0.1 | 0.1 | 0.640 | 3.355 |
| 2 | 2021-01-01 → 2021-12-31 | 2019-01-01 → 2020-11-30 | ridge_l10 | 10 | 1.555 | 1.157 |
| 3 | 2022-01-01 → 2022-12-31 | 2020-01-01 → 2021-11-30 | ridge_l1 | 1 | 1.789 | −1.288 |
| 4 | 2023-01-01 → 2023-12-31 | 2021-01-01 → 2022-11-30 | ridge_l0.001 | 0.001 | 0.477 | 1.748 |
| 5 | 2024-01-01 → 2024-12-31 | 2022-01-01 → 2023-11-30 | ridge_l0.001 | 0.001 | 0.704 | 1.010 |
| 6 | 2025-01-01 → 2025-11-30 | 2023-01-01 → 2024-11-30 | ridge_l0.001 | 0.001 | 2.189 | 0.127 |

Each variant out of sample without selection (costs × 1):

| Variant | Sharpe OOS (annual) | Sharpe OOS (daily) |
|---|---|---|
| ridge_l0.001 | 1.028710 | 0.053845 |
| ridge_l0.01 | 1.014139 | 0.053082 |
| ridge_l0.1 | 1.104243 | 0.057799 |
| ridge_l1 | 1.018655 | 0.053319 |
| ridge_l10 | 1.006986 | 0.052708 |

Benchmarks B1–B5 out of sample (refitted per fold, not eligible; σ = 0 → Sharpe 0):

| Benchmark | Sharpe × 1 | Sharpe × 2 | Sharpe, log returns × 1 | Final USDT × 1 | Flat |
|---|---|---|---|---|---|
| B1_dist_ma200 | 0.976829 | 0.975201 | 0.649363 | 11165.771244 | False |
| B2_sigma30 | 0.770531 | 0.765904 | 0.46237 | 5088.917001 | False |
| B3_drawdown200 | 0.985125 | 0.983497 | 0.657478 | 11508.900998 | False |
| B4_dist_high20 | 1.061716 | 1.058208 | 0.775682 | 13950.570932 | False |
| B5_equal_weights | 1.127427 | 1.116249 | 0.861012 | 15633.335801 | False |

- **Sharpe without the best year:** 0.657 (best year 2020, net return 531.8%, dropped; 1,794 days left); 0.642 at
  costs × 2.
- **Net return per calendar year, % (costs × 1):**

| Year | Strategy | Buy & hold |
|---|---|---|
| 2020 | 531.8 | 301.6 |
| 2021 | 84.8 | 59.8 |
| 2022 | −56.7 | −64.2 |
| 2023 | 83.8 | 155.6 |
| 2024 | 86.7 | 121.3 |
| 2025 | 0.6 | −3.1 |

- **Kill switch (sensitivity only, plan D9), full text of the report (R5 finding 7):** "Kill switch at 30% below the
  running peak, sensitivity (plan D9): no verdict, DSR or label: triggered on 2021-05-15 (equity 8,511.79 USDT, peak
  12,480.31 USDT at 2021-02-21); exit 2021-05-17 at 46,426.83 (kill switch sale, a sale the strategy makes anyway,
  not caused by the switch); final 8,442.16 USDT against 17,467.70 USDT without the kill switch".

### 7f. Known limits of the run (from R5)

- **Warm-up inside every fold (R5 finding 12):** the features are computed from the training bars only, so the first
  ~199 rows of every training set are warm-up and each fold trains on fewer rows than `train_start` suggests (fold 1
  ≈ 380 rows, roughly 2018-10-17 → 2019-10-30, according to R5's reading of the code; `rule.fit["n_rows"]` was not
  printed). This is what section 4 specifies, not a deviation.
- **In-run causality checks (R5 finding 4):** `search.run_search` checks each `rule_k` on the first, middle and last
  day of its fold; for a weekly rule these dates rarely fall on a Sunday (only 2023-01-01 among the fold starts), so
  they mostly compare carried values. The coverage comes from the synthetic tests: `check_dates` in the pinned tests
  and the post-run test `test_fold_rules_are_causal_on_sundays` (`ee72e16`, section 8).
- **Leak test (R5 finding 3):** the pinned leak test (prices × 10 from a₃) mainly sees bars near a₃; the post-run
  shape-change test (`ee72e16`, section 8) closes that gap on synthetic data. No leak was found by reading the code
  (R5).

## 8. Deviations (post-inspection)

> *Blocks silent revisions: anything decided after seeing results is labeled, explained, and stays secondary.*

| Change | Reason | Effect on result |
|---|---|---|
| x3 redefined from "drawdown from the first bar" to "drawdown from the 200-day maximum", and "windows count rows" added, after the §1–4 commit and before any run (R4 finding 1) | `make_rule` sees only the training bars, so a running maximum from the first bar meant one thing in training and another in prediction; 200 rows warm up with the MA200, so `train_start` is unchanged | Plan D4: **+1 trial** (N = 32) |
| Features previously seen descriptively (R4 finding 17): MA200 regimes and σ (notebook 10), "near the high" (open question of `10`) | Disclosure; x3 has no catalog card: its reason is the distance from a recent peak (capitulation / recovery regime) | Counted through B1–B4 (+1 each) |
| Weekly decisions instead of the "monthly rebalances" of plan D4's proxy text; the monthly label is kept | Arithmetic before any data (decisions P9): 71 monthly decisions in 2020-01-01 → 2025-11-30 allow at most 35 round trips, and 30 would need a change in ≥ 85% of months: the card would be "not evaluable" by design | The proxy uses 308 weekly decisions × an ASSUMED rate 0.25 (P10); the run's real N5 decides |
| (a) Aborted first execution attempt, 2026-12-11 22:53:20–22:53:30 UTC: the numpy pin assertion of cell 1 stopped it under the system kernel (numpy 2.3.3), before any data was loaded (R5 finding 2) | No data loaded, no output seen, no code change; fixed with the kernelspec `cql-venv` (the `.venv` interpreter) and a smoke test; the committed run (`9762c25`) used `.venv` with numpy 2.5.4 | 0 trials; not a second run (protocol 5.1) |
| (b) Small code decisions made while writing the code, before the run, labelled post-inspection: `rule.predict`, B5 error on a NaN ρ, atol 1e-12 in the features-equality test, the leak-test fixture (notebook cell 1) | Testing and error handling only | None on the rule (R5) |
| (c) Post-run tests added after the run (`ee72e16`; R5 findings 3, 4): shape-change leak test and Sunday causality checks, synthetic data only | Close the test gaps R5 found; `src/` unchanged | None on the rule or the result; the notebook's pin assertion (`git diff ed45919 HEAD -- src/ tests/` empty) would no longer hold with the current `tests/`; the notebook is not re-executed |
| (d) "Key takeaways" in section 9 and not in the notebook (R5 finding 10) | A new cell after the run would break protocol 8.1.b (every cell source identical between pre-run and run); deviation from CLAUDE.md fixed by the owner | None on the result |
| (e) The HAND values were verified outside the repo by two independent implementations; the scripts are not kept (R5 finding 13) | Labelled DERIVED, as the P-files | None; the tests use the HAND values exactly (R5) |

## 9. Conclusion

Inconclusive (N5): 22 round trips < 30 over 2,160 days. Phase label: not evaluable (DSR ≤ 0.779, N = 32). Criterion
(iv), informative under N5: 1.169 > 1.127 (B5), margin 0.103 SE. Mixed: no. Not evidence of edge. Not evaluable ≠
does not work. No redesign, no other λ, feature or window (card section 5). Layers 29–30: not run (condition 'F8.1
pass' not met).

### Key takeaways

- **Mostly long, and ahead of buy & hold on this window:** exposure 87.0%; final balance 17,467.70 USDT and Sharpe
  1.169 against 12,594.54 USDT and 1.007 for buy & hold (costs × 1); "mixed: no" (informative under N5; gap below 1 SE; not evidence of edge).
- **One year carries much of it:** 2020 returned 531.8% (buy & hold 301.6%); without the best year the Sharpe falls
  to 0.657 over 1,794 days.
- **The five λ are nearly the same model:** effective N 1.37; the variants' out-of-sample Sharpes without selection
  range from 1.006986 to 1.104243.
- **The pain is real:** maximum drawdown 69.67% (11,084.51 USDT) at costs × 1, 70.10% (10,985.61 USDT) at costs × 2.
- **Sample size is the binding constraint:** with daily BTC spot, none of the 4 models of the Phase 5 short list
  reached the minimum sample (cards 25, 27 and 28 not run — N5 by design; card 26: 22 round trips < 30). This is an
  input to the pivot question; it is not decided here.
