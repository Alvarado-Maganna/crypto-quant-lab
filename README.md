# Crypto Quant Lab

Rigorous, reproducible research on crypto trading strategies. (using AI)

The goal is to learn quantitative trading and applied data science properly: every strategy starts as an explicit hypothesis, is tested out-of-sample with realistic costs, and is compared against simple benchmarks. **Failed strategies are documented as carefully as successful ones** — an honest negative result is worth more than an inflated backtest.

> This is research and education, not financial advice.

## Structure

```
crypto-quant-lab/
├── data/          # Raw and cached data (gitignored, never committed)
├── src/           # Reusable Python code (data loaders, backtester, metrics)
├── notebooks/     # Exploratory and teaching notebooks, numbered in order
├── experiments/   # One write-up per strategy: hypothesis, data, method, out-of-sample results, conclusion
├── scripts/       # Long-running command-line tools (e.g. the order-book collector)
├── tests/         # Unit tests
├── docs/          # Longer write-ups (e.g. crypto-primer.md)
├── CLAUDE.md      # Lab rules and conventions for AI-assisted development
└── requirements.txt
```

New experiments start from the pre-registration template in [`experiments/TEMPLATE.md`](experiments/TEMPLATE.md).

## Roadmap

| Phase | Topic | Output | Status |
|---|---|---|---|
| 0 | Crypto fundamentals | 5 small notebooks + `docs/crypto-primer.md` | ✅ done (2026-11-18) |
| 1 | Markets and trading | First data exploration notebook | ✅ done (2026-11-30) |
| 2 | Data science for finance | Explanatory notebooks | ✅ done (2026-12-06) |
| 3 | Model catalog | Catalog document | ✅ done (2026-12-09) |
| 4 | Simple models | Own backtesting engine + first experiments | ✅ done (2026-12-10) |
| 5 | Intermediate and advanced models | Documented experiments | ✅ done (2026-12-11): 4/4 not evaluable; F8.1 not evaluable (DSR ≤ 0.779, N = 32). [Phase 5 summary](experiments/phase-5-summary.md) |
| 6 | Finer data (4h first), then pooling BTC + ETH | Documented experiments | ✅ done (2026-12-20): 31–33 (4h) nothing (best DSR ≤ 0.690, N = 54); 34 and 36 not run (N5); 35 (BTC + ETH) not evaluable (DSR ≤ 0.362, N = 64). [Phase 6 summary](experiments/phase-6-summary.md) |
| 7 | Crypto season | Power map of the bar, myth kitchen and volatility targeting (synthetic data), range on BTC (real data), frozen card 33, lab polish | ✅ done (2026-12-23): 38 (range on BTC, 4h) nothing (DSR ≤ 0.002, N = 67); no myth passed its filter; card 33 frozen without a holdout exception. [Phase 7 summary](experiments/phase-7-summary.md), [plan](experiments/phase-7-plan.md) and [sealed list](experiments/phase-7-sealed-list.md) |
| 8 | The team: other markets | Study of the bar with invented markets, basket engine, trend in seven markets (real data), paper trading only if it shows indications | ✅ done (2026-12-27): 39 (trend in seven markets) nothing (DSR ≤ 0.481, N = 19); no paper trading. [Phase 8 summary](experiments/phase-8-summary.md), [plan](experiments/phase-8-plan.md) and [sealed list](experiments/phase-8-sealed-list.md) |
| 9 | A team, and a search for ideas | Study of how to grade a team (synthetic data), then a filtered search of published ideas, and the first candidates on real data | in progress: [plan](experiments/phase-9-plan.md), [amendment 1](experiments/phase-9-amendment-1.md), [amendment 2](experiments/phase-9-amendment-2.md) and [starting rules](experiments/phase-9-starting-rules.md) |
| later | Production | Automation, paper trading, monitoring | later |

## Notebooks (portfolio)

- [13 · Market profile](notebooks/13_market_profile.ipynb): a descriptive one-page profile of BTCUSDT
  (Binance spot + USDⓈ-M perp) as of 2026-11-30 00:00 UTC: book, liquidity by hour, volatility, regime,
  costs and funding. Key numbers: 30-day σ 45.3% (p32 of its past); below MA200 and
  −51.9% from the high; round trip 20.0 bps spot vs 10.0 bps perp (taker, VIP 0, 1,000 USDT); perp funding
  3.16 bps/day since 2020-01-27 but 0.96 in the last 12 months, so the spot/perp break-even is 3.2 or
  10.4 days (DERIVED: assumed fees, measured spread and funding, no cost of capital).
