Follows docs/evaluation-protocol.md v1.2 — complete its checklist.
# Experiment 33: F4.3-4h · Donchian breakouts, long/flat spot, 4h bars

<!--
Phase 6 plan A card (plan D3, D3.1). The 4h conversion of card 27 (`experiments/27_f43_breakouts.md`, sealed 748e45d):
same variants, same numbers (now in bars), same out-of-sample start, `train_start`, folds, costs, sizing and criteria.
Decisions: `experiments/cards-decisions-f6.md` (S1-S17) and `experiments/phase-6-amendment-1.md` (AM1-AM8, which wins
where they differ).
Order (S17): code and tests -> sections 0-5 of this card -> preflight notebook without outputs -> reviewer R3 ->
corrections -> seal -> preflight run. Section 5 is sealed with every criterion, the gate rules and empty places for
the preflight. After the run only the lines of section 5 listed in AM7 are filled (the count table, the run status and
route, the start and end stamps of the preflight, its pre-run and run commits, and which N of AM2 applies; protocol
4.3.b). Each of them is logged in section 8 as a deviation foreseen before the count (8.1.c); this does not widen the
list of allowed changes. The seal commit is the pre-registration commit of protocol 8.1.c; after it nothing else in
sections 0-5 changes, except the header's Status and Related notebook(s). Sections 6-9 are written after the seal.
-->

## 0. Header

- **Experiment ID:** 33
- **Title:** F4.3-4h · Donchian breakouts, long/flat spot, 4h bars
- **Date created:** 2026-12-15
- **Status:** sealed 2026-12-15; gates (b) and (c) passed; run 2026-12-16 (M4, attempt 1) → `verdict: refuted, at threshold, mixed`;
  `phase label: nothing (DSR ≤ 0.690, N = 54)`
- **Related notebook(s):** `notebooks/31_33_phase6_preflight.ipynb` (preflight, counts only; run once on
  2026-12-16 01:57 UTC, commit `6ad58f7`);
  `notebooks/33_f43_breakouts_4h.ipynb` (run; pre-run `1bf3f5b`, run `8b62522`)
- **Branch / PR:** `feat/phase-6-m3-cards`
- **Converted from:** card 27 (F4.3, 1d; not run — N5 by design, preflight 30 / 16 round trips)
- **Governed by** (Git blob sha256, `git show HEAD:<file> | sha256sum`, AM8): `docs/evaluation-protocol.md` v1.2
  (`1b1a6c64be491ce3902849d3eb7eb9089db48682bd1f61e166c369c68e2f808d`); `experiments/phase-6-plan.md`
  (`61a5706bb7d11e88e7ed588eb04b8fe56d07d681085942fe00e41e9fbb6a7149`); `experiments/intraday-code-decisions-f6.md`,
  C1-C20 (`b13e22d5af14a52ebb63afa5a53e8f922c173d47f59d2bd45af7f019c41ca5af`); `experiments/cards-decisions-f6.md`,
  S1-S17 (`1da82de80e6a89e144dd3778ab22c9efc5546430abd6d142aecdf15b1a1a8ca9`); `experiments/phase-6-amendment-1.md`,
  AM1-AM8, plan version 1.1 (`9c6093f716aa9b78a2fba1a58cb65507f47fbd7b841ee3c11ce6f92530abd042`). The amendment wins
  over the plan and S1-S17 where they differ. If this card differs from them, they win.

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
  **before** any signal, count or result of this card was computed on 4h market data (AM1). Nothing in sections
  1-5 was chosen after seeing such a number. Corrected after reviewer R3 on 2026-12-15 (section 8), still before the
  seal and before any such number.
