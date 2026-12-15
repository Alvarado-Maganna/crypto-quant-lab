Follows docs/evaluation-protocol.md v1.2 — complete its checklist.
# Experiment 33: F4.3-4h · Donchian breakouts, long/flat spot, 4h bars

<!--
Phase 6 plan A card (plan D3, D3.1). The 4h conversion of card 27 (`experiments/27_f43_breakouts.md`, sealed 748e45d):
same variants, same numbers (now in bars), same out-of-sample start, `train_start`, folds, costs, sizing and criteria.
Decisions: `experiments/cards-decisions-f6.md` (S1-S17).
Order (S17): code and tests -> sections 0-5 of this card -> preflight notebook without outputs -> reviewer R3 ->
corrections -> seal -> preflight run. Section 5 is sealed with every criterion, the gate rules and an empty count table;
after the run only that table and the resulting status lines of section 5 are filled (protocol 4.3.b), logged in
section 8 as a foreseen change (8.1.c). The seal commit is the pre-registration commit of protocol 8.1.c; after it only
the header's Status and Related notebook(s), the foreseen lines of section 5 and sections 6-9 may change.
-->

## 0. Header

- **Experiment ID:** 33
- **Title:** F4.3-4h · Donchian breakouts, long/flat spot, 4h bars
- **Date created:** 2026-12-15
- **Status:** draft — pending R3 and seal
- **Related notebook(s):** `notebooks/31_33_phase6_preflight.ipynb` (preflight, counts only); run notebook: M4 (only
  if the card passes gates (b) and (c))
- **Branch / PR:** `feat/phase-6-m3-cards`
- **Converted from:** card 27 (F4.3, 1d; not run — N5 by design, preflight 30 / 16 round trips)
- **Governed by:** `docs/evaluation-protocol.md` v1.2 (sha256 `1b1a6c64be491ce3902849d3eb7eb9089db48682bd1f61e166c369c68e2f808d`);
  `experiments/phase-6-plan.md` (sha256 `61a5706bb7d11e88e7ed588eb04b8fe56d07d681085942fe00e41e9fbb6a7149`);
  `experiments/intraday-code-decisions-f6.md`, C1-C20 (sha256
  `b13e22d5af14a52ebb63afa5a53e8f922c173d47f59d2bd45af7f019c41ca5af`); `experiments/cards-decisions-f6.md`, S1-S17
  (sha256 `1da82de80e6a89e144dd3778ab22c9efc5546430abd6d142aecdf15b1a1a8ca9`). If this card differs from them, they win.

## 1. Hypothesis and economic rationale

> *Blocks HARKing: the claim is fixed before the data speaks.*

- **Claim:** buying when a 4h close breaks the highest high of the previous n_entry bars and exiting when it breaks
  the lowest low of the previous n_exit bars — channels of **80 h / 40 h** (20 / 10 bars) or **9.2 days / 80 h**
  (55 / 20 bars) — beats chance net of costs × 2 out of sample. Testable form: section 5.
- **Why the edge would exist:** anchoring to recent highs and clustered stop orders make breakouts continue over the
  following hours to days. Who loses: whoever sells at the high and forced shorts (model catalog, F4.3).
- **The horizon changes with the bar (plan D3.1).** Keeping the same numbers in bars is a conversion rule, not an
  economic claim: channels of 20 / 10 / 55 days at 1d (card 27) become 80 h / 40 h / 9.2 days here. The claim above
  is written for these horizons.

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 0-5 written on 2026-12-15, in this order (S17):** after the code and its tests on invented data
  (`src/phase6_preflight.py`, `bar_size` in `src/f81_ridge.py`; commit `d97334c` of this branch), and
  **before** any 4h signal, count, cost estimate or result of this card was computed on market data. Nothing in
  sections 1-5 was chosen after seeing such a number.
