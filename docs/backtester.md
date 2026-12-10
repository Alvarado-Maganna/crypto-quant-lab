# The backtester

**Phase 4, M8 — 2026-12-10.** Design, verification and limits of the lab's own backtesting engine
(`src/backtest.py` + `src/report.py`). It follows [`docs/evaluation-protocol.md`](evaluation-protocol.md) v1.1.

Labels, as in protocol 9.b: **MEASURED** (out of a backtest or real data), **ASSUMED** (an input we chose),
**DERIVED** (calculated from other numbers). Line numbers (`file:line`) refer to the head of the branch that adds
this document.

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
[10. How to run an experiment with it](#10-how-to-run-an-experiment-with-it)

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

**Phase 4 scope** (what it can weigh today):

- Binance **BTC/USDT spot**, **1d** candles (one candle per UTC day);
- **long/flat**, position **0 or 1** (no fractions, no shorts, no leverage);
- **one fixed variant** per experiment (no search over parameters);
- the **development block** only (2017-08-17 → 2025-11-30, protocol 1.1); the seen block and the holdout are
  refused.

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
  `EXECUTION_TIMING = "next_open"` (`src/backtest.py:74`), not a parameter.
- **Data after the development block reach the rule.** Guard: `assert_no_holdout(bars, require_dev=True)` inside the
  engine before the rule is called (`src/backtest.py:125`); `end` after `DEV_END` raises (`src/backtest.py:137-138`);
  the rule receives `bars.loc[:end]` only (`src/backtest.py:205-206`).

---

## 3. Modules and public API

Signatures are copied from the code.

### 3.1 `src/backtest.py` (the engine)

```python
def run(bars, rule, start, end=DEV_END, *, initial=1_000.0, cost_scale=1.0) -> BacktestResult:
def run_positions(bars, target, start, end=DEV_END, *, initial=1_000.0, cost_scale=1.0) -> BacktestResult:
def daily_returns(result) -> pd.Series:
def assert_causal(rule, bars, check_dates) -> None:

@dataclass(frozen=True)
class BacktestResult:
    daily: pd.DataFrame
    trades: pd.DataFrame
    meta: dict
```

- `run`: calls `rule(bars.loc[:end])` and runs the signal it returns. `run_positions`: runs a target position you
  already have, as a dict of legs `{"spot": series}` with values 0 or 1.
- `BacktestResult.daily`: one row per active day (index = the 00:00 UTC open of the day); columns
  `target_position`, `executed_position`, `price`, `exit_price`, `cost_usdt`, `equity_usdt`.
- `BacktestResult.trades`: one row per side traded; columns `time`, `side`, `price`, `qty`, `notional_usdt`,
  `cost_usdt` and one `<part>_usdt` column per cost part.
- `BacktestResult.meta`: `start`, `end`, `initial`, `cost_scale`, `cost_model`, `timing`, `venue`, `order_type`,
  `n_days`, `gap_rows`, `gap_days`.
- `daily_returns`: the simple daily return of the equity (the first day against the initial equity).
- `assert_causal`: see section 5.

### 3.2 `src/report.py` (the protocol report)

```python
def build_report(bars, rule, start, end=backtest.DEV_END, *, seeds, n_trials_after, counter_is_floor,
                 n_variants=1, sharpe_threshold=None, dsr_threshold=0.95, percentile_threshold=95,
                 n_reps=1_000, initial=INITIAL_USDT, name="strategy", now=None) -> ProtocolReport:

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

    def to_markdown(self) -> str:

def plot_equity_drawdown(report: ProtocolReport):
```

- `build_report` runs the strategy, buy & hold, the fixed SMA(20) and the random benchmarks on the same window,
  at costs × 1 and × 2, and collects every number of the protocol. It gives margins and flags, never the verdict.
- `ProtocolReport.base` and `.x2` (costs × 1 and × 2) each hold the keys `results`, `rows`, `table`, `random`,
  `uncertainty`, `dsr`, `dsr_log`, `decomposition`, `margins`, `mixed`, `yearly`, `same_as_sma20`, `cost_scale`.
- `to_markdown()` writes the report as Markdown with fixed rows; `plot_equity_drawdown` draws the equity and
  drawdown paths (protocol 11, "Path plots").

Public helpers (each docstring cites its protocol section):

```python
def drawdown_stats(equity: pd.Series, initial: float) -> dict:
def recovery_text(stats: dict) -> str:
def round_trips(result: BacktestResult) -> pd.DataFrame:
def hit_rate(net_ret: pd.Series) -> float:
def percentile_below(value, sample) -> float:
def threshold_value(sample, percentile) -> float:
def random_exposures(exposure, *, n_strategies, n_reps, seed):
def annual_sharpe(result: BacktestResult) -> float:
def log_sharpe(result: BacktestResult) -> float:
def random_sharpes(bars, exposure, start, end, *, n_strategies, n_reps=1_000, seed, cost_scale=1.0):
def max_of_n(sharpes) -> np.ndarray:
def random_benchmark_row(rows) -> pd.Series:
def shuffle_blocks(position: pd.Series, rng, block: int = RANDOM_BLOCK) -> pd.Series:
def walk_forward_optimism(in_sample_sharpes, oos_sharpe) -> float:
def dsr_usdt_decomposition(mean_daily, sigma_daily, sharpe_se_daily, n_trials, sharpe_variance,
                           initial=INITIAL_USDT) -> dict:
def sharpe_margin_se(sharpe_value, threshold, se_annual) -> dict:
def probability_margin(value, threshold) -> float:
def is_mixed(sharpe_s, sharpe_b, balance_s, balance_b) -> bool:
def min_sample_check(n_test_days, n_round_trips) -> dict:
def test_days(result: BacktestResult) -> int:
def position_agreement(a: pd.Series, b: pd.Series) -> float:
def check_same_dates(results: dict) -> pd.DatetimeIndex:
def metrics_row(result: BacktestResult) -> dict:
def yearly_returns(result: BacktestResult) -> pd.Series:
def sharpe_uncertainty(result: BacktestResult, seeds) -> dict:
def dsr_block(result: BacktestResult, *, n_trials_after, counter_is_floor, log=False) -> dict:
```

### 3.3 What they call

| Module | What the engine and the report use |
|---|---|
| [`src/long_flat.py`](../src/long_flat.py) | `build_segments`, `run_long_flat`, `close_at_end`, `COST_PARTS` (the accounting, shared with notebooks 17–19); `sma_signal` (benchmark 2) and `shuffle_spells` (benchmarks 3 and 4) |
| [`src/costs.py`](../src/costs.py) | `per_side_parts` with `SPOT`, `TAKER` (fee + spread/impact per side); fees ASSUMED (`FEE_SOURCE`) |
| [`src/validation.py`](../src/validation.py) | `DEV_END`, `HoldoutViolation`, `assert_no_holdout` |
| [`src/metrics.py`](../src/metrics.py) | `annualize_sharpe`, `bootstrap_ci`, `cagr`, `calmar`, `deflated_sharpe`, `drawdown_series`, `expected_max_sharpe`, `moments`, `psr`, `sharpe`, `sharpe_standard_error`, `sortino` |

The engine does **not** re-implement the accounting: it validates inputs, enforces the data blocks and calls
`long_flat.py`.

---

## 4. Execution conventions

Copied from the module docstring of `src/backtest.py` (lines 10–31). Notebook citations use the 0-based cell index.

| Point | Convention | Source |
|---|---|---|
| Signal | Computed with data up to the close of day t | `src/long_flat.py:88-89` |
| Shift | Exposure of segment t = signal of t−1 (`timing="next_open"`) | `src/long_flat.py:97-98`, `:120` |
| Execution and valuation | Segment t: entry at open[t], exit / valuation at open[t+1]; trades happen at open[t] | `src/long_flat.py:115-116`, `:228`, `:281` |
| Account | Cash + quantity is simulated; qty = notional / price | `src/long_flat.py:239`, `:256`, `:281` |
| Costs | `costs.per_side_parts(notional, SPOT, TAKER)` per side, only when the exposure changes; notional = min(f·E, E/(1+c_guess)), c_guess taken at the notional f·E and the cost recomputed at the final notional | `src/long_flat.py:225-247`; `src/costs.py:150` |
| End | `close_at_end` sells the open position at the last exit price and pays that sale | `src/long_flat.py:338-343` |
| Capital and size | 1,000 USDT; f = 1 (100% of equity) | notebook 17, cell index 2, line 35 |
| Daily return | Simple, of the equity: equity_t / equity_{t−1} − 1 (same as notebook 19: equity / equity_start − 1) | notebook 17, cell index 12; notebook 19, cell index 6, line 9 |
| Window | `build_segments` drops the first and the last candle | `src/long_flat.py:122` |

Also:

- **Additional slippage = 0 (ASSUMED).** The only execution cost beyond the fee is the spread + impact of
  `src/costs.py`: MEASURED on one 45-minute window (2026-11-19 22:00–22:45 UTC, 270 snapshots) and ASSUMED constant
  over 2017–2025; snapshot impact is a lower bound of real slippage (`src/costs.py:47-56`, `:50`). Execution at the
  exact open is assumed.
- **Missing days are not filled.** A row spans until the next available open (`src/long_flat.py:112`).
  `meta["gap_rows"]` counts rows of `daily` that span more than one day; `meta["gap_days"]` counts calendar days
  missing inside the active window. A warning is emitted when `gap_rows > 0`.
- **Input checks, in this order**, on the bars exactly as they arrive (nothing is trimmed silently)
  (`_check_bars`, `src/backtest.py:116-132`):
  1. the index is a `pd.DatetimeIndex` (else `ValueError`);
  2. it is tz-aware UTC (else `ValueError`);
  3. `validation.assert_no_holdout(bars, require_dev=True)`: any row on or after `SEEN_START` (2025-12-01) raises
     `HoldoutViolation`;
  4. the columns open/high/low/close, a strictly increasing index and daily candles (every timestamp at 00:00 UTC),
     else `ValueError`.
- **`start` and `end` are dates at 00:00 UTC**; another time of day raises `ValueError` (`src/backtest.py:107-113`).
- **An `end` after `DEV_END` raises `HoldoutViolation`** (`src/backtest.py:135-139`).
- **The account starts in cash** on the first segment that starts at or after `start`; if the rule is already long
  at the close before `start`, it buys at the open of `start` and pays that entry.

---

## 5. Guards

- **Holdout guard inside the engine.** `assert_no_holdout(bars, require_dev=True)` runs in `_check_bars`
  (`src/backtest.py:125`) before the rule sees any data; every leg of a target position gets the same check
  before any alignment (`src/backtest.py:156`). `build_report` also checks the bars before calling the rule
  (`src/report.py:711`).
- **`assert_causal(rule, bars, check_dates)`** (`src/backtest.py:298-320`). For each date d it checks that
  `rule(bars.loc[:d]).loc[d]` equals `rule(bars).loc[d]`: the signal at d is the same whether or not the rule can see
  the candles after d. It refuses a date that is not a candle and the last candle (there both calls see the same data,
  so the check proves nothing).
  - **What it proves:** on the chosen dates, the rule does not use the future.
  - **Its limit:** it is checked **on chosen dates, not on all dates**. A rule that peeks only on other days passes.
    The notebooks of Phase 4 used 6–8 dates each, inside the window (section 7).
  - **Another limit:** `assert_causal` and `end` cut **only `bars`** (`rule(bars.loc[:d])`, `src/backtest.py:315`;
    `rule(bars.loc[:end])`, `src/backtest.py:205-206`). Anything captured in the rule's closure (e.g. a funding
    series the rule function reads from outside) is not cut.
