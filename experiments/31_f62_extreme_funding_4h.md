Follows docs/evaluation-protocol.md v1.2 — complete its checklist.
# Experiment 31: F6.2-4h · Extreme negative funding as a contrarian spot signal, 4h bars

<!--
Phase 6 plan A card (plan D3, D3.1). The 4h conversion of card 25 (`experiments/25_f62_extreme_funding.md`, sealed
748e45d): same variants, same numbers (now in bars), same out-of-sample start, `train_start`, folds, costs, sizing and
criteria. Decisions: `experiments/cards-decisions-f6.md` (S1-S17) and `experiments/phase-6-amendment-1.md` (AM1-AM8,
which wins where they differ).
Order (S17): code and tests -> sections 0-5 of this card -> preflight notebook without outputs -> reviewer R3 ->
corrections -> seal -> preflight run. Section 5 is sealed with every criterion, the gate rules and empty places for
the preflight. After the run only the lines of section 5 listed in AM7 are filled (the count table, the
missing-funding counts, the run status and route, the start and end stamps of the preflight, its pre-run and run
commits, and which N of AM2 applies; protocol 4.3.b). Each of them is logged in section 8 as a deviation foreseen
before the count (8.1.c); this does not widen the list of allowed changes. The seal commit is the pre-registration
commit of protocol 8.1.c; after it nothing else in sections 0-5 changes, except the header's Status and Related
notebook(s). Sections 6-9 are written after the seal.
-->

## 0. Header

- **Experiment ID:** 31
- **Title:** F6.2-4h · Extreme negative funding as a contrarian spot signal, 4h bars
- **Date created:** 2026-12-15
- **Status:** sealed; gates (b) and (c) passed; run pending (M4)
- **Related notebook(s):** `notebooks/31_33_phase6_preflight.ipynb` (preflight, counts only; run once on
  2026-12-16 01:57 UTC, commit `6ad58f7`); run notebook: M4 (pending)
- **Branch / PR:** `feat/phase-6-m3-cards`
- **Converted from:** card 25 (F6.2, 1d; not run — N5 by design, preflight 28 / 13 round trips)
- **Governed by** (Git blob sha256, `git show HEAD:<file> | sha256sum`, AM8): `docs/evaluation-protocol.md` v1.2
  (`1b1a6c64be491ce3902849d3eb7eb9089db48682bd1f61e166c369c68e2f808d`); `experiments/phase-6-plan.md`
  (`61a5706bb7d11e88e7ed588eb04b8fe56d07d681085942fe00e41e9fbb6a7149`); `experiments/intraday-code-decisions-f6.md`,
  C1-C20 (`b13e22d5af14a52ebb63afa5a53e8f922c173d47f59d2bd45af7f019c41ca5af`); `experiments/cards-decisions-f6.md`,
  S1-S17 (`1da82de80e6a89e144dd3778ab22c9efc5546430abd6d142aecdf15b1a1a8ca9`); `experiments/phase-6-amendment-1.md`,
  AM1-AM8, plan version 1.1 (`9c6093f716aa9b78a2fba1a58cb65507f47fbd7b841ee3c11ce6f92530abd042`). The amendment wins
  over the plan and S1-S17 where they differ. If this card differs from them, they win.

## 1. Hypothesis and economic rationale

> *Blocks HARKing (Hypothesizing After the Results are Known): the claim is fixed before the data speaks.*

- **Claim:** after a 4h bar at whose close the funding of the last 24 hours (the sum of the last 3 funding prints) is
  extremely negative relative to its own past (at or below the 10th percentile of the earlier bars), holding BTC spot
  for the next **40 hours** (H = 10 bars) or **5 days** (H = 30 bars) earns more than chance, net of costs × 2, out of
  sample. Testable form: the decision table of section 5.
- **Why the edge would exist:** crowded positions are fragile; very negative funding means leveraged shorts pay to
  stay short, and their forced covering (liquidations, squeezes) pushes the price up within hours to days. Who loses:
  late leveraged shorts (model catalog, F6.2).
