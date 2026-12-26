# The backtester

**Phase 4, M8 — 2026-12-10.** Design, verification and limits of the lab's own backtesting engine
(`src/backtest.py` + `src/report.py`). It was written under [`docs/evaluation-protocol.md`](evaluation-protocol.md) v1.1.
**Phase 5, code A — 2026-12-10:** search over several variants (`src/search.py`, `report.build_search_report`;
sections 3.2, 3.4, 3.5 and 9).
**Phase 5, code B — 2026-12-10:** verdict, phase label, non-candle features and kill switch (`src/verdict.py`,
`src/features.py`, `src/kill_switch.py`; section 3.6).
**Phase 5 close — 2026-12-11:** F8.1 and the Phase 5 signals (`src/f81_ridge.py`, `src/phase5_signals.py`; section
3.7), shape-change leak tests (section 3.4), test table (section 6), Phase 5 verification (section 7), status of
section 9, and how to run notebooks reproducibly (section 11).
**Phase 6, M2 — 2026-12-15:** 4h and 1h bars besides 1d (`src/intraday.py` and a `bar_size` argument in
`src/backtest.py`, `src/report.py`, `src/search.py`, `src/kill_switch.py`, `src/verdict.py`, `src/features.py`;
section 12), protocol stamp v1.2, and `scripts/run_notebook.py` on the kernel `cql-venv` with a built-in smoke test
(sections 10 and 11). Decisions C1–C20: [`experiments/intraday-code-decisions-f6.md`](../experiments/intraday-code-decisions-f6.md).
**Phase 6, M3 — 2026-12-15:** F8.1 on 4h bars (`bar_size` in `src/f81_ridge.py`) and the preflight counts of cards
31–33 (`src/phase6_preflight.py`); sections 3.7, 6 and 12. Decisions S1–S17:
[`experiments/cards-decisions-f6.md`](../experiments/cards-decisions-f6.md).
**Phase 6, M5 — 2026-12-16:** two coins in one account (`src/pooled.py`; section 13). Decisions U1–U21:
[`experiments/pooling-decisions-f6.md`](../experiments/pooling-decisions-f6.md).
**Phase 7, M6 — 2026-12-23:** brought up to date with the code: signatures (section 3, checked by
[`tests/test_docs.py`](../tests/test_docs.py)), code cited by function name, the Phase 6–7 helpers outside the engine
(section 3.8), how to count the tests (section 6) and how a sealed notebook reproduces (section 11).
**Phase 8, M2 — 2026-12-25:** the label must beat its benchmark (protocol 8.4.c; section 3.6), protocol stamp v2.0, and a
second engine, for baskets of several markets (`src/basket.py`, `src/basket_grade.py`, `src/basket_data.py`; section 14).
Decisions BK1–BK20: [`experiments/phase-8-m2-decisions.md`](../experiments/phase-8-m2-decisions.md).

**Current protocol version:** v2.0 (`report.PROTOCOL_VERSION`; `tests/test_docs.py` fails if the two differ). Older
versions named below are history: the version in force when that part was written.

Labels, as in protocol 9.b: **MEASURED** (out of a backtest or real data), **ASSUMED** (an input we chose),
**DERIVED** (calculated from other numbers). Code is cited by file and function or constant name (for example
`backtest._check_bars`), not by line number, so a citation stays true when lines move. Notebooks are cited by cell
index (0-based).

