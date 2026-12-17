# Phase 6, plan B: pooling decisions (M5)

> **Status:** fixed on 2026-12-16 (Phase 6, chat 6, M5), before any ETH data is loaded in Phase 6, any pooling code is
> written and any plan B signal, round trip, cost or result is computed.
> **Owner confirmation:** the owner read the decisions in a table and delegated them to the assistant ("dale, confio en ti").
> **Governed by:** `docs/evaluation-protocol.md` v1.2 (section 12) and plan version 1.2 = `experiments/phase-6-plan.md` +
> `experiments/phase-6-amendment-1.md` + `experiments/phase-6-amendment-2.md`. If this file differs from them, they win.
> **Known when written:** the results of cards 26 and 31-33 and the BTC counts of cards 25 and 27 (AM9).
> **No number here comes from new market data.**

"Sleeve" = the part of the account that trades one coin. "Pooled account" = the sum of the sleeves.

## 1. Decisions

| # | Topic | Fixed |
|---|---|---|
| U1 | Variant selection | **One common variant per fold for both coins.** It is the one with the highest in-sample net annual Sharpe (costs × 1) of the **pooled account**, where each sleeve starts the training window with 500 USDT. Exact tie → the first in the declared order; σ = 0 → not eligible. For F8.1 the **λ is common**; the standardizer, the intercept and the coefficients are fitted per coin, on that coin's own purged training bars |
| U2 | Random benchmarks (3 and 4) | **The two coins move together.** The spells that are shuffled are those of the **union** exposure (at least one coin long). An in-market spell keeps the positions of both coins inside it, day by day; an out-of-market spell has both coins flat. The shuffle uses the same convention and generator as `long_flat.shuffle_spells`. It keeps each coin's exposure, each coin's round trips, the days both are long and the effective round trips. Reason: shuffling each coin alone would let the luck of one offset the luck of the other, so the random results would be too narrow and the percentile of the strategy too high. Shuffling each coin alone is reported as an **informative** line with the main seed. The number of in-market spells is reported; if it is small the percentile says little, but the label stays mechanical |
| U3 | F6.2 training start | Amendment 2, AM12 |
| U4 | ETH counter | Amendment 2, AM13 |
| U5 | ETH 1d gate (a) | Amendment 2, AM10 |
| U6 | ETH funding gate | Amendment 2, AM11 |
| U7 | F8.1 in gate (b) | D14 gives a quantity per coin and no intervals, so PC2 cannot be applied. The estimate of effective round trips is **the BTC estimate alone: floor(308 × 0.25 / 2) = 38; ETH adds 0**. Every BTC round trip counts 1 (PC2), so this is the smallest value PC2 can give from the estimated quantities. The rate 0.25 is ASSUMED |
| U8 | Gate (c) | Per coin, with **all** the round trips of that coin, including those that count 0 for PC2, because they pay costs. For F8.1, decisions × 0.25 / 2 per coin, unrounded. A variant passes only if both coins pass |
| U9 | Trials of F8.1 | 5 variants + 5 pooled benchmarks B1-B5 = **+10 to each coin's counter**. A benchmark fitted per coin is one pooled benchmark, not two |
| U10 | What is measured on the pooled account | Every metric, V (a), V (b), effective N, optimism, costs × 2, "mixed", Sharpe without the best year, kill switch (sensitivity), and criterion (iv) of F8.1 (pooled strategy against pooled B1-B5). Benchmark 1: 500 + 500 bought and held (I6). Benchmark 2: the fixed SMA(20) on each sleeve, 500 + 500 |
| U11 | Results per coin | Informative only: round trips, exposure, final balance. No label, criterion or choice per coin |
| U12 | Windows and thresholds | Those of cards 25-27 and P3, except the F6.2 training start (table in section 2) |
| U13 | Numbers and seeds | **34 = F6.2, 35 = F8.1, 36 = F4.3**, run in that order. Seeds: card number, +100, +200, +300, +400 |
| U14 | Costs of ETH | D6: 20 bps per spot round trip, same cost function as BTC. The spread and impact in `src/costs.py` were measured on BTC; disclosed in the cards |
| U15 | Redesigns and layers | No redesign in plan B. No layers F7.3 / F7.2 on plan B cards in Phase 6: there is no rule for a layer on a pooled account |
| U16 | Pooled account | Each sleeve runs through the existing engine with 500 USDT. Pooled equity of a day = the sum of the sleeves' equity of that day; daily returns are computed **from the sum**, never as an average of the sleeves' returns. No transfers between sleeves, also across folds. Idle USDT earns 0. Forced exits of both sleeves at the end |
| U17 | Effective round trips | PC2 as written: all BTC round trips count; an ETH round trip counts 1 only if [entry open, exit open) does not overlap any counted BTC one. **One common day is enough to count 0**; touching ends do not overlap. In the preflight, each variant is applied to both coins. In a run, the intervals are those of the stitched positions. N5 reads the effective number; the gross numbers per coin are also shown |
| U18 | Missing data in one coin | That sleeve makes no decision, keeps its position and repeats its last equity; the other continues. Missing funding is never filled nor read as 0: no new trigger, not in the percentile history; an open position keeps its term. An undefined executed position inside the test window is a set-up error: stop before printing any count |
| U19 | Interruptions and errors in runs | T4, T6, T7 and T13-T15 apply to cards 34-36 as written for 31-33: trials count from the start of the main computation; a finished card is never run again; a fix that touches `src/`, `tests/` or a rule → stop, the owner decides |
| U20 | Two cards labelled "indications" or "pass" | Both go to M8 with their own label. They are not combined and the better number is not picked |
| U21 | Known in advance | If ETH 1d passes (a), **F8.1 passes (b) and (c) by arithmetic** (38 ≥ 30; 2.602 % ≤ 25 %), so it will run. Its real BTC count was 22 in card 26 with about 87 % exposure, so few ETH round trips can count: "not evaluable" is a likely outcome. It runs because D14 fixes the rate. Passing a gate only means that the card is worth measuring |

