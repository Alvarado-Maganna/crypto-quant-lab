# Phase 7, amendment 1 (M0b): the attempt budget

> 2026-12-21. Written after the single run of the power map (M1) and **before M2 and before any real data is loaded for this phase**. It applies the budget rule of `experiments/phase-7-plan.md`, section 4, as written. It changes no threshold, no label rule, no input of the plan and nothing in `experiments/phase-7-sealed-list.md`.

## Result

| | Value |
|---|---|
| P (reference market S0, true net Sharpe 1.5, N = 69) | **37.5 %** (750 of 2,000 markets labelled "indications") |
| 95 % Wilson interval | 35.40 % to 39.64 % |
| Does the interval contain 20 % or 50 %? | No |
| **Budget** | **up to 2 attempts** (20 % ≤ P < 50 %) |

- The range card (H1) may run **at most 2 variants: L = 90 and L = 180 bars**, the first two of the sealed order. L = 60 and 42 are not run in this season. Unused attempts are lost (TC15).
- Before its run, the card states: **"nothing" says little.** In this invented market, a rule with a true net Sharpe of 1.5 was labelled "nothing" 62.5 % of the time.

## Run

- Code commit (pre-run): `7dcfb0d78dc494f15a61a3f0fe8dccf06874b90f`. Decisions: `experiments/phase-7-m1-decisions.md` v1.1. Review before the run: `experiments/review-phase-7-power-map-f7.md` (R2).
- One launch: 2026-12-21 21:08:55 UTC; finished 22:37:09 UTC. Python 3.13.7, numpy 2.5.4, pandas 3.1.1, 4 processes, Windows 11.
- Outputs, unchanged, in `experiments/phase-7-m1-power-map/`: `results.json` (sha256 `2de40228082a4fcdb3b62989cb1363d02de9c653ca6049cc93e6cc3ecc5adc66`), `markets.csv` (`af9cbffdb10a9551ad19abe7eac8984e55d184fc30f1ca55205c74e70d2b4bbf`) and `run.json` (`e931b72458ea1ee54eaa79ddeff013c757749c19ac2dfc47ce7921c75e4d495c`).
- No near ties (MP9). No day floored at −99 % in S0 (MP4); one in S1 and one in S3.
- Checks of the invented market in the run (S0): mean observed Sharpe of the rule 1.499 (standard deviation 0.404), buy and hold 1.004, 50.0 % of the time in the market, 60.1 round trips on average.

## Conditions of "indications" in S0 (N = 69)

| Condition (D10, rule 3) | Markets that meet it |
|---|---|
| N5 | 2,000 (100 %) |
| DSR ≥ 0.80 | 1,317 (65.9 %) |
| Percentile ≥ 90 against the maximum of N random | 899 (45.0 %) |
| Sharpe at costs × 2 > 0 | 1,998 (99.9 %) |
| Not mixed against buy and hold | 1,629 (81.5 %) |
| Sharpe without the best year > 0 | 1,995 (99.8 %) |

The condition that fails most often is the percentile against the maximum of 69 random strategies. It is the only failing condition in 298 markets; the DSR alone in 101; "mixed" alone in 48.

## Informative scenarios (they never change the budget)

| Scenario | Accepted | 95 % Wilson interval |
|---|---|---|
| S0, N = 65 | 38.2 % | 36.1 % to 40.4 % |
| S0, N = 80 | 35.3 % | 33.2 % to 37.4 % |
| S1, no edge (entries at random) | 0 of 2,000 | 0 % to 0.19 % |
| S2, 25 % of the time in the market | 30.2 % | 28.2 % to 32.2 % |
| S3, 75 % of the time in the market | 46.7 % | 44.5 % to 48.8 % |
| S4, normal tails | 39.1 % | 37.0 % to 41.3 % |

## What it does not say

- P describes this invented market: one rule without a search, daily positions while the range card uses 4h bars, constant volatility, no skew and no memory in the returns. It is not a measurement of BTC and not a forecast of the range card.
- It does not re-grade cards 22–36.
- It is not evidence of an edge anywhere.

## Trials

The power map uses synthetic data only: **0 trials** (protocol 5.1, plan TC11). Counters unchanged: directional BTC ≥ 65, directional ETH ≥ 13, carry ≥ 2.
