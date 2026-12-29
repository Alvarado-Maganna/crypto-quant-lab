# Phase 9 sealed list, first group

Dated 2026-12-29. **Two ideas run, each one alone, no team, in this order: 6-12 and then 2-7.** 2-3 and 2-4 were chosen too and wait (amendment 5, E4). The list and its order do not change after the first run (amendment 2, B1).

**Being on the list is not a yes for a download or a run.** Each download, each count and each run needs its own yes of the owner (`CLAUDE.md`).

No price of the four ideas has been opened for this phase, and no published result has been read for their cards. A helper of the search saw a result of 6-12 by accident, and another one may have seen one of 2-7 (`phase-9-m4-finalists.md`, section 8). The lab has already used SPY and other broad funds in card 39, so the years of SPY are not new to it.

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
- **Counter:** it is at 29 today. The reading of the study of each idea adds 1 and its run adds 1, so N is 31 for 6-12 and 33 for 2-7, or more if something else is added before.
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

**Readings of ours:** "one month old", that month m is inside its own percentile, the linear interpolation, and cash at the rate of PF3 and not in 30-day bills as in the study. The study of 6-12 with invented data used the second and the third.

**Fixed by the audit, before any price of SPY is opened and before the signal is worked out:** the sources of the earnings and of the daily closes of the index; which earnings were already public in month m (the free source fills the months between quarters with a straight line and has no publication dates); what "the last week" is; and the source and terms of use of the bill yields. If the doubt cannot be settled, the later date is used, the one that knows less. If no source allows it, 6-12 does not run.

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

**Known before:** in invented worlds the median is 30 to 46 months with a change. Before its card, the pending points of `src/basket_grade.py` are settled.

## Waiting, from the four that the owner chose

| Idea | Why it waits |
|---|---|
| 2-3, three strongest of nine sectors, with a market filter | 37.58 % at percentile 99 in its worst world without an advantage |
| 2-4, strongest of five classes | 15.34 % at percentile 99; the limit is 15 % |

Their exact rules are in `phase-9-m4-finalists.md`. The second group (shorts and debt) has its own list, after its protocol version (amendment 4, G8).
