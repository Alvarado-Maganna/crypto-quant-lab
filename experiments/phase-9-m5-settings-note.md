# Phase 9, M5: where the settings of the rehearsals come from

Written on 2026-12-28, before any rehearsal. It explains `phase-9-m5-settings.json`. Every date comes from `phase-9-m4-data-inventory.md`; the number in brackets is the line of that file. No price was opened. The rehearsals use invented data: these settings only say how many months and markets each idea has. Decisions 1, 2, 5 and 6 of the last section were taken by the author by delegation of the owner, to be confirmed by him.

## How it was counted

- **A market has data** when a fund listed in the United States is active and gives 120 graded months or more with the signal of the rule. This criterion does not look at prices. All the markets that meet it are used, and the window starts with the youngest one. When a market has several funds, the oldest active fund of its broad market is used.
- **`months`:** from the month after the first month end with the whole signal, to 2025-11. For a rule that fills up by parts, the months of filling up are warm-up and do not count (decision 2).
- **`later`:** months after the last month of data of the study (from its sheet), and never more than `months`.
- **N = 29** for all: the counter at the commit of the finalists (27) plus the reading and the run (G2). The counter went to 29 later, for two accidental looks; that does not change this N.
- **Rows and weights:** rows, those of the list of finalists. Weights, equal, except 1-2: its rule gives 20 % to each class, shared equally among its markets.

## Ideas with settings: 6 of the 15

| No. | Idea | Markets used / of the study | Starts last (line of the inventory) | First month end | Signal complete | First graded month | `months` | Last month of the study | `later` |
|---|---|---|---|---|---|---|---|---|---|
| 2 | 2-2 | 9 / 10 | IYZ, 2000-05-22 (line 42) | 2000-05 | 2000-06 | 2000-07 | 305 | 2009-12 | 191 |
| 3 | 2-3 | 9 / 11 | XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY, 1998-12-16 (line 39) | 1998-12 | 1999-03 | 1999-04 | 320 | not settled | none |
| 4 | 2-4 | 5 / 5 | GSG, 2006-07-10 (line 57) | 2006-07 | 2006-08 | 2006-09 | 231 | 2009-12 | 191 |
| 5 | 2-7 | 16 / 18 | 15 funds, EWA to EWU, 1996-03-12 (lines 68 to 82) | 1996-03 | 2000-09; full from 2003-09 | 2003-09 | 267 | 2008-12 | 203 |
| 6 | 6-12 | 1 / 1 | SPY, 1993-01-22 (line 54) | 1993-01 | 1993-01 | 1993-02 | 394 | 2000-12 | 299 |
| 7 | 1-2 | 52 / 95 | EDEN, EFNL, 2012-01-25 (line 90) | 2012-01 | 2012-06 | 2012-07 | 161 | 2011-12 | 161 |

- **2-2:** no fund of durable goods was found. The match between funds and sectors is by similar names (block No. 2).
- **2-3:** real estate, XLRE (line 40), would give 118 months and communication, XLC (line 41), 86: left out. The filter uses SPY. The sheet does not give the last month of data of its page. The paper on which it is based ends in 2009-12, but the page uses XLC, which exists since 2018-06-18, so it was written or updated later and may show newer data. So `later` is empty ("not possible"), the strict choice. The date has to be settled before its card.
- **2-7:** once the months of filling up are taken out, Norway, NORW (line 87), would give 91 months and Denmark, EDEN (line 90), 77: left out. Its 18 countries are taken to be those of the list of MSCI of section 2.4 (**not checked** in the study). It buys one part of 36 each month, so it is full only in its 36th month: decision 2.
- **6-12:** the bill yields and the earnings go back before 1962, so the signal is complete when the fund starts.
- **1-2:** 23 developed and 16 emerging stock markets, 1 government bond, 11 commodities and 1 real estate market. One bond fund and one real estate fund take 20 % each. The moving average counts the month end of the decision.
- **1-2:** every graded month comes after the study, so `later` = `months`.

