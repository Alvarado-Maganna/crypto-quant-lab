# Phase 8, M1. Rules of the data audit

Approved by the owner on 2026-12-24, before any Phase 8 price was downloaded. The thresholds are ASSUMED (chosen by
judgement, not measured) and do not change after the download.

These rules apply protocol 13 (PF1 to PF4, PF13) and section 4 of [`phase-8-plan.md`](phase-8-plan.md). If they differ,
those win, except for the exception declared in A2, point 6.

## A0. What this audit never does

- It computes no signal, weight, volatility, Sharpe ratio, average return or cumulative return.
- It compares a fund only with itself in the other source, day by day. Never fund against fund or against cash.
- Its report shows counts, dates, pass or fail, and the size (without sign) of the differences between sources. No
  prices, no returns, no price charts.

## A1. Sources

Chosen by the owner on 2026-12-24 by completeness and adjustment, never by returns.

| Data | Source | Role |
|---|---|---|
| SPY, EFA, EEM, VNQ, IEF, GLD, DBC | Tiingo end-of-day | Main: its prices are the ones used |
| The same seven | Yahoo chart data | Witness: finds errors |
| 3-month rate | FRED, DGS3MO | Fixed by PF3 |
| Dividends and splits in dispute | Issuer of the fund | Referee |

## A2. Download

1. Every request states both dates: 2006-01-01 to 2025-11-30. No request is open-ended.
2. A row, dividend or split dated after 2025-11-30 stops the program and nothing is saved.
3. The Tiingo key is read from `.env`, travels in a header, and is never printed, logged or committed.
4. The rows, the time of the download (UTC) and their sha256 are kept in `data/`, never committed. Only counts, dates
   and hashes go to the repository.
5. There is one download. It is repeated only after a technical failure, before the audit table is read, and it is logged.
6. **Declared exception to PF1** (owner, 2026-12-24). Yahoo adds the current price of the fund to every answer, whatever
   the dates requested. That price is later than 2025-11-30 and falls in the holdout dates. The answer is kept in memory
   only. From its descriptive block, only the symbol and the currency are read. The rest of that block and the adjusted
   close of Yahoo are removed before anything is saved, printed or logged, also when there is an error. A test with an
   invented answer proves it. If one of those prices is ever seen or saved, the work stops and the owner is told. The
   exception covers nothing else: it is not an opening of the holdout, and no rule uses that price.

## A3. Adjustment, computed here

- From Tiingo: raw open and close, cash dividend on its ex-date, and split factor.
- For an ex-date t with dividend D, split factor s (new shares per old share) and raw previous close C:
  g = (1 / s) × (1 − D × s / C). D is an amount per new share. Without a split s is 1; without a dividend D is 0.
- The factor of a day is the product of g over all later ex-dates up to 2025-11-30; for the last day it is 1. **The same
  factor multiplies the open and the close of that day** (PF4).
- Why the adjusted price of the source is not used: downloaded today, it already contains dividends paid after 2025-11-30.
- Check: our adjusted close divided by the adjusted close of Tiingo must be constant. A step above 0.10 % between two
  sessions, not explained by an event or a day already resolved, is an event to resolve (A8). That column of Tiingo is
  used for this check only and is not saved.
- A dividend and a split on the same day go to the referee.

## A4. Calendar