- **The horizon changes with the bar (plan D3.1).** Keeping the same numbers in bars is a conversion rule, not an
  economic claim: H 10 / 30 days at 1d (card 25) become 40 h / 5 days here, and the 180-day history minimum becomes
  180 bars = 30 days. The claim above is written for these new horizons; it does not say that the 1d horizons were
  wrong.

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 0-5 written on 2026-12-15, in this order (S17):** after the code and its tests on invented data
  (`src/phase6_preflight.py`, `bar_size` in `src/f81_ridge.py`; commit `d97334c` of this branch), and
  **before** any signal, count or result of this card was computed on 4h market data (AM1). Nothing in sections
  1-5 was chosen after seeing such a number. Corrected after reviewer R3 on 2026-12-15 (section 8), still before the
  seal and before any such number.
- **What was already seen (disclosure):** the 1d preflight counts of card 25 (28 / 13 round trips, card not run) and
  of card 27 (30 / 16); the 1d run of card 26 (22 round trips, inconclusive (N5), Sharpe 1.169, realised switching
  rate about 0.14); the calendar arithmetic in the header of `experiments/cards-decisions-f6.md` (F8.1-4h: 1,851
  scheduled decisions, about 231 round trips, 15.6 % per year); the metadata of the 4h audit (M1, notebook 27: first
  complete 4h bar 2017-08-17 04:00 UTC, 54 missing 4h bars of 18,167, longest gap 36 h, gate (a) passed); and the
  metadata of the funding file (timestamps and print counts, notebooks 20 and 25). **Also seen before Phase 6 (AM1,
  which corrects the header of the plan and protocol section 12: they say that only metadata had been seen):**
  notebook 12 (Phase 1) evaluated a long/flat rule, close above the SMA of 20 bars, on BTC spot and perpetual at 1h,
  4h, 1d and 1w, with returns, drawdowns, turnover (123 round trips per year at 4h), costs, break-even and a random
  benchmark, spot 2018-01-08 → 2026-11-16 and perpetual 2020-01-27 → 2026-11-16 (both reach into the seen block), and
  printed the incomplete and empty 4h bars (38 and 16, the 54 of gate (a), before its thresholds were written);
  notebooks 09, 15 and 16 printed BTC hourly returns and their statistics; notebooks 05, 12 and 16 printed values and
  statistics of BTC funding, the input of this card. (ETH hourly returns, notebooks 09, 15 and 16, and ETH daily
  prices, notebook 01, were also seen; this card does not use ETH.) So the choice of 4h bars was not blind: a simple
  trend rule was known to turn over much more at 4h. No signal, count or result of **this card** on 4h market data had
  been computed. No threshold, variant, window or gate changes because of this disclosure.
- **Order of the cards:** cards 31, 32 and 33 are written and sealed together (plan route step 3).

## 3. Data

> *Blocks data snooping: the out-of-sample window is fixed now, so it cannot be moved to where results look good.*

- **Source / exchange / symbols / quote currency:** trades on Binance spot BTC/USDT, **4h bars built from Binance spot
  1h klines** (plan D1.1) with `long_flat.resample_bars(h1, "4h")` then `intraday.drop_incomplete_bars(bars, "4h")`:
  a 4h bar with a missing hour is a **missing bar** (no decision at it; the held position continues to the next
  existing open, C6). The signal reads Binance USDⓈ-M BTCUSDT perpetual funding (8-hourly prints). USDT not treated as
  USD.
- **Files (S16, decisions file section 2; the sha256 of a data file is that of its bytes on disk, as the notebook
  checks it; any row outside the window stops the notebook):**

