Follows docs/evaluation-protocol.md v1.2 — complete its checklist.
# Experiment 34: F6.2 pooled · Extreme negative funding as a contrarian spot signal, BTC + ETH, 1d bars

<!--
Phase 6 plan B card (plan D10, D11). The pooled version of card 25 (`experiments/25_f62_extreme_funding.md`, sealed
748e45d): same 1d bars, variants, parameters, test window, folds and thresholds, now on two coins.
One other change: the training start (AM12).
Decisions: `experiments/pooling-decisions-f6.md` (U1-U21) and amendments 2, 3 and 4 of the plan (AM9-AM22), plan
version 1.4.
Order: pooling code and tests (M5, `7057bc8`) -> sections 0-5 of this card -> preflight notebook without outputs ->
review -> corrections -> seal -> preflight run. Section 5 is sealed with every criterion, the gate rules and empty
places for the preflight. After the preflight only these lines of section 5 are filled (AM7): the count table,
the missing-funding counts, the run status and route, the start and end stamps of the preflight, its pre-run
and run commits, and which N applies. Each of them is logged in section 8 as a deviation foreseen before the count
(protocol 8.1.c). The seal commit (AM14.2: the first one in which the three cards carry the same date and the same K)
is the pre-registration commit of protocol 8.1.c; after it nothing else in sections 0-5 changes, except the header's
Status and Related notebook(s), and those two only after the preflight has finished: until then the preflight checks
sections 0-5 byte by byte, Status included (AM14.3). Sections 6-9 are written after the seal and do not move it (AM14.4).
-->

## 0. Header

- **Experiment ID:** 34
- **Title:** F6.2 pooled · Extreme negative funding as a contrarian spot signal, BTC + ETH, 1d bars
- **Date created:** 2026-12-16 (local time)
- **Status:** sealed 2026-12-17 (seal 1); joint preflight 2026-12-17 (commit 77796ae) → `not run — N5 by design` (gate (b) fails for `f62_h30`); `phase label: not evaluable` (section 5: a card not run adds 0 trials and gets the label "not evaluable")
- **Related notebook(s):** `notebooks/34_36_phase6_preflight.ipynb` (preflight, counts only; run once on
  2026-12-17 05:59 UTC, commit `77796ae`); run notebook: none (the card is not run)
- **Branch / PR:** `feat/phase-6-m5-cards`
- **Converted from:** card 25 (F6.2, 1d, BTC only; not run — N5 by design, preflight 28 / 13 round trips)
- **Governed by** (Git blob sha256, `git show HEAD:<file> | sha256sum`, AM8), highest authority first:
  - `docs/evaluation-protocol.md` v1.2, section 12.2 for the pool
    (`1b1a6c64be491ce3902849d3eb7eb9089db48682bd1f61e166c369c68e2f808d`)
  - `experiments/phase-6-amendment-4.md`, AM20-AM22, plan version 1.4
    (`1e1580b1173cc1654190ac5b1a03c3dfdd2e2152aa1dd3409cd19826eb2dd895`)
  - `experiments/phase-6-amendment-3.md`, AM14-AM19 (`244854c176ff362378be3afb91ed3ff1c7888f8a062faaa3715672ffdd2f2325`)
  - `experiments/phase-6-amendment-2.md`, AM9-AM13 (`b5b4f9fb61d9ce98fff719f3f8c745a0d154af0fc01bde6bb31d2ff4ce78a89e`)
  - `experiments/phase-6-amendment-1.md`, AM1-AM8 (`9c6093f716aa9b78a2fba1a58cb65507f47fbd7b841ee3c11ce6f92530abd042`)
  - `experiments/phase-6-plan.md` (`61a5706bb7d11e88e7ed588eb04b8fe56d07d681085942fe00e41e9fbb6a7149`)
  - `experiments/pooling-decisions-f6.md`, U1-U21 (`eb188e46b282f0b9c342dea7c3549b46b5535eccc25b8f83bf9e2fe527775e6a`)
  - `experiments/cards-decisions-f6.md`, S1-S17, where U1-U21 do not change them
    (`1da82de80e6a89e144dd3778ab22c9efc5546430abd6d142aecdf15b1a1a8ca9`)
  - through U19, AM16 and AM22: `experiments/runs-decisions-f6.md`, T1, T3-T11
    (`c9a6262339eaa3593297083dd8ea9ee02e69c136cf7003df0207ab7b89b6512c`), and `experiments/runs-decisions-2-f6.md`,
    T13-T16 (`dd4844372f191854f704952a716f4476666b926dbc45f3e80fad6c038a927b67`)

  If this card differs from them, they win. When the cards are sealed, the Status line is exactly the one of AM14.1.

## 1. Hypothesis and economic rationale

> *Blocks HARKing (Hypothesizing After the Results are Known): the claim is fixed before the data speaks.*

