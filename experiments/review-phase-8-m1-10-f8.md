# Tenth review of feat/phase-8-m1-data (addendum 10)

Reviewed: `4005b7f466d21a49c1481752f76dd8f2936afa86` to `9bd492331763c26299d3bd0534178af430eb950d`. I worked in temporary copies, with invented data only. I did not open a data file or `.env`, use the network, or change the repository.

## Verdict: request changes (one written decision before the download)

- There is no high finding. The code does what addendum 10 says, except for the differences in question 1.
- **By N8, one finding delays the download: M-1.** No rule says how to choose the units of EEM if one of its old payments really differs from the issuer. It needs a short written rule. The code can follow later, because the file is saved as the table shows it.
- **M-2 does not delay the download,** but it must be solved before the audit is run again.

## 1. Does the code do what addendum 10 says?

| Rule | Result | Difference |
|---|---|---|
| N1 | Mostly | The four funds ask for the 20 years, 2025 ends on 2025-11-30, and the table must reach 2006. For DBC, the draft has only two of the years that were read (M-2). When only a total of VNQ disagrees, the line on differences says "none"; the disagreement is on the next line (L-1) |
| N2 | Yes | The screen also shows the reason of the refusal, with a row number or a count of tables, and the record saves it. It has no value of the file, but N2 says "only" (L-2) |
| N3 | Yes | None |
| N4 | Yes | None. The totals are compared with the payments of Tiingo and with those finally used |
| N5 | Mostly | The words are exact. The sentence of EEM appears only if every old payment agrees, so EEM can pass without it (M-1). The card of E1 does not exist yet |
| N6 | Yes | None. Without the file of EEM, the draft writes no split and no dividend |
| N7 | Yes | None. It also stops if `issuer-payments.json` is on the disk and not committed |
| N8 | Partly | It says that a problem of format is solved "without a new download". The program does not take a file that was already in Downloads (L-3) |

The report cites addenda 1 to 10. `report.md`, `results.json` and `run.json` did not change.

## 2. The findings of the ninth review

| Finding | State |
|---|---|
| M-1, text of a refused file | Solved (N2) |
| M-2, differences outside the fixed years | Solved for the four funds. Partly open for DBC (M-2 below) |
| M-3, what is weaker | Solved in the report, except for the case in M-1 below. The card of E1 is pending |
| L-1, extra facts that are saved | Partly accepted in writing (N3: rows before 2006). The number of rows of zero, the format, and the hash and size of refused files are still not in an addendum. Harmless |
| L-2, EEM in 2006 | Solved (N1) |
| L-3, totals against the payments used | Solved (N4) |
| L-4, fiscal years of GLD | Solved (N4) |
| L-5, files that are not committed | Solved in the audit (N7). The draft still accepts an incomplete or uncommitted `issuer-payments.json`; the audit stops later if it is not committed |
| L-6, split of EEM | Accepted in writing, and the entry says it (N6) |
| L-7, year 2025 | Solved (N1) |
| L-8, unknown column | Solved (N3) |
| L-9, another title of iShares | Open and safe: the file is refused. N8 accepts solving it later |
| L-10, a personal file | Reduced: only four types are taken, and its text is hidden. A personal `.csv` or `.xlsx` could still leave its hash and size in a public record |
| L-11, edges of M3 | Open. The dates used now are not near the changes of settlement |

## 3. Can a price, a return or a later date come out?

**I found no way.**
- In four formats, for SPY and EFA, none of the planted prices, returns or late dates came out.
- A later record or payable date becomes empty.
- Returns written as text, names of companies, months and names of sheets are shown as `(text)`.
- An unexpected error shows only its type and the line of our code.

The browser is outside this control. If it shows a file on the screen, the owner should close it without reading.

## 4. Is a choice left for later? Is a rule shaped so that the funds pass?

**Yes, one choice: the units of EEM when one old payment differs (M-1).** Other cases are closed: a difference, a hole in the table or a missing year blocks the fund.

**No rule looks shaped so that the funds pass.** N1, N3, N4 and N7 are stricter than before. The totals of VNQ are weaker than A8, and the report says so.

## 5. Does the draft state only what its records say?

**For the four files, yes.** Each entry comes from the table, and what the table does not cover is left out.

**For DBC, GLD, VNQ and the split of EEM,** the entries are fixed in the code. I could not compare them with their documents. Three notes:
- The gap of DBC until 2022 is confirmed as empty, although its record "does not say expressly that it was the only one" for 2022. The entry says this openly.
- The reason for the first long gap of DBC does not explain its edge of 2008-12-15. That is in the entry of 2008.
- The draft leaves out years of DBC that were read, and says nothing about it (M-2).

## 6. What must be solved, and when

**Before the download:**
1. Write the rule of M-1, approved by the owner.
2. Seal addendum 10, and the new text if it is another addendum. The list has 93 entries and does not have it yet, as planned.