| Use | File | sha256 |
|---|---|---|
| 1h spot klines → 4h bars | `data/27_phase6_m1_audit_4h/binance_BTCUSDT_1h_dev_20170817_20251130_last.parquet` | `f84a0ccc3d85094f2321b50ecaad338dfcb9e054c6a65316c17ea7104643989e` |
| Funding prints | `data/16_btc_statistical_tour/binanceusdm_BTCUSDT_2019-09-08_2025-11-30_funding.parquet` | `ca0157f6e20a194de6a9938404bd9afe59eb367c135906711bf78ca46e6d0a3b` (computed on 2026-12-15 from the bytes of the file on the owner's disk, without opening it as data, M3 report 1; the cache used by the preflight of card 25; AM8) |
| Native 1d candles, benchmarks 1-2, in M4 only (I6, C7) | `data/16_btc_statistical_tour/binance_BTCUSDT_1d_2017-08-17_2025-11-30_last.parquet` | `73e802e2cf52a535d96fd56f63845a5b4abb956d358b675ba79e49b1e2009520` (printed by notebook 27, M1) |

- **Frequency and window (UTC):** 4h bars; section 3b.
- **Known data issues:** 54 missing 4h bars of 18,167 expected (0.30 %), longest run 9 bars (36 h) from 2018-02-08
  (MEASURED, M1); missing bars are not filled. Funding prints carry millisecond offsets, absorbed by rounding to the
  minute; 2019-09-10 has 2 prints (card 25). A missing print makes the funding of the bars that need it NaN (S7).
- **In-sample:** walk-forward (below); the only choice made in sample is which of the 2 variants trades each fold.
- **Out-of-sample (final test = the holdout, protocol section 10):** not touched in this experiment.
- **Validation inside in-sample:** walk-forward, annual calendar folds `[YYYY-01-01, YYYY+1-01-01)` from 2021-01-01
  (5 folds), the last one `[2025-01-01, 2025-12-01)`; expanding training window from `train_start` (main), rolling 2
  years (sensitivity, protocol 4.1.d). In each fold the variant with the highest in-sample net annual Sharpe (costs
  × 1), **computed on calendar-day rows** (I3, C1), is chosen; exact tie → the first variant in the declared order;
  σ = 0 → not eligible (docs/backtester.md §3.4). The in-sample cuts are the same calendar dates as at 1d (C9).

### 3b. Exact dates

> *Blocks window shopping: the exact days are fixed before the run.*

- **Start (UTC):** 2021-01-01 00:00 (first out-of-sample day)
- **End (UTC):** 2025-11-30 00:00 (the bar that opens at `end` gives only the last price; the 4h bars from 04:00 to
  20:00 of 2025-11-30 are not used, C2)
- **Number of days:** 1,794 (calendar days)
- **`train_start`:** 2020-04-01 (after the warm-up below)
- **First bar passed to the rule:** 2017-08-17 04:00 UTC, the first **complete** 4h bar of the development file (S12;
  MEASURED in M1). The notebook checks it.
- **Warm-up:** the funding of a bar is defined once the 3 prints before its close exist (from the bar that opens
  2019-09-11 00:00 if the first full day of prints is 2019-09-10 08:00 / 16:00 and 2019-09-11 00:00); the percentile
  needs 180 earlier bars with a defined value (180 bars = 30 days), so the first defined signal is around the close of
  the bar that opens 2019-10-11 00:00 (DERIVED, if no print or bar is missing; the preflight shows whether any
  executed position in the window is undefined, S6).
- **Non-candle inputs (protocol 1.2.c, I7, C12):** `funding_3_prints` = `features.bar_funding_signal(rates,
  bars.index, "4h")`: at each bar, the sum of the 3 prints scheduled last (00:00, 08:00, 16:00 UTC) **strictly before
  the bar's close**; NaN if any of the 3 is missing (no filling). Joined with
  `features.join_non_candle(bars, series, "funding_3_prints", bar_size="4h")` after `assert_no_holdout(series,
  require_dev=True)` (exact-time join, no filling). **Timestamp convention (I7, C12):** a print at τ is used only by
  bars that close strictly after τ, so the bar that opens at 00:00 (closes 04:00) already uses that day's 00:00 print.
  (The wording of card 25, "the funding of day t is known at the close of day t", is a 1d statement and is not
  copied.) Window of the series: 2019-09-08 → 2025-11-30.
- **Missing funding (S7):** reported with `features.missing_value_counts` (before the first value / in the middle /
  after the last value) over the whole series and over the out-of-sample window.
- **The account starts in cash, with no position, at the start.**
- **Not the holdout:** "Development window only; the holdout (from 2026-12-01) and the seen block (2025-12-01 →
  2026-11-30) are not touched." Only the files above (S16), none with a row on or after 2025-12-01.

