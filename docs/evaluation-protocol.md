# Evaluation protocol

**Version 1.0 — 2026-12-06**

This document says what every experiment MUST report before its result counts. It is normative: it does not
compute anything new, and every number in it comes from a notebook that already ran.

How to read the keywords:

- **MUST / MUST NOT**: required. A report that breaks one of these rules does not pass.
- **SHOULD**: expected. Skipping it needs a written reason in the report.
- **Why:** the lab result that motivated the rule.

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

- This protocol applies to every **strategy experiment of Phases 4 and 5** (simple models, then intermediate
  and advanced models; see the roadmap in the [README](../README.md)).
- A **strategy** is a rule that decides, from past data only, how much to hold at each bar.
- An experiment **passes** this protocol when:
  1. it meets every MUST rule below, **and**
  2. it gives a verdict on its main hypothesis (section 8).
- Passing is about **process**, not about profit. A strategy whose hypothesis is refuted can pass the
  protocol; a profitable strategy that skipped a MUST rule does not.
- Phase 2 builds the tools (metrics, costs, validation). **No strategy has been approved by this protocol.**
  The SMA rules of notebooks 17–19 are teaching examples, not candidates.
- Each experiment write-up in `experiments/` starts from [`experiments/TEMPLATE.md`](../experiments/TEMPLATE.md)
  and completes the checklist of section 11.
- Changes to this protocol follow section 5 ("Changes to the protocol").

Why: without one fixed standard, each notebook picked its own window, costs and metrics, and the same rule
looked good or bad depending on those choices (sections 1–3 give the numbers).

---

## 1. Data & windows

### 1.1 The three blocks

The data are split in time (UTC) into three blocks, defined in [`src/validation.py`](../src/validation.py):

| Block | Dates (UTC) | Constant | Use |
|---|---|---|---|
| Development | 2017-08-17 → 2025-11-30 | `DEV_END` | build, choose and grade rules |
| Seen | 2025-12-01 → 2026-11-30 | `SEEN_START` | descriptive only |
| Holdout | from 2026-12-01 | `HOLDOUT_START` | sealed (section 10) |

- **Development block**: the data a notebook may use to build, choose and grade a rule.
- **Seen block**: a former holdout that has already been looked at, so it can no longer test anything.
- **Holdout**: data that no notebook loads until a frozen rule is ready.

Rules:

- **1.1.a** Results that choose or grade a rule MUST use only the development block.
  Why: a block that was used to choose a rule cannot also test it.
- **1.1.b** The seen block MUST be used only descriptively (plots, summary statistics). It MUST NOT choose or
  grade a rule. Why: it has been looked at, so it is no longer out-of-sample.
- **1.1.c** **Open question:** the seen block may one day be merged into development. Until that is decided
  (and the protocol version is raised), 1.1.b holds.

### 1.2 The holdout guard

- **1.2.a** Every notebook MUST call `assert_no_holdout` (in `src/validation.py`) on **every** DataFrame and
  Series it loads, **before** computing anything with it.
- **1.2.b** A notebook that grades a rule SHOULD call `assert_no_holdout(obj, require_dev=True)`, which also
  refuses the seen block.

Why: the guard raises `HoldoutViolation` as soon as one timestamp is on or after `HOLDOUT_START`. A check that
runs after the computation is too late: the number has already been seen.

### 1.3 Declaring the window

- **Warm-up**: the number of days a rule needs before it can trade (e.g. 20 days for an SMA(20), the 20-day
  simple moving average).
- **1.3.a** Every result MUST state its **start date, end date, number of days and warm-up**.
- **1.3.b** The start date MUST be the first day after the warm-up, not the first day of data.

Why: moving the start by 180 days lowered the Sharpe ratio of the SMA(20) from 0.985 to 0.76
(notebook 17 → notebook 18). The window is part of the result.

---

## 2. Costs

All constants below are in [`src/costs.py`](../src/costs.py).

- **Maker / taker**: a maker order waits in the order book; a taker order executes at once against it. The
  taker usually pays more.
- **Basis point (bp)**: 0.01% = 0.0001 (`BPS`).
- **Round trip**: one entry plus one exit, so two sides of costs.

### 2.1 Rules

- **2.1.a** Every return, Sharpe ratio and balance MUST be **net of costs**. Gross figures MAY appear only
  next to the net ones, labelled "gross".