- **Claim:** after a day whose funding is extremely negative relative to that coin's own past (crowded leveraged
  shorts), holding that coin's spot for a fixed number of days (10 or 30) earns more than chance, net of costs × 2,
  out of sample, in a pooled account of BTC and ETH. Testable form: the decision table of section 5.
- **Why the edge would exist:** crowded positions are fragile; very negative funding means shorts pay to stay short,
  and their forced covering (liquidations, squeezes) pushes the price up. Who loses: late leveraged shorts (model
  catalog, F6.2). Each coin has its own perpetual and its own crowd, so each sleeve reads its own funding.
- **Why two coins:** the same rule, unchanged, gets a second market, so the sample can grow without a new parameter.
  The pool is one experiment: the claim is about the **pooled account**, not about BTC or ETH alone (U11).
- **What would refute it:** with the minimum sample met, any failure of a criterion of the decision table (section 5)
  on the pooled account. Too few effective round trips is "inconclusive": it neither supports nor refutes the claim.

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 0-5 written on 2026-12-16 (local time), in this order:** after the two ETH data audits
  (`notebooks/28_phase6_m5_audit_eth_1d.ipynb`: dates, counts and quality checks only) and the pooling code with its
  tests on invented data (`src/pooled.py`, commit `7057bc8`), and **before** any signal, count, cost or result of a
  plan B card was computed on market data. Nothing in sections 1-5 was chosen after seeing such a number. They were
  corrected before the seal, after review R5 (`experiments/review-pooled-cards-f6.md`) and amendments 3 and 4; no
  variant, window, gate, threshold, seed or model changed, and no such number had been computed either.
- **What was already seen:** section 2b.
- **Order of the cards:** cards 34, 35 and 36 are written and sealed together (plan route step 6).

### 2b. Declarations D-1 to D-12

> *Everything known before the count, in one place. "Not applicable" keeps the numbering equal in the three cards.*
> *"D-n" here is a declaration of this card; "D10", "D14"... without a hyphen are decisions of the plan.*

- **D-1 · Plan A results were known.** The results of cards 31-33 (M4, 4h, all three labelled "nothing") were known
  when this card was written. The variants were already fixed (plan D10 and D11, before plan A ran); no variant,
  model, test window or threshold was chosen from those results (AM9.6).
- **D-2 · The BTC sleeve is not new evidence.** Of **these three models** on 1d bars, BTC **results** were seen only
  for card 26; for cards 25 and 27 only the BTC **counts** were seen (28 / 13 and 30 / 16 round trips) (AM9.5). Other
  rules were also seen **with results** on BTC 1d: the SMA (fixed SMA(20): notebooks 12, 17-19, card 22 and the
  benchmark row of cards 23, 24, 26 and 31-33; another 11 lengths: notebook 18; the choice among them: notebook 19),
  TSMOM(20) (card 23) and the z-score −2 / 0 (card 24). The BTC positions of each variant repeat those of card 25,
  without exception. The same three models were also seen **with
  results** on 4h BTC bars in cards 31-33. The trials are counted again, as new ones (plan D11).
- **D-3 · ETH had been seen, with no rule tested.** Final list, from a search for ETH in the code, text and saved
  outputs of every notebook up to 33:

| Notebook | What it showed of ETH | ETH dates seen (UTC, last day included) |
|---|---|---|
| 01 | 1d prices, volatility, biggest moves, correlation with BTC, volatility of a passive 50 / 50 BTC-ETH portfolio | 2018-01-01 → 2026-11-13 |
| 05 | Perpetual funding: values and their distribution | 2019-11-27 → 2026-11-16 |
| 06 | Spot order book | 2026-11-19, 22:00 → 22:45 |
| 07 | Execution cost of market orders on the spot order book | 2026-11-19, 22:00 → 22:45 (the snapshots of 06) |
| 08 | Order book and round-trip cost by hour; 1-minute candles (volume against liquidity) | order book 2026-11-21 → 2026-11-24 00:10; candles 2025-11-24 → 2026-11-23 |
| 09 | 1d and 1h volatility, tails, clustering, weekend effect, correlation with BTC | 2018-01-01 → 2026-11-23 |
| 15 | 1d and 1h return distribution, tails, concentration, VaR and ES; a description of the seen block | 2017-08-17 → 2025-11-30; seen block 2025-12-01 → 2026-11-30 |
| 16 | 1d stationarity, yearly statistics, rolling correlation and cointegration with BTC | 2017-08-17 → 2025-11-30 |
| 20 | Metadata only: dates, row counts, gaps | requests up to 2026-11-30 |
| 28 | Audit of the 1d candles and the funding (M5): dates, counts and gate results; no price or rate printed | 2017-08-17 → 2025-11-30 (funding from 2019-11-27) |

  Two more notebooks contain the word without ETH market data: 03 (an invented "ETH/USDC" pool) and 27 (text quoted
  from the plan). **No buy or sell rule was ever tested on ETH** (AM9.4). These looks are the reason for AM13. Notebooks
  01, 05-09 and 15 saw ETH **after** the development window (from 2025-12-01); no plan B card uses those dates.
