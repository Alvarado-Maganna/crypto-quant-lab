# Experiment 12: cost and timing sensitivity of a dumb SMA rule

<!--
Pre-registration template. Copy to experiments/<NN>_<short_name>.md.
Write sections 1, 3, 4 and 5 BEFORE writing any code or looking at any result.
Each section starts with the researcher bias it blocks; keep those lines when you copy the template.
-->

## 0. Header

- **Experiment ID:** 12
- **Title:** How much of a backtest result comes from same-bar execution and from ignoring costs?
- **Date created:** 2026-11-29
- **Status:** done *(exploratory method-sensitivity measurement, not a strategy search)*
- **Related notebook(s):** `notebooks/12_cost_and_timing_sensitivity.ipynb`
- **Branch / PR:** `feat/12-cost-and-timing-sensitivity`

## 1. Hypothesis and economic rationale

> *Blocks HARKing (Hypothesizing After the Results are Known): the claim is fixed before the data speaks.*

- **Claim:** No prior hypotheses were recorded. The notebook measures (a) the return produced by
  crediting a bar's own return to a signal computed from that bar's close (same-bar execution),
  (b) the drag of real costs, and (c) the trading frequency at which "beats buy & hold" turns
  into "loses".
- **Why the edge would exist:** Not applicable. The rule is deliberately dumb and is not expected
  to have an edge; it is the "simple model" of CLAUDE.md rule 5, used here as a measuring stick
  for method errors.

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3, 4 and 5 written before any code or results?** Sections 3 and 4 (data, split,
  rule, costs) were fixed on 2026-11-29 before any backtest was run. There is no claim to test.
- No prior hypotheses were recorded. The experiment is **EXPLORATORY** (its results generate
  ideas; they cannot confirm anything).

## 3. Data

> *Blocks data snooping: the out-of-sample window is fixed now, so it cannot be moved to where results look good.*

- **Source / exchange / symbols / quote currency:** Binance spot BTC/USDT and Binance USDⓈ-M
  BTCUSDT perpetual (last-trade price), 1h candles via ccxt (`src/data/ohlcv.py`); BTCUSDT
  funding rates from `GET /fapi/v1/fundingRate` (notebook 05's cache, extended to the end of the
  window with the same loader, `src/data/funding.py`). USDT is treated as the unit of account;
  it is not converted to USD.
- **Frequency and window (UTC):** 1h candles, spot from 2017-08-17 04:00, perpetual from its
  first candle (2019-09-08 17:00), both to 2026-11-28 23:00 (the last complete hour before the
  run). Resampled to 4h, 1d (days close at 00:00 UTC) and 1w (weeks start Monday 00:00 UTC);
  partial first/last bins dropped.
- **Known data issues:** Binance outages leave missing hours (counted in the notebook, not
  filled). Kline timestamps are Unix ms, open time. Funding times are Unix ms, a few ms after the
  hour. Single exchange, single coin: survivorship is not a concern for BTC itself, but the result
  is about BTC only.
- **In-sample:** 2017-08-17 → 2023-12-31. Because the same 20-bar SMA must exist at every
  frequency (20 weeks of warm-up on 1w), evaluation starts at the first Monday where all four
  frequencies have a signal under both timings: **2018-01-08 (spot)** and **2020-01-27 (perp)**
  (computed in the notebook; an earlier hand estimate of 2018-01-01 forgot the extra bar of the
  next-open timing). Every frequency ends at the last complete week, **2026-11-16**, so all
  frequencies of a venue cover identical calendar time.
- **Out-of-sample (final test):** 2024-01-01 → 2026-11-16 *(reported once, together with in-sample
  and full sample; nothing is fitted, so it is a robustness check, not a model test)*.
- **Perp comparisons:** only on the window where spot, perp and funding all exist:
  2020-01-27 → 2026-11-16.
- **Validation inside in-sample:** none; nothing is fitted.

## 4. Method

> *Blocks tuning after the fact: every parameter is written down before the first run.*

- **Rule:** long (exposure 1.0) if close > SMA(20 bars) of closes, else flat. Long/flat, no shorts,
  no stops, 1x (no leverage, so no liquidation is possible). The same 20 bars at 1h, 4h, 1d, 1w.
  Not tuned.
