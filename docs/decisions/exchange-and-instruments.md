# Decision record: exchange and instruments

## 0. Header

| | |
|---|---|
| **Status** | Decision 1: **adopted** · Decision 2: **PROVISIONAL** |
| **Date** | 2026-11-29 |
| **Deliverable** | M9, Phase 1 (Markets and trading) |
| **Next review** | Start of Phase 6 (Production), or earlier if any trigger in section 7 fires |

## 1. Context

There are two separate decisions here, and they have different stakes:

- **(a) Data and research, Phases 1–5:** where the historical and live market data comes from.
  If this is wrong, the cost is re-downloading data and re-running notebooks.
- **(b) Real money, Phase 6 (provisional):** which instrument to trade, and how the exchange will
  be chosen. If this is wrong, money can be lost.

**Out of scope:** opening an account, choosing a fee tier or VIP level, and position limits.

## 2. Instruments: spot vs. USDⓈ-M perpetual (BTC)

All figures were produced by this repo's notebooks. Source = **measured** (from data),
**assumption** (a chosen input), or **DERIVED** (arithmetic on the rows above it, not a
measurement).

| Item | Spot BTC/USDT | Perp BTCUSDT | Source | Notebook |
|---|---|---|---|---|
| Round-trip taker cost, 1k–10k USDT | 20.00 bps | 10.02 bps | spread + impact measured; fees assumed (VIP 0: spot 0.10%, perp taker 0.05%) | 07 |
| Book part of the cost at 10k (by hour) | ≤ 0.24 bps | ≤ 0.24 bps | measured | 08 |
| Book part of the cost at 1M (range across hours) | 1.9–4.1 bps | 1.4–2.6 bps | measured | 08 |
| Daily σ of BTC | 2.415% | (same asset) | measured (30 days to 2026-11-23) | 09 |
| Price drop that liquidates a 20× isolated long | n/a | ≈ −4.6% (1/20 − MMR) | MMR 0.4% assumed (tier 1) | 04 |
| …in typical daily moves | n/a | 4.6 / 2.415 ≈ 1.9, so < 2 | DERIVED | 04, 09 |
| Funding paid by an always-long position | 0 | ≈ 1,157 bps/yr of notional (2020-01-27 → 2026-11-16) | measured | 12 |
| …per 1,000 USDT held | 0 | ≈ 115 USDT/yr | DERIVED | 12 |
| Buy & hold CAGR, 2020-01-27 → 2026-11-16, with costs | 34.67% | 19.96% | measured | 12 |
| 1h SMA rule (D), cost drag | 10,929 bps/yr (fees + spread/impact) | 5,414 fees + spread/impact + 664 funding bps/yr | measured | 12 |
| 1w SMA rule (D), cost drag | 47 bps/yr | ≈ 1,091 bps/yr (23 + 1,068 funding) | measured | 12 |
| Leverage drift of a "1×" position | none | fixed-quantity buy & hold paying funding from margin was **liquidated on 2022-06-18 at ~18,422 USDT** | measured; MMR 0.4% assumed | 12 |
| Break-even holding time, perp vs. spot | | ≈ 10 bps saved ÷ (1,157 / 365 ≈ 3.2 bps/day) ≈ **3.2 days** | DERIVED; valid only if funding stays at its 2020–26 average | 07, 12 |

**How to read it.** The perp is about half as expensive **to trade** and about 3.2 bps/day
more expensive **to hold** (at the average funding). Any position held more than about 3 days is
cheaper on spot. At 20×, a drop of less than two typical daily moves is a liquidation. Even at 1×, funding paid from the margin slowly raises the
leverage until a deep drawdown liquidates it.

## 3. Decision 1: data and research (adopted)

- **Primary: Binance spot + USDⓈ-M.** The public API works from Mexico without a key. BTCUSDT spot
  history starts 2017-08-17 (04). The perp starts 2019-09-08, so the common window with spot, perp
  and funding starts 2020-01-27 (12).
