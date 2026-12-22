Follows docs/evaluation-protocol.md v1.3 — complete its checklist.
# Experiment 38: H1 · Range on BTC, long/flat spot, 4h bars

<!--
Phase 7 card (M3), the only hypothesis of the sealed list. Order: decisions, code and tests -> sections 0-5 of this card
and the preflight notebook without outputs -> reviewer R3 -> corrections -> seal -> preflight run -> run notebook ->
reviewer R4 -> single run. After the seal only the Status, Related notebook(s) and the preflight lines of section 5
change in sections 0-5 (decisions file, section 4), each logged in section 8. Sections 6-9 are written after the seal.
-->

## 0. Header

- **Experiment ID:** 38
- **Protocol version:** v1.3
- **Title:** H1 · Range on BTC, long/flat spot, 4h bars
- **Date created:** 2026-12-22
- **Status:** sealed 2026-12-22 (seal 1)
- **Related notebook(s):** `notebooks/38_range_preflight.ipynb` (preflight, counts only; run once on 2026-12-22, run
  commit `41ff17bf84e46933fa22d063559281d7e6afb3bf`); `notebooks/38_range_4h.ipynb` (run, only if the gates pass)
- **Branch / PR:** `feat/phase-7-m3-range`
- **Governed by** (sha256 of the Git blob, `git show HEAD:<file> | sha256sum`). If this card differs from them, they win:

| File | sha256 |
|---|---|
| `docs/evaluation-protocol.md` | `76852be9bb3025e8f3ae42de3e8837582abfa6d8433f9c9a0dc2ebd0b50a84c9` |
| `experiments/phase-7-plan.md` | `b5c6c552f65bf84e67d00954d43c86e30ca56b72510240f4b242c39ee1d6b440` |
| `experiments/phase-7-amendment-1.md` | `cc55ea147c5af4ecec31d4043801f27ab5ca8f4c0bc570dad2e6ec01e1684ec0` |
| `experiments/phase-7-sealed-list.md` | `7ed76f03e53ca88e1b719eec4a9a09acd65eca3be17af922c126dadc1b42dee4` |
| `experiments/phase-5-plan.md` | `1998308758d0df911cb4df93bdfad6b4748d1ad7f8268bfc955e91c7b2fb8084` |
| `experiments/phase-7-m3-decisions.md` | `99a3be78d79438cadcd49b3e4d3fd41d902f11300270ef18cd2a7caa01135145` |

## 1. Hypothesis and economic rationale

> *Blocks HARKing (Hypothesizing After the Results are Known): the claim is fixed before the data speaks.*

- **Claim:** when BTC moves between a support and a resistance defined only with past bars, buying near the bottom
  of a range whose lower zone was already tested and exiting near the resistance, or on a break of the support, earns more after costs than
  chance would explain. Testable form: section 5.
- **Why the edge would exist:** buyers and sellers place orders around prices everyone watches; whoever sells in a hurry
  near the support pays for liquidity. This is an assumption, not a finding.
- **Origin of the idea:** the owner's block 3 of Phase 7, inspired by the videos of Nick Shawn (support and resistance
  zones), known here only through a summary written by an AI: published, not verified here. What is tested is **not** his
  method: no zones drawn by eye, no hedge, no short leg, no averaging down (plan, section 5).

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3, 4 and 5 written before any code or results?** Before any level, signal, count or result of H1 on
  market data: yes, 2026-12-22. The signal code and its tests (invented bars only) were written the same day, before
  this card, so that the card names the real function; as cards 31–33.
- **Seen before writing it:**
  - The results of experiments 22–36 and the relatives named in section 2 of the plan.
  - The myth kitchen (M2, invented data), where some rules that buy falls won in the market with rebound that we built.
    It was not used to choose anything here.
  - Synthetic counts of 14 entry filters (decisions file, section 2): round trips and time in the market only. The
    filter was chosen after them, so not blind to them. 0 trials.
  - **Reading of the sealed list:** its "before any count" is read as a count on **market data**. The synthetic counts
    were made before R3.
