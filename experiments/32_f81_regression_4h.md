Follows docs/evaluation-protocol.md v1.2 — complete its checklist.
# Experiment 32: F8.1-4h · Ridge regression on four candle features, 30-bar label, decisions every 28 hours

<!--
Phase 6 plan A card (plan D3, D3.1, D14). The 4h conversion of card 26 (`experiments/26_f81_regression.md`, sealed
748e45d, run 9762c25): same variants, same numbers (now in bars), same out-of-sample start, `train_start`, folds,
costs, sizing, benchmarks and criteria. Decisions: `experiments/cards-decisions-f6.md` (S1-S17) and
`experiments/phase-6-amendment-1.md` (AM1-AM8, which wins where they differ).
Order (S17): code and tests -> sections 0-5 of this card -> preflight notebook without outputs -> reviewer R3 ->
corrections -> seal -> preflight run. Section 5 is sealed with every criterion, the gate rules and empty places for
the preflight. After the run only the lines of section 5 listed in AM7 are filled (the count table, the run status and
route, the start and end stamps of the preflight, its pre-run and run commits, and which N of AM2 applies; protocol
4.3.b). Each of them is logged in section 8 as a deviation foreseen before the count (8.1.c); this does not widen the
list of allowed changes. The seal commit is the pre-registration commit of protocol 8.1.c; after it nothing else in
sections 0-5 changes, except the header's Status and Related notebook(s). Sections 6-9 are written after the seal.
-->

## 0. Header

- **Experiment ID:** 32
- **Title:** F8.1-4h · Ridge regression on four candle features, 30-bar label, decisions every 28 hours
- **Date created:** 2026-12-15
- **Status:** sealed; gates (b) and (c) passed; run pending (M4)
- **Related notebook(s):** `notebooks/31_33_phase6_preflight.ipynb` (preflight, decision counts only; no model is
  fitted; run once on 2026-12-16 01:57 UTC, commit `6ad58f7`); run notebook: M4 (pending)
- **Branch / PR:** `feat/phase-6-m3-cards`
- **Converted from:** card 26 (F8.1, 1d; run 2026-12-11: inconclusive (N5), 22 round trips)
- **Governed by** (Git blob sha256, `git show HEAD:<file> | sha256sum`, AM8): `docs/evaluation-protocol.md` v1.2
  (`1b1a6c64be491ce3902849d3eb7eb9089db48682bd1f61e166c369c68e2f808d`); `experiments/phase-6-plan.md`
  (`61a5706bb7d11e88e7ed588eb04b8fe56d07d681085942fe00e41e9fbb6a7149`); `experiments/intraday-code-decisions-f6.md`,
  C1-C20 (`b13e22d5af14a52ebb63afa5a53e8f922c173d47f59d2bd45af7f019c41ca5af`); `experiments/cards-decisions-f6.md`,
  S1-S17 (`1da82de80e6a89e144dd3778ab22c9efc5546430abd6d142aecdf15b1a1a8ca9`); `experiments/phase-6-amendment-1.md`,
  AM1-AM8, plan version 1.1 (`9c6093f716aa9b78a2fba1a58cb65507f47fbd7b841ee3c11ce6f92530abd042`). The amendment wins
  over the plan and S1-S17 where they differ. If this card differs from them, they win.

## 1. Hypothesis and economic rationale

> *Blocks HARKing: the claim is fixed before the data speaks.*

- **Claim:** a linear combination (ridge regression) of four candle features, measured on 4h bars, predicts the sign
  of the BTC log return over the next **30 bars (5 days)**, from the open after the decision, well enough that being
  long when the forecast is positive, deciding **6 times a week (every 28 hours)**, beats chance net of costs × 2 out
  of sample, **and** beats every single feature and the equal-weight combination (catalog refutation). Testable form:
  section 5.
- **Why the edge would exist:** those of its features, now on shorter horizons: the trend regime against the last
  200 bars (33.3 days), the volatility of the last 30 bars (5 days), the drawdown from the 200-bar high (33.3 days)
  and the nearness to the 20-bar high (80 hours), combined in a straight line; who loses is whoever loses to each
  feature's effect (model catalog, F8.1).
