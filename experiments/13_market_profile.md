# Experiment 13: Market profile of BTCUSDT (Binance spot + USDⓈ-M perp)

<!--
Pre-registration template. Copy to experiments/<NN>_<short_name>.md.
Write sections 1, 3, 4 and 5 BEFORE writing any code or looking at any result.
Each section starts with the researcher bias it blocks; keep those lines when you copy the template.
-->

## 0. Header

- **Experiment ID:** 13
- **Title:** Market profile: BTCUSDT on Binance spot and USDⓈ-M perpetual (Phase 1 deliverable)
- **Date created:** 2026-11-30
- **Status:** done (**DESCRIPTIVE**, not predictive)
- **Related notebook(s):** `notebooks/13_market_profile.ipynb`
- **Branch / PR:** `feat/13-market-profile`

## 1. Hypothesis and economic rationale

> *Blocks HARKing (Hypothesizing After the Results are Known): the claim is fixed before the data speaks.*

- **Claim:** None. This is a descriptive profile (spread and depth, liquidity by hour, volatility,
  regime, costs, funding), not a test of a claim.
- **Why the edge would exist:** Not applicable: no strategy and no edge are studied.

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3, 4 and 5 written before any code or results?** no — date: 2026-11-30
- No prior hypotheses were recorded → **EXPLORATORY**. The results describe the market; they
  cannot confirm anything, and no result is framed as confirming an expectation.

## 3. Data

> *Blocks data snooping: the out-of-sample window is fixed now, so it cannot be moved to where results look good.*

- **Source / exchange / symbols / quote currency:** Binance spot BTC/USDT and Binance USDⓈ-M
  BTCUSDT perpetual (quote USDT; USDT is not treated as USD). Bybit BTCUSDT linear perpetual for a
  funding cross-check only.
- **Frequency and window (UTC); as-of 2026-11-30 00:00 UTC:**
  - A: live REST snapshots, 2026-11-30 from 03:50 UTC, ~30 min, every ~10 s (spot `limit=5000`,
    perp `limit=1000`) — one session; perp `bookDepth` (~30 s) 2025-11-24 → 2026-11-28 plus what is
    left of notebook 08's 2025-10-06 → 10-15 slice: only 10-06 → 10-09 (10-10 → 10-15 all excluded).
  - B: spot 1-minute candles 2025-11-30 → 2026-11-29 (365 days, data.binance.vision).
  - C, D: spot daily candles 2017-08-17 → 2026-11-29 (ccxt).
  - E, F: Binance funding 2019-09-10 → 2026-11-29 (7,913 periods); Bybit 2020-03-25 16:00 →
    2026-11-29 (7,321 periods).
- **Known data issues:** `bookDepth` is undocumented (meaning validated in notebook 08); ±0.2% bands
  only from 2026-01-15; frozen bids on 2025-10-10/11 (excluded) and other frozen/broken days
  excluded by notebook 08's rule: 2025-10-12 → 10-15, 2026-03-20, 2026-04-22 and the block
  2026-09-03 → 09-11 (9 days); `bookDepth` for 2026-11-29 not yet published (history ends
  2026-11-28). No missing spot minutes or days in the windows used.
- **In-sample:** not applicable (nothing is fitted).
- **Out-of-sample (final test):** not applicable (nothing is tested).
- **Validation inside in-sample:** not applicable.

## 4. Method

> *Blocks tuning after the fact: every parameter is written down before the first run.*

- **Rule:** No trading rule. Descriptive statistics only. Regime labels reuse notebook 10's
  past-only rules unchanged (MA200 with ±2% band; drawdown −10% / −30%; past-only σ30 with expanding
  terciles, ≥ 365 values). Volatility: simple returns, rolling 30-day σ, × √365 (notebook 09).
- **Timing:** Not applicable (no orders). Past-only labels and percentiles use data up to day t only
  (truncation test: 0 label changes).
