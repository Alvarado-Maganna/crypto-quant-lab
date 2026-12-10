# Trial counter

The cumulative count of trials per dataset (protocol v1.1, section 5.2). It never goes down. The DSR of every
experiment uses the **counter after** that experiment as its N (5.3.g).

**Unit:** a **trial** = one variant (rule + parameters + dataset) evaluated once. Dataset = exchange + symbol +
instrument + frequency + block.

| Date | Model | Variant | Dataset (exchange, symbol, instrument, frequency, block) | Window (UTC) | Spot counter | Perp counter | Unit | Reason | Card commit | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| ≤ 2026-12-07 | Inherited floor ≥ 18 (Phases 2–3; see project notes) | Phase 1 (N unknown, counted as 1), notebook 17 (1), notebook 18 (12), notebook 19 (+4 meta-rules) | Binance, BTC/USDT, spot, 1d, development | 2017-08-17 → 2025-11-30 | ≥ 18 | by signal source: price → shares the spot counter; funding/basis → own counter from ≥ 1 (protocol v1.1, 5.2.e) | trial | protocol 5.2 table | — | counted |
| 2026-12-09 | F4.1 SMA(20) reproduction | fixed SMA(20), long/flat (experiment 22) | Binance, BTC/USDT, spot, 1d, development | 2017-09-06 → 2025-11-30 (A); 2020-01-01 → 2025-11-30 (B); 2018-03-05 → 2025-11-30 (C) | +0 → ≥ 18 | — | trial | same rule, same data: already counted (notebook 17) | 0211121 | run (2026-12-10) |
| 2026-12-09 | F4.2 TSMOM(20) | close_t / close_{t−20} − 1 > 0, long/flat (experiment 23) | Binance, BTC/USDT, spot, 1d, development | 2020-01-01 → 2025-11-30 | +1 → ≥ 19 | — | trial | new variant | 8d3412a | run (2026-12-10) |
| 2026-12-09 | F4.4 z-score −2/0 | price z on 20 closes (ddof 1, day t included), entry ≤ −2, exit ≥ 0, long/flat (experiment 24) | Binance, BTC/USDT, spot, 1d, development | 2020-01-01 → 2025-11-30 | +1 → ≥ 20 | — | trial | new variant | e8fc731 | run (2026-12-10) |
| 2026-12-10 | Protocol v1.1 | meta-rule (protocol changed after seeing 22–24) | Binance, BTC/USDT, spot, 1d, development | — | +1 → ≥ 21 | — | trial | protocol 5.5 | 758884a | counted |

The counter "BTCUSDT funding/basis, development" (protocol v1.1, 5.2.e) starts at ≥ 1 and has no rows yet.

**How it is counted (D3.d).** The same variant re-run after a fix adds 0 but is logged here. Any other variant adds
+1 (a changed parameter, definition, window or dataset is another variant). The counter is written "≥" because the
inherited count is a floor (Phase 1 is "N unknown", counted as 1), so every DSR computed with it is an upper bound
("DSR ≤ x"). The "Card commit" column holds the hash of the last commit that changed each card (revised after the independent review, before any run). "Status" moves from planned
to run (with the date) when the experiment runs; a trial counts once its result has been seen, even if it fails.
