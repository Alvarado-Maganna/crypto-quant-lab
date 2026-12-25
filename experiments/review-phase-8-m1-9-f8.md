# Ninth review of feat/phase-8-m1-data (addendum 9)

Reviewed: `da26bd124c14f4a06113194fa51c14a98ab18c2c` to `200dc44e6ab0ebe601bb462722e72cb2ae5b9464`. I worked in a temporary copy, with invented data only. I did not open a data file or `.env`, use the network, or change the repository.

## Verdict: request changes

There is no high finding and nothing blocks at that level.

- **The download can go ahead after M-1 is fixed, the decision of M-2 is written, and addendum 9 is sealed.** M-1 is a small change.
- **The audit should not be run again until M-2 is in the code and M-3 is written down.**

## 1. Does the code do what addendum 9 says?

Mostly yes. These are the differences I found:

| Rule | Difference | Finding |
|---|---|---|
| M1 | A file that is not recognised can show the text of a row of data as if it were a header. Digits are hidden, but signs and words are not | M-1 |
| M1 | "Nothing else is saved or used", but the record also keeps whether there are rows before 2006 (used by the draft), the number of rows of zero, the format, and the hash and size of refused files. None is a price. The docstring of `src/data/issuers.py` declares the first, but the addendum does not | L-1 |
| M1 | A file that is not recognised stays in Downloads, and the owner deletes it by hand. The prompt asked for this; the addendum speaks only of files whose rows were saved | None |
| M2 | "All the payments before that day" means, in the code, only those of the years written in the resolutions (2007 and 2008). Those of 2006 are not looked at | L-2 |
| M2 | The addendum does not say how one of the two units is chosen. The code takes the one that agrees with Tiingo | M-3 |
| M4 | The totals are compared with Tiingo, not with the payments finally used | L-3 |
| M4, M5 | The draft has nothing for VNQ or GLD and says so. The owner writes those entries by hand | L-4 |
| M6 | "If a payment of an issuer differs from Tiingo, every year of that fund is checked". The code opens every year only if the difference is in 2008 or 2020 (or 2007 for EEM) | M-2 |
| M6 | "Committed before the audit is run again" is not checked by the program. Only `--save` checks it | L-5 |

M3 follows the text.

## 2. Can a price, a return or a late date come out?

**From a file that is read: I found no way.**
- Rows with a later ex-date are dropped before their amount is read.
- A later record or payable date becomes empty.
- Errors give the row number and the kind of problem, never the value.
- Unexpected errors show only their type and the line of our code.

**From a file that cannot be read: no number comes out, but some text can (M-1).** `issuer-payments.json` does not store that text; it is only on the screen.

## 3. Are the rules shaped so that the funds pass? Is what is weaker stated?

- **M1:** no. It is strict: a doubtful file is refused. The exception to A2 is stated.
- **M2:** partly. It allows two readings and the code keeps the one that agrees. No other factor is tried and mixed units fail. This weakness is stated neither in the addendum nor in the report (M-3).
- **M3:** no. It is a fixed rule. But the date 2008-12-15 was already in the committed report when the rule was written. M0 says that the report shows the dates of the gaps.
- **M4:** it is weaker than A8, and both the addendum and the report say so. The size of the weakness is not stated (M-3).
- **M5:** no. It is reasonable for a fund that pays nothing.

## 4. Can the units of EEM or the totals of VNQ hide a real error?

**EEM: only if both sources have the same error.** I multiplied and divided by 3 the payments of Tiingo before the split:

| Error | Result |
|---|---|
| Only in Tiingo | Caught: the amounts of the two sources differ |
| In both sources, but not in the adjusted close of Tiingo | Caught by the check of steps (A3) |
| In both sources and in the adjusted close | **EEM passes** when the table of the issuer is in the other units |

In the last case, a strict comparison in known units would have caught it. The committed second audit lists no difference in EEM dividends between Tiingo and Yahoo, so this is unlikely.

**VNQ: yes, if both sources have the same error.** With invented payments of about 0.42:
- One payment wrong by 1.9 % passes; 3 % is caught. A8 would allow 0.5 %.
- Two payments wrong by 0.10 each, in opposite directions, pass.
- An error in only one source is caught.

## 5. Can the draft state something that no record supports?

For the four downloaded files, each entry comes from the table, and a year or gap that the table does not cover is left out. Three limits:
- The split of EEM and the two years of DBC are fixed in the code. I could not check them against their documents (L-6).
- A confirmed gap assumes that the table has no hole. A table without 2009 and 2010 was accepted without a warning.
- **The draft can be silent about something that the record contradicts.** I removed from the issuer's table the EFA payment of 2006-12-21, which is the edge of two gaps. Both gaps were confirmed and nothing was said (M-2).

## 6. Without new resolutions, is the result the same?

**With invented data, yes.** I ran the code of `da26bd1` and the new one with and without the witness, and with none, empty and complete resolutions. The six results were identical, apart from the number of the last addendum (7 became 9) and the new field on the units of EEM.

The committed `results.json` still gives the committed `report.md` byte by byte (a test checks it). A new run would add the section "What is final and what is pending" and say "addenda 1 to 9". The real run was not repeated, as asked.

## 7. What must be solved, and when

**Before the download:**
1. Fix M-1 and test it.
2. Decide M-2 in writing. After the files are read, that choice could depend on what they show.
3. Seal addendum 9. It is not yet in `experiments/sealed-files.json` or `.claude/settings.json`. This was planned as the next step.

