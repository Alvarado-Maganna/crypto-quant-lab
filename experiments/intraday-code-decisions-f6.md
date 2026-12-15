# Intraday code decisions (Phase 6, M2)

Fixed on 2026-12-14, before any intraday code was written and before any 4h signal, count or run.
Governing texts: `docs/evaluation-protocol.md` v1.2 (section 12) and `experiments/phase-6-plan.md`.
If this file differs from them, they win. This file settles only what they leave open
(ambiguities A1-A16 of the M2 read-only report). The owner delegated these choices to Claude.
No number in this file comes from market data.

## 1. Design

The engine trades on 4h bars and hands over **one row per calendar day**. Report, search, DSR,
bootstrap and verdict keep receiving daily rows. The conversion lives in one place.

**Anchor property.** A 4h run whose position changes only at 00:00 UTC, on bars whose 00:00 opens
equal the 1d opens, gives the same daily equity as the 1d run.

## 2. Decisions

| # | Topic | Decision |
|---|---|---|
| C1 | Missing 00:00 bar (A1) | Let V(D) be equity at 00:00 UTC of day D. V(D) is marked at the open of the first existing bar of day D, before any trade at that open. If day D has no bar, V(D) is the mark at the open of the last existing bar before D. Daily row D runs from V(D) to V(D+1), so every calendar day has exactly one row. `meta` counts `late_marks` (first bar of the day is not 00:00) and `empty_days` (no bar) |
| C2 | End of the window (A3) | `end` stays a date at 00:00 UTC and at most `DEV_END` = 2025-11-30, as in 1d. The bar that opens at `end` gives only the last price; the 4h bars from 04:00 to 20:00 of 2025-11-30 are not used, and `docs/backtester.md` says so. Nothing after `end` is read. If the bar at `end` is missing, the last existing bar before it gives the last price and `meta["end_mark_early"]` is true |
| C3 | Notebook packages | Add `nbformat` to `requirements.txt`. Do not add `jupyter` or `nbconvert` |
| C4 | Bar size | Explicit argument: `"1d"` (default), `"4h"` or `"1h"`. Never inferred. Opens must be on the 00:00 UTC grid of that size. 1d behaviour does not change |
| C5 | Incomplete bars (D1.1) | New function keeps only bars with all their hours (`n_hours == 4` for 4h) and reports how many it dropped. `resample_bars` is not changed. For intraday sizes, if `bars` has an `n_hours` column and any bar is incomplete, the engine raises |
| C6 | Gaps (A2) | No decision at a missing bar; the position is held to the next existing open. In the bar table the return stays on the row of the bar before the gap, as today. Daily figures follow C1 |
| C7 | Benchmarks 1-2 (A4) | Run on audited native 1d bars, passed explicitly; required for intraday reports. Compared on the same daily dates as the strategy |
| C8 | Benchmarks 3-4 (A15) | Shuffle the strategy's own spells, measured in existing bars, run in the engine on its own bar size with the same costs, then converted to daily rows (C1) |
| C9 | In-sample cut per fold (A5) | Same calendar `end` dates as in 1d. Purge stays in calendar days, at least max(21, label horizon converted to days) |
| C10 | `assert_causal` dates (A6) | Per fold: first, middle and last; plus at least one decision point of each declared cadence; plus, for intraday, at least one bar not opening at 00:00. The same bar may meet several of them |
| C11 | 28 h cadence (A7) | By open time: Sunday 00:00, then every 28 h, re-anchored each Sunday (6 decisions per week). If a scheduled bar is missing, there is no decision until the next scheduled bar |
| C12 | Funding on intraday bars (A8, I7) | At each bar, the sum of the 3 prints scheduled last (00:00, 08:00, 16:00 UTC) strictly before the bar's close. If any of the 3 is missing, NaN. No filling |
| C13 | Zero-volume or exchange-filled hours (A9) | No extra rule. D1.1 speaks only of missing hours |
| C14 | `run_status` (A11) | `"run"`, `"not run — data gate"`, `"not run — N5 by design"`, `"not run — cost gate"`, `"not run — condition not met"`. All but `"run"` give `"not evaluable"`. A2 uses the same values. Any other text raises `ValueError` |
| C15 | Costs ×3 (A12, I8) | Intraday only: annual Sharpe and final equity of the strategy. Informative; no random benchmarks; never an input of the label |
| C16 | Kill switch (A13, KS1) | In reports it is evaluated on the daily rows, with the calendar-day timing of B15 unchanged. Still only a sensitivity; the owner has not chosen the rule for paper |
| C17 | Bootstrap (A14) | Circular fixed blocks, unchanged: 20 daily rows = 20 days |
| C18 | `PROTOCOL_VERSION` (A16) | `"1.2"` for every new report. Saved notebooks are not re-run |
| C19 | Fall inside the day | One extra informative line, **not requested by the plan**: largest fall measured at bar opens, in % and USDT. It never changes the label |
| C20 | `scripts/run_notebook.py` | Kernel `cql-venv`, with a smoke test before the first cell: kernel Python is the repo `.venv`, and numpy and pandas match `requirements.txt`. On mismatch it stops, runs no cell and leaves the notebook unchanged |

