# Phase 8, M1. Rules of the data audit: addendum 12

Written on 2026-12-25, after the eleventh review (`review-phase-8-m1-11-f8.md`), with the files of the issuers already received and
**before their payments were compared with Tiingo or Yahoo**. The owner approves it by committing it. The rules and addenda 1 to 11 are
not edited. Where they differ, this addendum wins.

What had been seen of `issuer-payments.json` when this was written: its sha256, times and formats, the number of payments of each fund and year,
the first and last ex-dates, and the payments of SPY in 2008 and 2020. The totals of payments (79, 38, 41 and 238) are the ones that the second audit used
for SPY, EFA, EEM and IEF. **No amount of EEM, EFA or IEF had been seen.**

## Q1. A table of EEM with mixed units (M-1)

If a payment before the split of 2008-07-24 does not agree with Tiingo in the units chosen by P1, but agrees in the other ones, the units
of the table are not known and **EEM does not pass**. That payment is not settled, not even with the confirmation of the owner.

**The code is not changed now.** The first run after this addendum lists every payment that differs, and none is settled in it. So:

- if it lists no difference of EEM before the split, this case does not exist, and the code gives the same result with Q1 or without it;
- if it lists any, nothing is settled in EEM until Q1 is in the code, with its test and its review.

## Q2. Details of the code that are accepted

1. An exact half of a cent rounds up: 0.605 agrees with 0.61, and 0.615 does not (P2).
2. If "multiplied by 3" wins and the split is not settled with the issuer, EEM does not pass.
3. The rounding of P2 applies to a payment of Tiingo, not to one already settled by hand.
4. Two payments of DBC on the same day are refused if one of them has the number of decimals.

The card of E1 will say that half a cent is about 1.5 % of the payment of DBC in 2008.

## Q3. Order

1. This addendum is committed, and sealed with `issuer-payments.json`.
2. The draft is made, read, copied to `resolutions.json` without any change, and committed.
3. The third audit is run, and its result is committed as it comes out, before any decision.
