# Phase 7 plan — Crypto season

> Version 1.2, 2026-12-21 (1.0 was the text reviewed by R1, section 9 says what changed; 1.2 only clarifies three wordings of 1.1). Written without data. It is committed in the same pull request as protocol v1.3 and `experiments/phase-7-sealed-list.md`, after the independent review R1, **before the power map runs and before any real data is loaded for this phase.** Once merged it is not edited: any change is a numbered amendment, written before the step it affects.
> Sources: `experiments/phase-6-summary.md` §5 (blocks 0–7), protocol v1.3, `experiments/phase-5-plan.md` D10, `experiments/phase-6-plan.md` D5 and D13 (not edited).

## 1. Question

With the current bar and no threshold changed, does the one hypothesis of a list sealed beforehand show indications of an edge on BTC, inside an attempt budget fixed beforehand? Whatever the answer, what do we learn and build for Phase 8 (other markets)?

Output: one mechanical label for the card (TC9), the power map, the myth notebook and a frozen card 33. **No result of this phase authorizes real money.** "Indications" or "pass" leads to paper trading, never to money directly.

## 2. Owner decision and disclosures

The owner's decision (crypto season, blocks 0–7) is quoted verbatim, with its translation, in `experiments/phase-6-summary.md` §5. On 2026-12-21 the owner delegated the decisions below: "confio en ti lo dejo a tu consideracion" ("I trust you, I leave it to your judgment").

What was already known when this plan was written:

- The results of experiments 22–36. The best Sharpe seen for a rule of cards 31–33 and 35 is 1.131 (card 33, label "nothing"); card 26 had reached 1.169 on 1d bars ("not evaluable").
- A quick calculation without data: with about 6 years and N = 64, passing the DSR (0.95) would need an annual Sharpe of about 1.65 (DERIVED under assumptions). The reference Sharpe of 1.5 in section 4 was chosen knowing it.
- Two hand calculations by R1, checked again before this version: with normal tails and N = 69, a DSR of 0.80 ("indications") needs an observed Sharpe of about 1.34; and, with constant volatility, a long/flat rule avoids "mixed" against buy and hold only if it is in the market at least about 27 % of the time with a Sharpe of 1.5, 38 % with 1.33 and 62 % with 1.131. The reference market of section 4 was written knowing them. **P had not been computed and the power map had not been run.**
- Relatives of the range idea (H1):
  - Card 24 (F4.4, z-score −2 / 0) also buys after a fall. The catalog gives F4.4 the same economic reason as H1 (whoever sells in a hurry pays for liquidity), so H1 may be one more version of that family.
  - Cards 27, 33 and 36 (F4.3, Donchian channels) use past highs and lows as levels, but buy when the price breaks above the channel. Counts seen: 30 and 16 round trips on 1d (card 27), 172 and 82 on 4h (card 33), 33 and 18 effective with ETH (card 36). Result seen: card 33.
  - Two features of F8.1 (cards 26, 32 and 35) measure the distance to past highs: `x3 drawdown200` and `x4 dist_high20`. Their Sharpe as single-feature benchmarks was seen.
  - Notebook 16 measured a variance ratio of 0.881, a hint of reversal inside the day.
- Volatility targeting on random entries (notebook 11), with resampled real returns and a target that used the full-sample median. It adds 0 trials here: the entries were random, so no rule on BTC was graded, and this phase does not take the idea to real data. If a later list does, that look is counted then.

Two changes from the owner's original blocks:

- Block 4 (risk on top of buy and hold) moves from real data to synthetic data. Reasons: the engine does not support fractional size, and an always-long rule has one round trip, so it could not be evaluated (N5).
- Block 3 (range with hedging) is tested **without the hedge**, as long or flat, because the engine holds 0 or 1 (section 5).

## 3. Decisions