- **Non-candle inputs as columns of `bars`** (protocol v1.1, 1.2.c). Extra columns are **accepted today**:
  `_check_bars` only checks that open/high/low/close are present (`src/backtest.py:126-128`), and `build_segments`
  reads only `open`, `close` and `low` (`src/long_flat.py:111-121`). So a funding or open-interest column aligned to
  the daily index is cut by `.loc[:d]` and `.loc[:end]` like the candles, and its rows go through the same holdout
  check on the index (`src/backtest.py:125`). The check is on timestamps, not on values: which funding print is known
  at the close of day t is the card's timestamp convention. No test uses an extra column yet.
- **Doors that are closed on purpose** (`NotImplementedError`):

  | Door | Message | Where |
  |---|---|---|
  | Perpetual legs and funding | `"perp legs and funding: Phase 5"` | `src/backtest.py:158` |
  | Fractional size (0 < position < 1) | `"fractional size not supported yet"` | `src/backtest.py:169` |
  | More than one variant in the report | `"n_variants > 1 (a search) needs V (a), effective N and the optimism: not in this report yet"` | `src/report.py:707` |

  A negative position (short) and a position above 1 (leverage) raise `ValueError` (`src/backtest.py:166-171`).

---

## 6. Tests

All tests use **synthetic data** (simulated prices; no file in `data/` is read). Counts are from
`python -m pytest --collect-only -q <file>` on this branch (MEASURED).