- **Costs** *(from `src/costs.py`)*:
  - Fees (maker/taker): **assumed**, Binance VIP 0, taker both sides, no BNB discount (spot 10/10 bps,
    perp 2/5 bps per side).
  - Spread: **measured** (notebook 07, 2026-11-19 22:00–22:45 UTC) and re-measured live in section A.
  - Slippage: **measured** book walk (lower bound: the book does not react to our order).
  - Funding (perpetuals; 8 h interval; positive rate = longs pay shorts): **measured**, (a)
    2020-01-27 → as-of and (b) 2025-11-30 → as-of; mean rate × 3 per day.
  - Cost of capital: **not modeled** (spot ties up the full notional, the perp only margin; idle
    margin and liquidation risk are left out).
- **Sizing:** Not applicable. Holding-cost example: 1,000 USDT long, constant notional (assumption).
- **Risk controls:** Not applicable (no strategy).
- **Benchmarks:** Not applicable (no strategy).
- **Bias checks planned:** look-ahead (truncation test on regime labels; past-only percentiles),
  data-quality checks (missing candles, funding intervals, cumulative bookDepth), cross-check of
  volatility against notebook 09 and of daily closes against notebook 10's cache.

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample.*

| Outcome | Criterion |
|---|---|
| **Supports** the hypothesis | Not applicable: no hypothesis (EXPLORATORY, descriptive). |
| **Refutes** the hypothesis | Not applicable. |
| **Inconclusive** | Not applicable. |

## 6. Variants log

> *Blocks hidden multiple testing. With n independent variants and no edge, P(at least one looks significant at 5%) = 1 − 0.95^n
> (n = 10 → 40%, n = 20 → 64%). Correlated variants inflate this less, but every variant still counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Single descriptive run | 2026-11-30 | Phase 1 deliverable | See section 7 |

- **Total variants tried (n):** 1 (no strategy variants; nothing was tuned).

## 7. Results

> *Blocks cherry-picking: every question gets a figure, a sample size, and an honest source label.*

### Findings

| Question | Figure | n (observations or episodes) | Measured vs. assumed |
|---|---|---|---|
| A: Live spread (median) and depth ±0.1% both sides | spot 0.002 bps, 10.0 M USDT; perp 0.017 bps, 28.3 M USDT | 180 / 180 snapshots, 2026-11-30 03:50–04:20 UTC (one session) | measured |
| A: Live half spread + impact at 1M vs costs.py (per side) | spot 1.087 vs 1.374 bps; perp 0.811 vs 0.627 bps | same session; costs.py: 270 snapshots 2026-11-19 | measured (both); lower bound of slippage |
| A: Perp depth ±1% both sides, median of daily medians; last 7 days vs the earlier days | 341.9 M USDT; last 7 d 271.6 (p14 of the earlier days); in BTC 4,598; last 7 d 4,483 (p45) | 358 days, 2025-11-24 → 2026-11-28 | measured (bookDepth, meaning validated in nb 08) |
| B: Most / least active hour of the week (spot volume) and stability of the hourly profile | Fri 14 UTC vs Sat 20 UTC: × 7.2; median month-to-month rank corr: volume 0.78, range 0.70 | 8,760 hours, 2025-11-30 → 2026-11-29; 12 months | measured |
| C: Current 30-day σ (annualized, √365, window includes day t) and its percentile | 45.3% (daily 2.37%); p32 full history, p32 past only | 3362 daily values, 2017-09-16 → 2026-11-29 | measured; √365 is a convention |
| D: Current regime (trend / drawdown / volatility) | below MA / deep bear (-51.9%) / low | labels from 2017-08-17 to 2026-11-29 | measured with past-only rules (thresholds are choices from nb 10) |
| E: Round trip at 1k: spot vs perp (taker, VIP 0) | 20.00 vs 10.02 bps | costs.py (nb 07 window) | fees assumed + spread/impact measured |
| E: Funding of a long (bps / day): (a) from 2020-01-27, (b) last 12 months | (a) 3.16, (b) 0.96 | (a) 7497 periods from 2020-01-27; (b) 1095 from 2025-11-30 | measured |
| E: Break-even holding time, spot vs perp | (a) 3.2 days, (b) 10.4 days | from the two rows above | DERIVED |
| F: Binance funding, annualized mean by year (bps / yr) | 2019*: 748, 2020: 1719, 2021: 3061, 2022: 416, 2023: 787, 2024: 1192, 2025: 513, 2026*: 338 | 7,913 periods, 2019-09-10 → 2026-11-29 (* partial) | measured |
| F: Binance vs Bybit 8 h funding | corr 0.67; Binance − Bybit -151 bps/yr | 7,321 matched periods, 2020-03-25 16:00:00+00:00 → 2026-11-29 16:00:00+00:00 | measured |