- **What was already seen (disclosure):** the 1d preflight counts of card 27 (30 / 16 round trips, card not run) and
  of card 25 (28 / 13); the 1d run of card 26 (22 round trips, inconclusive (N5), Sharpe 1.169); the calendar
  arithmetic in the header of `experiments/cards-decisions-f6.md` (F8.1-4h: 1,851 scheduled decisions, about 231
  round trips, 15.6 % per year); and the metadata of the 4h audit (M1, notebook 27: first complete 4h bar 2017-08-17
  04:00 UTC, 54 missing 4h bars of 18,167, longest gap 36 h, gate (a) passed). No 4h signal or return of the
  development window has been printed.
- **Order of the cards:** cards 31, 32 and 33 are written and sealed together (plan route step 3).

## 3. Data

- **Source / exchange / symbols / quote currency:** Binance spot BTC/USDT, **4h bars built from Binance spot 1h
  klines** (plan D1.1) with `long_flat.resample_bars(h1, "4h")` then `intraday.drop_incomplete_bars(bars, "4h")`: a
  4h bar with a missing hour is a **missing bar** (no decision at it; the held position continues to the next existing
  open, C6). USDT not treated as USD.
- **Files (S16, decisions file section 2):**

| Use | File | sha256 |
|---|---|---|
| 1h spot klines → 4h bars | `data/27_phase6_m1_audit_4h/binance_BTCUSDT_1h_dev_20170817_20251130_last.parquet` | `f84a0ccc3d85094f2321b50ecaad338dfcb9e054c6a65316c17ea7104643989e` |
| Native 1d candles, benchmarks 1-2, in M4 only (I6, C7) | `data/16_btc_statistical_tour/binance_BTCUSDT_1d_2017-08-17_2025-11-30_last.parquet` | `73e802e2cf52a535d96fd56f63845a5b4abb956d358b675ba79e49b1e2009520` (printed by notebook 27, M1) |

- **Frequency and window (UTC):** 4h bars; section 3b.
- **Known data issues:** 54 missing 4h bars of 18,167 expected (0.30 %), longest run 9 bars (36 h) from 2018-02-08
  (MEASURED, M1); missing bars are not filled; channels count the bars that exist (S12).
- **In-sample:** walk-forward; the only choice made in sample is which of the 2 variants trades each fold.
- **Out-of-sample:** not touched in this experiment.
- **Validation inside in-sample:** walk-forward, annual calendar folds `[YYYY-01-01, YYYY+1-01-01)` from 2020-01-01 (6
  folds), the last one `[2025-01-01, 2025-12-01)`; expanding training window from `train_start` (main), rolling 2
  years (sensitivity, protocol 4.1.d). In each fold the variant with the highest in-sample net annual Sharpe (costs
  × 1), **computed on calendar-day rows** (I3, C1), is chosen; exact tie → the first variant in the declared order;
  σ = 0 → not eligible. The in-sample cuts are the same calendar dates as at 1d (C9).

### 3b. Exact dates

- **Start (UTC):** 2020-01-01 00:00 · **End (UTC):** 2025-11-30 00:00 (the bar that opens at `end` gives only the
  last price, C2) · **Number of days:** 2,160
- **`train_start`:** 2018-01-01
- **First bar passed to the rule:** 2017-08-17 04:00 UTC, the first **complete** 4h bar of the development file (S12;
  MEASURED in M1); the state is carried from it (section 4). The notebook checks it.
- **Warm-up:** max(n_entry, n_exit) bars (20 bars = 80 h or 55 bars = 9.2 days).
- **Non-candle inputs:** none.
- **The account starts in cash, with no position, at the start.**
- **Not the holdout:** "Development window only; the holdout (from 2026-12-01) and the seen block (2025-12-01 →
  2026-11-30) are not touched." Only the files above (S16), none with a row on or after 2025-12-01.

## 4. Method