## Ideas that wait for data (G4): 9 of the 15

| No. | Idea | Why | What would bring it back |
|---|---|---|---|
| 1 | 2-1 | The list of its 20 groups was not found, so it cannot be said that half of them have data | The list, and funds for half of it |
| 8, 9, 10 | 1-4, 1-5, 1-15 | They choose among the 95 markets, and 14 of those have only closed funds: the data leave out things that disappeared among which the rule chooses | A source with the prices of the closed funds |
| 11 | 2-6 | The list of its 70 countries was not found. It chooses among countries, and at least one left the market (Russia, two closed funds) | The list, and a source with the prices of the closed funds |
| 12 | 6-1 | Its signal, the book-to-market ratio of each country, has no free history: 0 of 18 | A history of that ratio |
| 13 | 6-2 | 7 of 10 markets, but the last date of the consumer prices was not confirmed for eight of its ten countries (section 2.9; five of them are among the seven markets left). If it is confirmed: 225 months from 2007-03 (FXY, line 243), `later` 172 | That date, and the prices of the closed Swedish fund: it also chooses among markets |
| 14 | 6-3 | 1 of 10 markets | Total returns of the bonds of four more countries |
| 15 | 6-4 | 12 of 27 markets | Two more markets, and the prices of the closed notes |

## Decisions and points for the audits

1. **Closed funds.** 1-2 goes on because it looks at each market by itself and does not choose among them. Its 14 markets with only closed funds are left out, and those funds may have closed because their market did badly: its audit has to look at it.
2. **2-7, the months of filling up are warm-up.** Protocol 1.3.b says that the metrics start after the warm-up, because there the rule is forced to be flat. While 2-7 fills up it is forced to have a part in cash, so those 35 months do not count. This is a rule already in force and not a new criterion: the 120 months did not change.
   - It replaces an earlier decision of the same night, which kept 17 markets and 126 months, with the months of filling up graded.
   - **It favours 2-7:** 267 months and not 126. The owner has to confirm it knowing this.
   - The same reading holds for every idea that fills up by parts (2-1, if it comes back). None of the other five does.
3. **6-12, earnings.** The free source fills the months between quarters with a straight line and has no publication dates. "One month old", as the rule says, could use figures not yet published. Its audit has to settle it before a price is opened.
4. **Real estate of the United States, IYR,** has the row of broad stocks in 2-4 and the dearer row in 1-2, as in the list of finalists. A team with both would be refused.
5. **`later` of 2-3** is empty until the last month of data of its page is known. This changes only the grade of today, not the open door nor the queue.
6. **Pending before the card of 1-2 or 2-7,** in `src/basket_grade.py` (the rehearsals do not use it):
   - `_later_position` refuses a later window that starts in the first graded month, which is the case of 1-2.
   - `grade_basket` compares with a basket of equal weights, and that of 1-2 gives 20 % to each class.

## Note of 2026-12-28, after the rehearsals: the restarts

Local time (UTC-6). The settings, the root seed and the code were the same in every start, and the result does not depend on the number of workers.

| Start | Workers | What happened |
|---|---|---|
| 13:11 | 1 | Stopped at about 13:47, to go faster: the first idea was not finished after 35 minutes. Approved by the owner |
| About 13:47 | 4 | Stopped after about 2 minutes: only about 0.5 GB of memory was free |
| 13:48:41 | 3 | Wrote 002 to 006. Stopped at 14:50:54, as planned, before 007 was written: with 52 markets it needs one worker |
| 14:51:08 | 1 | Wrote 007. Finished at 15:18:07 |

**No result had been written or seen before the first two stops:** the folder of the outputs was empty both times. The outputs 002 to 006 were committed before 007 started, without reading their results. Each idea has one output, from one complete run. 002 to 006 come from commit `1866469e9e84157ad49a2f37323f22487d9810b3` and 007 from `ccd45b1e8af83546495628c0670a29dcb75c16db`.

## Note of 2026-12-28: decisions of the owner