- **The horizon changes with the bar (plan D3.1).** Keeping the same numbers in bars is a conversion rule, not an
  economic claim: label 30 days → 30 bars = 5 days; mean and drawdown of 200 days → 200 bars = 33.3 days; σ of 30 days
  → 30 bars = 5 days; high of 20 days → 20 bars = 80 hours. The decision moves from once a week to every 28 hours
  (plan D3.1 exception). The claim above is written for these horizons.

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 0-5 written on 2026-12-15, in this order (S17):** after the code and its tests on invented data
  (`bar_size` in `src/f81_ridge.py`, `src/phase6_preflight.py`; commit `d97334c` of this branch), and
  **before** any signal (feature or forecast), count or result of this card was computed on 4h market data (AM1).
  Nothing in sections 1-5 was chosen after seeing such a number. Corrected after reviewer R3 on 2026-12-15 (section
  8), still before the seal and before any such number.
- **What was already seen (disclosure):** the **1d result of card 26** on the same out-of-sample window (Sharpe 1.169,
  22 round trips, inconclusive (N5); B5 Sharpe 1.127; a realised switching rate of about 0.14 against the ASSUMED
  0.25); the 1d preflight counts of cards 25 (28 / 13) and 27 (30 / 16); the calendar arithmetic in the header of
  `experiments/cards-decisions-f6.md` (1,851 scheduled decisions in the window, about 231 round trips and 15.6 % per
  year; with every one of the 54 missing 4h bars of the development window taken as a missing decision, about 225 and
  15.2 %: F8.1-4h clears (b) and (c) under any reading of S2 and S3); and the metadata of the 4h audit (M1, notebook
  27: first complete 4h bar 2017-08-17 04:00 UTC, 54 missing 4h bars, longest gap 36 h). **Also seen before Phase 6
  (AM1, which corrects the header of the plan and protocol section 12: they say that only metadata had been seen):**
  notebook 12 (Phase 1) evaluated a long/flat rule, close above the SMA of 20 bars, on BTC spot and perpetual at 1h,
  4h, 1d and 1w, with returns, drawdowns, turnover (123 round trips per year at 4h), costs, break-even and a random
  benchmark, spot 2018-01-08 → 2026-11-16 and perpetual 2020-01-27 → 2026-11-16 (both reach into the seen block), and
  printed the incomplete and empty 4h bars (38 and 16, the 54 of gate (a), before its thresholds were written);
  notebooks 09, 15 and 16 printed BTC hourly returns and their statistics; notebooks 05, 12 and 16 printed values and
  statistics of BTC funding (not an input of this card). (ETH hourly returns, notebooks 09, 15 and 16, and ETH daily
  prices, notebook 01, were also seen; this card does not use ETH.) So the choice of 4h bars was not blind: a simple
  trend rule was known to turn over much more at 4h. No signal, count or result of **this card** on 4h market data had
  been computed. No threshold, variant, window or gate changes because of this disclosure. The 4h features and the 4h
  forecasts of this card have never been computed on market data. Because card 26's 1d result was seen, this card is a
  new test of the same family on a finer clock, not an independent confirmation; its trials add to the same counter
  (I9).
- **Order of the cards:** cards 31, 32 and 33 are written and sealed together (plan route step 3).

## 3. Data

- **Source / exchange / symbols / quote currency:** Binance spot BTC/USDT, **4h bars built from Binance spot 1h
  klines** (plan D1.1) with `long_flat.resample_bars(h1, "4h")` then `intraday.drop_incomplete_bars(bars, "4h")`: a
  4h bar with a missing hour is a **missing bar** (no decision at it; the held position continues to the next
  existing open, C6). USDT not treated as USD.
- **Files (S16, decisions file section 2; the sha256 of a data file is that of its bytes on disk, as the notebook
  checks it):**

| Use | File | sha256 |
|---|---|---|
| 1h spot klines → 4h bars | `data/27_phase6_m1_audit_4h/binance_BTCUSDT_1h_dev_20170817_20251130_last.parquet` | `f84a0ccc3d85094f2321b50ecaad338dfcb9e054c6a65316c17ea7104643989e` |
| Native 1d candles, benchmarks 1-2, in M4 only (I6, C7) | `data/16_btc_statistical_tour/binance_BTCUSDT_1d_2017-08-17_2025-11-30_last.parquet` | `73e802e2cf52a535d96fd56f63845a5b4abb956d358b675ba79e49b1e2009520` (printed by notebook 27, M1) |