| # | Topic | Fixed rule |
|---|---|---|
| TC1 | Order | M0a rules → M1 power map (block 1) → M0b budget number → M2 myth kitchen (block 2) → M3 range card and run (block 3) → M4 volatility targeting, synthetic (block 4) → M5 freeze card 33 (block 5) → M6 polish the lab (block 6) → M7 close (block 7). No step starts before the previous one is committed |
| TC2 | Sealed list | `experiments/phase-7-sealed-list.md`: one hypothesis with real data. Nothing is added, replaced or reordered. A myth that deserves real data goes to the **next** sealed list |
| TC3 | Counters | Protocol v1.3 adds 1 to each counter (5.5): directional BTC ≥ 65, directional ETH ≥ 13, carry ≥ 2. Each variant that runs adds 1, and each refitted benchmark adds 1 (5.1). Cards not run add 0 |
| TC4 | Attempt budget | Section 4. The rule is fixed here; M0b only applies it. Hard cap: **4** attempts. The range card has no refitted benchmark, so attempts = variants |
| TC5 | Windows | Binance spot BTCUSDT. Development 2017-08-17 → 2025-11-30; out-of-sample 2020-01-01 → 2025-11-30, which gives 2,160 daily returns (2025-11-30 gives only the last price). Seen block (2025-12-01 → 2026-11-30) and holdout (from 2026-12-01) untouched; no holdout opening before 2027-12-01 |
| TC6 | Bars | **4h**, built from the audited 1h klines. Reason: more bars give more round trips for N5, and the 1d counts already seen for channel rules were near or below 30. It is chosen knowing that card 33 (4h) was the best rule of Phase 6. No 1d version and no 1h |
| TC7 | Gates | (a) the card uses the BTCUSDT 1h klines audited in Phase 6 M1, checked by sha256; another file → the card is not run; (b) every variant ≥ 730 days and ≥ 30 round trips; (c) annual cost ≤ 25 % at costs ×2, per variant, formula of Phase 6 D5. One variant that fails → the card is not run. **No redesign** |
| TC8 | Round trips | Counted from the signal whenever possible. If they must be estimated, gate (b) uses the estimate divided by 5 (the worst overestimate seen was 4.4 times, card 32) and gate (c) uses the full estimate. New cards only |
| TC9 | Label | `phase_label()` with the rules and thresholds of `phase-5-plan.md` D10, unchanged. N of the DSR and N_final = the directional BTC counter after the card. **"Mixed" is measured against buy and hold**, never against another benchmark: the card names buy and hold as the benchmark of protocol 8.4.b. A range rule that spends little time in the market can therefore end in "nothing" even with an edge; the card says so before the run |
| TC10 | Hedge | None: long or flat. Section 5 |
| TC11 | Synthetic work | M1, M2 and M4 use synthetic data only and add 0 trials (protocol 5.1). No parameter is calibrated by loading price files in this phase; any figure taken from earlier work in this repository is cited |
| TC12 | Volatility targeting | M4: synthetic data, exposure capped at 1x, target without future information; window and target written before the run. A resize is not a round trip but pays costs (protocol, section 2) |
| TC13 | Freezing card 33 | M5: rule, parameters, code commit and hashes. Freezing is not opening. Its label is "nothing", so the holdout stays closed to it. The owner may write an exception only in the same M5 commit, with its window (protocol, section 10, rule 8); without it, the card is frozen as a record and no holdout window is fixed, because the holdout stays closed to it. Nobody looks at how it did after 2025-11-30 |
| TC14 | Runs | Sealing, pre-run commit without outputs, single run, code pin and failure rules as in Phase 6 (T and W decisions, amendments 3–4), rewritten for one card in the M3 decisions file |
| TC15 | End of the season | When the list or the budget runs out, whichever comes first. Unused attempts are lost |
| TC16 | Version in code and template | The M1 pull request moves `PROTOCOL_VERSION` to "1.3" before any report is generated, adds a test that compares it with the version written in the protocol, and updates `experiments/TEMPLATE.md` to v1.3. The M3 card is written from the updated template |

## 4. Budget rule (TC4)

M1 measures one number, **P**: the probability that a strategy with a **true net annual Sharpe of 1.5** is labelled "indications" or "pass" by the unchanged rules of TC9, with 2,160 daily returns and **N = 69** (65 plus the cap of 4).

| P | Attempts allowed | Declared in the card before the run |
|---|---|---|
| P ≥ 50 % | up to 4 | — |
| 20 % ≤ P < 50 % | up to 2 | "nothing" says little |
| P < 20 % | 1 | "nothing" says almost nothing |

- **The table is a policy, not a measurement:** a bar that detects less gets fewer attempts. P is measured for **one fixed rule**; it does not measure a search among variants. Changing N from 65 to 69 barely moves the bar.
- **What counts as accepted:** the simulated run meets every numeric condition of "indications" (rule 3 of D10: N5, DSR ≥ 0.80, percentile ≥ 90 against the maximum of N, Sharpe > 0 at costs ×2, not mixed against buy and hold, Sharpe > 0 without its best year). No card criteria are needed. A run that would be "pass" but fails one of these is not counted, which can only lower P.
- The map measures the bar. It changes no threshold.
- M0b = amendment 1: P, its interval and the resulting budget, committed before M2.