| File | Tests collected | What it checks |
|---|---|---|
| [`tests/test_backtest.py`](../tests/test_backtest.py) | 25 | Hand-computed balances with a flat 10 bps fee (`test_hand_cases`); future candles do not change past results (future-invariance); `assert_causal` passes for the SMA and fails for a rule that cheats; the signal is executed at the next open (delay) and a look-ahead rule loses when executed honestly; holdout rows and an `end` after `DEV_END` raise before the rule is called; the order of the input checks; missing days reported, not filled; invalid inputs, including the perp and fractional-size doors; output format |
| [`tests/test_backtest_reference.py`](../tests/test_backtest_reference.py) | 30 | A reference loop ("second cashier"), written day by day from the execution convention, that does not call `src/long_flat.py`; the engine must match it on GBM prices (seeds 1–5), with size-dependent costs, with `end` in the middle of the history, and with costs × 2 |
| [`tests/test_report.py`](../tests/test_report.py) | 47 | The report's definitions B1–B9 (drafts under v1.0, rules in v1.1) with HAND values: drawdown (B5), hit rate (B1), percentile and threshold value (B4), random row as medians (B2), block shuffle (B3), walk-forward optimism (B7), DSR in USDT, margins and "mixed", minimum sample (B8); the full report: every column, costs × 2, "not applicable" rows, "DSR ≤" text, same dates, warm-up, seeds, bars checked before the rule |

