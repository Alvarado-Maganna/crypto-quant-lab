# Phase 9 sealed list, first group

Dated 2026-12-29. Changed after the review `review-phase-9-sealed-list-f9.md` and its check `review-phase-9-sealed-list-check-f9.md`, before it was sealed. **Two ideas run, each one alone, no team, in this order: 6-12 and then 2-7.** 2-3 and 2-4 were chosen too and wait (amendment 5, E4). The list and its order do not change after the first run (amendment 2, B1).

**Being on the list is not a yes for a download or a run.** Each download, each count and each run needs its own yes of the owner (`CLAUDE.md`).

## Already seen (PF1)

No price of the four ideas has been opened for this phase, and no published result has been read for their cards. But their history is not new to the lab:

- **Results read before:** those listed in `phase-8-sealed-list.md`, "Published results read before sealing", and in the notes of `trial-counter.md`. Most were read in summaries or extracts and none was verified.
- **Prices:** card 39 used SPY and other broad funds, graded from March 2007 to November 2025, with prices from 2006. SPY is the only market of 6-12 and one of the 16 of 2-7. EFA, also there, is a fund of developed markets outside the United States, so it is a relative of 2-7.
- **The S&P 500, by accident** (`39_trend_seven_markets.md`, section 2): its yearly average over 10 years, a table by year from 2019 to 2025 that may include it, its average from 1998 to 2011, and the advantage of some portfolios over the index from 2000 to 2024. It touches 6-12.
- **Relatives:** sector rotation by valuation, Shiller CAPE (row 12 of the list of Phase 8), and "value" of Asness, Moskowitz and Pedersen, long-short (the same list, and A1 of `phase-9-m4-bench-list.md`). They touch 6-12 and 2-7, which `phase-9-m4-finalists.md` marks as blind: no result of these two exact rules was read by whoever chooses.
- **The hint of 6-13,** without figures, which already added 1 to the counter. It comes from the same study as 6-12.
- **Accidental looks of the helpers:** one saw a result of 6-12, and another may have seen one of 2-7 (`phase-9-m4-finalists.md`, section 8). They do not choose.
- **The 4 doubtful results of OE1** are not in the counter. The cards also show the DSR with them (R3).

## Common to both

- Long only, no debt, no shorts. No other version, window, threshold or market is tried on the same history.
- **When.** Decision with the closes up to the last trading day of month m; trade at the open of the first trading day of month m + 1 (PF4). At every monthly open the account returns to its target weights.
- **Money outside the markets** earns the cash rate of PF3.
- **Costs:** 0.34 % per side, ASSUMED (PF5), and also at x 2.
- **Benchmark:** the same markets, equal weights, always held (PF7).
- **Last day:** the last trading day of November 2025. No later price is downloaded.
- **Both grades are shown,** with the percentiles of amendment 5 next to them.
- **No volatility cap** (PF10): neither published rule has one. OD1 allows it, and the card says so.
- **PF8 is counted with the signal alone, before the run.** With fewer than 30 months with a change the idea does not run and its label is "not evaluable".
- **Counter:** it is at 29 today. The reading of the study of each idea adds 1 and its run adds 1, so N is 31 for 6-12 and 33 for 2-7. It is more if something else is added before, and less if 6-12 is not read or not run.
- **The study of each idea is read just before its card** (amendment 4, G3). If it gives its advantage and it is zero or less after costs, the idea is not run and its reading counts.
- **Source of the prices:** chosen in the audit by how complete it is and by its dividends and splits, never by a return.
- **Before the first card is sealed,** the code that grades it receives the percentile of 99, with tests. Today `src/doors.py` has 95 fixed and `src/basket_grade.py`, 90.
- A tie is settled by the alphabetical order of the symbol.

| Order | Idea | Markets | First graded month | Later window (PF0) | Main study, and its last month of data |
|---|---|---|---|---|---|
| 1 | 6-12 | SPY or cash | February 1993 (394 months) | from January 2001 (299 months) | Shen (2002), December 2000 |
| 2 | 2-7 | EWA, EWC, EWD, EWG, EWH, EWI, EWJ, EWK, EWL, EWN, EWO, EWP, EWQ, EWS, EWU, SPY | September 2003 (267 months) | from January 2009 (203 months) | Muller and Ward (2010), December 2008 |