- **Frequency and window (UTC):** 4h bars, **decisions every 28 hours**; section 3b.
- **Known data issues:** 54 missing 4h bars of 18,167 expected (0.30 %), longest run 9 bars (36 h) from 2018-02-08
  (MEASURED, M1); missing bars are not filled; features count the bars that exist (S12).
- **In-sample:** walk-forward with a refit in every fold (`Variant(make_rule=...)`); the ridge coefficients and the
  scaler are fitted only on the purged training bars (`search.purged_train_bars`).
- **Out-of-sample:** not touched in this experiment.
- **Validation inside in-sample:** walk-forward, annual calendar folds `[YYYY-01-01, YYYY+1-01-01)` from 2020-01-01 (6
  folds), the last one `[2025-01-01, 2025-12-01)`; expanding training window from `train_start` (main), rolling 2
  years (sensitivity, protocol 4.1.d). In each fold the variant with the highest in-sample net annual Sharpe (costs
  × 1), **computed on calendar-day rows** (I3, C1), is chosen; exact tie → the first variant in the declared order;
  σ = 0 → not eligible. The in-sample cuts are the same calendar dates as at 1d (C9).
- **Label and purge (S10, I5, C9):** the label spans the opens t+1 → t+31: a horizon of **31 bars = 6 days**
  (`intraday.bars_to_days(31, "4h")`). The purge stays at **31 calendar days**, as card 26 (a laboratory quantity in
  days; 31 ≥ max(21, 6)). Embargo: not applicable in walk-forward (docs/backtester.md §3.4).

### 3b. Exact dates

- **Start (UTC):** 2020-01-01 00:00 · **End (UTC):** 2025-11-30 00:00 (the bar that opens at `end` gives only the
  last price, C2) · **Number of days:** 2,160
- **`train_start`:** 2018-04-01
- **First bar passed to the rule:** 2017-08-17 04:00 UTC, the first **complete** 4h bar of the development file (S12;
  MEASURED in M1). The notebook checks it.
- **Warm-up:** the 200-bar mean and maximum need 200 closes: the first bar with every feature defined is about
  2017-09-19 (200 bars × 4 h = 33.3 days after the first bar; DERIVED, later if bars are missing). Inside each fold,
  `make_rule` recomputes the features on its training bars only, so the first ~199 training bars are warm-up (as card
  26, section 7f).
- **Non-candle inputs:** none.
- **The account starts in cash, with no position, at the start.**
- **Not the holdout:** "Development window only; the holdout (from 2026-12-01) and the seen block (2025-12-01 →
  2026-11-30) are not touched." Only the files above (S16), none with a row on or after 2025-12-01.

## 4. Method

- **Rule:** at the close of every decision bar, predict the log return of the next 30 bars with a ridge regression
  fitted in the current fold; long from the next existing open if the prediction > 0, else flat; the position is
  carried until the next decision bar.
- **Decision bars (plan D3.1, C11, S9, S13):** the bar that opens on Sunday 00:00 UTC and every 28 hours after it, by
  open time, re-anchored each Sunday: Sun 00:00, Mon 04:00, Tue 08:00, Wed 12:00, Thu 16:00, Fri 20:00 (6 decisions
  per week), `intraday.cadence_decision_points`. A scheduled decision bar that is missing makes **no decision**: the
  position is held until the next scheduled bar that exists; the bar after a missing decision bar does not decide.
  Declared as `decision_points=intraday.cadence_decision_points` on every variant and every benchmark (I10).
- **Features at the close of bar t** (all from candles up to t; card 26 decisions P11, windows in bars, D3.1, S12):
  - x1 `dist_ma200` = close_t / mean(close over the last 200 bars, t included) − 1;
  - x2 `sigma30` = standard deviation (ddof 1) of the last 30 4h log returns ln(close_s / close_{s−1});
  - x3 `drawdown200` = close_t / max(close over the last 200 bars) − 1;
  - x4 `dist_high20` = close_t / max(high over the last 20 bars) − 1.
  - Every window counts existing bars (rows), as pandas `rolling`; the same definitions in `make_rule` and in `rule_k`.
