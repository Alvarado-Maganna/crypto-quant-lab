## Review of feat/phase-8-m0a against experiments/phase-8-m0a-decisions.md

Scope: I read `git diff main...HEAD`: `src/portfolio_bar.py`, `scripts/run_portfolio_bar.py`, `tests/test_portfolio_bar.py` and `.gitattributes`. I also read the helpers it calls: `src/metrics.py`, `src/report.py` (`percentile_below`), `src/power_map.py` (`wilson`) and `scripts/run_power_map.py`. I loaded no real data and did not run the full study or the smoke run. I ran `tests/test_portfolio_bar.py`: 39 passed, and the working tree stayed clean. My own checks used invented worlds with root seed 1, and their scripts are in the scratchpad, outside the repo.

### Findings, ranked

**MEDIUM 1. P9's tie rule breaks on floating point (`src/portfolio_bar.py:442`).**
- P9 says "less than 1 percentage point". The code tests `abs(s3["a"] - s3["b"]) < 0.01` on shares that are k/4000.
- A gap of exactly 40 worlds is exactly 1.0 pp, so it is not a tie and the form with more S3 acceptances should win.
- In floating point, 727 of the 3,961 possible pairs with a 40-world gap come out below 0.01 and are wrongly treated as a tie, which hands the choice to (b). Example: 43 vs 3 worlds.
- This can change the mechanical outcome of P9 in a boundary case. Fix: compare whole-world counts, `abs(k_a - k_b) < 0.01 * n`, or use exact fractions.
- The 5 % false-pass check is fine: 500/10000 <= 0.05 is True and 501/10000 is False.

**MEDIUM 2. The N4 world can reward the volatility cap even though the signal has no skill (decisions P2 with P3; code `src/portfolio_bar.py:235-237`).**
- This is a design point for the owner, not a coding error.
- In N4 the mean return is constant, but the noise level comes in regimes that last for months, so the risk-adjusted return can be predicted from past volatility.
- The 10 % cap cuts the weights when recent volatility is high, and that is real volatility timing. The basket is never capped.
- Basket volatility is 12.6 % on average: 20.0 % in turbulent months and 8.8 % in calm ones (computed from P1). The cap was active in about half the months in both N2 and N4 (measured on 40 invented root-1 worlds; not a result).
- So "no timing skill" holds for the 12-month signal, not for the whole rule. N4 is a harder no-skill test than N1-N3 for both forms equally, so it is not unfair to (a) or (b). But a false pass there partly measures the cap, not the signal. The document should say this.

**LOW 3. Simple returns can fall below -100 % (decisions P1; code `src/portfolio_bar.py:202-206, 229`).**
- With t(5) noise, a daily simple return of -100 % or worse is possible.
- I estimate about 0.9 such asset-days over the full study (one-big-jump approximation with scipy; estimated). So more likely than not, at least one world has one.
- There, `log1p` gives -inf or NaN and the asset is forced out for 12 months. No crash, and the effect on the shares is negligible, but the document does not say how to handle it.

**LOW 4. Readings the document leaves open, chosen by the code author (`OPEN_POINTS`, `src/portfolio_bar.py:130-155`).** I checked each one and found it reasonable and stated in writing, but each is an author choice:
- O1: the shift direction. The other direction gives shifts 13..214 instead of 12..213, which differs by one shift.
- O3: the "best year" is the year with the highest compounded return.
- O4: in P6, the first graded month counts as a change from cash. This adds at most 1 to the count.
- O5: the DSR uses V (b) only. This agrees with protocol 5.3.e for a single variant, but P7.2 does not say which V.
- O7: "time in market" is the share of months with any asset held. It could also mean the average gross exposure.
- The percentile uses the protocol's strict "<" (B4). P7.3 does not define it.

**LOW 5. Two weak tests.**
- `tests/test_portfolio_bar.py:75-80` (`test_drift_matches_p1`) rebuilds the drift with the same formula and never calls `draw_world`, so it cannot catch a drift bug.
- `tests/test_portfolio_bar.py:195-202` (`test_cap_change_alone_is_not_a_switch`) builds a table where the held set never changes. It never builds two tables with the same held set but different weights, so a cap change is not actually tested.
- No test pins the P11 seed `[root, 100, type]` or the draw order of O9.

**LOW 6. Small edge cases.**
- `percentile_below` counts a NaN shift Sharpe as "not below" while keeping it in the denominator (`src/portfolio_bar.py:375`).
- `nanmean` over all-NaN values would write NaN into the JSON file, which strict JSON does not allow (`src/portfolio_bar.py:498`).
- P6's "at least 10 years" is always true (18.8 years). Correct, but the condition does nothing.

### Item by item, P1-P12

