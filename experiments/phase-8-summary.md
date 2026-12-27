# Phase 8 summary — The team

> Closed: 2026-12-27 (phase-close PR). Protocol v2.0 (`docs/evaluation-protocol.md`, sha256 `8098a365cfdfe32d9425a86ea24f704288b25814e613226ed861424cb3f3d572`); plan = `experiments/phase-8-plan.md` (`8d6b522b3ae6b803dfd9272399fd481f277f28146ab3fe7b4e59be4e550c9d19`); sealed list = `experiments/phase-8-sealed-list.md` (`77e2fea5800c3872b6f83f254a3af9880adc103ef3c5ec4f6bce2e03880ffaf2`). None was edited after its merge.
>
> Labels: MEASURED on real data (card 39 only: simulated accounts on real prices), SYNTHETIC (invented prices), DERIVED, ASSUMED. Figures are copied from the files of the repository, not computed again. Nothing is regraded.

## 1. Question and answer

**Question** (plan, section 1): does a simple trend rule close to published ones, long only and without debt, beat holding the same basket of seven
markets at equal risk, after costs?

**Answer:** not by the conditions written beforehand. The label is "nothing" and there is no paper trading. That does not show that trend
following has no value (section 4).

## 2. Mechanical verdict

| Card | Model | Window | Verdict | Label | Conditions of "indications" not met |
|---|---|---|---|---|---|
| 39 | E1, trend in seven markets, monthly, cap of 10 % on volatility | 2007-03 to 2025-11, 18.76 years | refuted; mixed: yes | nothing (DSR ≤ 0.481, N = 19) | DSR ≥ 0.80; percentile ≥ 90 (it had 88.1); Sharpe above the basket from 2013 on |

Simulated accounts of 1,000 U.S. dollars on real prices (MEASURED), net of ASSUMED costs × 1; errors and DSR are DERIVED
(`experiments/39_trend_seven_markets.md`, 7b and 7c):

| | E1 | Basket, always held | Basket with the cap, no signal |
|---|---|---|---|
| Final balance (USD) | 2,259.98 | 3,096.94 | 2,256.54 |
| Excess Sharpe ± SE | 0.426 ± 0.233 | 0.386 ± 0.232 | 0.331 ± 0.233 |
| Worst drawdown | 13.89 % | 43.48 % | 23.82 % |

From 2013 on, the excess Sharpe ratio is 0.380 for E1 and 0.449 for the basket.

**Trial counters:** directional BTC ≥ 67 → **68**; directional ETH ≥ 13 → **14**; BTCUSDT delta-neutral carry ≥ 2 → **3** (protocol v2.0, +1 each).
Traditional markets, long only: opened at ≥ 18, ≥ 19 with card 39, and **≥ 22** after adding the 3 published results of OE1.

**Holdout:** never opened, and there is no exception. That of card 39 stays closed for good. Accidental looks at some prices are declared in
`experiments/holdout-log.md`; they are not openings.

## 3. What each block gave

| Block | Data | Result | Where |
|---|---|---|---|
| M0 and M0a · Rules and bar | SYNTHETIC | Protocol v2.0 for baskets. In the study (N = 13, costs of 0.29 %) the bar recognized 40.42 % of the good rules of its reference world and let through up to 4.74 % without skill (point estimate; upper end of the interval 5.17 %). The final bar is stricter | `experiments/phase-8-m0a-results.md` |
| M1 · Data | real, no rule computed | Seven funds and the Treasury bill rate, audited up to 2025-11-28, with the limits of section 5 | `experiments/phase-8-m1-audit/report.md` |
| M2 · Engine | SYNTHETIC | Account, rule, grade and the only door to the audited prices | `docs/backtester.md`, section 14 |
| M4 · E1 | real | "nothing" (section 2) | `experiments/39_trend_seven_markets.md` |
| M7 · Paper | — | Not done: it needed "indications" | plan, section 5 |

M3 became part of M0a, and M5 and M6 were dropped before any data. The audit of the wording of old verdicts, which the plan lists, **was not
done**: it is reading only, and it stays pending.

