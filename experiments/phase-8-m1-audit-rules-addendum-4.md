# Phase 8, M1. Rules of the data audit: addendum 4

Written on 2026-12-24, after the download and **before the audit was run**. Nobody had seen a price, a difference between
sources or a result: only the number of rows, their first and last dates, and the names of the saved files. The owner
approves it by sending the prompt that commits it. It answers findings R1 to R7 of the third review
(`review-phase-8-m1-3-f8.md`), as E5 of addendum 3 asks. The rules and addenda 1 to 3 are not edited. Where they differ,
this addendum wins. No tolerance and no limit changes.

## F1. Amounts that match no source (R1)

For each resolved event, the report says whether its dividend and split match those of Tiingo, of Yahoo, of both or of
neither, with the tolerance of A8. If they match neither, the date is doubtful until the owner confirms that exact date,
dividend and split (E2, point 2), whatever the size of the step.

## F2. What a confirmation covers (R2)

1. A confirmation covers only the change that its own event produces: the one between the factor with the amount and the
   previous close as Tiingo sent them, and the factor with both as resolved. Once that change is taken out, what is left
   of the step must be at most 0.10 %, with one of the two conventions of D2, point 4. If more is left, there is another
   event to resolve.
2. If the factor with the values of Tiingo is impossible, that change cannot be computed. Then the confirmation covers the
   step only if no other event is within one session of it, and the report lists the case first.

## F3. Accepted, and read by hand (R3)

A dividend one session late in both sources can still pass if the closes of that day differ a little, or if its row was
replaced. The error affects one day. The report lists apart, for the owner to read, every close that was resolved or
replaced within one session of an ex-date.

## F4. Small corrections (R4 to R7)

- **R4.** Saving the final prices also needs `resolutions.json` to be equal to the one of the last commit.
- **R5.** A gap or a confirmation that is not needed, or no longer matches, is refused with a message.
- **R6.** A ticker or a name saved as "None" counts as missing: the fund is doubtful, and the owner settles it with a record
  of the issuer.
- **R7.** It is only a missing test.

## F5. For the record

- The download was completed on the third attempt. The first ended because FRED did not answer, and the second because
  Windows did not allow the folder to be renamed. Both were technical failures and saved nothing. The log keeps the three.
- The first row of DBC is 2006-02-03 in Tiingo and 2006-02-06 in Yahoo. A4 and reading 6 of addendum 1 already say what to
  do: DBC counts from the first row of Tiingo, and that session has no witness.