The `n_variants > 1` door of `build_report` has no test (`grep -c n_variants tests/test_report.py` gives 0).

---

## 7. Verification in Phase 4

This is a verdict on **the engine**, not on the strategies.

| Question | Answer | Evidence | Label | Limit |
|---|---|---|---|---|
| Does it reproduce known answers? | Yes | Card 22 (commit 1d5649f): outcome 1, 17/17 criteria (card 22, section 7 "Totals" and section 9). Buy & hold 20,753.56 USDT / Sharpe 0.884; F4.1 SMA(20) 4,149.00 / 0.782 / 127 round trips; notebook-18 window: SMA(20) 6,203.75 / 0.760 / 161, buy & hold 7,869.82 / 0.741; percentile 89.7 within [86.1, 92.5] (card 22, section 7, runs A, B and C) | MEASURED (range: DERIVED, 5 seeds ± 3σ, card 22, section 5a) | (a) The engine calls `long_flat.py`, the same code notebooks 17–19 used: the calibration tests the new layer (windows, guards, report), not the underlying accounting, which the reference-loop tests of M2 cover. (b) The percentile can only reproduce within a range (one generator served 12 lengths in notebook 18; card 22, section 5a) |
| Do the tests pass? | Yes | Full suite at PR #30 (code pinned at ccb66d9, cards 22–24, section 5c); every trio notebook asserted `git diff ccb66d9 -- src/ tests/ requirements.txt` empty (cards 22–24, section 7; `experiments/review-m5-m7-f4.md`, "Sealing"); re-run in this branch: 573 passed | MEASURED | Synthetic data only; written by the same author as the code (reviewed in M3–M4); spot, 1d, 0/1 only |
| Is the report complete? | Yes, for one fixed variant (it still stamps "protocol v1.0", section 9) | `experiments/review-m5-m7-f4.md`, "Copying" and "Mechanical verdicts": every figure of the cards matches the saved outputs; 4 benchmarks, costs × 2, 5 seeds, bootstrap with 0 NaN resamples | MEASURED (independent check) | V (a), effective N and walk-forward optimism are "not applicable" with one variant; `n_variants > 1` raises (`src/report.py:707`) |
| Can it say "inconclusive"? | Yes on synthetic data; never triggered on real data | `min_sample_check` (definition B8) with synthetic tests (M3; `test_min_sample_hand`); the notebooks' `verdict()` checks the minimum sample first (`experiments/review-m5-m7-f4.md`, "Notebook ↔ card fidelity") | MEASURED on synthetic data; on real data: not observed | Card 24 passed the minimum sample by 3 round trips (33 vs 30; card 24, section 7). The verdict is written by each notebook, not by the report (by design), so the rule is repeated in every notebook |
| No look-ahead, no holdout? | Yes | `assert_no_holdout(require_dev=True)` in the engine; `assert_causal` on 6–8 dates per notebook (cards 22–24, section 7); M2 tests | MEASURED | The engine guards bars and positions only; other inputs a rule reads inside its own function (funding, open interest) are not guarded by the engine (protocol v1.1, 1.2.c, puts that on the notebook) |

