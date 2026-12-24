# Phase 8 plan — The team

Written on 2026-12-23, before any Phase 8 price was downloaded. It follows protocol v2.0. What may run is in
[`phase-8-sealed-list.md`](phase-8-sealed-list.md).

## 1. Question

Does a simple trend rule close to published ones, long only and without debt, beat holding the same basket of seven markets at equal
risk, after costs?

Phase 7 asked its questions of one market with about six years of data, and its bar recognized 37.5 % of the strategies
with a true Sharpe ratio of 1.5. This phase uses several markets with about 18.8 years.

## 2. Owner decisions

| # | Topic | Decision |
|---|---|---|
| D1 | Counter | One for all traditional markets, long only; it opens at 18 (protocol 13, PF6) |
| D2 | Benchmark | The same basket at equal risk, not BTC (PF7) |
| D3 | "Mixed" | It no longer decides the label of a basket. The new form was chosen by a study with invented markets (PF9) |
| D4 | Minimum sample | 10 years and 30 different months with a change (PF8) |
| D5 | Risk | Volatility cap of 10 % and alarm at a drawdown of 30 %, together (PF10) |
| D6 | Buyable from Mexico | U.S. funds listed in the international section of the Mexican exchange. Broker, taxes and withholdings are settled before paper |
| D7 | Phase 7 and crypto | Nothing from Phase 7 enters. BTC stays out of the basket: it would raise the counter to that of BTC and shorten the history |
| D8 | Are the candidates different? | Trend and industry leaders are relatives. Leaders go to the bench. Bonds, gold and cash inside E1 are the defence of this phase |
| D9 | How many hypotheses? | One. The second place stays empty |
| D10 | Which years grade E1? | All of them, and it must also beat its basket from 2013 on (PF0). Chosen by the owner over "all" and "only from 2013" |
| D11 | Does the alarm stop the backtest? | No: its dates are reported. In paper and live it does (PF10) |
| D12 | 18.8 years, not the 20 of the evidence filter | Accepted by the owner: seven markets, instead of six with about 20 years |

## 3. Modules

| Module | What is done | Trials |
|---|---|---|
| M0 | Evidence, decisions, this plan | 0 |
| M0a | Study of the bar with invented markets; protocol v2.0, plan and sealed list | +1 to each counter open before v2.0 |
| Audit of old verdicts | Reading cards only, all of them with the same questions; nothing is run and no card is re-graded | 0 |
| M1 | Download and audit the seven funds and the Treasury bill rate up to 2025-11-30. No rule is computed | 0 |
| M2 | Basket engine and labels of v2.0, tested by hand cases and against the study's code, with a known-answer test in which a rule worse than its benchmark in Sharpe and in money cannot get "indications"; reviewer | 0 |
| M4 | Card, reviewer, seal, count from the signal alone, single run of E1 | 1 |
| M7 | Paper trading, only if E1 is labelled "indications" or "pass" | 0 |
| M8 | Close: table, summary, next list | 0 |

M3 of the draft became part of M0a. M5 and M6 were dropped with the second hypothesis.

## 4. Rules for the run

- One run of one variant. A technical failure before any result is seen allows a new launch, and it is logged.
- If a fund does not pass the audit, the work stops and the owner decides **before** any rule is computed.
- If the count of PF8 made before the run falls short, E1 is not run and its label is "not evaluable".
- After the result, no other window, fund, weight or signal is tried on the same history, whatever the label.

## 5. After the result

- **"Indications" or "pass":** E1 goes to paper, with how close paper must be to the simulation written first.
- **"Nothing":** there is no paper in this phase. The engine, the data and the bar stay. The study of the bar missed
  about 6 of 10 good strategies in its reference world, with an easier bar (how much easier was not measured), so "nothing" does not mean that trend following fails.
- No label justifies real money by itself (lab rule 7).

## 6. Out of scope

Shorts, leverage, single stocks, intraday data, currencies, coins inside the basket, and any combination of rules.

## 7. Reviewers

The reviewer reads this plan, the sealed list and protocol v2.0 before the merge; the basket engine; the card before its seal;
and the run before its pull request.

## 8. Hours

21 to 34 hours of work with paper, 17 to 28 without it (ESTIMATED), machine time apart. There are no dates.