- **Label of row t (S10):** y_t = ln(open_{t+31} / open_{t+1}), in rows of existing bars (h = 30 bars held from the
  open after the decision). A training row enters only if every feature and its label are defined **inside the
  training bars** given to `make_rule`.
- **Training rows (S11):** every existing 4h bar of the purged training bars with the four features and the label
  defined. Only the decisions follow the 28 h cadence; the fit uses every bar.
- **Fit (`make_rule(train_bars)`):** standardize x1-x4 with `search.fit_standardizer` on the training rows; ridge
  with unpenalized intercept: b = (ZᵀZ/n + λI)⁻¹ Zᵀ(y − ȳ)/n, intercept ȳ; prediction ŷ_t = ȳ + z_t·b with z_t from
  `search.apply_standardizer` (`f81_ridge.ridge_fit`, `np.linalg.solve`).
- **Signal:** at a decision bar's close, 1 if ŷ_t > 0 else 0 (a forecast of exactly 0 is flat); a NaN forecast makes
  no decision; other bars take the value of the most recent decision; NaN before the first decision bar with every
  feature defined (`intraday.signal_at_decision_points`).
- **Code (S14):** `f81_ridge.make_ridge_rule(lam, bar_size="4h")` and `f81_ridge.make_benchmark_rule(kind,
  bar_size="4h")` (commit `d97334c`); with `bar_size="1d"` card 26's code is unchanged. Until the seal, a
  correction adds 0 trials (no count or result seen) and is logged in section 8; after the seal, a change to a rule
  = +1 for each card that uses it and a deviation.
- **Variants (declared order):** V1-V5 `ridge_l0.001`, `ridge_l0.01`, `ridge_l0.1`, `ridge_l1`, `ridge_l10`
  (λ ∈ {0.001, 0.01, 0.1, 1, 10}).
- **Benchmarks of the refutation (plan D6, D7, +1 trial each):** refitted per fold, same windows, same cadence:
  B1-B4 OLS (λ = 0) of y on one standardized feature (x1, x2, x3, x4); B5 equal weights: s_t = mean_j sign(ρ_j)·z_j,t
  with ρ_j the training correlation of z_j with y, then OLS of y on s. Long if the prediction > 0. Each benchmark's
  out-of-sample series = its own fold rules stitched (`f81_ridge.benchmark_oos`, `bar_size="4h"`), costs × 1 and ×
  2, on daily rows. They are **not** eligible for selection.
- Any other definition (another feature, window, lag, label, scaler, λ, cadence or decision hour) = another trial
  (+1).
- **Timing:** signal computed at the close of bar t; executed at the open of the next existing bar (protocol 2.1.e,
  C6).
- **Execution convention:** the engine of card 24 section 4 on 4h bars (`bar_size="4h"`, via
  `report.build_search_report`): decide at the close of a bar, trade and value open to open, costs only when the
  exposure changes, `close_at_end` sells at the end, capital 1,000 USDT, f = 1. Equity is read once per calendar day
  at 00:00 UTC (C1) and every metric uses those daily rows (I3). At a fold start the stitched account switches to the
  new fold's refitted rule, so the position can change at that open even if the bar before it is not a decision bar
  (as at 1d; card 26, section 5 "Known details"). Reviewer R3 checks the file:line references against HEAD.
- **Costs** (spot, as card 26): fees taker 0.10 % per side, Binance VIP 0, no BNB discount (ASSUMED,
  `costs.FEE_SOURCE`); spread + impact `costs.spread_impact_bps` (source in `costs.cost_components()`); additional
  slippage 0 (ASSUMED; intraday spread may be larger than measured, plan D6); funding not applicable (spot). **Costs
  × 2** = every part doubled (protocol 2.3.a); the selection stays at × 1. **Costs × 3:** informative only (I8, C15).