- **How H1 differs from its relatives:**
  - **Card 24** (z-score −2 / 0): same economic reason. It buys at a distance from a 20-day mean measured in standard
    deviations and exits at the mean. H1 buys near the bottom of a recent range that was already tested, and exits near
    the past high or at the first open after a close below the support. H1 may still be one more version of that family.
  - **Cards 27, 33 and 36** (Donchian): same kind of levels, opposite entry. They buy when the price breaks above the
    channel; H1 buys near the bottom. The exit on a break of the support resembles their exit channel.
  - **Features `x3 drawdown200` and `x4 dist_high20`** (cards 26, 32, 35): distances to past highs inside a regression, not
    a rule with a support.
  - **Variance ratio 0.881** (notebook 16): a hint of reversal inside the day; H1 works over days to weeks.

## 3. Data

> *Blocks data snooping: the out-of-sample window is fixed now, so it cannot be moved to where results look good.*

- **Source / exchange / symbols / quote currency:** Binance spot BTC/USDT; 4h bars built from 1h klines with
  `long_flat.resample_bars(h1, "4h")` and then `intraday.drop_incomplete_bars(bars, "4h")`. USDT not treated as USD.
- **Files** (sha256 of the bytes on disk; another file → the card is not run, gate (a)):

| Use | File | sha256 |
|---|---|---|
| 1h klines → 4h bars | `data/27_phase6_m1_audit_4h/binance_BTCUSDT_1h_dev_20170817_20251130_last.parquet` | `f84a0ccc3d85094f2321b50ecaad338dfcb9e054c6a65316c17ea7104643989e` |
| Native 1d candles, benchmarks 1–2, run only | `data/16_btc_statistical_tour/binance_BTCUSDT_1d_2017-08-17_2025-11-30_last.parquet` | `73e802e2cf52a535d96fd56f63845a5b4abb956d358b675ba79e49b1e2009520` |

- **Frequency and window (UTC):** 4h bars, section 3b.
- **Known data issues:** 54 missing 4h bars of 18,167 (0.30 %), longest run 36 h (MEASURED, Phase 6 M1). Not filled: no
  decision at a missing bar, the position is held to the next open, and the levels count the bars that exist.
- **In-sample:** walk-forward; the only choice in sample is which of the 2 variants trades each fold.
- **Out-of-sample:** 2020-01-01 → 2025-11-30, inside the development block.
- **Holdout (protocol section 10):** not touched. Closed by default (rule 8).
- **Validation inside in-sample:** expanding walk-forward from `train_start`, annual folds (main); rolling 2 years
  (sensitivity). Nothing is fitted, so no label horizon and no embargo; the purge of 21 days in section 5c is the
  minimum of protocol 12, I5, and fixed rules do not use it.

### 3b. Exact dates *(added in Phase 4)*

> *Blocks window shopping: the exact days are fixed before the run, so the start cannot be moved to where the result looks good.*

- **Start (UTC):** 2020-01-01 00:00 · **End (UTC):** 2025-11-30 00:00 (that bar gives only the last price) ·
  **Number of days:** 2,160
- **`train_start`:** 2018-01-01
- **First bar passed to the rule:** 2017-08-17 04:00 UTC, the first complete 4h bar; the state is carried from it.
- **Warm-up:** L bars (90 = 15 days; 180 = 30 days).
- **Non-candle inputs:** none.
- **The account starts in cash, with no position, at the start.** If the rule is long at the close before the start, it
  buys at the open of the start day and pays that entry.
- **Not the holdout:** "Development window only; the holdout (from 2026-12-01) and the seen block (2025-12-01 →
  2026-11-30) are not touched."

## 4. Method

> *Blocks tuning after the fact: every parameter is written down before the first run.*

- **Rule:** buy near the support if the lower zone was already tested; exit near the resistance or on a break of the support. Long or flat, 0 or 1.
- **Exact variant:** `h1_range.h1_signal(bars, n_bars=L)`. For the decision bar t:
  - S = min(low_{t−L … t−1}), R = max(high_{t−L … t−1}), z(x) = (x − S) / (R − S). Bar t is excluded.
  - **Exit** if long: close_t < S, or z(close_t) ≥ 0.80.
  - **Entry** if flat: 0 ≤ z(close_t) ≤ 0.20, **and** the lower zone was tested: some bar i of the window has
    z(low_i) ≤ 0.20 and a later bar j of the window has z(close_j) ≥ 0.50; **and** the rule is not waiting.
  - **Waiting:** starts at any close_t < S, long or flat; ends at a bar with z(close_t) > 0.20.
  - Otherwise the previous state.