- **Timing (four versions per frequency and venue):**
  - A: same-bar, zero costs. B: next open (t+1), zero costs.
  - C: same-bar, real costs. D: next open (t+1), real costs (the honest one).
  - Same-bar: the position decided at the close of bar t earns `close[t] / close[t-1] - 1`.
  - Next open: decided at the close of t, bought/sold at the **open of t+1**; the segment's return
    is `open[t+2] / open[t+1] - 1`. Costs are paid at that open, on that notional.
  - A − B = same-bar inflation; B − D = cost drag (CAGR difference, pp/year and bps/year).
- **Costs** (`src/costs.py`; taker on every side):
  - Fees: spot 0.10% / 0.10%, perp maker 0.02% / taker 0.05% — **assumed** (VIP 0 schedule, notebook 07).
  - Spread + impact: **measured** in notebook 07 (order-book walk, 270 snapshots, 2026-11-19),
    per side = half the round trip, interpolated in log-size between 1k / 10k / 100k / 1M USDT.
    Above 1M the 1M value is used (a lower bound) and the share of volume above 1M is reported.
  - Slippage beyond the book walk: an optional stress add-on in bps per side, **assumed**, default 0
    (sensitivity only).
  - Funding (perp): **measured**, actual Binance timestamps and rates; charged on the position held
    just before each funding time (an order triggered by a close at τ arrives after τ); positive
    rate → longs pay. Notional at τ = quantity × last-trade price at τ (Binance uses the mark
    price; the difference is reported).
- **Sizing:** `src/sizing.py` `fraction_all_in` (100% of current equity), capped so notional +
  cost ≤ equity, as in `sizing.simulate`. Initial equity 10,000 USDT. Size sensitivity (D only):
  1k / 10k / 100k / 1M USDT initial equity.
