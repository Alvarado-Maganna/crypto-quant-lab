# Short check before the rehearsals (feat/phase-9-m4-search, HEAD 657e7075e2980bfe014a310ffeff5807bcdc4d74)

**Verdict: no STOP. The code line, the numbers, the weights, the rows, the markets and N are right.** One point (H1) should be decided before number 5 is rehearsed, because E6 allows one run for each idea.

## Findings

**H1. High: 2-7 (number 5), the 35 months in which it is still filling up count as graded.**
- **Place:** `experiments/phase-9-m5-settings.json`, number 5 (`months` 126), and `experiments/phase-9-m5-settings-note.md`, bullet "2-7" and decision 2.
- **Why:**
  - The sheet says "Always invested after the first 36 months": the rule buys one part of 36 each month.
  - The first part is bought for 2015-06, so the rule is full only from 2018-05.
  - Protocol 1.3.b says that metrics start after the warm-up, because a rule forced to be flat is judged unfairly. Here it would be forced to be partly in cash, against a basket that is full.
  - The note states the fact, but not that it is a choice, nor what it changes.
- **What it changes (my calculation, to 2025-11):**

| Markets | From the first part | From when it is full |
|---|---|---|
| 17, with NORW | 126 (current value) | 91, under 120 |
| 16 oldest | 302 | 267 (first graded month 2003-09) |

- If the filling months are warm-up, the note's own criterion ("120 graded months or more") drops NORW. Number 5 becomes 16 markets, `months` 267, `later` 203.
- That moves its place in the queue. It also bears on decision 2 of the note, which says that the criterion was not changed after seeing which idea it helps.
- **Fix:** before the run, write the choice in the note with its reason from 1.3.b.
  - (a) The filling months are warm-up: remove NORW, `months` 267, `later` 203.
  - (b) They are graded: keep 126, and say why 1.3.b does not apply and that this hurts the rule.
  - This is a method decision for the owner, or for the author by delegation. I do not choose.
  - No other idea of the six is affected: the others can hold their full position from the first graded month.

**M1. Medium, does not block the rehearsals: the real grader still has the old limit.**
- **Place:** `src/basket_grade.py`, `_later_position`: `if later <= names[0]: raise ValueError("the later window must start after the first graded month ...")`.
- **Why:** for 2-7 and 1-2 the later window starts in the first graded month, so a real card would be refused. `src/rehearsal.py` does not call this function, so the rehearsals are not touched.
- **Fix, before the first card of either idea:** change `<=` to `<`, correct the message, and add a test with `later` equal to the first graded month (same Sharpe ratios in both windows, `later_start` equal to the first session). Or write it now as pending, next to the case without a later window that the protocol already asks for.

**M2. Medium to low: `later` of 2-3 (number 3) rests on an assumption that may be wrong.**
- **Place:** the note, bullet "2-3", and `later` 191.
- **Why:** its source is a web page that uses 11 sector funds. One of them, XLC, exists since 2018-06-18, so the page was written or updated after that date. If it shows data later than 2015-11, fewer than 120 months are left and there is no later window. The note marks it ASSUMED, but does not give this clue.
- **Effect:** only "today's grade" of number 3. Neither the open door nor the queue changes.
- **Fix:** add the clue to the note and say that today's grade of number 3 is provisional. The strict alternative is `later: null` ("not possible"). The date must be settled before its card.

**L1. Low: the choice between several funds of one market is not written.**
- **Place:** the note, "How it was counted".
- **Why:** China uses GXC and not the older FXI. Indonesia, Norway and India also had more than one candidate. No setting changes, because EDEN and EFNL fix the window of 1-2 and NORW that of 2-7.
- **Fix:** one sentence with the criterion (for example, the oldest active fund of the broad market), before any price is opened.

**L2. Low: memory.** Number 7 has 52 markets, and `scripts/run_rehearsals.py` asks for `--workers 1` above 40. The default is 4, about 6 GB by its own figure. **Fix:** start the whole file with `--workers 1`. The result does not depend on it.

**L3. Low, for later: the basket of 1-2.** `grade_basket` in `src/basket_grade.py` builds an equal-weighted basket (`always / closes.shape[1]`), while 1-2 has 20 % per class. The rehearsal does use the right weights. **Fix:** note it as pending before its card.