- [16 · A statistical tour of BTC](notebooks/16_btc_statistical_tour.ipynb): a descriptive tour of Binance
  spot BTC/USDT, 2017-08-17 → 2025-11-30: sampling noise (analytic and block-bootstrap intervals), autocorrelation,
  stationarity, volatility forecasts (rolling σ, EWMA, GARCH) and BTC–ETH / perp–spot co-movement, with a one-page
  portrait. Key numbers: mean daily return 10.1 bps with t = 1.53 (a 0.53 Sharpe needs ~14 years to reach t = 2);
  |r| autocorrelated at all 50 daily lags, r only weakly (6 of 50; 4 with a clustering-robust band); GARCH
  persistence 0.972 (24-day half-life), GARCH and EWMA close to each other; BTC–ETH return correlation 0.79 (0.80 on
  BTC's worst 5% days) but no cointegration (Engle-Granger p ≈ 0.3).
- [17 · Performance metrics](notebooks/17_performance_metrics.ipynb): buy & hold, the SMA(20) of notebook 12 and
  a random benchmark with the SMA's exact trades and exposure, graded with the same metrics (CAGR, drawdown and its
  durations, Sharpe, Sortino, Calmar, Sharpe error, PSR) on BTC/USDT spot 2017-09-06 → 2025-11-30, after costs, on
  1,000 USDT. Key numbers: buy & hold 20,754 USDT (Sharpe 0.88, max DD −83.2%) vs SMA 17,617 USDT (Sharpe 0.98,
  max DD −66.8%, 3,421 USDT of costs); Sharpe standard error 0.35 (95% interval ±0.69), paired difference 0.10 [−0.41, 0.59]; the SMA sits
  at the 94.6th percentile of random timing; all four pre-registered hypotheses confirmed, H1 and H4 at the edge of
  simulation noise.
- [18 · Overfitting and the Deflated Sharpe Ratio](notebooks/18_overfitting_and_deflated_sharpe.ipynb): 12 SMA
  lengths searched on purpose on BTC/USDT spot 2018-03-05 → 2025-11-30 (common window), after costs, on 1,000 USDT,
  then deflated three ways: a noise curve (best of N random strategies), the DSR and the best of 12 random
  strategies. Key numbers: winner SMA(40) Sharpe 1.21 (SMA(20) 0.76, buy & hold 0.74); DSR 0.994 (N = 12), and the
  winner sits only just above the 95th percentile of the best of 12 random (95.5th, a stricter-than-fair test); the SMA(20)'s DSR drops below 0.95 from N = 4.
- [22 · F4.1 SMA(20) reproduction](notebooks/22_f41_sma20_reproduction.ipynb): a known-answer test of the new
  backtester: the fixed SMA(20) and buy & hold re-run on the windows of notebooks 17–19 (BTC/USDT spot, after costs,
  on 1,000 USDT). Key numbers: 17 of 17 criteria passed; buy & hold 20,753.56 USDT (Sharpe 0.884) on 2017-09-06 →
  2025-11-30; SMA(20) 4,149.00 USDT (Sharpe 0.782, 127 round trips) on 2020-01-01 → 2025-11-30; on notebook 18's
  window SMA(20) 6,203.75 and buy & hold 7,869.82 USDT; random-benchmark percentile 89.7, inside [86.1, 92.5].
  Verdict: outcome 1, "A, B and C reproduce → the scale is calibrated" (about the engine, not the strategy).
- [23 · F4.2 TSMOM(20)](notebooks/23_f42_tsmom20.ipynb): long when the 20-day return is positive, BTC/USDT spot 1d,
  2020-01-01 → 2025-11-30 (2,160 days), after costs, on 1,000 USDT. Key numbers: net Sharpe 1.122331 (> 0.677), but
  DSR ≤ 0.815 with N = 19 (< 0.95) and percentile 94.7 against its own random benchmark (< 95); 10,030.98 USDT vs
  buy & hold 12,594.54 USDT (Sharpe 1.007); 116 round trips; same position as the SMA(20) on 84.58% of days.
  Verdict: refuted, at threshold, mixed — not evidence of edge.