## 4. Method

> *Blocks tuning after the fact: every parameter is written down before the first run.*

- **Rule:** buy spot after a 4h bar with extreme-negative trailing funding and hold for H bars; otherwise flat.
- **Exact variant** (`src/phase5_signals.f62_signal`, unchanged; decisions P8 converted by D3.1):
  - p_t = `features.expanding_percentile(funding_3_prints, min_periods=180)`: 100 × the share of the earlier bars
    (s < t) with a defined value strictly below funding_3_prints_t; NaN if funding_3_prints_t is NaN or fewer than 180
    earlier defined values.
  - trigger_t = (p_t ≤ 10); a NaN p_t is no trigger.
  - signal_t = 1 if a trigger happened at any close in the last H bars [t − H + 1, t] (existing bars, D1.1), else 0;
    NaN before the first defined p_t.
  - Call: `ps.f62_signal(bars, q=10, hold=H, min_periods=180, col="funding_3_prints")`.
  - **Variants (declared order):** V1 `f62_h10` (H = 10 bars = 40 h), V2 `f62_h30` (H = 30 bars = 5 days). q = 10 and
    `min_periods` = 180 bars fixed (ASSUMED in card 25; same numbers, D3.1).
  - Any other definition (another q, H, `min_periods`, a rolling percentile, another funding feature, filling NaN) =
    another trial (+1).
- **Percentile domain (S8):** per 4h bar, as the code does. The 3-print sum changes every 8 hours, so each value
  repeats on 2 bars and enters the history twice; `min_periods` 180 bars = 30 days of history. Declared, not changed.
- **NaN funding (S7):** never filled and never read as 0. A bar with NaN funding gives no new trigger, does not enter
  the percentile history and does not count for `min_periods`. An open position continues until H bars have passed
  since the last trigger.
- **Rules with memory / state:** none (stateless given p); `expanding_percentile` reads only the past.
- **Decision points (I10, S13):** the rule decides at every bar: `decision_points=intraday.EVERY_BAR`.
- **Timing:** signal computed at the close of bar t; executed at the open of the next existing bar (protocol 2.1.e,
  C6).
- **Execution convention:** the engine of card 24 section 4 on 4h bars (`backtest.run` / `run_positions` with
  `bar_size="4h"`, via `report.build_search_report`): decide at the close of a bar, trade and value open to open,
  costs only when the exposure changes, `close_at_end` sells at the end, capital 1,000 USDT, f = 1. Equity is read
  once per calendar day at 00:00 UTC (the first existing open of the day; C1) and every metric uses those daily rows
  (I3). Reviewer R3 checks the file:line references against HEAD.
- **Costs** (spot, as card 25): fees taker 0.10 % per side, Binance VIP 0, no BNB discount (ASSUMED,
  `costs.FEE_SOURCE`); spread + impact `costs.spread_impact_bps` (source in `costs.cost_components()`); additional
  slippage 0 (ASSUMED; intraday spread may be larger than measured, plan D6); funding not applicable (spot). **Costs
  × 2** = every part doubled (protocol 2.3.a); the selection stays at × 1. **Costs × 3:** informative only (I8, C15).
- **Sizing:** all in (f = 1), long/flat.
- **Risk controls:** kill switch at 30 % below the running peak, **sensitivity only**, evaluated on the daily rows
  (C16, KS1): no verdict, DSR or label.