- **Rule:** long after an upside breakout, flat after a downside breakout.
- **Exact variant** (`src/phase5_signals.f43_signal`, unchanged; decisions P13 converted by D3.1):
  - H_t = max(high_{t−n_entry … t−1}), L_t = min(low_{t−n_exit … t−1}) over the previous existing **bars** — **the
    current bar excluded**.
  - State at the close of t: close_t > H_t → 1; close_t < L_t → 0 (both strict); otherwise the previous state.
  - The state starts at 0 at bar index max(n_entry, n_exit) (0-based, from 2017-08-17 04:00) and the rule already
    applies on that bar; NaN before.
  - Call: `ps.f43_signal(bars, n_entry=n_entry, n_exit=n_exit)`.
  - **Variants (declared order):** V1 `donchian_20_10` (n_entry 20, n_exit 10 bars = 80 h / 40 h), V2
    `donchian_55_20` (55, 20 bars = 9.2 days / 80 h) (conventional lengths, ASSUMED in card 27; same numbers, D3.1).
  - Any other definition (current bar included in the channel, close vs high trigger, other lengths, another first
    bar) = another trial (+1).
- **Rules with memory / state:** initial state 0 at the first defined bar; carried bar by bar over the existing bars.
- **Decision points (I10, S13):** the rule decides at every bar: `decision_points=intraday.EVERY_BAR`.
- **Timing:** signal computed at the close of bar t; executed at the open of the next existing bar (protocol 2.1.e,
  C6).
- **Execution convention:** the engine of card 24 section 4 on 4h bars (`bar_size="4h"`, via
  `report.build_search_report`): decide at the close of a bar, trade and value open to open, costs only when the
  exposure changes, `close_at_end` sells at the end, capital 1,000 USDT, f = 1. Equity is read once per calendar day
  at 00:00 UTC (C1) and every metric uses those daily rows (I3). Reviewer R3 checks the file:line references against
  HEAD.
- **Costs** (spot, as card 27): fees taker 0.10 % per side, Binance VIP 0, no BNB discount (ASSUMED,
  `costs.FEE_SOURCE`); spread + impact `costs.spread_impact_bps` (source in `costs.cost_components()`); additional
  slippage 0 (ASSUMED; intraday spread may be larger than measured, plan D6); funding not applicable (spot). **Costs
  × 2** = every part doubled (protocol 2.3.a); the selection stays at × 1. **Costs × 3:** informative only (I8, C15).
- **Sizing:** all in (f = 1), long/flat.
- **Risk controls:** kill switch at 30 % below the running peak, **sensitivity only**, on the daily rows (C16, KS1).
- **Benchmarks (I6):** buy & hold and fixed SMA(20) on the **native 1d bars** (`daily_bars`, C7); random with the
  same exposure and max of N random shuffle spells in 4h bars (C8); "mixed" against buy & hold (8.4.b).
- **Twins (plan D13, protocol 6.a):** informative only. The report's position agreement with SMA(20) is "not
  applicable" on intraday bars (C7, C8); the run notebook computes the agreement with TSMOM(20 bars) and SMA(20 bars)
  on the same 4h bars (D3.1); ≥ 99 % → "check".
- **Bias checks planned:** `assert_causal` on every rule inside `build_search_report` (first / middle / last bar of
  each fold plus a bar that does not open at 00:00 UTC; I10, C10); the preflight also checks it on fixed dates
  including a bar off midnight; the channel excludes bar t; Deflated Sharpe with N = the directional counter after
  this card (floor).
- **Counter (protocol 5.2.e (a), I9):** directional BTC (Binance BTCUSDT spot, development).

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample.*

### Gates before any run (plan section 4, D5, D12; S1-S6)

The preflight (`notebooks/31_33_phase6_preflight.ipynb`, counts only) computes, **per variant**, from the signal's
positions only (`phase5_signals.preflight_counts` on `[2020-01-01, 2025-11-30)`; on 4h `n_active` and `nan_days`
count **bars**):

- **(b) Count (N5 by design):** `oos_days ≥ 730` and `round_trips ≥ 30` (`phase6_preflight.gate_b`). A position open
  at the end counts as a round trip (S5).