- **D-4 · BTC and ETH were known to move together.** Their daily returns have a correlation of about 0.8 (0.79 in
  notebook 16, 2017-08 → 2025-11; also looked at in notebooks 01 and 09). So it was expected that the overlap rule
  (PC2) would remove many ETH round trips.
- **D-5 · The ETH spread and impact are an assumption.** The spread and impact of `src/costs.py` were measured on the
  BTC order book. Using them for ETH is an assumption of this test (U14, plan D6). Notebooks 07 and 08 did measure ETH
  order books, on snapshots taken in 2026-11, after the development window; the cost code does not use them.
- **D-6 · Order size and cost.** The fee (0.10 % per side) does not depend on the size. `costs.spread_impact_bps`
  (`src/costs.py`, line 96) gives spread + impact per side, in bps, from the size of the order: below 1,000 USDT it
  uses the 1,000 value; between the measured sizes 1,000 / 10,000 / 100,000 / 1,000,000 it is linear in log10(size);
  above 1,000,000 it keeps that last value. The values at 1,000 and 10,000 are equal, so **up to 10,000 USDT every
  order pays the same rate**; above 10,000 a small order pays a slightly lower rate than a large one. Two sleeves
  trade two smaller orders, so above that size the pooled account would pay slightly less impact than one account with
  the same money in one coin. Sleeves start at 500 USDT.
- **D-7 · Few union spells.** The random benchmark shuffles the in-market spells of the union (at least one coin
  long). With few of them there are few different shuffles, and the percentile against random says little. The number
  is reported; the label stays mechanical (U2). With **one single spell** (at least one coin always long) there is
  nothing to shuffle: every random account equals the strategy and criterion (iii) **always fails**. That is lack of
  variation, not evidence against the rule, and it is said so next to the result; the rule does not change (U2).
- **D-8 · First training window and purge.** The first fold trains from 2020-06-01 to 2020-12-30 (the last bar the
  in-sample backtest reads; its open is only the last price): **213 calendar days, about 7 months**. AM12 says "about
  6 months"; this line is the precision, and the amendment is not edited. Card 25 had 274 days (from 2020-04-01). The
  purge of 21 days in the table of U12 **does not act on fixed rules**: in `search.in_sample_run` (`src/search.py`,
  lines 380-389) only a refitted variant loses the purge. A fixed rule has no label that could leak; its in-sample
  backtest ends two days before the fold (`is_end = a - 2 * one_day`). With a 21-day purge the window would have ended
  on 2020-12-10 (193 days). One short window decides the variant of 2021.
- **D-9:** not applicable (card 35 only).
- **D-10 · The route was known before the count.** Card 35 passes (b) and (c) by arithmetic (U21), so it was known
  before the preflight that plan B goes to M6 with at least one card. The count only decides whether cards 34 and 36
  go with it. "Passes" means only that a card is worth measuring; it says nothing about whether it makes money.
- **D-11 · How far this card is from gate (b).** Every BTC round trip counts, so the BTC counts of Phase 5 (28 for
  `f62_h10`, 13 for `f62_h30`) already fix what ETH must add: **≥ 2** effective round trips in `f62_h10` and **≥ 17**
  in `f62_h30`. If one variant falls short, the card fails. No redesign and no layers (U15).
- **D-12 · Order.** 34 → 35 → 36 (U13). Every card that passes its gates runs, whatever the result of the card before
  it.

## 3. Data

> *Blocks data snooping: the out-of-sample window is fixed now, so it cannot be moved to where results look good.*

- **Source / exchange / symbols / quote currency:** Binance spot BTC/USDT and ETH/USDT, native 1d candles. The signal
  of each coin reads its own Binance USDⓈ-M perpetual funding (8-hourly prints). USDT not treated as USD. Each coin's
  rule reads only that coin's own data.
- **Files (the sha256 of a data file is that of its bytes on disk, as the notebook checks it):**

| Use | File | sha256 |
|---|---|---|
| Binance spot BTC/USDT, 1d candles | `data/16_btc_statistical_tour/binance_BTCUSDT_1d_2017-08-17_2025-11-30_last.parquet` | `73e802e2cf52a535d96fd56f63845a5b4abb956d358b675ba79e49b1e2009520` |
| Binance spot ETH/USDT, 1d candles | `data/16_btc_statistical_tour/binance_ETHUSDT_1d_2017-08-17_2025-11-30_last.parquet` | `b55795407b6f22523cc6e13350d3f15a11706157fadbbf2bf477c7a342064816` |
| Binance USDⓈ-M BTCUSDT funding prints | `data/16_btc_statistical_tour/binanceusdm_BTCUSDT_2019-09-08_2025-11-30_funding.parquet` | `ca0157f6e20a194de6a9938404bd9afe59eb367c135906711bf78ca46e6d0a3b` |
| Binance USDⓈ-M ETHUSDT funding prints | `data/28_phase6_m5_audit_eth/binanceusdm_ETHUSDT_2019-09-08_2025-11-30T2000excl_funding.parquet` | `5d13523737b0dd25cbf74ef8fb132c44b7bda656508617f331729368e7992d37` |

