# Phase 7 M2 decisions — Myth kitchen

> Version 1.0, 2026-12-21. Written and committed **before the run**. It applies `experiments/phase-7-plan.md` (block 2, TC2, TC11, section 5) and changes nothing in it. Code: `src/myths.py`.
> **Synthetic data only: 0 trials** (protocol 5.1). No verdict, no phase label, no evidence of an edge in any market. No myth enters this season's sealed list. **No result authorizes real money.**

## What was known when this was written

- The author wrote the simulator first and ran it with a toy seed (4242) for accounting checks and timing only. The checks printed pass or fail; **no result of any myth was displayed or read.**
- Two answers are arithmetic, not discoveries: "long 1 plus short h" earns the same as "long 1 − h" before costs, and the rescue hedge earns the same as selling and buying back at the same steps.
- In a fair market no rule has a mean gain before costs. That is used here as a check of the simulator, not as a finding.
- The plan's block 2 has an open list of myths ("…"). The rescue hedge, "cut short, let it run" and "press when winning" were added by the owner on 2026-12-21, before this file.

## Markets

| # | Topic | Fixed |
|---|---|---|
| MK1 | Size | 2,160 days in 4h steps (12,960 steps), the bar of the season. 2,000 markets of each kind, root seed **20261222**, stream `SeedSequence(root, spawn_key=(kind, market))` split in three: noise, memory, entry coins |
| MK2 | Fair | Independent returns, mean 0, annual volatility 61 % (plan, section 4), Student t with 5 degrees of freedom |
| MK3 | Rebound | A fair price times a deviation that fades: half of it is gone in 10 days. Half of the variance of one step belongs to the deviation, so the long-run variance is half of the fair one. ASSUMED, and **generous on purpose** |
| MK4 | Streaks | The mean return flips between a good and a bad value, each lasting 29 days on average. Same memory length as MK3 and the opposite sign: the long-run variance is one and a half times the fair one. ASSUMED, generous on purpose |

## Account

| # | Topic | Fixed |
|---|---|---|
| MK5 | Clock and costs | A rule sees the price of a step and trades at that price; the next return is unknown. 1,000 USDT. Cost of 10 bps per side on every change of each leg, also on shorts. Every account runs at costs ×0, ×1 and ×2. Everything is closed at the end |
| MK6 | Size limits | At most 1x, except `martingale_10x`: up to 10x, liquidated (balance 0 for good) when equity falls to 0.5 % of the notional. Leverage is outside the protocol, so that version is shown only to learn |

## Myths and their simple twins (MK7)

Each myth has a **twin**: the same idea without the trick. One set of parameters per myth, ASSUMED, not tuned; none is changed after the run.

| Myth | Rule | Twin |
|---|---|---|
| Long + short (`long_short_h`, h = 0.25, 0.5, 0.75, 1) | Long 1 plus short h, both reset every 30 days | Long 1 − h, reset at the same steps |
| Grid (`grid`) | Ten purchases of a tenth, one every 3 % below the centre; each is sold one level higher. No stop. When flat, the centre follows the price up | One purchase of everything at the first level, sold at the centre |
| Martingale (`martingale_1x`, `martingale_10x`) | Long bets that end 5 % up or 5 % down; double after a loss, 7 rungs; back to the base after a win or after the seventh loss. Base 1/64 of the account (last rung 1x) or 10/64 (last rung 10x) | The same kind of bets with a fixed stake of 3.53 times the base (the mean stake of the ladder in a fair game, DERIVED) |
| Averaging down (`average_down`) | A first purchase of a quarter; another one each time the price is 5 % below the last, up to four; sells everything 5 % above the average price. No stop | Everything at the first purchase, same exit |
| Rescue hedge, Nick Shawn (`rescue`) | Long half the account. Up 5 %: sell. Down 5 %: open an equal short, which freezes the loss. Frozen and 5 % lower: close the short and exit the long halfway between the entry and that price. Another 5 % lower: freeze again. Frozen and back at the entry: close both | Sell instead of opening the short and buy back instead of closing it, at the same steps |
| Cut short, let it run, Martin Luk (`stop_run`) | Random entries (one every 5 days on average). Out 3 % below the entry or 15 % below the highest price since, whichever is higher | The same random entries, out 5 % up or 5 % down |
| Press when winning, Martin Luk (`press`) | Long bets of 5 % up or down; double after a win: 1/8, 1/4, 1/2, 1; back to 1/8 after a loss | A fixed stake of 0.3125 (the mean stake, DERIVED) |