Contents:
[Glossary](#glossary) ·
[1. Purpose and scope](#1-purpose-and-scope) ·
[2. The pipeline of one day](#2-the-pipeline-of-one-day) ·
[3. Modules and public API](#3-modules-and-public-api) ·
[4. Execution conventions](#4-execution-conventions) ·
[5. Guards](#5-guards) ·
[6. Tests](#6-tests) ·
[7. Verification in Phase 4](#7-verification-in-phase-4) ·
[8. Limits](#8-limits) ·
[9. What is missing for Phase 5](#9-what-is-missing-for-phase-5) ·
[10. How to run an experiment with it](#10-how-to-run-an-experiment-with-it) ·
[11. Running notebooks reproducibly](#11-running-notebooks-reproducibly) ·
[12. Intraday bars (Phase 6, M2)](#12-intraday-bars-phase-6-m2) ·
[13. Two coins in one account (Phase 6, M5)](#13-two-coins-in-one-account-phase-6-m5)

---

## Glossary

- **Phase 4 milestones** (source: the Phase 4 syllabus kept outside the repo, in the owner's project notes,
  2026-12-09):
  - M0 · map of the engine (one day from signal to balance; where a backtester lies)
  - M1 · core (`src/backtest.py`)
  - M2 · tests and verification (`tests/test_backtest*.py`)
  - M3 · protocol report (`src/report.py`)
  - M4 · pre-registration card and trial counter (`TEMPLATE.md`, `trial-counter.md`, cards 22–24)
  - M5 · calibration (notebook 22)
  - M6 · F4.2 TSMOM(20) (notebook 23)
  - M7 · F4.4 z-score −2/0 (notebook 24)
  - M8 · verdict on the engine, protocol v1.1, this document
- **Round trip**: one entry plus its exit; the forced exit at the end of the window counts.
- **Warm-up**: the bars before the first bar on which the rule can hold a position (protocol 1.3).
- **Look-ahead**: using information that was not yet known when the decision was made (protocol 2.1.e).
- **Holdout**: the data from 2026-12-01 that no notebook loads until a frozen rule is ready (protocol 1.1, 10).
- **SE (standard error)**: how much an estimate (here the Sharpe ratio) would move with another sample of the same length.
- **N5**: the minimum out-of-sample sample: ≥ 730 calendar days and ≥ 30 round trips (protocol 4.3.b).
- **DSR (Deflated Sharpe Ratio)**: the probability that the true Sharpe beats the best one N tries with no edge would
  reach by luck (protocol 5.3).
- **SR₀ (SR0)**: that "best by luck" Sharpe, from `metrics.expected_max_sharpe(N, V)`.
- **V (a) / V (b)**: the two variances the DSR can use: (a) of the Sharpe ratios of the variants tried; (b) the
  squared SE of the chosen Sharpe (protocol 5.3.e).
- **Effective N**: the number of independent trials, given how correlated the variants are (protocol 5.3.f).

---

## 1. Purpose and scope

- **Backtest**: a simulation of what an account would have done if it had followed a rule on past data.
- **Rule**: a function that reads past candles and says which position to hold. **Position**: how much of the
  account is in the coin; here 0 (flat, all in USDT) or 1 (long, all in BTC).
- **Long/flat**: the account is either fully in the coin or fully out of it; it never sells short.

The backtester is **a scale that weighs rules**. You put a rule on it and it gives back, always in the same format,
the account in USDT day by day, every trade with its costs, and (through the report) every number the protocol
asks for. It is **not** a forecaster: it does not predict prices. It is **not** a judge: it gives margins and
flags, never the verdict; each experiment's card fixes its own verdict rule before the run (protocol 8.1, 8.2).

**Phase 4 scope** (what it could weigh at the end of Phase 4):

- Binance **BTC/USDT spot**, **1d** candles (one candle per UTC day);
- **long/flat**, position **0 or 1** (no fractions, no shorts, no leverage);
- **one fixed variant** per experiment (no search over parameters). Phase 5, code A adds a search over several
  variants with a walk-forward selection (section 3.4);
- the **development block** only (2017-08-17 → 2025-11-30, protocol 1.1); the seen block and the holdout are
  refused.

**Added later:** 4h and 1h bars (Phase 6, section 12) and BTC and ETH in one account (Phase 6, section 13). Still
long/flat with a position of 0 or 1 on one spot leg, and still the development block only.

Baskets of markets outside crypto (protocol, section 13) have their own engine, described in section 14. Sections 2 to 13
are about the crypto engine, `src/backtest.py` and `src/report.py`.

---

## 2. The pipeline of one day

- **Close of day t**: the last price of the UTC day t. **Open of day t+1**: the first price of the next day.
- **Shift**: the decision made at the close of t is carried out at the open of t+1.

```
 candles up to the close of day t      (nothing after the close of t is passed to the rule)
            │
            ▼
   rule(bars)  ──►  target position at the close of t   (0 or 1)
            │
            ▼
   shift: executed position over day t+1   (bought or sold at the open of t+1)
            │
            ▼
   cost only if the position changes   (costs.per_side_parts: fee + spread + impact, taker)
            │
            ▼
   equity in USDT, valued at the next open (open of t+2), after costs
```

Where look-ahead could enter, and what stops it:

- **Look-ahead**: using information that was not yet known when the decision was made (protocol 2.1.e).
- **The rule reads a future candle** (e.g. a centred average, or σ computed on the whole sample). Guard:
  `backtest.assert_causal`, run by every notebook on chosen dates (section 5).
- **A decision is executed on the same candle whose close it read.** Guard: the timing is a constant,
  `EXECUTION_TIMING = "next_open"` (`src/backtest.py`), not a parameter.
- **Data after the development block reach the rule.** Guard: `assert_no_holdout(bars, require_dev=True)` inside the
  engine before the rule is called (`backtest._check_bars`); `end` after `DEV_END` raises (`backtest._check_end`);
  the rule receives `bars.loc[:end]` only (`backtest.run`).

---

## 3. Modules and public API

Signatures are copied from the code. Each `python` block that starts with `# src/<module>.py` is checked against the
code by `tests/test_docs.py` (names, order and default values); the blocks are valid Python stubs (`...` is the body).

### 3.1 `src/backtest.py` (the engine)

```python
# src/backtest.py
def run(bars, rule, start, end=DEV_END, *, initial=1_000.0, cost_scale=1.0, bar_size="1d") -> BacktestResult: ...
def run_positions(bars, target, start, end=DEV_END, *, initial=1_000.0, cost_scale=1.0,
                  bar_size="1d") -> BacktestResult: ...
def daily_returns(result) -> pd.Series: ...
def assert_causal(rule, bars, check_dates, *, bar_size="1d", decision_points=None) -> None: ...

@dataclass(frozen=True)
class BacktestResult:
    daily: pd.DataFrame
    trades: pd.DataFrame
    meta: dict
    bars: pd.DataFrame | None = None

EXECUTION_TIMING = "next_open"
```

- `run`: calls `rule(bars.loc[:end])` and runs the signal it returns. `run_positions`: runs a target position you
  already have, as a dict of legs `{"spot": series}` with values 0 or 1.
- `BacktestResult.daily`: one row per active day (index = the 00:00 UTC open of the day); columns
  `target_position`, `executed_position`, `price`, `exit_price`, `cost_usdt`, `equity_usdt`.
- `BacktestResult.trades`: one row per side traded; columns `time`, `side`, `price`, `qty`, `notional_usdt`,
  `cost_usdt` and one `<part>_usdt` column per cost part.
- `BacktestResult.meta`: `start`, `end`, `initial`, `cost_scale`, `cost_model`, `timing`, `venue`, `order_type`,
  `n_days`, `gap_rows`, `gap_days`.
- `BacktestResult.bars`: one row per bar; on 1d it is the same table as `daily`. On 4h / 1h (`bar_size`, section 12)
  `daily` has one row per calendar day and `meta` adds `bar_size`, `n_bars`, `missing_bars`, `empty_days`,
  `late_marks`, `end_mark_early` and `last_mark_time`.
- `daily_returns`: the simple daily return of the equity (the first day against the initial equity).
- `assert_causal`: see section 5. On 4h / 1h it needs the rule's `decision_points` (section 12).

### 3.2 `src/report.py` (the protocol report)

```python
# src/report.py
def build_report(bars, rule, start, end=backtest.DEV_END, *, seeds, n_trials_after, counter_is_floor,
                 n_variants=1, sharpe_threshold=None, dsr_threshold=0.95, percentile_threshold=95,
                 n_reps=1_000, initial=INITIAL_USDT, name="strategy", now=None, bar_size="1d",
                 daily_bars=None, decision_points=None) -> ProtocolReport: ...

@dataclass
class ProtocolReport:
    name: str
    run_time_utc: pd.Timestamp
    window: dict
    labels: dict
    base: dict                      # cost_scale 1
    x2: dict                        # cost_scale 2 (protocol 2.3.a)
    n5: dict
    position_agreement_sma20: float
    not_applicable: dict
    settings: dict
    notes: list = field(default_factory=list)
    search: dict | None = None      # build_search_report only; None for one variant
    x3: dict | None = None          # costs × 3, intraday only (protocol I8); None on 1d
    pooled: dict | None = None      # pooled.build_pooled_report only (two coins); None for one coin

    def to_markdown(self) -> str: ...

def plot_equity_drawdown(report: ProtocolReport): ...

PROTOCOL_VERSION = "2.0"
```

Phase 5, code A (a search over several variants, protocol 5.3.h):

```python
# src/report.py
def build_search_report(bars, variants, test_periods, *, train_start, seeds, n_trials_after, counter_is_floor,
                        purge_days=21, label_horizon_days=None, rolling_years=2, sharpe_threshold=None,
                        dsr_threshold=0.95, percentile_threshold=95, n_reps=1_000, initial=INITIAL_USDT,
                        name="search", now=None, bar_size="1d", daily_bars=None,
                        label_horizon_bars=None) -> ProtocolReport: ...
def dsr_two_variances(sr_daily, n_obs, skew, raw_kurtosis, variant_sharpes_daily, n_trials,
                      counter_is_floor) -> dict: ...
def search_dsr_block(result: BacktestResult, variant_returns: pd.DataFrame, *, n_trials_after,
                     counter_is_floor, log=False) -> dict: ...

# src/search.py
@dataclass(frozen=True)
class Variant:
    name: str
    rule: Callable | None = None
    make_rule: Callable | None = None
    decision_points: Callable | str | None = None

def fit_standardizer(train_df: pd.DataFrame) -> dict: ...
def apply_standardizer(df: pd.DataFrame, params: dict) -> pd.DataFrame: ...
```

- `build_report` runs the strategy, buy & hold, the fixed SMA(20) and the random benchmarks on the same window,
  at costs × 1 and × 2, and collects every number of the protocol. It gives margins and flags, never the verdict.
- `ProtocolReport.base` and `.x2` (costs × 1 and × 2) each hold the keys `results`, `rows`, `table`, `random`,
  `uncertainty`, `dsr`, `dsr_log`, `decomposition`, `margins`, `mixed`, `yearly`, `same_as_sma20`, `cost_scale`.
- `to_markdown()` writes the report as Markdown with fixed rows; `plot_equity_drawdown` draws the equity and
  drawdown paths (protocol 11, "Path plots").
- `PROTOCOL_VERSION`: the protocol version stamped on every report ("protocol v" + `PROTOCOL_VERSION` in the Markdown
  header, and `settings["protocol version"]`); its current value is at the top of this document.
- `build_report(..., n_variants != 1)` raises `ValueError` pointing to `build_search_report`.
- `build_search_report`: the same report for a **search** (at least 2 variants). The strategy graded is one account on
  the positions stitched from the variant chosen in each fold (section 3.4); every section of `build_report` is
  computed on it. `ProtocolReport.search` (None for one variant) adds: the per-fold tables and the optimism of the
  expanding walk-forward (main) and of the rolling 2-year one (sensitivity, 4.1.d); each variant's out-of-sample
  Sharpe without selection (annual and daily); V (a), V (b), SR0 and DSR with each; "DSR ≤ x" from the minimum; the
  effective N against the counter, "informative only; the DSR uses the counter (5.3.g)". The Markdown has a section
  "Search (4.3.a, 5.3)". The DSR lines (also on log returns) and the USDT decomposition (5.4) use both V.
- `dsr_two_variances`: V (a) = variance (ddof = 1) of the variants' daily Sharpe ratios; V (b) = (daily SE of the
  chosen Sharpe)²; SR0 and DSR with each; `dsr_min` and its text "DSR ≤ x" (floor counter) or "DSR = x" (5.3.e, 5.3.g).
- `Variant`: exactly one of `rule` (a fixed rule, `rule(bars) -> signal`) or `make_rule` (refitted in each fold,
  `make_rule(train_bars) -> rule`). `decision_points`: the variant's decision cadence, required on 4h / 1h bars
  (section 12).
- `fit_standardizer` / `apply_standardizer`: mean and standard deviation (ddof = 1) of the training columns only,
  then `(x - mean) / sd`. Called inside `make_rule`, which only sees the purged training bars.

Public helpers (each docstring cites its protocol section):

```python
# src/report.py
def drawdown_stats(equity: pd.Series, initial: float, *, initial_time=None) -> dict: ...
def recovery_text(stats: dict) -> str: ...
def round_trips(result: BacktestResult) -> pd.DataFrame: ...
def hit_rate(net_ret: pd.Series) -> float: ...
def percentile_below(value, sample) -> float: ...
def threshold_value(sample, percentile) -> float: ...
def random_exposures(exposure, *, n_strategies, n_reps, seed): ...
def annual_sharpe(result: BacktestResult) -> float: ...
def log_sharpe(result: BacktestResult) -> float: ...
def sharpe_pairs(runs, *, n_strategies, n_reps): ...
def random_sharpes(bars, exposure, start, end, *, n_strategies, n_reps=1_000, seed, cost_scale=1.0,
                   bar_size="1d"): ...
def max_of_n(sharpes) -> np.ndarray: ...
def random_benchmark_row(rows) -> pd.Series: ...
def shuffle_blocks(position: pd.Series, rng, block: int = RANDOM_BLOCK) -> pd.Series: ...
def walk_forward_optimism(in_sample_sharpes, oos_sharpe) -> float: ...
def dsr_usdt_decomposition(mean_daily, sigma_daily, sharpe_se_daily, n_trials, sharpe_variance,
                           initial=INITIAL_USDT) -> dict: ...
def sharpe_margin_se(sharpe_value, threshold, se_annual) -> dict: ...
def probability_margin(value, threshold) -> float: ...
def is_mixed(sharpe_s, sharpe_b, balance_s, balance_b) -> bool: ...
def min_sample_check(n_test_days, n_round_trips) -> dict: ...
def test_days(result: BacktestResult) -> int: ...
def position_agreement(a: pd.Series, b: pd.Series) -> float: ...
def check_same_dates(results: dict) -> pd.DatetimeIndex: ...
def metrics_row(result: BacktestResult) -> dict: ...
def yearly_returns(result: BacktestResult) -> pd.Series: ...
def sharpe_ex_best_year(result: BacktestResult) -> dict: ...      # Phase 5 code B (B11)
def sharpe_uncertainty(result: BacktestResult, seeds) -> dict: ...
def dsr_block(result: BacktestResult, *, n_trials_after, counter_is_floor, log=False) -> dict: ...
def fall_inside_day(result: BacktestResult) -> dict: ...          # Phase 6 M2 (C19), intraday
def costs_x3(result_x3: BacktestResult) -> dict: ...              # Phase 6 M2 (C15, protocol I8), intraday
```

### 3.3 What they call

| Module | What the engine and the report use |
|---|---|
| [`src/long_flat.py`](../src/long_flat.py) | `build_segments`, `run_long_flat`, `close_at_end`, `COST_PARTS` (the accounting, shared with notebooks 17–19); `sma_signal` (benchmark 2) and `shuffle_spells` (benchmarks 3 and 4) |
| [`src/costs.py`](../src/costs.py) | `per_side_parts` with `SPOT`, `TAKER` (fee + spread/impact per side); fees ASSUMED (`FEE_SOURCE`) |
| [`src/validation.py`](../src/validation.py) | `DEV_END`, `HoldoutViolation`, `assert_no_holdout` |
| [`src/metrics.py`](../src/metrics.py) | `annualize_sharpe`, `bootstrap_ci`, `cagr`, `calmar`, `deflated_sharpe`, `drawdown_series`, `effective_n_trials` (search), `expected_max_sharpe`, `moments`, `psr`, `sharpe`, `sharpe_standard_error`, `sortino` |
| [`src/search.py`](../src/search.py) | (used by `build_search_report`) `Variant`, `check_folds`, `fold_of`, `run_search`, `stitch_target`, `variant_oos_results`, `purged_train_bars`, `select_best` |

The engine does **not** re-implement the accounting: it validates inputs, enforces the data blocks and calls
`long_flat.py`.

### 3.4 How a search chooses and stitches (Phase 5, code A)

- **Folds** (protocol 4.1.b-c). `test_periods` are `(start, end)` pairs with the end excluded, in order and
  contiguous (each start = the previous end), inside the development block. The out-of-sample window runs from the
  first start to `min(last end − 1 day, DEV_END)`, with the `end` convention of `backtest.run`. Every out-of-sample row
  belongs to exactly one fold by its date: `a_k ≤ date < b_k` (`search.fold_of`, tested).
- **Training window.** Main: **expanding** from `train_start` (4.1.a). Sensitivity: **rolling**, the last
  `rolling_years` years before the fold, never before `train_start` (4.1.d); it reports only its stitched
  out-of-sample Sharpe and its optimism, no random benchmarks.
- **Choice in each fold.** Every variant is backtested in sample with `backtest.run`, costs × 1. A fixed rule's
  backtest reads bars dated before `a_k − 1 day` (strictly causal: it never needs the open of `a_k`); a refitted
  rule's backtest reads bars dated before `a_k − purge_days`. The highest in-sample annual Sharpe wins; an exact tie
  goes to the first variant in the declared order; an undefined Sharpe (σ = 0) is not eligible; a fold with no
  eligible variant raises `ValueError`.
- **Refit and purge** (4.2.b). A `make_rule` variant receives only the bars dated in `[lo_k, a_k − purge_days)`
  (`search.purged_train_bars`); `purge_days ≥ 21` and `≥ label_horizon_days` (required with a refitted variant).
  No other path gives `make_rule` any data. A leak test multiplies the prices from `a_3` on by 10 and checks that the
  choices, the scaler parameters, the in-sample Sharpes and the positions up to `a_3` do not change.
- **Rule: a leak test must change the *shape* of the inputs, not only their scale** (R5 finding 3,
  `experiments/review-f81-run-f5.md`). Prices × 10 leave every ratio and log difference unchanged (moving-average
  distances, σ of log returns, drawdowns, log-return labels), so such a test only sees the few rows whose windows
  straddle the cut and would miss a leak of bars further ahead. Post-run test of F8.1 (commit `ee72e16`,
  post-inspection, synthetic data): `test_refit_never_sees_a_changed_future_path` in
  [`tests/test_f81_ridge.py`](../tests/test_f81_ridge.py), for the ridge variants and the benchmarks B1–B5. For each
  fold start `a_k` the log returns from `a_k` on are replaced by an independent GBM path (`_future_new_path`; candles
  rebuilt, rows before `a_k` bit-identical; `test_future_new_path_changes_shape_only_after_a` checks the fixture).
  The fits of every fold ≤ k (standardizer mean and std, intercept, slopes), their in-sample Sharpes, the chosen
  variants and the executed positions up to `a_k` must be bit-identical, and the in-sample Sharpes of the later folds
  must change (the changed path does reach them). The same commit adds `test_fold_rules_are_causal_on_sundays`
  (R5 finding 4): the in-run `assert_causal` checks use the first, middle and last day of each fold, which are rarely
  Sundays, so for a weekly rule every `rule_k` is also checked on the Sundays of its fold where its position changes.
- **Embargo: not implemented** in the walk-forward. It always trains before it tests, so no training day comes after a
  test day; the embargo of 4.2 belongs to the purged k-fold (`purged_kfold_splits`, not touched).
- **Stitching** (4.3.a). The position executed on an out-of-sample day d of fold k is the signal, at the close of the
  bar before d, of the rule chosen for fold k (a refitted `rule_k` is applied to `bars.loc[:end]`; it is causal, so
  only its values up to that close matter). One target series, one account (`run_positions`): a switch of variant
  between folds pays its trades. Costs × 2 runs the same stitched positions. `backtest.assert_causal` runs on every
  fixed rule and every `rule_k` on 3 dates of its fold.
- **V (a)** (5.3.e). Each variant's out-of-sample series without selection, on the same window (a fixed variant alone;
  a refitted variant with its own `rule_k` stitched fold by fold), costs × 1. In the costs × 2 block V (a) (and the
  effective N) is recomputed from the same variant positions run at costs × 2 (2.3.a); the selection stays at × 1.
- **Effective N** (5.3.f): `metrics.effective_n_trials` of the variants' daily returns, formula
  `ρ̄ + (1 − ρ̄) · N` (ρ̄ = mean off-diagonal correlation). Informative only.
- **Flat variant** (σ = 0 out of sample, never exposed): its daily Sharpe is taken as 0 for V (a) and the report says
  "flat out of sample: Sharpe taken as 0 for V (a)"; it is left out of the effective N ("not applicable (fewer than 2
  non-flat variants)" if fewer than 2 remain). A flat stitched strategy still raises (nothing to grade).
- **`dsr["dsr"]`** of a search is the minimum of the two DSRs (`dsr_min`), as in `build_report`; `dsr_a` and `dsr_b`
  keep both.
- **The bars must reach the end of the out-of-sample window**, else `ValueError` (4.1.c).

### 3.5 Run time of a search report

Measured once with [`scripts/time_search_report.py`](../scripts/time_search_report.py) on **synthetic** GBM candles
(seed 20261210, 3,028 days 2017-08-17 → 2025-11-30; `train_start` 2018-01-01; out-of-sample 2020-01-01 → 2025-11-30,
6 annual folds; 4 fixed variants SMA 10, 20, 40, 80), run 2026-12-11 01:40 UTC on: CPU Intel64 Family 6 Model 158
Stepping 10, 8 logical cores, Windows 11; Python 3.13.7, numpy 2.5.4, pandas 3.1.1. Figures copied from the
script's output. MEASURED = timed; DERIVED = a two-point line `time = a + b · n_reps` through n_reps = 50 and 100,
extrapolated to 1,000.

| What | n_reps = 50 | n_reps = 100 | n_reps = 1,000 |
|---|---|---|---|
| One `backtest.run_positions` on the out-of-sample window (2,160 days), median of 200 calls | 15.91 ms (MEASURED) | | |
| `report.random_sharpes`, N = 4 | 3.5 s (MEASURED) | 7.0 s (MEASURED) | 69.4 s (DERIVED; a = 0.05 s, b = 0.0694 s per rep) |
| `report.random_sharpes`, N = 34 | 31.1 s (MEASURED) | 66.9 s (MEASURED) | 711.9 s (DERIVED; a = −4.73 s, b = 0.7166 s per rep) |
| `report.build_search_report`, 4 variants, `n_trials_after=34`, `counter_is_floor=True`, seeds [1, 2, 3, 4, 5] | 76.2 s (MEASURED) | 134.9 s (MEASURED) | 1191.6 s = 19.9 min (DERIVED; a = 17.45 s, b = 1.1742 s per rep) |

Measured before commit d6408c1, which adds 2 × N backtests to the × 2 block (about 16 ms each): not re-measured.

Reading: at the protocol's 1,000 repetitions a 4-variant search with a counter of 34 takes about 20 minutes on this
machine (DERIVED). The rows are not additive: row 2 uses the exposure of SMA(20), while the report uses the exposure of
the stitched strategy, and a backtest's cost grows with turnover. On real data the time can differ a lot: it scales
with the turnover of the strategy, with the number of variants × seeds (the main max of N runs N = the variants for
every seed) and with the cost of each `make_rule` (called twice per fold, expanding and rolling; this script times
fixed rules only). Run it with `python scripts/time_search_report.py --out <path outside the repo>`.

Measured before Phase 5 code B, which adds 2 backtests per block (the kill switch, run with and without the switch on
the strategy's target): not re-measured.

### 3.6 Verdict, phase label, non-candle features and kill switch (Phase 5, code B)

Design decisions B1–B18: [`experiments/code-b-decisions-f5.md`](../experiments/code-b-decisions-f5.md). `report`
does not import `verdict` (B1): the report gives margins and flags, `verdict()` decides (B2).

```python
# src/verdict.py
@dataclass(frozen=True)
class Criterion:
    name: str
    passed: bool
    margin_se: float | None
    sensitivities: dict
    upper_bound_only: bool = False
    no_sensitivities: bool = False

@dataclass(frozen=True)
class Verdict:
    outcome: str
    firmness: str | None
    mixed: bool | None
    inconclusive_reason: str | None
    firm_by: str | None
    known_answer: bool
    criteria: tuple
    text: str

def verdict(criteria, *, n5, mixed, card_inconclusive=False, known_answer=False) -> Verdict: ...
def criteria_from_report(report, *, sharpe_threshold, dsr_threshold, percentile_threshold,
                         percentile_source) -> list: ...
NOT_RUN_N5 = "not run — N5 by design"
NOT_RUN_DATA = "not run — data gate"
NOT_RUN_COST = "not run — cost gate"
NOT_RUN_CONDITION = "not run — condition not met"
def phase_label(*, run_status, verdict, n5_met, n_final, dsr_min, pct_max_n, sharpe_costs_x2,
                sharpe_ex_best_year, sharpe=None, sharpe_benchmark=None, rule="2.0") -> dict: ...
def phase_label_inputs(report, bars, *, n_final, n_reps=None, pct_max_n=None) -> dict: ...
LABEL_RULES = ("2.0", "1.3")
ABOVE_BENCHMARK = "sharpe > benchmark"
BUY_AND_HOLD = "buy & hold"

# src/features.py
def join_non_candle(bars, series, name, *, bar_size="1d") -> pd.DataFrame: ...
def missing_value_counts(values, start=None, end=None) -> dict: ...
def daily_funding_signal(rates) -> pd.DataFrame: ...
def bar_funding_signal(rates, index, bar_size) -> pd.Series: ...
def expanding_percentile(x, *, min_periods) -> pd.Series: ...

# src/kill_switch.py
KILL_SWITCH_DRAWDOWN = 0.30
def kill_switch_curve(bars, target, start, end=DEV_END, *, drawdown=KILL_SWITCH_DRAWDOWN, initial=1_000.0,
                      cost_scale=1.0, cost=None, bar_size="1d") -> dict: ...
def curve_from_runs(run_with, *, drawdown=KILL_SWITCH_DRAWDOWN, initial=1_000.0, intra=False) -> dict: ...
```

- **`verdict()`** (protocol 8.2, 8.3.c, 8.4.b, 4.3.b). Order: N5 not met → "inconclusive (N5)"; the card's own
  table says inconclusive → "inconclusive (card)"; every criterion passes → "confirmed"; else "refuted". Firmness:
  "confirmed, firm" needs every margin ≥ 1 SE and every sensitivity True; "refuted, firm" needs one failing criterion
  with a margin ≥ 1 SE that fails in every sensitivity (`firm_by` names it). An undefined sensitivity (None) never
  helps firmness (B3). A passing criterion marked `upper_bound_only` (a DSR with a floor counter, 5.3.g) never counts
  as a firm margin for "confirmed" (R3 finding 1). A margin of +inf (DSR exactly 0 or 1) is valid and ≥ 1 SE; NaN and
  negative margins are refused (R3 finding 2). A criterion without sensitivities must say so with
  `no_sensitivities=True` (R3 finding 10). "mixed" is a required bool, shown next to any outcome (B6). Known-answer
  tests (card 22, which reproduces benchmarks 1 and 2), B4: **no N5** because protocol 4.3.b applies "for strategies
  (not benchmarks)" and §6 says the minimum sample of 4.3.b does not apply to the benchmarks; **no "mixed"** because
  8.4.b compares "the strategy" with a benchmark; firmness "not applicable (known-answer test)" was the only
  *[owner]* gap (protocol v1.1 8.3.c; 8.3.a.2 measures margins in SE and card 22 has none); protocol v1.2 (TX2) now
  defines it.
- **`criteria_from_report`** (B7): the three criteria of cards 23–24 from a report: (i) Sharpe > threshold, (ii)
  minimum DSR ≥ threshold, (iii) percentile ≥ threshold from "benchmark 3" (one variant) or "max of N, main". Each
  carries its margin in SE and its sensitivities (log returns, costs × 2, seeds, bootstrap; in a search, (ii) also has
  "V (a)" and "V (b)", the "both V" of 8.3.a.1). (ii) copies the report's `upper_bound_only`. The thresholds must
  equal the report's settings, and a threshold the report did not store is refused (R3 finding 11).
- **`phase_label()`** (plan D10, B9): "not evaluable", "pass", "indications" or "nothing", in the plan's order, with
  the text "DSR ≤ x (N = n)". It reads the verdict and never changes it; a NaN input, a known-answer verdict, an
  "inconclusive" that is not N5, or contradictory N5 inputs raise `ValueError`.
  Since protocol v2.0 (8.4.c; BK15), "indications" and "pass" also need `sharpe` strictly above `sharpe_benchmark`, both net
  and on the same days; the check is called "sharpe > benchmark". Without the two numbers the label is not computed: it is an
  error, except when the label is "not evaluable" anyway. `rule="1.3"` gives the label before 8.4.c and refuses the two
  numbers. Only closed studies ask for it (`src/power_map.py`). "Not mixed" did not change, and no finished card is graded
  again.
- **`phase_label_inputs()`** (B10): reuses the report's minimum DSR and "max of N, sensitivity" percentile when
  `n_final` equals the report's counter, recomputes both with a larger `n_final`, refuses a smaller one. It also gives
  `sharpe` and `sharpe_benchmark` (costs × 1). The benchmark is always "buy & hold", the same one as in the "mixed" of
  the report. A card whose hypothesis names another benchmark needs, before it can be labelled, that the report computes
  "mixed" against that benchmark (8.4.b): both conditions must use the same one.
- **Report, new informative lines** (each block, costs × 1 and × 2): "Sharpe without the best year (informative;
  plan D10, B11)" (`ev["ex_best_year"]`; "not applicable (fewer than 2 calendar years)" in shorter windows) and
  "Kill switch at 30% below the running peak, sensitivity (plan D9): no verdict, DSR or label" (`ev["kill_switch"]`:
  trigger date, exit, final USDT against final USDT without the switch, or "not triggered"). See
  [`docs/kill-switch.md`](kill-switch.md).
- **Features** (B12–B14): `join_non_candle` (section 5); `daily_funding_signal` sums the three 8-hour prints of a
  UTC day (prints rounded to the minute; NaN with fewer than 3; known at the close of day t);
  `expanding_percentile` is the past-only, strictly-below percentile (it calls
  `market_profile.past_only_percentile`, which already computes exactly that).

### 3.7 F8.1 and the Phase 5 signals (Phase 5, M3–M4)

Experiment modules, not part of the engine: they use `backtest`, `search`, `report` and `verdict` through their public
functions and do not change them. Their tests use synthetic data only (section 6).

| Module | What it holds |
|---|---|
| [`src/f81_ridge.py`](../src/f81_ridge.py) | F8.1 (card 26; code decisions E1–E17 of `experiments/f81-run-decisions-f5.md`): `f81_features` (x1 `dist_ma200`, x2 `sigma30`, x3 `drawdown200`, x4 `dist_high20` at each close; windows count rows), `f81_label` (y = ln(open_{t+1+h} / open_{t+1}), h = 30), `ridge_fit` (unpenalized intercept), `weekly_signal` (the Sunday decision, carried through the week; daily bars only, R2 finding H3), `make_ridge_rule` / `make_benchmark_rule` (`make_rule(train_bars) -> rule` for `search.Variant`; fitted on the purged training bars only), `benchmark_oos` (B1–B4 one feature each, B5 equal weights; refitted per fold, costs × 1 and × 2) and `criterion_iv` (criterion (iv) of card 26 as a `verdict.Criterion`). Phase 6 M3: `make_ridge_rule`, `make_benchmark_rule` and `benchmark_oos` take the keyword `bar_size` (default `"1d"`, card 26 unchanged); `"4h"` decides with the 28 h cadence of C11 (section 12); `"1h"` raises (no cadence fixed) |
| [`src/phase5_signals.py`](../src/phase5_signals.py) | `f62_signal` (F6.2 extreme funding, card 25), `f43_signal` (F4.3 Donchian breakouts, card 27), `f61_signal` (F6.1 carry on/off state, card 28) and `preflight_counts` (round-trip counts from a signal's positions only, never prices; plan D4). Decisions P5, P8, P13, P14 of `experiments/cards-decisions-f5.md`; funding is read only from the `funding_day` column of the bars (protocol v1.1, 1.2.c) |
| [`src/phase6_preflight.py`](../src/phase6_preflight.py) | Phase 6 M3, preflight of cards 31–33 (S2–S4 of `experiments/cards-decisions-f6.md`), counts only, never prices: `decision_counts` (F8.1-4h decisions in a window: `scheduled` by the calendar, informative; `existing` = decision bars that exist and whose position is executed, at the next existing open, inside the window), `proxy_round_trips` (decisions × 0.25 / 2, ASSUMED rate, unrounded), `annual_cost_pct` (round trips per year × 0.40 %), `gate_b` (≥ 730 days and floor(round trips) ≥ 30), `gate_c` (annual cost ≤ 25 %, exact fractions: exactly 25 % passes) and `card_route` (the gates of every variant → `run_status` and route: "run" / M4, "not run — N5 by design" / A2, "not run — cost gate" / out of plan A) |

Any change to the definitions in these modules after the cards' preflight or run is another trial for the cards that
use them (card 26 section 4, "Code"; decisions P5).

### 3.8 Helpers of Phases 6–7 outside the engine

These modules use the engine or sit next to it; none of them changes it. The engine still takes only a position of 0
or 1 on one spot leg: a fraction, a short or a second leg (perpetual + funding) raises (section 5, "Doors that are
closed on purpose"). The studies on invented prices that need those things have their own small simulators, outside
the engine, and grade no card.

| Module | What it does | Prices |
|---|---|---|
| [`src/seal_check.py`](../src/seal_check.py) | `check_seal(repo, *, cards, notebook)`: finds the seal commit of sealed cards and checks that `src/`, `tests/`, `requirements.txt`, the notebook (without outputs), the governing documents (sha256 of card section 0) and card sections 0–5 are the same in the seal commit, at HEAD and on disk; raises `SealError` (AM14, AM15 of `experiments/phase-6-amendment-3.md`) | none: reads Git and files |
| [`src/power_map.py`](../src/power_map.py) | Phase 7 M1 power map: how often an invented market with a known edge gets the label "indications"; each market is graded with the engine, `report` and `verdict.phase_label` (with `rule="1.3"`, because the study is closed); a fast random benchmark is tested against `report.random_sharpes` (MP1–MP20 of `experiments/phase-7-m1-decisions.md`) | invented |
| [`src/myths.py`](../src/myths.py) | Phase 7 M2 myth kitchen: popular ideas (grid, averaging down, long + short, …) with its own account (`simulate`, a long and a short leg) (MK1–MK16 of `experiments/phase-7-m2-decisions.md`) | invented, outside the engine |
| [`src/h1_range.py`](../src/h1_range.py) | `h1_signal(bars, *, n_bars)`: the long/flat range signal of card 38 (sealed list; RB2–RB5 of `experiments/phase-7-m3-decisions.md`); positions only, run through the engine | real 4h bars in card 38; synthetic in tests |
| [`src/vol_target.py`](../src/vol_target.py) | Phase 7 M4 volatility targeting: fractional weights in its own simulator (`simulate`) (VT1–VT14 of `experiments/phase-7-m4-decisions.md`) | invented, outside the engine |

---

## 4. Execution conventions

From the convention table of the module docstring of `src/backtest.py`, with code cited by function name (the docstring itself still gives the Phase 4 line numbers). Notebook citations use the 0-based cell index.

| Point | Convention | Source |
|---|---|---|
| Signal | Computed with data up to the close of day t | `long_flat.sma_signal` |
| Shift | Exposure of segment t = signal of t−1 (`timing="next_open"`) | `long_flat.positions`, `long_flat.build_segments` |
| Execution and valuation | Segment t: entry at open[t], exit / valuation at open[t+1]; trades happen at open[t] | `long_flat.build_segments`, `long_flat.run_long_flat` |
| Account | Cash + quantity is simulated; qty = notional / price | `long_flat.run_long_flat` |
| Costs | `costs.per_side_parts(notional, SPOT, TAKER)` per side, only when the exposure changes; notional = min(f·E, E/(1+c_guess)), c_guess taken at the notional f·E and the cost recomputed at the final notional | `long_flat.run_long_flat`; `costs.per_side_parts` |
| End | `close_at_end` sells the open position at the last exit price and pays that sale | `long_flat.close_at_end` |
| Capital and size | 1,000 USDT; f = 1 (100% of equity) | notebook 17, cell index 2, line 35 |
| Daily return | Simple, of the equity: equity_t / equity_{t−1} − 1 (same as notebook 19: equity / equity_start − 1) | notebook 17, cell index 12; notebook 19, cell index 6, line 9 |
| Window | `build_segments` drops the first and the last candle | `long_flat.build_segments` |

Also:

- **Additional slippage = 0 (ASSUMED).** The only execution cost beyond the fee is the spread + impact of
  `src/costs.py`: MEASURED on one 45-minute window (2026-11-19 22:00–22:45 UTC, 270 snapshots) and ASSUMED constant
  over 2017–2025; snapshot impact is a lower bound of real slippage (the comment above `costs.SPREAD_IMPACT_SOURCE`). Execution at the
  exact open is assumed.
- **Missing days are not filled.** A row spans until the next available open (`long_flat.build_segments`).
  `meta["gap_rows"]` counts rows of `daily` that span more than one day; `meta["gap_days"]` counts calendar days
  missing inside the active window. A warning is emitted when `gap_rows > 0`.
- **Input checks, in this order**, on the bars exactly as they arrive (nothing is trimmed silently)
  (`backtest._check_bars`):
  1. `bars` is a `pd.DataFrame` and its index a `pd.DatetimeIndex` (else `ValueError`);
  2. it is tz-aware UTC (else `ValueError`);
  3. `validation.assert_no_holdout(bars, require_dev=True)`: any row on or after `SEEN_START` (2025-12-01) raises
     `HoldoutViolation`;
  4. the columns open/high/low/close, a strictly increasing index and daily candles (every timestamp at 00:00 UTC),
     else `ValueError`; on 4h / 1h, the 00:00 UTC grid of `bar_size` and complete bars instead (section 12).
- **`start` and `end` are dates at 00:00 UTC**; another time of day raises `ValueError` (`backtest._date`).
- **An `end` after `DEV_END` raises `HoldoutViolation`** (`backtest._check_end`).
- **The account starts in cash** on the first segment that starts at or after `start`; if the rule is already long
  at the close before `start`, it buys at the open of `start` and pays that entry.

---

## 5. Guards

- **Holdout guard inside the engine.** `assert_no_holdout(bars, require_dev=True)` runs in `backtest._check_bars`
  before the rule sees any data; every leg of a target position gets the same check before any alignment
  (`backtest._check_target`). `build_report` and `build_search_report` also check the bars before calling any rule
  (`report._check_bar_inputs`).
- **`assert_causal(rule, bars, check_dates)`** (`backtest.assert_causal`). For each date d it checks that
  `rule(bars.loc[:d]).loc[d]` equals `rule(bars).loc[d]`: the signal at d is the same whether or not the rule can see
  the candles after d. It refuses a date that is not a candle and the last candle (there both calls see the same data,
  so the check proves nothing).
  - **What it proves:** on the chosen dates, the rule does not use the future.
  - **Its limit:** it is checked **on chosen dates, not on all dates**. A rule that peeks only on other days passes.
    The notebooks of Phase 4 used 6–8 dates each, inside the window (section 7).
  - **Another limit:** `assert_causal` and `end` cut **only `bars`** (`rule(bars.loc[:d])` in `backtest.assert_causal`;
    `rule(bars.loc[:end])` in `backtest.run`). Anything captured in the rule's closure (e.g. a funding
    series the rule function reads from outside) is not cut.
- **Non-candle inputs as columns of `bars`** (protocol v1.1, 1.2.c). Extra columns are **accepted today**:
  `backtest._check_bars` only checks that open/high/low/close are present, and `long_flat.build_segments`
  reads only `open`, `close` and `low`. So a funding or open-interest column aligned to
  the daily index is cut by `.loc[:d]` and `.loc[:end]` like the candles, and its rows go through the same holdout
  check on the index (`backtest._check_bars`). The check is on timestamps, not on values: which funding print is known
  at the close of day t is the card's timestamp convention.
- **Non-candle guard: `features.join_non_candle(bars, series, name)`** (Phase 5 code B, B12; protocol v1.1, 1.2.c).
  The way to add such a column: `assert_no_holdout(series, require_dev=True)` runs **before** the join (a series with
  holdout or seen-block rows is refused and the bars are not touched); the series must be daily at 00:00 UTC, strictly
  increasing; the name must be new; the values are reindexed to the candles **without filling** (a missing day is
  NaN); series dates that are not candles are dropped with a `UserWarning`. Tests (`tests/test_features.py`): the
  same P&L (daily and trades tables) with and without the extra column; `assert_causal` passes for a rule that reads
  the column on its own day and fails for one that reads `shift(-1)`; a series with holdout rows is refused;
  `build_report` runs with the extra column.
  - **The closure limit stays:** code cannot force a rule to read the series from `bars` instead of from a variable it
    closes over; such a rule escapes both the `end` cut and `assert_causal`. Reviewers check it by reading the rule.
  - **Missing values on intraday bars (Phase 6 M2, R2 finding H2).** On 4h / 1h bars NaN values are accepted and not
    filled (C12), but `join_non_candle` warns with three counts of bars without a value: before the first value, in
    the middle, after the last value (`features.missing_value_counts(values, start, end)` gives them for any window
    `[start, end)`). A rule that reads NaN as 0 (for example `(funding < c).astype(float)`) fills without saying so,
    and the engine does not notice. **Every card that uses an external series must report these three counts over
    its window and say how its rule treats NaN** (no decision, flat, or carry the last position).
- **Doors that are closed on purpose** (`NotImplementedError`):

  | Door | Message | Where |
  |---|---|---|
  | Perpetual legs and funding | `"perp legs and funding: Phase 5"` | `backtest._check_target` |
  | Fractional size (0 < position < 1) | `"fractional size not supported yet"` | `backtest._check_target` |

  More than one variant in `build_report` now raises `ValueError` ("n_variants != 1 is a search: use
  build_search_report (protocol 5.3.h)", `report.build_report`): searches go through `build_search_report`.

  A negative position (short) and a position above 1 (leverage) raise `ValueError` (`backtest._check_target`).

---

## 6. Tests

All tests use **synthetic data** (simulated prices; no file in `data/` is read). Run the full suite from the repo
root with:

```
python -m pytest -q
```

Counts per file are from `python -m pytest --collect-only -q <file>` when each row was written (MEASURED then); they grow as tests are added, so read them as a size, not as a check.

| File | Tests collected | What it checks |
|---|---|---|
| [`tests/test_backtest.py`](../tests/test_backtest.py) | 25 | Hand-computed balances with a flat 10 bps fee (`test_hand_cases`); future candles do not change past results (future-invariance); `assert_causal` passes for the SMA and fails for a rule that cheats; the signal is executed at the next open (delay) and a look-ahead rule loses when executed honestly; holdout rows and an `end` after `DEV_END` raise before the rule is called; the order of the input checks; missing days reported, not filled; invalid inputs, including the perp and fractional-size doors; output format |
| [`tests/test_backtest_reference.py`](../tests/test_backtest_reference.py) | 30 | A reference loop ("second cashier"), written day by day from the execution convention, that does not call `src/long_flat.py`; the engine must match it on GBM prices (seeds 1–5), with size-dependent costs, with `end` in the middle of the history, and with costs × 2 |
| [`tests/test_report.py`](../tests/test_report.py) | 57 | The report's definitions B1–B9 (drafts under v1.0, rules in v1.1) with HAND values: drawdown (B5), hit rate (B1), percentile and threshold value (B4), random row as medians (B2), block shuffle (B3), walk-forward optimism (B7), DSR in USDT, margins and "mixed", minimum sample (B8); the full report: every column, costs × 2, "not applicable" rows, "DSR ≤" text, same dates, warm-up, seeds, bars checked before the rule; Phase 5 code A: `dsr_two_variances` (HAND), fold optimism (HAND), the `n_variants != 1` error, the protocol version stamp (today `test_protocol_version_matches_protocol_and_template`: `PROTOCOL_VERSION`, the protocol header and the card template name one version); Phase 5 code B: `sharpe_ex_best_year` (HAND 1.662874473660449, tie, fewer than 2 years, flat rest) and the two new Markdown lines |
| [`tests/test_verdict.py`](../tests/test_verdict.py) | 83 | Phase 5 code B: cards 22–24 as test cases of `verdict()` (B8, no re-grading; sensitivities read from the saved outputs of notebooks 23–24, cell 6); N5 first, card inconclusive, firm / at threshold, margin exactly 1 SE, None sensitivities, validation; after R3: an upper-bound DSR never makes a confirmation firm (synthetic and end to end), an infinite margin (DSR 1.0 end to end), both V in a search, declared empty sensitivities, stored thresholds; `criteria_from_report` equal to direct comparisons with the report's numbers, and a wiring test on a fake report whose sources all differ; the 13 HAND boundaries of `phase_label()` and its errors; `phase_label_inputs` on one variant and on a search (`_pct_max_n` reproduces the report's sensitivity percentile; with N + 6 the DSR goes strictly down and equals `dsr_block` / `search_dsr_block` with N_final; the percentile equals a direct `random_sharpes` call with N_final, on a fixture where it is neither 0 nor 100) |
| [`tests/test_kill_switch.py`](../tests/test_kill_switch.py) | 10 | Phase 5 code B: the HAND kill-switch case (trigger 2024-01-04, exit 2024-01-06 at 60, 598.80 against 698.60 USDT); the exact ≤ boundary (zero cost, 700.0 = 0.70 × 1,000); no trigger; the three exit reasons (switch sale, already flat, last row) and a sale the strategy makes anyway; causality; both report blocks carry it |
| [`tests/test_features.py`](../tests/test_features.py) | 19 | Phase 5 code B: `expanding_percentile` (two HAND cases, truncation, future invariance, `min_periods` required); `daily_funding_signal` (HAND, missing day, bad hour, duplicates, NaN, holdout, holdout after rounding 23:59:45); `join_non_candle` (same P&L, `assert_causal`, holdout refused, name clash, no filling, warning, `build_report` with the column) |
| [`tests/test_search.py`](../tests/test_search.py) | 23 | Phase 5 code A: effective N (identical 1, independent 4, correlation 0.5 → 2.5, HAND); selection with ties and NaN (HAND); every out-of-sample row in exactly one fold; stitching with one paid switch (HAND); purge (fold from 2021-01-01, 21 days → last training date 2020-12-10, HAND); a leak test (prices × 10 from `a_3` on change nothing decided before); end to end with 3 identical variants (= the fixed rule, effective N 1, V (a) 0, DSR (a) = PSR) and with a refitted variant; input errors; `fit_standardizer` (HAND); V (a) of the costs × 2 block recomputed at costs × 2; R2 fixes: a flat variant (Sharpe 0 in V (a), out of the effective N), `dsr == dsr_min`, the in-sample cut of fixed and refitted rules (spy on the dates read + prices × 10 after the cut), bars covering the window |
| [`tests/test_f81_ridge.py`](../tests/test_f81_ridge.py) | 51 | Phase 5 F8.1 (card 26): HAND values for `ridge_fit`, `weekly_signal` (Sundays only), the four features, the label, the training rows and the model fit; predictions only where every feature is defined; training features equal prediction features; the card's defaults; causality of the rules; the × 10 leak test and, post-run (`ee72e16`, R5 findings 3, 4), the shape-change leak test and the Sunday causality checks (section 3.4); mutations that must fail (≥ instead of >, ddof 0, label h − 1, a feature read with shift −1, the standardizer fitted on all bars); `benchmark_oos`, `criterion_iv` and input errors |
| [`tests/test_phase5_signals.py`](../tests/test_phase5_signals.py) | 50 | Phase 5 signals (cards 25, 27, 28): HAND cases of `f62_signal`, `f43_signal` and `f61_signal` with their boundaries (entry equal to the channel, mean equal to θ) and argument errors; causality, a "reads tomorrow" mutation, funding read only from the column of `bars`; `preflight_counts` (HAND, open run at the end, rows not calendar days) and equal to the engine's round trips |
| [`tests/test_intraday_engine.py`](../tests/test_intraday_engine.py) | 61 | Phase 6 M2: `src/intraday.py` helpers (bar sizes, grid, incomplete bars, bars → days, 28h cadence HAND); the HAND cases H1–H7 of the daily rows (mark at the first open of the day, late mark, empty day, end mark early, gaps hold the position, costs on the right day); an independent loop on 32 gappy series (equity, daily costs, `late_marks`, `empty_days`, `end_mark_early`; the bar at start or end missing; R2 finding H7); causality off midnight and at decision points; holdout and `end` guards on 4h/1h; the kill switch on daily rows |
| [`tests/test_intraday_features.py`](../tests/test_intraday_features.py) | 13 | Phase 6 M2: `bar_funding_signal` (HAND: 3 prints strictly before the close, a print exactly at the close is not used, missing print → NaN; 1d equals `daily_funding_signal`); `join_non_candle` on 4h (exact-time join, grid check, missing timestamps refused, NaN counted) |
| [`tests/test_intraday_report.py`](../tests/test_intraday_report.py) | 26 | Phase 6 M2: report on 4h bars: Sharpe, DSR and N obs on daily rows; bootstrap blocks of 20 days; benchmarks 1–2 on the 1d bars with the same dates; random spells in bars; costs × 3; largest fall inside a day; search on daily rows with the purge in days and causality checks off midnight; `run_status` values in `verdict` |
| [`tests/test_run_notebook.py`](../tests/test_run_notebook.py) | 15 | Phase 6 M2: `scripts/run_notebook.py` with a fake kernel and a fake clock: versions read from `requirements.txt`, wrong interpreter or version stops before any cell and leaves the file byte-identical, missing kernel, `--smoke-only`, cells run in order and outputs written; R2 finding H1: a 2-hour silence that ends well, the wall-clock limit per cell, a dead kernel, Ctrl+C and a cell error each save an error in that cell, leave the later cells empty and keep no output of an earlier run; `--cell-timeout-hours` and the exit code |
| [`tests/test_f81_ridge_4h.py`](../tests/test_f81_ridge_4h.py) | 37 | Phase 6 M3, F8.1 on 4h (card 32): the HAND fixture of cards-decisions-f6 5.6 (58 bars, a missing decision bar; features, training rows, mean, std, correlations, fits, predictions and signals of ridge λ 0.1 / 10 and B1–B5); a prediction of exactly 0 is flat; a missing decision bar holds the position and the next bar does not decide; `"1h"` raises; `"1d"` explicit equals the default; causality on 4h at decision points off midnight; leak test on 4h with a change of shape after each fold start (own random factor per bar and per column) for the ridge variants and B1–B5; `benchmark_oos` on 4h end to end (daily rows, positions change only after decision bars or at a fold start) |
| [`tests/test_phase6_preflight.py`](../tests/test_phase6_preflight.py) | 55 | Phase 6 M3, preflight of cards 31–33: HAND 5.1 (the F6.2 chain on 4h with a missing print and a missing bar; NaN funding never read as 0), 5.2 (F4.3 on 4h with a missing bar), 5.3 (`preflight_counts` on 4h), 5.4 (`decision_counts`, counted at the execution time), 5.5 (gates and route; exactly 25 % passes, also where floating point would fail; the unrounded estimate for (c)); causality of F6.2 and F4.3 on 4h with `EVERY_BAR`; argument errors |
| [`tests/test_intraday_r2.py`](../tests/test_intraday_r2.py) | 46 | Phase 6 M2, after the R2 review (H2–H7): missing-value counts and the `join_non_candle` warning; `weekly_signal` refuses intraday bars; declared decision points on intraday bars (`assert_causal`, `Variant`, `run_search`, `build_report`, which runs `assert_causal` itself on the C10 dates); bars with more hours than declared; fall-inside-the-day times; leak tests cut at the 6 opens of 4h bars for the engine, the kill switch and benchmarks 1–4; N5 with many bars and 8 hand-counted round trips; a small 1h search report end to end |
| [`tests/test_pooled.py`](../tests/test_pooled.py) | 58 | Phase 6 M5, two coins: the HAND values of section 3 of `experiments/pooling-decisions-f6.md` (effective round trips, the sum of two balances, the random benchmark, the gates of F8.1); two identical coins give exactly the one-coin report with 1,000 USDT, and the only difference possible (the order size above 10,000 USDT) is measured; the common variant is the best of the sum; what the random shuffle must keep; a missing candle or funding print in one coin; the future of one coin changes no earlier position; each coin reads its own bars and funding; the gates at 29 / 30 / 31, 729 / 730 days and exactly 25 % |
| **How to count** | — | The number changes with every new test, so it is not written here. Count the whole suite with `python -m pytest --collect-only -q` (its last line says "N tests collected") and one file with `python -m pytest --collect-only -q <file>`. Not listed here: the data and analysis modules of Phases 1–3, the helpers of section 3.8 (`test_seal_check.py`, `test_power_map.py`, `test_myths.py`, `test_h1_range.py`, `test_vol_target.py`) and `test_docs.py`, which checks the signatures of section 3 and the current protocol version of this document, and the tests of the basket (section 14) |

The `n_variants != 1` error of `build_report` is covered by `test_build_report_points_to_search_report`.

---

## 7. Verification in Phase 4

This is a verdict on **the engine**, not on the strategies.

| Question | Answer | Evidence | Label | Limit |
|---|---|---|---|---|
| Does it reproduce known answers? | Yes | Card 22 (commit 1d5649f): outcome 1, 17/17 criteria (card 22, section 7 "Totals" and section 9). Buy & hold 20,753.56 USDT / Sharpe 0.884; F4.1 SMA(20) 4,149.00 / 0.782 / 127 round trips; notebook-18 window: SMA(20) 6,203.75 / 0.760 / 161, buy & hold 7,869.82 / 0.741; percentile 89.7 within [86.1, 92.5] (card 22, section 7, runs A, B and C) | MEASURED (range: DERIVED, 5 seeds ± 3σ, card 22, section 5a) | (a) The engine calls `long_flat.py`, the same code notebooks 17–19 used: the calibration tests the new layer (windows, guards, report), not the underlying accounting, which the reference-loop tests of M2 cover. (b) The percentile can only reproduce within a range (one generator served 12 lengths in notebook 18; card 22, section 5a) |
| Do the tests pass? | Yes | Full suite at PR #30 (code pinned at ccb66d9, cards 22–24, section 5c); every trio notebook asserted `git diff ccb66d9 -- src/ tests/ requirements.txt` empty (cards 22–24, section 7; `experiments/review-m5-m7-f4.md`, "Sealing"); re-run in the Phase 4 branch: 573 passed; at the Phase 5 close: 819 passed (`.venv`, `pytest -q -p no:cacheprovider`) | MEASURED | Synthetic data only; written by the same author as the code (reviewed in M3–M4); spot, 1d, 0/1 only |
| Is the report complete? | Yes, for one fixed variant (at the time it still stamped "protocol v1.0"; fixed later, section 9 point 6) | `experiments/review-m5-m7-f4.md`, "Copying" and "Mechanical verdicts": every figure of the cards matches the saved outputs; 4 benchmarks, costs × 2, 5 seeds, bootstrap with 0 NaN resamples | MEASURED (independent check) | V (a), effective N and walk-forward optimism are "not applicable" with one variant; `n_variants > 1` raises (`report.build_report`) |
| Can it say "inconclusive"? | Yes on synthetic data; on real data first in Phase 5: card 26 (F8.1) was "inconclusive (N5)", 22 round trips < 30 | `min_sample_check` (definition B8) with synthetic tests (M3; `test_min_sample_hand`); the notebooks' `verdict()` checks the minimum sample first (`experiments/review-m5-m7-f4.md`, "Notebook ↔ card fidelity"); card 26, section 7 | MEASURED on synthetic data and, in Phase 5, on real data (card 26) | Card 24 passed the minimum sample by 3 round trips (33 vs 30; card 24, section 7). The verdict is written by each notebook, not by the report (by design), so the rule is repeated in every notebook |
| No look-ahead, no holdout? | Yes | `assert_no_holdout(require_dev=True)` in the engine; `assert_causal` on 6–8 dates per notebook (cards 22–24, section 7); M2 tests | MEASURED | The engine guards bars and positions only; other inputs a rule reads inside its own function (funding, open interest) are not guarded by the engine (protocol v1.1, 1.2.c, puts that on the notebook) |

**Judgement (end of Phase 4):** ready only for single-fixed-variant spot 1d long/flat experiments. No Phase 5 shortlist
experiment can run on it today (section 9).

Nothing from the trio enters the Phase 5 shortlist or the holdout; every trio outcome is "not evidence of edge".

### 7.1 Verification in Phase 5 (close, 2026-12-11)

| Question | Answer | Evidence | Label | Limit |
|---|---|---|---|---|
| Can it run a search over several variants with a walk-forward refit, on real data? | Yes | Card 26 (F8.1): 5 ridge variants refitted per fold with purge, benchmarks B1–B5, costs × 1 and × 2, one run (run commit `9762c25`); total run time 1,115 s (18.6 min) (card 26, section 7) | MEASURED | One model, one dataset (Binance BTC/USDT spot 1d); the post-run tests of `ee72e16` changed `tests/` after the run (card 26, section 8 (c)) |
| Does the verdict reach a mechanical phase label? | Yes | `verdict()` → "inconclusive (N5)" → `phase_label()` → "not evaluable (DSR ≤ 0.779, N = 32)" (card 26, section 7) | MEASURED | The label is mechanical; it is not evidence about edge either way |
| Do the tests pass? | Yes | 819 passed at the Phase 5 close (section 6) | MEASURED | Synthetic data only |

**Judgement (Phase 5 close):** the engine ran a multi-variant search with refit (F8.1: 5 variants, 18.6 min) and
produced a mechanical label. The Phase 5 shortlist ended "not evaluable" (4/4) because of N5 (too few round trips in
the development window), not because of limits of the engine. Two legs + funding is still not supported (section 9).

---

## 8. Limits

What the engine assumes or cannot see:

- **Execution at the exact open, no extra slippage** (ASSUMED): the fill is the open price plus the modelled
  spread + impact; additional slippage = 0.
- **Spread + impact**: MEASURED on one 45-minute window (2026-11-19 22:00–22:45 UTC, 270 snapshots) and ASSUMED
  constant over 2017–2025; snapshot impact is a lower bound of real slippage (the comment above `costs.SPREAD_IMPACT_SOURCE`).
- **Taker on both sides** (ASSUMED fees: Binance VIP 0, no BNB discount, `costs.FEE_SOURCE`; protocol 2.1.b).
- **One venue**: Binance spot. One coin, or BTC and ETH as two separate sleeves (section 13): no rebalanced portfolio,
  no cross-exchange. The spread and impact of ETH are those measured on BTC (ASSUMED).
- **The Sharpe includes the days out of the market** (protocol v1.1, 3.1.g): a flat day counts as a return of 0.
- **Funding on mark price, execution on last price** is ASSUMED (protocol 2.2.d), to be checked against account
  statements in Phase 6; the engine does not run perpetuals yet.
- **Shared code**: the accounting is `long_flat.py`, the same code as notebooks 17–19, so a bug there would be
  reproduced, not caught, by card 22 (the reference-loop tests are the independent check).

---

## 9. What is missing for Phase 5

Written at the end of Phase 4; points 1, 6 and 7 were done in Phase 5 code A; point 5 and part of point 3 in Phase 5
code B. Still missing: two legs + funding (2), the closure limit of non-candle inputs (3) and fractional size (4).

**Status at the close of Phase 5 (2026-12-11).** The shortlist ended 4/4 "not evaluable": F6.2 (card 25), F4.3
(card 27) and F6.1 (card 28) "not run — N5 by design" (preflight counts below 30 round trips); F8.1 (card 26) run
once, "not evaluable (DSR ≤ 0.779, N = 32)" (22 round trips < 30); layers F7.3 / F7.2 (cards 29–30) "not run —
condition not met". See [`experiments/phase-5-summary.md`](../experiments/phase-5-summary.md). **Code C (two legs +
funding, point 2) is postponed:** it was not built in Phase 5 (card 28 did not run) and it is not in the next plan.
Fractional size (point 4) was not needed either (cards 29–30 did not run).

1. ~~**Several variants per experiment**~~ **Done** (Phase 5 code A, commits 93e4aa0 and d82e1df; tests f2306aa):
   `build_search_report` computes V (a), the effective N, the max of N random with N = the variants and the
   walk-forward optimism, with a walk-forward refit, purge ≥ 21 days and causal scaling (sections 3.2, 3.4). Protocol
   v1.1, 5.3.h asks for these with synthetic tests: `tests/test_search.py`, `tests/test_report.py`.
2. **Two legs (spot + perpetual) and funding** (F6.1 carry). Today: `NotImplementedError("perp legs and funding:
   Phase 5")` (`backtest._check_target`); the target position is already a dict of legs. It would need: a perp leg with
   `funding_mode="from_position"` at 1x (protocol 2.2); funding on mark price / execution on last (ASSUMED); the exit
   cost of the perp leg (protocol 2.1.d has no function on perpetuals); costs × 2 without doubling funding (2.3.a).
3. **Non-candle inputs** (funding, open interest, mark price). **Partly done** (Phase 5 code B): the guard
   `features.join_non_candle` (holdout check before the join, no filling) and its tests, and `daily_funding_signal`
   (section 5, section 3.6). **Still open:** nothing can force a rule to read them from `bars` and not from its
   closure (protocol v1.1, 1.2.c); documented, checked by reading the rule.
4. **Fractional size** (sizing overlays F7.x). Today: `NotImplementedError("fractional size not supported yet")`
   (`backtest._check_target`); definition B3 (non-binary random benchmark) is provisional until then.
5. ~~**One shared verdict function**~~ **Done** (Phase 5 code B): `src/verdict.py` with `verdict()`,
   `criteria_from_report`, `phase_label()` and `phase_label_inputs` (section 3.6); cards 22–24 keep their own labels.
6. ~~**Version stamp**~~ **Done** (commit d4ec5da): `PROTOCOL_VERSION = "1.1"` in `src/report.py`; every report
   stamped "protocol v1.1". Raised later to 1.2 (Phase 6, C18), 1.3 (Phase 7) and 2.0 (Phase 8, M2); the current value is at the top of
   this document.
7. ~~**No test covers the `n_variants > 1` error**~~ **Done** (commit f2306aa): `build_report(..., n_variants != 1)`
   raises `ValueError` pointing to `build_search_report`, tested.
8. Minor: `ProtocolReport.to_markdown` had no docstring (added in this branch).

---

## 10. How to run an experiment with it

1. Copy [`experiments/TEMPLATE.md`](../experiments/TEMPLATE.md) into a card and fill sections 1, 3, 4 and 5 (with 3b,
   5a, 5b, 5c), including the expected number of round trips and the counter it uses (protocol v1.1, 4.3.b, 5.2.e).
2. **Commit the card** (pre-registration) together with its row in
   [`experiments/trial-counter.md`](../experiments/trial-counter.md), status "planned". From then on the card is
   sealed (protocol v1.1, 8.1.c).
3. Write the notebook: the first code cell prints the start time and the last cell the end time with the notebook's
   own `now_utc()` (8.1.d); any non-candle input enters as an extra column of `bars`, checked with
   `assert_no_holdout(obj, require_dev=True)` (1.2.c).
4. **Commit the notebook without outputs** (the "pre-run commit", protocol v1.1, 8.1.b).
5. Run it **once**, top to bottom, on a fresh kernel:
   `.venv\Scripts\python.exe scripts/run_notebook.py notebooks/<NN>_<name>.ipynb`. The script uses the kernel
   `cql-venv` and runs its smoke test first (section 11); if the test fails, no cell runs and the file is not touched.
6. **Commit the notebook with its outputs** (the "run commit").
7. Fill sections 6–9 of the card, citing both commits and the start and end times printed by the notebook; update the
   counter row's status to "run (date)".
8. Guided reading of the outputs with the owner (CLAUDE.md, notebook cycle).
9. Independent review, then the pull request; the owner merges.

---

## 11. Running notebooks reproducibly

A notebook that pins numpy (as notebook 26 does: numpy 2.5.4, `requirements.txt`) must run on the `.venv`
interpreter. The default `python3` kernel can be the system Python: the first execution attempt of notebook 26 was
stopped by its numpy assertion under the system kernel (numpy 2.3.3), before any data was loaded (card 26, section 8
(a); R5 finding 2). Since Phase 6 M2 (decision C20) `scripts/run_notebook.py` always uses the kernel `cql-venv` and
checks it before running anything.

1. **Create the kernelspec `cql-venv`** once, pointing to the `.venv` interpreter (standard ipykernel command; it
   matches the kernelspec used for the notebook 26 run):

   ```
   .venv\Scripts\python.exe -m ipykernel install --user --name cql-venv --display-name "crypto-quant-lab .venv"
   ```

2. **Smoke test** (built into the script). Before the first cell, the script runs a short check in the same kernel:
   the kernel's Python must be `.venv\Scripts\python.exe`, and numpy and pandas must have the versions pinned in
   `requirements.txt` (read from the file). To run only this check:

   ```
   .venv\Scripts\python.exe scripts/run_notebook.py --smoke-only
   ```

   If the kernel does not exist or the check fails, the script stops with the reason: no cell runs and the notebook
   file is left byte for byte as it was.
3. **Run the notebook**:

   ```
   .venv\Scripts\python.exe scripts/run_notebook.py notebooks/<NN>_<name>.ipynb
   ```

   After the smoke test passes, the outputs and execution counts of every code cell are cleared, then every code
   cell runs in order on a new kernel and the outputs are written back into the same file. There is no limit on
   silence: a cell may work for hours without printing (R2 finding H1). The script waits in short steps, checks
   after each silent step that the kernel is still alive, and prints every 5 minutes (`--progress-s`) which cell is
   running and for how long. Each cell has a wall-clock limit, 12 hours by default
   (`--cell-timeout-hours 24` to change it). If the limit is reached, the kernel dies, the run is interrupted
   (Ctrl+C) or a cell raises, that cell gets an error output that says what happened (`CellTimeout`, `KernelDied`,
   `KeyboardInterrupt` or the cell's own error), the cells after it stay empty, the kernel is shut down and the
   script exits with code 1: no output of an earlier run is left next to new numbers. The notebook is read and written with `nbformat` (pinned in
   `requirements.txt`); `jupyter_client` comes with `ipykernel`. `jupyter` and `nbconvert` are not needed. The script
   can also be launched with another Python that has `nbformat` and `jupyter_client` (MEASURED 2026-12-15: the
   system Python passes `--smoke-only` too), because the cells always run on `cql-venv` and the smoke test checks it.

**Notebook 26** reproduces from commit `2663f2b` (code pinned at `ed45919`) with the kernel `cql-venv`. At HEAD its pin
assertion (`git diff ed45919 HEAD -- src/ tests/` empty) fails by design, because `tests/test_f81_ridge.py` gained the
post-run shape-change leak test (`ee72e16`; section 3.4). The notebook is not edited and is not re-executed.

**Sealed notebooks reproduce from their run commit, not from HEAD.** The run notebooks of the sealed cards (31–33, 35,
38) check, before any data, that `src/`, `tests/` and `requirements.txt` are those of the seal; the newer ones (35, 38)
also check that the card's sections 0–5 are those of the seal and that the governing documents have the sha256 written
in the card (`seal_check`). Any later commit that touches those files makes the checks fail at HEAD: that is on purpose, because the result belongs to the code it was
run with. To reproduce one, check out its run commit (for example in a separate `git worktree`); never edit the
notebook or the card to make it pass at HEAD. The launchers refuse to run a finished card again.

---

## 12. Intraday bars (Phase 6, M2)

The engine accepts `bar_size="4h"` or `"1h"` besides `"1d"` (the default; every 1d result is unchanged, only the
protocol stamp moves to v1.2 and `settings` gains `bar_size`). The decisions are C1–C20 of
[`experiments/intraday-code-decisions-f6.md`](../experiments/intraday-code-decisions-f6.md); no strategy runs here and
every test uses synthetic bars.

- **One row per calendar day (C1).** The position can change at every bar open, but the money is read once a day:
  the mark of day D is the first existing open of D (before the trades of that bar), or the last open before D if D
  has no bar. Daily row D runs from the mark of D to the mark of D + 1. `meta` counts `late_marks` (the first bar of
  the day is not at 00:00), `empty_days` and `end_mark_early`; `BacktestResult.bars` keeps the bar-level table.
- **Statistics on the daily rows (C9, C17).** Sharpe, DSR, number of observations, bootstrap (blocks of 20 days)
  and the in-sample cuts use the daily rows and calendar dates, as on 1d; the purge is at least
  max(21, `bars_to_days(label horizon)`) days.
- **Inputs.** `end` is a date ≤ 2025-11-30 (C2); incomplete bars raise and can be dropped with
  `intraday.drop_incomplete_bars` (C5); a bar with more hours than its declared size (4h bars declared as `"1h"`)
  raises too (R2 finding H5); missing bars are reported, not filled, and the position is held (C6).
- **Benchmarks (C7, C8).** Buy & hold and SMA(20) run on the native 1d bars (`daily_bars`) over the same daily dates;
  the random benchmark shuffles spells in bars. Position agreement with SMA(20) is "not applicable" intraday.
- **Causality (C10, C11).** `assert_causal` needs a check date off midnight and, with a cadence, a decision point;
  `intraday.cadence_decision_points` gives the 28h cadence by open time, anchored on Sunday 00:00. On intraday bars
  every rule **declares its decision points** (R2 finding H4): a cadence function or `intraday.EVERY_BAR` ("decides
  at every bar"); `assert_causal`, `search.run_search` (each `Variant.decision_points`) and `build_report`
  (`decision_points=`) raise a clear error without it. `build_report` on intraday bars runs `assert_causal` itself,
  on the C10 dates of the window `[start, end)` taken as one fold. On 1d nothing changes.
- **Funding (C12).** `features.bar_funding_signal` sums the 3 scheduled prints strictly before the bar's close
  (NaN if one is missing); `join_non_candle(..., bar_size)` joins at the exact bar time and warns with the counts of
  missing values (section 5).
- **Report extras (C15, C19).** A costs × 3 block (informative) and the largest fall inside a day; its peak and
  trough times are the opens where those values were measured, and the initial balance sits at the first open (R2
  finding H6).
- **Kill switch (C16).** Checked on the daily rows; the sale is at 00:00 of D + 2.
- **Verdict (C14).** The new `run_status` values "not run — data gate", "not run — cost gate" and "not run —
  condition not met" (like "not run — N5 by design") give the label "not evaluable".
- **F8.1 on 4h (M3, R2 finding H3; S9–S14 of `experiments/cards-decisions-f6.md`).** `f81_ridge.weekly_signal`
  stays 1d only (it raises on more than one bar per day). `make_ridge_rule(..., bar_size="4h")` and
  `make_benchmark_rule(..., bar_size="4h")` build the signal with
  `intraday.signal_at_decision_points(pred, intraday.cadence_decision_points(pred.index))`: Sunday 00:00 UTC and
  every 28 h after it, by open time; a missing decision bar makes no decision and the position is held. Windows
  and the label count existing bars (label h = 30 bars: horizon 31 bars = 6 days with `bars_to_days`; card 32 keeps
  the purge at 31 calendar days). `benchmark_oos(..., bar_size="4h")` passes the size to `search.run_search`; the
  variants and B1–B5 declare `decision_points=intraday.cadence_decision_points`. `bar_size="1h"` raises: its
  cadence is not fixed. At a fold start the stitched account switches to that fold's refitted rule, so the
  position can change at that open even if the bar before it is not a decision bar (as on 1d, where a fold can
  start on a weekday).
- **Preflight counts of cards 31–33 (M3).** `src/phase6_preflight.py` (section 3.7). On 4h, `n_active` and
  `nan_days` of `phase5_signals.preflight_counts` count **bars**, not days.

---

## 13. Two coins in one account (Phase 6, M5)

`src/pooled.py` runs BTC and ETH in one account for plan B (protocol v1.2, PC1–PC4; decisions U1–U21 of
[`experiments/pooling-decisions-f6.md`](../experiments/pooling-decisions-f6.md)). 1d bars only. Every function takes
`{"BTC": ..., "ETH": ...}`; BTC is always the first coin, whatever the order of the dict.

- **The account.** Each coin is a *sleeve*: 500 USDT that run alone through `backtest.run_positions`. `pool` adds the
  two balances of each day, and the daily returns come from that sum. Nothing is moved between sleeves.
  `pooled.PooledResult` has the format of a one-coin result, so `src/report.py` grades it with the same code. Example:
  sleeves of 550 and 440 are 990 USDT. Averaging the two returns instead would describe an account that is put back to
  half and half every day, which nobody traded.
- **A day missing in one coin.** Its sleeve keeps its position and repeats its last balance; the other coin goes on. The
  gain is booked when the next candle gives a price.
- **Effective round trips (`effective_round_trips`).** Every BTC round trip counts. An ETH round trip counts only if it
  shares no day with a BTC one; if one ends at the open where the other starts, they do not overlap. N5 reads this
  number; the report also shows the gross one.
- **One variant for both coins (`run_search`).** In each fold the winner is the variant with the best Sharpe of the
  *sum* in the training window. A variant that is refitted is fitted once per coin, on that coin's purged training bars.
- **Random benchmark (`shuffle_union`).** The days with at least one coin long form blocks. The blocks change places,
  with both coins inside, so the random accounts keep what the two coins do together. Shuffling each coin alone is
  shown as an informative line: it makes the random results too similar to each other.
- **The report (`build_pooled_report`).** Same arguments and output as `report.build_search_report`; both call
  `report._search_report`. `report.pooled` adds the round trips, the number of blocks, the informative random line and a
  table per coin. `verdict.criteria_from_report`, `verdict.verdict` and `verdict.phase_label` read it unchanged. For the
  label's numbers use `pooled.phase_label_inputs` (the one of `verdict` refuses a pooled report). For B1–B5 of F8.1 use
  `pooled.benchmark_oos`, then `f81_ridge.criterion_iv`.
- **Before a run (`preflight`, `preflight_f81`, `route`).** Gate (b) reads the effective round trips and gate (c) all the
  round trips of each coin. Both are always computed for every variant. A card that fails is "out of plan B": there is
  no redesign and no 1h version.

```python
from src import pooled, verdict

table = pooled.preflight({v.name: {c: v.rule(bars[c]) for c in bars} for v in variants}, "2020-01-01", "2025-11-30")
pooled.route(table)                                  # {"run_status": "run", "route": "M6", ...}
rep = pooled.build_pooled_report(bars, variants, test_periods, train_start="2018-01-01", seeds=[36, 136, 236, 336, 436],
                                 n_trials_after=n, counter_is_floor=True, sharpe_threshold=0.676)
inputs = pooled.phase_label_inputs(rep, bars, n_final=n_final)
```

Two identical coins give, bit by bit, the report of one coin with 1,000 USDT. Above 10,000 USDT per order they stop being
equal, because two orders of half the size pay a little less impact than one.

`scripts/time_pooled_report.py` estimates the run time of the three plan B reports on synthetic data.

---

## 14. Baskets of several markets (Phase 8, M2)

A second engine, for one account that holds several markets at once with weights between 0 and 1 (protocol v2.0, section 13;
decisions BK1–BK20 of [`experiments/phase-8-m2-decisions.md`](../experiments/phase-8-m2-decisions.md)). `src/backtest.py` and
`src/report.py` are still the ones for crypto. **A basket does not use `build_report` or `phase_label`**: it is graded by
`basket_grade.grade_basket`, which has its own label and verdict (PF9).

```python
# src/basket_data.py
@dataclass(frozen=True)
class BasketData:
    sessions: pd.DatetimeIndex
    closes: pd.DataFrame
    opens: pd.DataFrame
    cash: pd.Series
    close_sources: pd.DataFrame
    open_sources: pd.DataFrame

def load_basket_data(repo: Path, data: Path, first: str | pd.Timestamp) -> BasketData: ...

# src/basket.py
@dataclass(frozen=True)
class Account:
    balances: pd.Series
    returns: pd.Series
    excess: pd.Series
    paid: pd.Series
    drifted: pd.DataFrame
    costs: pd.Series

@dataclass(frozen=True)
class CappedWeights:
    weights: pd.DataFrame
    volatility: pd.Series
    factor: pd.Series

@dataclass(frozen=True)
class Count:
    change_months: int
    years: float
    enough: bool

def cash_returns(rate: pd.Series, sessions: pd.DatetimeIndex) -> pd.Series: ...
def trend_signal(closes: pd.DataFrame, cash: pd.Series, sessions: pd.DatetimeIndex,
                 first: str | pd.Period) -> pd.DataFrame: ...
def volatility_cap(closes: pd.DataFrame, cash: pd.Series, sessions: pd.DatetimeIndex,
                   held: pd.DataFrame) -> CappedWeights: ...
def count_changes(held: pd.DataFrame, graded: pd.DatetimeIndex) -> Count: ...
def run_account(closes: pd.DataFrame, opens: pd.DataFrame, cash: pd.Series, weights: pd.DataFrame,
                sessions: pd.DatetimeIndex, *, rate: float | None = None,
                fractions: pd.Series | None = None) -> Account: ...
def excess_sharpe(excess: pd.Series) -> float: ...
def worst_drawdown(account: Account) -> float: ...
def years_covered(graded: pd.DatetimeIndex) -> float: ...

# src/basket_grade.py
def grade_basket(closes: pd.DataFrame, opens: pd.DataFrame, cash: pd.Series, sessions: pd.DatetimeIndex,
                 held: pd.DataFrame, weights: pd.DataFrame, *, later: str | pd.Period, rate: float, n_trials: int,
                 other_n: tuple[int, ...], seed_pass: int, seed_interval: int, seed_range: int) -> Grade: ...
def label_and_verdict(m: Measured, *, n_trials: int) -> Label: ...
def label_not_run(count: bk.Count) -> Label: ...
def deflated(excess: pd.Series, n_trials: int) -> float: ...
def mean_without_best_year(excess: pd.Series, months: pd.DatetimeIndex) -> YearCheck: ...
def bootstrap_share(rule: pd.Series, basket: pd.Series, months: pd.DatetimeIndex, seed: int) -> float: ...
def equal_risk(rule: pd.Series, basket: pd.Series, cash: pd.Series) -> EqualRisk: ...
def alarm_dates(balances: pd.Series) -> list[pd.Timestamp]: ...
def monthly_returns(balances: pd.Series, months: pd.DatetimeIndex) -> np.ndarray: ...
def drawdown_range(returns: np.ndarray, seed: int) -> DrawdownRange: ...
def metrics_row(account: bk.Account, weights: pd.DataFrame, held: pd.DataFrame, seed: int) -> dict: ...
```

In the order of a run:

1. **`load_basket_data`** (BK14) is the only door to the audited prices. Before opening any table it checks, by sha256, the
   records of the audit against `experiments/sealed-files.json`, that the audit passed, the 14 audited files and the file of
   the rate. It returns adjusted closes, the adjusted opens of the first session of each graded month (the only ones that the
   audit resolved), the return of cash, and how many prices come from each source. The data folder has no default.
2. **`trend_signal`** says which markets are held each month: 12-month growth strictly above that of cash.
   **`volatility_cap`** turns that table into weights, with the cap of 10 % a year (PF10).
3. **`count_changes`** is the count before the run (PF8). It receives no price and returns no result. If it falls short, the
   card uses **`label_not_run`** and stops there: `grade_basket` does not decide this.
4. **`grade_basket`** runs the accounts of PF7 and measures everything that PF9 to PF11 ask for. **`label_and_verdict`** is
   PF9 alone. The other functions are its pieces. The result keeps what it was run with: the cost per side, the three seeds,
   the first and last graded month, and `weights_are_capped`, which says whether the weights received are those that
   `volatility_cap` gives for the same markets held. Other weights are accepted, so the card must check these values.

**`run_account`** is the account itself (PF4, PF5). At each monthly open the old holdings move to the open, cash earns its
interest, the cost is taken out, and what is left is split with the target weights. Inside the month nothing is traded and
the weights drift.

Limits:

- Long only, no debt, one trade a month at the open. Amounts in U.S. dollars. Development block only (up to 2025-11-30).
- The execution price is the open itself. Spread and slippage are inside the cost rate, which the card states (ASSUMED).
- Taxes, currency exchange and withholdings are not in the account (PF5).
- The two monthly rules inside (`trend_signal`, `volatility_cap`) are those of E1. The account accepts any weights.
- The 30 % alarm is reported and does not stop the account (PF10).
- `grade_basket` returns numbers, not a written report.
- The loader knows the seven funds of the audit and no other.

How it was verified, with invented data only: by hand; against a second, slower version that shares no code with it
(`tests/basket_ledger.py`, `tests/basket_rule.py`, `tests/basket_jury.py`); against the study of Phase 8 M0a
(`src/portfolio_bar.py`) where both rules are the same (BK18); and with errors planted on purpose (BK20). Tests:
[`tests/test_basket.py`](../tests/test_basket.py), [`tests/test_basket_rule.py`](../tests/test_basket_rule.py),
[`tests/test_basket_grade.py`](../tests/test_basket_grade.py) and [`tests/test_basket_data.py`](../tests/test_basket_data.py).