Left for M3, before any count: the signals of cards 31-33, and whether the F8.1 preflight counts
scheduled or existing decision points (A10).

## 3. HAND values

Computed twice outside the repo with exact fractions: a cash-and-quantity loop, and closed formulas.
Both paths agree exactly. Start 1,000 USDT, 10 bps per side, no impact; a buy spends all the equity
including its cost. Tolerance 1e-6.

Opens, 4h, from 00:00 to 20:00:

- D1 = 2024-01-02: 100, 102, 104, 103, 101, 105
- D2 = 2024-01-03: 110, 108, 106, 109, 111, 107
- 2024-01-04 00:00: 112

`start` = D1 and, unless stated, `end` = 2024-01-04. Positions are **executed** positions, per bar.
An open position is sold at the last price and pays its cost. Add one filler bar before D1.

| Case | Executed positions | Daily equity | `late_marks` / `empty_days` |
|---|---|---|---|
| H1 trades inside the days | D1 0,1,1,1,0,0 · D2 0,0,1,1,1,1 | 988.217665; 1042.068291 | 0 / 0 |
| H2 held across midnight | D1 0,1,1,1,1,1 · D2 1,1,0,0,0,0 | 1077.354019; 1037.139331 | 0 / 0 |
| H3 sale exactly at midnight (its cost belongs to D2) | D1 all 1 · D2 all 0 | 1098.901099; 1097.802198 | 0 / 0 |
| H4 the D2 00:00 bar is missing | all 1 | 1078.921079; 1117.762238 | 1 / 0 |
| H5 see below | all 1 | 1048.951049; 1198.801199; 1247.502498 | 1 / 1 |
| H6 the bar at `end` is missing | all 1 | 1098.901099; 1067.862138 | 0 / 0, `end_mark_early` true |
| H7 see below | all 1 | 1007.982018 | 0 / 0 |

- **H5:** D1 as above; no bar on 2024-01-03; 2024-01-04 has no 00:00 bar and opens 120, 118, 121,
  119, 122 from 04:00; `end` = 2024-01-05, open 125.
- **H7:** D1 opens 100, 110, 99, 100, 100, 100; `end` = 2024-01-03, open 101. Marks at bar opens:
  1000, 1098.901099, 989.010989, 999.000999, 999.000999, 999.000999, 1008.991009. Fall inside the
  day: 109.890110 USDT, 10 %. The daily rows show no fall.
- **A-D:** the 1d `HAND_CASES` of `tests/test_backtest.py`, on 4h bars with the same 00:00 opens and
  arbitrary prices inside the day, must give the same daily equity.

**Funding (C12),** units of 1e-4. Prints at 00, 08, 16: 2024-01-01 = 10, 20, 30; 2024-01-02 = 1, 2, 3;
2024-01-03 = 4, 5, 6. Value at the 12 bars that open from 2024-01-02 00:00:

- all prints: 51, 51, 33, 33, 6, 6, 9, 9, 12, 12, 15, 15
- without the 2024-01-02 08:00 print: 51, 51, NaN ×6, 12, 12, 15, 15

**Cadence (C11),** opens: Sun 2024-01-07 00:00, Mon 04:00, Tue 08:00, Wed 12:00, Thu 16:00, Fri 20:00,
Sun 2024-01-14 00:00.

**Bars to days (I5),** ceil(bars × hours / 24): 30 bars of 4h = 5; 31 = 6; 6 = 1; 7 = 2; 30 of 1d = 30;
30 of 1h = 2.
