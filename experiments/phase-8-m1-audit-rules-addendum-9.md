# Phase 8, M1. Rules of the data audit: addendum 9

Written on 2026-12-24, **after the second audit** (commit `da26bd124c14f4a06113194fa51c14a98ab18c2c`): no fund is above a limit, no
price is doubtful, and 28 checks with the issuers are pending. The owner approves this addendum by sending the prompt that
commits it. The rules and addenda 1 to 8 are not edited. Where they differ, this addendum wins. No tolerance changes.

## M0. What was known when this was written

- No amount or date of an issuer had been compared with Tiingo or Yahoo. The committed report shows the dates of the gaps.
- These records had been read: SPY 2008 and 2020 (State Street), DBC 2006 to 2008 and 2014 to 2020, the split of EEM, and
  part of two annual reports of GLD.
- **Seen without looking for it,** in search results: old prices of DBC and its returns of 2019 and 2020; the total that another
  site gives for the payments of VNQ in 2007 and 2008; and **a price of VNQ and some payments later than 2025-11-30**. None is
  used, and no amount later than that date is written anywhere.

## M1. Files of SPY, EFA, EEM and IEF

The owner downloads one file of each issuer, by a direct address, without opening it: the historical distributions of State
Street for SPY, and the fund file of iShares for EFA, EEM and IEF. **Declared exception to A2:** the files of iShares may also have
prices, returns and later dates, and the one of State Street has later dates.

- A program reads only the table of distributions, and of it only the rows of that fund with an ex-date from 2006-01-01 to
  2025-11-30. Nothing else is shown, saved or used. A message about a file that cannot be read has no value of it.
- The name of the fund must be inside the file. If the table does not reach back to the first year that is needed, it does not count.
- The extracted rows go to `experiments/phase-8-m1-audit/issuer-payments.json`: ex-date, record date, payable date and amount, with
  the address, the sha256 and the time of each file. The payments of an issuer are public (D2.8).
- The program deletes the downloaded files after the rows are saved. They are never kept or committed.

## M2. Units of EEM

A8 asks for the amounts in the units of the day. The table of iShares may show the payments before the split of 2008-07-24 already
divided by it. All the payments before that day are taken either as they come or all multiplied by the factor of the issuer, 3.
The report says which one was used. No other factor is tried, and the payments after that day are never changed.

## M3. Ex-date when the issuer gives only the record date (DBC)

It is derived from the settlement calendar, in sessions before the record date: two until 2017-09-04, one from 2017-09-05 to
2024-05-27, and none from 2024-05-28. The resolution says that it is derived.

## M4. Years of VNQ

No table of Vanguard with each payment of 2008 and 2020 was found that could be read without seeing current prices. If none is
found, the record is the one filed with the SEC: the total distributed by an ETF share in each fiscal year (income, capital gains
and return of capital). A year is checked if:

1. every payment of that calendar year, in Tiingo, is inside fiscal years whose total was read;
2. the sum of the payments of Tiingo in each of those fiscal years agrees with that total, with the tolerance of A8; and
3. Tiingo and Yahoo agree on the date and amount of each of them, which A8 already asks for.

**This is weaker than A8:** it checks the total and not each payment, and a payment with the same wrong date in both sources would
not be seen. The report and the card of E1 say so. It is allowed only for VNQ. If a total does not agree, VNQ does not pass until the
issuer's record of each payment is found.

## M5. GLD

The record is what its annual reports to the SEC say: that shareholders do not receive dividends, and that the audited statements
of the periods that cover 2008 and 2020 show no distribution.

## M6. After this

`resolutions.json` is written with these records and committed **before** the audit is run again. If a payment of an issuer differs
from Tiingo, A8 rules: every year of that fund is checked. No record is left out because of what it changes.