## 1. The line of code

- **Right.** With `later == months`, `net[:, -n:]` is the whole window. The basket condition is then the one already in `base`, so it adds nothing. Nothing else in the calculation uses the limit.
- **Other dependents:** in `src/rehearsal.py`, `idea_case` and `team_case` use the same function, and `_without_later` is not affected. The only other place with the old idea is M1.
- **Tests:** they cover 119 and 226 refused, 225 of 225 accepted, and the grade with the whole window against a shorter one. If the line went back to `<`, the 225 case would fail (by reading; I planted no error). I ran only those two tests: 2 passed. A team with `later == months` has no test of its own, but it goes through the same function.

## 2. The six settings

I worked out the dates again from the inventory and the sheets. All match the JSON and the note.

| No. | Idea | First graded month | `months` | Last month of the study | `later` | Markets |
|---|---|---|---|---|---|---|
| 2 | 2-2 | 2000-07 | 305 | 2009-12 | 191 | 9 of 10 |
| 3 | 2-3 | 1999-04 | 320 | 2009-12 (assumed, M2) | 191 | 9 of 11 |
| 4 | 2-4 | 2006-09 | 231 | 2009-12 | 191 | 5 of 5 |
| 5 | 2-7 | 2015-06 (see H1) | 126 | 2008-12 | 126 (203, capped) | 17 of 18 |
| 6 | 6-12 | 1993-02 | 394 | 2000-12 | 299 | 1 of 1 |
| 7 | 1-2 | 2012-07 | 161 | 2011-12 | 161 (167, capped) | 52 of 95 |

- **Left out:** XLRE 118, XLC 86 and EDEN in 2-7 112 months: correct.
- **Rows:** they match section 1 of the finalists, also the dearer row of IYR in 1-2.
- **Weights:** 1-2 adds up to 1, with 20 % for each of the five classes (23, 16, 1, 11 and 1 markets). The others are equal.
- **Markets of 1-2:** the 11 commodities are right. Gasoline (UGA) is correctly out: the 23 of the study are fully accounted for without it.
- **Line numbers** cited in the note: all correct.
- **Is the criterion the same for all?** Yes for "active fund, 120 months or more, window from the youngest". The open point is what "graded" means for 2-7 (H1).
- **1-2 goes on while 1-4, 1-5 and 1-15 wait:** consistent with the words of G4 ("among which the rule chooses"). 1-2 does not rank markets. The 14 markets with only closed funds are still a survivorship risk, and the note says so.
- **2-2, 2-3 and 2-7 also choose among markets:** the inventory shows no market of theirs that disappeared. Durable goods never had a fund found, and the closed country funds of 1997 are of countries that still have one.

**The nine that wait all have a reason of G4:**

| Idea | Reason |
|---|---|
| 2-1 | List of its 20 groups not found |
| 1-4, 1-5, 1-15 | They choose among markets, and 14 have only closed funds |
| 2-6 | List of its 70 countries not found, and closed funds (Russia and others) |
| 6-1 | Signal for 0 of 18 |
| 6-2 | Closed Swedish fund, and last date of the consumer prices not confirmed. Its 225 and 172 are correct |
| 6-3 | 1 of 10 markets |
| 6-4 | 12 of 27 markets |

## 3. N and the runner

- **N = 29 is right by G2.** The counter at the commit of the finalists (ad3e7fc) says 27, plus 2 for an idea alone. The two accidental looks came later and do not change it. The note in `experiments/trial-counter.md` explains it, and the old lines are intact.
- **The runner accepts the file.** I called its `plan()` on the committed settings, without starting anything: six entries, no refusal.

## Could not check

- Whether the fund dates are true: many come only from search results, and I used no web.
- The studies themselves: whether the 18 countries of 2-7 are those of MSCI, and the last data of the page of 2-3.
- Whether the search for the amounts (E3) succeeds for each idea. If it fails, the runner stops with an error. Only a rehearsal shows it.
- The full test suite, which was still running. Its result must be read before the start.

No rehearsal, price, web page or root seed 20261229 was used, and no file of the repository was changed.