Source: `data/13_market_profile/outputs/findings_20261130T180059Z.csv` (gitignored), same table as the notebook's Findings.

### In-sample

Not applicable (descriptive; no strategy).

### Out-of-sample

Not applicable (descriptive; no strategy).

### Bias checks done

- [x] No look-ahead (regime labels recomputed on data up to 2025-11-29: 0 changes; percentiles
  "past only" use strictly earlier days)
- [x] No survivorship bias (one asset chosen in advance, BTC; nothing selected by performance)
- [x] Costs realistic (fees assumed VIP 0; spread/impact measured; funding measured; slippage is a lower bound)
- [x] Variants counted (n = 1; no Deflated Sharpe needed)

## 8. Deviations (post-inspection)

> *Blocks silent revisions: anything decided after seeing results is labeled, explained, and stays secondary.
> The pre-specified version remains the primary result.*

| Change (post-inspection) | Reason | Effect on result |
|---|---|---|
| `bookDepth` history ends 2026-11-28 | the 2026-11-29 file was not yet published | one day less of perp depth history |
| B: month-to-month stability uses calendar months with ≥ 28 days (2025-12 → 2026-11) | the window starts 2025-11-30, so 2025-11 has one day | 12 months compared instead of 13 |
| B: post-hack weeks kept (notebook 08 removed them) | a profile of the whole year; a check without them is printed | hour-of-day rank corr with vs without them: 0.998 (volume), 1.000 (range) |
| F: Binance vs Bybit compared on timestamps floored to the hour | funding times are a few ms after the hour on Binance | all 7,321 Bybit periods matched |
| A.3: the last 7 days of perp depth are ranked among the **earlier** daily medians (2025-11-24 → 2026-11-21), not among all days including themselves | review (2026-11-30): a value should not be compared with itself | percentile p15 → p14 |
| A.2/A.3: perp depth also shown in BTC (USDT ÷ that day's spot close) | owner request after reading: is November's drop in USDT depth explained by the price? | in BTC the last 7 days are p45 (vs p14 in USDT): the drop follows the price |
| Notebook executed with a small `jupyter_client` runner instead of nbconvert | nbconvert is not installed in the venv (no new packages without confirmation) | none on the numbers |

## 9. Conclusion

> *Blocks recency and narrative bias: the verdict is judged against section 5 only, not against how the results feel.*

- **Verdict:** not applicable — EXPLORATORY, descriptive profile; nothing is supported or refuted.
- **Multiple testing:** n = 1; nothing tuned.
- **Key takeaways** *(max 5, each backed by a number):*

1. **Spot vs perp is decided by how long you hold, and the break-even depends on the funding window.**
   At 1,000 USDT, a taker round trip costs **20.00 bps** on spot vs **10.02 bps** on the perp (VIP 0,
   assumed fees). A long on the perp paid **3.16 bps/day** of funding over 2020-01-27 → as-of, but
   only **0.96 bps/day** over the last 12 months. DERIVED break-even: **3.2 days** with (a), **10.4 days**
   with (b). Held one year, 1,000 USDT costs **2.00 USDT** on spot vs **116.19** (a) or **36.21** (b) on
   the perp (table E3). Trading costs and funding only: the cost of capital (spot ties up the full
   1,000 USDT, the perp only margin) and liquidation risk are not included (Limitations).
2. **Funding moves a lot from year to year.** Binance's annualized mean was **3,061 bps/yr** in 2021,
   **416** in 2022 and **338** in 2026 (partial, to 11-29); negative periods ranged from **7.3%** (2021)
   to **23.5%** (2026). On the same **7,321** 8-hour periods, Bybit's rates correlate **0.67** with
   Binance's and have the same sign **81.7%** of the time; overall Binance paid **151 bps/yr less**.
   That gap comes from 2020–2021 (**−397** and **−769 bps/yr**); from 2024 on, the yearly gap is
   at most **53 bps/yr** in absolute value (2024 −6, 2025 +1, 2026 +53).
3. **One live session, at a quiet hour, compared with `src/costs.py`'s measured values.** **180**
   snapshots per market on 2026-11-30 03:50–04:20 UTC (Sunday evening in Mexico City; the 03 and 04
   UTC hours trade **0.81×** and **0.78×** the volume of an average hour). `costs.py` was measured on
   Thursday 2026-11-19, 22:00–22:45 UTC. Median spreads were **0.01 USDT** spot and **0.10 USDT** perp,
   equal to the smallest price step seen in each book (**0.0017** and **0.0165** bps). Half spread +
   impact per side at 1M: spot **1.09** bps vs **1.37** in `costs.py` (**−21%**), perp **0.81** vs
   **0.63** (**+29%**); in absolute terms both gaps are under 0.3 bps, against taker fees of 10 (spot)
   and 5 (perp) bps per side. Perp ±1% depth over the last 7 days (**272 M USDT**) was at **p14** of the
   earlier daily medians since 2025-11-24 (median of the whole window **342**), but in BTC it was
   **4,483 BTC**, at **p45** (window median **4,598**): the drop in USDT follows the price (spot close
   ×0.80 the window median), not fewer BTC in the book.
4. **Volatility is below its usual level; the regime is a downtrend.** The 30-day σ is **45.3%**
   annualized (daily **2.37%**), **p32** of its own past and below the full-history median of
   **54.8%**. On 2026-11-23 it is **46.1%**, the same as notebook 09. Past-only labels on 2026-11-29: **below MA200**
   (close **16.3%** under it), **deep bear** (**−51.9%** from the 124,659 high of 2025-10-06), **low**
   volatility. Deep bear covers **65.1%** of all days since 2017. The *low* label is marginal: the
   past-only σ is **44.8%** (window ends the day before; section C's 45.3% includes the day) against a
   lower tercile of **45.9%**, and the label switched to *low* on 2026-11-29 itself.
5. **Spot activity peaks on weekdays around 14:00 UTC (08:00 Mexico City), and the hourly ranking mostly repeats from month to month.** The 14 UTC hour has
   **1.92×** the volume of an average hour. Weekend hours trade about half of weekday hours (Sat
   **22.8** vs Mon–Fri **44.8–47.0** M USDT per hour). The busiest cell (Fri 14 UTC) has **7.2×** the
   volume of the quietest (Sat 20 UTC). Median month-to-month rank correlation of the hourly profile:
   **0.78** for volume, **0.70** for range; the least typical month was 2026-01 (volume rank corr
   **0.39** with the other months pooled).

- **What would change my mind:** this is a description, so "change" means "re-measure": funding moves
  the spot/perp break-even, so it should be re-measured before any perp decision; the live book was one
  half hour.
- **Next step:** Phase 2 (data science for finance). Re-run this profile (new as-of) before Phase 4
  backtests use `src/costs.py`.