- **Frequency and window (UTC):** 1d bars (plan D10); section 3b.
- **Data gates:** gate (a) for ETHUSDT 1d (AM10) and the ETHUSDT funding gate (AM11) **passed** on 2026-12-17 UTC
  (2026-12-16 local time) (notebook 28, commit `c927342`).
- **Known data issues:** both coins have the same 3,028 daily candles, 2017-08-17 → 2025-11-30, none missing. Funding
  is missing before each perpetual existed. First day with three prints: BTC 2019-09-11, ETH 2019-11-28. ETH has 6,587
  of 6,587 expected prints from 2019-11-27 08:00 to 2025-11-30 16:00 UTC (notebook 28).
- **Missing data in one coin (U18):** that sleeve makes no decision, keeps its position and repeats its last equity;
  the other sleeve continues. Nothing is filled.
- **In-sample:** walk-forward; the only choice made in sample is which of the 2 variants trades each fold.
- **Out-of-sample (final test = the holdout, protocol section 10):** not touched in this experiment.
- **Validation inside in-sample:** walk-forward, annual calendar folds `[YYYY-01-01, YYYY+1-01-01)` from 2021-01-01 (5
  folds), the last one `[2025-01-01, 2025-12-01)`; expanding training window from `train_start` (main), rolling 2
  years (sensitivity, protocol 4.1.d).
- **One common variant per fold (U1):** in each fold every variant runs on the training window of both coins, 500 USDT
  each. The variant with the highest in-sample net annual Sharpe (costs × 1) **of the pooled account** is used for
  **both** coins. Exact tie → the first in the declared order; σ = 0 → not eligible.

### 3b. Exact dates

> *Blocks window shopping: the exact days are fixed before the run.*

- **Start (UTC):** 2021-01-01 00:00 (first out-of-sample day) · **End (UTC):** 2025-11-30 00:00 (its open is only the
  last price) · **Number of days:** 1,794 (common calendar days; never added across coins, PC1)
- **`train_start`:** 2020-06-01 for both coins (AM12: the first day of the first month that begins after the signal is
  defined for both coins; card 25 used 2020-04-01, inside the ETH warm-up)
- **First bar passed to the rule:** 2017-08-17 00:00 UTC, both coins.
- **Warm-up:** the percentile needs 180 past days with a defined value. First defined signal (DERIVED, no print
  missing in between): BTC at the close of 2020-03-09, ETH at the close of 2020-05-26 (AM12).
- **Non-candle inputs (protocol 1.2.c):** for each coin, `funding_day` =
  `features.daily_funding_signal(rates)["funding_day"]`, the sum of the 00:00, 08:00 and 16:00 UTC prints of day t
  (NaN with fewer than 3), joined with `features.join_non_candle(bars, series, "funding_day")` after
  `assert_no_holdout(series, require_dev=True)`. **Timestamp convention:** the funding of day t is known at the close
  of day t (its last print is 16:00); the 00:00 print of t+1 belongs to t+1.
- **Purge:** 21 days in the settings, as card 25; it has no effect on fixed rules (D-8).
- **The account starts in cash, with no position, at the start.**
- **Not the holdout:** "Development window only; the holdout (from 2026-12-01) and the seen block (2025-12-01 →
  2026-11-30) are not touched." Only the files above, none with a row on or after 2025-12-01.

## 4. Method

> *Blocks tuning after the fact: every parameter is written down before the first run.*

- **Rule:** for each coin, buy spot after an extreme-negative funding day and hold for H days; otherwise flat.
- **Exact variant** (`src/phase5_signals.f62_signal`, unchanged; as card 25):
  - p_t = `features.expanding_percentile(funding_day, min_periods=180)`: 100 × the share of that coin's past defined
    values (s < t) strictly below funding_day_t; NaN if funding_day_t is NaN or fewer than 180 past values.
  - trigger_t = (p_t ≤ 10); a NaN p_t is no trigger.
  - signal_t = 1 if a trigger happened at any close in [t − H + 1, t], else 0; NaN before the first defined p_t.
  - Call: `ps.f62_signal(bars, q=10, hold=H, min_periods=180, col="funding_day")`.
  - **Variants (declared order):** V1 `f62_h10` (H = 10), V2 `f62_h30` (H = 30). q = 10 and `min_periods` = 180 fixed.
- **Missing funding (U18):** never filled and never read as 0. A day without a value gives no new trigger and does not
  enter the percentile history; an open position keeps its term.