- **Variants (declared order):** V1 `range_90` (L = 90 bars, 15 days), V2 `range_180` (L = 180 bars, 30 days). Any other
  definition is another trial, and this season has no more.
- **Rules with memory / state:** flat and not waiting at bar index L (0-based), where the rule already applies; NaN
  before. An undefined price raises an error. R = S: no entry, the waiting does not end; close < S still exits and waits. No tolerance in comparisons.
- **Decision points:** every bar (`intraday.EVERY_BAR`).
- **Timing:** signal at the close of bar t; executed at the open of the next existing bar (protocol 2.1.e).
- **Execution convention:** the engine of card 33 on 4h bars: trade and value open to open, costs only when the exposure
  changes, `close_at_end` sells at the end, capital 1,000 USDT, f = 1. Equity is read once per calendar day at 00:00 UTC
  and every metric uses daily rows (12, I3). Code: `src/backtest.py` (`run_positions`), `src/long_flat.py`
  (`build_segments`, `positions`).
- **Costs** (spot): taker fee 0.10 % per side, Binance VIP 0 (ASSUMED, `costs.FEE_SOURCE`); spread + impact
  `costs.spread_impact_bps` (source in `costs.cost_components()`); additional slippage 0 (ASSUMED: the intraday spread
  may be larger); funding does not apply. **×2** = every part doubled. **×3** informative only (12, I8).
- **Sizing:** all in (f = 1). No leverage.
- **Risk controls:** kill switch at 30 % below the running peak, sensitivity only.
- **Benchmarks:** buy and hold and fixed SMA(20) on native 1d bars; random with the same exposure and maximum of N random
  on 4h bars. **"Mixed" is measured against buy and hold.**
- **Bias checks planned:** `assert_causal` in the preflight and inside `build_search_report`; levels exclude bar t;
  Deflated Sharpe with N = the directional BTC counter after this card.

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample.*

**Said before the run:**

- **"nothing" says little.** In the invented market of the power map, a rule with a true net Sharpe of 1.5 was labelled
  "nothing" 62.5 % of the time (amendment 1), and that rule was in the market 50 % of the time.
- **This rule is expected to be in the market much less**, about 15 % of the time in a random walk (measured on synthetic
  data). At 15 %, avoiding "mixed" against buy and hold needs a Sharpe of about 1.93 (DERIVED; costs ignored, constant
  volatility, exposure independent of returns; decisions file, RB9). The power of the bar at 15 % was never measured. So the card
  can end in "nothing" even with an edge, and "indications" is unlikely. The rule was not loosened for this reason.

### Gates before any run (plan TC7; decisions file RB11–RB13)

- **(a) File:** the sha256 of section 3.
- **(b) Count:** ≥ 730 out-of-sample days and ≥ 30 round trips. A position open at the end counts.
- **(c) Cost:** round trips / (days / 365) × 0.40 % ≤ 25 %, exact arithmetic; exactly 25 % passes.
- **One variant that fails (b) or (c) → the card is not run**, 0 trials, no redesign, label "not evaluable".
- An undefined position inside the window is a set-up error: it stops before any count is shown.

**Expected round trips (protocol 4.3.b), counted once from the signal alone; filled after the seal:**

| Variant | Out-of-sample days | Bars in window | Undefined bars | Round trips | Position changes | Annual cost (%) | (b) | (c) |
|---|---|---|---|---|---|---|---|---|
| V1 `range_90` | 2160 | 12940 | 0 | 74 | 148 | 5.0019 | True | True |
| V2 `range_180` | 2160 | 12940 | 0 | 42 | 84 | 2.8389 | True | True |

"Bars in window" are all the 4h bars of the window, not the time in the market.

- **Run status:** `run_status: 'run' | (b) fails: none | (c) fails: none`
- **Preflight stamps:** start: 2026-12-22 20:28:28 UTC · end: 2026-12-22 20:28:30 UTC
- **Pre-run commit and run commit of the preflight:** pre-run (seal 1) `6ca9107457b425477af39c6c15c2da2dc4ec60d2`; run `41ff17bf84e46933fa22d063559281d7e6afb3bf`

### Decision table (only if the card runs)

`verdict.verdict` from `verdict.criteria_from_report(rep, sharpe_threshold=0.676, dsr_threshold=0.95,
percentile_threshold=95, percentile_source="max of N, main")`, in this order:

| Outcome | Criterion |
|---|---|
| **Inconclusive** | < 730 days or < 30 round trips of the stitched strategy. It is not "refuted" |
| **Confirmed** | all three, costs × 1, stitched out-of-sample strategy, daily rows: **(i)** net annual Sharpe > **0.676** (1.645 × 0.411, SE = 1/√(2,160/365), as card 33); **(ii)** minimum DSR over V (a) and V (b) ≥ **0.95** with N = **67**; **(iii)** percentile ≥ **95** against the maximum of N random with N = 2, seed 38 |
| **Refuted** | any other case with the minimum sample met |

- **Preflight against run:** the walk-forward picks one variant per fold, so the run can have a different number of round
  trips. Fewer than 30 → "inconclusive (N5)", "not evaluable", and the 2 trials still count.
- **Firmness** (protocol 8.3.c): from `verdict()`, with all the sensitivities `criteria_from_report` builds.
- **Mixed** (8.4.b): against buy and hold; shown next to any outcome.
- **Phase label** (TC9): `verdict.phase_label(run_status=verdict.RUN, verdict=v, **verdict.phase_label_inputs(rep, bars,
  n_final=67))`, rules of `phase-5-plan.md` D10 unchanged.
- **Informative only:** SR₀ reference ≈ 0.981 (N = 67, SE 0.411, DERIVED); effective N; rolling walk-forward; optimism;
  kill switch; Sharpe without the best year; return per year; largest fall inside a day; costs × 3; each variant without
  selection; time in the market.
- **Every outcome is labelled "not evidence of edge"; no outcome authorizes real money.**

### 5a. Pre-fixed outcomes and tolerance *(added in Phase 4)*

> *Blocks deciding after the fact: the list of possible outcomes is closed before the run.*

- **Closed list:** not run — data gate; not run — N5 by design; not run — cost gate; inconclusive (N5); confirmed;
  refuted; each run outcome with its "mixed" flag and phase label (pass / indications / nothing / not evaluable); not
  evaluable — no eligible variant; not evaluable — label undefined; not evaluable — technical.
- **What follows:** "indications" or "pass" → paper trading is discussed, never real money directly; the variant of the
  last fold may be frozen under rule 8. Any other outcome → the idea stops here in this season; no other L, filter or
  window. In every case the season's list is finished (TC15).
- **Tolerance:** not applicable.

## 5b. Trials

> *Blocks selection bias: the best of N tries looks good even with no edge. Count the tries BEFORE running, and keep
> counting across experiments that reuse the same data (the Deflated Sharpe Ratio needs this N).*

- **Written on:** 2026-12-22 *(before the preflight and before any run)*
- **Unit:** trial = one variant evaluated once; trades = round trips and, apart, position changes.
- **N (this experiment):** **2** if it runs (`range_90`, `range_180`); **0** if not. No refitted benchmark.
- **Selection criterion:** in each fold, the highest in-sample net annual Sharpe (costs × 1, daily rows); exact tie → the
  first in the declared order.
- **Cumulative counter before:** ≥ 65. **After:** **≥ 67**, the N of the DSR (a floor, so "DSR ≤ x").
- **Counter** (5.2.e (a)): directional BTC.
- **Cumulative trials on the SAME dataset:** `experiments/trial-counter.md`.

## 5c. Seeds and report settings *(added in Phase 4)*

> *Blocks seed shopping and setting tuning: seeds and report parameters are fixed before the run.*

- **Seeds:** main = 38; sensitivity = 138, 238, 338, 438.
- **Report settings:**

```python
from src import intraday, report
from src.h1_range import h1_signal
from src.search import Variant

variants = [Variant(name, rule=lambda b, n=n: h1_signal(b, n_bars=n), decision_points=intraday.EVERY_BAR)
            for name, n in (("range_90", 90), ("range_180", 180))]
rep = report.build_search_report(
    bars, variants,
    test_periods=[("2020-01-01", "2021-01-01"), ("2021-01-01", "2022-01-01"), ("2022-01-01", "2023-01-01"),
                  ("2023-01-01", "2024-01-01"), ("2024-01-01", "2025-01-01"), ("2025-01-01", "2025-12-01")],
    train_start="2018-01-01", seeds=[38, 138, 238, 338, 438], n_trials_after=67, counter_is_floor=True,
    purge_days=21, rolling_years=2, sharpe_threshold=0.676, dsr_threshold=0.95, percentile_threshold=95,
    n_reps=1000, bar_size="4h", daily_bars=daily_bars)
```