- **2.1.b** Fees come from `FEES` (Binance VIP 0, no BNB discount):

  | Venue | Maker | Taker |
  |---|---|---|
  | Spot (`SPOT`) | 0.10% | 0.10% |
  | Perpetual (`PERP`) | 0.02% | 0.05% |

  The base case is **taker on both sides** (`round_trip_fee_bps`), plus spread and impact from
  `spread_impact_bps` / `per_side_cost`.
- **2.1.c** Reference round trip on 1,000 USDT, taker → taker, fees + spread + impact:
  **spot 20.00 bps = 2.0 USDT; perpetual 10.02 bps = 1.0 USDT.**
- **2.1.d** **Buy & hold pays the entry and the exit** (it is closed at the end with `close_at_end` in
  [`src/long_flat.py`](../src/long_flat.py)). Why: otherwise the benchmark gets a free exit that the strategy
  does not.
- **2.1.e** **Funding** (perpetuals only): a periodic payment between longs and shorts. It MUST be the
  **measured** rate (`FUNDING_SOURCE`, applied with `funding_events` and `funding_payment`), never an assumed
  constant. Note, from `funding_events`: Binance computes funding on the mark price; notebook 12 used the
  last-trade price and reported the difference.
- **2.1.f** **Execution timing:** the signal is computed at the **close of day t** and executed at the
  **open of day t+1** (`timing="next_open"` in `build_segments` / `positions`). `"same_bar"` MUST NOT be used
  for a decision that reads the close. Why: deciding at a bar's open with that bar's close is look-ahead.

### 2.2 Cost sensitivity

- **2.2.a** Every experiment MUST also run with **costs × 2** (every per-side cost doubled).
- **2.2.b** If the verdict changes at × 2, its firmness is **"at threshold"** (section 8.3).

Why: the SMA(20) paid **3,421 USDT of costs in 166 round trips** (notebook 17), and that flipped its ranking
against buy & hold.

---

## 3. Metrics & conventions

All functions below are in [`src/metrics.py`](../src/metrics.py) unless another file is named.

### 3.1 Conventions

- **Simple return**: `price_t / price_{t-1} − 1` (`simple_returns`). **Log return**: `ln(price_t / price_{t-1})`
  (`log_returns`).
- **3.1.a** The main metrics MUST use **simple daily returns**. Log returns are a sensitivity.
- **3.1.b** Risk-free rate **rf = 0**.
- **3.1.c** Annualize with **√365** (crypto trades every day): `annualize_sharpe(x, periods_per_year=365)`.
- **3.1.d** Standard deviations use **ddof = 1** (divide by n − 1), as `sharpe` and `moments` do.

Why: buy & hold had a Sharpe of **0.88 with simple returns and 0.53 with log returns** (notebook 17). The
definition changes the conclusion, so it is fixed before running.

### 3.2 The required metrics table

Every strategy and every benchmark MUST get one row with all these columns, on the same days (section 7):

| Column | Definition | Code |
|---|---|---|
| Final balance | USDT at the end, starting from 1,000 | `metrics(run)["final equity"]` (`long_flat.py`) |
| CAGR | Compound annual growth rate: the yearly rate that turns the start balance into the final one | `cagr` |
| Max drawdown (%) | Deepest fall from a running peak, as % of that peak | `max_drawdown` |
| Max drawdown (USDT) | The same fall in USDT, **measured from the peak balance** | no function yet |
| Peak → recovery | Days from the peak to the first day back at it; if never: **"not recovered, ≥ X days"** | `drawdown_durations` |
| Sharpe ± SE | Mean / σ of daily returns × √365, with its standard error (3.3) | `sharpe`, `sharpe_standard_error` |
| Sortino | Like Sharpe, but risk = only returns below **0**, the squares divided by **ALL** days | `sortino`, `downside_deviation` |
| Calmar | CAGR / \|max drawdown\|, both over the **full window** | `calmar` |
| Round trips | Number of entries with their exits | `round_trips` (`long_flat.py`) |
| Costs (USDT) | Sum of fees + spread + impact (+ funding, shown separately) | `run.costs` (`long_flat.py`) |
| Hit rate | Share of round trips with a net return > 0 *(post-inspection: defined on `round_trips(run)["net_ret"]`)* | no function yet |
| Exposure | Share of the time in the market | `metrics(run)["time in market (%)"]` (`long_flat.py`) |

- **Standard error (SE)**: how much an estimate would move if we had another sample of the same length.
- **3.2.a** A drawdown not recovered by the end of the window MUST be written as "not recovered, ≥ X days",
  never as a finished duration. Why: `drawdown_durations` marks it as censored; its true length is unknown.

