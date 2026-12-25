# Phase 8, M1. Rules of the data audit: addendum 7

Written on 2026-12-24, after the first audit and **before any file of the third witness was downloaded**. It answers M-1, L-1 and
L-6 of the seventh review (`review-phase-8-m1-7-f8.md`). The owner approves it by committing it. The rules and addenda 1 to 6 are
not edited. Where they differ, this addendum wins. No percentage changes. Nobody has seen a price of the witness.

## K1. When a file can be repeated after the comparison (corrects J2.2)

A file below 50 % is not always of another fund: its prices may be adjusted in another way. It is repeated only if both are true:

1. it agrees with Tiingo on fewer than 50 % of the control closes of its own fund (J2.2);
2. and on at least 99 %, the percentage of H2.2, of the control closes of **another** of the seven funds, on which it has a
   price.

- If only the first is true, it is not repeated, and the report says: "below 50 %: it may be of another fund, or adjusted in
  another way". No other adjustment is tried (H2.1).
- The rest of J2.2 stays: the owner decides it in writing, with a commit, only that file, once, and the first one is kept.
- The report gives counts of days for this check. It never compares the result of one fund with that of another.

## K2. If the second file is not valid either

It is not repeated again and no other source is looked for (H5). The witness settles nothing in that fund, so the result of the
first audit stands there (H2.4) and J3 applies. If the fund is above a limit or has a doubtful price, M1 stops.

## K3. A dividend with the same wrong date in both sources (L-6)

It could pass inside a settled block. The groups of VNQ and DBC are in 2008, a year that is already checked with the issuer. The
group of EEM is in 2007, so **all the payments of EEM in 2007 are also checked with the issuer**, with the rule of A8.

## K4. The first day of DBC (L-1)

The audit measures the coverage of DBC from its first row in Tiingo. The reception counts from 2006-02-28 and stays as it is. If
it shows more than 120 closes missing in DBC, the owner asks for that fund again before closing the set. If the second file is
the same, the set is closed and the audit decides.

## K5. Order

1. This addendum is committed and sealed with addendum 6, before the download.
2. The files are received, and `witness.json` is committed and sealed.
3. The code and the text of the report are changed to follow K1 to K3, tested with invented data only, and reviewed.
4. The audit is run. Until then nobody compares the files or opens them.