**Reference market, fixed here before any P is computed** (one; other markets are informative only)

| Input | Value | Label |
|---|---|---|
| Days | 2,160 daily returns, with calendar years as in the out-of-sample window | from TC5 |
| Buy and hold | true annual Sharpe 1.007 and annual volatility 61 % | DERIVED from card 33: Sharpe 1.007 and 1,000 → 12,594.54 USDT |
| Tails | Student t with 5 degrees of freedom (raw kurtosis 9), scaled to that volatility; no skew; constant volatility | ASSUMED |
| Time in the market | 50 % on average, long or flat | ASSUMED: from support to resistance about half the time |
| Round trips | 60 on average; lengths in and out of the market drawn at random (geometric) | ASSUMED |
| Edge | a higher mean return on the days in the market, and a lower one outside, so that buy and hold keeps its mean and the rule's true net Sharpe is 1.5 | definition |
| Costs | spot, 20 bps per round trip (×2 = 40 bps); the 1.5 is after the base costs | protocol 2.1 |

- **Repetitions:** 2,000 simulated markets; 1,000 repetitions of the maximum of N random inside each one; seed 20261221. The 95 % interval of P is Wilson's. If it contains 50 % or 20 %, the **smaller** budget applies.
- **Speed:** the current engine would need too many hours. M1 may use a faster implementation only if, before P is computed, a committed test shows that it gives the same numbers as the engine's functions (`src/report.py`, `src/metrics.py`) on small cases. It is a faster calculation, not an approximation. If it is still too slow, M1 stops and a numbered amendment fixes the change before any P, partial or not, is seen.
- **Code error after P:** it is shown with a failing test, committed before the new calculation. Both values of P are reported and the **smaller** budget applies.
- **Informative, never changes the budget:** a strategy with no edge; N = 65 and 80; time in the market of 25 % and 75 %; normal tails.

## 5. Hedge (TC10)

- The range is tested **long or flat (0 or 1)**, without the hedge of the owner's original idea. The card says so.
- Reason: with both legs at the same price and resized at the same times, "long 1 plus short h" earns the same as "long 1 − h". A full hedge (h = 1) equals exiting; a partial hedge equals holding less, which the engine cannot do and this phase does not test. Costs, funding and the spot–perpetual basis are outside this comparison; two legs pay more fees.
- M2 shows it on synthetic prices for h = 0.25, 0.5, 0.75 and 1. It is a demonstration, not a gate: a difference above 1e-9 on any bar is a bug to fix.

## 6. Out of scope

Holdout and seen block; re-grading cards 22–36; threshold changes; real money; leverage; short positions, two legs and fractional size in the engine; coins other than BTC; 1h bars; BTC on another exchange.

## 7. Reviewers (when the owner asks)

R1 this plan, v1.3 and the list, before the commit · R2 the power map code, before it runs · R3 the range card, before the seal · R4 the range notebook, before it runs.

## 8. Hours (ESTIMATED, machine time apart)

15–23 h; 23–35 h with a 1.5× buffer.

## 9. Review R1 and how it was applied

`experiments/review-phase-7-plan-f7.md` (19 findings, on version 1.0 of this plan and of the list).

- **Accepted:** 1 → rule 8 (window and exception fixed when the rule is frozen) · 2, 3 → section 4 (reference market, repetitions, speed) · 5 → TC9 · 6 → protocol 5.2.e (b) · 7 → section 5 · 8 → section 2 and the list · 9 → TC6 and the list · 10 → protocol 5.1 · 12 → the list · 13 → rule 8 · 14 → protocol 5.2.e (a), 5.2.f, I9 · 16 → section 4 · 18 → I9 and the trial counter · 19 → TC7.
- **Accepted in part:** 4 (the table is declared a policy; P is not measured for a search) · 11 (zero tolerance, hit rate and cost of resizes; leaving the market for one bar stays a round trip, because it pays both sides; two legs keep the definition of 4.3.b) · 15 (declared in the trial counter; the carry counter is not recomputed) · 17 (TC1 now maps steps to blocks; M2 was already described).
- **Not accepted:** the part of 8 that says the bound of "1.131" was not stated. It was; the 1.169 of card 26 is now stated too.