- **Risk controls:** none in the rule (this is a measurement, not a strategy to trade).
- **Benchmarks:** buy & hold (one entry cost, same timing and venue; with zero costs for A/B and
  real costs, including perp funding, for C/D); random long/flat with the same number of trades,
  time in market and turnover as D (1,000 draws, seed 12, D's costs); the SMA rule is itself the
  simple model.
- **Sensitivities:** flat round-trip cost grid 0 / 5 / 10 / 20 / 30 / 50 bps → break-even cost
  per frequency; gross edge per round trip of B; cost ÷ median |bar return|; results without the
  best calendar year.
- **Bias checks planned:** signal truncation test (recompute on data cut at t), engine truncation
  test, open-gap statistics `|open[t+1] / close[t] − 1|`, cross-check of the measured spread/impact
  constants against notebook 06's raw snapshots.

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample.*

Not applicable as a test (exploratory). What is reported for each frequency × venue, fixed now:

| Outcome | Criterion |
|---|---|
| "Beats buy & hold" | CAGR of the version > CAGR of buy & hold with the same costs, same window |
| "Flip" | a frequency where A beats buy & hold and D does not |
| Break-even cost | the flat round-trip cost at which D's CAGR equals buy & hold's (and 0) |

## 6. Variants log

> *Blocks hidden multiple testing. With n independent variants and no edge, P(at least one looks significant at 5%) = 1 − 0.95^n
> (n = 10 → 40%, n = 20 → 64%). Correlated variants inflate this less, but every variant still counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Pre-registered version (one rule, 4 frequencies × 2 venues × 4 versions) | 2026-11-29 | brief | see section 7 |

- **Total variants tried (n):** 1 rule. The 4 × 2 × 4 grid is a measurement design, not a
  search: no variant is selected, so no Deflated Sharpe is computed.

## 7. Results

> *Blocks cherry-picking: every question gets a figure, a sample size, and an honest source label.*

Full tables, charts and the Findings table are in the notebook. Run on 2026-11-29.

### Data checks

- Spot 81,252 hourly candles (128 missing hours, longest gap 33 h); perp 63,319 (none missing).
- Funding: 7,874 rows from notebook 05 + 36 new rows, joined 8 h apart (no gap, no overlap); every
  interval is 8 h; 0 Special rows. Mark vs last price at funding times: median 0.10 bps.
- `src/costs.py` spread/impact constants match notebook 06's raw snapshots within 0.00005 bps.

### Findings (full window: spot 2018-01-08 → 2026-11-16, perp 2020-01-27 → 2026-11-16)

| Question | Figure | n | Measured vs. assumed |
|---|---|---|---|
| Look-ahead in B/D | 0 signal mismatches; account truncation max diff 0 USDT | 56 cuts, 8 runs | measured |
| Open gap \|open(t+1)/close(t) − 1\|, spot | median 0.001 bps (1h and 1d); p90 1.29 / 1.64 bps | 81,251 / 3,389 bars | measured |
| Same-bar inflation, spot CAGR A vs B | 1h 128,469% vs 20.5%; 4h 4,029% vs 33.9%; 1d 438.6% vs 28.4%; 1w 106.3% vs 20.6% | 4,841 / 1,090 / 183 / 21 round trips | measured |
| Cost drag D, spot (direct) | 1h 10,929; 4h 2,479; 1d 419; 1w 47 bps/yr | 547 / 123 / 21 / 2.4 round trips/yr | fees assumed, spread/impact measured |
| Cost drag D, perp (direct) + funding | 1h 5,414 + 664; 4h 1,238 + 788; 1d 215 + 892; 1w 23 + 1,146 bps/yr | 541 / 124 / 21 / 2.4 round trips/yr | fees assumed; spread/impact, funding measured |
| Beats buy & hold? (A B C D) | spot: 1h +++−, 4h +++−, 1d ++++, 1w ++++; perp: 1h/4h/1d +−+−, 1w ++++ | 4 freqs × 4 versions | measured |
| Break-even vs buy & hold (bps per round trip) | spot 0.5 / 10.9 / 45.0 / 131.4 vs 20.0 measured; perp 0 / 0 / 0 / 29.9 vs 10.0 measured (no funding in the grid) | as above | measured (fees assumed) |
| Size 1k → 1M, spot 1d D CAGR | 23.21% → 22.52% | 4 sizes | impact measured ≤ 1M, flat above (assumed) |
| Share of random same-turnover paths ≥ D | spot 15.8 / 2.6 / 7.5 / 15.1%; perp 19.1 / 17.1 / 32.9 / 22.7% | 1,000 draws each | measured |
| D CAGR without best year (2020 except spot 1h) | spot 1d 23.1 → 10.1%, 1w 20.0 → 5.0%; perp 1w 21.9 → 4.1% | 9 / 7 calendar years | measured |

### In-sample vs final test: D minus buy & hold (pp/year)

| | 1h | 4h | 1d | 1w |
|---|---|---|---|---|
| Spot in-sample (2018-01-08 → 2023-12-31) | −76.2 | −2.9 | +9.7 | +8.8 |
| Spot final test (2024-01-01 → 2026-11-16) | −77.4 | −29.7 | −0.8 | −8.1 |
| Perp in-sample (2020-01-27 → 2023-12-31) | −49.4 | −7.7 | −9.6 | +13.1 |
| Perp final test | −41.3 | −11.0 | +7.0 | −3.8 |

### Bias checks done

- [x] No look-ahead in B/D: signal truncation 0 mismatches (56 cuts), account truncation 0 USDT difference. A/C are look-ahead by design.
- [x] No survivorship bias: BTC only (the result does not generalize to other coins).
- [x] Costs: fees (assumed), spread + impact (measured, lower bound), funding (measured); stress add-on 0.
- [x] Variants: one rule, not selected; no Deflated Sharpe needed.

## 8. Deviations (post-inspection)

> *Blocks silent revisions: anything decided after seeing results is labeled, explained, and stays secondary.
> The pre-specified version remains the primary result.*

| Change (post-inspection) | Reason | Effect on result |
|---|---|---|
| Waterfall y-axis floor, size-table row order, pandas warning silenced | presentation | none |
| Scalar fast path in `costs.spread_impact_bps` / `per_side_parts`; trade times stored by position in `long_flat` | first full run took ~50 min | none (a test checks fast path = array path) |
| Spot evaluation start 2018-01-08 instead of 2018-01-01 | arithmetic correction (computed rule, not a choice) | ~1 week less of spot data |

## 9. Conclusion

> *Blocks recency and narrative bias: the verdict is judged against section 5 only, not against how the results feel.*

- **Verdict:** exploratory, no claim tested. Measured flip on spot: same-bar A beats buy & hold at
  every frequency; honest D loses at 1h and 4h and still beats it at 1d and 1w over the full window.
  On the perp only 1w does. The 1d/1w advantages are not robust: they reverse in the final test and
  rest mostly on 2020.
- **Multiple testing:** 1 pre-specified rule; the 32 frequency × venue × version cells are a
  measurement grid, not a search. No Deflated Sharpe.
- **Key takeaways:** see the notebook (5, each with numbers).
- **What would change my mind:** cheaper fees (maker or VIP tiers) move the 4h break-even
  (10.9 bps) close to the cost; a much longer final test where daily D keeps beating buy & hold.
- **Next step:** reuse `src/costs.py` and the next-open timing in the Phase 4 backtester; always
  report same-bar vs next-open and cost drag next to any result.
