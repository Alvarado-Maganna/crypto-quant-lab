# Phase 6, amendment 1 (plan version 1.1)

> **Written** 2026-12-15 (M3), after reviewer R3 (`experiments/review-cards-f6.md`) and **before** cards 31-33 are sealed
> and before any round trip or cost of cards 31 and 33 is counted.
> **What it is.** `experiments/phase-6-plan.md` is not edited. Plan version 1.1 = that file plus this one. Where they
> differ, this file wins; it also wins over `experiments/cards-decisions-f6.md` (S1-S17), which is not edited either.
> **Adoption.** Proposed by the assistant, who explained AM2 and AM3 to the owner in plain words; the owner adopts it by
> sending the prompt that commits it.
> **Counter.** No rule of `docs/evaluation-protocol.md` changes, so there is no meta-trial. AM2 adds 7 trials that were
> run in Phase 1 and had no row of their own.

## AM1. Correction: what had already been seen (R3 H1)

The header of `phase-6-plan.md` (line 3) and `docs/evaluation-protocol.md` (line 71 and section 12, line 793) say that the
plan was written before any 4h, 1h or ETH prices or returns were loaded for research, and that only metadata had been
seen. **That is wrong.** Before Phase 6 the repo had already loaded and printed:

- **Notebook 12 (Phase 1):** a long/flat rule, close above the SMA of 20 bars, on BTC spot and on the perpetual, at 1h,
  4h, 1d and 1w, with returns, drawdowns, turnover (123 round trips per year at 4h), costs, break-even and a random
  benchmark; spot 2018-01-08 to 2026-11-16 and perpetual 2020-01-27 to 2026-11-16 (both reach into the seen block). It
  also printed the number of incomplete and empty 4h bars (38 and 16).
- **Notebooks 09, 15 and 16:** BTC and ETH hourly returns and their statistics; **01:** ETH daily prices.
- **Notebooks 05, 12 and 16:** values and statistics of BTC funding.

Consequences, stated as they are:

1. The choice of 4h bars and of the three models followed the catalog order and not a 4h result of these models, but it
   was **not blind**: the owner and the assistant had seen that a simple trend rule turned over much more at 4h and how
   it did after costs.
2. The thresholds of gate (a) were written after the repo had printed the 54 missing or incomplete 4h bars. The gate
   passed with a wide margin (0.30 % against 1 %). It is not re-graded.
3. No signal, count, forecast or result of cards 31, 32 or 33 on 4h market data had been computed.
4. No threshold, variant, window or gate changes because of this correction.

## AM2. Counter (R3 H2; replaces the starting value of plan D7 and the numbers of S15)

Protocol 5.2.e (a) sends directional BTC exposure on spot **and** perpetual to one counter, and I9 makes that counter
independent of the bar size. Notebook 12 evaluated one rule on 2 instruments x 4 bar sizes = 8 combinations. Spot 1d is
the rule already counted through notebook 17. The other **7** (spot 1h, 4h, 1w; perpetual 1h, 4h, 1d, 1w) had no row of
their own. Versions A-D of that notebook change timing and costs, not the rule: they add 0.

- **+7: the directional counter goes from >= 33 to >= 40**, before any plan A card.
- "Phase 1 (N unknown, counted as 1)" stays, for everything else in Phase 1 (for example the descriptive tables of
  notebook 10). The window of notebook 12 reaches the seen block; it is counted in full all the same.
- Direction of the change: a larger N makes criterion (ii) and the label **harder** to pass. Results of Phases 4 and 5
  are not re-graded; their "DSR <= x" remain valid upper bounds.

| Card, if it runs | Adds | N of the DSR | SR0 reference (DERIVED, informative) |
|---|---|---|---|
| F6.2 (31, or its 1h card) | 2 | **42** | 0.996 (SE 0.451) |
| F8.1 (32) | 10 | **50**, or **52** if an F6.2 card runs | 0.936 / 0.942 (SE 0.411) |
| F4.3 (33, or its 1h card) | 2 | **42**, +2 if an F6.2 card runs, +10 if card 32 runs: 42 / 44 / 52 / 54 | 0.908 / 0.915 / 0.942 / 0.948 (SE 0.411) |

## AM3. A2 cards: order and design (R3 H4 and question 9)

- A 1h card takes the place of its model in the D3 order (F6.2, F8.1, F4.3). For each model at most one card runs, 4h or
  1h, so "an F6.2 card runs" in AM2 means either of them. Every A2 preflight is finished before the first run of M4.
- A 1h card is the mechanical conversion of its 4h card: the same numbers in bars (D3.1) and S1-S17 and AM1-AM8 as they
  are, reading "1h" for "4h". In particular the percentile of F6.2 stays per bar (each funding sum then repeats on 8
  bars) and `min_periods` stays 180 bars (7.5 days). Nothing is re-chosen after seeing the 4h counts.
- Card 32 has no A2 route: with the ASSUMED rate of D14 it passes (b) and (c) by arithmetic.

## AM4. Seal check in the notebook (R3 H5)

The preflight notebook stops, before loading any data, unless (1) `src/`, `tests/`, `experiments/` and
`requirements.txt` have no uncommitted change, and (2) the Status line of cards 31, 32 and 33 contains "sealed".

## AM5. Twins (R3 H7)

Card 33 does **not** compute the twins agreement. It was informative only, no rule of Phase 6 defines it on 4h bars, and
the SMA(20 bars) at 4h was already seen (AM1). The report shows "not applicable" on intraday bars.

## AM6. Precision of S6 (R3 H10)

"Before printing any count" means any round trip, position change, cost or gate. The missing-funding counts (S7) and the
"assert_causal passed" lines may come first. After such a stop: the cause is reported; a set-up error (file, path, time
zone, join) is fixed and logged in section 8, adding 0; a change to a rule of a card follows S14 (+1 and a deviation).

## AM7. Lines of section 5 that are filled after the seal (R3 H11; completes S17)

The count table, the missing-funding counts, the run status and route, the start and end stamps of the preflight
(8.1.d), the pre-run and run commits (8.1.b), and which N of AM2 applies. Each card logs this in section 8 as a deviation
foreseen before the count (8.1.c). Nothing else in sections 0-5 changes after the seal, except Status and Related
notebook(s).

## AM8. Provenance of hashes (R3 H8, H9)

The hashes of governing documents are those of the Git blob: `git show HEAD:<file> | sha256sum`. The hash of the funding
file was computed on 2026-12-15 from the bytes of the file on the owner's disk, without opening it as data (M3 report 1);
it is the cache used by the preflight of card 25.