## 4. What was learned

- **E1 fell much less and earned less.** The window has few large crises, so the smaller drawdown rests on few cases. How much of the result comes from
  them was not measured. Its advantage in Sharpe over the basket, 0.040, is small next to the errors of both, about 0.23. That is a rough guide: the error of
  the difference was not computed. The rule was above the basket in 58.4 % of the bootstrap samples.
- **"Nothing" says little about a modest rule.** Even in the easier study, about 6 of 10 good rules of the reference world were missed.
- **There is a gap between the goal and the bar.** The lab looks for a team of modest strategies, and each one has to pass alone.
- **Lowering the bar is not the way out:** it lets in more rules without skill. More years and more different bets are the candidates, and Phase 9 has to
  measure them.
- **The rehearsal pays.** It found a missing package before the real run.

## 5. What we got wrong or did late

None of these changes the label or a counter. With the other reading of OE1 the DSR would be lower (≤ 0.456 or ≤ 0.427), and the label the same.

- **M1 took more than twice its estimate** (log of the owner, outside the repository), with 11 reviews and 12 addenda: the first rules had gaps. M2 and M4 fixed beforehand which findings stop a step.
- **All seven funds failed the first audit of M1.** They passed with a third witness, under less strict rules decided knowing that they had failed. 126 closes
  and 19 first opens come from Yahoo (card 39, section 3).
- **The first draft of card 39 had one wrong statement and lacked three others of the sealed files.** The reviewer found them, and eight texts were corrected or
  added before the seal.
- **Card 39 does not pass the report checklist of the protocol:** raw kurtosis is not shown and the resizes are not reported apart. The next basket
  card has to show both.
- **The protocol did not say clearly how published results count once a counter is open.** 5.1, taken literally, leans towards counting them. For E1 the owner
  chose the reading more favourable to it (OE1), and the card says so. From now on: R3 of `experiments/phase-9-starting-rules.md`.

## 6. What Phase 9 receives

- **Starting rules,** decided before any search: `experiments/phase-9-starting-rules.md`.
- **Order:** the study of the team with invented data first; then the search for ideas, without a quota: those that meet the filter go on, be it none or ten.
- **Tools:** the basket engine and its grade, the audited prices, the study of the bar, and a launcher with its two logs (`scripts/run_phase8_m4.py`) to copy.
- **An idea seen after the result:** trend as protection in large crises. This history cannot test it. It needs its own yardstick and its own trial.
- **Pending:** a backup of `data/` (the audit rules do not allow the Phase 8 downloads to be repeated), the audit of old verdicts, and commands to seal, count and run.

The plan of Phase 9 is not written. Nothing here is a commitment.

## 7. Reproducibility note

| PR | Merged (UTC) | Merge commit |
|---|---|---|
| #54 · M0 and M0a | 2026-12-24 19:47:41 | `ec2ae574c9697dc7fd6c69211a9e46d13be5951b` |
| #55 · M1 | 2026-12-25 22:20:26 | `6c6029878017e7f7abcc2f67486f6af1924dc6d2` |
| #56 · M2 | 2026-12-26 20:11:54 | `dc25e52a82b607476e3955759438dac7b6395129` |
| #57 · M4 | 2026-12-27 20:00:38 | `65745eca0dd0512e116893b2555382c4e0bf8541` |

- Times are those of the merge commits.
- Card 39: seal `60a91b53e4703441a3349daa4e0308e778e60a51`, count and pre-run `b5da728b36648b06d738b68f135eb010383f06b5`, run
  `9d504d6c0c4d358bd745ab77073c022b5de52018`. One run, finished at the first launch.
- Sealed files: `experiments/sealed-files.json`, 107 entries, checked with `scripts/check_seals.py`.
- Tests: 2,952 collected.

## 8. Rules carried forward

- The holdout and the seen block stay untouched (protocol, section 10).
- Cards 22–39 are not regraded or rerun. No other window, fund, weight, cap or signal of E1 is tried on the same history.
- No threshold changes after seeing results (protocol 5.5).
- Counters never go down.
- **No result justifies real money.**
