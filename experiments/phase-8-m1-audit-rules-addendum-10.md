# Phase 8, M1. Rules of the data audit: addendum 10

Written on 2026-12-25, after the ninth review (`review-phase-8-m1-9-f8.md`) and **before any file of SPY, EFA, EEM or IEF was
downloaded**. The owner approves it by sending the prompt that commits it. The rules and addenda 1 to 9 are not edited. Where they
differ, this addendum wins. No tolerance changes. What M0 of addendum 9 declares was still all that had been read of the issuers, plus the
annual reports of DBC for 2010, 2013 and 2022, those of GLD for 2021, and the yearly totals of VNQ. **None had been compared with
Tiingo or Yahoo.** The search for them also showed a value of VNQ of January 2026 and its return of that fiscal year. They are not used.

## N1. Which years are compared (M-2)

- **SPY, EFA, EEM and IEF: every year, from 2006 to 2025-11-30,** and not only those of A8. The four files have them, so nobody has to
  decide later whether a difference opens other years. The table must reach back to 2006. The year 2025 is complete with the payments
  until 2025-11-30.
- **DBC, VNQ and GLD:** a difference with the issuer in **any** year or total that was read opens every year of that fund (M6).
- Every difference is listed in the report and is settled with the payment of the issuer (A8), whatever it changes.

## N2. What a refused file can show (M-1)

Only its type, the number of sheets, and the headers that match a closed list of usual words. Everything else, also the name of a
sheet, is shown as `(text)`, without signs, digits or months. Only a new file that ends in `.xls`, `.xlsx`, `.xml` or `.csv` is taken from Downloads.

## N3. Rows and columns

- A row with an ex-date and an amount, but without a record or payable date, is valid. The missing date stays empty.
- One fact is kept of the rows before 2006: that there are some. Without it a gap that starts in January 2006 cannot be checked.
- In a table without a total, a column that could be part of the amount and is not known refuses the file (L-8).

## N4. The fiscal years must cover the whole calendar year (VNQ and GLD)

A year of VNQ (M4) or GLD (M5) counts only if the fiscal years that were read cover it from January 1 to December 31. In VNQ, each of
those fiscal years must agree with its total, both with the payments of Tiingo and with those finally used (L-3).

## N5. What is weaker, said in full (M-3)

The report and the card of E1 say it in these words:

- **EEM:** "The units before the split were chosen because they agree with Tiingo. An error of exactly 3 times in both sources would not be seen."
- **VNQ:** "The tolerance is taken over the total of the year. One payment can be wrong by several times what A8 allows, and two errors can cancel."

## N6. Split of EEM (L-6)

The issuer gives the factor and the month. The day comes from the notice of CME Clearing and is the one of both sources. The entry says
so. If the file of EEM is missing, the draft writes nothing about its dividends, not even a 0.

## N7. Order

`issuer-payments.json` and `resolutions.json` are committed before the audit is run. With a `resolutions.json` that is not in the last
commit, the audit stops before reading a price.

## N8. What delays the download

Only a finding by which a price, a return or a date later than 2025-11-30 could be shown or saved, a record could be lost or replaced
without a trace, or a rule could be chosen after the files are seen. The files stay in Downloads if the program refuses them, so a problem
of format is solved afterwards, with its test, without a new download.