- **Benchmarks (I6):** buy & hold and fixed SMA(20) on the **native 1d bars** (`daily_bars`, same daily dates, C7);
  random with the same exposure and max of N random shuffle the strategy's spells **in 4h bars** (C8); all in
  `build_search_report`. "Mixed" against buy & hold (8.4.b).
- **Bias checks planned:** `backtest.assert_causal` on every rule, inside `build_search_report`: first / middle / last
  bar of each fold plus a bar that does not open at 00:00 UTC (I10, C10); the preflight also checks it on fixed dates
  including a bar off midnight. Percentile past-only (no whole-sample percentile); `join_non_candle` holdout check;
  the rule reads funding only from the `funding_3_prints` column of `bars` (R3 checks the closure limit by reading
  the rule); Deflated Sharpe with N = the directional counter after this card (floor).
- **Counter (protocol 5.2.e (a), I9):** directional BTC (Binance BTCUSDT spot, development; the bar size is not part
  of the dataset): the P&L comes from the BTC price, whatever the signal reads.

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample.*

### Gates before any run (plan section 4, D5, D12; S1-S6)

The preflight (`notebooks/31_33_phase6_preflight.ipynb`, counts only) computes, **per variant**, from the signal's
positions only (`phase5_signals.preflight_counts` on `[2021-01-01, 2025-11-30)`; on 4h `n_active` and `nan_days`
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
- **A2 card (AM3):** if this card goes to A2, its 1h card takes this card's place in the D3 order (F6.2, F8.1, F4.3);
  for each model at most one card runs, 4h or 1h. The 1h card is the mechanical conversion of this card: the same
  numbers in bars (D3.1) and S1-S17 and AM1-AM8 as they are, reading "1h" for "4h"; the percentile stays per bar (each
  funding sum then repeats on 8 bars) and `min_periods` stays 180 bars (7.5 days). Nothing is re-chosen after seeing
  the 4h counts. Every A2 preflight is finished before the first run of M4.

**Preflight counts (filled after the seal only, S17 and AM7; each filled line is logged in section 8 as a deviation
foreseen before the count, 8.1.c):**

| Variant | Out-of-sample days | Active bars | Undefined bars | Round trips (estimated) | Position changes | Annual cost (%) | (b) | (c) |
|---|---|---|---|---|---|---|---|---|
| V1 `f62_h10` | 1794 | 10755 | 0 | 67 | 134 | 5.4526 | yes | yes |
| V2 `f62_h30` | 1794 | 10755 | 0 | 43 | 86 | 3.4994 | yes | yes |

- Funding bars without a value (S7), whole series / window `[2021-01-01, 2025-11-30)`: whole series: before 4497,
  middle 0, after 0; window: before 0, middle 0, after 0.
- **Run status and route:** `run_status 'run' | route M4 | (b) fails: none | (c) fails: none`.
- **Preflight stamps (8.1.d):** start: 2026-12-16 01:57:29 UTC · end: 2026-12-16 01:57:52 UTC.
- **Pre-run commit and run commit of the preflight (8.1.b):** pre-run `82bd8047f09dea659b6b13f179fb8fee93cc6712`
  (the seal; the HEAD printed by the notebook); run `6ad58f770a17cc66c32c4c2bf8e5bf90c395aac3`.
- **N of AM2 that applies:** **42** (route M4; card 31 is the first plan A card in the D3 order).

### Decision table (only if the card runs)

Written before running; computed with `verdict.verdict` from `verdict.criteria_from_report(rep,
sharpe_threshold=0.742, dsr_threshold=0.95, percentile_threshold=95, percentile_source="max of N, main")`. Evaluated
in this order:

| Outcome | Criterion |
|---|---|
| **Inconclusive** | the minimum sample fails in the run (protocol 4.3.b, I4, `rep.n5`): < 730 calendar days of test or < 30 round trips of the stitched strategy (the forced exit counts). Evaluated first. "Inconclusive" is not "refuted" and not "does not work". |
| **Confirmed** | all three at once, costs × 1, on the stitched out-of-sample strategy, on daily rows: **(i)** net annual Sharpe > **0.742** (1.645 × 0.451, SE = 1/√(1,794/365), as card 25); **(ii)** minimum DSR over V (a) and V (b) ≥ **0.95**, N = the directional counter after this card = **42** (AM2; the same if the 1h card of F6.2 runs instead, AM3; floor: written "DSR ≤ x"); **(iii)** percentile ≥ **95** against the max of N random with N = 2 (the variants; main seed 31). No criterion (iv). |
| **Refuted** | any other case with the minimum sample met. |

- **Walk-forward vs preflight (decisions file section 3):** the walk-forward picks one variant per fold, so the run's
  real round trips can differ from the counts per variant. If the run gets fewer than 30: "inconclusive (N5)", label
  "not evaluable", and its 2 trials still count.
- **Costs × 2** enter through firmness (protocol 2.3.b): a "confirmed" at × 1 that fails at × 2 is "confirmed, at
  threshold". **Costs × 3:** informative only (I8), never an input of the verdict or the label.
- **Firmness (protocol 8.3.c):** from `verdict()`. With the floor counter, (ii) is `upper_bound_only` when it passes
  (TX3), so a "confirmed" here can only be "at threshold". Sensitivities: everything `criteria_from_report` builds
  (log returns, costs × 2, seeds 131-431, bootstrap version of (i) with 20-day blocks, V (a), V (b)). An undefined
  sensitivity never helps firmness.
- **Mixed (8.4.b):** against buy & hold (native 1d bars, I6); shown next to any outcome.
- **Informative only:** SR₀ reference ≈ **0.996** (N 42, SE 0.451; AM2; DERIVED, plan D14; the report's own SE governs
  (ii)); effective N; rolling 2-year walk-forward; walk-forward optimism; kill switch (30 %); Sharpe without the best
  year; net return per calendar year; largest fall inside a day (C19); costs × 3.
- **Phase label (plan D13):** `verdict.phase_label(run_status=verdict.RUN, verdict=v,
  **verdict.phase_label_inputs(rep, bars, n_final=N_final))` (`v` = the result of `verdict.verdict`) with the rules of
  `phase-5-plan.md` D10 unchanged, N_final = the directional counter after every plan A card that runs (4h and A2),
  before layers. **Every outcome is labelled "not evidence of edge"; no outcome authorizes real money.**

### 5a. Pre-fixed outcomes and tolerance

- **Pre-fixed outcomes (closed list):** not run — N5 by design (→ A2); not run — cost gate (→ out of plan A); run:
  inconclusive (N5); confirmed (at threshold); refuted (firm or at threshold); each run outcome with the "mixed" flag
  and its phase label (pass / indications / nothing / not evaluable). Nothing is decided after seeing the results.
- **Tolerance:** not applicable (no known answer).
- **Source of 0.742:** 1.645 × 0.451, with 0.451 = 1/√(1,794/365) (card 25, decisions P8).

## 5b. Trials

> *Blocks selection bias: count the tries BEFORE running.*

- **Written on:** 2026-12-15 *(before the preflight and before any run)*
- **Unit:** trial = one variant evaluated once; trades = round trips (the forced exit counts) and position changes.
- **N (this experiment):** **2** if it runs (`f62_h10`, `f62_h30`); **0** if not run (S15).
- **Selection criterion:** in each fold, the highest in-sample net annual Sharpe (costs × 1, daily rows).
- **Cumulative counter before:** ≥ 40 (directional, Binance BTCUSDT spot, development; protocol v1.2 and the 7
  trials of notebook 12 included, AM2).
- **Cumulative counter after:** **≥ 42** if it runs (the N of the DSR; the DSR is an upper bound); ≥ 40 if not
  (AM2).
- **Counter (protocol 5.2.e (a), I9):** directional BTC; same counter as the 1d cards.
- **Cumulative trials on the SAME dataset:** see `experiments/trial-counter.md` (≥ 40 after the notebook 12 row, AM2).
  Card 31 is the first of plan A (plan D3 order).

## 5c. Seeds and report settings

- **Seeds:** main = 31; sensitivity = 131, 231, 331, 431 (decisions file section 3).
- **Report settings (M4, only if the card runs; signatures checked against the code of `d97334c`):**

```python
from src import intraday, report
from src import phase5_signals as ps
from src.search import Variant

variants = [Variant(f"f62_h{h}", rule=lambda b, h=h: ps.f62_signal(b, q=10, hold=h, min_periods=180,
                                                                  col="funding_3_prints"),
                    decision_points=intraday.EVERY_BAR)
            for h in (10, 30)]
rep = report.build_search_report(
    bars, variants,
    test_periods=[("2021-01-01", "2022-01-01"), ("2022-01-01", "2023-01-01"), ("2023-01-01", "2024-01-01"),
                  ("2024-01-01", "2025-01-01"), ("2025-01-01", "2025-12-01")],
    train_start="2020-04-01", seeds=[31, 131, 231, 331, 431], n_trials_after=42, counter_is_floor=True,
    purge_days=21, rolling_years=2, sharpe_threshold=0.742, dsr_threshold=0.95, percentile_threshold=95,
    n_reps=1000, bar_size="4h", daily_bars=daily_bars)
```

  `bars` = the 4h bars of section 3 (complete bars only) with the `funding_3_prints` column; `daily_bars` = the native
  1d candles of section 3. No refit, so no label horizon; the purge is the default 21 days and is not used by fixed
  rules. The decision points are declared on each `Variant` (`build_search_report` has no `decision_points`
  argument).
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
| §3 Files, funding | where the funding sha256 comes from | H9 / AM8 |
| §5 S6 | "before printing any count" made precise (any round trip, position change, cost or gate) and what is done after a stop | H10 / AM6 |
| §5 route | the A2 card: its place in the D3 order and its design (mechanical 1h conversion) | H4 / AM3 |
| §5 (ii), informative SR₀, §5b, §5c | counter before ≥ 40 (was ≥ 33); N of the DSR 42 (was 35); SR₀ 0.996 (was 0.964); `n_trials_after=42` | H2 / AM2 |

### 8.1 Lines filled after the seal (foreseen deviations, AM7, protocol 8.1.c; 0 trials)

After the single preflight run (notebook `notebooks/31_33_phase6_preflight.ipynb`, run commit `6ad58f7`,
seal `82bd804`), only the lines that AM7 lists were filled, with the numbers copied as the notebook printed
them, plus Status and Related notebook(s). Each was foreseen before the count. Nothing else in sections 0-5
changed: no window, variant, parameter, threshold, seed, gate or criterion.

| Line | Filled with |
|---|---|
| Status (header) | "sealed; gates (b) and (c) passed; run pending (M4)" |
| Related notebook(s) (header) | the preflight run (date and commit) |
| Count table (§5) | V1 `f62_h10`: 1794 / 10755 / 0 / 67 / 134 / 5.4526 / yes / yes; V2 `f62_h30`: 1794 / 10755 / 0 / 43 / 86 / 3.4994 / yes / yes |
| Missing funding (§5, S7) | whole series: before 4497, middle 0, after 0; window: before 0, middle 0, after 0 |
| Run status and route (§5) | run_status 'run', route M4, (b) fails: none, (c) fails: none (as printed, with "\|" between them) |
| Preflight stamps (§5, 8.1.d) | start: 2026-12-16 01:57:29 UTC · end: 2026-12-16 01:57:52 UTC |
| Pre-run commit and run commit (§5, 8.1.b) | pre-run `82bd804` (the seal; HEAD printed by the notebook), run `6ad58f7` |
| N of AM2 that applies (§5) | **42** (route M4; card 31 is the first plan A card in the D3 order) |

## 9. Conclusion
