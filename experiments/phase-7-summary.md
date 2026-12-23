# Phase 7 summary — Crypto season

> Closed: 2026-12-23 (phase-close PR). Protocol v1.3 (`docs/evaluation-protocol.md`, sha256 `76852be9bb3025e8f3ae42de3e8837582abfa6d8433f9c9a0dc2ebd0b50a84c9`); plan v1.2 = `experiments/phase-7-plan.md` (`b5c6c552f65bf84e67d00954d43c86e30ca56b72510240f4b242c39ee1d6b440`); sealed list v1.2 = `experiments/phase-7-sealed-list.md` (`7ed76f03e53ca88e1b719eec4a9a09acd65eca3be17af922c126dadc1b42dee4`); amendment 1 = `experiments/phase-7-amendment-1.md` (`cc55ea147c5af4ecec31d4043801f27ab5ca8f4c0bc570dad2e6ec01e1684ec0`). None was edited after its merge.
>
> Labels: MEASURED on real data (M3 only), SYNTHETIC (measured on invented prices: M1, M2, M4 and the hit-rate study of M6), DERIVED, ASSUMED. A SYNTHETIC figure says how a rule behaves in a market we built; it does not say that BTC is like that market.
>
> Figures are copied from the files of the repository, not computed again; section 3 names the file of each block. Nothing is regraded.

## 1. Question and analogy

**Question** (plan, section 1): with the current bar and no threshold changed, does the one hypothesis of a list sealed beforehand show indications of an edge on BTC, inside an attempt budget fixed beforehand? Whatever the answer, what do we learn and build for Phase 8 (other markets)?

**Answer:** no. The range rule is "nothing", and it also lost money. The sealed list and the attempt budget both ran out, so the season is over (plan, TC15). What was built and learned is in sections 3 to 6.

**Analogy:** the restaurant's trial season: a sealed menu, the judges' scale checked first, a practice kitchen with plastic food, two tickets for real ingredients, a freezer, and a clean kitchen at the end.

## 2. Mechanical verdict

The only card of the phase with real data. Label from `phase_label()`, copied from the card.

| Card | Model | Bars | Verdict | Phase label | N of the DSR / N_final | Conditions of "indications" not met |
|---|---|---|---|---|---|---|
| 38 | H1 range on BTC (`range_90`, `range_180`), long or flat | 4h (from 1h) | refuted, firm; mixed: no | nothing (DSR ≤ 0.002, N = 67) | 67 / 67 | dsr_min ≥ 0.80; pct_max_N ≥ 90; Sharpe at costs × 2 > 0; Sharpe without its best year > 0 |

**Numbers (MEASURED; random entries DERIVED), 2020-01-01 → 2025-11-30, 2,160 days, 1,000 USDT, costs × 1** (`experiments/38_range_4h.md`, sections 7 and 9):

| | Range | Random entries, same exposure (median) | Buy and hold |
|---|---|---|---|
| Final balance (USDT) | 628.82 | 1,355.19 | 12,594.54 |
| Sharpe ± SE | −0.213 ± 0.411 | 0.332 ± 0.409 | 1.007 ± 0.420 |
| Maximum drawdown | 43.95 % | 45.54 % | 76.63 % |
| Round trips | 67 | 67 | 1 |

The rule sits at percentile 8.5 of random entries with the same exposure. That is not evidence that the opposite rule works. Limits of the card (7f and 7g): BTC is studied because it survived; an additional slippage of 0 is ASSUMED; the entry filter was chosen after counting round trips on invented prices, without any return.

**Trial counters (never go down):** directional BTC ≥ 64 at the start → 65 (protocol v1.3) → **67** (card 38). ETHUSDT spot directional ≥ 12 → **13** (protocol v1.3). Delta-neutral carry ≥ 1 → **2** (protocol v1.3). Attempt budget (one attempt = one variant): up to 2, both spent.

**Holdout:** never opened. Card 33 was frozen without an exception. The seen block (2025-12-01 → 2026-11-30) was not touched.

## 3. What each block gave

| Block | Data | Result | Where |
|---|---|---|---|
| M0a · Rules | none | Plan, protocol v1.3 and sealed list, before any data. +1 to each counter | PR #47 |
| M1 · Power map and budget | SYNTHETIC | The bar accepts 37.5 % (95 % interval 35.4 to 39.6) of the markets where a rule has a true Sharpe of 1.5, and 0 of 2,000 where the rule has no edge. Budget: up to 2 attempts | `experiments/phase-7-amendment-1.md` |
| M2 · Myth kitchen | SYNTHETIC | Eight popular tricks, none passes the filter fixed before the run | `experiments/phase-7-m2-results.md` |
| M3 · Range on BTC | real | "nothing" (section 2) | `experiments/38_range_4h.md` |
| M4 · Volatility targeting | SYNTHETIC | It lowers the maximum drawdown against a twin with the same average size: by 7.9 points (7.5 to 8.3) when storms pay the same, and 2.9 points (2.6 to 3.2) when storms pay more | `experiments/phase-7-m4-results.md` |
| M5 · Card 33 | none | `donchian_55_20` on 4h bars frozen as a record, no holdout exception, by the owner's decision | `experiments/33_frozen_rule.md` |
| M6 · Lab polish | SYNTHETIC (hit rate) | Documents up to date, notebook template with plots, alarm and lock for sealed files, working commands | PR #52 |