- **Rules with memory / state:** none (stateless given p); the percentile reads only the past.
- **Any other definition** (another q, H, `min_periods`, a rolling percentile, one coin reading the other's funding) =
  another trial (+1).
- **Timing:** signal computed at the close of bar t; executed at the open of bar t+1 (protocol 2.1.e).
- **Pooled account (PC1, U16; `src/pooled.py`):** two sleeves, **500 USDT in BTC and 500 USDT in ETH**. Each runs
  alone through the existing engine (`backtest.run_positions`: decide at the close of t, trade and value open to open,
  costs only when the exposure changes, `close_at_end` sells at the end). Nothing is ever moved between sleeves, also
  not across folds: **no rebalancing**. Idle USDT earns 0. Pooled equity of a day = the sum of the two sleeves; daily
  returns are computed from that sum, never as an average of the sleeves' returns.
- **Effective round trips (PC2, U17; `pooled.effective_round_trips`):** every BTC round trip counts 1. An ETH round
  trip counts 1 only if its interval [entry open, exit open) does not overlap any BTC one; **one common day is enough
  to count 0**; intervals that only touch do not overlap; a position still open at the end is closed there and follows
  the same rule.
- **Costs** (spot, the same function for both coins; D-5, D-6): fees taker 0.10 % per side, Binance VIP 0, no BNB
  discount (ASSUMED, `costs.FEE_SOURCE`); spread + impact `costs.spread_impact_bps` (source in
  `costs.cost_components()`); 20 bps per round trip at these sizes (plan D6); additional slippage 0 (ASSUMED); funding
  not applicable (spot). **Costs × 2** = every part doubled (protocol 2.3.a); the selection stays at × 1. Costs × 3
  does not apply to 1d bars (I8).
- **Sizing:** each sleeve all in or flat (f = 1), long only.
- **Risk controls:** kill switch at 30 % below the running peak of the **pooled** account, closing both coins,
  **sensitivity only** (U10): no verdict, DSR or label.
- **Benchmarks (U10):** (1) 500 + 500 bought and held, never rebalanced (I6); (2) the fixed SMA(20) on each sleeve,
  500 + 500; (3) random with the same exposure; (4) the max of N random.
- **Random moves both coins together (U2; `pooled.shuffle_union`):** what is shuffled are the spells of the **union**
  (at least one coin long). An in-market spell keeps the positions of both coins inside it, day by day; an
  out-of-market spell has both flat. So each coin's exposure and round trips, the days both are long and the effective
  round trips are kept. Shuffling each coin alone is reported as informative only, with the main seed.
- **Bias checks planned:** `backtest.assert_causal` on every rule and coin, inside the search; each rule receives the
  bars of one coin only, so it cannot read the other; percentile past-only; `join_non_candle` holdout check; Deflated
  Sharpe with N = the BTC counter after this card (floor).
- **Counters (protocol 5.2.e, PC3):** directional BTC (Binance BTCUSDT spot, development) and directional ETH (Binance
  ETHUSDT spot, development). Both get this card's trials; the N of the DSR is that of the higher one, BTC.

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample.*

### Gates (plan section 4, D5, D12; PC2; U7, U8, U15)

- **(a) Data:** passed (section 3).
- **(b) Count (N5 by design):** `oos_days ≥ 730` and **effective** round trips ≥ 30, per variant, each variant applied
  to both coins (`pooled.preflight` on `[2021-01-01, 2025-11-30)`, from positions only). A position open at the end
  counts as a round trip (S5).
- **(c) Cost:** for each variant and **each coin**, annual cost = **all** the round trips of that coin (also those
  that count 0 for (b), because they pay costs) / (1,794 / 365) × 0.40 % ≤ 25 %, exact arithmetic, unrounded; exactly
  25 % passes. A variant passes (c) only if both coins pass (U8).
- **Undefined position (U18, AM6):** an undefined executed position inside the window is a set-up error, not a gate
  failure: the notebook stops before printing any count.
- **If the notebook stops, and how to seal again (AM14, AM15; complete AM6).** Before any data file is opened the
  notebook checks the seal (`src/seal_check.py`): `src/`, `tests/`, `requirements.txt`, the notebook, the governing
  documents of section 0 and sections 0-5 of the three cards must be equal in the seal commit, in HEAD and on disk.
  (a) It stops, no count was shown and the fix touches no sealed file → fix, log it in section 8 of the three cards, run
  again, +0. (b) The same, but the fix touches a sealed file → **stop, the owner decides**; if approved, the error is
  fixed and tested with invented data only, logged in section 8, and the three cards are sealed again in one commit with
  K + 1; +0 if no rule changes, and a rule change follows S14 (+1 and a deviation). (c) The known answer fails → (a) or
  (b), according to the cause; the expected values, variants and windows are never changed to make it match. (d) A count
  was shown and the output is complete and correct → it is the result, even if a later line failed; not run again. (e) A
  count was shown and an error that could change it is found → **stop, the owner decides**; only the error is fixed, new
  seal K + 1, both counts are reported and the second one is declared "not blind".
- **One count only (AM15, protocol 4.3.b):** the preflight is one estimation. Once it has finished it is not run again,
  except in case (e). It computes everything before it prints any count.
- **Route (`pooled.route`):** decided **per card**; no variant is dropped after the counts, so **one failing variant
  fails the card**. Every (b) and (c) pass → "run" → M6. Any (c) fails → "not run — cost gate"; otherwise any (b)
  fails → "not run — N5 by design"; both → **out of plan B**. No redesign, no 1h bars and no F7.3 / F7.2 layers (U15).
  A card not run adds 0 trials and gets the label "not evaluable".
- **(d) Run:** a run labelled "nothing" or "not evaluable" (plan D13). If no plan B card is labelled "indications" or
  "pass", the phase goes to plan C (plan route step 6).

**Preflight counts (filled after the seal only, AM7; each filled line is logged in section 8 as a deviation foreseen
before the count, 8.1.c). ETH effective = the ETH round trips that count 1 for PC2:**

| Variant | Basis | Days | BTC | ETH | ETH effective | Total effective | BTC cost (%/year) | ETH cost (%/year) | (b) | (c) | Passes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| V1 `f62_h10` | counted | 1794 | 28 | 20 | 3 | 31 | 2.2787 | 1.6276 | yes | yes | yes |
| V2 `f62_h30` | counted | 1794 | 13 | 11 | 0 | 13 | 1.0580 | 0.8952 | no | yes | no |

- Days without funding per coin (before the first value / in the middle / after the last), whole series and window
  `[2021-01-01, 2025-11-30)`:
  BTC: whole series before 755, middle 0, after 0; window before 0, middle 0, after 0.
  ETH: whole series before 833, middle 0, after 0; window before 0, middle 0, after 0.
- **Run status and route:** `run_status 'not run — N5 by design' | route out of plan B | (b) fails: ['f62_h30'] | (c) fails: none`.
- **Preflight stamps (8.1.d):** start: 2026-12-17 05:59:58 UTC · end: 2026-12-17 05:59:59 UTC.
- **Pre-run commit and run commit of the preflight (8.1.b):** pre-run `4a8fefb757417c9ce5b851eece49c1488b63bf07`
  (seal 1; the HEAD printed by the notebook); run `77796ae469c21a8b61acab7ea1a09007ab67e57f`.
- **N that applies:** not applicable: the card is not run and adds 0 trials.

### Decision table (only if the card runs)

Written before running; computed with `verdict.verdict` from `verdict.criteria_from_report(rep,
sharpe_threshold=0.742, dsr_threshold=0.95, percentile_threshold=95, percentile_source="max of N, main")`.
Evaluated in this order:

| Outcome | Criterion |
|---|---|
| **Inconclusive** | the minimum sample fails in the run (protocol 4.3.b, PC2, `rep.n5`): < 730 calendar days of test or < 30 **effective** round trips of the stitched strategy (the forced exits count). Evaluated first. "Inconclusive" is not "refuted" and not "does not work". |
| **Confirmed** | all three at once, costs × 1, on the stitched out-of-sample **pooled account**: **(i)** net annual Sharpe > **0.742** (1.645 × 0.451, SE = 1/√(1,794/365), as card 25); **(ii)** minimum DSR over V (a) and V (b) ≥ **0.95**, N = the BTC counter after this card = **56** (floor: written "DSR ≤ x"); **(iii)** percentile ≥ **95** against the max of N random with N = 2 (the variants; main seed 34). |
| **Refuted** | any other case with the minimum sample met. |

- **Run against preflight:** the walk-forward picks one variant per fold, so the run's round trips can differ from the
  counts per variant. If the run gets fewer than 30 effective round trips: "inconclusive (N5)", label "not evaluable",
  and its 2 trials still count.
- **Costs × 2** enter through firmness (protocol 2.3.b): a "confirmed" at × 1 that fails at × 2 is "confirmed, at
  threshold", not "refuted"; the "net of costs × 2" of section 1 is read that way.
- **Firmness (protocol 8.3.c):** from `verdict()`. With the floor counter, (ii) is `upper_bound_only` when it passes
  (TX3), so a "confirmed" here can only be "at threshold". Sensitivities: everything `criteria_from_report` builds
  (log returns, costs × 2, seeds 134-434, bootstrap version of (i) with 20-day blocks, V (a), V (b)). An undefined
  sensitivity never helps firmness.
- **Mixed (8.4.b):** against 500 + 500 bought and held; shown next to any outcome.
- **Exposure:** the exposure of the pooled account is the share of the time with **at least one coin long**, not the
  share of the money invested. The exposure of each coin is reported apart.
- **Informative only:** results per coin (round trips, exposure, final balance; U11); gross round trips per coin; SR₀
  reference ≈ **1.046** (N 56) (SE 0.451; DERIVED with `metrics.expected_max_sharpe`, not fixed by U1-U21; the
  report's own SE governs (ii)); effective N; rolling 2-year walk-forward; walk-forward optimism; kill switch; Sharpe
  without the best year; net return per calendar year; number of union spells; each coin shuffled alone.
- **Phase label (plan D13):** `verdict.phase_label(run_status=verdict.RUN, verdict=v, **pooled.phase_label_inputs(rep,
  bars, n_final=N_final))` (`v` = the result of `verdict.verdict`), with the rules of `phase-5-plan.md` D10 unchanged.
  **Planned N_final** (AM18.1), fixed by the preflight: 54, +2 if card 34 passes its gates, +10 if card 35 passes, +2 if
  card 36 passes (68 if the three pass); each run computes its label with it.
  **Every outcome is labelled "not evidence of edge"; no outcome authorizes real money.**
- **If a card that passed never starts its main computation (AM18, AM21):** it adds 0, and the labels of the finished
  cards are **also** computed with N_final = 54 plus only the trials of the cards whose main computation started (D13,
  T15; same seed and repetitions). Both labels are reported and **the more severe one is the official one**: nothing, not
  evaluable, indications, pass, from more to less severe. A card may be left out only for a technical reason (AM17 c),
  never because of the result of another card.
- **If two or more cards are labelled "indications" or "pass" (U20):** each goes to M8 with its own label; they are
  not combined and the better number is not picked.

### 5a. Pre-fixed outcomes and tolerance

- **Pre-fixed outcomes (closed list):** not run — N5 by design; not run — cost gate (both → out of plan B); run:
  inconclusive (N5); confirmed (at threshold); refuted (firm or at threshold); each run outcome with the "mixed" flag
  and its phase label (pass / indications / nothing / not evaluable). Nothing is decided after seeing the results.
- **Runs that end without a label (AM17, AM20, AM21; part of the closed list):**
  - no variant is eligible in some fold (every in-sample Sharpe undefined), in the main walk-forward or
    in the rolling sensitivity, and the report cannot be completed →
    **not evaluable — no eligible variant**;
  - there is a verdict but the phase label cannot be computed → **not evaluable — label undefined**; the verdict is
    reported. This decides the label: it is not sent to the owner (AM20);
  - the three attempts are used up, or the owner decides not to make a fix that touches `src/`, `tests/` or a rule →
    **not evaluable — technical**.

  In the three cases the card is finished (T13), nothing is changed to obtain a label and the next card can start. Its
  trials count in full if its main computation started; if it never started, even after three attempts, it adds **0**
  (T4, AM21). "Not evaluable" does not mean "does not work".
- **Tolerance:** none for the result (no known answer). The preflight has one known answer: the gross BTC counts of
  cards 25 (28 / 13) and 27 (30 / 16), same definition and window; if they differ, the notebook stops before it reads
  any ETH table.
- **Source of 0.742:** 1.645 × 0.451, with 0.451 = 1/√(1,794/365) (card 25; U12).

## 5b. Trials

> *Blocks selection bias: count the tries BEFORE running.*

- **Written on:** 2026-12-16 (local time) *(before the preflight and before any run)*
- **Unit:** trial = one variant of the pooled rule evaluated once (one per variant, not one per coin).
- **N (this experiment):** **2** if it runs (`f62_h10`, `f62_h30`); **0** if not run.
- **Selection criterion:** in each fold, the highest in-sample net annual Sharpe of the pooled account (costs × 1).
- **BTC counter before:** ≥ 54. **After, if it runs:** **≥ 56** (the N of the DSR; the DSR is an upper bound).
- **ETH counter:** ≥ 2 before plan B (AM13), plus the same additions. It does not enter the N: a pooled experiment
  uses the highest counter among its coins (PC3).
- **When the trials count (T4, U19, AM21):** from the start of the main computation on real data, even if it is
  interrupted or fails later. If it never starts, the card adds 0.
- **Cumulative trials on the SAME dataset:** see `experiments/trial-counter.md`. The row of this card will state both
  counters, BTC and ETH, and the note on the ETH counter is updated in the same commit (AM19).

## 5c. Seeds and report settings

- **Seeds (U13):** main = 34; sensitivity = 134, 234, 334, 434.
- **Report settings (M6, only if the card runs; signatures checked against the code of `7057bc8`):**

```python
from src import pooled, verdict
from src import phase5_signals as ps
from src.search import Variant

variants = [Variant(f"f62_h{h}", rule=lambda b, h=h: ps.f62_signal(b, q=10, hold=h, min_periods=180,
                                                                  col="funding_day"))
            for h in (10, 30)]
rep = pooled.build_pooled_report(
    bars, variants,
    test_periods=[("2021-01-01", "2022-01-01"), ("2022-01-01", "2023-01-01"), ("2023-01-01", "2024-01-01"),
                  ("2024-01-01", "2025-01-01"), ("2025-01-01", "2025-12-01")],
    train_start="2020-06-01", seeds=[34, 134, 234, 334, 434], n_trials_after=56, counter_is_floor=True,
    purge_days=21, rolling_years=2, sharpe_threshold=0.742, dsr_threshold=0.95, percentile_threshold=95,
    n_reps=1000)
crit = verdict.criteria_from_report(rep, sharpe_threshold=0.742, dsr_threshold=0.95, percentile_threshold=95,
                                    percentile_source="max of N, main")
v = verdict.verdict(crit, n5=rep.n5, mixed=rep.base["mixed"]["mixed"])
label = verdict.phase_label(run_status=verdict.RUN, verdict=v,
                            **pooled.phase_label_inputs(rep, bars, n_final=N_FINAL))
```

  `bars` = `{"BTC": ..., "ETH": ...}`, the 1d candles of section 3, each with its own `funding_day` column.
  No refit, so no label horizon. `N_FINAL`: section 5, phase label.
- **Run decisions that apply (U19, AM16, AM22), as written for cards 31-33 and as corrected by T13-T16, reading 34-36
  where they say 31-33:** T1 (the run notebooks of **all** the cards that pass the gates are committed without outputs
  before the first one is run); T3 (the label's extra simulation: 1,000 repetitions, main seed); T4 with AM21 (when trials
  count); T5 (every computation first, results only at the end); T6 (an external interruption: run again at the same
  commit with the same seeds, +0); T7 and T14 (fix only the error, +0, at most 3 attempts per card; a fix that touches
  `src/`, `tests/` or a rule → **stop, the owner decides**); T8 (rehearsal of each notebook on invented data, outside the
  repo, before its pre-run commit); T9 (one launcher, fixed order: a result never stops the chain, a technical failure
  does); T10 (the notebook checks the data hashes and the code against the seal); T11 read with AM20 (the label cannot be
  computed: the notebook warns, shows everything else and the other cards continue; the label is "not evaluable — label
  undefined"); T13 (a finished card is never run again); T15 (what N is if a card never starts its main computation); T16
  (display only: nothing is cut, and the two values of N are explained). T2 is replaced by AM18 and T12 does not apply
  (no layers, U15). What depends on something that exists only in plan A is settled in M6's own decisions file, written
  before the first run (AM16).
- **Code pin:** the full repo commit of M6's pre-run (it must not change `src/` or `tests/` relative to the seal,
  except as logged in section 8); recorded in section 7 and asserted in the run notebook.
- **Definitions (protocol v1.1, v1.2):** B1-B9 of the template apply as rules.

## 6. Variants log

not applicable: not run — N5 by design (joint preflight, seal 1); the main computation never started and the card adds 0 trials

## 7. Results

not applicable: not run — N5 by design (joint preflight, seal 1); the main computation never started and the card adds 0 trials

## 8. Deviations (post-inspection)

### 8.1 Lines filled after the seal (foreseen deviations, AM7, protocol 8.1.c; 0 trials)

After the single preflight run (`notebooks/34_36_phase6_preflight.ipynb`, run commit `77796ae`, seal 1 `4a8fefb`), only
the lines that AM7 lists were filled, with the numbers copied as the notebook printed them, plus Related notebook(s).
Each was foreseen before the count. Nothing else in sections 0-5 changed, Status included.

| Line | Filled with |
|---|---|
| Related notebook(s) (header) | the preflight run (date and commit) and the run notebook: none |
| Count table (§5), V1 `f62_h10` | 1794 / 28 / 20 / 3 / 31 / 2.2787 / 1.6276 / yes / yes / yes |
| Count table (§5), V2 `f62_h30` | 1794 / 13 / 11 / 0 / 13 / 1.0580 / 0.8952 / no / yes / no |
| Days without funding (§5) | BTC: whole series before 755, middle 0, after 0; window before 0, middle 0, after 0. ETH: whole series before 833, middle 0, after 0; window before 0, middle 0, after 0 |
| Run status and route (§5) | run_status 'not run — N5 by design', route out of plan B, (b) fails: ['f62_h30'], (c) fails: none (as printed, with "\|" between them) |
| Preflight stamps (§5, 8.1.d) | start: 2026-12-17 05:59:58 UTC · end: 2026-12-17 05:59:59 UTC |
| Pre-run commit and run commit (§5, 8.1.b) | pre-run `4a8fefb` (seal 1; HEAD printed by the notebook), run `77796ae` |
| N that applies (§5) | not applicable |

*Note (2026-12-22, Phase 7 M6): "Status included" above describes the fill commit and was true then. The Status changed
later, when Phase 6 closed (`experiments/trial-counter.md`, closing note of Phase 6). Nothing is re-graded.*

## 9. Conclusion

not applicable: not run — N5 by design (joint preflight, seal 1); the main computation never started and the card adds 0 trials