- Expected sessions: weekdays, minus the regular holidays of the New York Stock Exchange (Juneteenth from 2022; a New
  Year's Day that falls on Saturday is not moved), minus five special closings: 2007-01-02, 2012-10-29, 2012-10-30,
  2018-12-05 and 2025-01-09.
- That gives 5,009 sessions from 2006-01-03 to 2025-11-28, of which 4,971 from 2006-02-28 on (DERIVED).
- If all the funds in both sources disagree with this calendar on a day, the calendar is wrong: it is corrected with a
  dated note and an official source.
- DBC may start after 2006-01-03. Its sessions count from its first row, which must not be later than 2006-02-28. The
  other six need every session.
- **First graded month:** March 2007 if the seven funds have a close on 2006-02-28 and DBC has none on 2006-01-31.
  Otherwise M1 stops, the rule of the sealed list decides, and the owner is told.

## A5. Checks of each fund in the main source

| # | Check | If it is not met |
|---|---|---|
| C1 | The ticker and the name are those of the fund | The fund does not pass |
| C2 | One row per expected session, none repeated, none on a closed day | Missing: A6. Repeated or on a closed day: the fund does not pass |
| C3 | Open and close are finite and above 0 | The row counts as missing: A6 |
| C4 | Open and close lie between low and high (tolerance 0.01 USD) | A7 |
| C5 | The row does not copy the four prices and the volume of the session before | The row counts as missing: A6 |
| C6 | Volume is above 0 | Listed, and resolved with A7 |

A row of Yahoo that fails C3 or C5 counts as absent.

## A6. Missing days

1. Missing in Tiingo and present in Yahoo: the row of Yahoo is used, in the units of that day, and it is marked.
2. Limit for each fund: 5 such days, and never two sessions in a row.
3. Missing in both, or above the limit: **the fund does not pass.**
4. A price is never filled with the one of the day before and never interpolated.

## A7. Agreement between sources

The prices of Yahoo are first put back in the units of each day by undoing the splits. If the ratio between the sources
is the same whole number, or its inverse, on every day, it is a split later than 2025-11-30: it is undone and declared.

| What | They agree if the difference is at most | Limit for each fund |
|---|---|---|
| Close, every day | 0.02 USD or 0.05 %, the larger | Disagreement on at most 0.5 % of the sessions |
| Open, first session of each month, March 2007 to November 2025 (the only opens that trade) | 0.05 USD or 0.25 %, the larger | Disagreement on at most 5 % of the months |
| Open, other days | The same | For information only |

Percentages are taken over the price of Tiingo. A session that is in Tiingo and absent in Yahoo has no witness: it counts
as a disagreement in the limit, and the price of Tiingo stays. Above a limit, the fund does not pass.

**How a disagreement in the first two rows is resolved, in this order:**

1. If one price is outside the low-high range of both sources and the other is inside both, the one inside is used.
2. If not, and the difference is at most 1 %, the price of Tiingo stays and the day is listed.
3. If not, the day is **doubtful**, and the fund does not pass until the owner decides.

Never the average, and never by its effect on a result.

**Key days:** the last close and the first open of each month. They decide the signal and the trades, so each
disagreement on them is listed one by one.

## A8. Dividends and splits

- Two dividends agree if they have the same ex-date and differ by at most 0.001 USD or 0.5 %, the larger. Two splits
  agree if they have the same date and factor.
- Every difference is settled with the record of the issuer. If the issuer has none, the event is **doubtful**, as in A7.
- Even without differences, all the payments of 2008 and of 2020 are checked against the issuer for the seven funds.
  These years were fixed here, before seeing data. One error there means checking every year of that fund.
- GLD is expected to pay nothing. A gap between payments longer than 1.5 times the usual one is checked with the issuer.
- The pages of the issuers may show returns or later dates. They are not copied, and what was seen is declared.

## A9. Rate DGS3MO

- Same dates as A2. Empty values are days without publication and stay empty.
- On every session, the last value available must be at most 5 calendar days old. If not, M1 stops and the owner is told.
- Values lie between 0 and 8 (percent). Any other is listed and compared with the H.15 release.
- It has one source because PF3 names it.

## A10. Result

- **Passes:** the fund meets A5 to A8 and has no doubtful day or event left.
- **Does not pass:** anything else. One fund that does not pass stops M1, and the owner decides before any rule is
  computed (plan, section 4). The program does not look for another source or fund by itself.
- The seven results are reported together, with the first graded month, every replaced day and every listed disagreement.

## A11. Before the download

- The code and its tests run first on invented data with planted errors. Each must be caught: a missing day, a repeated
  day, a copied row, an open outside its range, a close changed by 0.2 %, a missing dividend, a dividend one session
  late, a missing split, a row after 2025-11-30, and a late price inside an answer of Yahoo.
- A test confirms that the report contains no price and no return.
- The reviewer reads the rules and the code before the download. The owner launches it.

## A12. What this audit cannot see

If both sources copied the same error, they agree and it goes unnoticed, except where the issuer is consulted.
