# Phase 7, M4 results: volatility targeting on invented prices

> Written on 2026-12-22, after the single run. Rules: `experiments/phase-7-m4-decisions.md` (commit
> `bb6d10a696edb522edc30e3cb47768952213edf2`). Pre-run commit `dcfafcbee75df56b7c13921250f082a34241e487`; run saved in
> `27e6149949fc15718588d692c159c1742450d84e` (one run, 70.5 s, no interruption). Outputs:
> `experiments/phase-7-m4-vol-target/`. **0 trials, no verdict, no phase label. Nothing here is evidence about BTC and
> nothing here justifies real money.**

## Answer

By the reading rule fixed before the run (VT10), the dial **helps**: in both storm markets its worst fall is at least 2
points smaller than that of a twin that always holds the same average size. The control behaved as expected. The help
is large when storms pay the same as calm, and small and expensive when storms pay for their risk.

## Main version: target 40 %, 30 days, band of 5 points, costs x1

2,000 markets of each kind, 2,160 days, 1,000 USDT at the start. Medians, except where stated.

| Market | Worst fall: buy and hold / twin / dial | Final balance (USDT): buy and hold / twin / dial |
|---|---|---|
| steady (control) | 64.1 % / 48.9 % / 49.7 % | 12,698 / 7,253 / 6,946 |
| storms_flat | 65.4 % / 54.7 % / 46.6 % | 13,064 / 8,853 / 9,687 |
| storms_paid | 63.8 % / 53.0 % / 49.7 % | 11,452 / 8,017 / 5,930 |

| Dial against its twin (mean of paired differences, 95 % interval) | Points of worst fall saved | Sharpe | Final balance, median ratio |
|---|---|---|---|
| steady | -0.8 [-1.0, -0.7] | -0.023 [-0.026, -0.020] | 0.96 |
| storms_flat | 7.9 [7.5, 8.3] | +0.107 [0.100, 0.113] | 1.07 |
| storms_paid | 2.9 [2.6, 3.2] | -0.076 [-0.082, -0.069] | 0.72 |

- **Size and orders:** average size 69 % in steady and 77 % in the storm markets; about 46 and 40 resizes a year.
- **Cost of the orders:** 0.40 % a year in steady and 0.35 % in the storm markets. The larger cost is the rise that is
  missed when storms pay.
- **At costs x2** the points saved are 7.8 and 2.8: the answer does not change.

## The 30 % limit

Share of accounts whose balance, read once a day, was at some point 30 % or more below its peak (a flag; nothing was
switched off):

| Market | Buy and hold | Dial, target 40 % | Dial, target 20 % (informative) | Twin of target 20 % |
|---|---|---|---|---|
| steady | 100 % | 98.8 % | 39.4 % | 36.3 % |
| storms_flat | 100 % | 98.1 % | 35.1 % | 61.5 % |
| storms_paid | 100 % | 99.1 % | 47.1 % | 57.3 % |

With a 40 % target the limit is reached almost always, by healthy accounts. Position size and the switch-off limit have
to be fixed together. This goes to the Phase 8 plan.

## Informative versions (they never replace the main one, VT9)

Points of worst fall saved against their own twin, costs x1:

| Version | steady | storms_flat | storms_paid |
|---|---|---|---|
| target 20 % | -0.6 | 6.1 | 1.8 |
| window 90 days | -0.1 | 5.2 | 1.5 |
| trading every day | -0.9 | 8.0 | 2.9 |

## What it does not say

- Which of the two storm markets real BTC looks like. Nobody measured that here.
- That the dial beats buy and hold: in the three markets it ends with less money. It also falls less, and that is the
  only thing it was asked for.
- These markets do not link falls with higher volatility, and their storms do not start with a warning or a jump beyond
  the tails of the noise. Real results can differ in either direction.
- The **mean** final balance of storms_paid is dominated by a few extreme markets (2.7 million USDT for buy and hold), so
  medians are used.
- The twin knows its average size only afterwards. It is a measuring stick, not a strategy.
- The same idea on real data would be a new variant, would pay its trial, and today could not be evaluated (one round
  trip, N5). It goes to the bench of the next list as a **risk tool**, not as a source of return.
