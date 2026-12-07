# Evaluation protocol

**Version 1.0 — 2026-12-06**

This document says what every experiment MUST report before its result counts. It is normative: it does not
compute anything new, and every number in it comes from a notebook that already ran.

How to read it:

- **MUST / MUST NOT**: required. A report that breaks one of these rules does not pass.
- **SHOULD**: expected. Skipping it needs a written reason in the report.
- **MAY**: allowed, not required.
- **Why:** the reason for the rule, with the lab result behind it when there is one.
- **[owner]**: decided by the owner after the review of this document
  ([`experiments/review-evaluation-protocol.md`](../experiments/review-evaluation-protocol.md)).
- **[post-inspection]**: a small choice made while writing, after reading the code; it can be revisited.

Code is cited by its real name in `src/`. Where a rule has no helper yet, the text says **"no function yet"**:
the rule still applies, and the notebook computes it inline.

Contents:
[0. Purpose & scope](#0-purpose--scope) ·
[1. Data & windows](#1-data--windows) ·
[2. Costs](#2-costs) ·
[3. Metrics & conventions](#3-metrics--conventions) ·
[4. Validation](#4-validation) ·
[5. Variants & trials](#5-variants--trials) ·
[6. Benchmarks](#6-benchmarks) ·
[7. Same-day comparison](#7-same-day-comparison) ·
[8. Hypotheses & verdicts](#8-hypotheses--verdicts) ·
[9. USDT conversion & labels](#9-usdt-conversion--labels) ·
[10. Holdout policy](#10-holdout-policy) ·
[11. Report checklist](#11-report-checklist)

---

## 0. Purpose & scope

- **Bar**: one row of price data (here, one day: open, high, low, close).
- **Strategy**: a rule that decides, from past data only, how much to hold at each bar.
- **Benchmark**: a simple reference strategy that the strategy must beat (section 6).
- This protocol applies to every **strategy experiment of Phases 4 and 5** (see the roadmap in the
  [README](../README.md)).
- An experiment **passes** this protocol when:
  1. it meets every MUST rule below, **and**
  2. it gives a verdict on its main hypothesis (section 8).
- Passing is about **process**, not profit. A strategy whose hypothesis is refuted can pass; a profitable one that
  skipped a MUST rule does not.
- Phase 2 builds the tools (metrics, costs, validation). **No strategy has been approved by this protocol.**
  The SMA rules of notebooks 17–19 are teaching examples, not candidates *[post-inspection]*.
- **Scope of v1.0** *[owner]*: spot, and perpetuals **at 1x without leverage** only (section 2.2). An experiment
  with leverage needs version 1.1 first.
- Each write-up in `experiments/` starts from [`experiments/TEMPLATE.md`](../experiments/TEMPLATE.md) and completes
  the checklist of section 11.
- Changes to this protocol follow section 5.5.

Why: without one fixed standard, each notebook picked its own window, costs and metrics, and the same rule looked
good or bad depending on those choices (sections 1–3 give the numbers).

---

## 1. Data & windows

### 1.1 The three blocks

The data are split in time (UTC) into three blocks, defined in [`src/validation.py`](../src/validation.py):

| Block | Dates (UTC) | Constant | Use |
|---|---|---|---|
| Development | 2017-08-17 (first day of data) → 2025-11-30 | `DEV_END` (last day) | build, choose and grade rules |
| Seen | 2025-12-01 → 2026-11-30 | `SEEN_START` | descriptive only |
| Holdout | from 2026-12-01 | `HOLDOUT_START` | sealed (section 10) |

- **Development block**: the data a notebook may use to build, choose and grade a rule.
- **Seen block**: a former holdout that has already been looked at, so it can no longer test anything.
- **Holdout**: data that no notebook loads until a frozen rule is ready.

Rules:

- **1.1.a** Results that choose or grade a rule MUST use only the development block *[post-inspection]*.
  Why: a block that was used to choose a rule cannot also test it.
- **1.1.b** The seen block MUST be used only descriptively (plots, summary statistics). It MUST NOT choose or grade
  a rule. Why: it has been looked at, so it is no longer out-of-sample.
- **1.1.c** **Open question:** the seen block may one day be merged into development. Until that is decided (and
  the protocol version is raised), 1.1.b holds. Why: merging it changes every window, so it needs its own decision.

### 1.2 The holdout guard

- **1.2.a** Every notebook MUST call `assert_no_holdout` (in `src/validation.py`) on **every** DataFrame and Series
  it loads, **before** computing anything with it. The index MUST be time-zone aware (UTC); the function refuses a
  naive index.
  Why: it raises `HoldoutViolation` as soon as one timestamp is on or after `HOLDOUT_START`. A check that runs after
  the computation is too late: the number has already been seen.
- **1.2.b** A notebook that grades a rule SHOULD call `assert_no_holdout(obj, require_dev=True)`, which also refuses
  the seen block *[post-inspection]*. Why: it turns rule 1.1.a into code.

### 1.3 Declaring the window

- **SMA(n)**: the simple moving average, the mean of the last n closes.
- **Sharpe ratio**: the mean daily return divided by its standard deviation, annualized (section 3).
- **Warm-up**: the bars before the first bar on which the rule can hold a position. Example: `sma_signal` with
  window 20 has no value for the first 19 bars and gives its first signal at the close of bar 20; with
  `timing="next_open"` the first position opens at bar 21, so the warm-up is 20 bars.
- **1.3.a** Every result MUST state its **start date, end date, number of days and warm-up**.
  Why: moving the start by 180 days lowered the Sharpe ratio of the SMA(20) from 0.985 to 0.76
  (notebook 17 → notebook 18). The window is part of the result.
- **1.3.b** Metrics MUST start on the first bar after the warm-up, not on the first day of data *[post-inspection]*.
  Why: during the warm-up the rule is forced to be flat, and those days would count against it.

---

## 2. Costs

All constants below are in [`src/costs.py`](../src/costs.py).

- **Maker / taker**: a maker order waits in the order book; a taker order executes at once against it. The taker
  usually pays more.
- **VIP 0**: Binance's fee level for a new account. **BNB discount**: a fee reduction for paying fees in BNB; not used.
- **Basis point (bp)**: 0.01% = 0.0001 (`BPS`).
- **Notional**: the value of a position in USDT (quantity × price).
- **Spread**: the gap between the best price to buy and the best price to sell. **Impact**: the extra price paid when
  an order is large enough to use several levels of the order book. **Slippage** here = spread + impact (the
  `spread_impact` part of `per_side_parts`).
- **Round trip**: one entry plus one exit, so two sides of costs.
- **Perpetual**: a futures contract with no expiry date, kept close to the spot price by funding.
- **Funding**: a payment between longs and shorts on a perpetual, every few hours (positive rate: longs pay).
- **Mark price**: the exchange's reference price for a perpetual, used for funding and liquidations. **Last price**:
  the price of the last trade; candles are built from it.

### 2.1 Rules for all venues

- **2.1.a** Every return, Sharpe ratio and balance MUST be **net of costs**. Gross figures MAY appear only next to
  the net ones, labelled "gross" *[post-inspection]*. Why: the account pays the costs, so a gross result is not money
  anyone keeps.
- **2.1.b** Fees come from `FEES` (Binance VIP 0, no BNB discount), labelled ASSUMED (`FEE_SOURCE`):

  | Venue | Maker | Taker |
  |---|---|---|
  | Spot (`SPOT`) | 0.10% | 0.10% |
  | Perpetual (`PERP`) | 0.02% | 0.05% |

  The base case is **taker on both sides** (`round_trip_fee_bps`), plus slippage from `spread_impact_bps`; the total
  per side is `per_side_cost`. Why: a backtest cannot assume its orders wait in the book and get filled.
- **2.1.c** Reference round trip on 1,000 USDT, taker → taker, fees + slippage:
  **spot 20.00 bps = 2.0 USDT; perpetual 10.02 bps = 1.0 USDT.** Why: one fixed reference makes reports comparable.
- **2.1.d** **Buy & hold pays the entry and the exit.** On spot: `close_at_end` in
  [`src/long_flat.py`](../src/long_flat.py). On perpetuals: no function yet (`close_at_end` refuses runs with
  funding); the exit cost is applied by hand *[owner]*. Why: otherwise the benchmark gets a free exit that the
  strategy does not.
- **2.1.e** **Look-ahead**: using information that was not yet known at the time of the decision. The signal is
  computed at the **close of day t** and executed at the **open of day t+1** (`timing="next_open"` in
  `build_segments` / `positions`). `timing="same_bar"` MUST NOT be used for a decision that reads the close
  *[post-inspection]*. Why: deciding at a bar's open with that bar's close is look-ahead.

### 2.2 Perpetuals in v1.0 *[owner]*

- **2.2.a** Perpetuals are traded **only at 1x, without leverage**, with `run_long_flat(..., funding_mode="from_position")`
  (each funding payment is settled by selling or buying a small slice of the position).
- **2.2.b** The margin mode (`funding_mode="margin"`, `mmr`, `MMR_BTCUSDT`) is **out of this protocol** until an
  experiment uses leverage; that will require version 1.1. Why: at 1x the account cannot be liquidated, so margin
  rules do not change the result; with leverage they would, and v1.0 has no rules for them.
- **2.2.c** Funding MUST use the **measured** rate (fetched by [`src/data/funding.py`](../src/data/funding.py); its
  source is recorded in `FUNDING_SOURCE`), applied with `funding_events` and `funding_payment`. Never an assumed
  constant. Why: an assumed constant hides the periods when funding changes size or sign.
- **2.2.d** Prices: the **funding** notional uses the **mark price** (the `mark_price` column of `src/data/funding.py`,
  passed as `price_at_funding`); **execution** uses the **last price** (the candles). Label: **ASSUMED**, to be checked
  against the exchange's account statements in Phase 6. Where `mark_price` is missing, the last price is used and the
  share of such funding times is reported *[post-inspection]*.
  Why: this is how Binance states it computes funding (note in `funding_events`), but the lab has not checked it
  against a real account.

### 2.3 Cost sensitivity *[owner]*

- **2.3.a** Every experiment MUST also run with **costs × 2**: fees, spread and slippage doubled (every part of
  `per_side_parts`: `fee`, `spread_impact`, and `stress` if used). No function yet: wrap the cost function and double
  each part. **Funding is NOT doubled**; it is reported separately as MEASURED.
- **2.3.b** If the verdict changes at × 2, its firmness is **"at threshold"** (section 8.3).

Why: the SMA(20) paid **3,421 USDT of costs in 166 round trips** (notebook 17), and that flipped its ranking against
buy & hold. Funding is not doubled because it is measured, not estimated.

---

## 3. Metrics & conventions

All functions below are in [`src/metrics.py`](../src/metrics.py) unless another file is named.

### 3.1 Conventions

- **Simple return**: `price_t / price_{t-1} − 1` (`simple_returns`). **Log return**: `ln(price_t / price_{t-1})`
  (`log_returns`).
- **σ (sigma)**: the standard deviation, how spread out the daily returns are.
- **3.1.a** The main metrics MUST use **simple daily returns**. Log returns are a sensitivity.
  Why: buy & hold had a Sharpe of **0.88 with simple returns and 0.53 with log returns** (notebook 17). The
  definition changes the conclusion, so it is fixed before running.
- **3.1.b** Risk-free rate **rf = 0**. Why: USDT held while flat earns nothing in the backtest.
- **3.1.c** The Sharpe ratio **and its standard error** MUST be reported **annualized with √365**
  (`annualize_sharpe(x, periods_per_year=365)`) *[owner]*. The DSR uses daily values (section 5.3).
  Why: crypto trades every day, and a daily SE next to an annual Sharpe makes every margin look large.
- **3.1.d** Standard deviations use **ddof = 1** (divide by n − 1), as `sharpe` and `moments` do. Why: so that every
  notebook reproduces the same number.
- **3.1.e** CAGR uses **years = days / 365**, as `cagr` says *[post-inspection]*. Do not use
  `metrics(run)["CAGR (%)"]` of `long_flat.py`, which uses years of 365.25 days. Why: two year lengths give two
  CAGRs for the same run.
- **3.1.f** Runs start with **1,000 USDT**: pass `initial=1_000` to `run_long_flat` (its default is 10,000)
  *[post-inspection]*. Why: with the default, every USDT figure is 10 times too large.

### 3.2 The required metrics table

- **Drawdown**: the fall of the account from its highest previous value (its peak).
- **Censored**: a drawdown still open at the end of the data; its true length is unknown.
- **Exposure**: the share of the time in the market.

Every strategy and every benchmark MUST get one row with all these columns, on the same days (section 7):

| Column | Definition | Code |
|---|---|---|
| Final balance | USDT at the end, starting from 1,000 | `metrics(run)["final equity"]` (`long_flat.py`) |
| CAGR | Compound annual growth rate: the yearly rate that turns the start balance into the final one | `cagr` |
| Max drawdown (%) | Deepest fall from a peak, as % of that peak | `max_drawdown` |
| Max drawdown (USDT) | The same fall in USDT, **measured from the peak balance** | no function yet |
| Peak → recovery | Days from the peak to the first day back at it; if never: **"not recovered, ≥ X days"** | `drawdown_durations` |
| Sharpe ± SE | Annual Sharpe (daily mean / daily σ × √365) ± annual SE (section 3.3) | `sharpe`, `sharpe_standard_error`, `annualize_sharpe` |
| Sortino | Like Sharpe, but only losses count as risk: each day's shortfall below 0 is squared (0 on up days), averaged over **all** days, then square-rooted | `sortino`, `downside_deviation` |
| Calmar | CAGR / \|max drawdown\|, both over the **full window** | `calmar` |
| Round trips | Entries with their exits; the forced exit at the end counts | `round_trips` (`long_flat.py`) |
| Costs (USDT) | Fees + slippage; funding in a separate column | `run.costs`, `run.funding` (`long_flat.py`) |
| Hit rate | Share of round trips with a net return > 0 *[post-inspection]* | no function yet (from `round_trips(run)["net_ret"]`) |
| Exposure | Share of the time in the market | `metrics(run)["time in market (%)"]` (`long_flat.py`) |

- **3.2.a** A drawdown not recovered by the end MUST be written "not recovered, ≥ X days", never as a finished
  duration *[post-inspection]*. Why: `drawdown_durations` marks it as censored.
- Why (table): one fixed set of columns stops a report from showing only the metrics that look good.

### 3.3 Uncertainty of the Sharpe ratio *[owner]*

- **Standard error (SE)**: how much an estimate would move with another sample of the same length.
- **95% confidence interval (CI)**: a range that would contain the true value in 95% of samples.
- **Skewness**: asymmetry of returns (negative = big losses more common than big gains).
- **Kurtosis**: fatness of the tails. **Raw** kurtosis is 3 for a normal distribution; **excess** kurtosis is 0.
- **Block bootstrap**: rebuild many fake samples by drawing blocks of consecutive days from the real ones, so that
  calm and stormy periods stay together.
- **3.3.a** Main: **Sharpe ± SE (analytic)**, the SE from `sharpe_standard_error(returns, method="psr")` (it uses
  skewness and kurtosis), annualized (3.1.c).
- **3.3.b** Report **two 95% CIs**:
  - analytic: Sharpe ± 1.96 SE;
  - block bootstrap with **20-day blocks**: `bootstrap_ci(returns, stat=<annual Sharpe>, n_boot=5_000,
    level=0.95, block_len=20, seed=<declared>)` (5,000 is the function's default *[post-inspection]*).
- **3.3.c** The analytic values decide; the bootstrap CI is a sensitivity (section 8.3): wherever a hypothesis
  uses an SE or a CI, the verdict is recomputed with the bootstrap CI *[post-inspection]*. The choice is fixed
  **before** running, not after seeing which is narrower.
- **3.3.d** Report the **PSR** with **SR\* = 0**: `psr(returns, sr_star=0.0)` (daily inputs).
  **PSR (Probabilistic Sharpe Ratio)**: the probability that the true Sharpe is above SR\*, given the sample.

Why: a Sharpe without its error looks more certain than it is, and the analytic formula assumes independent days;
the bootstrap does not.

### 3.4 Labels that MUST NOT be mixed

- **"± 1 SE" is not a "95% CI".** A 95% CI is about **± 1.96 SE**. Write which one is shown.
- **PSR is not DSR.** The PSR tests one rule; the DSR (section 5.3) corrects for having tried many.
- **Significant is not profitable.** A Sharpe significantly above 0 can still lose to buy & hold.

Why: each pair looks the same in a table but answers a different question.

---

## 4. Validation

- **In-sample**: the data used to choose the rule. **Out-of-sample**: data the choice never saw. In this section,
  out-of-sample means the walk-forward **test folds inside the development block**. The template's "final test" is
  the holdout (section 10) *[post-inspection]*.
- **Fold**: one split of the data into a training part (to choose) and a test part (to grade).
- **Walk-forward**: choose on the past, test on the next period, then move forward and repeat.

### 4.1 Main scheme

- **4.1.a** The main validation MUST be an **expanding walk-forward** (the training window grows; it always starts
  at the first day of data): `walk_forward_splits(index, test_periods, mode="expanding")`.
  Why: it chooses only with the past, as a live trader would.
- **4.1.b** The rule is **re-chosen every 12 months**: test periods are calendar years, the **first starting on
  2020-01-01**. The last one ends at `DEV_END` and is 11 months long; that is accepted *[post-inspection]*.
  Why: a calendar fixed in advance cannot be moved to where results look good.
- **4.1.c** Every fold, train and test, MUST lie **inside the development block**. Why: section 1.1.
- **4.1.d** Sensitivity: a **rolling walk-forward with a 2-year window** (the window slides and keeps only the last
  2 years): `walk_forward_splits(..., mode="rolling", rolling_years=2)`. Why: it shows whether old data helps or
  hurts the choice.

### 4.2 Complement: purged k-fold

- **k-fold**: cut the data into k blocks; each block is the test once and the rest is the training set.
- **Feature**: an input the rule uses (e.g. an SMA). **Lookback**: how many past days a feature uses.
- **Label**: the future quantity a model learns to predict. **Label horizon**: how many days ahead it looks.
- **Purge**: remove from training the days whose label overlaps the test block.
- **Embargo**: also remove some days right after the test block.
- **4.2.a** A purged k-fold MAY complement the walk-forward: `purged_kfold_splits(index, k, label_horizon, embargo)`
  (`purged_kfold_detail` shows the removed days).
- **4.2.b** **Purge = the label horizon. Embargo = the longest lookback of any feature.**
  Why: without them, training days share information with the test days next to them.
- **4.2.c** **Shuffled k-fold MUST NOT be used** (random days in each fold), except in demos labelled as demos
  (`shuffled_kfold_splits` exists only for that). Why: each test day has its neighbours in the training set.

Why (k-fold): even purged, the k-fold trains on blocks that come **after** the test block. The big leak is not the
neighbouring days: the variant is chosen with data from after the test period.

### 4.3 What to report

- **4.3.a** Report the **optimism** = (mean, over the folds, of the in-sample Sharpe of the variant chosen in each
  training window) − (Sharpe of the joined out-of-sample test folds), as in notebook 19 *[post-inspection]*.
  No function yet.
  Why: in notebook 19 the expanding walk-forward gave an out-of-sample Sharpe of **0.97 ± 0.41 (± 1 SE)** and
  **7,310 USDT**, against **1.215** for the winner in-sample (notebook 18). The in-sample number overstated the rule.
- **4.3.b** **Minimum out-of-sample sample, for strategies (not benchmarks)** *[owner]*: **≥ 2 years** of test days
  and **≥ 30 round trips**, both summed over all test folds *[post-inspection]*. The forced exit at the end counts as
  a round trip (it pays costs). If either is not met, the verdict MUST be **"inconclusive"**, never "refuted".
  A low-turnover rule may never reach 30 round trips; it can then only be "inconclusive".
  Why: with few trades or few years, the result depends on luck more than on the rule.

---

## 5. Variants & trials

### 5.1 What counts as a trial

- **Variant**: one version of a rule (one parameter value, one feature set, one model, one validation scheme).
- **Trial**: any variant whose result on development data was seen. That includes **meta-rules** (rules for choosing
  rules, e.g. the validation scheme itself).
- A re-run that **only fixes a bug** without changing the rule is **not** a trial.

Why: every result seen can steer the next choice, even when the variant is discarded.

### 5.2 The cumulative counter

- **Dataset**: exchange + symbol + instrument (spot / perpetual) + bar frequency + block *[post-inspection]*.
  **1d** = daily bars. A new dataset starts its own counter; trials on a related dataset (same coin) SHOULD be listed
  in the Trials table for information.
- **5.2.a** Every experiment MUST record in the **Trials** section of `experiments/TEMPLATE.md` (5b):
  N for this experiment, the **counter before**, and the **counter after = before + N** *[owner]*.
- **5.2.b** The counter is **cumulative per dataset** and never goes down.
- **5.2.c** Every opening of the holdout adds to the counter (section 10, rule 4).
- **Current value for BTCUSDT spot, 1d, development block: ≥ 18.** It is a floor because Phase 1 is "N unknown",
  counted here as 1 *[post-inspection]*.

  | Source | Trials |
  |---|---|
  | Phase 1 | N unknown (counted as 1) |
  | Notebook 17 | 1 |
  | Notebook 18 | 12 |
  | Notebook 19 | +4 meta-rules |
  | **Total** | **≥ 18** |

Why: the best of 18 tries looks better than a single try by luck alone (section 5.3).

### 5.3 Deflated Sharpe Ratio

- **DSR (Deflated Sharpe Ratio)**: the PSR, with SR\* raised to the Sharpe that the best of N trials with no edge
  would reach by luck. Here that raised SR\* is called **SR0**.
- **5.3.a** The DSR is computed **always**, even when this experiment has only one variant *[owner]*.
- **5.3.b** Use `deflated_sharpe(sr, n_obs, skew, kurtosis, n_trials, sharpe_variance)` with **daily** values:
  daily Sharpe, `n_obs` = T = number of days, daily variances. Never mix in annualized values.
- **5.3.c** **Kurtosis convention** *[owner]*: the function expects **raw kurtosis (normal = 3)**, i.e.
  `moments(returns)["raw kurtosis"]`, and `moments(returns)["skewness"]`. Passing the **excess** kurtosis (normal = 0)
  gives a **wrong DSR without any error**.
- **5.3.d** SR0 comes from `expected_max_sharpe(n_trials, sharpe_variance)`.
- **5.3.e** The report MUST show the DSR with **both** variances V:
  - **V (a)**: the variance of the daily Sharpe ratios of the variants tried;
  - **V (b)**: (daily SE of the chosen Sharpe)².

  If this experiment has a single variant, V (a) cannot be computed: use V (b) alone and say so *[post-inspection]*.
- **5.3.f** The report MUST show the **effective N**: `effective_n_trials` (the number of independent trials, given
  how correlated the variants are).
- **5.3.g** **Verdict rule** *[owner]*: use the **minimum** of the two DSRs, with **N = the counter after this
  experiment** (5.2.a). Threshold: **0.95**. If the counter is a floor ("≥"), the DSR is an **upper bound** and MUST
  be written so ("DSR ≤ x"). The effective N is informative only; it does not decide.

Why: with N = 18, the DSR of notebook 18's winner with V (b) falls to **0.943**, below the 0.95 threshold.

### 5.4 USDT decomposition *[post-inspection: method of notebook 18]*

- **5.4.a** For each V, the report MUST split the chosen rule's **mean daily return × 365, uncompounded**, in USDT on
  1,000 (DERIVED), into:
  - **explained by the search** = SR0 × daily σ × 365 × 1,000;
  - **the rest** = the total − the explained part, **± 1 SE** (= daily Sharpe SE × daily σ × 365 × 1,000), with its
    95% range (± 1.96 SE).

  No function yet.

Why: in notebook 18 the search explains **143 USDT** of the SMA(40) with V (a) but **257 USDT** with V (b); with
V (b) the 95% range of the rest (**−29 to 577 USDT**) includes 0, so the part left after luck may be nothing.

### 5.5 Changes to the protocol

- A change made **after seeing a result** MUST raise the version (1.0 → 1.1, and so on) **and** add **1 trial** to
  the counter.
- A change made **before running** does not count as a trial.

Why: changing the rules after seeing a result is one more try at making it pass.

---

## 6. Benchmarks

- **Seed**: the number that starts a random generator; the same seed gives the same "random" results.
- **Spell**: an unbroken run of days in the market (or out of it).
- **Percentile**: the share of random results below the strategy's result (95th = better than 95%).

All four benchmarks are MUST. They use the same costs (section 2) and the same days (section 7). The minimum sample
of 4.3.b does not apply to them *[owner]*.

1. **Buy & hold**: buy at the start, sell at the end, paying both sides (2.1.d).
   Why: it is what anyone can do with no rule at all.
2. **Simple rule = SMA(20), FIXED**: long when the close is above its 20-day average, flat otherwise, never
   re-optimized (`sma_signal(close, window=20)`). Not the SMA(40): that one came out of a search.
   Why: it was not chosen by a search, so it carries no selection bonus.
3. **Random with the same exposure**: shuffle the in-market and out-of-market spells (same trades, same exposure)
   with `shuffle_spells(exposure, rng)`, **1,000 simulations, a fixed seed that is declared**.
   - If the position is not binary (not just 0 or 1): shuffle **20-day blocks of the position** (no function yet).

   Why: random timing with the same exposure has a **median Sharpe of 0.44, not 0** (notebook 18), so "beats 0" is
   too easy. The SMA(20) sat at the **89th percentile** against its random benchmark.
4. **Maximum of N random**: 1,000 repetitions; each takes the best net Sharpe among N random strategies built as in
   benchmark 3, with a declared seed *[post-inspection]*. No function yet.
   - **Main:** N = the variants of this experiment. **Sensitivity:** N = the counter after this experiment.
   - Report the strategy's **percentile** (by net Sharpe) in that distribution, and the Sharpe value at the
     threshold.
   - Default threshold (each experiment pre-registers its own): **95th percentile**.

   Why: a search keeps the best of N tries, so the strategy must beat the best of N random tries, not one.

---

## 7. Same-day comparison

- **7.a** Strategies, benchmarks **and thresholds** MUST be computed on **exactly the same dates**: the days after
  the **longest warm-up** of everything being compared.
- **7.b** A threshold taken from a different window MUST NOT be used.

Why: in notebook 19 the threshold of hypothesis H2 came from a different window than the result it was compared
with (a design error).

---

## 8. Hypotheses & verdicts

### 8.1 Pre-registration

- **Pre-registration**: writing down the test before running it, so the result cannot change the question.
- **8.1.a** Each hypothesis MUST be written **before running**, with:
  - the statement (with direction) and the benchmark it is compared with, if any;
  - the metric;
  - the window;
  - the threshold, **in the same window** (section 7);
  - what would refute it;
  - the sensitivities that will be run, with their seeds.

Why: a hypothesis written after the result always fits the result.

### 8.2 Mechanical verdict

- **8.2.a** The verdict is one of **confirmed / refuted / inconclusive** (the same words in `TEMPLATE.md`), applied
  mechanically from 8.1.
- **8.2.b** "Inconclusive" is forced when the minimum sample of 4.3.b is not met.

Why: the same numbers must give the same verdict to any reader.

### 8.3 Firmness

- **8.3.a** A verdict is **"firm"** only if both hold:
  1. it does not change in **any** pre-registered sensitivity: both V (section 5.3), log returns, the bootstrap CI,
     **5 seeds** (of the random benchmarks and the bootstrap *[post-inspection]*), and costs × 2;
  2. the margin to the threshold is **≥ 1 SE**, measured *[post-inspection]*:
     - for a threshold on the Sharpe (a percentile threshold counts, through its Sharpe value from benchmark 4):
       |Sharpe − threshold| ≥ 1 annual SE;
     - for a threshold on a probability (DSR, PSR): |Φ⁻¹(value) − Φ⁻¹(threshold)| ≥ 1, where Φ⁻¹ is the inverse of
       the normal distribution (the same distance in SE units, since the PSR and DSR are Φ(distance / SE)).
- **8.3.b** If either fails, the verdict is **"at threshold"**.

Why: a verdict that flips with a reasonable change of method is not reliable.

### 8.4 Sharpe against money *[owner]*

- **8.4.a** The verdict is given on the **net Sharpe**.
- **8.4.b** Compare the strategy with the benchmark named in the hypothesis (buy & hold if none
  *[post-inspection]*). If the **Sharpe difference** and the **final-balance difference** have **opposite signs**,
  the conclusion MUST be marked **"mixed"** next to the verdict (e.g. "confirmed, mixed").

Why: in notebook 17 the SMA(20) had a higher Sharpe than buy & hold (**0.98 vs 0.88**) but ended with less money
(**17,617 vs 20,754 USDT**).

Note (same Sharpe ≠ same money): in notebook 19 the walk-forward and buy & hold had close Sharpe ratios (**0.97 vs
1.01**) but very different balances (**7,310 vs 12,595 USDT**). The signs agree, so this is not "mixed", but the
Sharpe alone hides the size of the money gap.

---

## 9. USDT conversion & labels

- **9.a** Every amount MUST be stated **on 1,000 USDT** of starting capital. Why: one scale makes reports
  comparable.
- **9.b** Every amount MUST carry one label:
  - **MEASURED**: comes out of the backtest or from real data;
  - **ASSUMED**: an input we chose (e.g. the fee schedule);
  - **DERIVED**: calculated from other numbers.

  Why: the reader must see which numbers are facts and which are choices.
- **9.c** The fixed phrase for an annualized mean is **"mean daily return × 365, uncompounded"** (DERIVED): the
  daily average times 365, without reinvesting gains. It MUST NOT be called "annual profit": what grows the account
  is the **CAGR**. Why: the two can differ a lot when returns are volatile.
- **9.d** **1 bp = 0.10 USDT on 1,000.** Why: it turns any cost in bps into money at a glance.
- **9.e** A drawdown in USDT is measured **from the peak balance**, not from the starting 1,000. Why: a fall after
  a gain looks smaller if measured from the start.

---

## 10. Holdout policy

- **Frozen rule**: a rule whose every parameter is fixed; nothing can change any more.
- **Card**: a short sheet, written before opening, with the exact rule, its metrics and what counts as a "disaster".

These are the 7 rules of [`experiments/holdout-log.md`](../experiments/holdout-log.md) (fixed 2026-12-06,
notebook 19). That file is the record of every opening.

1. The holdout is opened only for a **frozen rule** that passed this protocol on the development block, with a card
   **pre-registered before opening**.
2. At least **12 months** of accumulated holdout: **not before 2027-12-01**.
3. **One opening per rule.** If it fails and is modified, the new version is **not** tested on the same holdout.
4. Every opening is **logged in `experiments/holdout-log.md` before its result is known** (result added right
   after), and **adds to the trials counter**.
5. What has been opened becomes **"seen"**; the new holdout starts the next day.
6. **Every notebook calls `assert_no_holdout`.**
7. A holdout of 1–2 years answers **"did it collapse?"**, not **"does it have an edge?"**
   (SE of Sharpe ≈ 1/√years).

Why: the holdout is the only data that no choice has seen, and each opening uses it up.

---

## 11. Report checklist

Copy this list into the experiment write-up and tick every box. An unticked box means the experiment does not pass.

**Before running**

- [ ] The previous notebook's key numbers reproduce. **If they do not, stop** and fix that first.
- [ ] `assert_no_holdout` is called on every loaded DataFrame (UTC index), before any computation.
- [ ] Windows stated: start, end, number of days and warm-up (UTC).
- [ ] Hypotheses (with benchmark), parameters and seeds written **before** running (pre-registration).
- [ ] Runs start with 1,000 USDT (`initial=1_000`).

**Costs and metrics**

- [ ] Costs at the base case **and** at × 2 (fees, spread and slippage doubled; funding not, reported apart).
- [ ] Perpetuals: 1x, `from_position`; funding on mark price, execution on last price (ASSUMED).
- [ ] Full metrics table (section 3.2) for every strategy and benchmark.
- [ ] Sharpe ± SE (analytic) + 95% CI (analytic and block bootstrap), all annualized; PSR with SR\* = 0.

**Validation and trials**

- [ ] Expanding walk-forward (+ rolling 2 years), with the optimism.
- [ ] Minimum sample for strategies: ≥ 2 years and ≥ 30 round trips out-of-sample (else "inconclusive").
- [ ] Trials: N of this experiment, counter before and after.
- [ ] DSR (always) with both V, raw kurtosis, effective N; verdict on the **minimum** DSR with N = counter after
      ("≤" if the counter is a floor).
- [ ] USDT decomposition (search vs. rest ± SE) with both V.

**Benchmarks and verdict**

- [ ] 4 benchmarks: buy & hold, fixed SMA(20), random with the same exposure, max of N random (+ percentile).
- [ ] Same days for everything, thresholds included.
- [ ] Verdict (confirmed / refuted / inconclusive) + firmness (firm / at threshold), + "mixed" if the Sharpe and
      final-balance differences have opposite signs.

**Presentation**

- [ ] Every USDT amount on 1,000 and labelled MEASURED / ASSUMED / DERIVED.
- [ ] Path plots: equity curve and drawdown.
- [ ] Outputs stamped with the run time in UTC.
- [ ] Findings table, each finding with its window.
- [ ] ≤ 5 Key takeaways, each with a number.
- [ ] Limitations section.