### 3.3 Uncertainty of the Sharpe ratio

- **3.3.a** The **main** SE MUST be the analytic one with skewness and kurtosis:
  `sharpe_standard_error(returns, method="psr")`.
  - **Skewness**: asymmetry of returns (negative = big losses more common than big gains).
  - **Kurtosis**: fatness of the tails (normal = 3; `moments` gives the raw value).
- **3.3.b** The **check** MUST be a block bootstrap with **20-day blocks**:
  `bootstrap_ci(returns, stat=sharpe, block_len=20, seed=<declared>)`.
  - **Block bootstrap**: resample the days in blocks of consecutive days, so that clusters of volatility stay
    together.
- **3.3.c** Both MUST be reported. Which one decides is fixed **before** running (the analytic one), not chosen
  after seeing which is narrower.
- **3.3.d** Report the **PSR** with **SR\* = 0**: `psr(returns, sr_star=0.0)`.
  - **PSR (Probabilistic Sharpe Ratio)**: the probability that the true Sharpe is above SR\*, given the sample.

### 3.4 Labels that MUST NOT be mixed

- **"± 1 SE" is not a "95% CI".** A 95% confidence interval is about **± 1.96 SE**. Write which one is shown.
- **PSR is not DSR.** The PSR tests one rule; the DSR (section 5) corrects for having tried many.
- **Significant is not profitable.** A Sharpe that is significantly above 0 can still lose to buy & hold.

---

## 4. Validation

- **In-sample**: the data used to choose the rule. **Out-of-sample**: data the choice never saw.
- **Walk-forward**: choose on the past, test on the next period, then move forward and repeat.

### 4.1 Main scheme

- **4.1.a** The main validation MUST be an **expanding walk-forward** (the training window grows: it always
  starts at the first day of data): `walk_forward_splits(index, test_periods, mode="expanding")`.
- **4.1.b** The rule is **re-chosen every 12 months**. The **first out-of-sample period starts on 2020-01-01**.
- **4.1.c** Every fold, train and test, MUST lie **inside the development block**.
- **4.1.d** Sensitivity: a **rolling walk-forward with a 2-year window** (the window slides and keeps only the
  last 2 years): `walk_forward_splits(..., mode="rolling", rolling_years=2)`.

### 4.2 Complement: purged k-fold

- **k-fold**: cut the data into k blocks; each block is the test once and the rest is the training set.
- **Purge**: remove from training the days whose label overlaps the test block. **Label horizon**: how many
  days ahead the label looks.
- **Embargo**: also remove some days right after the test block.
- **4.2.a** A purged k-fold MAY complement the walk-forward: `purged_kfold_splits(index, k, label_horizon,
  embargo)` (`purged_kfold_detail` shows the removed days).
- **4.2.b** **Purge = the label horizon. Embargo = the longest lookback of any feature** (e.g. the length of the
  longest moving average used as a feature).
- **4.2.c** **Shuffled k-fold MUST NOT be used** (random days in each fold), except in demos labelled as demos
  (`shuffled_kfold_splits` exists only for that).

Why (k-fold): even purged, the k-fold trains on blocks that come **after** the test block. The big leak is not
the neighbouring days; it is that **the future chooses the variant**.

### 4.3 What to report

- **4.3.a** Report the **optimism** = in-sample Sharpe − out-of-sample Sharpe *(no function yet)*.
- **4.3.b** **Minimum out-of-sample sample: ≥ 2 years and ≥ 30 round trips.** If either is not met, the verdict
  MUST be **"inconclusive"**, never "refuted".

Why: in notebook 19 the expanding walk-forward gave an out-of-sample Sharpe of **0.97 ± 0.41** and
**7,310 USDT**, against **1.215 in-sample**. The in-sample number overstated the rule.

---

## 5. Variants & trials

### 5.1 What counts as a trial

- **Trial**: any variant whose result on development data was seen. That includes parameters, features,
  models, and **meta-rules** (e.g. the validation scheme itself).
- A re-run that **only fixes a bug** without changing the rule is **not** a trial.

### 5.2 The cumulative counter

- **5.2.a** Every experiment MUST record, in the **Trials** field of `experiments/TEMPLATE.md` (section 5b):
  N for this experiment, the counter **before**, and the counter **after**.
