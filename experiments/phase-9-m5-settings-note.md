# Phase 9, M5: where the settings of the rehearsals come from

Written on 2026-12-28, before any rehearsal. It explains `phase-9-m5-settings.json`. Every date comes from `phase-9-m4-data-inventory.md`; the number in brackets is the line of that file. No price was opened. The rehearsals use invented data: these settings only say how many months and markets each idea has.

**Status: to be checked before the first rehearsal.** See "Open points".

## How it was counted

- **A market has data** when a fund listed in the United States is active and gives 120 graded months or more with the signal of the rule. This criterion does not look at prices. All the markets that meet it are used, and the window starts with the youngest one.
- **`months`:** from the month after the first month end with the whole signal, to 2025-11.
- **`later`:** months after the last month of data of the study (from its sheet).
- **N = 29** for all: the counter at the commit of the finalists (27) plus the reading and the run (G2).
- **Rows and weights:** rows, those of the list of finalists. Weights, equal, except 1-2, 1-4 and 1-15: their rule gives 20 % to each class, shared equally among its markets.

## Ideas with settings: 9 of the 15

| No. | Idea | Markets used / of the study | Starts last (line of the inventory) | First month end | Signal complete | First graded month | `months` | Last month of the study | `later` |
|---|---|---|---|---|---|---|---|---|---|
| 2 | 2-2 | 9 / 10 | IYZ, 2000-05-22 (line 42) | 2000-05 | 2000-06 | 2000-07 | 305 | 2009-12 | 191 |
| 3 | 2-3 | 9 / 11 | XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY, 1998-12-16 (line 39) | 1998-12 | 1999-03 | 1999-04 | 320 | 2009-12 | 191 |
| 4 | 2-4 | 5 / 5 | GSG, 2006-07-10 (line 57) | 2006-07 | 2006-08 | 2006-09 | 231 | 2009-12 | 191 |
| 5 | 2-7 | 17 / 18 | NORW, 2010-11-09 (line 87) | 2010-11 | 2015-05 | 2015-06 | 126 | 2008-12 | 126 |
| 6 | 6-12 | 1 / 1 | SPY, 1993-01-22 (line 54) | 1993-01 | 1993-01 | 1993-02 | 394 | 2000-12 | 299 |
| 7 | 1-2 | 52 / 95 | EDEN, EFNL, 2012-01-25 (line 90) | 2012-01 | 2012-06 | 2012-07 | 161 | 2011-12 | 161 |
| 8 | 1-4 | 52 / 95 | EDEN, EFNL, 2012-01-25 (line 90) | 2012-01 | 2013-01 | 2013-02 | 154 | 2011-12 | 154 |
| 9 | 1-5 | 52 / 95 | EDEN, EFNL, 2012-01-25 (line 90) | 2012-01 | 2013-01 | 2013-02 | 154 | 2011-12 | 154 |
| 10 | 1-15 | 52 / 95 | EDEN, EFNL, 2012-01-25 (line 90) | 2012-01 | 2013-01 | 2013-02 | 154 | 2011-12 | 154 |

- **2-2:** no fund of durable goods was found. The match between funds and sectors is by similar names (block No. 2).
- **2-3:** real estate, XLRE (line 40), would give 118 months and communication, XLC (line 41), 86: left out. The filter uses SPY. The sheet does not give the last month of data of its page: that of the paper on which it is based was taken (**ASSUMED**).
- **2-7:** Denmark, EDEN (line 90), would give 112 months: left out. Its 18 countries are taken to be those of the list of MSCI of section 2.4 (**not checked** in the study). It is fully invested only 36 months after its first decision.
- **6-12:** the bill yields and the earnings go back before 1962, so the signal is complete when the fund starts.
- **1-2, 1-4, 1-5, 1-15:** 23 developed and 16 emerging stock markets, 1 government bond, 11 commodities and 1 real estate market. In 1-2, 1-4 and 1-15 one bond fund and one real estate fund take 20 % each. In 1-4 and 1-15 the "top half" of those two classes is always that single fund. Moving averages count the month end of the decision.

## Ideas that wait for data (G4): 6 of the 15

| No. | Idea | Why |
|---|---|---|
| 1 | 2-1 | The list of its 20 groups was not found, so it cannot be said that half of them have data |
| 11 | 2-6 | The list of its 70 countries was not found. It chooses among countries, and at least one left the market (Russia, two closed funds) |
| 12 | 6-1 | Its signal, the book-to-market ratio of each country, has no free history: 0 of 18 |
| 13 | 6-2 | 7 of 10 markets, but the last date of the consumer prices was not confirmed for eight of its ten countries (section 2.9; five of them are among the seven markets left). If it is confirmed: 225 months from 2007-03 (FXY, line 243), `later` 172 |
| 14 | 6-3 | 1 of 10 markets |
| 15 | 6-4 | 12 of 27 markets |

## Open points

1. **A later window as long as the whole one.** In 2-7, 1-2, 1-4, 1-5 and 1-15 every graded month comes after the study, so `later` = `months`. That is the true number, and `src/rehearsal.py` refuses it (it asks for a shorter one). The settings cannot run until this is decided. It only touches today's grade, not the order of the queue.
2. **Closed funds.** Of the 95 markets of 1-2, 1-4, 1-5 and 1-15, 14 have only closed funds. They are left out here. The filter (F1, Q4) speaks of things that can disappear: single funds, companies and coins. A commodity or a country is not one of them, so the four ideas go on. But the funds may have closed because their market did badly, and leaving them out may flatter a rule. The audit has to look at it. The strict reading of G4 would make 1-4, 1-5 and 1-15 wait, because they choose among the markets.
3. **6-12, earnings.** The free source fills the months between quarters with a straight line and has no publication dates. "One month old", as the rule says, could use figures not yet published. The audit has to settle it before a price is used.
4. **2-7, few months.** With the 16 oldest funds only, it would have 302 months and not 126. The criterion above was not changed for that.
5. **Real estate of the United States, IYR,** has the row of broad stocks in 2-4 and the dearer row in the four ideas of 95 markets, as in the list of finalists. A team with both kinds would be refused.
