# Phase 6, amendment 2 (plan version 1.2)

> **Written** 2026-12-16 (M5), after the plan A runs (cards 31-33, all labelled "nothing") and **before** any ETH data is
> loaded in Phase 6, any pooling code is written and any plan B signal, round trip, cost or result is computed.
> **What it is.** `experiments/phase-6-plan.md` and `experiments/phase-6-amendment-1.md` are not edited. Plan version 1.2 =
> those two files plus this one. Where they differ, this file wins.
> **Adoption.** The assistant explained the changes to the owner in plain words and in a table; the owner delegated them
> ("dale, confio en ti", 2026-12-16) and adopts this file by sending the prompt that commits it.
> **Counter.** No rule of `docs/evaluation-protocol.md` changes, so there is no meta-trial. AM13 raises the ETH floor.
> **What does not change:** D10 (1d bars), D11 (models, variants and values of cards 25-27), D13, D14, PC1-PC4, gates (b)
> and (c), and every threshold of the labels.

Numbering continues after AM1-AM8 of amendment 1.

## AM9. Correction: what had already been seen (completes AM1)

1. **ETH funding was seen.** Notebook 05 (Phase 0) loaded and printed values of Binance USDⓈ-M ETHUSDT funding from
   2019-11-27 to 2026-11. It is the input of F6.2 on ETH. AM1 only named BTC funding.
2. **Notebook 16 used ETH 1d prices, not hourly returns.** ETH hourly returns were seen in notebooks 09 and 15. Cards 31-33
   repeat the old sentence; they are sealed and closed, and are not edited.
3. Also seen: ETH 1d prices in notebooks 01, 09, 15 and 16 (01 includes the volatility of a 50/50 BTC-ETH portfolio); ETH
   order book in 06-08; ETH 1-minute candles in 08.
4. **No notebook tested a buy or sell rule on ETH.** All of the above is descriptive.
5. Precision of D11 ("repeats 1d positions already seen in cards 25-27"): the **results** of the BTC sleeve were seen only
   for card 26. For cards 25 and 27 only the BTC **counts** were seen (28 / 13 and 30 / 16).
6. The results of cards 31-33 were known when this file and the plan B cards were written. No variant, model, window of
   test or threshold was chosen from them.

## AM10. Gate (a) for Binance spot ETHUSDT 1d

Gate (a)(i) asks for a last bar that opens at 20:00 UTC, which exists only for 4h bars. For ETHUSDT 1d the gate is:

| Criterion | ETHUSDT 1d is not clean if |
|---|---|
| (i) | the first bar opens later than 2017-08-18 00:00 UTC, or the last bar does not open at **2025-11-30 00:00 UTC** |
| (ii) | missing bars > 1 % of the expected bars (one per calendar day from the first bar to the last) |
| (iii) | any single gap > 3 calendar days |
| (iv) | any bar does not open at 00:00 UTC |
| (v) | compares nothing for 1d (unchanged) |
| (vi), new | any duplicated open time |

A bar with a missing or non-positive open, high, low or close, or with high < max(open, close, low) or low > min(open,
close, high), is dropped and counts as a missing bar for (ii) and (iii).

Failing any criterion ends plan B and leads to plan C (unchanged). **Disclosure:** notebooks 16 and 20 had already printed
0 gaps for this series, and 16 also 0 duplicates. This audit is a check that the file is the right one, not a blind test.

## AM11. Gate for the ETHUSDT funding

The plan says that the funding audited in notebook 20 "is used as is". No file with ETHUSDT funding **values** ends inside
the development window. The series is downloaded again for development only and audited (PC4). Print times are rounded to the
minute. The series is not clean if:

| Criterion | Fails if |
|---|---|
| (i) | the first print is later than 2019-11-28 00:00 UTC, or the last print is not 2025-11-30 16:00 UTC |
| (ii) | missing prints > 1 % of the expected ones (one every 8 h from the first print to the last) |
| (iii) | more than 3 days between two consecutive prints |
| (iv) | any print is not at 00:00, 08:00 or 16:00 UTC |
| (v) | any duplicated time or any undefined rate |

**If only the funding fails**, the pooled F6.2 card is "not run — data gate" (0 trials) and the other two plan B cards
continue, because they do not read funding.

## AM12. Training start of the pooled F6.2 card

Card 25 starts training on 2020-04-01. The ETH signal is first defined at the close of 2020-05-26 (DERIVED: first complete
funding day 2019-11-28, plus 180 past days), so that date would train inside the ETH warm-up and the code stops.

- **Rule:** the training start is the first day of the first calendar month that begins after the first day on which the
  signal is defined for **both** coins. Card 25 followed the same pattern (2020-03-09 → 2020-04-01).
- **Value:** **2020-06-01 for both coins**. If the audit shows missing prints that move the ETH date, the rule is applied
  again and the date is written in the card before the seal.
- The test window does not change: 2021-01-01 → 2025-11-30 (1,794 days). The first fold trains on about 6 months, less than
  in card 25. This is a limitation and is disclosed in the card.
- F8.1 and F4.3 keep their training starts (2018-04-01 and 2018-01-01); both coins have candles from 2017-08-17.

## AM13. ETH counter: from ≥ 1 to ≥ 2

PC3 opened the Binance ETHUSDT spot directional counter at ≥ 1 for the v1.2 meta-rule. The descriptive looks of Phases 0-2
(AM9) had no place in it. The BTC counter has a separate 1 for "Phase 1, N unknown", and the carry counter opened at ≥ 1
because funding had been looked at descriptively. By the same practice, **+1: the ETH counter is ≥ 2 before plan B**.

It does not change the N of any plan B card: a pooled experiment uses the highest counter among its coins (PC3), which is
BTC's (≥ 54).
