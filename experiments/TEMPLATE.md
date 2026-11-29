# Experiment <ID>: <title>

<!--
Pre-registration template. Copy to experiments/<NN>_<short_name>.md.
Write sections 1, 3, 4 and 5 BEFORE writing any code or looking at any result.
Each section exists to block a specific researcher bias; the bias is named in the comment.
-->

## 0. Header

- **Experiment ID:** <NN>
- **Title:**
- **Date created:** YYYY-MM-DD
- **Status:** draft | pre-registered | running | done
- **Related notebook(s):** `notebooks/<NN>_....ipynb`
- **Branch / PR:**

## 1. Hypothesis and economic rationale

<!-- Blocks HARKing (Hypothesizing After the Results are Known): the claim is fixed before the data speaks. -->

- **Claim:** *Testable, with direction and rough magnitude. E.g. "Strategy X earns > 5 bps per trade net of costs out-of-sample."*
- **Why the edge would exist:** *"I believe X happens because of economic/behavioral reason Y." Who is on the other side of the trade, and why do they pay us?*

## 2. Pre-registration status

<!-- Blocks confirmation bias: results that were not predicted cannot confirm a prediction. -->

- **Sections 1 and 5 written before any code or results?** yes / no — date: YYYY-MM-DD
- *If no: write exactly "No prior hypotheses were recorded" and mark the experiment as **EXPLORATORY**
  (its results generate ideas; they cannot confirm anything).*

## 3. Data

<!-- Blocks data snooping: the out-of-sample window is fixed now, so it cannot be moved to where results look good. -->

- **Source / exchange / symbols / quote currency:**
- **Frequency and window (UTC):**
- **Known data issues** *(gaps, timestamp units, delistings / survivorship):*
- **In-sample:** YYYY-MM-DD → YYYY-MM-DD
- **Out-of-sample (final test):** YYYY-MM-DD → YYYY-MM-DD — *touched exactly once, at the end.*
- **Validation inside in-sample** *(walk-forward / purged CV with embargo, if anything is fitted):*

## 4. Method

<!-- Blocks parameter tuning after the fact: every knob is written down before the first run. -->

- **Rule:** *Entry, exit, and ALL parameters with their values.*
- **Timing:** *Signal computed at the close of bar t; executed at bar t+1 at <price: open / VWAP / ...>.*
- **Costs** *(mark each as measured or assumed, and give the source):*
  - Fees (maker/taker):
  - Spread:
  - Slippage:
  - Funding (perpetuals):
- **Sizing:** *Scheme and parameters (`src/sizing.py` if used).*
- **Benchmarks:** *Buy & hold, a simple model, and random selection (same costs, same period).*
- **Bias checks planned:** *Look-ahead test (recompute on truncated data), survivorship, Deflated Sharpe if many variants.*

## 5. Success and failure criteria

<!-- Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs, out-of-sample. -->

| Outcome | Criterion |
|---|---|
| **Supports** the hypothesis | *e.g. mean net return per trade ≥ X bps and beats every benchmark* |
| **Refutes** the hypothesis | *e.g. mean net return per trade ≤ 0 bps* |
| **Inconclusive** | *anything in between, or n < N trades* |

## 6. Variants log

<!-- Blocks hidden multiple testing. With n variants and no edge, P(at least one looks significant at 5%) = 1 − 0.95^n
     (n = 10 → 40%, n = 20 → 64%). Every variant counts, including failures and quick checks. -->

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Pre-registered version | | | |

## 7. Results

<!-- Blocks cherry-picking: every question gets a figure, a sample size, and an honest source label. -->

### Findings

| Question | Figure | n (observations or episodes) | Measured vs. assumed |
|---|---|---|---|
| | | | |

### In-sample

### Out-of-sample

- **Run on:** YYYY-MM-DD *(once)*

## 8. Deviations (post-inspection)

<!-- Blocks silent revisions: anything decided after seeing results is labeled, explained, and stays secondary.
     The pre-specified version remains the primary result. -->

| Change (post-inspection) | Reason | Effect on result |
|---|---|---|
| | | |

## 9. Conclusion

<!-- Blocks recency and narrative bias: the verdict is judged against section 5 only, not against how the results feel. -->

- **Verdict:** supported | refuted | inconclusive — *cite the section 5 criterion it meets.*
- **Key takeaways** *(max 5, each backed by a number):*
  1.
- **What would change my mind:**
- **Next step:**