- **What was already seen (disclosure):** the 1d preflight counts of card 27 (30 / 16 round trips, card not run) and
  of card 25 (28 / 13); the 1d run of card 26 (22 round trips, inconclusive (N5), Sharpe 1.169); the calendar
  arithmetic in the header of `experiments/cards-decisions-f6.md` (F8.1-4h: 1,851 scheduled decisions, about 231 round
  trips, 15.6 % per year); and the metadata of the 4h audit (M1, notebook 27: first complete 4h bar 2017-08-17 04:00
  UTC, 54 missing 4h bars of 18,167, longest gap 36 h, gate (a) passed). **Also seen before Phase 6 (AM1, which
  corrects the header of the plan and protocol section 12: they say that only metadata had been seen):** notebook 12
  (Phase 1) evaluated a long/flat rule, close above the SMA of 20 bars, on BTC spot and perpetual at 1h, 4h, 1d and
  1w, with returns, drawdowns, turnover (123 round trips per year at 4h), costs, break-even and a random benchmark,
  spot 2018-01-08 → 2026-11-16 and perpetual 2020-01-27 → 2026-11-16 (both reach into the seen block), and printed the
  incomplete and empty 4h bars (38 and 16, the 54 of gate (a), before its thresholds were written); notebooks 09, 15
  and 16 printed BTC hourly returns and their statistics; notebooks 05, 12 and 16 printed values and statistics of BTC
  funding (not an input of this card). (ETH hourly returns, notebooks 09, 15 and 16, and ETH daily prices, notebook
  01, were also seen; this card does not use ETH.) So the choice of 4h bars was not blind: a simple trend rule was
  known to turn over much more at 4h, and SMA(20 bars) at 4h, one of card 27's twins, had been evaluated (section 4).
  No signal, count or result of **this card** on 4h market data had been computed. No threshold, variant, window or
  gate changes because of this disclosure.
- **Order of the cards:** cards 31, 32 and 33 are written and sealed together (plan route step 3).

## 3. Data

- **Source / exchange / symbols / quote currency:** Binance spot BTC/USDT, **4h bars built from Binance spot 1h
  klines** (plan D1.1) with `long_flat.resample_bars(h1, "4h")` then `intraday.drop_incomplete_bars(bars, "4h")`: a
  4h bar with a missing hour is a **missing bar** (no decision at it; the held position continues to the next existing
  open, C6). USDT not treated as USD.
- **Files (S16, decisions file section 2; the sha256 of a data file is that of its bytes on disk, as the notebook
  checks it):**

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
- **Twins (AM5):** not computed. Card 27's twins check (D13 of `phase-5-plan.md`, protocol 6.a) was informative
  only, no rule of Phase 6 defines it on 4h bars, and SMA(20 bars) at 4h was already seen (notebook 12, AM1). The
  report shows "not applicable" on intraday bars (C7, C8).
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
- **Undefined position (S6, AM6):** if any executed position inside the window is undefined (`nan_days > 0`), it
  is a set-up error, not a gate failure: the notebook stops before printing any round trip, position change, cost
  or gate (the missing-funding counts of S7 and the "assert_causal passed" lines may come first). After such a
  stop the cause is reported; a set-up error (file, path, time zone, join) is fixed and logged in section 8, adding
  0; a change to a rule of a card follows S14 (+1 and a deviation).
- **Route (S1, S4; `phase6_preflight.card_route`):** gates decided **per card**, no variant dropped after the counts,
  no redesign in plan A. Every (b) and (c) pass → "run" → M4. Some (b) fails and every (c) passes → "not run — N5 by
  design" → A2 (1h audit and a 1h card). Any (c) fails (also when (b) fails too, naming both) → "not run — cost gate"
  → out of plan A, no A2. A card not run adds 0 trials and gets the label "not evaluable".
- **A2 card (AM3):** if this card goes to A2, its 1h card takes this card's place in the D3 order (F6.2, F8.1,
  F4.3); for each model at most one card runs, 4h or 1h. The 1h card is the mechanical conversion of this card:
  the same numbers in bars (D3.1) and S1-S17 and AM1-AM8 as they are, reading "1h" for "4h".
  Nothing is re-chosen after seeing the 4h counts. Every A2 preflight is finished before the first run of M4.