- **Sizing:** all in (f = 1), long/flat.
- **Risk controls:** kill switch at 30 % below the running peak, **sensitivity only**, on the daily rows (C16, KS1).
- **Benchmarks (I6):** buy & hold and fixed SMA(20) on the **native 1d bars** (`daily_bars`, C7); random with the
  same exposure and max of N random shuffle spells in 4h bars (C8); "mixed" against buy & hold (8.4.b).
- **Bias checks planned:** the leak test on 4h (`tests/test_f81_ridge_4h.py`: a change of shape after each fold start,
  own random factor per bar and per column) for the variants and B1-B5; the scaler is fitted inside `make_rule` (no
  whole-sample normalization); purge 31 days ≥ label horizon 6 days; overlapping labels are only used to fit, never to
  grade; `assert_causal` on every `rule_k` with a decision point of the cadence and a bar off midnight (I10, C10);
  Deflated Sharpe with N = the directional counter after this card (floor), benchmarks included.
- **Counter (protocol 5.2.e (a), I9):** directional BTC (Binance BTCUSDT spot, development).

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample.*

### Gates before any run (plan section 4, D5, D12, D14; S1-S6)

There is no fitted preflight (plan D14): the round trips are an **assumption-driven estimate**, not a count of this
model's positions. The preflight (`notebooks/31_33_phase6_preflight.ipynb`) fits no model; it counts decisions with
`phase6_preflight.decision_counts(bars.index, "2020-01-01", "2025-11-30")`:

- **Decisions (S2):** the decision bars that **exist** and whose position is **executed**, at the open of the next
  existing bar, inside `[2020-01-01, 2025-11-30)` (`existing`). The scheduled number of the calendar (`scheduled`) is
  printed for information only.
- **Estimated round trips (D14):** decisions × **0.25 (ASSUMED**, the card 26 value, fixed in M0) / 2
  (`phase6_preflight.proxy_round_trips`). The rate 0.14 measured at 1d (card 26) is disclosed and **not used**.
- **(b) Count:** `oos_days ≥ 730` and **floor**(estimate) ≥ 30 (`gate_b`, S3).
- **(c) Cost:** estimate **unrounded** / (oos_days / 365) × 0.40 % ≤ 25 % (`gate_c`), in exact arithmetic; exactly
  25 % passes (S3, D5).
- **One estimate for the five variants:** D14 applies one ASSUMED rate to all of them, so the five variants share one
  estimate and the same (b) and (c). Passing (b) and (c) means "passes **if the 0.25 rate holds**"; it is not a
  measurement.
- **Route (S1, S4; `phase6_preflight.card_route`):** every (b) and (c) pass → "run" → M4. Some (b) fails and every
  (c) passes → "not run — N5 by design" → A2. Any (c) fails → "not run — cost gate" → out of plan A, no A2 (naming
  both failures if (b) fails too). A card not run adds 0 trials and gets the label "not evaluable".
- **No A2 route (AM3):** with the ASSUMED rate of D14 this card passes (b) and (c) by arithmetic, so it has no 1h
  card.
- **A stop of the notebook (S6, AM6):** if the notebook stops before printing any round trip, position change, cost
  or gate, the cause is reported; a set-up error (file, path, time zone, join) is fixed and logged in section 8,
  adding 0; a change to a rule of a card follows S14 (+1 and a deviation).

**Preflight counts (filled after the seal only, S17 and AM7; each filled line is logged in section 8 as a deviation
foreseen before the count, 8.1.c):**

| Variant | Out-of-sample days | Decisions scheduled (informative) | Decisions existing and executed | Round trips, unrounded (estimate) | Round trips, floor | Annual cost (%) | (b) | (c) |
|---|---|---|---|---|---|---|---|---|
| V1-V5 `ridge_l0.001` … `ridge_l10` (one shared estimate) | 2160 | 1851 | 1847 | 230.875 | 230 | 15.6054 | yes | yes |

- **Run status and route:** `run_status 'run' | route M4 | (b) fails: none | (c) fails: none`.
- **Preflight stamps (8.1.d):** start: 2026-12-16 01:57:29 UTC · end: 2026-12-16 01:57:52 UTC.
- **Pre-run commit and run commit of the preflight (8.1.b):** pre-run `82bd8047f09dea659b6b13f179fb8fee93cc6712`
  (the seal; the HEAD printed by the notebook); run `6ad58f770a17cc66c32c4c2bf8e5bf90c395aac3`.
