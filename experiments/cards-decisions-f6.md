# Phase 6, plan A cards and preflight: design decisions (M3)

> **Status:** fixed on 2026-12-15 (Phase 6, chat 4, M3), before any 4h signal of cards 31-33 was computed on market
> data and before any count. First commit of the branch `feat/phase-6-m3-cards`.
> **Owner confirmation:** the owner read S1-S17 in a table and delegated them to the assistant ("ok, confío en ti"),
> and approved reviewer R3 before the seal.
> **Governed by:** `docs/evaluation-protocol.md` v1.2, `experiments/phase-6-plan.md` and
> `experiments/intraday-code-decisions-f6.md` (C1-C20). If this file differs from them, they win.
> **Repo state when fixed:** `main` = `faa3b62` (merge of PR #40), 980 tests.
> **Disclosure:** before S2 was confirmed, the assistant did the F8.1 arithmetic of plan D14 from the calendar alone
> (no market data): 1,851 scheduled decisions, about 231 round trips and 15.6 % per year; with every missing 4h bar
> of the whole development window (54) taken as a missing decision, about 225 and 15.2 %. F8.1 therefore clears (b)
> and (c) under any reading of S2 and S3. The 0.25 rate is ASSUMED and was fixed in M0; this is not a measurement.

## 1. Decisions

| # | Topic | Fixed |
|---|---|---|
| S1 | Variants | Gates are computed per variant and decided per card (plan section 4). No variant is dropped after the counts. No redesign in plan A (plan section 4, last line) |
| S2 | F8.1 decision points ("A10" of the M2 report) | Count the decision bars that **exist** (C11) and whose position is **executed**, at the open of the next existing bar, inside `[start, end)`. The scheduled number is printed for information only |
| S3 | Rounding | (b) uses floor(decisions x 0.25 / 2), as P10. (c) uses decisions x 0.25 / 2 unrounded (D5). Exactly 25 % passes; the comparison is exact, not in floating point |
| S4 | Both gates fail | `run_status` = "not run — cost gate"; the card names both failures; route: out of plan A, no A2 |
| S5 | Position open at the end | Counts as a round trip (protocol 4.3.b; `preflight_counts` as it is) |
| S6 | Undefined executed position inside the window | Not a gate failure but a set-up error: the notebook stops before printing any count |
| S7 | Missing funding (card 31) | Never filled, never read as 0. A bar with NaN funding gives no new trigger, does not enter the percentile history and does not count for `min_periods`. An open position continues until H bars have passed since the last trigger. Report `missing_value_counts` over the whole series and over the out-of-sample window |
| S8 | Percentile domain (card 31) | Per 4h bar, as the code does, although each 3-print sum repeats on 2 bars. `min_periods` 180 bars = 30 days. Declared in the card |
| S9 | Missing decision bar (card 32) | No decision; the position is held until the next scheduled bar that exists (C11) |
| S10 | Label and purge (card 32) | Label h = 30 bars, open t+1 to open t+31: horizon 31 bars = 6 days (I5). Purge stays at **31 calendar days**, as card 26 (a laboratory quantity in days; >= max(21, 6)) |
| S11 | Training rows (card 32) | Every existing 4h bar with the four features and the label defined inside the training bars. Only the decisions follow the 28 h cadence |
| S12 | Windows and first bar | Channels, features and holding periods count existing bars (D1.1). The first bar passed to every rule is the first **complete** 4h bar of the development file |
| S13 | Decision points | Cards 31 and 33: `intraday.EVERY_BAR`. Card 32: `intraday.cadence_decision_points` (variants and B1-B5) |
| S14 | Code | `src/f81_ridge.py` takes an optional `bar_size` (default `"1d"`, same results as today). `src/phase5_signals.py` and the engine are not changed. Until the seal, a correction adds 0 trials (no count or result seen) and is logged in section 8 of the card. After the seal, a change to a rule = +1 for each card that uses it and a deviation |
| S15 | Counter | Directional, today >= 33. If run: card 31 +2; card 32 +10 (5 variants, 5 refitted benchmarks); card 33 +2. Cards not run add 0. All three run: 35, 45, 47 |
| S16 | Data | Only the three files of section 2. Any row outside the window stops the notebook |
| S17 | Order and seal | code and tests -> cards sections 0-5 -> preflight notebook without outputs -> R3 -> corrections -> **seal** -> preflight run. Section 5 is sealed with every criterion, the gate rules and an empty count table. After the run only that table and the resulting status lines of section 5 are filled (protocol 4.3.b asks for them there), logged in section 8 as a foreseen change (8.1.c) |

## 2. Data files

| Use | File | sha256 |
|---|---|---|
| 1h spot candles, resampled to 4h, then `drop_incomplete_bars` | `data/27_phase6_m1_audit_4h/binance_BTCUSDT_1h_dev_20170817_20251130_last.parquet` | `f84a0ccc3d85094f2321b50ecaad338dfcb9e054c6a65316c17ea7104643989e` |
| Funding, card 31 | `data/16_btc_statistical_tour/binanceusdm_BTCUSDT_2019-09-08_2025-11-30_funding.parquet` | `ca0157f6e20a194de6a9938404bd9afe59eb367c135906711bf78ca46e6d0a3b` |
| Native 1d candles, benchmarks 1-2, in M4 only | `data/16_btc_statistical_tour/binance_BTCUSDT_1d_2017-08-17_2025-11-30_last.parquet` | recorded in the card from the file |

## 3. Cards

Files: `experiments/31_f62_extreme_funding_4h.md`, `experiments/32_f81_regression_4h.md`,
`experiments/33_f43_breakouts_4h.md`. Each one is the 4h conversion (D3.1) of card 25, 26 or 27: same variants, same
numbers, same out-of-sample start, `train_start`, folds, costs, sizing and criteria.

| | 31 (F6.2-4h) | 32 (F8.1-4h) | 33 (F4.3-4h) |
|---|---|---|---|
| Variants, declared order | `f62_h10`, `f62_h30` | `ridge_l0.001`, `ridge_l0.01`, `ridge_l0.1`, `ridge_l1`, `ridge_l10` | `donchian_20_10`, `donchian_55_20` |
| Out-of-sample window | 2021-01-01 to 2025-11-30 (1,794 days) | 2020-01-01 to 2025-11-30 (2,160 days) | 2020-01-01 to 2025-11-30 (2,160 days) |
| `train_start` | 2020-04-01 | 2018-04-01 | 2018-01-01 |
| (i) Sharpe threshold | 0.742 | 0.676 | 0.676 |
| (ii) minimum DSR / (iii) percentile | 0.95 / 95 | 0.95 / 95 | 0.95 / 95 |
| (iv) beats B1-B5 | no | yes, as card 26 | no |
| Seeds | 31, 131, 231, 331, 431 | 32, 132, 232, 332, 432 | 33, 133, 233, 333, 433 |
| N of the DSR | 35 | 43, or 45 if 31 runs | 35, plus 2 if 31 runs, plus 10 if 32 runs |
| SR0 reference (DERIVED, informative) | 0.964 | 0.912 (N 43), 0.919 (N 45) | 0.878 (N 35), 0.887 (37), 0.919 (45), 0.926 (47) |

Every card also states:

- **The horizon changes with the bar.** Same number in bars is a conversion rule, not an economic claim: H 10 / 30 =
  40 h / 5 days; label 30 = 5 days; mean of 200 = 33.3 days; channels 20 / 10 / 55 = 80 h / 40 h / 9.2 days. The
  hypothesis of section 1 is written for those horizons.
- Section 2 tells the truth about the order: written after the code was tested on invented data, and before any
  signal, count or result on 4h market data. It also discloses what was already seen: the counts of cards 25 and 27,
  the 1d result of card 26 and the arithmetic in the header of this file.
- Funding timing of card 31 follows protocol I7 and C12 (the bar that opens at 00:00 already uses that day's 00:00
  print); the wording of card 25 on "the close of day t" is not copied.
- Metrics on daily rows (I3); benchmarks 1-2 on native 1d bars, 3-4 on 4h bars (I6); costs x 3 informative (I8);
  purge in days; `n_active` and `nan_days` of `preflight_counts` count **bars** on 4h.
- The walk-forward picks one variant per fold, so the run's real round trips can differ from the count per variant.
  If the run gets fewer than 30, it is "inconclusive (N5)", "not evaluable", and its trials still count.
- Card 32: the five variants share one estimate, because D14 applies one ASSUMED rate to all of them. Passing (b)
  and (c) means "passes if the 0.25 rate holds". The 0.14 measured at 1d is disclosed and not used.
- The label is `phase_label()` (plan D13). No outcome authorizes real money.

## 4. Code

- `src/f81_ridge.py`: keyword `bar_size="1d"` in `make_ridge_rule`, `make_benchmark_rule` and `benchmark_oos`.
  `"1d"` keeps `weekly_signal`. `"4h"` uses `intraday.signal_at_decision_points(pred,
  intraday.cadence_decision_points(pred.index))`. `"1h"` raises `ValueError` (its cadence is not fixed).
  `benchmark_oos` passes `bar_size` on to every `search` function that takes it.
- `src/phase6_preflight.py` (new; counts only, never prices):
  - `decision_counts(index, start, end) -> {"scheduled", "existing"}` for 4h bars (S2). `scheduled` = cadence times u
    with u + 4 h in `[start, end)`.
  - `annual_cost_pct(round_trips, oos_days)` = round_trips / (oos_days / 365) x 0.40.
  - `gate_b(round_trips, oos_days)`: oos_days >= 730 and floor(round_trips) >= 30.
  - `gate_c(round_trips, oos_days)`: cost <= 25 %, in exact arithmetic (S3).
  - `card_route(results)` from the (b) and (c) of every variant -> `run_status` and `route`: all pass -> "run", "M4";
    some (b) fails and every (c) passes -> "not run — N5 by design", "A2"; any (c) fails -> "not run — cost gate",
    "out of plan A".

## 5. HAND values

Invented data. Each was computed outside the repo by two independent paths (pure Python loops; pandas and numpy with
ridge by augmented least squares). Signals and counts are identical; the largest difference in the ridge numbers is
4e-16. Tolerance 1e-9.

### 5.1 F6.2 chain on 4h (`bar_funding_signal` -> `f62_signal`)

Prints, units of 1, every 8 h from 2024-01-01 00:00: 10, 20, 30, 1, 2, 3, 4, (2024-01-03 08:00 **missing**), 6, -9, 2,
1, 0, 3, 8. Bars: 4h opens from 2024-01-01 00:00 to 2024-01-05 20:00 (30), **without** 2024-01-02 12:00: 29 rows.
`min_periods` 4.

- Funding: [NaN, NaN, NaN, NaN, 60, 60, 51, 51, 33, 6, 6, 9, 9, NaN, NaN, NaN, NaN, NaN, NaN, -1, -1, -6, -6, 3, 3, 4, 4, 11, 11]
- Percentile: [NaN x8, 0, 0, 0, 28.5714, 25, NaN x6, 0, 0, 0, 0, 30.7692, 28.5714, 40, 37.5, 70.5882, 66.6667] (atol 1e-4)
- q 10, hold 3: [NaN x8, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0]
- q 40, hold 2: [NaN x8, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0]

Row 13 with q 40, hold 2 is NaN funding with an open position: the position continues (S7).

### 5.2 F4.3 on 4h

The `f43_signal` values of `experiments/cards-decisions-f5.md`, same 12 candles in the same order, on 4h opens from
2024-01-01 00:00 with the 5th open (16:00) missing: same signal by position, for (3, 2) and (2, 4). Windows count rows.

### 5.3 `preflight_counts` on 4h

Opens every 4 h from 2024-01-02 00:00 (18), without 2024-01-03 04:00: 17 rows.
Signal = [NaN, 1, 1, 0, 1, 1, 1, 0, 0, 1, 1, 1, 0, 1, 0, 0, 1].

| start | end | oos_days | n_active | nan_days | round_trips | position_changes |
|---|---|---|---|---|---|---|
| 2024-01-03 | 2024-01-04 | 1 | 5 | 0 | 2 | 4 |
| 2024-01-02 | 2024-01-04 | 2 | 11 | 2 | 3 | 6 |
| 2024-01-03 | 2024-01-05 | 2 | 11 | 0 | 3 | 6 |

### 5.4 `decision_counts`

Opens every 4 h from 2024-01-05 00:00 (66), without 2024-01-08 08:00 (the bar after a decision) and without
2024-01-10 12:00 (a decision bar).

| start | end | scheduled | existing |
|---|---|---|---|
| 2024-01-07 | 2024-01-14 | 6 | 5 |
| 2024-01-07 | 2024-01-13 | 5 | 4 |
| 2024-01-13 | 2024-01-15 | 2 | 2 |
| 2024-01-09 | 2024-01-12 | 3 | 2 |

The decision of Friday 2024-01-12 20:00 is executed at 2024-01-13 00:00: outside the second window, inside the third.

### 5.5 Gates

| Case | Result |
|---|---|
| 30 round trips, 1,794 days | cost 2.4414715719 %; (b) and (c) pass |
| 29 round trips, 1,794 days; 30 round trips, 729 days | (b) fails in both |
| 125 round trips, 730 days | exactly 25 %: (c) passes |
| 126 round trips, 730 days | 25.2 %: (c) fails |
| 1,001 decisions, 730 days | 125.125 unrounded: 25.025 %, (c) fails although floor gives 125 |
| 240 / 239 decisions | floor 30 / 29: (b) passes / fails |
| variants (b, c): (yes, yes), (no, yes) | "not run — N5 by design", "A2" |
| variants (b, c): (no, yes), (yes, no) | "not run — cost gate", "out of plan A" |

### 5.6 F8.1 on 4h (full fixture)

4h opens from 2024-01-05 00:00 (60), without 2024-01-08 12:00 and without 2024-01-10 12:00 (a decision bar): 58 rows.
open = [100.0] + close[:-1]; high = round(max(open, close) + 1, 2); low = round(min(open, close) - 1, 2).
Windows ma 3, sd 2, dd 3, hi 2; h 3. Training bars = `bars.iloc[:40]`; the rule is applied to the 58 rows.

```
close = [100.0, 98.69, 97.78, 99.23, 101.32, 100.32, 101.25, 100.53, 99.69, 98.99, 96.27, 96.86, 100.06, 103.18, 105.41, 107.71, 110.37, 110.24, 109.25, 108.81, 108.03, 109.38, 110.71, 112.08, 113.11, 113.95, 113.01, 109.82, 106.14, 102.19, 97.55, 92.51, 88.75, 85.41, 84.47, 84.96, 85.2, 86.52, 85.19, 82.07, 80.69, 79.43, 78.92, 78.3, 77.31, 77.62, 76.81, 77.88, 79.92, 80.6, 81.07, 82.54, 82.92, 82.19, 82.06, 81.76, 82.18, 83.31]
```

Decision rows: 5, 12, 19, 25, 38, 45, 52 (the missing one falls between 25 and 38). Training rows: 2 to 35 (34).
Intercept of every model: -0.0131818582.

| | x1 | x2 | x3 | x4 |
|---|---|---|---|---|
| row 2 | -0.0105575606 | 0.0027739762 | -0.0222000000 | -0.0318811881 |
| row 21 | 0.0058855987 | 0.0138687450 | 0.0000000000 | -0.0090596122 |
| row 32 | -0.0450485994 | 0.0081706202 | -0.0902101486 | -0.0994419077 |
| row 33 | -0.0391495106 | 0.0022154221 | -0.0767484596 | -0.0866217517 |
| row 57 | 0.0108392315 | 0.0060335933 | 0.0000000000 | -0.0118609892 |
| training mean | -0.0045146206 | 0.0079885614 | -0.0215516623 | -0.0308632486 |
| training std (ddof 1) | 0.0216532493 | 0.0071731203 | 0.0297296790 | 0.0295971571 |
| correlation with the label | 0.5595964446 | 0.2105659579 | 0.5184336320 | 0.5077886894 |

| Model | Slopes | Prediction at the 7 decision rows |
|---|---|---|
| ridge λ 0.1 | [0.0257493149, 0.0116291549, 0.0058835841, 0.0006301781] | 0.0174090440 / 0.0425550523 / -0.0199327697 / -0.0045200224 / 0.0097299014 / -0.0007240863 / 0.0099955860 |
| ridge λ 10 | [0.0026513939, 0.0011227272, 0.0023848555, 0.0023224950] | -0.0086130380 / -0.0046647944 / -0.0126291585 / -0.0092393607 / -0.0102735238 / -0.0104308974 / -0.0080757052 |
| B1 (x1) | [0.0343427329] | -0.0055470947 / 0.0317913553 / -0.0150555785 / 0.0066521317 / -0.0142940052 / -0.0085376352 / 0.0083250014 |
| B2 (x2) | [0.0129225454] | 0.0116135712 / 0.0060484052 / -0.0212227145 / -0.0253455244 / 0.0117454509 / -0.0062665677 / -0.0105331646 |
| B3 (x3) | [0.0318165491] | -0.0006799035 / 0.0098826196 / -0.0039996248 / 0.0098826196 / -0.0065685956 / 0.0005884626 / 0.0098826196 |
| B4 (x4) | [0.0311632632] | -0.0012663161 / 0.0088957881 / -0.0036860595 / 0.0101547335 / -0.0087166999 / -0.0029918857 / 0.0067678501 |
| B5 (equal, slope on s) | [0.0444226014] | 0.0192064506 / 0.0338064820 / -0.0141089974 / -0.0008542939 / 0.0117806821 / 0.0027009521 / 0.0112094493 |

Signal by blocks of rows (rows 0-4 NaN in every model):

| Model | 5-11 | 12-18 | 19-24 | 25-37 | 38-44 | 45-51 | 52-57 |
|---|---|---|---|---|---|---|---|
| ridge λ 0.1 | 1 | 1 | 0 | 0 | 1 | 0 | 1 |
| ridge λ 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| B1 (x1) | 0 | 1 | 0 | 1 | 0 | 0 | 1 |
| B2 (x2) | 1 | 1 | 0 | 0 | 1 | 0 | 0 |
| B3 (x3) | 0 | 1 | 0 | 1 | 0 | 1 | 1 |
| B4 (x4) | 0 | 1 | 0 | 1 | 0 | 0 | 1 |
| B5 (equal, slope on s) | 1 | 1 | 0 | 0 | 1 | 1 | 1 |
