# Phase 7 sealed list

> Version 1.2, 2026-12-21 (1.0 was the text reviewed by R1; 1.2 only clarifies one wording of 1.1). Written without data and committed in the same pull request as `experiments/phase-7-plan.md`. **Sealed = once merged, nothing is added, replaced or reordered in this season.** What is sealed here is the hypothesis, its levels, its variants and its limits. The rest of the rule is written in the card (M3), before any count or run, and sealed there.

## Hypotheses with real data

| # | Hypothesis | Instrument | Maximum attempts | Counter |
|---|---|---|---|---|
| H1 | **Range on BTC.** When the price moves between a support and a resistance defined only with past bars, buying near the support and exiting near the resistance or on a break of the support earns more, after costs, than chance would explain | Binance spot BTCUSDT, long or flat, 1x | The M0b budget, never more than 4 | Directional BTC |

**Limits of H1, fixed now**

- **Why it could work:** buyers and sellers place orders around prices everyone watches; whoever sells in a hurry near the support pays for liquidity. This is an assumption, not a finding.
- **What would refute it:** the criteria of the card, with the unchanged bar of the plan (TC9).
- **Bars:** 4h (plan, TC6). Long or flat, 0 or 1: no hedge (plan, section 5), no short leg, no leverage, no averaging down.
- **Levels:** support S = the lowest low of the L closed bars before the decision bar; resistance R = the highest high of the same L bars.
- **Zones:** z = (close − S) / (R − S), read at the close of the decision bar and traded at the next open. "Near the support" is 0 ≤ z ≤ 0.20. "Near the resistance" is z ≥ 0.80. "Break of the support" is close < S.
- **Variants:** they differ only in L, and they are used in this order until the budget runs out: **90, 180, 60, 42 bars** (15, 30, 10 and 7 days). They are calendar lengths chosen without data; 20 and 55 bars, already seen in card 33, are not used. No refitted benchmark.
- **Still open, written in the card with a reason that uses no data, reviewed by R3 before any count:** how the rule recognizes that the price is in a range and not in a trend, and when it may buy again after a break of the support. One answer for all variants.
- "Mixed" is measured against buy and hold (plan, TC9), which the card names as the benchmark of protocol 8.4.b. "Chance" in H1 means the random benchmarks and the DSR; it is not the benchmark for "mixed".
- **Relatives already seen:** card 24 (F4.4, z-score −2 / 0), with the same economic reason; cards 27, 33 and 36 (F4.3, Donchian channels), whose exit channel resembles the exit on a break of the support; the features `x3 drawdown200` and `x4 dist_high20` of cards 26, 32 and 35; and the variance ratio of notebook 16. Section 2 of the plan says what was seen. The card explains how H1 differs from them before any count.
- If H1 fails the preflight it is not run, and there is no redesign.

## Not in this list

| Idea | Where it goes |
|---|---|
| Volatility targeting on buy and hold | M4, synthetic data. With the current protocol it could not be evaluated on real data (one round trip, N5), so it is not a candidate as it stands |
| Long + short at the same time, grid, martingale, averaging down | M2, synthetic data. Candidates for the next list |
| Card 33 (`donchian_55_20`, 4h) | Frozen in M5. No new variant |
| 1h bars, other coins, BTC on another exchange | Outside this season |

## Next list

Ideas that appear during the season are written in the M7 close with their date. None of them is tested on real data in Phase 7.
