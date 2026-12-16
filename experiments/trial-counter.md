# Trial counter

The cumulative count of trials per counter (protocol v1.1, sections 5.2 and 5.2.e). It never goes down. The DSR of every
experiment uses the **counter after** that experiment as its N (5.3.g).

**Unit:** a **trial** = one variant (rule + parameters + dataset) evaluated once. Dataset = exchange + symbol +
instrument + frequency + block. [v1.2] Since protocol v1.2 (section 12, I9) the bar size is not part of the dataset: 1d, 4h and 1h experiments on the same exchange, asset and market type share one counter.

| Date | Model | Variant | Dataset (exchange, symbol, instrument, frequency, block) | Window (UTC) | Directional BTC counter (spot and perpetual, every bar size; 5.2.e (a), I9) | Delta-neutral carry counter | Unit | Reason | Card commit | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| ≤ 2026-12-07 | Inherited floor ≥ 18 (Phases 2–3; see project notes) | Phase 1 (N unknown, counted as 1), notebook 17 (1), notebook 18 (12), notebook 19 (+4 meta-rules) | Binance, BTC/USDT, spot, 1d, development | 2017-08-17 → 2025-11-30 | ≥ 18 | ≥ 1 before the first carry experiment (protocol v1.1, 5.2.e); no rows yet | trial | protocol 5.2 table | — | counted |
| 2026-12-09 | F4.1 SMA(20) reproduction | fixed SMA(20), long/flat (experiment 22) | Binance, BTC/USDT, spot, 1d, development | 2017-09-06 → 2025-11-30 (A); 2020-01-01 → 2025-11-30 (B); 2018-03-05 → 2025-11-30 (C) | +0 → ≥ 18 | — | trial | same rule, same data: already counted (notebook 17) | 0211121 | run (2026-12-10) |
| 2026-12-09 | F4.2 TSMOM(20) | close_t / close_{t−20} − 1 > 0, long/flat (experiment 23) | Binance, BTC/USDT, spot, 1d, development | 2020-01-01 → 2025-11-30 | +1 → ≥ 19 | — | trial | new variant | 8d3412a | run (2026-12-10) |
| 2026-12-09 | F4.4 z-score −2/0 | price z on 20 closes (ddof 1, day t included), entry ≤ −2, exit ≥ 0, long/flat (experiment 24) | Binance, BTC/USDT, spot, 1d, development | 2020-01-01 → 2025-11-30 | +1 → ≥ 20 | — | trial | new variant | e8fc731 | run (2026-12-10) |
| 2026-12-10 | Protocol v1.1 | meta-rule (protocol changed after seeing 22–24) | Binance, BTC/USDT, spot, 1d, development | — | +1 → ≥ 21 | — | trial | protocol 5.5 | 758884a (revised after the M8 review: 5eae32b) | counted |
| 2026-12-11 | F6.2 extreme funding (experiment 25) | `f62_h10`, `f62_h30` (q 10, `min_periods` 180) | Binance, BTC/USDT, spot, 1d, development; signal: Binance USDⓈ-M BTCUSDT funding | 2021-01-01 → 2025-11-30 | +0 → ≥ 21 | — | trial | plan D5: preflight 28 / 13 round trips (< 30); decisions P7 (per card); no redesign | 748e45d | not run — N5 by design |
| 2026-12-11 | F8.1 ridge regression (experiment 26) | 5 variants `ridge_l0.001` … `ridge_l10` + 5 benchmarks (B1–B4 single features, B5 equal weights) + 1 pre-run change of section 4 (x3, R4 finding 1) | Binance, BTC/USDT, spot, 1d, development | 2020-01-01 → 2025-11-30 | +11 → ≥ 32 | — | trial | plan D6 (benchmarks +1 each); plan D4 (+1 for the change of section 4) | a54db95 | run (2026-12-11) |
| 2026-12-11 | F4.3 Donchian breakouts (experiment 27) | `donchian_20_10`, `donchian_55_20` | Binance, BTC/USDT, spot, 1d, development | 2020-01-01 → 2025-11-30 | +0 → ≥ 32 | — | trial | plan D5: preflight 30 / 16 round trips (V2 < 30); decisions P7 (per card); no redesign | 748e45d | not run — N5 by design |
| 2026-12-11 | F6.1 delta-neutral carry (experiment 28) | `carry_theta0`, `carry_theta3bp` | Binance, BTC/USDT spot + USDⓈ-M BTCUSDT perpetual, 1d, development | 2021-01-01 → 2025-11-30 | — | +0 → ≥ 1 | trial | plan D5: preflight 20 / 18 round trips (< 30); no redesign | 748e45d | not run — N5 by design |
| 2026-12-11 | F7.3 MA200 layer (experiment 29) | `ma200`, `ma200_band2` | the counter of the signal underneath | that of the signal underneath | +0 → ≥ 32 | — | trial | plan D6; decisions P16 | 748e45d | not run — condition not met |
| 2026-12-11 | F7.2 σ layer (experiment 30) | `sigma30_p67`, `sigma30_p80` | the counter of the signal underneath | that of the signal underneath | +0 → ≥ 32 | — | trial | plan D6; decisions P16 | 748e45d | not run — condition not met |
| 2026-12-11 | Protocol v1.2 | meta-rule (protocol changed after seeing Phase 5 results; written before any 4h/1h/ETH data) | Binance, BTC/USDT, spot, all bar sizes (1d/4h/1h), development | — | +1 → ≥ 33 | — | trial | protocol 5.5 | 38d4454 | counted |
| 2026-12-15 | Notebook 12 (Phase 1), row added by amendment 1 (AM2, R3 H2) | close above the SMA of 20 bars, long/flat, on 7 combinations: spot 1h, 4h, 1w; perpetual 1h, 4h, 1d, 1w (spot 1d is the rule already counted through notebook 17; versions A-D change timing and costs, not the rule: +0) | Binance, BTC/USDT, spot and USDⓈ-M perpetual, 1h / 4h / 1d / 1w, development and seen block | spot 2018-01-08 → 2026-11-16; perpetual 2020-01-27 → 2026-11-16 | +7 → ≥ 40 | — | trial | protocol 5.2.e (a): spot and perpetual directional exposure share one counter; I9: the bar size does not separate counters; the window reaches the seen block and is counted in full | 1d97315 (amendment 1) | counted (seen in Phase 1) |
| 2026-12-15 | F6.2-4h extreme funding (experiment 31) | `f62_h10`, `f62_h30` (q 10, H 10 / 30 bars, `min_periods` 180 bars) | Binance, BTC/USDT, spot, 4h (from 1h klines), development; signal: Binance USDⓈ-M BTCUSDT funding | 2021-01-01 → 2025-11-30 | +2 planned → ≥ 42 when run (N of the DSR 42, AM2) | — | trial | preflight 67 / 43 round trips; gates (b) and (c) passed for both variants; route M4 | 82bd804 (seal) | planned (run in M4) |
| 2026-12-15 | F8.1-4h ridge regression (experiment 32) | 5 variants `ridge_l0.001` … `ridge_l10` + 5 refitted benchmarks (B1–B4 single features, B5 equal weights); decisions every 28 h | Binance, BTC/USDT, spot, 4h (from 1h klines), development | 2020-01-01 → 2025-11-30 | +10 planned → ≥ 52 when run (N of the DSR 52: card 31 runs, AM2) | — | trial | plan D14 estimate 230.875 round trips (1847 decisions × 0.25 ASSUMED / 2); gates (b) and (c) passed; route M4 | 82bd804 (seal) | planned (run in M4) |
| 2026-12-15 | F4.3-4h Donchian breakouts (experiment 33) | `donchian_20_10`, `donchian_55_20` (bars) | Binance, BTC/USDT, spot, 4h (from 1h klines), development | 2020-01-01 → 2025-11-30 | +2 planned → ≥ 54 when run (N of the DSR 54: cards 31 and 32 run, AM2) | — | trial | preflight 172 / 82 round trips; gates (b) and (c) passed for both variants; route M4 | 82bd804 (seal) | planned (run in M4) |