The rescue hedge is a mechanical version of a summary not verified here: the original places its zones by eye. The 3 % and 15 % of `stop_run` come from the published mean loss and gain of its author, not verified here. **Neither row says whether those authors are right**; their entries are not tested.

## What is reported (MK8)

Per market kind, account and cost level: mean annual Sharpe (daily returns, days out included) with a 95 % interval; mean and quantiles of the final balance; share that ends above 1,000; median worst fall; share that falls 30 % from its peak (the kill switch); round trips and resizes; annual cost; and the paired difference in Sharpe against the twin.

- **The account blows up** = its balance touches 10 % of the start (100 USDT) at any step.

## Filter to go up to the next list (MK9)

All points must hold. Points 1, 2 and 5 are judged **here, before the run**; the others are computed by `apply_filter`.

| Point | Threshold |
|---|---|
| 1 Exact rule | Written above |
| 2 Economic reason | Someone pays, and the reason is written below |
| 3a It does not ruin the account | At costs ×2, in each of the three markets: share of blown accounts ≤ that of buy and hold + 1 percentage point |
| 3b Costs do not eat it | Annual cost at ×2 ≤ 25 % of the account in each market (the gate of plan TC7) |
| 3c It survives costs where it should shine | In its friendly market, at costs ×2, the 95 % interval of the mean Sharpe is above 0 |
| 4 Enough round trips | Median ≥ 30 in each market. From flat to flat: a resize does not count (protocol, section 2) |
| 5 It can be run | The engine runs it, or the hours to build what is missing are known, within the protocol (no leverage) |
| 6 It adds something | In its friendly market, at costs ×1, the 95 % interval of its Sharpe minus its twin's is above 0 |

Point 6 is new with respect to the draft of the owner's notebook of ideas: a trick that does not beat its simple twin does not deserve an attempt; the twin would.

| Myth | Friendly market | Who pays, and why | Point 2 | Point 5 |
|---|---|---|---|---|
| Long + short (h = 0.5 in the filter) | Fair | Nobody: the price cancels | No | Yes: two legs, 3–4 h to build |
| Grid | Rebound | Whoever trades in a hurry pays for liquidity. Relative of H1 and F4.4 | Yes | Yes: fractional size, 1.5–2.5 h |
| Martingale 1x | Rebound | Nobody: it only changes the size of the bet | No | Yes: fractional size |
| Martingale 10x | Rebound | Nobody | No | No: leverage |
| Averaging down | Rebound | Same reason as the grid | Yes | Yes: fractional size |
| Rescue hedge | Rebound | Nobody: it equals selling and buying back | No | Yes: two legs |
| Cut short, let it run | Streaks | Whoever reacts late to news. Relative of F4.3 | Yes | Yes: 0 or 1, the engine runs it |
| Press when winning | Streaks | Same reason | Yes | Yes: fractional size |

- **Long + short, both martingales and the rescue hedge cannot go up**, whatever the run says: they fail point 2. They are cooked to learn.
- **MK10. Going up is not "indications".** The friendly markets have the memory we put in them. Passing means "worth a place among the candidates"; whether BTC has that memory is unknown and would cost a trial.
- **MK11.** The filter is mechanical. "Almost" is no. A myth that fails is not redesigned in this season.

## Run

| # | Topic | Fixed |
|---|---|---|
| MK12 | Checks inside the run | (a) Long + short and rescue against their twins, before costs, on every bar of the first 50 markets of each kind: relative difference ≤ 1e-9 (plan, section 5; MK7). (b) Fair market, costs ×0: mean daily return within 4 standard errors of 0 for every 1x account. A failure is a bug to find **before** reading any result |
| MK13 | Single run | From a clean commit, checked by the launcher. It shows progress only. A code error found later is shown with a failing test, both results are kept and the correction is declared |
| MK14 | Outputs | `results.json` (summary, filter, checks) and `run.json` in `experiments/phase-7-m2-myths/`, bytes unchanged. The per-market file stays outside the repository; its sha256 goes in `results.json` |
| MK15 | Notebook | `notebooks/37_myth_kitchen.ipynb` reads `results.json` and shows tables. It simulates nothing |
| MK16 | Review | No independent reviewer: nothing here grades a card or fixes a budget. Instead, tests against hand-made paths and the engine, and errors planted on purpose |

## Limits

One set of parameters per myth; constant volatility; no funding, borrowing cost, spread or basis; orders checked every 4 hours; memories chosen by us. It describes invented markets, not BTC.