- **(c) Cost:** annual cost = round_trips / (oos_days / 365) × 0.40 % ≤ 25 % (`phase6_preflight.gate_c`), computed
  and compared in exact arithmetic, unrounded; exactly 25 % passes (S3).
- **Undefined position (S6):** if any executed position inside the window is undefined (`nan_days > 0`), it is a
  set-up error, not a gate failure: the notebook stops before printing any count.
- **Route (S1, S4; `phase6_preflight.card_route`):** gates decided **per card**, no variant dropped after the counts,
  no redesign in plan A. Every (b) and (c) pass → "run" → M4. Some (b) fails and every (c) passes → "not run — N5 by
  design" → A2 (1h audit and a 1h card). Any (c) fails (also when (b) fails too, naming both) → "not run — cost gate"
  → out of plan A, no A2. A card not run adds 0 trials and gets the label "not evaluable".

**Preflight counts (filled after the run only, S17):**

| Variant | Out-of-sample days | Active bars | Undefined bars | Round trips (estimated) | Position changes | Annual cost (%) | (b) | (c) |
|---|---|---|---|---|---|---|---|---|
| V1 `donchian_20_10` | pending: preflight run | | | | | | | |
| V2 `donchian_55_20` | pending: preflight run | | | | | | | |

- **Run status and route:** pending: preflight run.

### Decision table (only if the card runs)

Written before running; computed with `verdict.verdict` from `verdict.criteria_from_report(rep,
sharpe_threshold=0.676, dsr_threshold=0.95, percentile_threshold=95, percentile_source="max of N, main")`. Evaluated
in this order:

| Outcome | Criterion |
|---|---|
| **Inconclusive** | the minimum sample fails in the run (protocol 4.3.b, I4, `rep.n5`): < 730 calendar days of test or < 30 round trips of the stitched strategy (the forced exit counts). Evaluated first. "Inconclusive" is not "refuted" and not "does not work". |
| **Confirmed** | all three at once, costs × 1, on the stitched out-of-sample strategy, on daily rows: **(i)** net annual Sharpe > **0.676** (1.645 × 0.411, SE = 1/√(2,160/365), as card 27); **(ii)** minimum DSR over V (a) and V (b) ≥ **0.95**, N = the directional counter after this card = **35**, plus 2 if card 31 runs, plus 10 if card 32 runs (35 / 37 / 45 / 47; floor: written "DSR ≤ x"); **(iii)** percentile ≥ **95** against the max of N random with N = 2 (the variants; main seed 33). No criterion (iv). |
| **Refuted** | any other case with the minimum sample met. |

- **Walk-forward vs preflight (decisions file section 3):** the walk-forward picks one variant per fold, so the run's
  real round trips can differ from the counts per variant. If the run gets fewer than 30: "inconclusive (N5)", label
  "not evaluable", and its 2 trials still count.
- **Costs × 2** enter through firmness (protocol 2.3.b): a "confirmed" at × 1 that fails at × 2 is "confirmed, at
  threshold". **Costs × 3:** informative only (I8), never an input of the verdict or the label.
- **Firmness (protocol 8.3.c):** from `verdict()`. With the floor counter, (ii) is `upper_bound_only` when it passes
  (TX3), so a "confirmed" here can only be "at threshold". Sensitivities: everything `criteria_from_report` builds
  (log returns, costs × 2, seeds 133-433, bootstrap version of (i) with 20-day blocks, V (a), V (b)). An undefined
  sensitivity never helps firmness.