- **P1:** volatilities, correlations, Cholesky, t(5) scaled by sqrt(3/5), and drift = Sharpe x vol / 252 all match. No difference except finding 3.
- **P2:** S-world signs start at random, are redrawn with probability 1/18, and are independent per asset. The N4 transitions (1/6 and 1/18), the 1/4 start and the normalization all match. Only finding 2.
- **P3:** the signal is the sum over 12 months of daily log1p, strictly > 0. The base weight is 1/7. The cap uses the base weights over the last 63 days, ddof 0, sqrt(252), and a factor of 1 when the volatility is 0. Matches.
- **P4:** 0.29 % of the sum of absolute weight changes, first purchase included, charged on day 1 of the month. No exit cost at the end (O8), which the document does not cover.
- **P5:** the basket is 1/7 each with the same cost rule. Equal risk is handled by comparing the two Sharpes. This is correct even with costs, because costs scale with the weights.
- **P6:** matches, with O4.
- **P7:**
  - The DSR calls `src/metrics.py`; it is not copied.
  - There are 202 shifts, the 7 columns move together, and the total cost stays the original one.
  - Costs x2 applies to the strategy only.
  - The best-year check uses 18 blocks and leaves out the last 10 months.
- **P8:** (a) is a strict ">". (b) uses 500 samples in circular 3-month blocks (`resample_indices`), the same months for strategy and basket, and ">= 0.80". "Not mixed" follows protocol 8.4.b.
- **P9:** apart from finding 1, a form needs "<= 5 %" in all four N worlds, only one qualifying form is chosen directly, and nothing is chosen when neither qualifies.
- **P10:** sizes, `SeedSequence([root, type, index])`, type order and smoke root 1 all match. The bootstrap draws from the world's stream after the returns.
- **P11:** 2,520 days, the start counts as a peak, the same noise for every cell, 20,000 accounts and seed `[root, 100, type]`. Matches.
- **P12:** every listed field is present, plus a count of undefined Sharpe values (an extra).

### Look-ahead

None found. The weights of month m read only `log_month[m-12:m]` and `rm[m-3:m]` (`src/portfolio_bar.py:233-235`). The causality test changes the returns from month m on and checks that the weights of months <= m do not move. The cost is charged on the first day of the month it applies to. The shifts and the bootstrap only re-score fixed tables.

### Consistency of units

I found no differences.
- **Sharpe:** strategy, basket, shifts (`sharpe_from_sums`) and bootstrap all use daily excess returns, ddof 1 and sqrt(252). `sharpe_from_sums` matches `metrics.sharpe` to 1e-9 (existing test).
- **DSR:** everything is daily (daily Sharpe, n = days, raw kurtosis).
- **Warm-up:** everything is graded from month 12, with 226 months.
- **Costs:** identical in the strategy and the shifts. The bootstrap keeps each month's cost with that month. Costs x2 only touches the strategy.

### Predictability in the no-skill worlds

- N1-N3: constant drift, i.i.d. t noise and a fixed correlation, so nothing can be predicted.
- N4: the mean return is constant and nothing in it can be predicted, but volatility can, and the cap uses it (finding 2).
- I found no accidental predictability from seeds or draw order. Each world has its own stream, and N worlds draw no signs.

### Is P9 mechanical?

Yes. `choose_form` is pure code over the label shares, and the runner refuses to run if the output folder exists or the tree is not at the expected commit.

Ways a person could still influence it:
- Finding 1.
- The author's readings in `OPEN_POINTS`, written after a pilot the document says was seen.
- The smoke run leaves `results.json` (root 1) in a temporary folder that anyone can open. It prints only times.

### Ambiguities in the document, and fairness between the forms

- Ambiguities: findings 2 and 3, and the readings in finding 4. I found no contradictions: 238 = 12 + 226, 18 x 12 + 10 = 226, and the shifts 12..213 give 202.
- Fairness: the tie rule favours (b) on purpose, and the document says so.
- Structurally, (b) is close to a subset of (a): a bootstrap share >= 80 % almost always implies an observed difference > 0. So (a) will usually accept more S3 worlds, and P9 in practice turns on whether (a)'s false-pass rate stays <= 5 % in all four N worlds. That is not unfair, but the owner should know it before the run.

### My own check

I wrote independent Python loops for the weights, costs, daily series, P6 count, all 202 shifts, the best-year check, the DSR (written from the Bailey and Lopez de Prado formulas, not from `metrics`) and label (a). I ran them on root-1 worlds S3#0, N4#3, N1#2 and S4#1.
- **Weights:** the largest difference from `rule_weights` was 4.2e-17, and the held sets were identical.
- **Label (a):** the same in all four worlds.
- **Inputs to the label:** the percentile, DSR, strategy Sharpe and basket Sharpe matched to 6 decimals in all four worlds (for example S3#0: percentile 98.02, DSR 0.993334).

### Not blocking

- Security: no secrets and no data files in the diff.
- The process count does not change the result: each world has its own stream, results come back in task order, and there is a byte-identity test for 1 and 3 processes.
- Memory: about 1 GB at most for P11 (estimated), under 5 GB.
- Everything is in English.

### What looks good

The code is clean and close to the document, with the readings it chose written down. It reuses `src/metrics.py` and `src/report.py`, and the monthly-sums algebra is checked against the full daily series. The causality test and the hand-made case for weights, costs and cash are good.

### Verdict

**Request changes:** fix finding 1, then approve. Finding 2 is for the owner to decide and does not block the code. Findings 3-6 are optional.

The main file to fix is `src/portfolio_bar.py` (line 442).
