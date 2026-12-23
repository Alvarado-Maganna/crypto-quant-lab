# Phase 8, M0a: decisions for the portfolio bar (synthetic data only)

Status: fixed on 2026-12-23, before the study's code exists and before its run. A small pilot with invented data was run
outside the repository to check that the design is feasible, so its author had seen approximate results. The
selection rule in P9 was written before the pilot and was not changed after it. The pilot's figures are published in
the results note. The study uses other seeds and its own code.

This study adds **0 trials** (protocol 5.1). It loads no price, return or funding series of a real market, gives no
verdict on any strategy, and is not evidence of an edge. It re-grades no card.

## Question

Which form of "beats its benchmark" should protocol v2.0 use for a basket of several markets? Today the label
"indications" requires "not mixed" (8.4.b) and never requires beating buy & hold.

## P1. Invented market

- 7 assets; months of 21 days, 252 days per year. 238 months: 12 of warm-up and 226 graded (about 18.8 years).
- All returns are **in excess of cash**. Cash earns 0 in excess terms.
- Annual volatility, ASSUMED: 18, 19, 23, 24, 7, 17, 18 %. Assets 1-4 are equity-like, 5 is a bond, 6 is gold, 7 is
  commodities.
- Correlations, ASSUMED: 0.75 among assets 1-4; -0.20 between each of 1-4 and 5; 0.10 between each of 1-4 and 6; 0.35
  between each of 1-4 and 7; 0.20 for 5-6; -0.15 for 5-7; 0.35 for 6-7.
- Daily noise: independent Student t with 5 degrees of freedom, scaled to variance 1, multiplied by the Cholesky factor.
- Drift of asset k in month m = annual Sharpe of that month x annual volatility / 252 per day.

## P2. Worlds

| World | Mean Sharpe per asset | Drift changes (amplitude) | Volatility regimes |
|---|---|---|---|
| N1 | 0.0 | none | no |
| N2 | 0.3 | none | no |
| N3 | 0.6 | none | no |
| N4 | 0.3 | none | yes |
| S1 | 0.3 | 0.3 | no |
| S2 | 0.3 | 0.5 | no |
| **S3 (reference)** | 0.3 | 0.7 | no |
| S4 | 0.3 | 1.0 | no |

- In N1-N4 past returns say nothing about future returns: the rule has **no timing skill**.
- In S1-S4 each asset's monthly Sharpe is 0.3 + amplitude or 0.3 - amplitude. The sign starts at random (1/2 each). Every
  month, with probability 1/18, it is drawn again (1/2 each). Assets are independent of each other in this.
- Volatility regimes (N4), common to all assets: a turbulent month multiplies the noise by 1.6 and a calm one by 0.7, both
  divided by sqrt(0.25 x 1.6^2 + 0.75 x 0.7^2). Turbulent to calm with probability 1/6, calm to turbulent with 1/18;
  first month turbulent with probability 1/4.

## P3. Rule under test (the draft of E1)

- At the end of each month an asset is held if the sum of its log(1 + return) over the last 12 months is above 0. It
  applies to the whole next month. Base weight 1/7 each; the rest is cash.
- Volatility cap: with the new weights, take the daily returns of the last 3 months, annualize their standard deviation
  (ddof 0) with sqrt(252), and multiply all weights by min(1, 10 % / that value). If it is 0, the factor is 1.
- Weights are constant within the month. No leverage, no shorts.

## P4. Costs

0.29 % of every absolute change of weight, charged on the first day of the month, first purchase included. The
"costs x 2" run doubles it. Drift of weights inside the month is ignored.

## P5. Benchmark

The same 7 assets at 1/7 each, always held, with the same cost rule. It is compared **at equal risk**: the basket mixed with
cash to match the strategy's volatility. A constant mix with cash does not change a Sharpe ratio of excess returns, so the
comparison at equal risk is the comparison of the two excess Sharpe ratios.

## P6. Minimum sample for a basket

At least 10 years and at least 30 **different months** in which some asset enters or leaves. Several changes in one month
count once. Volatility-cap changes do not count.

## P7. Conditions common to every form

1. P6 holds. 2. DSR >= 0.80 on daily excess returns, N = 13, with the repository's formulas (`src/metrics.py`).
3. Percentile >= 90 against random timing: the whole table of monthly weights is moved in time in a circle by 12, 13, ...,
T - 13 months (T = 226), keeping the assets together. All those shifts are used, so there is no seed. Every shift
pays the total cost of the original table. 4. Sharpe with costs x 2 > 0. 5. Mean daily return without the best year > 0: 18
blocks of 12 months from the first graded month; the last 10 months are left out of this check only.

## P8. Forms compared

- **(a)** excess Sharpe of the strategy > excess Sharpe of the basket.
- **(b)** the share of bootstrap samples in which that difference is > 0 is >= 80 %. Circular blocks of 3 months, 500
  samples, strategy and basket drawn with the same months.
- For information only: no comparison at all, and today's "not mixed".

## P9. How the form is chosen

- For each form, the **false-pass rate** is the share of worlds labelled "indications" in N1, N2, N3 and N4, each apart.
- Among (a) and (b), keep those with a false-pass rate <= 5 % (point estimate) in **all four**.
- Of those, choose the one that accepts more worlds of S3. If they differ by less than 1 percentage point, choose (b).
- If neither qualifies, nothing is chosen: stop, and the owner decides.
- No parameter of P1-P8 changes after the run.

## P10. Size and seeds

10,000 worlds for each of N1-N4 and 4,000 for each of S1-S4. Root seed 20261224; each world has its own stream from
`numpy.random.SeedSequence([20261224, world type, world index])`, types numbered 0-7 in the order of P2. The bootstrap uses
the world's own stream after the returns. Smoke runs use root seed 1 and are never reported as results.

## P11. Alarm table

Share of accounts that touch a drawdown of 30 % within 10 years of 252 days, daily steps, from the running peak, start
included. Annual volatility 8, 10, 12, 15 and 20 %; true Sharpe 0.3, 0.5 and 0.8; normal noise and t with 5 degrees of
freedom scaled to variance 1; 20,000 accounts per noise type, the same noise for every cell. Root seed [20261224, 100, noise
type]. It chooses nothing: it documents the pair "10 % volatility cap, 30 % alarm" already decided by the owner.

## P12. What is reported

Per world: number of worlds; acceptance under each form with its Wilson 95 % interval; share meeting each condition of P7;
mean Sharpe of strategy and basket; median and 5th percentile of P6 months; mean volatility; median worst drawdown of
both; mean share of time in the market. Then the mechanical result of P9, and P11. Tables only, no interpretation.