**Before the audit is run again:**
1. Put M-2 in the code.
2. Write M-3 in the report, and later in the card of E1.
3. Write the records of VNQ and GLD, and find those of the two long gaps of DBC.
4. Commit `issuer-payments.json` and `resolutions.json`.

# Findings

## High

None.

## Medium

**M-1. A refused file can show text from its rows of data.**
- **Where:** `src/data/issuers.py`, `structure` and `masked`.
- **What happens:** a row counts as headers if it has three texts, a usual word, and a number or date in the next row. A percentage written as text, such as `-12.35%`, is not recognised as a number.
- **Test:** the screen showed `Fund total return | -##.##% | +###.##%`. That is the sign and the number of digits of a return. A holding row, `Capital One Income Fund`, and the month in `##-Dec-####` were shown too.
- **Why it matters:** addendum 9 says that such a message "has no value of it".
- **How likely:** low, because the files must have returns as text beside a usual word. The real format is unknown.
- **What to do:** show only cells that match a closed list of header words, and replace the others with a fixed word such as `(text)`. Hide signs and names of months.

**M-2. A difference with the issuer outside the fixed years does not open the other years, and the draft may not mention it.**
- **Where:** `src/fund_audit.py`, `audit_fund` (variable `wrong`), and `scripts/draft_phase8_m1_resolutions.py`, `resolve`.
- **Test:** an EFA payment of 2010 differed by 5 % from the issuer. After it was resolved and confirmed, EFA passed and no other year was asked for. The same difference in 2008 left 19 doubtful cases.
- **Why it matters:** M6 says "a payment of an issuer", without limiting the year. The files give nearly every year, but nobody compares the rest. A payment found inside a gap is exactly this case: the draft names it, and the audit does not ask for the other years.
- **What to do:** the owner writes which reading is right. If it is the literal one, any year with a difference must open all of them. The simplest way is to compare every year of the four files.

**M-3. The report does not say all that is weaker in M2 and M4.**
- **M2:** the units are chosen because they agree with Tiingo, so the record cannot show an error of exactly 3 times that both sources share.
- **M4:** the 0.5 % is taken over the total of the year, so one payment can be wrong by about four times what A8 allows, and two errors can cancel.
- **What to do:** add both sentences to the report and to the card of E1. No threshold needs to change.

## Low

- **L-1.** The extra facts saved by the import (table of question 1) are harmless but not in the addendum. A note is enough.
- **L-2.** The payments of EEM in 2006 are saved but never compared, so other units in that year would not be seen.
- **L-3.** `check_totals` uses the payments of Tiingo. In a forced test, a VNQ payment of 2008 was changed by a resolution and confirmed by the owner. The year still counted as checked, although the payment used no longer fitted the total. The committed result has no unexplained step, so it cannot happen that way today.
- **L-4.** Nothing checks that the GLD records cover all of 2008 and 2020. As far as I know, its fiscal year ends in September, so each calendar year needs two reports.
- **L-5.** The audit accepts a `resolutions.json` that is not committed. The draft also accepts an incomplete or uncommitted `issuer-payments.json`. `run.json` keeps the hash of the resolutions, so it can be found later.
- **L-6.** The day of the EEM split comes from a notice of CME Clearing. D2.1 defines "the issuer" as its own documents or its SEC filings. The source is stated openly, but the entry says `issuer`. If the EEM file is skipped, the draft still writes a dividend of 0 for that day, from the agreement of the two sources and not from a record.
- **L-7.** The draft can never complete the year 2025: the table is cut at 2025-11-30 and the code asks for coverage until 2025-12-31. It matters only if an error opens every year. It blocks, so nothing false passes.
- **L-8.** If a table has no total and a column is called `ST Cap Gains`, the column is ignored and the amount is too low. `Capital Gains` is detected. An error of this kind would show as a difference in the years that are compared.
- **L-9.** An extra title such as `iShares MSCI EAFE ETF NAV` makes the right file be refused as "another fund". It is safe, but it may need a code change after the download.
- **L-10.** Any single new file in Downloads is taken. If it is a personal file, its masked structure is shown, and its hash and size go to a record that will be public.
- **L-11.** The edges of M3 may be one session off for record dates on the first days of each change of settlement. This is from memory, not checked. Only the date of 2008 is used, and it is far from the edges.

# What looks good

- The reader refuses instead of guessing: similar funds, repeated rows, cut files and rows after an empty line.
- Rows are saved before the copy is deleted, and an interruption loses nothing.
- The factor of 3 is used only after the split is settled with the issuer, and mixed units do not pass.
- The totals are allowed only for VNQ, and the report puts that weakness near the top.
- The count of EEM from before the split stays in sight, as addendum 8 asks.
- I broke the code in 11 places, covering M1 to M4, and the tests caught all of them.
- The addendum has the expected sha256, `b33a3ec052d2d4b7f9ca20e98887d0235e161f0584463d4b388a61ea6274d136`. The seals gave 92 entries and 0 problems.
- I saw no secret, data file or local path in the new changes.
- There is no strategy here, so look-ahead, costs, benchmarks and overfitting do not apply yet. Dates are in UTC.

# What I could not check

- The real files of the issuers: format, headers, units of EEM, first year, and whether the numbers of EEM and IEF are right.
- Whether a browser downloads those addresses or shows them on the screen. If one is shown, close it without reading.
- The documents cited for the EEM split and for DBC (0.34, record date 2008-12-17, nothing paid in 2020).
- The real audit with the new code.
- **The complete test suite.** The five test files of this audit passed (523 tests). My run of the whole suite was cut by my own time limit at about 79 %. I kept only its last lines, and they show no failure.
- Whether anybody has already opened or downloaded a file.