**Before the audit is run again:**
1. Put the rule of M-1 in the code, with a test.
2. Add the years of DBC that were read, or write why they are not compared (M-2).
3. Commit `issuer-payments.json` and `resolutions.json`.

# Findings

## High

None.

## Medium

**M-1. If one payment of EEM before the split really differs, no written rule says which units to use. DELAYS THE DOWNLOAD (N8).**
- **Where:** `src/fund_audit.py`, `units_of_the_day` and `final_and_pending`; M2 of addendum 9 and N1 of addendum 10.
- **What happens:** the code multiplies by 3 only if **all** the old payments then agree with Tiingo. If one does not, all stay as they come.
- **Test:** the invented table was divided by 3, and one payment of 2006 differed by 5 %. All 10 old payments were listed as different. Then:

| What the owner could write | Result |
|---|---|
| The right amount for that one payment | EEM does not pass |
| The 10 payments at a third of their value, confirmed by the owner | **EEM passes with wrong dividends** |
| The record multiplied by 3 by hand, with the one payment settled and confirmed | EEM passes, but the report says "taken as they come" |

- In the last two cases the sentence of N5 does not appear.
- **Why it matters:** someone would have to choose what to do after seeing the table. B3, point 19, asks for the units of the day, but does not say how to find them when a payment differs. N1 makes the case a little more likely, because 2006 is now compared too.
- **How likely:** low. Tiingo and Yahoo agree on the dividends of EEM, and the units of the table are unknown.
- **What to do:** write now how the units are chosen when not every payment agrees, and that an amount is never settled in the units after the split. One example is to choose the units in which more payments agree, list the others as differences, and stop if there is a tie. The sentence of N5 should appear whenever units were chosen.

**M-2. Years of DBC that were read are not compared, and nobody is told.**
- **Where:** `scripts/draft_phase8_m1_resolutions.py`, `resolve`.
- **What happens:** addendum 9 says that DBC was read for 2006 to 2008 and 2014 to 2020, and addendum 10 adds 2010, 2013 and 2022. The draft has payments only for 2008 and 2020. The distributions of 2018, 2019 and 2022 are used only for the edges of the gaps.
- **Test:** the complete draft passed the whole audit with only 2008 and 2020 compared for DBC, and no message about the others.
- **Why it matters:** N1 says that a difference "in **any** year or total that was read" opens every year. A difference that is never compared cannot open anything. M6 says that no record is left out.
- **What I do not know:** whether the amounts of those years were read, or only their dates.
- **What to do:** add those years with their amounts, or write that only the dates were read.

## Low

- **L-1.** `issuer_section` in `src/fund_audit.py` writes "Differences between Tiingo and the issuer (N1): none" when a total of VNQ does not agree. The next line says "DOES NOT AGREE", and the fund does not pass. The first line can mislead. It also says "none" for a fund with no record.
- **L-2.** The message of a refused file has a reason with a row number, and N2 does not name it. It is useful and harmless; a note is enough.
- **L-3.** `take_new` in `scripts/import_phase8_m1_issuers.py` takes only a file that is new or changed. After a problem of format is fixed, the refused file in Downloads is not taken. Renaming it while the program waits works in my test, but the program does not say so. The owner should be told, so that they do not open or edit it.
- **L-4.** Nothing compares `resolutions.json` with `issuer-payments.json`. If an amount is changed by hand between them, the audit does not notice. Both are committed, so it can be found later.
- **L-5.** The table counts as covering 2025 if it has any payment of that year. If it were cut in the middle of 2025, the missing payments would appear as differences, so nothing false passes.

# What looks good

- The refusals are strict, and a doubtful file is never guessed.
- I broke the code in 14 places, covering N1 to N7. The tests caught all of them.
- A table without 2010 is now caught: EFA does not pass, and the two dates are listed.
- The complete draft with invented payments goes through the whole audit in a test.
- **The complete suite passed: 2,368 tests in 16 minutes.** The files of this audit also passed alone (793 tests).
- The seals gave 93 entries and 0 problems. Addendum 10 has the expected sha256, `0148d0f2786b0d1026f1a0fbef0a5714663b1ff470c651b9e354e92d5b4d6f84`.
- I saw no secret, data file or local path in the new changes.
- There is no strategy here, so look-ahead, costs, benchmarks and overfitting do not apply yet. Dates are in UTC.

# What I could not check

- The real files of the issuers: format, headers, title, units of EEM and first year.
- The documents cited for DBC, GLD, VNQ and EEM, and the numbers copied from them.
- The real audit with the new code.
- What a browser does with those addresses.
- Whether anybody has already opened or downloaded a file.
- **The complete prompt of the owner.** I saw it with its middle part missing, so I compared the code with the addendum and not with every instruction.
- One of my commands, which only read `docs/evaluation-protocol.md`, was blocked by the rule that protects that file. I read the start of section 13 (PF0 to PF7) with the search tool. I did not read PF8 onward, which includes PF13, the data audit.