- **Known Binance data issues (keep checking for them):**
  - `bookDepth` ±0.2% bands exist only from 2026-01-15 (08).
  - Frozen and broken `bookDepth` values: the bid side is stuck from the 2025-10-10 crash, plus
    other dropped days (08).
  - HTTP 418 means the IP is banned. The order-book collector stops instead of retrying
    (`src/data/order_book.py`). The OHLCV loader (`src/data/ohlcv.py`) still retries a 418 with
    backoff, which can make the ban longer (post-inspection note, not changed here).
- **Secondary, for cross-checks: Bybit.** Measured on 2026-11-30 03:16 UTC with
  `scripts/check_secondary_exchange_access.py`, ccxt, no API key, from this machine (output in
  `data/meta/`):

  | BTC/USDT:USDT perp | Bybit | Binance USDⓈ-M |
  |---|---|---|
  | Ticker, 200 funding rates, 1,000 1h candles, order book (50) | all OK | all OK |
  | Earliest funding time | 2020-03-25 16:00 UTC | 2019-09-10 08:00 UTC |
  | Earliest 1h candle | 2020-03-25 10:00 UTC | 2019-09-08 17:00 UTC (matches notebook 12) |
  | Funding interval detected | 8 h | 8 h |
  | Best bid/ask spread, one snapshot | 0.017 bps | 0.017 bps |

  So a Bybit cross-check can only cover 2020-03-25 onwards, two months shorter than the Binance
  perp window.
- **Why a second source:**
  - It separates **market moves** (seen on both exchanges) from **one exchange's anomalies**
    (outages, frozen books, local liquidation cascades).
  - It catches **data errors** in one feed.
- **Rule:** any strategy found on Binance data must have its fees, spread, funding and depth
  re-measured on the exchange where the money will go, before Phase 6.
- **Cost of being wrong:** low and reversible (loaders are behind ccxt; swapping the source is a
  re-download).

## 4. Decision 2: real money (PROVISIONAL)

**Filters (pass/fail), checked for a Mexican-resident account:**

1. The exchange's terms allow the **instrument** (not just the exchange) for that account.
2. Withdrawals are working on the networks that would be used.
3. There is a viable MXN on/off ramp.

**Ranking (only among exchanges that pass):** costs (re-measured, section 3 rule), liquidity,
counterparty record (hacks, proof of reserves, behaviour in crises), and a trade export ready
for SAT.

**Provisional choice: SPOT FIRST.** Perps only if a Phase 5 hypothesis needs them (carry, shorts)
**and** it passes the final test with real costs and funding. The exchange is chosen in Phase 6
among those that pass the filters. Being the data source does not make Binance the money venue.

## 5. Principles

- **Legal ≠ protected.** No rule was found that forbids an individual in Mexico from using foreign
  perps. Binance's SAT registration is an AML "actividad vulnerable" filing, not financial
  supervision. A balance on an exchange is an **unsecured claim on the exchange**.
- **Not restricted ≠ permitted.** A country missing from a restricted list is not the same as the
  terms allowing the product.
- **Contradictory sources** are settled by the primary source (terms, official page, own
  measurement) or recorded as UNRESOLVED. They are never settled by majority vote.
- **Counterparty risk has no stop.** Keeping 1,000 of 10,000 USDT on an exchange puts 10% of the
  capital at risk at once. The fixed-risk sizing scheme of notebook 11 risks 1% per trade.
- **Perps increase counterparty exposure by design.** The margin has to stay on the exchange.

## 6. Verification log

Date checked 2026-11-29 unless noted.

