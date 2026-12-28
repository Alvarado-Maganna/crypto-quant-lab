# Evaluation protocol

**Version 2.1 — 2026-12-27** (version 2.0: 2026-12-23; version 1.3: 2026-12-21; version 1.2: 2026-12-11; version 1.1: 2026-12-10; version 1.0: 2026-12-06)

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
- **[v1.1]**: a rule that is new or changed in version 1.1. **[v1.1, was draft Bx]**: a Phase 4 draft definition
  (B1–B9, used by `src/report.py` and the cards of experiments 22–24) adopted as a rule. Every v1.1 change is listed
  in [Changes from v1.0](#changes-from-v10).
- **[v1.2]**: added or changed in version 1.2 (section 12 and the lines that point to it).
- **[v1.3]**: added or changed in version 1.3. Each change sits in the rule it changes;
  row V3 of the table below lists them.
- **[v2.0]**: added or changed in version 2.0 (section 13, rule 8.4.c and the lines that point to them).
- **[v2.1]**: added or changed in version 2.1 (section 14, the team line of PF9 and the lines that point to them).

Code is cited by its real name in `src/`. Where a rule has no helper yet, the text says **"no function yet"**:
the rule still applies, and the notebook computes it inline.

Contents:
[Changes from v1.0](#changes-from-v10) ·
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
[11. Report checklist](#11-report-checklist) · [12. Intraday bars, pooled coins and kill switch (v1.2)](#12-intraday-bars-pooled-coins-and-kill-switch-v12) ·
[13. Baskets of several markets](#13-baskets-of-several-markets-v20) · [14. The open door, paper and small money](#14-the-open-door-paper-and-small-money-v21)

---

## Changes from v1.0

Version 1.1 was written **after** seeing the results of experiments 22–24, so by section 5.5 it raises the version
and adds 1 trial to the counter (change V0). It applies from now on: **it does not re-grade experiments 22–24**,
whose cards keep their v1.0 labels. No v1.0 rule is deleted; where one is replaced, the text says what replaced it.

| # | Section | Change | Why | Source |
|---|---|---|---|---|
| V0 | 5.5, 5.2 | Version raised to 1.1 and +1 trial (meta-rule) on the BTCUSDT spot 1d development counter: ≥ 20 → ≥ 21; the 5.2 table gets rows for experiments 22, 23, 24 and this version | 5.5: a change made after seeing a result raises the version and adds 1 trial | `experiments/trial-counter.md`; cards 22–24, section 5b |
| B1 | 3.2 | Hit rate = share of round trips with a net return strictly > 0; the forced exit counts | v1.0 marked it "no function yet" and did not say "strictly" | was draft B1 (`src/report.py`, `hit_rate`; `experiments/TEMPLATE.md` 5c) |
| B2 | 6, benchmark 3 | The random row of the metrics table = the median of each column separately, labelled "median of n_reps" | v1.0 did not say how one row summarizes 1,000 simulations | was draft B2 (`random_benchmark_row`) |
| B3 | 6, benchmark 3 | Non-binary position: shuffle non-overlapping 20-day blocks from the first day; the last, shorter block also enters; blocks kept intact. Provisional | v1.0 said "20-day blocks" without saying how; never used (fractional size is not built) | was draft B3 (`shuffle_blocks`) |
| B4 | 6 | Percentile = share of the sample strictly below; threshold value = `np.quantile`, numpy's default (linear) method | v1.0 did not fix the tie rule or the quantile method | was draft B4 (`percentile_below`, `threshold_value`) |
| B5 | 3.2, 9.e | Drawdowns as positive magnitudes; the running peak starts at the initial balance; the USDT drawdown is the same fall as the deepest % drawdown, from its peak; the largest USDT fall of any episode may be shown apart | v1.0 had "no function yet" for the USDT drawdown and did not say which episode | was draft B5 (`drawdown_stats`) |
| B6 | 5.3.f | One fixed variant → effective N = 1; the counter is used unadjusted | `effective_n_trials` needs at least two variants | was draft B6 (`dsr_block`) |
| B7 | 4.3.a | Walk-forward optimism = "not applicable (no selection: fixed rule, N = 1)" for a fixed rule | with no selection there is nothing to be optimistic about | was draft B7 (`walk_forward_optimism`) |
| B8 | 4.3.b | 2 years = 2 × 365 = 730 calendar days, missing days included (3.1.e) | v1.0 said "2 years" without a day count; the planner had used 731 | was draft B8 (`min_sample_check`); cards 23–24, section 8 |
| B9 | 3.1.g (new) | The Sharpe uses simple daily returns including the days out of the market | as notebooks 17–19 computed it; v1.0 did not say | was draft B9 (`annual_sharpe`) |
| F1 | 8.3.a–b (marked superseded), 8.3.c (new), 11 | Firmness is judged at the verdict level: confirmed firm = every criterion passes by ≥ 1 SE and none flips; refuted firm = one failing criterion fails by ≥ 1 SE and that same criterion keeps failing under every sensitivity; no firmness for any "inconclusive" | refuting needs only one failing criterion; under v1.0 a rule that fails by a wide margin was still "at threshold" if any margin was small | `experiments/review-m5-m7-f4.md`, "Mechanical verdicts"; cards 23–24, section 7 |
| P1 | 8.1.b (new), 11 | Pre-run commit: the notebook is committed without outputs (`outputs: []`, `execution_count: null`) before it runs; the card cites the pre-run and the run commit; between them only outputs, execution counts and metadata change. It proves the code was fixed before the committed run, not that no earlier run happened | without it, "written before running" rests on the author's word | `experiments/review-m5-m7-f4.md`, finding 1; `experiments/review-m8-f4.md`, finding 7 |
| P2 | 8.1.d (new), 11 | The first code cell prints the start time and the last cell the end time with the notebook's own `now_utc()` (UTC); the card takes both from the notebook's output | cards 23 and 24 had end times that were not in the saved outputs | `experiments/review-m5-m7-f4.md`, finding 9 |
| S1 | 8.1.c (new), 11 | Card sealing: after the pre-registration commit only the header's Status and Related notebook(s), and sections 6–9, may change; anything else is a deviation in section 8 | this was the practice of Phase 4; now it is a rule | `experiments/review-m5-m7-f4.md`, "Sealing" and finding 10 |
| A1 | 1.2.c (new), 11 | Every non-candle input a rule reads MUST enter as extra columns of `bars` (so `.loc[:d]` and `.loc[:end]` cut it), pass `assert_no_holdout(obj, require_dev=True)`, and have its timestamp convention and window stated in the card | `assert_causal`, `end` and the engine's holdout check see only `bars` | `docs/backtester.md`, section 5; `experiments/review-m8-f4.md`, finding 6 |
| G1 | 6.a (new, informative) | Position agreement with a "twin" (a rule the card names as a close relative of an already-tried rule) is informative only; ≥ 99% [owner] is flagged "check", also for the report's agreement with SMA(20); no low threshold; twins are separate trials | the catalog said "very different results = bug" without a number | card 23, sections 4 and 8 (84.58%, section 7) |
| R1 | 5.3.h (new) | An experiment with more than one variant MUST NOT run until the report computes V (a), the effective N, the max of N random with N = the variants, and the walk-forward optimism, with synthetic tests | `build_report(..., n_variants > 1)` raises `NotImplementedError` | `src/report.py:707`; `docs/backtester.md`, section 9 |
| K1 | 5.2, 5.2.b, 5.2.e (new), 11 | Counter by the return stream being graded: directional BTC exposure (spot or perpetual, whatever the signal reads) uses the BTCUSDT spot 1d counter; a delta-neutral carry uses its own counter from ≥ 1; mixed → the higher; another coin = another dataset, pooled → the highest. Consistent with catalog interpretation rule 3; adds the delta-neutral case. This replaces the first v1.1 draft "by signal source" before any run, so it adds no trial | resolves the catalog's open question "does the perp counter start at 1 or inherit 18?"; re-expressing a trend rule through funding or basis cannot lower its counter | `docs/model-catalog.md`, "Carry-forward issues" and interpretation rule 3; `experiments/review-m8-f4.md`, findings 2–5 |
| N1 | 4.3.b, 11 | No exception for carry: the minimum sample applies to every strategy. Every card writes its expected round trips before running, from the signal alone (never returns), once; a later parameter change = +1; below 30 → the owner's go-ahead; two-leg round trip = both legs opened and closed; pooling coins not defined | the carry shortlist row assumed ≈ 34 round trips, "little margin" | `docs/model-catalog.md`, "Phase 5 shortlist", row 1 |
| X1 | 0, 2.2.b | Wording: "Scope of v1.1"; "an experiment with leverage needs a later version". 5.3.g unchanged | v1.1 still has no rules for leverage | — |
| D1 | 2.3.a, 4.3.a, 5.4.a, 6 (benchmarks 3 and 4) | "No function yet" replaced by the function that now exists (`backtest.run(..., cost_scale=2)`, `report.walk_forward_optimism`, `report.dsr_usdt_decomposition`, `report.shuffle_blocks`, `report.random_sharpes` + `report.max_of_n`) | the functions were added in Phase 4 (M2–M3) | `experiments/review-m8-f4.md`, finding 15 |
| V2 | 0, 1, 2, 3, 4, 5.3.h, 6, 11, new 12 | Version 1.2: rules for intraday bars (I1–I10), pooled coins (PC1–PC4), kill switch (KS1), text fixes (TX1 5.3.h `ValueError`, TX2 known-answer tests, TX3 `upper_bound_only`), pointers and checklist items. Meta-rule: the protocol changed after seeing Phase 5 results → +1 trial to the Binance BTCUSDT spot directional counter (≥ 32 → ≥ 33), once; Binance ETHUSDT spot directional counter opened at ≥ 1; carry counter unchanged (pooling rules apply to directional experiments only). Written and committed before any 4h, 1h or ETH prices or returns were loaded for research. | Phase 6 needs intraday and pooling rules | experiments/phase-6-plan.md |
| V3 | 0, 2, 2.2.d, 3.2, 4.3.b, 5.1, 5.2, 5.2.e, 5.2.f (new), 5.5, 10 (rule 8, new), 11, 12 (I9) | Version 1.3: scope extended to Phase 7; a resize is not a round trip; synthetic-only studies add 0 trials; refitted benchmarks add 1 each; old counter values replaced by a pointer to the running record; how a new counter opens; the same coin on another exchange uses the same counter; holdout closed by default for a rule without the label "indications" or "pass", with its window fixed when the rule is frozen. No threshold changes and no card is re-graded. Meta-rule: written after seeing Phase 6 results → +1 trial to each open counter (directional BTC ≥ 64 → ≥ 65; directional ETH ≥ 12 → ≥ 13; delta-neutral carry ≥ 1 → ≥ 2). Written before any Phase 7 run and before any real data is loaded for Phase 7. | Phase 7 needs its scope and these definitions fixed before its first run | `experiments/phase-7-plan.md`; `experiments/phase-6-summary.md`, section 5 |
| V4 | 0, 5.5, 8.4.c (new), 11, 13 (new) | Version 2.0: rules for baskets of several markets (PF0–PF14): trading-day calendar, cash that earns interest, excess returns, one counter for traditional markets, the same basket at equal risk as benchmark, a minimum sample in months, a comparison with the basket chosen by a study with invented markets, a volatility cap with its alarm. For every other experiment, the labels "indications" and "pass" also require a net Sharpe above their benchmark (8.4.c). No card is re-graded. Meta-rule: written after seeing Phase 7 results → +1 trial to each open counter (directional BTC ≥ 67 → ≥ 68; directional ETH ≥ 13 → ≥ 14; delta-neutral carry ≥ 2 → ≥ 3); the new counter "traditional markets, long only" opens at ≥ 18 (PF6). Written before any Phase 8 price is downloaded. | Phase 8 needs rules for baskets, and the labels had a gap (8.4.c) | `experiments/phase-8-plan.md`; `experiments/phase-8-m0a-results.md` |
| V5 | 0, 5.5, 10 (rule 8), 11, 13 (PF9, PF10), 14 (new) | Version 2.1: scope extended to Phase 9; a stricter grade for a team (percentile ≥ 95); the open door, a grade for practice only, with the rules of paper trading and of the first small money (section 14). The labels of a single strategy do not change and no card is re-graded. Meta-rule: written after seeing Phase 8 results → +1 trial to each open counter (directional BTC ≥ 68 → ≥ 69; directional ETH ≥ 14 → ≥ 15; delta-neutral carry ≥ 3 → ≥ 4; traditional markets, long only ≥ 24 → ≥ 25). Written before the search of Phase 9. | A filter that is too hard costs good ideas, and practice without money costs little | `experiments/phase-9-m1-team-bar/tables.md`; `experiments/phase-9-amendment-1.md` and `-2.md` |

**Files touched by v1.1** (besides this protocol): `experiments/TEMPLATE.md`, `experiments/trial-counter.md`,
`docs/model-catalog.md` (dated notes only), `docs/backtester.md` (new), `README.md`, `src/report.py` (docstrings only).

**Files touched by v1.3** (besides this protocol): `experiments/trial-counter.md`, `experiments/holdout-log.md`,
`docs/model-catalog.md` (dated note only), `README.md`. The code constant `PROTOCOL_VERSION` (`src/report.py`) and its
tests move to "1.3" in a later pull request, before any report is generated under v1.3.

**Files touched by v2.0** (besides this protocol): `experiments/TEMPLATE.md`, `experiments/trial-counter.md`, `CLAUDE.md`,
`README.md` and the test that compares the versions. The code follows in later pull requests, before any report is generated under v2.0: `PROTOCOL_VERSION`, the label condition of 8.4.c and the
basket engine of section 13.

**Files touched by v2.1** (besides this protocol): `experiments/TEMPLATE.md`, `experiments/trial-counter.md`, `docs/backtester.md`, `docs/kill-switch.md`,
`README.md`, `CLAUDE.md` (the yes for paper), `experiments/holdout-log.md`, `src/report.py` (the version), `src/doors.py` (new) and the tests that compare the versions.

---

## 0. Purpose & scope

- **Bar**: one row of price data (here, one day: open, high, low, close).

  *[v1.2] For bars other than 1d, or for experiments that pool coins, section 12 governs where it differs from this paragraph.*

- **Strategy**: a rule that decides, from past data only, how much to hold at each bar.
- **Benchmark**: a simple reference strategy that the strategy must beat (section 6).
- This protocol applies to every **strategy experiment of Phases 4–9** (see the roadmap in the
  [README](../README.md)). [v2.1] (v2.0: Phases 4–8; v1.3: Phases 4–7; v1.2: Phases 4–6.) Baskets of several markets follow section 13.
- An experiment **passes** this protocol when:
  1. it meets every MUST rule below, **and**
  2. it gives a verdict on its main hypothesis (section 8).
- Passing is about **process**, not profit. A strategy whose hypothesis is refuted can pass; a profitable one that
  skipped a MUST rule does not.
  [v1.3] This "pass" is not the phase label "pass" (`phase_label()`, `experiments/phase-5-plan.md`, D10). Whether a
  rule may open the holdout depends on its label (section 10, rule 8).
- Phase 2 builds the tools (metrics, costs, validation). **No strategy has been approved by this protocol.**
  The SMA rules of notebooks 17–19 are teaching examples, not candidates *[post-inspection]*.
- [v1.1, v1.3, v2.0, v2.1] **Scope of v2.1**, the same as that of v2.0 and also a single exchange-traded fund, long only and without leverage (section 14) *[owner]*: spot, perpetuals **at 1x without leverage** (section 2.2), and long-only
  baskets of exchange-traded funds without leverage (section 13). An experiment with leverage needs a later version.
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
- **1.2.c** [v1.1] **Non-candle inputs.** Every input a rule reads that is not the candles (funding, open interest,
  mark price, any other series) MUST enter as **extra columns of `bars`**, aligned to the daily index, so that
  `bars.loc[:d]` and `bars.loc[:end]` cut it and `assert_causal` and the holdout check see it. Before it is joined to
  `bars`, the series also passes `assert_no_holdout(obj, require_dev=True)`. The card MUST state the **timestamp
  convention**: which value is known at the close of day t (e.g. which 8-hourly funding print), and its window
  (section 3b of the template).
  Why: the engine guards only `bars` and the positions; `assert_causal` and `end` cut only `bars`, so a series
  captured inside the rule's own function is never cut and could leak the future or the holdout
  ([`docs/backtester.md`](backtester.md), section 5).

  *[v1.2] For bars other than 1d, or for experiments that pool coins, section 12 governs where it differs from this paragraph.*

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
  [v1.3] An **entry** takes the position from zero to non-zero; an **exit** takes it back to zero. A direct change from
  long to short is one exit and one entry. A **resize** changes the size without reaching zero or changing sign: it is
  **not** a round trip, it pays costs on the part that changes (as in 12, I8), and the number of resizes is reported
  apart (no function yet: the engine has no fractional size). A position below 0.1% of the account counts as zero. The
  net return of a round trip (hit rate, 3.2) runs from its entry to its exit, resizes included. An annual cost computed
  before a run includes the resizes, not only the round trips.
  Why: otherwise a rule that is always in the market could reach the minimum sample of 4.3.b just by changing its size.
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

  *[v1.2] For bars other than 1d, or for experiments that pool coins, section 12 governs where it differs from this paragraph.*

### 2.2 Perpetuals (v1.0, unchanged in v1.1 except 2.2.b) *[owner]*

- **2.2.a** Perpetuals are traded **only at 1x, without leverage**, with `run_long_flat(..., funding_mode="from_position")`
  (each funding payment is settled by selling or buying a small slice of the position).
- **2.2.b** [v1.1] The margin mode (`funding_mode="margin"`, `mmr`, `MMR_BTCUSDT`) is **out of this protocol** until
  an experiment uses leverage; that will require a later version (v1.0 said "version 1.1"; v1.1 still has no
  leverage rules). Why: at 1x the account cannot be liquidated, so margin rules do not change the result; with
  leverage they would, and v1.1 has no rules for them.
- **2.2.c** Funding MUST use the **measured** rate (fetched by [`src/data/funding.py`](../src/data/funding.py); its
  source is recorded in `FUNDING_SOURCE`), applied with `funding_events` and `funding_payment`. Never an assumed
  constant. Why: an assumed constant hides the periods when funding changes size or sign.
- **2.2.d** Prices: the **funding** notional uses the **mark price** (the `mark_price` column of `src/data/funding.py`,
  passed as `price_at_funding`); **execution** uses the **last price** (the candles). Label: **ASSUMED**, to be checked
  against the exchange's account statements before any live operation ([v1.3]; v1.0 said
  "in Phase 6"). Where `mark_price` is missing, the last price is used and the
  share of such funding times is reported *[post-inspection]*.
  Why: this is how Binance states it computes funding (note in `funding_events`), but the lab has not checked it
  against a real account.

### 2.3 Cost sensitivity *[owner]*

- **2.3.a** Every experiment MUST also run with **costs × 2**: fees, spread and slippage doubled (every part of
  `per_side_parts`: `fee`, `spread_impact`, and `stress` if used). [v1.1] On spot: `backtest.run(..., cost_scale=2)`
  (v1.0: no function yet). Elsewhere, no function yet: wrap the cost function and double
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

  *[v1.2] For bars other than 1d, or for experiments that pool coins, section 12 governs where it differs from this paragraph.*

- **3.1.d** Standard deviations use **ddof = 1** (divide by n − 1), as `sharpe` and `moments` do. Why: so that every
  notebook reproduces the same number.
- **3.1.e** CAGR uses **years = days / 365**, as `cagr` says *[post-inspection]*. Do not use
  `metrics(run)["CAGR (%)"]` of `long_flat.py`, which uses years of 365.25 days. Why: two year lengths give two
  CAGRs for the same run.
- **3.1.f** Runs start with **1,000 USDT**: pass `initial=1_000` to `run_long_flat` (its default is 10,000)
  *[post-inspection]*. Why: with the default, every USDT figure is 10 times too large.
- **3.1.g** [v1.1, was draft B9] The Sharpe uses **simple daily returns including the days out of the market** (a
  flat day is a return of 0), as notebooks 17–19 computed it (`report.annual_sharpe`).
  Why: dropping the flat days would raise the Sharpe of a rule that is rarely in the market, and a reader could not
  tell which definition was used.

  *[v1.2] For bars other than 1d, or for experiments that pool coins, section 12 governs where it differs from this paragraph.*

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
| Max drawdown (USDT) | The same fall in USDT, **measured from the peak balance** (3.2.b) | `report.drawdown_stats` [v1.1] (v1.0: no function yet) |
| Peak → recovery | Days from the peak to the first day back at it; if never: **"not recovered, ≥ X days"** | `drawdown_durations` |
| Sharpe ± SE | Annual Sharpe (daily mean / daily σ × √365) ± annual SE (section 3.3) | `sharpe`, `sharpe_standard_error`, `annualize_sharpe` |
| Sortino | Like Sharpe, but only losses count as risk: each day's shortfall below 0 is squared (0 on up days), averaged over **all** days, then square-rooted | `sortino`, `downside_deviation` |
| Calmar | CAGR / \|max drawdown\|, both over the **full window** | `calmar` |
| Round trips | Entries with their exits; the forced exit at the end counts; [v1.3] a resize does not (section 2) | `round_trips` (`long_flat.py`) |
| Costs (USDT) | Fees + slippage; funding in a separate column | `run.costs`, `run.funding` (`long_flat.py`) |
| Hit rate | [v1.1, was draft B1] Share of round trips with a net return **strictly** > 0, per round trip; the forced exit counts (v1.0: "net return > 0" *[post-inspection]*) | `report.hit_rate` [v1.1] (v1.0: no function yet, from `round_trips(run)["net_ret"]`) |
| Exposure | Share of the time in the market | `metrics(run)["time in market (%)"]` (`long_flat.py`) |

- **3.2.a** A drawdown not recovered by the end MUST be written "not recovered, ≥ X days", never as a finished
  duration *[post-inspection]*. Why: `drawdown_durations` marks it as censored.
- **3.2.b** [v1.1, was draft B5] Drawdowns are written as **positive magnitudes** (USDT and %). The running peak
  **starts at the initial balance**. The USDT drawdown is **the same fall as the deepest % drawdown**, measured from
  its peak (9.e). The largest USDT fall of any episode MAY be shown apart, as an extra, labelled so.
  Why: the deepest fall in % and the largest fall in USDT can be different episodes; one fixed choice keeps the two
  columns of the table about the same fall.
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

  *[v1.2] For bars other than 1d, or for experiments that pool coins, section 12 governs where it differs from this paragraph.*

- **4.2.c** **Shuffled k-fold MUST NOT be used** (random days in each fold), except in demos labelled as demos
  (`shuffled_kfold_splits` exists only for that). Why: each test day has its neighbours in the training set.

Why (k-fold): even purged, the k-fold trains on blocks that come **after** the test block. The big leak is not the
neighbouring days: the variant is chosen with data from after the test period.

### 4.3 What to report

- **4.3.a** Report the **optimism** = (mean, over the folds, of the in-sample Sharpe of the variant chosen in each
  training window) − (Sharpe of the joined out-of-sample test folds), as in notebook 19 *[post-inspection]*.
  [v1.1] `report.walk_forward_optimism` (v1.0: no function yet).
  Why: in notebook 19 the expanding walk-forward gave an out-of-sample Sharpe of **0.97 ± 0.41 (± 1 SE)** and
  **7,310 USDT**, against **1.215** for the winner in-sample (notebook 18). The in-sample number overstated the rule.
  [v1.1, was draft B7] For a **fixed rule** (one variant, nothing chosen) the optimism is written **"not applicable (no
  selection: fixed rule, N = 1)"** (`report.walk_forward_optimism` computes it when there is a selection).
- **4.3.b** **Minimum out-of-sample sample, for strategies (not benchmarks)** *[owner]*: **≥ 2 years** of test days
  and **≥ 30 round trips**, both summed over all test folds *[post-inspection]*. The forced exit at the end counts as
  a round trip (it pays costs). If either is not met, the verdict MUST be **"inconclusive"**, never "refuted".
  A low-turnover rule may never reach 30 round trips; it can then only be "inconclusive".
  [v1.1, was draft B8] **2 years = 2 × 365 = 730 calendar days**, missing days included (3.1.e; `report.min_sample_check`).
  [v1.1] **No exception for carry**: the minimum sample applies unchanged to every strategy, funding carry included
  (≥ 730 days and ≥ 30 round trips). **Every card** writes its **expected number of round trips** in section 5,
  before running (DERIVED). It is computed **from the signal alone** (positions, never returns or P&L), **once**; any
  parameter changed after the estimate is a new variant (+1, 5.1). If the estimate is below 30, the card says so and
  the owner gives the go-ahead before the run. If the run gets fewer than 30, the verdict is "inconclusive", as above.
  A **two-leg round trip** = opening and closing both legs (catalog, "Interpretation rules v2", rule 1). Pooling coins
  to reach 30: not defined in v1.1 (5.2.e (d)); [v1.3] defined since v1.2 (12, PC2).
  [v1.3] Resizes never count towards the 30 (section 2).
  Why: with few trades or few years, the result depends on luck more than on the rule. The carry row of the
  catalog's Phase 5 shortlist assumed ≈ 34 round trips pooled, "little margin" (`docs/model-catalog.md`).

*[v1.2] For bars other than 1d, or for experiments that pool coins, section 12 governs where it differs from this paragraph.*

---

## 5. Variants & trials

### 5.1 What counts as a trial

- **Variant**: one version of a rule (one parameter value, one feature set, one model, one validation scheme).
- **Trial**: any variant whose result on development data was seen. That includes **meta-rules** (rules for choosing
  rules, e.g. the validation scheme itself).
- A re-run that **only fixes a bug** without changing the rule is **not** a trial.
- [v1.3] **Synthetic data.** A study that uses only synthetic data adds **0 trials**, whether or not it is a
  known-answer test (12, TX2), because no result on development data is seen.
  - Synthetic = simulated by a formula with a declared seed. No price, return or funding series of a real market is
    loaded. Real returns that are shuffled or resampled are **not** synthetic. Parameters may be assumed, or
    taken from a few whole-window summary figures (for example, volatility or kurtosis) already committed in this
    repository before the study is written, cited. They are never the result of a strategy (buy & hold is allowed) and
    never a series by period (for example, yearly returns).
  - The study gets no verdict and no phase label, and it is not evidence of an edge in any market. Simulated strategies
    may go through `verdict()` and `phase_label()` to measure how the bar behaves.
  - The idea gets no credit: the same idea on real data is a new variant and pays its trial.
- [v1.3] **Refitted benchmark**: a benchmark whose parameters are estimated or chosen on the training folds of the
  experiment. It adds **1 trial** each, because its result on development data is seen (the practice of experiments 26,
  32 and 35). The four benchmarks of section 6 are not refitted and add 0.

Why: every result seen can steer the next choice, even when the variant is discarded.

### 5.2 The cumulative counter

- **Dataset**: exchange + symbol + instrument (spot / perpetual) + block *[post-inspection]*. [v1.3] The bar frequency is
  stated but is not part of it (12, I9; v1.0 included it). **1d** = daily bars. Trials on a related dataset (same coin)
  SHOULD be listed in the Trials table for information. [v1.1] A dataset still defines the data; **which counter** an
  experiment on a dataset uses is set by 5.2.e (the return stream being graded). [v1.3] A new dataset does **not** open
  a counter by itself (v1.0 said it did); a counter opens only under 5.2.f.

  *[v1.2] For bars other than 1d, or for experiments that pool coins, section 12 governs where it differs from this paragraph.*

- **5.2.a** Every experiment MUST record in the **Trials** section of `experiments/TEMPLATE.md` (5b):
  N for this experiment, the **counter before**, and the **counter after = before + N** *[owner]*.
- **5.2.b** [v1.1] The counter is **cumulative per counter** (5.2.e; v1.0: "per dataset") and never goes down.
- **5.2.c** Every opening of the holdout adds to the counter (section 10, rule 4).
- [v1.3] **Current values** are written only in the running record,
  [`experiments/trial-counter.md`](../experiments/trial-counter.md), never here. Every counter is a floor ("≥"); the BTC
  one because Phase 1 is "N unknown", counted as 1 *[post-inspection]*. The table below is **history**: how the
  directional BTC counter went from ≥ 18 (v1.0) to ≥ 21 (v1.1).

  | Source | Trials |
  |---|---|
  | Phase 1 | N unknown (counted as 1) |
  | Notebook 17 | 1 |
  | Notebook 18 | 12 |
  | Notebook 19 | +4 meta-rules |
  | [v1.1] Experiment 22 (F4.1 reproduction) | +0 |
  | [v1.1] Experiment 23 (F4.2 TSMOM(20)) | +1 |
  | [v1.1] Experiment 24 (F4.4 z-score −2/0) | +1 |
  | [v1.1] Protocol v1.1 (meta-rule, 5.5) | +1 |
  | **Total at v1.1 (2026-12-10)** | **≥ 21** |

  Reference (DERIVED by hand, with an annual SE of 0.412 and `metrics.expected_max_sharpe`): the SR0 bar moves from
  **0.783** (N = 20; card 24, section 7: 0.783092) to **0.792** (N = 21).

Why: the best of 18 tries looks better than a single try by luck alone (section 5.3).

- **5.2.e** [v1.1] **Counter by the return stream being graded.** The DSR's N counts tries graded on the same return
  stream. (It settles the catalog's open question "does the perp counter start at 1 or inherit 18?",
  [`docs/model-catalog.md`](model-catalog.md), "Carry-forward issues".)
  - **(a)** **Directional exposure to BTC** (long/flat or long/short, on spot or on the perpetual, whose P&L comes from
    the BTC price) uses the **directional BTC** counter (v1.1 called it
    "BTCUSDT spot 1d development"), **whatever the signal reads** (price,
    funding, basis, open interest, volume, mark price). The perpetual's price is nearly the same series as spot.
    [v1.3] The same holds on any exchange, in any quote currency and through any instrument (futures, a fund, …) whose P&L
    comes from the BTC price: same counter, never a new one. A position that mixes several assets uses the **highest** of
    their counters.
  - **(b)** A **delta-neutral spot + perpetual position** (carry: long spot and short perpetual of equal notional;
    P&L = funding + basis change − costs) uses its own counter, **"BTCUSDT delta-neutral carry, development"**.
    Counter opened at **≥ 1** in v1.1 (a floor: funding was looked at descriptively in notebooks 05, 13, 20
    and 21); counter after = before + the variants. [v1.3] Current value: `experiments/trial-counter.md`.
  - **(c)** A **partially hedged or mixed** position uses the **higher** of the two counters.
  - **(d)** **Another coin is another dataset** (5.2) with its own counter ([v1.3] opened under 5.2.f);
    trials on BTC are listed for information.
    An experiment that pools several coins uses the **highest** counter among them. Pooling coins to reach the minimum
    sample (4.3.b) is **not defined in v1.1**. [v1.3] Defined since v1.2 (12, PC2).

    *[v1.2] For bars other than 1d, or for experiments that pool coins, section 12 governs where it differs from this paragraph.*

  Why: a directional rule is graded on BTC returns whatever it reads, so re-expressing a trend rule through funding or
  basis cannot lower its counter. A delta-neutral carry is graded on a different stream. This keeps catalog
  interpretation rule 3 (a signal traded on spot uses the spot counter) and adds the delta-neutral case. Reference,
  DERIVED by hand (annual SE ≈ 0.49 for ~4.2 years of perpetual data, as in the catalog; `metrics.expected_max_sharpe`):
  a carry with 4 variants, N = 5 → SR0 ≈ 0.58; the same carry on the directional counter, N = 25 → ≈ 0.98. [v1.3] (Example with
  the v1.1 counters.)

- **5.2.f** [v1.3] **Opening a counter.** A return stream that no existing counter covers (for example, a new coin) opens
  its own counter, written in `experiments/trial-counter.md` **before** any experiment on it. Starting value:
  - **1**, as a floor;
  - **+ 1** if the lab had already looked at that stream descriptively (a plot, a table or a statistic);
  - **+ 1 for each variant** whose result on that stream had already been seen.

  It applies to counters opened after v1.3; existing counters are not recomputed. Meta-rule
  trials of earlier protocol versions are not inherited: there were no results on that stream to react to. Another
  exchange, quote currency, bar size, or instrument with the same exposure does not open a counter (5.2.e, 12 I9).
  Why: a first look already steers later choices. The ETH counter reached ≥ 2 before its first experiment in this way
  (`experiments/phase-6-amendment-2.md`, AM13).

### 5.3 Deflated Sharpe Ratio

- **DSR (Deflated Sharpe Ratio)**: the PSR, with SR\* raised to the Sharpe that the best of N trials with no edge
  would reach by luck. Here that raised SR\* is called **SR0**.
- **5.3.a** The DSR is computed **always**, even when this experiment has only one variant *[owner]*.
- **5.3.b** Use `deflated_sharpe(sr, n_obs, skew, kurtosis, n_trials, sharpe_variance)` with **daily** values:
  daily Sharpe, `n_obs` = T = number of days, daily variances. Never mix in annualized values.

  *[v1.2] For bars other than 1d, or for experiments that pool coins, section 12 governs where it differs from this paragraph.*

- **5.3.c** **Kurtosis convention** *[owner]*: the function expects **raw kurtosis (normal = 3)**, i.e.
  `moments(returns)["raw kurtosis"]`, and `moments(returns)["skewness"]`. Passing the **excess** kurtosis (normal = 0)
  gives a **wrong DSR without any error**.
- **5.3.d** SR0 comes from `expected_max_sharpe(n_trials, sharpe_variance)`.
- **5.3.e** The report MUST show the DSR with **both** variances V:
  - **V (a)**: the variance of the daily Sharpe ratios of the variants tried;
  - **V (b)**: (daily SE of the chosen Sharpe)².

  If this experiment has a single variant, V (a) cannot be computed: use V (b) alone and say so *[post-inspection]*.
- **5.3.f** The report MUST show the **effective N**: `effective_n_trials` (the number of independent trials, given
  how correlated the variants are). [v1.1, was draft B6] With **one fixed variant**, the effective N = 1 and the
  counter is used **unadjusted**.
- **5.3.g** **Verdict rule** *[owner]*: use the **minimum** of the two DSRs, with **N = the counter after this
  experiment** (5.2.a). Threshold: **0.95**. If the counter is a floor ("≥"), the DSR is an **upper bound** and MUST
  be written so ("DSR ≤ x"). The effective N is informative only; it does not decide.

- **5.3.h** [v1.1] **Several variants.** An experiment with more than one variant MUST NOT run until the report computes
  V (a), the effective N, the max of N random with N = the variants, and the walk-forward optimism, each with
  synthetic tests. [v1.2] `build_report(..., n_variants != 1)` raises `ValueError` ("n_variants != 1 is a search: use build_search_report (protocol 5.3.h)"); a search with more than one variant MUST go through `build_search_report`.
  Why: without them, a search would be graded as if it were one fixed rule.

Why: with N = 18, the DSR of notebook 18's winner with V (b) falls to **0.943**, below the 0.95 threshold.

### 5.4 USDT decomposition *[post-inspection: method of notebook 18]*

- **5.4.a** For each V, the report MUST split the chosen rule's **mean daily return × 365, uncompounded**, in USDT on
  1,000 (DERIVED), into:
  - **explained by the search** = SR0 × daily σ × 365 × 1,000;
  - **the rest** = the total − the explained part, **± 1 SE** (= daily Sharpe SE × daily σ × 365 × 1,000), with its
    95% range (± 1.96 SE).

  [v1.1] `report.dsr_usdt_decomposition` (v1.0: no function yet).

Why: in notebook 18 the search explains **143 USDT** of the SMA(40) with V (a) but **257 USDT** with V (b); with
V (b) the 95% range of the rest (**−29 to 577 USDT**) includes 0, so the part left after luck may be nothing.

### 5.5 Changes to the protocol

- A change made **after seeing a result** MUST raise the version (1.0 → 1.1, and so on) **and** add **1 trial** to
  the counter.
- A change made **before running** does not count as a trial.
- [v1.1] Applied: version 1.1 was written after seeing the results of experiments 22–24, so it raised the version and
  added 1 trial to the BTCUSDT spot 1d development counter (≥ 20 → ≥ 21; table in 5.2). It does not re-grade 22–24.
- [v1.3] "The counter" in the first bullet = every open counter whose experiments the change applies to.
- [v1.3] Applied: version 1.3 was written after seeing the results of Phase 6. Its rules apply to every experiment, so it
  adds 1 trial to **each** open counter: directional BTC ≥ 64 → ≥ 65, directional ETH ≥ 12 → ≥ 13, delta-neutral carry
  ≥ 1 → ≥ 2. Versions 1.1 and 1.2 added it only to the directional BTC counter; they are not recomputed. It changes no
  threshold and does not re-grade experiments 22–36.
- [v2.0] Applied: version 2.0 was written after seeing the results of Phase 7. Rule 8.4.c applies to every experiment outside
  section 13, so it adds 1 trial to **each** open counter: directional BTC ≥ 67 → ≥ 68, directional ETH ≥ 13 → ≥ 14,
  delta-neutral carry ≥ 2 → ≥ 3. The counter of PF6 opens with this version and already counts it. It does not
  re-grade experiments 22–38.
- [v2.1] Applied: version 2.1 was written after seeing the results of Phase 8. It adds 1 trial to **each** open counter: directional
  BTC ≥ 68 → ≥ 69, directional ETH ≥ 14 → ≥ 15, delta-neutral carry ≥ 3 → ≥ 4, traditional markets, long only ≥ 24 → ≥ 25. It
  does not re-grade experiments 22–39.

Why: changing the rules after seeing a result is one more try at making it pass.

---

## 6. Benchmarks

- **Seed**: the number that starts a random generator; the same seed gives the same "random" results.
- **Spell**: an unbroken run of days in the market (or out of it).
- **Percentile**: the share of random results below the strategy's result (95th = better than 95%).
  [v1.1, was draft B4] "Below" is **strictly below** (`report.percentile_below`); the Sharpe value at a percentile
  threshold is `np.quantile` with numpy's default (linear) method (`report.threshold_value`).

All four benchmarks are MUST. They use the same costs (section 2) and the same days (section 7). The minimum sample
of 4.3.b does not apply to them *[owner]*.

1. **Buy & hold**: buy at the start, sell at the end, paying both sides (2.1.d).
   Why: it is what anyone can do with no rule at all.
2. **Simple rule = SMA(20), FIXED**: long when the close is above its 20-day average, flat otherwise, never
   re-optimized (`sma_signal(close, window=20)`). Not the SMA(40): that one came out of a search.
   Why: it was not chosen by a search, so it carries no selection bonus.
3. **Random with the same exposure**: shuffle the in-market and out-of-market spells (same trades, same exposure)
   with `shuffle_spells(exposure, rng)`, **1,000 simulations, a fixed seed that is declared**.
   - If the position is not binary (not just 0 or 1): shuffle **20-day blocks of the position** ([v1.1] `report.shuffle_blocks`; v1.0: no function yet).
     [v1.1, was draft B3; **provisional**] The blocks are **non-overlapping, from the first day**; the last, shorter
     block also enters the permutation; each block is kept intact (`report.shuffle_blocks`). Never used yet:
     fractional size is not built in the backtester.
   - [v1.1, was draft B2] In the metrics table (3.2), the random benchmark's row is the **median of each column,
     separately**, over the simulations, labelled **"median of n_reps"** (`report.random_benchmark_row`). It is not
     one simulated account: the medians of different columns can come from different simulations.

   Why: random timing with the same exposure has a **median Sharpe of 0.44, not 0** (notebook 18), so "beats 0" is
   too easy. The SMA(20) sat at the **89th percentile** against its random benchmark.

   *[v1.2] For bars other than 1d, or for experiments that pool coins, section 12 governs where it differs from this paragraph.*

4. **Maximum of N random**: 1,000 repetitions; each takes the best net Sharpe among N random strategies built as in
   benchmark 3, with a declared seed *[post-inspection]*. [v1.1] `report.random_sharpes` with `n_strategies` = N, then
   `report.max_of_n` (v1.0: no function yet).
   - **Main:** N = the variants of this experiment. **Sensitivity:** N = the counter after this experiment.
   - Report the strategy's **percentile** (by net Sharpe) in that distribution, and the Sharpe value at the
     threshold.
   - Default threshold (each experiment pre-registers its own): **95th percentile**.

   Why: a search keeps the best of N tries, so the strategy must beat the best of N random tries, not one.

- **6.a** [v1.1] **Position agreement (informative).** A **"twin"** is a rule the card names as a close relative of an
  already-tried rule (e.g. F4.2 against F4.1). The % of days with the same position (`report.position_agreement`) is
  **informative only**. **≥ 99%** *[owner]* is flagged **"check"** (the same rule? a bug?); there is no low threshold.
  The flag also applies to the report's agreement with the fixed SMA(20) (`position_agreement_sma20`). Twins count as
  separate trials (5.1).
  Example: 84.58% for TSMOM(20) against SMA(20) (card 23, section 7).
  Why: the catalog's "very different results = bug" had no number, and two different rules may well disagree often.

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
- **8.1.b** [v1.1] **Pre-run commit.** The notebook is committed **without outputs** before it runs (the "pre-run
  commit"). "Without outputs" means: every code cell has `outputs: []` and `execution_count: null`. Section 7 of the
  card cites that hash **and** the hash of the commit with the outputs (the "run commit").
  `git diff <pre-run> <run> -- <notebook>` MUST change only `outputs`, `execution_count` and metadata, with every
  cell source identical; the reviewer checks it. The pre-run commit proves that the code was fixed before the
  committed run; it does not prove that no earlier run happened.
  Without a pre-run commit, any claim "written before running" rests on the author's word and MUST be written so.
  Why: in experiments 22–24 each notebook first appeared in git together with its outputs, so git could not show its
  code before the run (`experiments/review-m5-m7-f4.md`, finding 1).
- **8.1.c** [v1.1] **Card sealing.** After the pre-registration commit, only these may change in a card: the header's
  **Status** and **Related notebook(s)**, and **sections 6–9**. Any other change is logged as a deviation in section 8,
  with its reason. Why: this was the practice of Phase 4 (`experiments/review-m5-m7-f4.md`, "Sealing"); as a rule it
  stops a card from drifting toward its result.
- **8.1.d** [v1.1] **Stamps.** The first code cell prints the start time and the last cell the end time (UTC), with the
  notebook's own `now_utc()` helper (defined in the notebook, not in `src/`); the card takes its **start and end**
  times from the notebook's own output. Why: the end times of cards 23 and 24 were not in the
  saved outputs (`experiments/review-m5-m7-f4.md`, finding 9).

Why: a hypothesis written after the result always fits the result.

### 8.2 Mechanical verdict

- **8.2.a** The verdict is one of **confirmed / refuted / inconclusive** (the same words in `TEMPLATE.md`), applied
  mechanically from 8.1.
- **8.2.b** "Inconclusive" is forced when the minimum sample of 4.3.b is not met.

Why: the same numbers must give the same verdict to any reader.

### 8.3 Firmness

- **8.3.a** [v1.1] *Superseded by 8.3.c for the verdict-level reading; the margin measures of 8.3.a.2 still apply.*
  (v1.0 text:) A verdict is **"firm"** only if both hold:
  1. it does not change in **any** pre-registered sensitivity: both V (section 5.3), log returns, the bootstrap CI,
     **5 seeds** (of the random benchmarks and the bootstrap *[post-inspection]*), and costs × 2;
  2. the margin to the threshold is **≥ 1 SE**, measured *[post-inspection]*:
     - for a threshold on the Sharpe (a percentile threshold counts, through its Sharpe value from benchmark 4):
       |Sharpe − threshold| ≥ 1 annual SE;
     - for a threshold on a probability (DSR, PSR): |Φ⁻¹(value) − Φ⁻¹(threshold)| ≥ 1, where Φ⁻¹ is the inverse of
       the normal distribution (the same distance in SE units, since the PSR and DSR are Φ(distance / SE)).
- **8.3.b** [v1.1] *Superseded by 8.3.c for the verdict-level reading.* (v1.0 text:) If either fails, the verdict is
  **"at threshold"**.
- **8.3.c** [v1.1] **Firmness at the verdict level** (replaces 8.3.a–b's reading that every criterion's margin must be
  ≥ 1 SE and that only the verdict is recomputed under the sensitivities). The pre-registered sensitivities are those
  of 8.3.a.1 and the margins are measured as in 8.3.a.2. Firmness is judged on the verdict:
  - **Confirmed, firm**: every criterion passes with a margin ≥ 1 SE, **and** no criterion flips under any
    pre-registered sensitivity. Otherwise **"confirmed, at threshold"**.
  - **Refuted, firm**: at least one failing criterion fails with a margin ≥ 1 SE, **and that same criterion** keeps
    failing (with any margin) under every pre-registered sensitivity. The test is per criterion: another criterion
    flipping does not matter. Otherwise **"refuted, at threshold"**.
  - **Any "inconclusive"** (forced by the minimum sample, 8.2.b, or given by a card's decision table) has **no
    firmness label**.

  Why: refuting needs only one failing criterion. Under v1.0 a rule that fails by a wide margin was still "at
  threshold" if any margin was small.

  Informative note (no re-grading): under v1.0, cards 23 and 24 are "refuted, at threshold". Card 24's three criteria
  all failed: (i) by 0.969 SE, (ii) by 2.913, (iii) by 1.694; its v1.0 "at threshold" came from (i). Card 23's failing
  criteria (ii) and (iii) failed by 0.750 and 0.024 SE (`experiments/review-m5-m7-f4.md`, "Mechanical verdicts").
  Cards 22–24 keep their v1.0 labels; they are not re-graded under v1.1.

Why: a verdict that flips with a reasonable change of method is not reliable.

### 8.4 Sharpe against money *[owner]*

- **8.4.a** The verdict is given on the **net Sharpe**.
- **8.4.b** Compare the strategy with the benchmark named in the hypothesis (buy & hold if none
  *[post-inspection]*). If the **Sharpe difference** and the **final-balance difference** have **opposite signs**,
  the conclusion MUST be marked **"mixed"** next to the verdict (e.g. "confirmed, mixed").
- **8.4.c** [v2.0] **A label needs to beat the benchmark.** In every experiment outside section 13, the phase labels
  "indications" and "pass" also require a net Sharpe **above** that of the benchmark of 8.4.b on the same days. "Not mixed" stays as it was.
  This adds a condition to `experiments/phase-5-plan.md`, D10, for cards sealed after v2.0.
  Why: "not mixed" only asks that the two differences do not have opposite signs, so a rule worse than its benchmark in Sharpe
  **and** in money was not mixed and could be labelled "indications".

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
  a gain looks smaller if measured from the start. [v1.1, was draft B5] It is a positive magnitude, the running peak
  starts at the initial balance, and it is the same fall as the deepest % drawdown (3.2.b).

---

## 10. Holdout policy

- **Frozen rule**: a rule whose every parameter is fixed; nothing can change any more.
- **Card**: a short sheet, written before opening, with the exact rule, its metrics and what counts as a "disaster".

These are the rules of [`experiments/holdout-log.md`](../experiments/holdout-log.md) (1–7 fixed
2026-12-06, notebook 19; [v1.3] 8 added 2026-12-21). That file is the record of every opening.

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
8. [v1.3] **Closed by default.** Following the process (rule 1, "passed this protocol") is not enough. Only a frozen rule
   whose phase label is **"indications"** or **"pass"** (`phase_label()`) may open the holdout.
   - **What is frozen:** one variant, chosen mechanically as the card says before its run; if the card does not say it,
     the variant chosen in the last expanding walk-forward fold. It takes the card's label as it was given; the label is
     not recomputed at the opening.
   - **Window:** the commit that freezes the rule also fixes the first and last day of its holdout window (rule 2 still
     applies). They never change, whenever the opening is run.
   - **Exception:** a rule with another label ("nothing" or "not evaluable"), or with no label, stays closed, unless the
     owner writes an **exception for that one rule**, with its reason, in `experiments/holdout-log.md`, **in the same
     commit that freezes it** and before it is run on any data after 2025-11-30. No later exception is possible. Its
     window starts the day after that commit and lasts at least 12 months.
   - An exception changes nothing else: rules 1–7 still apply and the label stays the same. The seen block is not a way
     around this rule: 1.1.b still forbids choosing or grading a rule on it.
   - [v2.1] **Paper trading is not an opening.** A frozen rule in paper (section 14) reads new prices, but its results give it no
     label, grade or change. For the same frozen rule, without any change, the months in paper or with small money do not close its own
     holdout window: nothing can be chosen any more. The card of the opening says that those months had been watched. A new version
     cannot use them. For every other rule nothing changes: it is still chosen and graded on data up to 2025-11-30.
     The code of paper may load the earlier prices that the signal needs, only to compute the signal: no return, Sharpe ratio or balance
     of days before the first day of paper is computed. That code is the only one that does not call `assert_no_holdout`, and it refuses to grade.
     What is said here of the code of paper is also valid for the code of small money (OD6).

Why: the holdout is the only data that no choice has seen, and each opening uses it up.

---

## 11. Report checklist

Copy this list into the experiment write-up and tick every box. An unticked box means the experiment does not pass.

**Before running**

- [ ] The previous notebook's key numbers reproduce. **If they do not, stop** and fix that first.
- [ ] `assert_no_holdout` is called on every loaded DataFrame (UTC index), before any computation.
- [ ] Windows stated: start, end, number of days and warm-up (UTC).
- [ ] Hypotheses (with benchmark), parameters and seeds written **before** running (pre-registration).
- [ ] [v1.1] Card sealed after the pre-registration commit; any later change outside Status, Related notebook(s) and
      sections 6–9 logged in section 8 (8.1.c).
- [ ] [v1.1] Notebook committed **without outputs** (every code cell `outputs: []`, `execution_count: null`) before
      running (pre-run commit); the card cites the pre-run and the run commit; between them only outputs, execution
      counts and metadata change (8.1.b).
- [ ] [v1.1] Every non-candle input (funding, open interest, mark price, …) enters as extra columns of `bars`, passes
      `assert_no_holdout(obj, require_dev=True)`, and has its window and timestamp convention declared in the card (1.2.c).
- [ ] [v1.1] Expected number of round trips written in section 5, from the signal alone; below 30 → the owner's
      go-ahead before the run (4.3.b).
- [ ] [v1.1] Counter chosen by the return stream being graded (5.2.e).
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
- [ ] Verdict (confirmed / refuted / inconclusive) + firmness (firm / at threshold, judged at the verdict level,
      8.3.c [v1.1]; none for "inconclusive"), + "mixed" if the Sharpe and final-balance differences have opposite signs.

**Presentation**

- [ ] Every USDT amount on 1,000 and labelled MEASURED / ASSUMED / DERIVED.
- [ ] Path plots: equity curve and drawdown.
- [ ] [v1.1] Outputs stamped with the start and end time in UTC: the first code cell and the last cell print the
      notebook's `now_utc()` (8.1.d)
      (v1.0: "Outputs stamped with the run time in UTC").
- [ ] Findings table, each finding with its window.
- [ ] ≤ 5 Key takeaways, each with a number.
- [ ] Limitations section.
- [ ] **[v1.2]** Bars other than 1d: every metric computed on daily returns valued at 00:00 UTC (12, I3).
- [ ] **[v1.2]** Pooled coins: N5 uses effective round trips (12, PC2).
- [ ] **[v1.3]** The card states the protocol version it follows.
- [ ] **[v1.3]** Resizes are not counted as round trips and are reported apart (2, 4.3.b).
- [ ] **[v1.3]** Synthetic-only study: no real series loaded, seed declared, 0 trials, no label (5.1).
- [ ] **[v2.0]** A label "indications" or "pass" has a net Sharpe above its benchmark (8.4.c), or above its basket (13, PF9).
- [ ] **[v2.0]** Basket experiment: section 13 followed, with excess returns, 252 days and the alarm quoted from the study. PF14, PF0, PF8, PF7 and PF9 take the place of the items of this list on 1,000 USDT, the walk-forward, the minimum sample, the four benchmarks and firmness; 5.4 does not apply.
- [ ] **[v2.1]** Section 14, where it applies: both grades shown side by side, the open door never called "indications" or "pass", and the limits of OD5 and OD6 written before paper and before money.

---

## 12. Intraday bars, pooled coins and kill switch (v1.2)

Written on 2026-12-11, before any 4h, 1h or ETH prices or returns were loaded for research. Only metadata (first timestamps and gap counts) of Binance spot BTCUSDT and ETHUSDT 1h and of ETHUSDT 1d had been seen, in notebook 20 (`experiments/data-availability-audit.md`).

Sections 0–11 are unchanged for 1d single-coin experiments, except I9, KS1, TX1, TX2 and TX3, which apply to every experiment. For bars other than 1d and for pooled experiments, this section governs where it differs from an earlier one.

### 12.1 Intraday bars

**I1. Bars.** Allowed bar sizes are 1d, 4h and 1h. Intraday bars are aligned to 00:00 UTC (4h bars open at 00, 04, 08, 12, 16 and 20 UTC) and never cross midnight UTC. A bar is identified by its open time; it closes at open time + bar length.

**I2. Development window and holdout.** A bar belongs to development if and only if it closes at or before 2025-12-01 00:00 UTC (last 4h bar: open 2025-11-30 20:00; last 1h bar: open 2025-11-30 23:00). As with 1d bars, the last development bar does not open a position. `assert_no_holdout` MUST check bar timestamps for every bar size and every coin. Holdout and seen block are unchanged.

**I3. Metrics on daily returns.** For any bar size other than 1d, equity is valued every day at 00:00 UTC (the open of the day's first bar) and turned into calendar-day returns, after costs and funding, before computing any metric of section 3, the in-sample selection of section 4, the DSR and SR₀ of 5.3, the bootstrap and the benchmark comparisons. Annualization stays √365 and `n_obs` = number of calendar days. Reason: comparability with the existing counter and SR₀, and scaling the variance of short bars to a year is biased when returns are not independent across horizons (variance ratio ≠ 1).

**I4. N5 does not change.** ≥ 730 calendar days and ≥ 30 round trips, both summed over all test folds, for every bar size. Round trips are counted from trades, never from bars.

**I5. Units.** Signal parameters (lookbacks, holding periods, decision cadence, `min_periods`, label horizons) are stated in bars in the card. Laboratory quantities are in calendar days: purge, embargo (if any), bootstrap block length (20 days), walk-forward test years, benchmark windows. A quantity in bars compared with one in days is first converted: days = ceil(bars × bar hours / 24). The purge MUST be ≥ max(21, label horizon converted to days) days.

**I6. Benchmarks.** Benchmarks 1–2 run on 1d bars as in v1.1. Benchmarks 3–4 shuffle the strategy's own exposure spells on its own bar size, then turn the result into daily returns (I3). For a pooled experiment, buy & hold = the same sleeves held from start to end (equal shares, no rebalancing).

**I7. Funding.** A funding print with timestamp τ may be used only by bars that close strictly after τ (the 1d rule of the Phase 5 plan D8 applied to any bar).

**I8. Costs.** Unchanged: charged per position change (|Δexposure| × notional × per-side cost). Evaluation at costs ×2. For bars below 1d, costs ×3 is also reported as an informative sensitivity; it never changes the label.

**I9. One counter per asset, not per exchange or bar size.** [v1.3] For the trial counter, what counts is the asset and the kind of exposure (directional or delta-neutral, 5.2.e). The exchange, the quote currency, the instrument (spot or perpetual) and the bar size are not part of it (v1.2 kept the exchange and the market type). Every directional BTC experiment on development data, at 1d, 4h or 1h and on any exchange, adds to the same counter. Changing the exchange or the bar size never opens a new counter. Older names in this repository ("BTCUSDT spot 1d development", "Binance ETHUSDT spot directional", "BTCUSDT delta-neutral carry") are the directional BTC, directional ETH and delta-neutral BTC carry counters.

**I10. Causality checks.** The `assert_causal` check dates of each fold MUST include, besides first / middle / last, at least one decision point of every decision cadence the rule uses (for example a Sunday for a weekly rule) and, for intraday bars, at least one bar that does not open at 00:00 UTC.

### 12.2 Pooled coins (directional experiments only)

**PC1. Pooled experiment.** One card, one rule applied identically to every coin. Each coin is a sleeve that starts with an equal share of the capital (two coins: 500 + 500 USDT); sleeves are not rebalanced against each other. The evaluated series is the total equity of all sleeves, turned into daily returns (I3). The test period is the common calendar period of all coins; calendar days are never summed across coins. Pooling a carry (two-leg) experiment needs a later protocol version.

**PC2. Effective round trips (overlap rule).** Coins are ordered BTC first, then the others in the card's stated order. A holding interval is [entry open, exit open), half-open; intervals that only touch do not overlap; a forced exit counts as an exit. Every BTC round trip counts 1. A round trip of a later coin counts 1 only if its holding interval does not overlap any already-counted round trip in the same direction; otherwise it counts 0. N5's 30 round trips are effective round trips. Reason: correlated coins moving together at the same time do not add independent evidence.

**PC3. Counter.** A pooled experiment is judged with the highest counter among its coins (5.2.e (d)). Its trials are added once per variant to the counter of every coin in the pool. The Binance ETHUSDT spot directional counter starts at ≥ 1 (v1.2 meta-rule).

**PC4. Data.** Every coin's data is audited before use and passes `assert_no_holdout` on its own.

### 12.3 Kill switch

**KS1.** The kill switch of `docs/kill-switch.md` is part of this protocol and is mandatory for any rule that goes to paper or live operation. The trigger rule (B15 or the close-price trigger, `docs/kill-switch.md` §2.1) and the threshold are chosen by the owner before paper trading. For any bar size it is evaluated in calendar time, once a day at 00:00 UTC.

### 12.4 Text fixes

**TX1.** 5.3.h now states that `build_report(..., n_variants != 1)` raises `ValueError`.

**TX2. Known-answer tests.** A known-answer test checks the machinery, not an edge. Its firmness is "not applicable (known-answer test)", it gets no label and it adds 0 trials.

**TX3. `upper_bound_only`.** Every DSR result is written "DSR ≤ x" (5.3.g). The report sets `upper_bound_only` only when the DSR passes with a counter that is a floor (≥ N).

## 13. Baskets of several markets [v2.0]

**Basket experiment**: one account that holds several markets at once, with weights between 0 and 1 that sum to at
most 1. Long only, no leverage. For these experiments this section governs where it differs from sections 0–12.

**PF0. Validation** *[owner]*. A basket card has one fixed variant and chooses nothing on the data, so 4.1 and 4.3.a
do not apply. The whole window of the card is graded as one period, and the optimism is written "not applicable (no
selection: fixed rule, N = 1)". Published studies had already seen part of that window, so the card also fixes a
**later window** of at least 10 years that starts after the last month of data of the main studies of its rule
(named in its sealed list), and the comparison with the basket must hold there too (PF9). It is read from the same
accounts, without a new start.
Why: otherwise one famous episode that the literature already knew could earn the label. The holdout (section 10) is
still the only data that no one has seen.

**PF1. Blocks.** For a basket, development starts on the first day of data of each market; the date 2017-08-17 of 1.1
is that of the crypto data. It ends on 2025-11-30, as in 1.1, and no price after that day is downloaded. The seen
block and the holdout keep their dates and rules (1.1 and section 10). Market history is public: the results that the
authors had read are listed in the sealed list. The commit that freezes a rule fixes its holdout window (section 10,
rule 8).

**PF2. Calendar.** One row per trading day of the common exchange calendar. Sharpe ratios are annualized with **252**,
not 365. Lengths in years use calendar days. Each trading day is stored at 00:00 UTC of its own date. That timestamp
only labels the date: the open and the close of the day are used only as PF4 says. A missing trading day is reported
by the data audit (PF13), never filled in silence.

**PF3. Cash and excess returns.** Money outside the markets earns the 3-month U.S. Treasury rate on an investment
basis (constant maturity, Federal Reserve H.15; series DGS3MO in FRED). From one trading day to the next the cash
return is y / 100 × n / 365, where n is the number of calendar days between them and y is the last value dated on or
before the first of the two. Every Sharpe ratio, the DSR and every comparison between accounts use **daily returns
minus that rate**. Balances, drawdowns and the kill switch use the full account, interest included.
Why: over long periods the interest on cash and bonds would otherwise look like skill.

**PF4. Execution.** Decisions use closes up to the last trading day of the month and trade at the open of the next
trading day. From that last close to that open the account still has its old weights; from the open on, the new ones.
Returns include dividends and splits, and the open and the close of a day carry the same adjustment factor. The card
states the source. At a monthly open, in this order: the cash held since the last close earns its interest, the
account is valued at the open, the cost is taken out, and the target weights apply to what is left. Inside a month the
weights **drift** with prices; nothing is traded until the next open of a month, when the account returns to its
target weights. The basket of PF7 follows the same steps.

**PF5. Costs.** At each monthly open the account pays for the sum, over the markets, of the absolute difference
between the target weight and the drifted weight, first purchase included. Cash pays nothing, and there is no exit
cost at the end, for any account. The card states the rate; without a better source it is **0.34 % per side**: 0.29 %
of broker fee with VAT and 0.05 % of spread and slippage (both ASSUMED). It is run also at ×2. Taxes, currency
exchange and withholdings are listed on the card and are not part of the grade.

**PF6. Counter.** All long-only exposure to markets outside crypto shares **one** counter, "traditional markets, long
only", whatever the basket, the funds or the signal. It opens at **≥ 18**: 1 as a floor; 1 because published figures
of these markets had been looked at while planning Phase 8 (the sealed list declares them); 1 for this version,
written after reading them; and 15 for published rules whose results had been read (5.2.f), listed in the sealed list.
Long-short results are another return stream: they are listed and not counted, except the study that uses the same
signal as the candidate. A basket that holds a coin needs a later version.

**PF7. Benchmarks.** They replace the four of section 6.
1. **The same basket, always held**: same markets, base weights, rebalancing dates and cost rule. It is compared **at
   equal risk**, mixing the more volatile account with cash: r_mix = c + k (r − c), with c the cash return and k the
   constant ratio of the two standard deviations of daily excess returns over the window that is compared (computed
   again for the later window of PF0). Such a mix does not change the Sharpe ratio of excess returns, so this is the
   comparison of the two excess Sharpe ratios. The final balances at equal risk are reported too.
2. **Random timing**: the whole table of target weights, after the cap, is moved in time in a circle by 12, 13, ..., T
   − 13 months (T = graded months), keeping the markets together. A shift by s applies the target weights of graded
   month m in graded month (m + s) mod T, as in the study (`experiments/phase-8-m0a-decisions-addendum-1.md`, O1).
   A shifted account starts each month at the shifted target weights, drifts like the others, and pays in that month
   the same fraction of its value that the original account paid with those weights, so it pays the same list of cost
   fractions, in another order. With several variants, each shift keeps the best of them. The
   percentile is strictly below. This is weaker than the maximum of N random strategies of D10. It is what the study
   measured, and the choice is deliberate.
3. **The basket at full weight**, for information: its final balance and worst drawdown.
4. **The basket with the same volatility cap and no signal**, for information, 0 trials: its excess Sharpe ratio. It
   tells how much of a difference comes from the cap and how much from the signal. The card says it next to its label.

**PF8. Minimum sample.** It replaces 4.3.b: at least **10 years** and at least **30 different months** in which some
market enters or leaves, against the month before; entering from cash in the first graded month counts. Several
changes in one month count once. Resizes do not count. The number is estimated before the run, from the signal alone.
Why: round trips that overlap count zero under PC2, so a basket that is always invested could never be graded.

**PF9. Labels.** For baskets they replace rules 2 and 3 of `experiments/phase-5-plan.md`, D10.
- **indications**: PF8 is met; DSR ≥ 0.80, with the V (b) of 5.3.e for a single variant; percentile against random
  timing ≥ 90; excess Sharpe with costs × 2 > 0; mean daily excess return without the best block of 12 months > 0
  (blocks from the first graded month, the best one by compounded excess return, the earliest in a tie; months left
  over at the end stay out of this condition only); **and the excess Sharpe ratio is above that of the basket** (PF7,
  point 1) **in the whole window and in the later window of PF0**.
- [v2.1] **A team** (two or more strategies, each with its own rule, graded as one hypothesis; members and weights written before): the same
  conditions with **percentile ≥ 95**. The four locks of R1 (`experiments/phase-9-starting-rules.md`) apply. A single strategy keeps ≥ 90.
  Why: with ≥ 90, teams without skill passed up to 5.97 % of the time (upper end 6.31 %) in invented worlds; with ≥ 95, 4.16 %
  (4.45 %), and the good teams recognized went from 49.4 to 48.9 % (`experiments/phase-9-m1-team-bar/tables.md`). The 5 % holds for a team;
  the grade of a single strategy reached 5.21 % (5.53 %) in its worst world.
  The basket of a team is the basket of each member, always held, with the weight of that member in the team; the weights of a market that
  appears twice are added. For random timing the whole table of the team moves together. The study measured teams of 4 with equal weights
  and one market each: the card of any other team says that it was not measured. Before the first card of a team, the code gets its basket, with tests.
- Except where a condition names the later window, every condition, including the bootstrap of "pass", is measured on
  the whole window.
- **pass**: "confirmed", DSR ≥ 0.95, every condition of "indications", and an excess Sharpe ratio above that of the
  basket in at least 95 % of the bootstrap samples (circular blocks of 3 calendar months, 500 samples, the same months
  for both; a sample with standard deviation 0 counts as not above; the card declares the seed).
- The **verdict** of a basket card (8.2) is "confirmed" if every condition of "indications" is met, "inconclusive" if
  PF8 is not met after the run, and "refuted" otherwise. Here "refuted" means that those conditions were not met; it
  is not evidence that the rule has no skill. Firmness (8.3.c) is not computed.
- In rule 1 of D10, PF8 takes the place of 4.3.b. If the count made before the run falls short, the card is "not run —
  N5 by design" and its label is "not evaluable".
- "Mixed" (8.4.b) is reported and decides nothing.

Why: a study with invented markets chose the comparison with the basket, with a rule written before it
(`experiments/phase-8-m0a-results.md`). In its four worlds without skill it let through at most 4.74 % (point
estimate; the upper end of the 95 % interval is 5.17 %) and it recognized 40 % of the good rules of its reference
world, with N = 13 and costs of 0.29 %. "Nothing" therefore says little about a rule. The condition on the later
window, the higher counter and the higher cost came after that study: they make the label harder (for the comparison
with the basket, almost surely: the rule trades more than its basket). The 95 % of "pass" was not measured there
*[owner]*.

**PF10. Volatility cap and alarm.** They are set together *[owner]*: a cap of **10 %** a year, which only reduces
weights, and the kill switch at a drawdown of **30 %** (12, KS1). The card quotes how often a healthy strategy would
touch that alarm, from the same study. Changing one means revisiting the other. **In a backtest the alarm does not
stop the account** *[owner]*: the whole history is graded, and the card reports the first date of each episode in
which the alarm would have sounded; an episode ends when the account makes a new peak. There
the drawdown is measured at each daily close, and a new peak is a close strictly above every earlier one. In paper and
live operation it does stop it, and it is checked once per trading day, with the close. [v2.1] For paper and the first small money, OD6
(section 14) sets another limit.

**PF11. Range of worst drawdowns.** For information, each card reports the median and the 95th percentile of the worst
drawdown over 1,000 reorderings of its own monthly returns, in blocks of 3 calendar months with a declared seed. The
blocks start at the first graded month and do not overlap, the months left over form one shorter block, and the blocks
are permuted without replacement. It is the same variant: 0 trials.

**PF12. Paper trading.** Paper shows that the lab can **operate** a rule: orders, costs, dates and rules followed. A
few months do not show an edge. How close paper must be to the simulation is written before paper starts.

**PF13. Before sealing and before running.** Every candidate goes through the same written filter of published
evidence, fixed before reading. The card names the evidence against it and states how much money the rule can take
before it moves its own prices. A data audit in which no rule is computed comes before any run, and what to do with
each missing or doubtful price is decided there, before the rule is known.

**PF14. Money.** Accounts start with 1,000 U.S. dollars, the currency of the funds on their listing exchange. The view
in Mexican pesos is not graded.

---

## 14. The open door, paper and small money [v2.1]

A looser grade that only allows **practice**: paper trading first, and then a small amount that the owner can lose whole. It is not evidence of an edge.

**OD1. Where it applies.** To rules that decide once a month and hold each market or cash, long only and without leverage, alone (one market or several) or as a
team. Sections 1 and 13 apply, also with a single market: data, calendar, cash, execution, costs, counter and benchmarks. **Only markets outside crypto:** a rule on a coin keeps the grade of its
own sections. Another kind of rule needs its own measurement and a later version. The door was measured with N of 26 or more alone, and of 30 or more in a team; below that, those values are used.
The cap of PF10 is **not applied** unless it is part of the published rule. The card says which, before the run, and the same weights are used for both grades, in paper and with money. The limit of OD6 was
chosen without that cap: if a rule has it, the note of OD5 says how often a strategy without an edge would touch the 50 %.

**OD2. The grade.** The rule is **"fit for practice"** if all of these are met on the whole window, and **"not fit for practice"** if not:
- PF8 is met;
- DSR ≥ **0.50**, computed as in PF9;
- percentile against random timing ≥ **95**;
- excess Sharpe ratio with costs × 2 above 0, and mean without the best block of 12 months above 0;
- excess Sharpe ratio above that of its basket.

There is **no condition on the later window**: a rule that cannot have one is graded here, and it is shown when there is one. The card says before the run that both
grades will be given. Today `src/basket_grade.py` asks for that window: before the first card without one, the code gets that case, with its tests.

Why: in invented worlds it recognized 29.2 % of the good strategies alone with 19 years (today's label, 11.1 %) and 74.2 % of the good teams of 4 (49.4 %), with N = 30 alone and 34 in a team; a good member has a Sharpe ratio of about 0.40, against 0.30 for its basket. In its worst world it let through 6.0 %
without skill (4.9 % alone). With crises it recognized only 46.4 % of those teams, and a team with 2 of padding passed 30.2 % of the time. Monthly data; correlation 0.2 for the teams (`experiments/phase-9-m1-team-bar/tables.md`).

**OD3. Two grades, never mixed.** The label of PF9 is given as always and does not change. "Fit for practice" is not "indications" or "pass", does not open the holdout and does not support
any claim. It takes nothing away: a rule with "indications" or "pass" may also go to paper.

**OD4. Forward only.** No card before this version is graded with it, and no rule already run comes back through it.

**OD5. Paper.** Before it starts, a note in the repository fixes the frozen rule, the first day, the account, how close paper must be to the simulation (PF12), what is written each month and
when it ends. It lasts at least **3 months and 3 monthly decisions**.
- **It starts only with a written yes of the owner** for that rule and that note. The yes covers the readings that the note lists (which prices, how often, until when) and nothing else. Any other reading needs another yes.
- **It ends well** if every order went out on its date, no rule was broken and the difference with the simulation stayed inside what the note fixed. A gain is not a key, and a loss does not close it, except by OD6.
- **If it does not end well,** the cause is written and corrected, and a new paper of the same rule starts from zero, with a new note and a new yes. If OD6 stopped it, it does not start again without a new version.

Paper gives no label and adds no trial. Changing the rule is a new variant.

**OD6. Small money** *[owner]*. Only after a paper that ended well, with the owner's own money and with a written yes for that rule:
- a **total limit**: an amount that the owner can lose whole, fixed before starting. The amount is in the notes of the owner, because this repository is public;
- at most **25 %** of the total limit in one strategy. The 25 % counts all the money ever put into the strategy, without subtracting what was taken out. All the strategies together never have more than the total limit put in;
- a strategy **stops at a fall of 50 % from its highest value**. The fall is measured on an index that starts at 100 and moves only with the daily return of the strategy, costs included. Money added or taken out changes neither the index nor its highest value. It is checked once per trading day with the close, in place of the hour of KS1 and with the trigger at the close (`docs/kill-switch.md`, 2.1), and it sells at the next open. It does not come back without a new version. The same limit stops it in paper;
- **everything stops, and the owner reviews,** when the losses added up since the first day reach **50 % of the total limit**. Each strategy, closed or open, counts with its own loss since it started, costs included; one that is winning counts 0,
  so the gains of one do not hide the losses of another *[owner]* and do not raise the limit. Loss = money put in, minus money taken out, minus value today; never below 0. It is checked with the same close.
  Everything stops means that all the strategies sell at the next open and none buys. Nothing starts again until the owner writes, in a dated note, the result of the review and a new total limit. The losses are then counted from zero against that limit;
- the note of each strategy, committed before its first order, says that the total limit is already written in the notes of the owner, with its date. Each monthly record gives, **as a percentage of that limit**: the money in each strategy, its fall from the highest value and the losses added up;
- every strategy is **reviewed every 6 months**, even if no alarm sounded;
- **no debt**, no shorts, and nothing is added because "it goes well".

The rules of OD6 have one more review before the first order with money. These limits are only for this amount. Growing, or money of other people, needs "indications" or "pass" (in a team, that of PF9), and limits of its own.

Why 50 % and not 30 %: a healthy strategy would be stopped by bad luck too often. In invented accounts with a true Sharpe ratio of 0.5 and a volatility of 20 % a year, 30 % stopped 36 % of them within 3 years, and 50 %, 2 %; with a volatility of 60 %, 50 % still stopped 84 %
(count of the author, outside the repository, 20,000 accounts with daily normal noise). The price is that one failure can cost half of what it was given, and more after a sudden fall. A strategy without an edge can also stay for years without sounding it: that is what
the review is for.
