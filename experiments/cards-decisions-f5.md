# Phase 5, cards and preflight — design decisions (fixed before any card, code or count)

> **Status:** fixed on 2026-12-11 (Phase 5, chat 4 "Cards and preflight", M3), before cards 25–30 were written and
> before any preflight; committed as the first commit of the branch `feat/phase-5-cards`. Reviewed afterwards by R4
> together with the cards and the preflight.
> **Governed by:** `docs/evaluation-protocol.md` v1.1 and `experiments/phase-5-plan.md` (`c2110b0`; Git blob sha256
> `1998308758d0df911cb4df93bdfad6b4748d1ad7f8268bfc955e91c7b2fb8084`). Nothing here changes either of them. Where this
> file departs from the text of the plan it says so; the card records it as a deviation in its section 8.
> **Repo state when fixed:** `main` = `e852854` (merge of PR #34), 718 tests.

## Decisions

| # | Decision | Fixed | Why |
|---|---|---|---|
| P1 | Numbers and files | Cards **25 F6.2 extreme funding · 26 F8.1 regression · 27 F4.3 breakouts · 28 F6.1 carry · 29 F7.3 trend layer (conditional) · 30 F7.2 σ layer (conditional)**. Preflight notebook `notebooks/25_30_phase5_preflight.ipynb`. Branch `feat/phase-5-cards`; this file is its first commit. Every card cites `c2110b0` and the plan's Git blob sha256. | "Written before" lives in the repo. |
| P2 | Data | Spot BTC/USDT 1d candles and Binance USDⓈ-M BTCUSDT funding **only from `data/16_btc_statistical_tour/`** (`binance_BTCUSDT_1d_2017-08-17_2025-11-30_last.parquet`, `binanceusdm_BTCUSDT_2019-09-08_2025-11-30_funding.parquet`): neither has rows on or after 2025-12-01 (measured in the read-only collection). The `data/13_...` caches hold seen-block rows and are **not** used. Funding enters as `features.daily_funding_signal(rates)["funding_day"]` joined with `features.join_non_candle(bars, series, "funding_day")`. Time convention: the funding of day t (prints 00:00, 08:00, 16:00 UTC of t) is known at the close of day t; the 00:00 print of t+1 belongs to t+1. | Plan D8; protocol 1.2.c. |
| P3 | Common settings | Annual calendar folds, contiguous, the last one `[2025-01-01, 2025-12-01)`. Expanding training window (main), rolling 2 years (sensitivity, built into `build_search_report`). Criteria built with `verdict.criteria_from_report`: **(i)** net annual Sharpe > 1.645 × SE of the card's own out-of-sample window (SE = 1/√(days/365)); **(ii)** minimum DSR ≥ 0.95, always written "DSR ≤ x" (floor counter → `upper_bound_only`: no "confirmed" can be "firm" by the DSR); **(iii)** percentile ≥ 95, source `"max of N, main"`. Sensitivities = everything `criteria_from_report` builds (log returns, costs × 2, the 5 seeds, bootstrap version of (i), V (a), V (b)); never `no_sensitivities`. "Mixed" against buy & hold (F6.1: against carry always on). Kill switch 30% as a sensitivity only (F6.1: P15). | Code B already computes all of it; nothing new. 1.645 × SE as card 24's 0.677. |
| P4 | Seeds | Main = the card number; sensitivity = +100, +200, +300, +400 (card 25: 25, 125, 225, 325, 425). | As cards 23–24. |
| P5 | Signal code | **`src/phase5_signals.py`** with `f62_signal`, `f43_signal`, `f61_signal` and `preflight_counts` (specs below), tests with the hand-computed values below and `backtest.assert_causal`. Committed in plan D4 step 1, after the cards' sections 1–4 and before the preflight. Any later change to these functions = +1 trial for the cards that use them and a deviation in their section 8. **F8.1's `make_rule` and the layer functions (F7.3, F7.2) are not written now**: F8.1 has no fitted preflight (plan D4) and the layers only exist if a signal passes; their formulas are fixed in their cards' section 4 and coded in M4 / M7. | The preflight and the M4 run use the same function: what was counted is what runs. |
| P6 | **What the preflight prints (exact)** | One table of integers per card × variant: `oos_days` (calendar), `n_active` (rows), `nan_days` (active days with an undefined executed position), `round_trips` (estimated, signal only), `position_changes`, `d5_met` (yes/no: `oos_days ≥ 730` and `round_trips ≥ 30` and `nan_days == 0`). For cards 25 and 28 also: number of days with fewer than 3 funding prints between the first funding day and the end of the window. For card 26: the number of weekly decisions in the window, the assumed switching rate and the proxy. Also: start and end stamps (`now_utc()`, protocol 8.1.d), HEAD hash, numpy/pandas versions, and "assert_no_holdout passed". **Nothing else**: no dates other than the ones fixed in the cards, no funding rates, prices, means, quantiles, returns, P&L, coefficients or plots. `assert_causal` runs on fixed calendar dates and prints only "passed". | Plan D4: aggregate counts only, from positions, never from P&L. |
| P7 | Scope of D5 | **Per card**: if any variant has `d5_met = no`, the whole card is "not run — N5 by design", 0 trials, a visible row in the counter. **No variant is dropped after the counts.** At most one redesign per model, only by the owner's decision after the counts; its variants count +1 from the moment their estimate is written (plan D5). | Dropping the short variant after seeing counts would be choosing with data. |
| P8 | **F6.2 design (card 25)** | `p_t` = `features.expanding_percentile(funding_day, min_periods=180)` (past only, strictly below). Trigger at the close of t: `p_t ≤ 10` (a NaN `p_t` is no trigger). Signal at the close of t = 1 if a trigger happened at any close in `[t − H + 1, t]`, else 0; NaN before the first defined `p_t`. Long/flat spot. **2 variants: H = 10 and H = 30.** `train_start` 2020-04-01; folds 2021…2025; out-of-sample 2021-01-01 → 2025-11-30 (1,794 days); (i) threshold **0.742** (1.645 × 0.451). | Causal, stateless. Fewer variants than the plan's maximum (4). |
| P9 | **F8.1 decision frequency (card 26)** | **Weekly** decisions (the Sunday close sets the position from the Monday open; the position is carried on other days), with the catalog's **monthly label** (30-day forward log return). **Deviation from the text of plan D4** ("monthly rebalances"), recorded in card 26 section 8. | Arithmetic, no data: 71 monthly decisions in 2020-01-01 → 2025-11-30 give at most 35 round trips, and 30 would need a position change in ≥ 85% of months; with persistent features the card would be "not evaluable" by design. Weekly: 308 decisions. |
| P10 | **F8.1 proxy (plan D4)** | Switching rate **0.25 (ASSUMED)**; estimated round trips = floor(weekly decisions × 0.25 / 2). With 308 decisions: 38. The real N5 of the run is the backstop (< 30 → "inconclusive (N5)" → "not evaluable"). | The rate decides whether F8.1 runs, so it is fixed now. Reason for the assumption: a 30-day forecast refreshed every 7 days shares about 3/4 of its window with the previous one. |
| P11 | **F8.1 model (card 26)** | 4 candle-only features, none from the Phase 4 trio: distance to the 200-day mean, 30-day σ of daily log returns (ddof 1), drawdown from the running maximum close, distance to the 20-day high. Ridge regression, closed form, standardized inside `make_rule` with `search.fit_standardizer`. **5 variants: λ ∈ {0.001, 0.01, 0.1, 1, 10}.** `purge_days = label_horizon_days = 31`. `train_start` 2018-04-01; folds 2020…2025; out-of-sample 2020-01-01 → 2025-11-30 (2,160 days); (i) threshold **0.676** (1.645 × 0.411). | Catalog: ≤ 5 features with a card, regularization fixed in advance. |
| P12 | **F8.1 benchmarks (plan D6)** | Each feature alone (4) and equal weights (1) = **+5 trials**, refitted per fold like the model, weekly decisions. **Criterion (iv):** the stitched F8.1 net annual Sharpe > the highest of the 5 benchmarks' out-of-sample net annual Sharpe; margin in SE = |difference| / SE of the strategy; sensitivity: costs × 2. | The catalog's refutation. |
| P13 | **F4.3 design (card 27)** | Donchian long/flat: entry if close_t > max(high over the n_entry bars **before** t); exit if close_t < min(low over the n_exit bars before t); otherwise the state is kept. **2 variants: (20, 10) and (55, 20)** (conventional "turtle" lengths, ASSUMED). `train_start` 2018-01-01; folds 2020…2025; out-of-sample 2020-01-01 → 2025-11-30 (2,160 days); (i) threshold **0.676**. Agreement with TSMOM(20)/SMA(20): informative only (plan D13). | Avoids the catalog's bias "a high that includes today's candle". |
| P14 | **F6.1 carry (card 28)** | 0.5 / 0.5: 500 USDT long spot + 500 USDT short perpetual at 1x. Rebalance both legs back to 0.5 / 0.5 at the next open when \|spot notional − perp notional\| / equity > 5%. A round trip = opening and closing **both** legs; a rebalance is not a round trip. On at the close of t if the mean of `funding_day` over the 7 days t−6…t (all 7 defined) > θ. **2 variants: θ = 0 and θ = 0.0003** (the base rate 0.01% × 3). `train_start` 2020-01-01; folds 2021…2025; out-of-sample 2021-01-01 → 2025-11-30 (1,794 days); (i) threshold 0.742. Benchmark: carry always on, and random on/off with the same spells. Funding on the mark price, execution on last (ASSUMED). The preflight counts the signal only; code C comes later (plan D3). | Complete operational definitions (plan D3). |
| P15 | F6.1 kill switch | **10%** below the running peak (owner's ASSUMPTION), sensitivity only. | A delta-neutral risk is not a 1x directional one (plan D9). |
| P16 | Layers (cards 29, 30, conditional) | F7.3: MA200 without band / with a ±2% band and hysteresis. F7.2: σ30 against its expanding percentile (`min_periods` 365) ≥ 67 / ≥ 80 → off. **+4 per signal** (2 + 2). Counter row "planned (conditional)", 0 trials until a signal is labelled "pass". **Their preflight is deferred** until the condition is met (the signal underneath is unknown today), then done as plan D4 before their run. | Catalog C1 / C2; plan D6. |
| P17 | Counters (plan D2 order) | Directional: ≥ 21 → F6.2 +2 = 23 → F8.1 +10 = 33 → F4.3 +2 = **35** (N_final if every card runs). Carry: ≥ 1 → **3**. Each card's section 5b writes its counter "after" conditional on which earlier cards run; its own SR₀ (plan D14) is recomputed in section 5 with the real N. | If F6.2 does not run: F8.1 → 31, F4.3 → 33. |
| P18 | Budget against the plan | Directional: plan ≤ 19 trials (N 40) → here **14 (N 35)**. Carry: plan ≤ 4 → **2**. | Inside the plan. |
| P19 | SR₀ references (DERIVED, `expected_max_sharpe` formula with SE = 1/√years) | F6.2 (N 23, SE 0.451) 0.885 · F8.1 (N 33, SE 0.411) 0.868 · F4.3 (N 35) 0.878 · F6.1 (N 3, SE 0.451) 0.385 · F6.2 with N_final 35 → 0.964. | Plan D14: informative; the report's own DSR governs. |
| P20 | Counter rows | Cards that run → "planned" with their variants; cards that do not → "not run — N5 by design", 0 trials, with the hash; layers → "planned (conditional)", 0. | Plan D5, D6. |

## Function specs (`src/phase5_signals.py`)

Every function returns a `pd.Series` named `"signal"` on the index of `bars`, values 1.0 / 0.0 / NaN, decided at the
close of each bar (the convention of `backtest.run`); docstrings cite the card and this file.

- `f62_signal(bars, *, q=10, hold, min_periods=180, col="funding_day")`: `p = features.expanding_percentile(bars[col],
  min_periods=min_periods)`; `trigger = (p <= q)` with NaN → False; `signal = trigger.astype(float).rolling(hold,
  min_periods=1).max()`; NaN for every bar before the first non-NaN `p`. `hold` required, integer ≥ 1.
- `f43_signal(bars, *, n_entry, n_exit)`: `H_t = max(high_{t−n_entry … t−1})`, `L_t = min(low_{t−n_exit … t−1})`
  (`shift(1)` then `rolling(n, min_periods=n)`). The state starts at 0 at bar index `max(n_entry, n_exit)` (0-based) and
  the rule already applies on that bar: close_t > H_t → 1; close_t < L_t → 0 (both strict); otherwise keep. NaN before.
- `f61_signal(bars, *, theta, window=7, col="funding_day")`: `m = bars[col].rolling(window, min_periods=window).mean()`;
  signal = 1 if `m > theta` else 0 (a NaN `m` after the first defined one → 0, off); NaN before the first defined `m`.
- `preflight_counts(signal, start, end) -> dict`: active days = index dates d with `start ≤ d < end` (the rows of
  `backtest.run(..., start, end)`); executed position on d = `signal.shift(1)` (the signal at the previous bar);
  `oos_days = (end − start).days`; `n_active`; `nan_days` = active days with NaN executed position; then NaN is read as
  0 and `round_trips` = number of runs of 1 (a run still open on the last active day counts: the forced exit);
  `position_changes` = entries + exits, a run open at the end adding one exit. Uses positions only, never prices.

## Hand-computed values (DERIVED; computed outside the repo, two independent implementations agree)

Daily UTC index from 2024-01-01 unless stated.

- **`f62_signal`.** `funding_day` = [NaN, 3, 1, 4, 1, 5, 9, 2, 6, 0, 5, NaN, 1], `min_periods` 3 → p = [NaN, NaN, NaN,
  NaN, 0, 100, 100, 33.3333, 85.7143, 0, 66.6667, NaN, 10].
  - q 34, hold 2 → [NaN, NaN, NaN, NaN, 1, 1, 0, 1, 1, 1, 1, 0, 1].
  - q 10, hold 3 → [NaN, NaN, NaN, NaN, 1, 1, 1, 0, 0, 1, 1, 1, 1] (p = 10 exactly triggers: ≤).
- **`f43_signal`.** close = [10, 11, 12, 14, 13, 12, 11, 10, 11, 14, 13, 9], high = close + 1, low = close − 1.
  - (n_entry 3, n_exit 2) → [NaN, NaN, NaN, 1, 1, 1, 1, 1, 1, 1, 1, 0] (bars 5–7: close equal to the exit level does
    not exit: strict).
  - (n_entry 2, n_exit 4) → [NaN, NaN, NaN, NaN, 0, 0, 0, 0, 0, 1, 1, 1] (bar 11: close 9 = L does not exit).
- **`f61_signal`.** `funding_day` = [NaN, 1, −2, 3, 0.5, −4, 2, NaN, 1, 1, 1], window 3.
  - θ 0 → [NaN, NaN, NaN, 1, 1, 0, 0, 0, 0, 0, 1]; θ 0.6 → [NaN, NaN, NaN, 1, 0, 0, 0, 0, 0, 0, 1].
- **`preflight_counts`.** signal = [NaN, 1, 1, 0, 0, 1, 0, 1, 1, 1] on 2024-01-01 … 2024-01-10.
  - start 2024-01-03, end 2024-01-10 → oos_days 7, n_active 7, nan_days 0, round_trips 3, position_changes 6.
  - start 2024-01-01, end 2024-01-06 → oos_days 5, n_active 5, nan_days 2, round_trips 1, position_changes 2.

## Preflight notebook (`notebooks/25_30_phase5_preflight.ipynb`)

1. Stamp (`now_utc()` defined in the notebook), HEAD, numpy and pandas versions.
2. Load the two `data/16_...` files (no download); `assert_no_holdout(obj, require_dev=True)` on each; max date ≤
   `DEV_END`; spot first bar 2017-08-17. `daily_funding_signal` → `join_non_candle`. Print only "assert_no_holdout passed"
   and the count of days with fewer than 3 prints from 2019-09-10 to 2025-11-30.
3. For cards 25, 27 and 28, every variant with its card's constants: the signal from `src/phase5_signals.py`,
   `backtest.assert_causal` on 2021-03-15, 2023-06-15 and 2025-06-15 (print "passed" only), `preflight_counts` on the
   card's out-of-sample window → one table of integers and yes/no (P6).
4. Card 26: weekly decision dates in `[2020-01-01, 2025-11-30)` = Mondays; print their number, the rate 0.25 and
   floor(n × 0.25 / 2).
5. End stamp.
