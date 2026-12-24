# Phase 8, M0a: addendum 1 to the decisions

Status: fixed on 2026-12-23, after the independent review of commit `bc70517e0c4fd3cc27b92e2239c87d46547bd479` and before the
full run. `phase-8-m0a-decisions.md` is not edited. Where this addendum is more precise, it governs. Whoever decided these
points had seen the figures of the pilot declared there; each reason below rests on the protocol, on existing code or on
the text itself, not on those figures. P9 keeps its rule, its 5 % limit and its four no-skill worlds.

## A1. The tie of P9 is counted in whole worlds

The two forms are tied if `100 * abs(k_a - k_b) < n`, with k the accepted worlds of S3 and n its number of worlds, all
integers. A gap of exactly 1 percentage point is not a tie. The 5 % limit is also compared with integers:
`100 * k <= 5 * n`.

## A2. What N4 measures

In N4 the mean return cannot be predicted, but volatility can, and the volatility cap of P3 uses it. So "no timing skill"
holds there for the 12-month signal, not for the whole rule. N4 stays as it is and counts in P9 like the others: the
rule that will be graded on real data carries the same cap, so the bar must hold in a world like this. The results note
must say that a false pass in N4 can come from the cap and not from the signal.

## A3. Impossible daily returns

A price cannot fall by 100 % or more. Any daily asset return below -99 % is set to -99 % right after it is drawn, before
any other use. The number of asset-days changed is reported per world type.

## A4. Readings confirmed

| Point | Confirmed reading | Reason |
|---|---|---|
| O1 | Shift s moves the weights of month m to month m + s, s = 12, ..., 213 | It is the literal "moved in time" of P7.3 |
| O2 | Each month's cost travels with its weights | P7.3 fixes only the total, and it is respected |
| O3 | The best year is the block with the highest compounded return | Same as `report.sharpe_ex_best_year` |
| O4 | Entering from cash in the first graded month counts as a change | An entry takes a position from zero to non-zero (protocol, section 2) |
| O5 | The DSR uses V (b), the squared daily standard error | Protocol 5.3.e for a single variant |
| O6 | "Not mixed" follows protocol 8.4.b, for information only | Protocol 8.4.b |
| O7 | Time in the market is the share of months with any asset held; the mean total weight is reported next to it | The first alone hides partial exposure |
| O8 | No exit cost at the end, for strategy, basket and shifts alike; the cost is charged to the first day | P4 lists only changes of weight |
| O9 | The order of the draws, as programmed | It changes no distribution |
| O10 | Signs only in S worlds; volatility regimes only in N4 | Table of P2 |
| O11 | A strategy with an undefined Sharpe is not accepted. An undefined shift counts as "not below" the strategy | Both make acceptance harder. Their number is reported |
| O12 | Touching the alarm means a drawdown of 30 % or more | Literal |
| Percentile | Strictly below | Protocol, section 6 |

## A5. For the record

Form (b) is almost a subset of form (a), as the review points out. P9 therefore depends in practice on whether (a) stays
within 5 % in the four no-skill worlds. This was known before the run and changes nothing.
