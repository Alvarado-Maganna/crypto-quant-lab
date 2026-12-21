# Phase 7, M1: power map decisions

> Version 1.1, 2026-12-21 (1.0 is the text reviewed by R2; the last section says what changed). It fills what `experiments/phase-7-plan.md`, section 4, leaves open. Written and committed **before P is computed** and before the code of the map. No threshold, label rule or input value of the plan changes. Reviewer R2 reads this file together with the code. A change that comes out of R2 is written here, with its reason, before the pre-run commit; after that commit this file is not edited.
>
> **What was known when it was written:** the plan (its section 2 lists the hand calculations of R1) and the code of the engine. The fast calculation of MP8 was tried on toy markets, comparing only Sharpe ratios and balances with the engine, and timing it. The calibration of MP2 was checked with long simulated series, looking only at Sharpe, volatility and time in the market. No DSR, percentile, label or acceptance was computed for any simulated market.

## Market

| # | Topic | Decision |
|---|---|---|
| MP1 | Days | Daily bars, `start` = 2020-01-01, `end` = 2025-11-30: 2,160 daily returns, labelled 2020-01-01 to 2025-11-29. The dates are only a calendar: every price is invented. The open of each day is the price; the close of a day equals the next open |
| MP2 | Calibration | T = 2,160; p = time in the market; S = 0.61 / √365; μ = 1.007 × 0.61 / 365; cost c = 0.0010 per side; k = 2 × 60 × c / T (mean daily cost). The daily mean is m1 on the days in the market and m0 on the others, and σ is the standard deviation of the noise, the same every day. They solve: p·m1 + (1 − p)·m0 = μ; σ² + p(1 − p)(m1 − m0)² = S²; and (p·m1 − k) / √(p(σ² + m1²) − (p·m1)²) × √365 = 1.5. So buy and hold has a true Sharpe of 1.007 and a volatility of 61 % before its two sides of costs, and the rule a true net Sharpe of 1.5 |
| MP3 | Noise | σ × t₅ / √(5/3), independent every day. Normal tails: σ × a standard normal |
| MP4 | Daily loss floor | A simple daily return below −99 % is set to −99 %, because a spot price cannot fall below zero. With t₅ tails and these numbers, about 0.4 such days are expected in 2,000 markets (DERIVED). The count is reported. This is the only change to the drawn returns |
| MP5 | Time in the market | The position is a two-state chain. It starts in the market with probability p; spell lengths are geometric (at least 1 day) with means p·C and (1 − p)·C, where C = (T − 1) / (60 − p). This gives p on average and 60 round trips on average, the forced exit included. The position is drawn before the returns |
| MP6 | Costs charged | The engine's own model: 10 bps of fee per side plus its spread and impact, which grow with the balance. MP2 uses only the 10 bps of the plan, so the true net Sharpe is a hair below 1.5 when the balance is large. Buy and hold and the random strategies pay the same model, so the direction of its effect on P is not known; it is not measured |

## Grading

| # | Topic | Decision |
|---|---|---|
| MP7 | Engine first | The strategy (costs ×1 and ×2) and buy and hold run in `src/backtest.py`. DSR, "mixed", Sharpe without the best year and N5 come from the functions of `src/report.py`. Nothing of this is rewritten |
| MP8 | The only fast part | The Sharpe ratios of the N random strategies. Paths come from the same generator calls, in the same order, as `report.random_exposures`, so they are the same paths. The account is computed spell by spell for many paths at once. **Tolerance against `report.random_sharpes`: 1e-6 in annual Sharpe and 1e-9 relative in the final balance.** A committed test checks it before P |
| MP9 | Near ties | If moving every maximum by 1e-6 would change whether the percentile reaches 90, the maxima of that market are computed again with the engine itself (`report.random_sharpes`, same seed, so the same paths), and that percentile decides. The number of such markets is reported. So "accepted" is always the definition of the plan |
| MP10 | Accepted | `phase_label()` itself decides, with N = 69. It needs a verdict, so it receives one built with a single placeholder criterion that **fails**: rule 2 ("pass") is then impossible and the label is "indications" exactly when every numeric condition of rule 3 holds. Accepted = label "indications". N5 not met → "not evaluable" → not accepted |
| MP11 | Errors | Any error or NaN stops the run. It is never counted as a rejection |