- **5.2.b** The counter is **cumulative per dataset** and never goes down.
- **Current value for BTCUSDT spot, 1d, development block: ≥ 18.**

  | Source | Trials |
  |---|---|
  | Phase 1 | N unknown (counted as at least 1) |
  | Notebook 17 | 1 |
  | Notebook 18 | 12 |
  | Notebook 19 | +4 meta-rules |
  | **Total** | **≥ 18** |

- **5.2.c** Every opening of the holdout adds to the counter (section 10, rule 4).

### 5.3 Deflated Sharpe Ratio

- **DSR (Deflated Sharpe Ratio)**: the PSR, but with SR\* raised to the Sharpe that the best of N trials with
  no edge would reach by luck.
- **5.3.a** Compute it with `deflated_sharpe(sr, n_obs, skew, kurtosis, n_trials, sharpe_variance)` using
  **daily** Sharpe ratios and **T = number of days**. Never mix in annualized values.
- **5.3.b** SR\* (called SR0 here) comes from `expected_max_sharpe(n_trials, sharpe_variance)`.
- **5.3.c** The report MUST show the DSR with **both** variances V:
  - **V (a)**: the variance of the Sharpe ratios of the variants tried;
  - **V (b)**: SE² of the chosen Sharpe ratio.
- **5.3.d** The report MUST show the **effective N**: `effective_n_trials` (the number of independent trials,
  given how correlated the variants are).
- **5.3.e** **Verdict rule:** use the **minimum** of the two DSRs, computed with the **raw N of the cumulative
  counter**. Threshold: **0.95**. The effective N is informative only; it does not decide.

### 5.4 USDT decomposition

- **5.4.a** For each V, the report MUST split the chosen rule's excess result in USDT into: the part
  **explained by the search** (luck of picking the best of N) + the **rest ± its error** *(no function yet)*.

Why: in notebook 18 the search explains **143 USDT** of the SMA(40) with V (a) but **257 USDT** with V (b); with
V (b) the 95% range of the rest (**−29 to 577 USDT**) crosses 0. With N = 18, the DSR with V (b) falls to
**0.943**, below the 0.95 threshold.

### 5.5 Changes to the protocol

- A change made **after seeing a result** MUST raise the protocol version **and** add **1 trial** to the
  counter.
- A change made **before running** does not count as a trial.

---

## 6. Benchmarks

All four benchmarks are MUST. They use the same costs (section 2) and the same days (section 7).

1. **Buy & hold**: buy at the start, sell at the end, paying both sides.
2. **Simple rule = SMA(20), FIXED**: long when the close is above its 20-day average, flat otherwise, never
   re-optimized (`sma_signal(close, window=20)`). Not the SMA(40): that one came out of a search.
3. **Random with the same exposure**: shuffle the in-market and out-of-market spells (same trades, same
   exposure) with `shuffle_spells(exposure, rng)`, **1,000 simulations, a fixed seed that is declared**.
   - If the position is not binary (not just 0 or 1): shuffle **20-day blocks of the position**
     *(no function yet)*.
4. **Maximum of N random**: the best of N random strategies, repeated *(no function yet)*.
   - **Main:** N = the variants of this experiment. **Sensitivity:** N = the cumulative counter.
   - Report the **percentile** of the strategy in that distribution.
   - Default threshold (each experiment pre-registers its own): **95th percentile**.

Why: random timing with the same exposure has a **median Sharpe of 0.44, not 0** (notebook 18), so "beats 0"
is too easy. The SMA(20) sat at the **89th percentile** against its random benchmark.

---

## 7. Same-day comparison

- **7.a** Strategies, benchmarks **and thresholds** MUST be computed on **exactly the same dates**: the days
  after the **longest warm-up** of everything being compared.
- **7.b** A threshold taken from a different window MUST NOT be used.

Why: in notebook 19 the threshold of hypothesis H2 came from a different window than the result it was
compared with (a design error).

---

## 8. Hypotheses & verdicts

### 8.1 Pre-registration

- **Pre-registration**: writing down the test before running it, so the result cannot change the question.
- **8.1.a** Each hypothesis MUST be written **before running**, with:
  - the statement (with direction);
  - the metric;
  - the window;
  - the threshold, **in the same window** (section 7);
  - what would refute it;
  - the sensitivities that will be run.

### 8.2 Mechanical verdict

- **8.2.a** The verdict is one of **confirmed / refuted / inconclusive**, applied mechanically from 8.1.
- **8.2.b** "Inconclusive" is forced when the minimum sample of 4.3.b is not met.

