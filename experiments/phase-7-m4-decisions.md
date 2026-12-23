# Phase 7, M4 decisions: volatility targeting on invented prices

> Version 1.0, 2026-12-22. Written and committed **before** the code and before the run. Plan: TC11 and TC12 of
> `experiments/phase-7-plan.md`; synthetic-data rule: protocol v1.3, section 5.1. **Adds 0 trials**, gets no verdict and
> no phase label, and is not evidence about BTC. No price file is read.

## Question

Holding less BTC when it moves a lot, and more (never above 1x) when it is calm: how much does the worst fall shrink,
what does it cost, and is that more than what you get by simply holding less all the time?

## What was already known

- Notebook 11 (random entries, resampled real returns, target taken from the full sample) saw a drawdown about 0.65
  points smaller with volatility streaks and 0.42 points larger without them. It fixed the size only at the entry.
- By construction, holding less makes falls smaller. A smaller fall than buy and hold proves nothing by itself: VT8.
- By construction, the dial should do nothing useful in a market of constant volatility: VT3 is the control.
- While writing the code, only properties of the markets were looked at (volatility, kurtosis, memory), with toy seed
  4242. No result of any rule was displayed.

## Decisions

| # | Topic | Fixed rule |
|---|---|---|
| VT1 | Size | 2,000 invented markets of each kind, 2,160 days each (the length of the out-of-sample window), daily steps, seed 20261223. 500 days of burn-in and 90 days of warm-up come before the account opens |
| VT2 | Common figures | Annual volatility 61 % and annual Sharpe of buy and hold 1.007 (plan, section 4, from card 33's buy and hold, 2020-01-01 to 2025-11-30). The other two figures of the repository, 69.4 % and 68.6 %, cover 2017 to 2025; 61 % is used because it belongs to the same window as the Sharpe and to M1 and M2 |
| VT3 | Market "steady" (control) | Constant volatility and constant mean |
| VT4 | Market "storms_flat" | Calm and storm: GARCH(1,1) with alpha 0.097407 and beta 0.874306 (half-life 24.2 days; notebook 16, last monthly fit, 2,997 of the 3,027 days of the development block, so nearly but not exactly a whole-window figure). The mean return is the **same** in calm and in storm |
| VT5 | Market "storms_paid" | The same storms, but the mean return grows in proportion to the variance: storms pay for their risk. Nobody here knows which of the two real BTC looks like, so both are run |
| VT6 | Tails | Student t with 6.7 degrees of freedom, DERIVED so that the theoretical excess kurtosis is 15.5 (card 15) with that alpha and beta. No skew. The three markets of one index share the same noise |
| VT7 | The dial ("main") | Weight = min(1, 40 % / sigma), sigma = annualized standard deviation of the last 30 daily returns known at the decision. Decided once a day; it trades only when the weight held is 5 points or more away from the target. 40 % is a round number below 61 % (ASSUMED), 30 days is the window of notebook 11, the band is ASSUMED. None was chosen by looking at a result |
| VT8 | The twin | Holds all the time the average size that the dial held in that same market and at that cost, with the same band. It knows that average only afterwards: it is a measuring stick, not a strategy |
| VT9 | Informative versions | Target 20 %; window 90 days; trading every day (band 0.1 points). They never replace "main", even if they look better |
| VT10 | Reading rule | At costs x1, the dial **helps** if, in **both** storm markets, its worst fall is on average at least 2 points smaller than its twin's and the 95 % interval stays above 0. If the control shows 2 points or more in either direction, that is reported as a warning. Whatever comes out, nothing goes to real data in this phase |
| VT11 | Costs | Spot, 0.10 % per side on the part that changes; x0, x1 and x2. Buy and hold and the final sale pay too. A resize is not a round trip; resizes are counted apart. The 0.1 % threshold of the protocol never applies: no weight gets near zero |
| VT12 | Run | One run, from a clean commit: `scripts/run_vol_target.py`. It refuses to run twice. If it is interrupted before saving `results.json`, the same commit is run again. An error found after the run needs a failing test; both results are reported. The example chart is market 0 of "storms_flat", fixed here; it is an illustration |
| VT13 | Reported | Worst fall (daily, median and 95th percentile), final balance (median, mean, 5th percentile), Sharpe, average size, resizes per year, annual cost, and the share of accounts that reach a 30 % fall. That last one is a **flag** read once a day; nothing is switched off |
| VT14 | Code | `src/vol_target.py` is apart from the engine and grades no card. Instead of a reviewer: a second, slow account written separately, and 17 errors planted on purpose, all caught |

## Limits, declared before the run

- Real falls may come together with higher volatility **and** with falling prices (the two linked); these markets do not
  link them. Real storms also start with jumps that no 30-day window sees in time.
- In a typical sample of these markets the kurtosis is lower than 15.5: the theoretical value depends on rare days.
- Buy and hold with a Sharpe of 1.007 comes from a very good period; the money given up by holding less depends on it.
- The same idea on real data would have one round trip, so today it could not be evaluated (N5); it would also be a new
  variant and pay its trial.