## Scenarios and random numbers

| # | Topic | Decision |
|---|---|---|
| MP12 | Scenarios | **S0 reference** (gives P): p = 50 %, t₅, N = 69. On the same markets, informative: N = 65 and N = 80. Informative, N = 69: **S1 no edge**, **S2** p = 25 %, **S3** p = 75 %, **S4** normal tails. 2,000 markets each and 1,000 repetitions of the maximum |
| MP13 | "No edge" | m1 = m0 = μ and σ = S: entries at random, with no information. Its true Sharpe is not zero, because the market itself rises; it is what holding the market half the time gives, minus costs |
| MP14 | Seeds | Root 20261221. Scenario s and market i use `SeedSequence(20261221, spawn_key=(s, i))`, split in two: one stream for the market, one integer seed for the random strategies. A scenario or market never changes the numbers of another. N = 65, 69 and 80 use the same integer seed |
| MP15 | Skipping work | In S1–S4, if the label with the best possible percentile (100) is not "indications", the random strategies are not simulated. The answer is the same. S0 simulates all of them, so that every condition can be tabulated |

## Run

| # | Topic | Decision |
|---|---|---|
| MP16 | No P before its time | Tests and timing use toy markets with other parameters and other seeds, and timing prints only seconds. One exception: the calibration of MP2 and MP5 is checked with the reference inputs and another seed, without any DSR, percentile, label or acceptance. No test, script or person evaluates a market of S0–S4 before the pre-run commit |
| MP17 | Single run | A launcher checks a clean tree and the expected commit, checks that Python packages match `requirements.txt`, runs the five scenarios and prints only how many markets are done. At the end it prints the path of the results, not P. The speed of the count in S1–S4 depends on MP15 and is not interpreted. If the machine stops, it continues with the markets that are missing; the intermediate files are not opened. It refuses to continue with another commit, specification, Python, numpy or pandas. Every launch is logged with its UTC time. As every market has its own seed, the result is the same |
| MP18 | Output | P = accepted / 2,000 with its 95 % Wilson interval (z = 1.959964), the budget of plan section 4, a table with the pass rate of each condition, the informative scenarios, and the counts of MP4 and MP9. An interval that touches 20 % or 50 % at an end contains it, so the smaller budget applies |
| MP19 | Limits, declared | One rule without a search; daily positions, while the range card uses 4h bars; constant volatility, no skew, no memory in the returns. P describes this invented market, not BTC. The results file carries this text |
| MP20 | Amendment numbers | M0b is amendment 1, as the plan says. If an amendment were needed before P, it would be number 1 and M0b number 2 |

## Review R2 and what changed in 1.1

`experiments/review-phase-7-power-map-f7.md` (10 findings: 0 high, 2 medium, 8 low; all accepted). P had not been computed.

- 1, 3, 4: more tests of the grading, the seeds and the first day. No decision changes.
- 2: the environment is recorded and checked (MP17).
- 5: accepted with another fix. R2 proposed to declare the rejection of near ties as a deviation from the plan; instead, the engine decides them and there is no deviation (MP9).
- 6: the claim about the direction of the effect on P is withdrawn (MP6).
- 7: the holdout line of `experiments/TEMPLATE.md` follows protocol section 10, rule 8.
- 8: the exception for the calibration is written (MP16).
- 9, 10: checks of the part files and a docstring. No decision changes.
- Own additions: what the launcher prints and logs (MP17), and the limits inside the results file (MP19).