- **N of AM2 that applies:** **52** (an F6.2 card runs: card 31, route M4).

### Decision table (only if the card runs)

Written before running; computed with `verdict.verdict` from `verdict.criteria_from_report(rep,
sharpe_threshold=0.676, dsr_threshold=0.95, percentile_threshold=95, percentile_source="max of N, main")` plus
criterion (iv) (`f81_ridge.criterion_iv(rep, bench)`). Evaluated in this order:

| Outcome | Criterion |
|---|---|
| **Inconclusive** | the minimum sample fails in the run (protocol 4.3.b, I4, `rep.n5`): < 730 calendar days of test or < 30 round trips of the stitched strategy (the forced exit counts). Evaluated first. "Inconclusive" is not "refuted" and not "does not work". |
| **Confirmed** | all four at once, costs × 1, on the stitched out-of-sample strategy, on daily rows: **(i)** net annual Sharpe > **0.676** (1.645 × 0.411, SE = 1/√(2,160/365), as card 26); **(ii)** minimum DSR over V (a) and V (b) ≥ **0.95**, N = the directional counter after this card = **50**, or **52** if an F6.2 card (card 31 or its 1h card) runs (AM2, AM3; floor: written "DSR ≤ x"); **(iii)** percentile ≥ **95** against the max of N random with N = 5 (the variants; main seed 32); **(iv)** net annual Sharpe > the highest net annual Sharpe of the 5 benchmarks of section 4 (B1-B4 single features, B5 equal weights). |
| **Refuted** | any other case with the minimum sample met. |

- **Criterion (iv) as a `verdict.Criterion`** (as card 26): name "beats every benchmark (catalog refutation)";
  `passed` = sr > max_b; `margin_se` = |sr − max_b| / se; sensitivities {"costs x2", "log returns"};
  `upper_bound_only` False. A benchmark flat out of sample (σ = 0) counts with Sharpe 0 in max_b. The benchmarks'
  daily dates must equal the strategy's (`report.check_same_dates`).
- **Walk-forward vs preflight:** the walk-forward picks one variant per fold, so the run's real round trips can
  differ from the estimate (card 26 measured 22 at 1d against an estimate of 38). If the run gets fewer than 30:
  "inconclusive (N5)", label "not evaluable", and its 10 trials still count.
- **Costs × 2** enter through firmness (protocol 2.3.b): a "confirmed" at × 1 that fails at × 2 is "confirmed, at
  threshold". **Costs × 3:** informative only (I8), never an input of the verdict or the label.
- **Firmness (protocol 8.3.c):** from `verdict()`. With the floor counter, (ii) is `upper_bound_only` when it passes
  (TX3), so a "confirmed" here can only be "at threshold". Sensitivities: everything `criteria_from_report` builds
  (log returns, costs × 2, seeds 132-432, bootstrap version of (i) with 20-day blocks, V (a), V (b)) and (iv) at
  costs × 2. An undefined sensitivity never helps firmness.