**Judgement:** ready only for single-fixed-variant spot 1d long/flat experiments. No Phase 5 shortlist experiment can
run on it today (section 9).

Nothing from the trio enters the Phase 5 shortlist or the holdout; every trio outcome is "not evidence of edge".

---

## 8. Limits

What the engine assumes or cannot see:

- **Execution at the exact open, no extra slippage** (ASSUMED): the fill is the open price plus the modelled
  spread + impact; additional slippage = 0.
- **Spread + impact**: MEASURED on one 45-minute window (2026-11-19 22:00–22:45 UTC, 270 snapshots) and ASSUMED
  constant over 2017–2025; snapshot impact is a lower bound of real slippage (`src/costs.py:47-56`, `:50`).
- **Taker on both sides** (ASSUMED fees: Binance VIP 0, no BNB discount, `costs.FEE_SOURCE`; protocol 2.1.b).
- **One coin, one venue**: BTC/USDT on Binance spot. No portfolio, no cross-exchange.
- **The Sharpe includes the days out of the market** (protocol v1.1, 3.1.g): a flat day counts as a return of 0.
- **Funding on mark price, execution on last price** is ASSUMED (protocol 2.2.d), to be checked against account
  statements in Phase 6; the engine does not run perpetuals yet.
- **Shared code**: the accounting is `long_flat.py`, the same code as notebooks 17–19, so a bug there would be
  reproduced, not caught, by card 22 (the reference-loop tests are the independent check).

---

## 9. What is missing for Phase 5

Not built here. In order:

1. **Several variants per experiment**: V (a), effective N, max of N random with N = the variants, walk-forward
   optimism. Needed by almost the whole shortlist (F4.3, F8.1, F6.1, F6.2; `docs/model-catalog.md`, "Phase 5
   shortlist"). Today: `NotImplementedError` in `build_report` (`src/report.py:707`). Protocol v1.1, 5.3.h: no such
   experiment runs until this exists with synthetic tests.
2. **Two legs (spot + perpetual) and funding** (F6.1 carry). Today: `NotImplementedError("perp legs and funding:
   Phase 5")` (`src/backtest.py:158`); the target position is already a dict of legs. It would need: a perp leg with
   `funding_mode="from_position"` at 1x (protocol 2.2); funding on mark price / execution on last (ASSUMED); the exit
   cost of the perp leg (protocol 2.1.d has no function on perpetuals); costs × 2 without doubling funding (2.3.a).
3. **Non-candle inputs** (funding, open interest, mark price): extra columns of `bars` are accepted today (section 5),
   but nothing enforces that a rule reads them from `bars` and not from its closure, and no test uses them
   (protocol v1.1, 1.2.c).
4. **Fractional size** (sizing overlays F7.x). Today: `NotImplementedError("fractional size not supported yet")`
   (`src/backtest.py:169`); definition B3 (non-binary random benchmark) is provisional until then.
5. **One shared verdict function** (today each notebook writes its own `verdict()`).
6. **Version stamp**: `src/report.py:836` stamps "protocol v1.0" on every report; fix in a code PR before the first
   v1.1 run.
7. **No test covers the `n_variants > 1` error** of `build_report` (`src/report.py:707`).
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
5. Run it **once**, top to bottom, on a fresh kernel: `python scripts/run_notebook.py notebooks/<NN>_<name>.ipynb`.
6. **Commit the notebook with its outputs** (the "run commit").
7. Fill sections 6–9 of the card, citing both commits and the start and end times printed by the notebook; update the
   counter row's status to "run (date)".
8. Guided reading of the outputs with the owner (CLAUDE.md, notebook cycle).
9. Independent review, then the pull request; the owner merges.
