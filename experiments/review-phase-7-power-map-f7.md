> Reviewed: Phase 7 M1 power map code, its tests and launcher, and the protocol v1.3 change (independent reviewer subagent R2, no prior context).
> Commit reviewed: 9d519679191e1c7403dd8c5891c502db392ae641 (branch feat/phase-7-m1-power-map).
> Date (UTC): 2026-12-21T20:09:33Z. The review below is reproduced unchanged.

# Review R2: Phase 7 M1 power map code (commit 9d519679191e1c7403dd8c5891c502db392ae641)

## Verdict
**Ready after changes.** I found nothing that would change P or the budget as the code stands. I derived the market by hand, the fast account, the grading and the summary, and each one agrees with the engine and the plan. Two medium problems should still be fixed before the pre-run commit:

1. **The tests that check the grading are too weak.** Seven deliberate mistakes in `grade_market`, each of which would change P, passed all 60 tests. One example: computing the percentile against random strategies run at costs ×2.
2. **The launcher does not record or check the Python environment when a run resumes.** A resumed run could quietly mix markets made with different numpy versions.

The rest are low-severity wording, defensive-check or template items.

I never computed, estimated or bounded P. I never drew or graded an S0–S4 market. I never used `--run` and never opened `data/`. My own checks used toy parameters or other seeds. For the reference inputs I looked only at quantities that carry no label. My temporary scripts lived in the scratchpad and are deleted. The repo tree is clean and HEAD has not changed.

## Findings

| # | Severity | File:line | What is wrong | Evidence | Smallest fix | Status |
|---|---|---|---|---|---|---|
| 1 | medium | `tests/test_power_map.py:178-204` (and the grading wiring at `src/power_map.py:483-507`) | The end-to-end tests use only toy markets whose percentile is exactly 100 or 0 and whose "mixed" is always False. So wrong wiring of the percentile or of "mixed" is not caught. | I applied these mutations one at a time in a temporary copy, and **all 60 tests still passed** for each: random strategies at costs ×2; percentile computed with `sr + 0.05`; percentile computed with the costs ×2 Sharpe; maxima over N−1 strategies; half the repetitions; "mixed" with the ×2 Sharpe; "mixed" with the ×2 final balance. I printed the four E2E cases: pct = 100, 100, 0, 100 and mixed = False in all four. | Add at least two toy end-to-end cases compared with `build_report`: one with a percentile strictly between 0 and 100 (for example a rule Sharpe around 0.6–1.0, N = 4, 40 reps), and one where "mixed" is True. | verified |
| 2 | medium | `scripts/run_power_map.py:137-145`, `:155`, `:196-197` | `run.json` and each part file store the commit and the spec but not the environment. `versions()` is written only by the process that runs `finish`. Resuming with another interpreter or another numpy/pandas could mix parts silently, and `results.json` would show only the last environment. NumPy does not promise that `Generator` streams (`standard_t`, `geometric`, `shuffle`) stay the same across versions. `requirements.txt` pins versions, but nothing checks them. | Code reading: the resume check compares only `commit` and `spec`; the parts carry only `commit`. | Write `versions()` into `run.json` and into every part. Refuse to resume or finish on any mismatch. Optionally, before starting, compare the installed numpy and pandas with the pins in `requirements.txt`. | verified |
| 3 | low | `src/power_map.py:501-502`; MP14 | Nothing tests that N = 65, 69 and 80 use the same integer seed. The row field `strategy_seed` always shows `mk.strategy_seed`, even when the seed actually used is a different one. | The mutation `seed=mk.strategy_seed + int(n)` survived all tests. | In a test, check that the maxima equal `max_of_n(fast_random_sharpes(..., seed=row["strategy_seed"]))` for each N. | verified |
| 4 | low | `src/power_map.py:227` | The first-day state probability is not tested directly. The long-series test (300 markets, 4 SE tolerance) cannot see it. | The mutation `rng.random() < 1 - cal.p` survived. It only matters when p ≠ 0.5 (S2 and S3, informative) and moves time in the market by roughly 0.4 points. | A toy test: over many draws, the share of `pos[0] == 1` is close to p. | verified |
| 5 | low | decisions MP9 (line 24); `src/power_map.py:507` | The near-tie rule adds a rejection that the plan's definition of "accepted" (plan section 4) does not contain. It is conservative and its probability is tiny, but it changes a plan rule rather than filling a gap. | Plan section 4 says "accepted = meets every numeric condition"; the code adds `and not near_tie`. | Say in MP9 that this is a deliberate conservative deviation from plan section 4. The count is already reported. | verified |
| 6 | low | decisions MP6 (line 17) | "It can only lower P" is not proven. The random strategies pay the same cost model, so higher costs lower both sides of the percentile comparison. The size is small: spread and impact are at most about 1.37 bps per side against the 10 bps fee (`src/costs.py:53`). | Derivation from `costs.py`. | Reword to: "lowers the true net Sharpe slightly; its effect on P is not measured". | verified (as unproven) |
| 7 | low | `experiments/TEMPLATE.md:48` | TC16 (update the template to v1.3) is not fully met. The line still says the holdout is "touched exactly once, at the end". That contradicts protocol v1.3 section 10, rule 8: the holdout is closed by default, only "indications" or "pass" opens it, and the window is fixed when the rule is frozen. | `grep` of the template; protocol lines 782-793. | Update that line and point it to rule 8. | verified |
| 8 | low | decisions MP16 (line 41); `tests/test_power_map.py:289-343` | MP16 says tests use "other parameters and other seeds". `test_calibration_equations` and `test_calibration_long_series` use the reference parameters, with root 31415 and no grading. That does not break "no S0–S4 market is evaluated", but it contradicts the wording. | Code reading. | Reword MP16: "toy markets, or the reference parameters with another seed for label-free checks only". | verified |
| 9 | low | `scripts/run_power_map.py:186-192`; `src/power_map.py:601-603` | `finish` does not check that a part's `scenario`, `market` and set of N match its file name and the spec. `summarize` uses `len(g)` as the denominator without checking that there are 2,000 unique markets. Today the file layout prevents a mistake, but a copied or renamed part would be accepted silently. | Code reading. | Assert those fields, and assert `markets == spec.n_markets` with unique market indices for each (scenario, N). | verified |
| 10 | low | `src/power_map.py:345-348` | The docstring mentions "the reference kernel of the prompt" and says u < 1e-6 "here". In fact u grows like 1/price inside a spell. It is harmless: the error is O(u³), and a toy with a 1000× fall inside spells matched the engine to 1e-14. The u² terms are below double precision, so no test can check them (the mutation of the coefficient 3 → 1 survived). | Toy runs and mutation. | Reword the docstring and say the u² terms cannot be tested. | verified |