- **Mixed (8.4.b):** against buy & hold (native 1d bars, I6); shown next to any outcome.
- **Informative only:** SR₀ reference ≈ **0.936** (N 50) or **0.942** (N 52) (SE 0.411; AM2; DERIVED, plan D14; the
  report's own SE governs (ii)); effective N; rolling 2-year walk-forward; walk-forward optimism; kill switch (30 %);
  Sharpe without the best year; net return per calendar year; each variant's out-of-sample Sharpe without selection;
  largest fall inside a day (C19); costs × 3; `rule.fit["n_rows"]` per fold.
- **Phase label (plan D13):** `verdict.phase_label(run_status=verdict.RUN, verdict=v,
  **verdict.phase_label_inputs(rep, bars, n_final=N_final))` (`v` = the result of `verdict.verdict`), rules of
  `phase-5-plan.md` D10 unchanged, N_final = the directional counter after every plan A card that runs (4h and A2),
  before layers. The label is always reported **together with criterion (iv)** (as card 26). **Every outcome is
  labelled "not evidence of edge"; no outcome authorizes real money.**

### 5a. Pre-fixed outcomes and tolerance

- **Pre-fixed outcomes (closed list):** not run — N5 by design (→ A2); not run — cost gate (→ out of plan A); run:
  inconclusive (N5); confirmed (at threshold); refuted (firm or at threshold); each run outcome with the "mixed" flag,
  criterion (iv) and its phase label (pass / indications / nothing / not evaluable). Nothing is decided after seeing
  the results.
- **Tolerance:** not applicable (no known answer).
- **Source of 0.676:** 1.645 × 0.411, with 0.411 = 1/√(2,160/365) (card 26, decisions P3).

## 5b. Trials

> *Blocks selection bias: count the tries BEFORE running.*

- **Written on:** 2026-12-15 *(before the preflight and before any run)*
- **Unit:** trial = one variant evaluated once; trades = round trips (the forced exit counts) and position changes.
- **N (this experiment):** **10** if it runs = 5 variants (λ ∈ {0.001, 0.01, 0.1, 1, 10}) + 5 refitted benchmarks of
  the refutation (plan D7); **0** if not run (S15).
- **Selection criterion:** in each fold, the highest in-sample net annual Sharpe among the 5 variants (costs × 1,
  daily rows; benchmarks not eligible).
- **Cumulative counter before:** ≥ 40, or ≥ 42 if an F6.2 card (card 31 or its 1h card) runs (directional, Binance
  BTCUSDT spot, development; AM2, AM3).
- **Cumulative counter after:** **≥ 50**, or **≥ 52** if an F6.2 card runs (the N of the DSR; the DSR is an upper
  bound).
- **Counter (protocol 5.2.e (a), I9):** directional BTC; same counter as the 1d cards.
- **Cumulative trials on the SAME dataset:** see `experiments/trial-counter.md` (≥ 40 after the notebook 12 row, AM2).

## 5c. Seeds and report settings

- **Seeds:** main = 32; sensitivity = 132, 232, 332, 432 (decisions file section 3).
- **Report settings (M4, only if the card runs; signatures checked against the code of `d97334c`):**

```python
from src import f81_ridge as f81
from src import intraday, report
from src.search import Variant

CADENCE = intraday.cadence_decision_points
TEST_PERIODS = [("2020-01-01", "2021-01-01"), ("2021-01-01", "2022-01-01"), ("2022-01-01", "2023-01-01"),
                ("2023-01-01", "2024-01-01"), ("2024-01-01", "2025-01-01"), ("2025-01-01", "2025-12-01")]
variants = [Variant(f"ridge_l{lam:g}", make_rule=f81.make_ridge_rule(lam, bar_size="4h"), decision_points=CADENCE)
            for lam in (0.001, 0.01, 0.1, 1, 10)]
benchmarks = [Variant(name, make_rule=f81.make_benchmark_rule(kind, bar_size="4h"), decision_points=CADENCE)
              for name, kind in (("B1_dist_ma200", "x1"), ("B2_sigma30", "x2"), ("B3_drawdown200", "x3"),
                                 ("B4_dist_high20", "x4"), ("B5_equal_weights", "equal"))]
rep = report.build_search_report(
    bars, variants, test_periods=TEST_PERIODS, train_start="2018-04-01", seeds=[32, 132, 232, 332, 432],
    n_trials_after=N_AFTER,                      # 50, or 52 if an F6.2 card runs (AM2)
    counter_is_floor=True, purge_days=31, label_horizon_bars=31, rolling_years=2, sharpe_threshold=0.676,
    dsr_threshold=0.95, percentile_threshold=95, n_reps=1000, bar_size="4h", daily_bars=daily_bars)
bench = f81.benchmark_oos(bars, benchmarks, TEST_PERIODS, train_start="2018-04-01", purge_days=31,
                          label_horizon_days=intraday.bars_to_days(31, "4h"), bar_size="4h")   # 6 days
iv = f81.criterion_iv(rep, bench)
```

  `bars` = the 4h bars of section 3 (complete bars only); `daily_bars` = the native 1d candles of section 3.
  `build_search_report` takes the label horizon in bars (`label_horizon_bars=31`, converted to 6 days for the purge
  check; giving `label_horizon_days` too raises); `benchmark_oos` takes it in days. The decision points are declared
  on each `Variant` (`build_search_report` has no `decision_points` argument).
- **Code pin:** the full repo commit of M4's pre-run (it must not change `src/` or `tests/` relative to the seal,
  except as logged in section 8); recorded in section 7 and asserted in the run notebook.