### 8.3 Firmness

- **8.3.a** A verdict is **"firm"** only if both hold:
  1. it does not change in **any** pre-registered sensitivity: both V (section 5.3), log returns, the bootstrap
     SE, **5 seeds**, and costs × 2;
  2. the margin to the threshold is **≥ 1 SE**.
- **8.3.b** If either fails, the verdict is **"at threshold"**.

### 8.4 Sharpe against money

- **8.4.a** The verdict is given on the **net Sharpe**.
- **8.4.b** If the Sharpe and the final balance point in **opposite directions**, the conclusion MUST be
  **"mixed"**.

Why: in notebook 19 the walk-forward ended with **7,310 USDT** against **12,595 USDT** for buy & hold, while
their Sharpe ratios were **0.97 against 1.01**: a ranking on Sharpe alone would hide the money gap.

---

## 9. USDT conversion & labels

- **9.a** Every amount MUST be stated **on 1,000 USDT** of starting capital.
- **9.b** Every amount MUST carry one label:
  - **MEASURED**: comes out of the backtest;
  - **ASSUMED**: an input we chose (e.g. the fee schedule);
  - **DERIVED**: calculated from other numbers.
- **9.c** The fixed phrase for an annualized mean is **"mean daily return × 365, uncompounded"** (DERIVED).
  It MUST NOT be called "annual profit". What grows the account is the **CAGR**.
- **9.d** **1 bp = 0.10 USDT on 1,000.**
- **9.e** A drawdown in USDT is measured **from the peak balance**, not from the starting 1,000.

---

## 10. Holdout policy

These are the 7 rules of [`experiments/holdout-log.md`](../experiments/holdout-log.md) (fixed 2026-12-06,
notebook 19). That file is the record of every opening.

1. The holdout is opened only for a **frozen rule** that passed this protocol on the development block, with a
   card **pre-registered before opening** (the exact rule, its metrics, and what counts as a "disaster").
2. At least **12 months** of accumulated holdout: **not before 2027-12-01**.
3. **One opening per rule.** If it fails and is modified, the new version is **not** tested on the same
   holdout.
4. Every opening is **logged in `experiments/holdout-log.md`** and **adds to the trials counter**.
5. What has been opened becomes **"seen"**; the new holdout starts the next day.
6. **Every notebook calls `assert_no_holdout`.**
7. A holdout of 1–2 years answers **"did it collapse?"**, not **"does it have an edge?"**
   (the SE of an annual Sharpe ≈ 1/√years).

---

## 11. Report checklist

Copy this list into the experiment write-up and tick every box. An unticked MUST box means the experiment
does not pass.

**Before running**

- [ ] The previous notebook's key numbers reproduce. **If they do not, stop** and fix that first.
- [ ] `assert_no_holdout` is called on every loaded DataFrame, before any computation.
- [ ] Windows stated: start, end, number of days and warm-up (UTC).
- [ ] Parameters, seeds and hypotheses written **before** running (pre-registration).

**Costs and metrics**

- [ ] Costs at the base case **and** at × 2.
- [ ] Full metrics table (section 3.2) for every strategy and benchmark.
- [ ] Sharpe ± SE: analytic (main) **and** 20-day block bootstrap (check), plus PSR with SR\* = 0.

**Validation and trials**

- [ ] Expanding walk-forward (+ rolling 2 years), with the optimism (in-sample − out-of-sample Sharpe).
- [ ] Minimum sample: ≥ 2 years and ≥ 30 round trips out-of-sample (else "inconclusive").
- [ ] Trials: N of this experiment, counter before and after.
- [ ] DSR with both V, effective N, verdict on the **minimum** DSR with the raw cumulative N.
- [ ] USDT decomposition (search vs. rest ± error) with both V.

**Benchmarks and verdict**

- [ ] 4 benchmarks: buy & hold, fixed SMA(20), random with the same exposure, max of N random (+ percentile).
- [ ] Same days for everything, thresholds included.
- [ ] Verdict (confirmed / refuted / inconclusive) + firmness (firm / at threshold), + "mixed" if Sharpe and
      money disagree.

**Presentation**

- [ ] Every USDT amount on 1,000 and labelled MEASURED / ASSUMED / DERIVED.
- [ ] Path plots: equity curve and drawdown.
- [ ] Outputs stamped with the run time in UTC.
- [ ] Findings table, each finding with its window.
- [ ] ≤ 5 Key takeaways, each with a number.
- [ ] Limitations section.