## Question B: MP1–MP20

| MP | Status | Where |
|---|---|---|
| MP1 | met | `src/power_map.py:62-82`, `:254-268`; the engine's daily index runs 2020-01-01 → 2025-11-29, 2,160 rows (test line 370) |
| MP2 | met | `:141-201`; I re-derived the quadratic and its coefficients match `qa`/`qb`/`qc` (lines 170-172); residuals are checked to 1e-12 |
| MP3 | met | `:245-248` |
| MP4 | met | `:41`, `:250-251`, `:612`. My t₅ tail calculation gives about 0.39 floored days per 2,000 markets for each t₅ scenario, matching "about 0.4". That number has no test |
| MP5 | met | `:160-164`, `:220-234`. Exact: E[time in market] = p, and E[round trips] = p + (T−1)/C = 60, because the start is stationary and the lengths are memoryless |
| MP6 | met (wording, see #6) | `:324-332`; the engine runs in `backtest.run_positions` |
| MP7 | met | `:469-479`, `:486` |
| MP8 | met | `:305-418`; tests lines 123-173. On my extra toys (one spell of the whole window, one-day spells at both ends, prices from 9e-5 to 4e9, balances from below 1k to above 1e8, t₃ and floored days, 2,160 days) the largest differences were 2.5e-14 in Sharpe and 9e-16 in balance |
| MP9 | met (see #5) | `:439-446`, `:507` |
| MP10 | met | `:423-436`; `verdict.py:410-420` |
| MP11 | met | `:449-453`, `:480-487`, `:504`; launcher `:172`, `:177-180` |
| MP12 | met | `:112-118` |
| MP13 | met | `:165-167` |
| MP14 | met (no test for "same seed", see #3) | `:206-215`, `:501-502` |
| MP15 | met | `:490`, `:497-499`. Correct, because the label depends on pct only through "≥ 90" |
| MP16 | met (wording, see #8) | tests; launcher `TOY_TIME` (root 4242, scenario indices 90 and 91) |
| MP17 | met, except the environment (#2) | launcher `:67-76`, `:125-181` |
| MP18 | met | `:572-616`. The Wilson formula and the hand values check out; the budget edges are inclusive |
| MP19 | not verifiable in code | it is a statement for the report; `results.json` does not carry it (suggestion: add it) |
| MP20 | not verifiable in code | numbering of amendments only. It is consistent with the plan's "Speed" clause |

## Checked and found correct
- **A (plan against decisions):** the inputs (2,160 days, Sharpe 1.007, volatility 61 %, t₅, p = 0.5, 60 round trips, 10 bps per side, 2,000 × 1,000 repetitions, seed 20261221, N = 69, Wilson interval, budget table) all match plan section 4 and TC3, TC4 and TC9. I found no choice left open after results except the environment (#2).
- **C (invented market):** the noise has variance 1 and raw kurtosis 9. The floor works. The days line up: the target is decided at the bar before day d, the engine executes it on day d, and day d earns open[d+1]/open[d] − 1 with mean m1 or m0. The code also asserts this at `:473-474`. No off-by-one.
- **D (fast calculation):** I derived the engine's account from `long_flat.run_long_flat` and `close_at_end`: the buy notional min(E, E/(1+c(E))) with the cost taken at N, the leftover cash, the sale on a flat day, the forced exit charged on the last day, and one-day spells. `fast_accounts` reproduces each of them, and the cost parts are summed in the same order. Numerical precision is fine.
- **E (grading):** "accepted" equals rule 3 of D10 plus the near-tie rule. The comparisons have the right strictness (≥ 0.80, ≥ 90, > 0, opposite signs). Costs ×2 double every part. The DSR and the maximum use the same N. "Mixed" is measured against buy and hold at base costs. The best year comes from the base run.
- **F (random numbers):** each (scenario, market) has its own `SeedSequence` spawn key, with separate children for the market and for the strategies. The tests show that 1 process, 2 processes and an interrupted-then-resumed run give identical output.
- **G (summary):** Wilson and budget are correct. Skipped markets get exact labels, because the label at pct 100 is already "nothing" or "not evaluable".
- **H (launcher):** part files are written atomically. Commit and spec mismatches are refused. Progress prints counts only. Timing on one toy market: about 6 s with the S0 work and about 2 s with the work of one of S1–S4, about 100 MB per process, so 8 GB is plenty. The per-market times suggest several hours with one process, and less with 4.
- **I (tests):** these mutations were caught: forced-exit cost ignored, leftover-cash term dropped, ddof 0 in the fast Sharpe, near tie computed on one side only, floor not applied, best year taken from the ×2 run, part commit not checked, budget edge made strict, the cost k with 50 round trips, noise scale missing, DSR with N fixed at 69.
- **J (version change, commit 69586be):** `PROTOCOL_VERSION` is "1.3", the test compares it with the protocol header and with the template, and the template field was added. Only #7 remains open.

## What I could not check
- Anything about P, the labels or the acceptance on S0–S4 (forbidden).
- Whether NumPy 2.5.4 streams would differ under another version.
- A real multi-hour run on Windows with an interruption by Ctrl+C or sleep (I only read the code for that).
- MP19 and MP20, which are not code.

Suggestions outside the table: stop the laptop from sleeping during the run; keep `--out` out of a cloud-synced folder; copy `--expected-head` from the committed pre-run record, not from `git rev-parse HEAD`.

Relevant files:
- C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\src\power_map.py
- C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\scripts\run_power_map.py
- C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\tests\test_power_map.py
- C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\experiments\phase-7-m1-decisions.md
- C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\experiments\TEMPLATE.md

**Final verdict: request changes** (findings 1 and 2 before the pre-run commit; the low items are optional but cheap).