- **Definitions (protocol v1.1, v1.2):** B1-B9 of the template apply as rules, on daily rows (I3).

## 6. Variants log

## 7. Results

## 8. Deviations (post-inspection)

### 8.0 Corrections before the seal (reviewer R3 and amendment 1, 2026-12-15; 0 trials)

Changes to sections 0-5 relative to `d4d6874`, made after reviewer R3 (`experiments/review-cards-f6.md`) and
amendment 1 (`experiments/phase-6-amendment-1.md`), **before the seal and before any count**: S14 (a correction
before the seal, with no count or result seen) adds **0 trials**. No window, variant, parameter, threshold, seed,
gate or data file changed; the N of the DSR (and its informative SR₀) changes only as AM2 sets it.

| Where | What changed | Finding |
|---|---|---|
| Header comment | the lines filled after the seal are those of AM7, each logged in section 8 as a deviation foreseen before the count (no more "may change"); the amendment added to the decisions | H10 / AM6, H11 / AM7 |
| §0 Governed by | "Git blob sha256" and how it is computed; amendment 1 added with its sha256 | H8 / AM8 |
| §0 Status | "draft — R3 findings applied (section 8); pending seal" | process (S17) |
| §2 | the sentence about what was computed before is limited to "no signal, count or result of this card on 4h market data"; what had already been seen is disclosed (notebooks 12, 09, 15, 16, 05, 01) | H1 / AM1 |
| §3 Files | the sha256 of a data file is that of its bytes on disk | H8 / AM8 |
| §5 preflight lines | "filled after the seal only (AM7)"; empty places for the stamps (8.1.d), the pre-run and run commits (8.1.b) and the N of AM2 that applies | H11 / AM7 |
| §5 phase label | `verdict.phase_label(run_status=verdict.RUN, verdict=v, **verdict.phase_label_inputs(...))` (the old call raised `TypeError`) | H3 |
| §5 gates | no A2 route for this card; what is done after a stop of the notebook | H4 / AM3, H10 / AM6 |
| §5 (ii), informative SR₀, §5b, §5c | counter before ≥ 40 / ≥ 42 (was ≥ 33 / ≥ 35); N of the DSR 50 or 52 (was 43 or 45), "if an F6.2 card runs" (31 or its 1h card); SR₀ 0.936 / 0.942 (was 0.912 / 0.919); `N_AFTER` comment | H2 / AM2, H4 / AM3 |

### 8.1 Lines filled after the seal (foreseen deviations, AM7, protocol 8.1.c; 0 trials)

After the single preflight run (notebook `notebooks/31_33_phase6_preflight.ipynb`, run commit `6ad58f7`,
seal `82bd804`), only the lines that AM7 lists were filled, with the numbers copied as the notebook printed
them, plus Status and Related notebook(s). Each was foreseen before the count. Nothing else in sections 0-5
changed: no window, variant, parameter, threshold, seed, gate or criterion.

| Line | Filled with |
|---|---|
| Status (header) | "sealed; gates (b) and (c) passed; run pending (M4)" |
| Related notebook(s) (header) | the preflight run (date and commit) |
| Count table (§5) | V1-V5 (one shared estimate): 2160 / 1851 / 1847 / 230.875 / 230 / 15.6054 / yes / yes |
| Run status and route (§5) | run_status 'run', route M4, (b) fails: none, (c) fails: none (as printed, with "\|" between them) |
| Preflight stamps (§5, 8.1.d) | start: 2026-12-16 01:57:29 UTC · end: 2026-12-16 01:57:52 UTC |
| Pre-run commit and run commit (§5, 8.1.b) | pre-run `82bd804` (the seal; HEAD printed by the notebook), run `6ad58f7` |
| N of AM2 that applies (§5) | **52** (an F6.2 card runs: card 31, route M4) |

## 9. Conclusion
