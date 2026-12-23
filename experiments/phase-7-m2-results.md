# Phase 7 M2 results — Myth kitchen

> 2026-12-22. Single run at commit `eff753eae1f937535e133b39aa6118f586a50b31`, root seed 20261222, 2,000 invented markets of each kind, 20 minutes. Rules: `experiments/phase-7-m2-decisions.md`, committed before the run. Outputs, unchanged: `experiments/phase-7-m2-myths/`.
> **Synthetic data only: 0 trials.** No verdict, no phase label, no evidence of an edge in BTC. **No result authorizes real money.**

## Result

**No myth goes up to the next sealed list.** Both checks of MK12 passed (largest twin difference before costs: 1.4e-15).

| Myth | Points it fails | Key figure |
|---|---|---|
| Long + short (h = 0.5) | 2, 3c, 4, 6 | Same as holding half before costs; worse after them |
| Grid | **4 only** | Median of 14 round trips in its friendly market (319 resizes do not count) |
| Martingale 1x | **2 only** | Judged before the run; see "What we got wrong" |
| Martingale 10x | 2, 3a, 3b, 5 | Blown accounts at costs ×1: 72.6 % fair, 29.2 % rebound, 91.1 % streaks |
| Averaging down | 3a, 4 | 23 round trips in its friendly market; in streaks, 38.9 % blown against a limit of 38.7 % |
| Rescue hedge | 2, 3c, 6 | Same as selling and buying back before costs; loses in its friendly market even without costs (Sharpe −0.09) |
| Cut short, let it run | **3a only** | At costs ×2 in the rebound market, 33.8 % blown against a limit of 9.1 % |
| Press when winning | **3c only** | In its friendly market, Sharpe 0.34 without costs, 0.10 at ×1, −0.15 at ×2 |

Three myths fail a single computed point. "Almost" is no (MK11): nothing is redesigned in this season.

## Accounts at costs ×1

Blown = the balance touched 100 of the first 1,000 USDT. Median = median final balance, USDT.

| Account | Fair: blown | Fair: median | Rebound: blown | Rebound: median | Streaks: blown | Streaks: median |
|---|---|---|---|---|---|---|
| Buy and hold | 31.4 % | 314 | 8.1 % | 592 | 37.7 % | 340 |
| Grid | 9.5 % | 492 | 1.1 % | 999 | 18.9 % | 422 |
| Martingale 1x | 0 % | 949 | 0 % | 1,114 | 0 % | 786 |
| Martingale 10x | 72.6 % | 51 | 29.2 % | 951 | 91.1 % | 3 |
| Averaging down | 29.3 % | 342 | 6.7 % | 747 | 38.4 % | 325 |
| Rescue hedge | 0 % | 827 | 0 % | 798 | 0 % | 883 |
| Cut short, let it run | 23.5 % | 330 | 24.0 % | 246 | 15.5 % | 689 |
| Press when winning | 0 % | 553 | 0 % | 382 | 0 % | 941 |

Buy and hold does badly here because these markets have no upward drift and a volatility of 61 %. They are not BTC. Accounts with small stakes (martingale 1x is about 5 % invested on average) blow up less only because they risk less.

## What we learned

1. **In the fair market nothing wins.** After costs, every myth has a mean Sharpe at or below zero. A way of betting does not create an edge.
2. **Each trick is a bet on the memory of the market.** Grid, averaging down and martingale beat their twins with rebound and lose to them with streaks (costs ×0). Cutting short and pressing do the opposite.
3. **The two hedges are the simple version with more fees.** The difference before costs is zero.
4. **Leverage changes the ending, not the idea.** The 1x and 10x martingales have almost the same Sharpe; one never blew up, the other did in most fair markets. In that market only 2.3 % of the 10x accounts were liquidated; the rest of the blown ones bled out bet by bet.
5. **A grid without a stop hardly ever goes flat**, so this laboratory could not evaluate it on real data (N5).

## What we got wrong

These defects are declared, not repaired: the filter was fixed before the run and its answer stands.

- **Point 2 was judged unevenly.** We wrote that nobody pays a martingale because it only changes the size of the bet. But it buys more after a fall, as averaging down does, and averaging down was given a reason. With the same yardstick, martingale 1x would have passed every point. What it earns is the rebound we put in the market, and with streaks it loses more than its twin before costs.
- **Point 3c is weak in the rebound market.** Buy and hold passes it too (Sharpe 0.15), because that market pays any long position a little. A better test asks to beat buy and hold.
- **Point 6 mixes the trick with costs.** At ×1 a twin that trades more, or risks less, looks worse for that reason alone: in the fair market "cut short" beats its twin by 0.12 after costs and by nothing before them. For the myths that have a reason, the answer at ×0 is the same.
- **The Sharpe ratio flatters a rule that wins often and loses a lot rarely.** Martingale 1x shows 0.06 in the fair market before costs, although its mean daily return is not different from zero.

For the next filter, before any run: the same yardstick for every reason, beat buy and hold and not only zero, compare twins before and after costs, and decide on purpose whether an idea must survive the market that is hostile to it.

## Next list

No candidate comes from M2. The trend idea of the notebook of ideas (EMA 9 > 21 > 50) was not tested here and stays as an idea, with its attempt to pay.

## Note added at the Phase 7 close (2026-12-23)

"By nothing", in the bullet "Point 6 mixes the trick with costs" above, is not exact. In the fair market and before costs, the Sharpe of
"cut short" is 0.017 **below** that of its twin (−0.0165, 95 % interval −0.0310 to −0.0021), so the trick is slightly
worse, not equal. After costs the 0.12 stands (0.1166). Source: `experiments/phase-7-m2-myths/results.json`, keys
`summary.fair|stop_run|x0.sharpe_minus_twin` and `summary.fair|stop_run|x1.sharpe_minus_twin`. The filter and its
answers do not change. The line above is not rewritten.