He confirmed the decisions taken by delegation: 1-2 stays among the finalists, 2-5 and 4-5 wait, 1-4, 1-5 and 1-15 wait, the members of a stopped team do not run alone, and 2-7 is graded for 267 months, knowing that this favours it. He also confirmed decisions 1, 5 and 6 of the section "Decisions and points for the audits": 1-2 goes on without its 14 markets that have only closed funds, `later` of 2-3 stays empty until the last month of data of its page is known, and the points of `src/basket_grade.py` are settled before the card of 2-7.

After seeing the queue, and before any price of these ideas was opened or their published results were read for their cards, he chose the ideas for the sealed list of the first group: 6-12, 2-3, 2-7 and 2-4, each one alone, in the order of the queue. No team. These marks stay: 2-3 is "not blind" (A2 of the bench list), and so is 2-4 (relative of card 39, G5). A helper of the search saw a result of 6-12 by accident (`phase-9-m4-finalists.md`, section 8, notes of place 6), and another one may have seen one of 2-7 (same section, notes of place 3: the study is not named with certainty). Those helpers do not choose, and reading the studies was their task, so nothing is added to the counter (section 7 of `phase-9-m4-finalists.md`).

He had first chosen 2-2 and not 2-3, on the advice of the author. The author had not looked at the yearly costs estimated in the sheets: about 7.3 % for 2-2, 6.5 % for 2-4, 3.4 % for 2-3, 2.2 % for 1-2, 0.3 to 0.6 % for 6-12 and 0.2 % for 2-7. For 2-2 and 2-4 this is the estimate made from the rule. Their sheets also give about 2.7 %, from the highest turnover that the paper names for its portfolios, doubled; the higher figure was used. The queue does not show them, because its advantage is net of costs. 2-4 stays because, of the four chosen, it is the only one that can also hold 10-year government bonds or commodities.

2-2 and 1-2 do not run in this phase. The list is not sealed yet.

Second group (shorts and debt, G8): he leaves none of the 16 ideas out, and names no team. This is written before the first reading or run of the first group.

He accepts, as a proposal, the door that the study of shorts and debt chose: DSR >= 0.50 and percentile >= 97.5 (`experiments/phase-9-short-bar/tables.md`, commit `95de5beaf6201671225bd9609d477df60ba7afb5` of the branch `feat/phase-9-short-bar`, not merged yet). It is not in force until a protocol version says so, and that version is written after the four ideas of the first group.

## Note of 2026-12-28, after the review of the run of shorts and debt

Note on the limits of that door (`experiments/phase-9-short-design.md`, V3, V3b and V5): it is not for "slow" (6-9, 6-10 and 6-11), whose worst upper end is 17.18 %, over the limit of 10 %, so these three wait for "no grade". It recognizes 2.7 % of the good "neutral" rules that earn because some markets always pay more. The comparison with other markets recognizes 39.8 % of them, but it cannot be used on real markets until an adjusted version has its own study. The study adds 0 trials, gives no verdict and gives no permission.

Precision on V2 and V8 of the design: in the crisis worlds the timing of "value" loses between about 0.5 and 0.8 % a year, depending on the world. It passes less often than in the "fat" worlds when the mean is 0.3 or more, but not when it is 0. In 6 of the 8 crisis worlds it still passes more often than a random signal.

`run.json` does not record SciPy. The environment had SciPy 1.18.1 when the run was reviewed, on the same day.

## Note of 2026-12-29: what the sealed list changes here

The owner raised the limit for luck of the open door from 10 to 15 % (`phase-9-amendment-5.md`). Of the four ideas that he had chosen, 6-12 and 2-7 run, in that order, and 2-3 and 2-4 wait (`phase-9-sealed-list.md`).

The two pending points of `src/basket_grade.py` (decision 6) do not touch 2-7: its later window does not start in its first graded month, and its basket has equal weights. They stay pending for 1-2. What both cards need before they are sealed is that the code receives the percentile of 99.

From this commit on, this note is in the group `append_only` of `sealed-files.json`: dated notes are added and old lines are not changed.