## 2. Cards

| | 34 · F6.2 | 35 · F8.1 | 36 · F4.3 |
|---|---|---|---|
| Variants | `f62_h10`, `f62_h30` | `ridge_l0.001`, `_l0.01`, `_l0.1`, `_l1`, `_l10` | `donchian_20_10`, `donchian_55_20` |
| Parameters | as card 25 | as card 26 | as card 27 |
| Training start | **2020-06-01** | 2018-04-01 | 2018-01-01 |
| Test window | 2021-01-01 → 2025-11-30 (1,794 days) | 2020-01-01 → 2025-11-30 (2,160 days) | 2020-01-01 → 2025-11-30 (2,160 days) |
| Purge | 21 days | 31 days | 21 days |
| (i) Sharpe > | 0.742 | 0.676 | 0.676 |
| (ii) DSR ≥ · (iii) percentile ≥ | 0.95 · 95 | 0.95 · 95 | 0.95 · 95 |
| (iv) | — | beats B1-B5 | — |
| Seeds | 34, 134, 234, 334, 434 | 35, 135, 235, 335, 435 | 36, 136, 236, 336, 436 |
| Adds to each counter, if it runs | 2 | 10 | 2 |

N of the DSR (BTC counter after the card; starts at 54):

| Card | N |
|---|---|
| 34 | 56 |
| 35 | 64, or 66 if 34 ran |
| 36 | 56, +2 if 34 ran, +10 if 35 ran: 56 / 58 / 66 / 68 |

N_final of the labels = the BTC counter after the last plan B card that runs. ETH counter: 2 plus the same additions.

## 3. HAND values for the tests

Computed in two ways outside the repo (intervals and sets of days). Days are integers; intervals are [entry, exit).

**Effective round trips (U17)**

| Case | BTC | ETH | Gross | Effective |
|---|---|---|---|---|
| A, mixed | [1,11) [20,31) | [1,11) [28,36) [40,51) | 2 + 3 | **3** |
| B, touching ends | [1,11) [20,31) | [11,20) | 2 + 1 | **3** |
| C, long ETH over several BTC | [1,5) [8,12) [15,20) | [3,18) | 3 + 1 | **3** |
| D, long BTC over several ETH | [1,30) | [2,4) [6,9) [30,33) | 1 + 3 | **2** |

**Pooled account (U16)**

| Day | BTC sleeve | ETH sleeve | Pooled | Daily return |
|---|---|---|---|---|
| 0 | 500 | 500 | 1,000 | — |
| 1 | 550 | 400 | 950 | −0.05 |
| 2 | 550 | 440 | 990 | 0.0421052632 |
| 3 | 605 | 440 | 1,045 | 0.0555555556 |

Averaging the sleeves' returns would give 0.05 on days 2 and 3: that is the rebalanced answer and it is wrong here.

**Random benchmark (U2).** BTC `0 1 1 0 0 1 0 0`, ETH `0 0 1 1 0 0 0 1`. The union has 3 in-market spells of 3, 1 and 1 days
and 3 out-of-market spells of 1 day. Every shuffle keeps: 3 days long and 2 round trips per coin, 1 day with both long, 3
effective round trips.

**Gates of F8.1 (U7, U8).** 308 decisions: 38 for (b); 38.5 / (2,160 / 365) × 0.40 % = 2.6023148148 % per coin for (c).

**Funding (AM11, AM12).** 6,587 expected prints from 2019-11-27 08:00 to 2025-11-30 16:00. First ETH signal of F6.2 defined
at the close of 2020-05-26 if no print is missing.