- [24 · F4.4 z-score −2 / 0](notebooks/24_f44_zscore.ipynb): buy when the price is 2 σ below its 20-day mean, exit
  back at the mean, same window and costs. Key numbers: net Sharpe 0.267479, DSR ≤ 0.102 with N = 20, percentile 38.7;
  1,166.23 USDT vs buy & hold 12,594.54 USDT; 33 round trips (the minimum is 30), in the market 21.06% of days.
  Verdict: refuted, at threshold (not mixed) — not evidence of edge.
  [24b · first-bar check](notebooks/24b_f44_first_bar_check.ipynb): both readings of where the rule's state starts give
  identical signals from 2019-12-31 to 2025-11-30, and σ > 0 on every bar (minimum 55.78 USDT).
- [25–30 · Phase 5 preflight](notebooks/25_30_phase5_preflight.ipynb): counts only (no prices, no returns) of the
  round trips each sealed Phase 5 card would make in the development window, to apply the minimum of 30 before any
  trial is spent. Key numbers (ESTIMATED, V1 / V2): F6.2 28 / 13, F4.3 30 / 16, F6.1 20 / 18 → cards 25, 27 and 28
  "not run — N5 by design" (0 trials each).
- [26 · F8.1 ridge regression](notebooks/26_f81_regression.ipynb): a ridge regression on four candle features,
  decided weekly, long/flat, BTC/USDT spot 1d, walk-forward with refit, 2020-01-01 → 2025-11-30, one run. Key
  numbers: 22 round trips < 30 → "inconclusive (N5)", phase label "not evaluable (DSR ≤ 0.779, N = 32)". Informative
  under N5, not evidence of edge: Sharpe 1.169 ± 0.408 vs buy & hold 1.007 ± 0.420 (gap below 1 SE); exposure 87.0%.
  Reproduces from commit `2663f2b` with the kernel `cql-venv` ([how](docs/backtester.md#11-running-notebooks-reproducibly)).
- [31 · F6.2-4h extreme funding](notebooks/31_f62_extreme_funding_4h.ipynb): buy spot after extremely negative funding and
  hold 10 or 30 bars, BTC/USDT spot 4h, walk-forward, 2021-01-01 → 2025-11-30 (1,794 days), one run. Key numbers: Sharpe
  0.586 vs buy & hold 0.689; 1,893.04 vs 3,133.11 USDT; 43 round trips; DSR ≤ 0.187 (N = 42). Verdict: refuted, firm;
  phase label "nothing (DSR ≤ 0.162, N = 54)" — not evidence of edge ([card](experiments/31_f62_extreme_funding_4h.md)).
- [32 · F8.1-4h ridge regression](notebooks/32_f81_regression_4h.ipynb): the ridge regression of card 26 on 4h bars,
  decided every 28 hours, 2020-01-01 → 2025-11-30 (2,160 days), one run. Key numbers: Sharpe 0.777 vs buy & hold 1.007 and
  0.967 for its best single feature (B3); 5,204.96 vs 12,594.54 USDT; 53 round trips; DSR ≤ 0.346 (N = 52). Verdict:
  refuted, firm; phase label "nothing (DSR ≤ 0.341, N = 54)", criterion (iv) fails — not evidence of edge
  ([card](experiments/32_f81_regression_4h.md)).
- [33 · F4.3-4h Donchian breakouts](notebooks/33_f43_breakouts_4h.ipynb): long/flat channel breakouts (20/10 and 55/20
  bars), BTC/USDT spot 4h, same window as 32, one run. Key numbers: Sharpe 1.131 vs buy & hold 1.007, but 7,514.67 vs
  12,594.54 USDT; 82 round trips; DSR ≤ 0.690 (N = 54). Verdict: refuted, at threshold, mixed; phase label "nothing
  (DSR ≤ 0.690, N = 54)" — not evidence of edge ([card](experiments/33_f43_breakouts_4h.md)).
- [35 · F8.1 pooled, BTC + ETH](notebooks/35_f81_regression_pooled.ipynb): the ridge regression of card 26 on two coins,
  500 + 500 USDT, daily candles, 2020-01-01 → 2025-11-30, one run. Key numbers: 27 effective round trips < 30 →
  "inconclusive (N5)", phase label "not evaluable (DSR ≤ 0.362, N = 64)", criterion (iv) fails. Informative, not
  evidence of edge: Sharpe 0.856 vs buy & hold 1.038; 6,383 vs 17,846 USDT ([card](experiments/35_f81_regression_pooled.md)).
- [37 · Myth kitchen](notebooks/37_myth_kitchen.ipynb): eight popular tricks (hedges, grid, martingale, averaging down, tight
  stops, pressing winners) on invented prices only, each against a twin without the trick; 2,000 markets of each of
  three kinds. Key number: 0 of 8 pass the filter fixed before the run. It adds 0 trials and grades nothing
  ([note](experiments/phase-7-m2-results.md)).
- [38 · Range on BTC, 4h](notebooks/38_range_4h.ipynb): buy near a support and sell near a resistance, both defined
  with past bars only, long/flat, 2020-01-01 → 2025-11-30 (2,160 days), one run. Key numbers: Sharpe −0.213 vs buy &
  hold 1.007; 628.82 vs 12,594.54 USDT, and 1,355.19 for the median of random entries with the same exposure; 67
  round trips. Verdict: refuted, firm; phase label "nothing (DSR ≤ 0.002, N = 67)" — not evidence of edge
  ([card](experiments/38_range_4h.md)).
- [39 · Trend in seven markets](notebooks/39_trend_seven_markets.ipynb): each month, hold the markets that beat cash over 12 months,
  with a cap on volatility; stocks, bonds, real estate, gold and commodities, 2007-03 → 2025-11, one run. Key numbers: Sharpe 0.426 vs
  0.386 for the basket always held (0.380 vs 0.449 from 2013 on); 2,260 vs 3,097 USD; worst drawdown 13.9 % vs 43.5 %. Verdict:
  refuted; label "nothing (DSR ≤ 0.481, N = 19)" — not evidence of edge ([card](experiments/39_trend_seven_markets.md)).

## Evaluation protocol

- [Evaluation protocol v2.1](docs/evaluation-protocol.md): what every experiment of Phases 4–9 must report (windows, costs, metrics, validation, trials and DSR, benchmarks, verdicts, holdout policy) and a one-page checklist. Its "Changes from v1.0" table lists every change of versions 1.1, 1.2, 1.3, 2.0 and 2.1; most are also tagged in the text.

## Backtester

- [The backtester](docs/backtester.md): design, verification and limits of the lab's own engine (`src/backtest.py` +
  `src/report.py`), and of the engine for baskets of several markets.

It turns a rule into a day-by-day USDT account: the signal is read at the close of day t, traded at the open of
t+1, and every change of position pays fees, spread and impact. The report then computes every number the protocol
asks for (metrics table, Sharpe uncertainty, DSR, four benchmarks, costs × 2). Scope of this engine: Binance spot, long/flat
(position 0 or 1), development block only; daily candles, or 4h and 1h bars built from 1h klines that still give
one account row per day (Phase 6); one coin (BTC/USDT) or two coins pooled 500 + 500 without rebalancing (BTC/USDT +
ETH/USDT, daily candles, `src/pooled.py`, Phase 6); one fixed variant or a walk-forward search over several
variants (with refit and purge). Two legs (spot + perpetual) with funding is not supported (postponed).
Phase 7 added modules that work on invented prices only and grade no card: `src/power_map.py`, `src/myths.py` and
`src/vol_target.py`. The signal of card 38 is in `src/h1_range.py`.
Phase 8 added a second engine, for one account with several markets outside crypto and monthly weights: `src/basket.py` (the
account and its rule), `src/basket_grade.py` (its grade) and `src/basket_data.py` (the only door to the audited prices). See
[section 14](docs/backtester.md#14-baskets-of-several-markets-phase-8-m2). It ran on market prices for the first time in card 39.

Verification (a verdict on the engine, not on strategies):

- Reproduces known answers: yes (experiment 22, 17 of 17 criteria; Phase 4).
- Tests pass: yes, 2,952 collected at the Phase 8 close, 2 of them skipped (synthetic data only; 1,523 at the Phase 7 close).
- Report complete: yes, for one fixed variant and, since Phase 5 code A, for a search over several variants (V (a),
  effective N, walk-forward optimism); run on real data in card 26 (5 variants with refit, 18.6 min).
- "Inconclusive": shown on synthetic data and, in Phase 5, on real data: card 26 was "inconclusive (N5)" (22 round
  trips < 30).

## Model catalog

- [Model catalog (Phase 3)](docs/model-catalog.md): 29 candidate models scored with a fixed rubric; Phase 4 trio and Phase 5 shortlist. No backtest results.

## Decisions

- [Exchange and instruments](docs/decisions/exchange-and-instruments.md): Binance + Bybit for data; spot first for real money (provisional).

## Setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Before running any notebook, register the `.venv` interpreter as the Jupyter kernel `cql-venv` and run the smoke test
(it must print the `.venv` interpreter and numpy 2.5.4); then run notebooks with
`jupyter nbconvert --to notebook --execute --ExecutePreprocessor.kernel_name=cql-venv <notebook>`. Steps and the
reason (the default `python3` kernel can be the system Python):
[Running notebooks reproducibly](docs/backtester.md#11-running-notebooks-reproducibly).

```bash
.venv\Scripts\python.exe -m ipykernel install --user --name cql-venv --display-name "crypto-quant-lab .venv"
```

## Scripts

### `scripts/collect_order_book.py`: 24-hour order-book collector

Takes raw order-book snapshots of Binance spot BTC/USDT, ETH/USDT, one altcoin (default
PENGU/USDT) and the USDⓈ-M perpetual BTC/USDT:USDT, with the same method as notebook 06
(public data, no API key). Default: one round per minute for 24 hours.

```bash
python scripts/collect_order_book.py                                  # 24 h, every 60 s
python scripts/collect_order_book.py --duration-h 2 --out-dir data/ob_test
python scripts/collect_order_book.py --help                           # all options
```

- Output: one Parquet file per UTC hour in `--out-dir` (default `data/order_book_24h/`), plus a
  `collector.log`. Writes are atomic, so stopping it (Ctrl+C) or a crash loses at most the
  round in progress; restarting in the same folder is safe.
- Network errors and rate limits are retried with growing waits; a market that keeps failing is
  skipped for that round and logged (never filled in).
- Keep the computer awake while it runs. Expect roughly 40 million rows per day; load one
  market at a time with `load_snapshots(folder, markets=[...])`.
- Load the data with `from src.data.order_book import load_snapshots`.

### `scripts/download_binance_vision.py`: public data files for notebook 08

Downloads from data.binance.vision (free, no API key) the USDⓈ-M BTCUSDT `bookDepth` daily files
(12 months, 6-15 Oct 2025 and 2026-11-19), 1-minute spot klines for BTCUSDT and ETHUSDT over the
same 12 months (PENGUUSDT for the collector's two days) and USDⓈ-M BTCUSDT 1-minute klines for
Aug-Nov 2026, into `data/binance_vision/`. Every zip's SHA-256 checksum is verified;
files already downloaded are skipped, so it can be re-run after an interruption.

```bash
python scripts/download_binance_vision.py
```

- `bookDepth` is undocumented: notebook 08 (Part 1) validates what its columns mean before using it.
- Spot klines from 2025 on use Unix **microseconds**; `read_klines_zip` detects the unit from the
  number of digits and refuses anything unexpected.

### `scripts/check_secondary_exchange_access.py`: can this machine read Bybit without a key?

With ccxt and no API key, fetches the BTC/USDT:USDT perpetual ticker, the last 200 funding rates,
1,000 1h candles and one order book (50 levels) from Bybit and from Binance USDⓈ-M. It prints success
or the verbatim error per endpoint, the earliest funding time and 1h candle (backward pagination,
5 min budget), the funding interval, and the snapshot spread. Geo-blocks are not worked around.
A short JSON goes to `data/meta/`. Used by `docs/decisions/exchange-and-instruments.md`.

```bash
python scripts/check_secondary_exchange_access.py
```