- **Mixed (8.4.b):** against buy & hold (native 1d bars, I6); shown next to any outcome.
- **Informative only:** SR₀ reference ≈ **0.878** (N 35), **0.887** (37), **0.919** (45), **0.926** (47) (SE 0.411;
  DERIVED, plan D14; the report's own SE governs (ii)); effective N; rolling 2-year walk-forward; walk-forward
  optimism; kill switch (30 %); Sharpe without the best year; net return per calendar year; largest fall inside a day
  (C19); costs × 3; twins (section 4).
- **Phase label (plan D13):** `verdict.phase_label(**verdict.phase_label_inputs(rep, bars, n_final=N_final))`, rules
  of `phase-5-plan.md` D10 unchanged, N_final = the directional counter after every plan A card that runs (4h and A2),
  before layers. **Every outcome is labelled "not evidence of edge"; no outcome authorizes real money.**

### 5a. Pre-fixed outcomes and tolerance

- **Pre-fixed outcomes (closed list):** not run — N5 by design (→ A2); not run — cost gate (→ out of plan A); run:
  inconclusive (N5); confirmed (at threshold); refuted (firm or at threshold); each run outcome with the "mixed" flag
  and its phase label (pass / indications / nothing / not evaluable). Nothing is decided after seeing the results.
- **Tolerance:** not applicable (no known answer).
- **Source of 0.676:** 1.645 × 0.411, with 0.411 = 1/√(2,160/365) (card 27, decisions P13).

## 5b. Trials

> *Blocks selection bias: count the tries BEFORE running.*

- **Written on:** 2026-12-15 *(before the preflight and before any run)*
- **Unit:** trial = one variant evaluated once; trades = round trips (the forced exit counts) and position changes.
- **N (this experiment):** **2** if it runs (`donchian_20_10`, `donchian_55_20`); **0** if not run (S15).
- **Selection criterion:** in each fold, the highest in-sample net annual Sharpe (costs × 1, daily rows).
- **Cumulative counter before:** ≥ 33, plus 2 if card 31 runs, plus 10 if card 32 runs (33 / 35 / 43 / 45).
- **Cumulative counter after:** **≥ 35**, plus the same (35 / 37 / 45 / 47; with all three cards run: 47); the N of
  the DSR, an upper bound.
- **Counter (protocol 5.2.e (a), I9):** directional BTC; same counter as the 1d cards.
- **Cumulative trials on the SAME dataset:** see `experiments/trial-counter.md` (≥ 33 after protocol v1.2).

## 5c. Seeds and report settings

- **Seeds:** main = 33; sensitivity = 133, 233, 333, 433 (decisions file section 3).
- **Report settings (M4, only if the card runs; signatures checked against the code of `d97334c`):**

```python
from src import intraday, report
from src import phase5_signals as ps
from src.search import Variant

variants = [Variant(name, rule=lambda b, e=e, x=x: ps.f43_signal(b, n_entry=e, n_exit=x),
                    decision_points=intraday.EVERY_BAR)
            for name, (e, x) in (("donchian_20_10", (20, 10)), ("donchian_55_20", (55, 20)))]
rep = report.build_search_report(
    bars, variants,
    test_periods=[("2020-01-01", "2021-01-01"), ("2021-01-01", "2022-01-01"), ("2022-01-01", "2023-01-01"),
                  ("2023-01-01", "2024-01-01"), ("2024-01-01", "2025-01-01"), ("2025-01-01", "2025-12-01")],
    train_start="2018-01-01", seeds=[33, 133, 233, 333, 433],
    n_trials_after=N_AFTER,                      # 35, + 2 if card 31 runs, + 10 if card 32 runs
    counter_is_floor=True, purge_days=21, rolling_years=2, sharpe_threshold=0.676, dsr_threshold=0.95,
    percentile_threshold=95, n_reps=1000, bar_size="4h", daily_bars=daily_bars)
```

  `bars` = the 4h bars of section 3 (complete bars only); `daily_bars` = the native 1d candles of section 3. No refit,
  so no label horizon; the purge is the default 21 days and is not used by fixed rules. The decision points are
  declared on each `Variant` (`build_search_report` has no `decision_points` argument).
- **Code pin:** the full repo commit of M4's pre-run (it must not change `src/` or `tests/` relative to the seal,
  except as logged in section 8); recorded in section 7 and asserted in the run notebook.
- **Definitions (protocol v1.1, v1.2):** B1-B9 of the template apply as rules, on daily rows (I3).

## 6. Variants log

## 7. Results

## 8. Deviations (post-inspection)

## 9. Conclusion