## 4. What was learned

- **The bar does not reward luck, but it misses good rules.** With about six years of data and a true Sharpe of 1.5 it accepts fewer than 4 in 10. N barely matters: 38.2 % with N = 65 and 35.25 % with N = 80. P was measured for one fixed rule that is in the market half of the time; it does not describe every strategy. So more attempts do not help. More history or more independent markets should (DERIVED: the error of the Sharpe shrinks with more data); the map did not vary them, and Phase 8 has to measure it.
- **No trick created an edge in the invented fair market (SYNTHETIC).** The two hedges equal holding less, or selling and buying back, with more fees. The other six are bets on whether the market rebounds or runs in streaks, and which one it is decides how they end.
- **This range rule showed no edge.** It lost money, and costs do not explain the loss: they add up to 113.30 USDT and the account lost 371.18 USDT. The 95 % interval of its Sharpe (−1.019 to 0.593) still includes small positive values, so the run does not prove that the true Sharpe is negative. It says nothing about supports drawn by eye, other markets or short positions.
- **Volatility targeting is a tool for size, not a source of profit.** When storms pay more, it ends with less money than its twin (median 5,930 against 8,017 USDT); when they pay the same, with more (9,687 against 8,853). In the three markets it ends below buy and hold (SYNTHETIC, `experiments/phase-7-m4-results.md`).
- **The 30 % kill switch and the size have to be set together (SYNTHETIC).** With a volatility target of 40 %, between 98.1 % and 99.1 % of the invented accounts touch −30 % at some point; with 20 %, between 35.1 % and 47.1 %.
- **A hit rate alone proves nothing.** The range won 25.4 % of its round trips on BTC (MEASURED). In invented markets with no timing edge the same rule wins 24.5 % and 25.0 % when the mean return is 0, and 28.3 % and 29.7 % when buy and hold has a Sharpe of 1.007 (SYNTHETIC, medians), because it cuts losses near and waits for gains far away (card 38, section 8.4).

## 5. What we got wrong or did late

None of these changes a label, a number or a counter.

- **Missing plots.** Protocol section 11 asks for the equity curve and the drawdown. The notebooks of cards 31, 32, 33, 35 and 38 have no image. Card 38 says "no" in its checklist, and also "no" to the full metrics table, because the maximum of N random entries has no row; cards 31, 32, 33 and 35 do not carry the checklist. By section 11 an unticked box means that the experiment does not pass; none of the five ended in "pass". New notebooks start from `notebooks/TEMPLATE.ipynb`, which has both plots. The five are not run again.
- **A late check.** Protocol 8.1.b asks the reviewer to compare the pre-run and the run notebook. For cards 35 and 38 there was no record of it. It was done on 2026-12-23, after both cards were closed: only outputs and execution counts differ (`experiments/review-phase-7-m6-2-f7.md`, part B).
- **The M2 filter was uneven.** Its point 2 treated martingale and averaging down differently; with the same yardstick, martingale 1x would have passed. Counting only full exits does not measure a grid well. The note lists three more: point 3c is weak in the rebound market, point 6 mixes the trick with costs, and the Sharpe flatters a rule that wins often and loses a lot rarely. The answers of the filter stand; the next one is written better.
- **A sentence of the M2 note was too kind.** It says that "cut short" beats its twin "by nothing" before costs. In the fair market it is 0.017 **below** its twin (Sharpe; 95 % interval −0.031 to −0.002). The note now says so at its end, with the date.
- **The range came from a video.** We did not look for published evidence before sealing it. The proposal for the next list is evidence first.
- **Two texts to make precise.** (1) Protocol 8.1.c leaves free the Status, the related notebooks and sections 6 to 9 of a sealed card; `CLAUDE.md` and the alarm leave free everything from `## 6.` on, which includes the final checklist. The protocol prevails. (2) Lab rule 3 asks for purged validation with an embargo. The walk-forward has no embargo and does not need one, because it always trains before it tests (`docs/backtester.md`): **this is not a leak.** The embargo belongs to the purged k-fold of protocol 4.2, which was not used in this phase. Both texts go to the rules step of Phase 8.

## 6. What Phase 8 receives

- **Rules to decide before any data:** how to compare rules with different risk, a sample rule for portfolios that rebalance, the kill switch together with the size, the two texts above, and a check of how old verdicts are worded. That check regrades no card and runs nothing.
- **Tools:** the power map, two simulators for invented prices (`src/myths.py`, `src/vol_target.py`), the notebook template, and the alarm for sealed files. The engine still holds only 0 or 1 in one market: partial sizes and several assets have to be built.
- **The idea of card 33** (following trends), as a new hypothesis with its own rule and its own trial. "It almost passed" is not a reason to include it.

