# Phase 8, M1. Rules of the data audit: addendum 6

Written on 2026-12-24, after the first audit and **before any file of the third witness was downloaded**. It answers the sixth
review (`review-phase-8-m1-6-f8.md`). The owner accepted J1, J2 and J3 in the chat, and approves the whole text by sending the
prompt that commits it. The rules and addenda 1 to 5 are not edited. Where they differ, this addendum wins. The three
percentages of H2 and the limits of A7 do not change. Nobody has seen a price of the witness.

## J1. A day on which the witness has no price (H-1)

How much it covers and how often it agrees are measured apart:

| The witness is valid for | It has a price on | And agrees with Tiingo on |
|---|---|---|
| Closes | At least 95 % of the sessions of its window | At least 99 % of the control closes **on which it has a close** |
| Opens | At least 95 % of the sessions of its window | At least 95 % of the control opens **on which it has an open** |

- This is less strict than the code of the sixth review, which counted those days against the witness. The 95 % of coverage for
  the opens is new: without it, a few opens would be enough.
- With no control day to measure, it is not valid.
- Before the seven files are closed, the reception shows for each fund how many closes and opens are missing and on which
  sessions, and the owner can ask for a fund again.

## J2. A file of another fund (M-1)

1. **Before the seven files are closed,** the owner can discard a received file because it is incomplete or of another fund. The
   discarded file is written down with its sha256, its fund, the time and the reason, and only its dates are asked for again.
2. **After they are compared,** a file is repeated only if it agrees with Tiingo on fewer than 50 % (ASSUMED) of its control
   closes with a price, in the better of the two units. That is a file of another fund. The owner decides it in writing, with a
   commit, before the download. Only that file is repeated, once, and the first one is kept.
3. A file at 50 % or more is never repeated after the comparison, even if the witness is not valid.

The report gives that percentage for each file and says which ones are below 50 %. The code to repeat a file is written only if
it happens.

## J3. A doubtful price that the witness does not settle (M-2)

H5 rules, not step 3 of A7. If the witness is used and a close, or an open that trades, is still doubtful, **M1 stops**, also in a
fund where the witness is not valid. This includes the rows taken from Yahoo that fail C4 or C6 (addendum 1, row 8). The owner no
longer chooses a price by hand, and the program refuses those entries in `resolutions.json`. Dividends, splits and names are
still settled with the issuer.

## J4. What a settled price means (M-3)

The report and the card of E1 say: **"a second source of unknown origin supports this price"**, never "confirmed". They also
say that, if the witness copies one of the two sources, it will always be valid and will support that source even where it is
wrong. "Both" is reported apart, because it does not say who is right.

## J5. Readings of addendum 5 that stay as the code has them

1. The witness goes before the high-low test of A7, step 1 (L-1).
2. If Yahoo has no row that day and the witness agrees with Tiingo, the price is settled, but that close does not explain a
   step (E2.4).
3. The units are chosen with the closes and are used for the opens too.

## J6. What H0 did not say

- All seven funds failed the first audit, and 13 closes (DBC 11, VNQ 1, GLD 1) and 3 opens that trade (VNQ) were doubtful.
- The exchange dates do not fit in the same way: the groups of DBC and VNQ end the session before the move, and the one of EEM
  starts after it. The dates do not explain why the groups of DBC and VNQ start in August 2008.
- The window ends in March 2017 because the last disagreement is of that month.
- The witness was chosen because it could be downloaded, not because it was known to be independent.

## J7. Corrections that change no rule

- "Equal to the cent" is measured in the units in which the file came (M-4).
- A row without exactly six fields is refused (L-4). Empty prices are ignored when a file is compared with those of other
  funds (M-1).
- The new report keeps in sight the commit of the first audit, `b677531c80c5247ce157d54556a7926e869abc28` (L-6).
