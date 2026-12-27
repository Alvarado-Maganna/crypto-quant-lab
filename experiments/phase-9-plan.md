# Phase 9 plan — The band

Written on 2026-12-27, before any Phase 9 idea was searched. It follows protocol v2.0 and takes in
[`phase-9-starting-rules.md`](phase-9-starting-rules.md) (R1 to R5), which is sealed with it. Each rule lives in one file: if this plan
repeats one of R1 to R5 in other words, the starting rules win.

## 1. Question

Which published ideas deserve to spend their history, and could the bar of the lab recognize them, alone or in a team?

## 2. Owner decisions

| # | Topic | Decision |
|---|---|---|
| D1 | Real data | **None in this phase.** No rule is computed on real prices, and no price is downloaded. The phase ends with a list of candidates |
| D2 | Order | Team, then leverage, then the search |
| D3 | Scope of the search | No limit by market, by kind of rule or by missing data. An idea without data is kept and marked "data to be found". Shorts, futures and leverage may be **studied**; operating with debt stays forbidden |
| D4 | Quota | None. The ideas that meet the filter go on, be it none or ten |

D1 was decided on 2026-12-27 with this plan. D2 to D4 were decided the same day, at the close of Phase 8.

## 3. Modules

| Module | What is done | Trials |
|---|---|---|
| M0 | This plan and the starting rules, reviewed and sealed | 0 |
| M1 | Study of the team with invented data (R1). Its design is written, reviewed and committed before it runs | 0 |
| M2 | Leverage policy, with invented data: when, limit, interest, margin calls, crises and what turns it off. The owner decides afterwards whether the prohibition changes | 0 |
| M3 | One new protocol version: scope of Phase 9 and what the owner approved in M1 and M2 | +1 to each open counter |
| M4 | Search (R3): blind filter, then the results of the finalists only | +1 for each published rule whose result is read |
| M5 | One rehearsal per finalist (R2) | 0 |
| M6 | Close: list of candidates, one page each, and summary | 0 |

- **Why M3 comes before the search.** R2 measures with the protocol in force, so the door for a team must be settled first. The rules are also fixed
  before any published result of this phase is read.
- **One version, one payment.** M3 is written after seeing the results of Phase 8, so by protocol 5.5 it adds 1 trial to each of the four open counters:
  directional BTC ≥ 69, directional ETH ≥ 15, delta-neutral carry ≥ 4, traditional markets, long only ≥ 23. If M1 or M2 approves nothing, the
  version is written all the same, for the scope.
- **Until M3 is merged, no card is written under the protocol for Phase 9.**

## 4. What M1 has to settle

R1 lists the worlds that the study must include. Besides:

- **N.** A team of 4 whose contributions are shown adds 5 (R1, lock 4). With the counter at 23 after M3, that is N = 28, before any reading of M4. The study
  uses N = 28 and also larger values. An earlier rehearsal of the author, outside the repository, used N = 23.
- **A team that holds a coin** takes the highest counter among its assets (protocol 5.2.e). The study says what that costs.
- **Margin.** If the bar of v2.0 lets through too many teams without skill (R1: upper end of the interval at 5 % or less in every world), the study compares
  stricter demands written before it runs. A less strict one is not an option.
- **Padding.** How often a team passes when some members have no edge, and what rule would show it.

## 5. Settings for the rehearsals of R2

Everything in this section is **ASSUMED**, by judgement, without looking at any price or return. It is not a measurement of any market.

**Grid of assumed advantages** over the basket, as a difference of yearly excess Sharpe ratios: 0.05, 0.10, 0.15, ..., 0.60.

**Table of invented markets.** An idea takes the rows of its markets and nothing else changes.

| Kind of market | Volatility a year | Correlation with its own kind | Tails (Student t, degrees of freedom) | Cost per side |
|---|---|---|---|---|
| Broad stocks and real estate | 18 % | 0.7 | 4 | 0.34 % |
| Small or hard-to-trade stocks and funds | 25 % | 0.6 | 4 | 0.68 % |
| Government bonds | 7 % | 0.6 | 6 | 0.34 % |
| Gold and commodities | 20 % | 0.3 | 5 | 0.34 % |
| Currencies | 9 % | 0.4 | 5 | 0.34 % |
| Coins | 70 % | 0.7 | 3 | that of protocol 2.1 |

- **Correlation between kinds:** 0.6 between the two rows of stocks; 0.2 between any other two kinds, except government bonds, which have 0 with all the others.
- **Mean excess Sharpe ratio of each market:** 0.3.
- **Years and number of markets:** those of the idea.
- **Crises:** those of the world of M1. They are the same for every idea.
- An idea whose market fits no row waits until a row is added with a dated amendment, reviewed, before its published results are read.
- The generator, the seeds, the number of worlds and how a rule gets its advantage are written in a note, reviewed and committed after M3 and **before M4
  starts**.

**The advantage when the study does not give it** (R2). There is one way: the yearly excess Sharpe ratio of the rule minus that of its basket, both worked
out from the mean return in excess of cash and the volatility that the same study reports, over the same window. If one of the four figures is missing,
the idea waits.

**Costs when the study gives results before costs** (R2). The cost per side of the table times the yearly turnover that the study reports, both sides added, is
taken out of the mean return of the rule. If the study does not report the turnover, the largest one that the rule allows is used. Nothing is taken out of
the basket's return.

**Rules with shorts or leverage.** The protocol has no basket and no grade for them today. If M3 does not add one, they stay in the list marked "needs a
protocol version": they are not dropped and they have no rehearsal.

## 6. The blind filter of M4

The questions, the same for every idea: the exact rule; who pays and why; if it is public, why it would keep paying; kind and years of data, and whether they
include what disappeared; costs with little money; how much money it can take; how it differs from the others and from what the lab already ran.
What makes an idea fail each question is written in a note, reviewed and committed before the first search.

## 7. Looks before this plan

- Published results that were read before this plan and are already counted, or listed as doubtful, are in OE1 (`experiments/phase-8-m4-decisions.md`) and in
  `experiments/phase-8-sealed-list.md`.
- On 2026-12-27, before this plan, a search extract showed results by decade of a long-short trend study (Hurst, Ooi and Pedersen). The sealed list of
  Phase 8 already names it. By R3, step 4, it adds nothing unless a candidate uses the same signal; then it adds 1.
- **Not every idea will be blind.** The bench of the owner, outside the repository, has ideas whose results were already read. They may enter the search, marked "not blind",
  and the list of M6 says so next to each one. Any result of theirs that is not counted yet is counted by R3 before M5.

## 8. What the phase delivers

A list of candidates, each on one page: rule, reason, evidence and evidence against, data and their cost, capacity, trials that it would pay, result of its
rehearsal and whether it was blind. An empty list is a valid result. Being on the list does not authorize a run: that needs the plan of the next
phase and the yes of `CLAUDE.md`.

## 9. Reviewers

The reviewer reads this plan with the starting rules before the seal; the design of M1 and of M2 before they run, and their results; the protocol version;
the two notes that come before M4; and the list of M6.

## 10. Hours

16 to 28 hours of clock time, waits included (ESTIMATED): M0 2–3, M1 4–6, M2 2–3, M3 1–2, M4 4–8, M5 2–4, M6 1–2. There are no dates. R4 asks for a
review if a part takes more than twice its estimate, waits apart.