### Ideas of the season, with their dates

The sealed list asks for them here. **None was tested on real data in this phase, none is sealed, and writing them adds 0 trials.** They are ideas, not candidates that passed a filter. Dates are Mexico City time, copied from the owner's notebook of ideas, which is outside the repository; this table is their record here. An idea that goes to real data enters a new sealed list first and pays its trial.

| Date | Idea | Where it stands |
|---|---|---|
| 2026-12-21 | Market mood and news (positioning, scheduled events, text) | Waiting, low priority |
| 2026-12-21 | Buying pullbacks in leading stocks, with a tight stop | Waiting; needs stock data that include delisted companies |
| 2026-12-21 | EMA 9 > 21 > 50 trend on BTC, buying the pullback | Waiting; relatives already seen (SMA, TSMOM, Donchian) |
| 2026-12-21 | Price zones with a break and a retest, or a 1:1 target | Waiting, low priority |
| 2026-12-22, after the M2 results | One gauge that tells a market that rebounds from one that runs in streaks | Waiting; every threshold is a trial |
| 2026-12-22, after the M2 results | Tight stop with a trend signal and a small size | Waiting; needs partial sizes |
| 2026-12-22, after the M2 results | Grid with a brake | Waiting; first define how its steps are counted |
| 2026-12-22, after the M2 results | Pressing winners with fewer, larger moves | Waiting, low priority |
| 2026-12-22, before the range run | **One published trend rule on many markets** | First proposal for Phase 8 |
| 2026-12-22, before the range run | **Following the leaders** (relative momentum) | Second proposal for Phase 8 |
| 2026-12-22, before the range run | Extreme funding as a brake, not as a strategy | Waiting; card 31 is a relative |
| 2026-12-22, before the range run | The same rule on other coins | Waiting, low priority: they move like BTC |
| 2026-12-22, during the range run | Absorption in the order flow | Waiting, low priority; needs trade data |
| 2026-12-22, after the range result | Waiting for a pullback to buy the leaders | Waiting; only if following the leaders shows something |
| 2026-12-22, after the range result | Intraday trend on the Nasdaq | Waiting, outside Phase 8: needs intraday data, shorts and futures; very sensitive to costs |
| 2026-12-22, after the M4 result | Volatility targeting on a team of strategies | Tool for size, not a strategy |

The plan of Phase 8 is not written. Nothing in this table is a commitment.

## 7. Reproducibility note

- `main` before the close: `edc1d0649370dbe929939a7c4e280aa69008c076` (merge of PR #52).

| PR | Merged (UTC, as GitHub reports it) | Merge commit |
|---|---|---|
| #47 · M0a | 2026-12-21 18:25:28 | `27d0f115325250e1b7348dc7db92f7eff56ad5ac` |
| #48 · M1 and M0b | 2026-12-21 23:03:56 | `7efdbd7194ff19e8804e6e7036496708a29cb98c` |
| #49 · M2 | 2026-12-22 19:02:50 | `00aa6082e64fa98ce2dbff8acdbe73f166d125ae` |
| #50 · M3 | 2026-12-23 00:18:02 | `2c0d9bad0b7fd03abdafd3e6ef93a72e2a58deca` |
| #51 · M4 and M5 | 2026-12-23 03:49:20 | `0c5a2eeab5f27c5d369f0bf4b84893b3f1e1d96c` |
| #52 · M6 | 2026-12-23 05:44:06 | `edc1d0649370dbe929939a7c4e280aa69008c076` |

- Card 38: seal `6ca9107457b425477af39c6c15c2da2dc4ec60d2`, pre-run `d2c0fa60bb461546fda0fb53748e6c3967f4ec61`, run `050d00cd065175144c390b9de32c40745d395416`. One run, finished at the first launch.
- M2 pre-run `eff753eae1f937535e133b39aa6118f586a50b31`; M4 pre-run `dcfafcbee75df56b7c13921250f082a34241e487`, run `27e6149949fc15718588d692c159c1742450d84e`.
- Sealed files and their hashes: `experiments/sealed-files.json`, 76 entries, checked with `scripts/check_seals.py`.
- Tests: 1,523 passed on this branch on 2026-12-23 (synthetic data only).

## 8. Rules carried forward

- The holdout and the seen block stay untouched. No opening before 2027-12-01, and only for a rule with "indications" or "pass", or with an exception that the owner writes in the commit that freezes it (protocol, section 10, rule 8). No rule has an exception today.
- Cards 22–38 are not regraded or rerun. No other length, filter, exit or inverse of the range rule is tried because of its result.
- No threshold changes after seeing results. If one ever changes: a new protocol version, +1 to every open counter, and only for new tests (5.5).
- Counters never go down: directional BTC ≥ 67, ETHUSDT spot ≥ 13, carry ≥ 2.
- Unused attempts do not pass to the next season.
- **No result justifies real money.**
