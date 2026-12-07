Follows docs/evaluation-protocol.md v1.0 — complete its checklist.
# Experiment <ID>: <title>

<!--
Pre-registration template. Copy to experiments/<NN>_<short_name>.md.
Write sections 1, 3, 4 and 5 BEFORE writing any code or looking at any result.
Each section starts with the researcher bias it blocks; keep those lines when you copy the template.
-->

## 0. Header

- **Experiment ID:** <NN>
- **Title:**
- **Date created:** YYYY-MM-DD
- **Status:** draft | pre-registered | running | done | abandoned *(abandoned experiments are still logged, with the reason)*
- **Related notebook(s):** `notebooks/<NN>_....ipynb`
- **Branch / PR:**

## 1. Hypothesis and economic rationale

> *Blocks HARKing (Hypothesizing After the Results are Known): the claim is fixed before the data speaks.*

- **Claim:** *Testable, with direction and rough magnitude. E.g. "Strategy X earns > 5 bps per trade net of costs out-of-sample."*
- **Why the edge would exist:** *"I believe X happens because of economic/behavioral reason Y." Who is on the other side of the trade, and why do they pay us?*

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3, 4 and 5 written before any code or results?** yes / no — date: YYYY-MM-DD
- *If no: write exactly "No prior hypotheses were recorded" and mark the experiment as **EXPLORATORY**
  (its results generate ideas; they cannot confirm anything).*

## 3. Data

> *Blocks data snooping: the out-of-sample window is fixed now, so it cannot be moved to where results look good.*

- **Source / exchange / symbols / quote currency:** *(e.g. Binance spot BTC/USDT; state if USDT is treated as USD)*
- **Frequency and window (UTC):**
- **Known data issues** *(gaps, timestamp units, delistings / survivorship):*
- **In-sample:** YYYY-MM-DD → YYYY-MM-DD
- **Out-of-sample (final test = the holdout, protocol section 10):** YYYY-MM-DD → YYYY-MM-DD — *touched exactly once, at the end.*
- **Validation inside in-sample** *(if anything is fitted: walk-forward / purged CV; label horizon in bars and embargo length):*

## 4. Method

> *Blocks tuning after the fact: every parameter is written down before the first run.*

- **Rule:** *Entry, exit, and ALL parameters with their values.*
- **Timing:** *Signal computed at the close of bar t; executed at the open of bar t+1 (protocol 2.1.e).*
- **Costs** *(mark each as measured or assumed, and give the source):*
  - Fees (maker/taker):
  - Spread:
  - Slippage:
  - Funding (perpetuals; interval and sign: who pays whom):
- **Sizing:** *Scheme and parameters (`src/sizing.py` if used).*
- **Risk controls:** *Max drawdown limit and kill-switch rule (what stops the strategy, and when).*
- **Benchmarks:** *Buy & hold, fixed SMA(20), random with the same exposure, and max of N random (protocol section 6; same costs, same days).*
- **Bias checks planned:** *Look-ahead test (recompute on truncated data), survivorship, Deflated Sharpe (always; N = cumulative counter after this experiment).*

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample.*

| Outcome | Criterion |
|---|---|
| **Confirms** the hypothesis | *e.g. lower bound of the 95% CI of net return per trade > 0 bps, beats every benchmark, and Deflated Sharpe > 0.95 (always; N = cumulative counter after this experiment)* |
| **Refutes** the hypothesis | *e.g. upper bound of the 95% CI of net return per trade < X bps, or mean ≤ 0 bps* |
| **Inconclusive** | *anything in between, or fewer than N trades* |

## 5b. Trials

> *Blocks selection bias: the best of N tries looks good even with no edge. Count the tries BEFORE running, and keep
> counting across experiments that reuse the same data (the Deflated Sharpe Ratio needs this N).*

- **Written on:** YYYY-MM-DD *(before running)*
- **N (this experiment) and the variants tested:** *e.g. N = 12: SMA lengths 5, 10, ..., 200.*
- **Selection criterion:** *how the winner is picked, e.g. "highest net Sharpe on the common window".*
- **Cumulative counter before:** *trials on this dataset before this experiment (write "≥" if it is a floor).*
- **Cumulative counter after:** *before + N; this is the N of the DSR. If it is a floor ("≥"), the DSR is an upper bound.*
- **Cumulative trials on the SAME dataset** *(every earlier test on these data counts, including inherited ones;
  "N unknown" is allowed but must be written):*

| Experiment | Dataset (exchange, symbol, frequency) | Dates (UTC) | Variants (N) | Cumulative N |
|---|---|---|---|---|
| | | | | |

## 6. Variants log

> *Blocks hidden multiple testing. With n independent variants and no edge, P(at least one looks significant at 5%) = 1 − 0.95^n
> (n = 10 → 40%, n = 20 → 64%). Correlated variants inflate this less, but every variant still counts, including failures and quick checks.*

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Pre-registered version | | | |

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

- **Run on:** YYYY-MM-DD *(once)*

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

> *Blocks silent revisions: anything decided after seeing results is labeled, explained, and stays secondary.
> The pre-specified version remains the primary result.*

| Change (post-inspection) | Reason | Effect on result |
|---|---|---|
| | | |

## 9. Conclusion

> *Blocks recency and narrative bias: the verdict is judged against section 5 only, not against how the results feel.*

- **Verdict:** confirmed | refuted | inconclusive — *cite the section 5 criterion it meets.*
- **Multiple testing:** *n variants from section 6, and how it was accounted for (e.g. Deflated Sharpe = ...).*
- **Key takeaways** *(max 5, each backed by a number):*
  1.
- **What would change my mind:**
- **Next step:**