The first day of each window is the first trading day of its month. The audit of the data confirms the months. If a month has to change, the card says so and why (B1).

## 6-12. S&P 500 or cash: earnings yield minus bill yield

**Statement.** Leaving the S&P 500 in the few months in which it is very expensive against safe money, and only then, beats holding it always at equal risk, net of costs.

**Why it could pay.** When people are too optimistic they pay too much for stocks against what safe money gives. The one who pays is the one who buys then. The price of the rule is to miss rises that go on for years.

**Rule.**

1. **Earnings yield** of month m = earnings per share of the S&P 500 of the last four quarters, one month old, divided by the average price of the index in month m.
2. **Bill yield** of month m = average of the yields of 3-month Treasury bills in the last week of month m.
3. **Spread** = 1 minus 2, both in % a year.
4. **Threshold** of month m = 10th percentile, with linear interpolation, of all the spreads from January 1962 to month m, that of month m included.
5. If the spread of month m is above its threshold, all the money is in SPY during month m + 1. If not, all in cash.

**Readings of ours:** that month m is inside its own percentile, the linear interpolation, and cash at the rate of PF3 and not in 30-day bills as in the study. The study of 6-12 with invented data used the first two.

**Still open, and how it is closed.** A note, reviewed and committed **before any price of SPY or of the index is opened for this idea and before the signal is worked out**, fixes:

- the source of the earnings and of the average price of the index, and the kind of earnings (as reported or other);
- what "one month old" means: which quarters were already public at the end of month m. The free source fills the months between quarters with a straight line and has no publication dates;
- the source, the terms of use and the basis of the bill yields. DTB3 is on a discount basis and reaches back to 1954; DGS3MO, that of the cash, is on an investment basis and starts in 1981;
- what "the last week" is.

Each point is chosen by what exists and by what is closest to the sheet, never by a result or by the number of changes. In doubt, the choice that knows less. The note also says when each bill yield is published, so that none is used before. **Nothing of the note changes once it is committed.** If no source allows the rule, 6-12 does not run.

**Known before:** about 31 months with a change are expected and 30 are needed, so it may not reach them. The estimate comes from the 29 trades in 31 years of the study.

## 2-7. The five weakest of 16 markets in 54 months, held for 36

**Statement.** Holding the developed stock markets that did worst in four and a half years beats holding the 16 of them always at equal risk, net of costs.

**Why it could pay.** People react too much to bad years and stay away until the price is far below the value. The ones who pay are those who sell after years of falls. The price of the rule is long periods behind while the same leaders go on.

**Rule.**

1. At the end of each month, rank the 16 markets by their total return, dividends included, of the last 54 months.
2. One part out of 36 of the money buys the five with the lowest return, one fifth of the part each, and holds them for 36 months. Every month one part is renewed.
3. **Target weight** of a market = number of live parts that hold it / 180.
4. The first part is bought in October 2000 and the 36th in September 2003. The months of filling up are not graded (1.3.b). *[owner]* He confirmed this knowing that it favours 2-7.

**Readings of ours:** all the parts return to equal weights every month, as PF4 asks; the sheet does not say that. The 18 countries of the study are taken to be those of the list of MSCI, not checked in it. Norway and Denmark are left out because their funds are too young: a criterion that does not look at prices (`phase-9-m5-settings-note.md`).

**Known before:**

- In invented worlds the median is 30 to 46 months with a change. In the world with 30, only 52 % reach the 30 that are needed, so 2-7 may also end as "not evaluable".
- **Against it:** its authors chose the 54 months, the 36 and the five countries by comparing all the combinations inside the same data, and they call none the main one.

## Waiting, from the four that the owner chose

| Idea | Why it waits |
|---|---|
| 2-3, three strongest of nine sectors, with a market filter (not blind) | 37.58 % at percentile 99 in its worst world without an advantage |
| 2-4, strongest of five classes (not blind, relative of card 39) | 15.34 % at percentile 99; the limit is 15 % |

What would bring them back is in E4 of amendment 5. Their exact rules are in `phase-9-m4-finalists.md`. The second group (shorts and debt) has its own list, after its protocol version (amendment 4, G8).