| Item | Finding | Status | Sources |
|---|---|---|---|
| Binance hack | 2026-10-29, ~$6.34B from hot wallets. Initial post-mortem 2026-11-03: a multi-month campaign targeting wallet engineers. 98% of affected tokens replenished by 2026-10-31 per Binance's report (an earlier secondary figure of ~95% is superseded by the primary). Withdrawals phased back from 2026-11-01; all hack-related suspensions lifted 2026-11-26 (25 days). USDC still restricted on Hedera, World Chain, Sonic. | verified | https://tech-insider.org/?p=53417 , https://fxnewsgroup.com/forex-news/cryptocurrency/binance-unveils-how-6-3-billion-hack-was-done/ , https://piqmarkets.com/story/binance-lifts-hack-related-withdrawal-suspensions-four-weeks-after-6-3b-theft , https://finance.biggo.com/news/fcd6e216-e68f-4bdf-9696-555f2140f685 |
| OKX perps for Mexican accounts | One source: perps available from Mexico. Another: OKX Bahamas serves Mexico. An earlier one: spot only. Resolve with OKX's terms/app in Phase 6. | **contradictory** | https://finantres.mx/?p=10491 , https://cryptowinrate.com/es/restricted-countries/okx/ , https://www.coinperps.com/learn/okx-restricted-countries |
| Bybit excluded jurisdictions | Mexico not listed. Official page versions differ (updated 2026-05-07 vs. 2026-10-16); aggregators count 14 vs. 16 countries. | **contradictory** (on the list; Mexico absent in all) | https://bybit.com/en/help-center/article/Service-Restricted-Countries , https://www.coinperps.com/learn/bybit-restricted-countries , https://datawallet.com/crypto/bybit-restricted-countries |
| Bitso perps | Aggregator announced for Q1 2026; later launched onchain.cc (self-custody; spot, perps, cross-chain swaps; beta Q1 2026). Mexico availability and routing unknown. | unverified | https://www.iproup.com/economia-digital/62315-bitso-lanza-su-propia-criptomoneda-y-anticipa-llegada-de-futuros-perpetuos , https://es.beincrypto.com/bitso-lanza-onchain-cc-trading-latam/ |
| Hyperliquid (DEX) | No KYC; terms exclude the US, Ontario and sanctioned jurisdictions. Checked 2026-11-18. | verified (secondary source) | https://www.datawallet.com/ru/crypto/hyperliquid-supported-and-restricted-countries |
| Taxes (Mexico) | Annual exemption: sources contradict (128,383 vs. 60,000 MXN). Nothing clear on perps → see an accountant before real money. Checked 2026-11-18. | **contradictory** | — |
| Reference futures fees, maker/taker | Binance 0.02/0.05%, OKX 0.02/0.05%, Bybit 0.02/0.055%. Checked 2026-11-18. | secondary | — |
| Bybit public API from this machine | All endpoints OK without a key (section 3). Measured 2026-11-30 UTC. | verified (measured) | `scripts/check_secondary_exchange_access.py` |

## 7. Risks and what would change each decision

| Trigger | Effect |
|---|---|
| Binance public API stops working from Mexico (HTTP 403/451, geo-block) | D1: Bybit becomes primary for new data; existing caches stay valid. No workarounds of geo-blocks. |
| Large gaps or broken values in Binance data | D1: cross-check the affected window on Bybit; drop or mark it, never fill it silently. |
| An exchange's terms change for Mexico | D2: re-run the filters; an exchange that fails is out, whatever its costs. |
| A withdrawal freeze (another hack or crisis) | D2: that exchange fails filter 2 until withdrawals work again; reduce any balance held there. |
| New Mexican regulation (Fintech law reform, stablecoin bill) | D2: re-check what is allowed and what is protected; may change the MXN ramp. |
| The accountant's view on perps | D2: if perps are unclear or costly to declare, spot only. |
| A winning Phase 5 strategy needs shorts or carry | D2: perps become a candidate, only after passing the final test with real costs and funding. |
| Funding regime change | D2: the 3.2-day break-even (section 2) moves. Funding is said to have been falling in 2025–26, but this repo has **not measured** that trend yet (flagged, open question). Re-measure before using perps. |

## 8. Summary

1. Data: Binance (spot + perp) as primary source + Bybit as secondary to separate the market from one exchange's quirks.
2. Real money (provisional): spot first; perps only if a Phase 5 hypothesis needs them and passes the final test with real costs and funding; exchange chosen in Phase 6 among those passing the filters (terms for Mexico, withdrawals, MXN).
3. Main risk: counterparty — legal ≠ protected and an exchange balance has no stop; perps worsen it (margin lives on the exchange, ~115 USDT/yr funding per 1,000, leverage drift).
4. What would change it: terms change for Mexico, a withdrawal freeze, new regulation, the accountant's view on perps, or a winning strategy that needs shorts or carry.
