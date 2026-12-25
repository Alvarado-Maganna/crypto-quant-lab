# Phase 8, M1. Rules of the data audit: addendum 2

Written on 2026-12-24, after the independent review (`review-phase-8-m1-f8.md`) and before any Phase 8 price was
downloaded. The owner approves it by sending the prompt that commits it. It completes
[`phase-8-m1-audit-rules.md`](phase-8-m1-audit-rules.md) and
[`addendum 1`](phase-8-m1-audit-rules-addendum-1.md), which are not edited. Where they differ, this addendum wins. No
tolerance between sources and no limit of A6 or A7 changes.

## D1. Before the download

1. **What counts in the 95 % of B1 (H1).** A session counts only if its open and its close are finite and above 0, in
   both sources. In Tiingo its adjusted close must be so too. For DGS3MO nothing changes: a session counts if it has a value.
2. **Late dates go first (M1).** The dates of the rows, dividends and splits of an answer are looked at before anything
   else in it. If one is later than 2025-11-30, the outcome is "late data", whatever else is wrong in that answer. An
   answer whose dates cannot be read is a technical failure.
3. **How a stop is lifted.** After "late data", or after the same incomplete case twice, one new attempt needs an entry in
   `experiments/phase-8-m1-audit/launch-decisions.json`: the UTC time of the stop, the date of the decision, the cause,
   what was changed (or "nothing"), and who read the change. Only the owner decides. The entry is committed before the
   attempt, and each entry allows one attempt. A change of code needs the reviewer first.
4. **What is kept of the adjusted close of Tiingo.** The ratio between our adjusted close, computed with the events of
   Tiingo, and theirs, divided by its value on the last session. It is saved in `data/`, never in the repository. It has
   no trace of the dividends paid after the window, and it lets the check of A3 be repeated.
5. **Other kinds of payment (L3).** If Yahoo sends a kind of event that is not a dividend or a split, its kind, number and
   dates are saved and reported. It is not used by itself. Point 2 applies to it too.

## D2. Before the audit

1. **Who settles what (M2).**

| Case | Who |
|---|---|
| Payments of a year, and gaps without payments | The issuer |
| Dividend or split | The issuer. Only if it has no record, the owner, and the reason says so |
| Value of the rate outside its limits | The H.15 release |
| Price of a day, and name of a fund | The owner |

   "The issuer" means its own pages or documents, or what it filed with the U.S. Securities and Exchange Commission. A
   payment settled by the owner explains a step of A3, as one of the issuer does, and the report marks it.

2. **An event resolution needs a cause (M3).** Each one names its cause: the sources differ, a step of A3, a gap, or a
   year of the issuer that differs from Tiingo. The program checks that the cause exists on that date and refuses the
   resolution if it does not. The report lists apart those that change an event on which both sources agreed.
3. **Which steps a resolved close explains (M4).** A wrong close makes the ratio move and come back. A wrong dividend
   makes it move and stay. So a close that was resolved or replaced, in any way, explains the steps around it only if the
   ratio on the last session before it and on the first one after it differ by at most 0.10 %. Resolved sessions in a row
   are taken together. If the ratio does not come back, or there is no session on one side, there is an event to resolve
   (A8).
4. **Convention of the source (M6).** Tiingo says that it follows CRSP and gives no formula. A step on an ex-date counts
   only if it is above 0.10 % with both conventions: the previous close, 1 − D × s / C, and the close of the ex-date P,
   P / (P + D). Our own factor stays the one of A3.
5. **Resolved events against the source.** For each resolved event, the report says whether the step disappears with the
   resolved amount. If it does not, the case is listed apart, for the owner to read.
6. **Ends of the history (M5).** The gap rule of A8 also looks from the last payment to the last session, and from the
   first session to the first payment.
7. **Payments of the same day.** Those of the issuer are added together before they are compared. The 0.5 % of A8 is taken
   over the amount of Tiingo.
8. **Declared exception to A2, point 4 (M7).** `resolutions.json` may have dividend amounts and split factors taken from
   the record of the issuer, which is public. It never has a price of Tiingo or Yahoo, nor an amount copied from them.

## D3. Final prices

1. The opens that do not trade carry a mark. Only the first open of each month was resolved, so only those may be used to
   trade (L5).
2. If a later audit does not pass while saved prices exist, they are not deleted, and the report says first that they must
   not be used. M2 and the card use saved prices only with a `run.json` whose audit passed.

## D4. Accepted without a change

- L4: healthy funds can give gaps that must be checked by hand. It is the cost of A8.
- L7: the difference in percent narrows the price a little and does not identify it.
- After a complete download no other is possible, even before the audit is read. It is stricter than A2, point 5.
- A7 lets a fund pass with some closes that differ by up to 1 %. Each one is listed, and the key days one by one.

## D5. Seal (M8)

The rules and both addenda enter `experiments/sealed-files.json` and `.claude/settings.json` together, before the download.
