# Phase 8, M1. Rules of the data audit: addendum 11

Written on 2026-12-25, after the tenth review (`review-phase-8-m1-10-f8.md`) and **before any file of SPY, EFA, EEM or IEF was
downloaded**. The owner approves it by committing it. The rules and addenda 1 to 10 are not edited. Where they differ, this addendum
wins. No amount of an issuer has been compared with Tiingo or Yahoo.

## P1. Units of EEM when not every old payment agrees (M-1)

The payments of the issuer before the split of 2008-07-24 are tried in the two ways of M2: all as they come, or all multiplied by 3.

1. The way in which **more** of them agree with Tiingo, by the tolerance of A8, is used for all.
2. If both ways have the same number, also if it is none, the units are not known and **EEM does not pass**.
3. The payments that do not agree in the chosen way are differences. They are listed and settled with the payment of the issuer **in the
   chosen units**. No amount is settled in the units after the split, and no payment is converted on its own.
4. The sentence of N5 on EEM appears whenever the units were chosen, also if a payment differs. The report says how many agree each way.

The table is saved as the issuer shows it. The conversion is made only in the audit.

## P2. Years of DBC (M-2)

The amounts were read, not only the dates. The years from 2006 to 2022 are compared: every payment that its annual reports state,
and none in the years for which they say that nothing was paid. Those of 2023 to 2025 were not read, and are asked for only if a
difference opens every year (N1). The ex-dates are derived with M3.

**Rounded amounts:** the report of 2008 gives 0.61, 0.76 and 0.34, with two decimals. If the true amount has more, it can differ from
the stated one by more than A8 allows without any error. So an amount that DBC states with fewer than four decimals agrees if the payment of
Tiingo, rounded to the same decimals, is equal to it. This is less strict than A8 for those three payments, up to half a cent, and the
report says so. It was written before comparing them.

## P3. Readings that stay as the code has them

- 2025 cannot be completed for VNQ and GLD, because no date later than 2025-11-30 is used. If a difference opened every year of one of
  them, that fund would not pass.
- An event settled with the issuer that changes a payment of Tiingo opens every year of that fund, like any other difference (M6).
- An unknown column with only zeros or empty cells does not refuse the file.
- A message of refusal may say the number of a row or how many tables there are.

## P4. The two records must agree

For SPY, EFA, EEM and IEF, the years written in `resolutions.json` must be the ones of `issuer-payments.json`. If a payment differs
between the two files, the audit stops before reading a price.

## P5. Order

1. This addendum is committed and sealed with addendum 10, before the download.
2. The files are received and `issuer-payments.json` is committed.
3. P1, P2 and P4 are put in the code, tested with invented data only, and reviewed. Until then the draft is not made and nothing is
   compared.
4. `resolutions.json` is committed and the audit is run.