Binance ETHUSDT spot directional counter: opened at ≥ 1 by protocol v1.2 (12, PC3). Pooled experiments add their trials to every coin in the pool.

Note (R8 F9, 2026-12-11): the "Card commit" column is the commit of the card's last change at the time the row was written, not always the seal commit. Seal commit for cards 25–30: 748e45d. F8.1 row: a54db95 is the post-run card update; seal 748e45d. F7.3 / F7.2 rows: cards 29 and 30 were last changed in a54db95 (Status); seal 748e45d.

Counters are set by the return stream being graded (protocol v1.1, 5.2.e): directional BTC exposure (spot or
perpetual, whatever the signal reads) uses the directional counter; a delta-neutral spot + perpetual carry uses the
counter "BTCUSDT delta-neutral carry, development", which is ≥ 1 before its first experiment; its first row is
experiment 28 (not run — N5 by design, 0 trials).

**How it is counted (D3.d).** The same variant re-run after a fix adds 0 but is logged here. Any other variant adds
+1 (a changed parameter, definition, window or dataset is another variant). The counter is written "≥" because the
inherited count is a floor (Phase 1 is "N unknown", counted as 1), so every DSR computed with it is an upper bound
("DSR ≤ x"). The "Card commit" column holds the hash of the last commit that changed each card (revised after the independent review, before any run). "Status" moves from planned
to run (with the date) when the experiment runs; a trial counts once its result has been seen, even if it fails. "not run — N5 by design" (plan D5) adds 0; "planned (conditional)" adds 0 until its condition is met.
