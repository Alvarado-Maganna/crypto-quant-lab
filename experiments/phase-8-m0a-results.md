# Phase 8, M0a: results of the portfolio bar study

Synthetic data only: 0 trials, no verdict on any strategy, not evidence of an edge in any market. Decisions:
`phase-8-m0a-decisions.md` and `phase-8-m0a-decisions-addendum-1.md`. Outputs: `phase-8-m0a-portfolio-bar/`. One run, pre-run
commit `e0c3541b131228b10a451118c5f6baa380741081`, 2026-12-23 20:56:08 to 21:16:40 UTC, 56,000 worlds.

## Result of P9 (mechanical)

**Form (a) is chosen: the strategy's excess Sharpe ratio must be above that of its basket.** Both forms stay within 5 % in
the four no-skill worlds, and (a) accepts more worlds of S3, by 8.35 percentage points.

Share of worlds labelled "indications", in %, with the Wilson 95 % interval:

| World | (a) | (b) | No comparison (info) | Today's "not mixed" (info) |
|---|---|---|---|---|
| N1, no skill, Sharpe 0 | 0.17 [0.11, 0.27] | 0.13 [0.08, 0.22] | 0.20 | 0.08 |
| N2, no skill, 0.3 | 2.47 [2.18, 2.79] | 0.52 [0.40, 0.68] | 3.42 | 1.06 |
| N3, no skill, 0.6 | 4.74 [4.34, 5.17] | 0.70 [0.55, 0.88] | 8.75 | 4.05 |
| N4, no skill, volatility regimes | 4.52 [4.13, 4.94] | 1.41 [1.20, 1.66] | 5.65 | 1.38 |
| S1, amplitude 0.3 | 5.47 [4.81, 6.22] | 1.73 [1.37, 2.18] | 6.75 | 1.57 |
| S2, amplitude 0.5 | 15.38 [14.29, 16.53] | 8.28 [7.46, 9.17] | 16.83 | 3.43 |
| **S3, amplitude 0.7 (reference)** | **40.42 [38.91, 41.95]** | 32.07 [30.65, 33.54] | 41.17 | 11.92 |
| S4, amplitude 1.0 | 83.15 [81.96, 84.28] | 82.78 [81.57, 83.91] | 83.15 | 63.85 |

## What it says

- The bar recognizes 40 % of the strategies of the reference world, whose mean Sharpe is 0.58 against 0.43 for the basket. Today's
  form recognizes 12 %.
- **"Nothing" will say little.** With skill like that of S3, about 6 of 10 good strategies are missed; with less skill (S1), almost
  all of them.
- Without skill the rule trails its basket: 0.29 against 0.43 in N2, 0.70 against 0.86 in N3. Leaving markets that rise costs.
- The minimum sample of 30 different months never binds: its 5th percentile is between 90 and 112.
- In S3 the median worst drawdown is 17.6 % for the strategy and 34.6 % for the basket, which carries more risk (volatility
  7.7 % against 12.6 %).

## Limits

- **The margin of (a) is thin.** P9 uses the point estimate: 4.74 % in N3. The upper end of its interval is 5.17 %. Form (b) was
  stricter and would have missed more good strategies.
- **N4.** A false pass there can come from the volatility cap and not from the signal (addendum 1, A2).
- The study used N = 13 for the DSR. The counter of the sealed list takes E1 to 15, so the real bar is slightly stricter than
  the one measured: fewer false passes and fewer good strategies recognized.
- Note added later on 2026-12-23, after the review of protocol v2.0: the sealed list finally takes E1 to 19, with costs of
  0.34 % per side and one more condition, beating the basket from 2013 on. The three make the real bar stricter than the
  one measured here
  (for the comparison with the basket, almost surely: the rule trades more than its basket).
- Volatilities, correlations, drift changes and costs are assumed. Real markets can behave differently.
- The false-pass rate is that of **one** attempt with a fixed rule. Trying several and keeping the best would raise it.

## Alarm (P11)

Share of healthy accounts that touch a drawdown of 30 % within 10 years, in %, normal noise. With Student t noise every cell
changes by less than 0.6 points.

| Volatility | Sharpe 0.3 | Sharpe 0.5 | Sharpe 0.8 |
|---|---|---|---|
| 8 % | 11.59 | 4.40 | 0.78 |
| **10 %** | **26.09** | **13.29** | **3.72** |
| 12 % | 43.05 | 26.73 | 10.51 |
| 15 % | 67.06 | 50.01 | 27.26 |
| 20 % | 90.98 | 81.90 | 62.52 |

## Two details fixed before the run

Not in the table of addendum 1, confirmed by the owner before the run (second review, L3): a tie between two best years goes to
the earliest block; a bootstrap sample with sigma 0 counts as "not > 0". No undefined Sharpe ratio appeared and no return needed the
-99 % floor.

## The pilot declared in the decisions

Run outside the repository before the decisions were committed: 1,000 worlds per type, other seeds, other code. In %:

| World | (a) | (b) | No comparison | "Not mixed" |
|---|---|---|---|---|
| N1 | 0.1 | 0.0 | 0.1 | 0.0 |
| N2 | 3.7 | 0.7 | 5.7 | 2.1 |
| N3 | 5.2 | 0.8 | 9.6 | 4.4 |
| N4 | 3.8 | 0.9 | 5.2 | 1.6 |
| S1 | 6.1 | 2.1 | 7.2 | 1.4 |
| S2 | 15.7 | 7.3 | 16.8 | 3.1 |
| S3 | 37.8 | 30.6 | 39.0 | 12.6 |
| S4 | 84.7 | 84.3 | 84.7 | 62.8 |

In the pilot, (a) was above 5 % in N3; in the study it is below. P9 was written before the pilot and was not changed.