**Preflight counts (filled after the seal only, S17 and AM7; each filled line is logged in section 8 as a deviation
foreseen before the count, 8.1.c):**

| Variant | Out-of-sample days | Active bars | Undefined bars | Round trips (estimated) | Position changes | Annual cost (%) | (b) | (c) |
|---|---|---|---|---|---|---|---|---|
| V1 `donchian_20_10` | 2160 | 12940 | 0 | 172 | 344 | 11.6259 | yes | yes |
| V2 `donchian_55_20` | 2160 | 12940 | 0 | 82 | 164 | 5.5426 | yes | yes |

- **Run status and route:** `run_status 'run' | route M4 | (b) fails: none | (c) fails: none`.
- **Preflight stamps (8.1.d):** start: 2026-12-16 01:57:29 UTC · end: 2026-12-16 01:57:52 UTC.
- **Pre-run commit and run commit of the preflight (8.1.b):** pre-run `82bd8047f09dea659b6b13f179fb8fee93cc6712`
  (the seal; the HEAD printed by the notebook); run `6ad58f770a17cc66c32c4c2bf8e5bf90c395aac3`.
- **N of AM2 that applies:** **54** (an F6.2 card runs: card 31, route M4; card 32 runs: route M4).

### Decision table (only if the card runs)

Written before running; computed with `verdict.verdict` from `verdict.criteria_from_report(rep,
sharpe_threshold=0.676, dsr_threshold=0.95, percentile_threshold=95, percentile_source="max of N, main")`. Evaluated
in this order:

| Outcome | Criterion |
|---|---|
| **Inconclusive** | the minimum sample fails in the run (protocol 4.3.b, I4, `rep.n5`): < 730 calendar days of test or < 30 round trips of the stitched strategy (the forced exit counts). Evaluated first. "Inconclusive" is not "refuted" and not "does not work". |
| **Confirmed** | all three at once, costs × 1, on the stitched out-of-sample strategy, on daily rows: **(i)** net annual Sharpe > **0.676** (1.645 × 0.411, SE = 1/√(2,160/365), as card 27); **(ii)** minimum DSR over V (a) and V (b) ≥ **0.95**, N = the directional counter after this card = **42**, plus 2 if an F6.2 card (card 31 or its 1h card) runs, plus 10 if card 32 runs (42 / 44 / 52 / 54; AM2, AM3; the same if the 1h card of F4.3 runs instead; floor: written "DSR ≤ x"); **(iii)** percentile ≥ **95** against the max of N random with N = 2 (the variants; main seed 33). No criterion (iv). |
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
- **Informative only:** SR₀ reference ≈ **0.908** (N 42), **0.915** (44), **0.942** (52), **0.948** (54) (SE 0.411; AM2;
  DERIVED, plan D14; the report's own SE governs (ii)); effective N; rolling 2-year walk-forward; walk-forward
  optimism; kill switch (30 %); Sharpe without the best year; net return per calendar year; largest fall inside a day
  (C19); costs × 3. Twins: not computed (AM5, section 4).
- **Phase label (plan D13):** `verdict.phase_label(run_status=verdict.RUN, verdict=v,
  **verdict.phase_label_inputs(rep, bars, n_final=N_final))` (`v` = the result of `verdict.verdict`), rules of
  `phase-5-plan.md` D10 unchanged, N_final = the directional counter after every plan A card that runs (4h and A2),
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
- **Cumulative counter before:** ≥ 40, plus 2 if an F6.2 card (card 31 or its 1h card) runs, plus 10 if card 32
  runs (40 / 42 / 50 / 52; AM2, AM3).
- **Cumulative counter after:** **≥ 42**, plus the same (42 / 44 / 52 / 54; with all three models run: 54); the N of
  the DSR, an upper bound.
- **Counter (protocol 5.2.e (a), I9):** directional BTC; same counter as the 1d cards.
- **Cumulative trials on the SAME dataset:** see `experiments/trial-counter.md` (≥ 40 after the notebook 12 row, AM2).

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
    n_trials_after=N_AFTER,                      # 42, + 2 if an F6.2 card runs, + 10 if card 32 runs (AM2)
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

> *Blocks hidden multiple testing. Every variant counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Pre-registered version (sections 0–5, seal `82bd804`): `donchian_20_10`, `donchian_55_20` | 2026-12-15 | plan D3, D3.1 | — |
| 1 | Run (single, attempt 1) | 2026-12-16 | M4 | 2 trials counted (results seen) |

- **Total variants tried (n):** 2 (2 variants), as planned in section 5b; directional counter after this card: **≥ 54**.

## 7. Results

> *Blocks cherry-picking: every question gets a figure, a sample size, and an honest source label.*

Every number is copied from the outputs saved in `notebooks/33_f43_breakouts_4h.ipynb` (run commit `8b62522`); none is computed
afterwards. Labels as protocol 9.b: backtest figures MEASURED; SE, DSR, effective N, optimism and random benchmarks
DERIVED; fees and the additional slippage of 0 ASSUMED.

### 7a. Run record

- **Run on:** 2026-12-16 (once, attempt 1), branch `feat/phase-6-m4-runs`.
- **Pre-run commit** (notebook without outputs, protocol 8.1.b; the code pin):
  `1bf3f5b3d3aa52e0cd9cdd5d31c9662f7e64f25d`. Its `src/`, `tests/` and `requirements.txt` are equal to the seal
  (`82bd8047f09dea659b6b13f179fb8fee93cc6712`); the notebook checked it before loading any data.
- **Run commit** (notebook with outputs): `8b625228b6f6878b121d4f682ddde74965eef028`.
- **Stamps (protocol 8.1.d, from the notebook output):** run started 2026-12-16 22:47:51 UTC, ended 2026-12-16 23:54:20 UTC;
  duration 3,989 s (1.11 h).
- **Interpreter:** python 3.13.7 of `.venv`, numpy 2.5.4, pandas 3.1.1.
- **Seeds and repetitions:** [33, 133, 233, 333, 433], main 33; 1,000 repetitions of the random benchmarks; block bootstrap with
  blocks of 20 days and 5,000 resamples.
- **Data:** 18,113 complete 4h bars, 2017-08-17 04:00 → 2025-11-30 20:00 UTC; 54 of 18,167 expected bars missing (not
  filled); 3,028 native 1d candles for benchmarks 1-2. The sha256 of every file matched section 3 and
  `assert_no_holdout(require_dev=True)` passed: development window only.

### 7b. Minimum sample, criteria and verdict

- **Minimum sample (evaluated first):** 2,160 calendar days of test (≥ 730: yes) and **82 real round trips** (≥ 30: yes;
  the forced exit counts). The verdict is not forced to "inconclusive".

**Criteria table** (costs × 1, stitched out-of-sample strategy, daily rows; margins in SE, without sign):

| Criterion | Threshold | Value | Margin (SE) | Passes | Sensitivities | `upper_bound_only` |
|---|---|---|---|---|---|---|
| (i) Sharpe > threshold | > 0.676 | 1.130727 | 1.126852 | **yes** | log returns: True, costs x2: True, bootstrap seed 33: True, bootstrap seed 133: True, bootstrap seed 233: True, bootstrap seed 333: True, bootstrap seed 433: True | False |
| (ii) DSR ≥ threshold | ≥ 0.95 (DSR ≤ 0.690, N = 54) | 0.690191 | 1.148463 | **no** | log returns: False, costs x2: False, V (a): True, V (b): False | False |
| (iii) percentile ≥ threshold | ≥ 95 (max of N = 2, seed 33, 1,000 reps) | 92.500000 | 0.174367 | **no** | log returns: False, seed 133: False, seed 233: False, seed 333: False, seed 433: False, costs x2: False | False |

- **Verdict:** `refuted, at threshold, mixed` (`outcome refuted | firmness at threshold | firm_by None | inconclusive reason None`).
- **Mixed (8.4.b, against buy & hold on native 1d bars):** yes (Sharpe difference +0.123741; final-balance difference -5,079.88 USDT).

- **Why "at threshold" (8.3.c):** no failing criterion both fails by ≥ 1 SE and keeps failing under every sensitivity:
  (ii) flips with V (a) and (iii) fails by less than 1 SE. Firmness describes the verdict "refuted"; it does not soften it.

### 7c. Phase label (plan D13, N_final = 54)

- `phase label: nothing (DSR ≤ 0.690, N = 54)`
- `inputs: n5_met = True, n_final = 54, dsr_min = 0.6901906184333022, pct_max_n = 14.899999999999999, sharpe_costs_x2 = 1.0510363664154965, sharpe_ex_best_year = 0.6714676355695037`

| Label | Condition | Met |
|---|---|---|
| pass | verdict is confirmed | no |
| pass | not mixed | no |
| pass | dsr_min ≥ 0.95 | no |
| indications | n5_met | yes |
| indications | dsr_min ≥ 0.80 | no |
| indications | pct_max_N ≥ 90 | no |
| indications | sharpe_costs_x2 > 0 | yes |
| indications | not mixed | no |
| indications | sharpe_ex_best_year > 0 | yes |

- In this card the N of the DSR and N_final are both 54.

### 7d. Base costs and costs × 2

| Row | Costs | Final balance (USDT) | CAGR (%) | Max drawdown (%) | Max drawdown (USDT) | Sharpe ± SE | Round trips | Costs (USDT) | Hit rate (%) | Exposure (%) | Label |
|---|---|---|---|---|---|---|---|---|---|---|---|
| strategy | × 1 | 7,514.67 | 40.61 | 52.97 | 2,907.17 | 1.131 ± 0.404 | 82 | 708.66 | 40.2 | 37.5 | MEASURED |
| buy & hold | × 1 | 12,594.54 | 53.43 | 76.63 | 7,184.31 | 1.007 ± 0.420 | 1 | 13.64 | 100.0 | 100.0 | MEASURED |
| SMA(20) fixed | × 1 | 4,149.00 | 27.18 | 66.80 | 3,910.76 | 0.782 ± 0.406 | 127 | 744.12 | 25.2 | 54.2 | MEASURED |
| random, same exposure (median of 1000) | × 1 | 2,219.83 | 14.43 | 57.64 | 1,497.34 | 0.548 ± 0.411 | 82.0 | 297.57 | 52.4 | 37.5 | DERIVED |
| strategy | × 2 | 6,377.93 | 36.77 | 55.57 | 2,974.90 | 1.051 ± 0.404 | 82 | 1,281.87 | 39.0 | 37.5 | MEASURED |
| buy & hold | × 2 | 12,569.34 | 53.38 | 76.63 | 7,177.14 | 1.006 ± 0.420 | 1 | 27.25 | 100.0 | 100.0 | MEASURED |
| SMA(20) fixed | × 2 | 3,218.27 | 21.84 | 69.35 | 3,866.06 | 0.679 ± 0.406 | 127 | 1,289.96 | 25.2 | 54.2 | MEASURED |
| random, same exposure (median of 1000) | × 2 | 1,884.04 | 11.30 | 59.36 | 1,482.75 | 0.474 ± 0.411 | 82.0 | 544.88 | 51.2 | 37.5 | DERIVED |

- Strategy Sharpe on log returns: 0.959 (× 1), 0.878 (× 2). DSR ≤ 0.616 at costs × 2; DSR ≤ 0.514 on log returns (N = 54).

### 7e. Informative items (card section 5; none of them changes the verdict or the label)

- **Costs × 3 (I8, informative only):** strategy at costs × 3: annual Sharpe 0.972; final balance 5,413.14 USDT.
- **Percentile against chance, random with the same exposure** (1,000 runs, seed 33): **96.5** at costs × 1 (median
  Sharpe 0.548); 96.4 at costs × 2 (median 0.474).
- **Percentile against the max of N random:** N = 2, seed 33: 92.5 (Sharpe at the threshold 1.201); N = 2, seed 133: 94.0 (Sharpe at the threshold 1.156); N = 2, seed 233: 92.4 (Sharpe at the threshold 1.199); N = 2, seed 333: 92.5 (Sharpe at the threshold 1.205); N = 2, seed 433: 92.8 (Sharpe at the threshold 1.185); N = 54, seed 33: 14.9 (Sharpe at the threshold 1.559).
- **Sharpe without the best year:** 0.671468 (best year 2020, net return 224.8%, dropped; 1,794 days left); 0.586 at costs × 2.
- **Kill switch at 30% below the running peak (sensitivity only, plan D9):** triggered on 2021-01-31 (equity 3,163.66 USDT, peak 4,557.64 USDT at 2021-01-08); exit 2021-02-02 at 33,517.09 (kill switch sale, caused by the switch); final 3,201.00 USDT against 7,514.67 USDT without the kill switch.
- **Walk-forward:** optimism main / rolling -0.083011 / 0.072572; rolling 2 years, out-of-sample Sharpe 1.038612.
- **SR₀ reference** (N = 54; DERIVED, plan D14): 0.948; the report's SR₀ × √365 with V (a) / V (b): 0.101170 / 0.930415.
- **Effective N:** 1.2524186703995008 against the counter N = 54 (the DSR uses the counter, 5.3.g).
- **Largest fall inside a day (C19):** 53.50% = 2,970.29 USDT.

Net return per calendar year, % (costs × 1):

| Year | Strategy | Buy & hold |
|---|---|---|
| 2020 | 224.8 | 301.6 |
| 2021 | 7.7 | 59.8 |
| 2022 | -26.2 | -64.2 |
| 2023 | 60.4 | 155.6 |
| 2024 | 70.7 | 121.3 |
| 2025 | 6.4 | -3.1 |

Per fold, main walk-forward (expanding):

| Fold | Test | Training window | Chosen variant | Sharpe in sample | Sharpe OOS of the fold |
|---|---|---|---|---|---|
| 1 | 2020-01-01 → 2020-12-31 | 2018-01-01 → 2019-12-30 | donchian_55_20 | 0.770 | 2.936 |
| 2 | 2021-01-01 → 2021-12-31 | 2018-01-01 → 2020-12-30 | donchian_55_20 | 1.435 | 0.402 |
| 3 | 2022-01-01 → 2022-12-31 | 2018-01-01 → 2021-12-30 | donchian_55_20 | 1.163 | -1.124 |
| 4 | 2023-01-01 → 2023-12-31 | 2018-01-01 → 2022-12-30 | donchian_55_20 | 0.874 | 1.836 |
| 5 | 2024-01-01 → 2024-12-31 | 2018-01-01 → 2023-12-30 | donchian_55_20 | 0.977 | 1.700 |
| 6 | 2025-01-01 → 2025-11-30 | 2018-01-01 → 2024-12-30 | donchian_55_20 | 1.068 | 0.434 |

Per fold, rolling walk-forward (2 years):

| Fold | Test | Training window | Chosen variant | Sharpe in sample | Sharpe OOS of the fold |
|---|---|---|---|---|---|
| 1 | 2020-01-01 → 2020-12-31 | 2018-01-01 → 2019-12-30 | donchian_55_20 | 0.770 | 2.936 |
| 2 | 2021-01-01 → 2021-12-31 | 2019-01-01 → 2020-12-30 | donchian_55_20 | 2.008 | 0.402 |
| 3 | 2022-01-01 → 2022-12-31 | 2020-01-01 → 2021-12-30 | donchian_20_10 | 1.610 | -1.476 |
| 4 | 2023-01-01 → 2023-12-31 | 2021-01-01 → 2022-12-30 | donchian_20_10 | -0.022 | 2.167 |
| 5 | 2024-01-01 → 2024-12-31 | 2022-01-01 → 2023-12-30 | donchian_20_10 | 0.457 | 1.507 |
| 6 | 2025-01-01 → 2025-11-30 | 2023-01-01 → 2024-12-30 | donchian_20_10 | 1.844 | 0.192 |

Each variant out of sample without selection (costs × 1):

| Variant | Sharpe OOS (annual) | Sharpe OOS (daily) |
|---|---|---|
| donchian_20_10 | 1.069 | 0.056 |
| donchian_55_20 | 1.131 | 0.059 |

- Twins: not computed (AM5, card section 4).

### 7f. Bias checks

- [x] No look-ahead: `backtest.assert_causal` runs inside `build_search_report` on dates of every fold and stops the run if
  it fails; the run finished. The channels read only earlier bars (section 4).
- [ ] No survivorship bias: not ruled out. BTC is studied because it survived; buy & hold carries the same bias.
- [x] Costs as section 4: fees, spread and impact at × 1 and × 2; additional slippage 0 is ASSUMED; no funding (spot).
- [x] Variants counted: 2 trials; DSR with N = 54 (the cumulative counter after this card, a floor: "DSR ≤ x").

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
| §4 Twins, §5 informative list | the twins agreement is not computed (it was informative, no Phase 6 rule defines it on 4h, and SMA(20 bars) at 4h was already seen); the wrong citation "plan D13" goes away | H7 / AM5 |
| §5 S6 | "before printing any count" made precise (any round trip, position change, cost or gate) and what is done after a stop | H10 / AM6 |
| §5 route | the A2 card: its place in the D3 order and its design (mechanical 1h conversion) | H4 / AM3 |
| §5 (ii), informative SR₀, §5b, §5c | counter before ≥ 40 + … (was ≥ 33 + …); N of the DSR 42 / 44 / 52 / 54 (was 35 / 37 / 45 / 47), "if an F6.2 card runs" (31 or its 1h card); SR₀ 0.908 / 0.915 / 0.942 / 0.948 (was 0.878 / 0.887 / 0.919 / 0.926); `N_AFTER` comment | H2 / AM2, H4 / AM3 |

### 8.1 Lines filled after the seal (foreseen deviations, AM7, protocol 8.1.c; 0 trials)

After the single preflight run (notebook `notebooks/31_33_phase6_preflight.ipynb`, run commit `6ad58f7`,
seal `82bd804`), only the lines that AM7 lists were filled, with the numbers copied as the notebook printed
them, plus Status and Related notebook(s). Each was foreseen before the count. Nothing else in sections 0-5
changed: no window, variant, parameter, threshold, seed, gate or criterion.

| Line | Filled with |
|---|---|
| Status (header) | "sealed; gates (b) and (c) passed; run pending (M4)" |
| Related notebook(s) (header) | the preflight run (date and commit) |
| Count table (§5) | V1 `donchian_20_10`: 2160 / 12940 / 0 / 172 / 344 / 11.6259 / yes / yes; V2 `donchian_55_20`: 2160 / 12940 / 0 / 82 / 164 / 5.5426 / yes / yes |
| Run status and route (§5) | run_status 'run', route M4, (b) fails: none, (c) fails: none (as printed, with "\|" between them) |
| Preflight stamps (§5, 8.1.d) | start: 2026-12-16 01:57:29 UTC · end: 2026-12-16 01:57:52 UTC |
| Pre-run commit and run commit (§5, 8.1.b) | pre-run `82bd804` (the seal; HEAD printed by the notebook), run `6ad58f7` |
| N of AM2 that applies (§5) | **54** (an F6.2 card runs: card 31, route M4; card 32 runs: route M4) |

### 8.2 Run of M4 (2026-12-16; +0 trials beyond those planned in section 5b)

No deviation from any rule, variant, parameter, threshold, window, seed, cost or counter of sections 0-5.

| What | When and why | Effect on result |
|---|---|---|
| Procedural decisions T1-T12 (`experiments/runs-decisions-f6.md`, commit `ceddfe5`) and T13-T16 (`experiments/runs-decisions-2-f6.md`, commit `9a2978f`) | Both written before any run of cards 31-33 and before any of their returns was seen; they fill gaps of procedure | None: no rule of the card changes |
| Reviewer R4 (`experiments/review-runs-f6.md`) on the notebooks, the launcher and T1-T12 | Before the run; its findings were applied before the pre-run commit `1bf3f5b` (code, display, T13-T16), except 9 (an instruction to the owner) and 10 (no change needed) | None: display and launcher only |
| `n_reps` is passed explicitly to `verdict.phase_label_inputs` (1,000), and the one-line label call of section 5 is split in two (`phase_label_inputs`, then `phase_label`) | T3 and T11, before the run; the value is the same as the default, and the split lets the notebook show the inputs if the label cannot be computed. | None: same functions, same values |
| The notebook also prints the full report of the search, marked informative only | Planned before the run; T16 adds the line that explains the two values of N | None on the verdict or the label |
| "Key takeaways" in section 9 and not in the notebook | A new cell after the run would break protocol 8.1.b; as card 26 | None |

- **Repeated or interrupted runs:** none. One attempt, finished; T6 and T7 were not used.

## 9. Conclusion

> *Blocks recency and narrative bias: the verdict is judged against section 5 only, not against how the results feel.*

- **Verdict:** refuted · **Firmness:** at threshold · **Mixed:** yes · **Phase label:** "nothing" (DSR ≤ 0.690, N = 54).
- **Reading against section 5:** the sample is sufficient (2,160 days, 82 round trips), so this is a graded result. (i) is
  met; (ii) and (iii) are not, and "confirmed" needs all three.
- **Mixed (8.4.b):** better Sharpe than buy & hold (1.131 against 1.007) and a lower final balance (7,514.67 against
  12,594.54 USDT).
- **Label:** three conditions of "indications" fail: the DSR (0.690, needs ≥ 0.80), the percentile against the max of 54
  random (14.9, needs ≥ 90) and "not mixed".
- **What "nothing" means:** the result could not be told apart from luck well enough. It does not mean "does not work".
- **Scope:** a 4h result neither confirms nor contradicts the 1d one (card 27 was not run — N5 by design).
- **Multiple testing:** 2 trials here; DSR with the cumulative counter, N = 54 for both the verdict and the label.
- **Not evidence of edge; no outcome authorizes real money.**
- **Layers F7.3 / F7.2:** not run — condition not met (T12: they open only with a "pass").
- **Next step:** none for this card: no other channel length or window. The route goes on to plan B (M5).

### Key takeaways

- **One criterion of three is met:** Sharpe 1.130727 (> 0.676); DSR ≤ 0.690 (needs ≥ 0.95) and percentile 92.5 against the
  max of 2 random (needs ≥ 95) are not.
- **Smaller fall, less money:** maximum drawdown 52.97% (2,907.17 USDT) against 76.63% (7,184.31 USDT) for buy & hold, with
  an exposure of 37.5% and 5,079.88 USDT less at the end.
- **One year carries much of it:** 2020 returned 224.8%; without it the Sharpe is 0.671 over 1,794 days.
- **The DSR depends on the variance used:** 0.995 with V (a) and 0.690 with V (b), both with N = 54; the protocol takes the
  lower one.