- **Code pin:** the full pre-run commit, recorded in section 7; its `src/`, `tests/` and `requirements.txt` equal the seal.
- **Definitions:** B1–B9 of the template apply, on daily rows (12, I3).

## 6. Variants log

> *Blocks hidden multiple testing. With n independent variants and no edge, P(at least one looks significant at 5%) = 1 − 0.95^n
> (n = 10 → 40%, n = 20 → 64%). Correlated variants inflate this less, but every variant still counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Pre-registered version (sections 0–5): `range_90`, `range_180` | 2026-12-22 | sealed list, amendment 1 | — |

- **Total variants tried (n):**

## 7. Results

> *Blocks cherry-picking: every question gets a figure, a sample size, and an honest source label.*

### Findings

| Question | Figure | n (observations or episodes) | Measured vs. assumed |
|---|---|---|---|
| | | | |

### In-sample

| Metric | Strategy | Buy & hold | Simple model | Random |
|---|---|---|---|---|
| Net return | | | | |
| Sharpe | | | | |
| Max drawdown | | | | |

### Out-of-sample

- **Run on:** YYYY-MM-DD *(once)*; pre-run commit *(notebook without outputs, protocol 8.1.b)*: *hash*; run commit
  *(notebook with outputs)*: *hash*; branch: *name*; start and end (UTC): *as printed by the notebook's own output
  (8.1.d)*

| Metric | Strategy | Buy & hold | Simple model | Random |
|---|---|---|---|---|
| Net return | | | | |
| Sharpe | | | | |
| Max drawdown | | | | |

### Bias checks done

- [ ] No look-ahead *(result, e.g. "truncation test: 0 differences")*
- [ ] No survivorship bias
- [ ] Costs realistic (all four in section 4)
- [ ] Variants counted; Deflated Sharpe (always; N = cumulative counter after)

## 8. Deviations (post-inspection)

### 8.0 Corrections before the seal (reviewer R3, 2026-12-22; 0 trials)

Sections 0–5 changed after R3 (`experiments/review-card-38-f7.md`) and before the seal and any count on market data.
No rule, window, variant, threshold, gate or seed changed.

| Where | What changed | Finding |
|---|---|---|
| §0 | sha256 of the decisions file (version 1.1) | process |
| §1, §2, §4 | "tested support" → the lower zone was tested; the reading of "before any count"; the difference with card 24 | 1, 5, 7 |
| §3 | why the purge is 21 days | 16 |
| §4 | an undefined price raises an error | 11 |
| §5 | labels and assumptions of the 15 % and the 1.93; the power at 15 % was never measured; "Bars in window" | 13, 14, answer 11 |

### 8.1 After the seal

> *Blocks silent revisions: anything decided after seeing results is labeled, explained, and stays secondary.
> The pre-specified version remains the primary result.*

| Change (post-inspection) | Reason | Effect on result |
|---|---|---|
| §0 Related notebook(s): date and run commit of the preflight (`41ff17b`) | fill commit, RB13 paragraph | none: line foreseen before the seal |
| §5 count table, row V1 `range_90`: copied from the preflight output | fill commit, RB13 paragraph | none: line foreseen before the seal |
| §5 count table, row V2 `range_180`: copied from the preflight output | fill commit, RB13 paragraph | none: line foreseen before the seal |
| §5 Run status: copied from the preflight output | fill commit, RB13 paragraph | none: line foreseen before the seal |
| §5 Preflight stamps: copied from the preflight output | fill commit, RB13 paragraph | none: line foreseen before the seal |
| §5 Pre-run commit (`6ca9107`, seal 1) and run commit (`41ff17b`) of the preflight | fill commit, RB13 paragraph | none: line foreseen before the seal |

## 9. Conclusion

> *Blocks recency and narrative bias: the verdict is judged against section 5 only, not against how the results feel.*

- **Verdict:** confirmed | refuted | inconclusive · **Firmness:** firm | at threshold (not for inconclusive; protocol
  8.3.c) · **Mixed:** yes | no (8.4.b) — *cite the section 5 criterion it meets.*
- **Multiple testing:** *n variants from section 6, and how it was accounted for (e.g. Deflated Sharpe = ...).*
- **Key takeaways** *(max 5, each backed by a number):*
  1.
- **What would change my mind:**
- **Next step:**
