# Phase 8, M1. Rules of the data audit: addendum 3

Written on 2026-12-24, after the second independent review (`review-phase-8-m1-2-f8.md`) and before any Phase 8 price was
downloaded. The owner approves it by sending the prompt that commits it. It completes
[`phase-8-m1-audit-rules.md`](phase-8-m1-audit-rules.md) and its addenda 1 and 2, which are not edited. Where they differ,
this addendum wins. No tolerance between sources and no limit of A6 or A7 changes.

The idea behind E1: the download keeps what is needed to repeat every check, and decides nothing about it. A check can be
run again; the download cannot.

## E1. Before the download

1. **What is kept of the adjusted close of Tiingo (N1).** It replaces D1, point 4. The adjusted close of Tiingo divided by its
   own value on the last session that has it. It is saved in `data/`, never in the repository. That division removes every
   dividend and split later than the window. No dividend, split or raw close takes part in it, so an absurd value in one
   of them cannot spoil it.
2. **What counts in the 95 % of B1 (N2).** It completes D1, point 1. In both sources a session also needs a high and a low
   that are finite and above 0, and a volume that is finite and not below 0. A volume of 0 counts here, and C6 judges it.
3. **Log of the attempts (N8).** Each attempt writes the commit of the code that ran.

## E2. Before the audit

1. **Impossible events (N1).** The check of A3 is computed in the audit, with the closes and events as they stand after the
   resolutions. An event whose factor is not a positive number is left out of the check and its date is **doubtful**, with
   its own cause, "impossible factor". It is settled by the issuer, or by resolving the close of the session before if that
   one was wrong.
2. **Confirmation of an event that leaves its step (N3, N5).** If a resolved event does not make its step disappear, or that
   cannot be checked, the date stays doubtful until the owner confirms in writing that exact date, dividend and split.
   If the resolution changes, the confirmation is no longer valid.
3. **The audit does not save prices (N3).** It replaces the moment set in addendum 1, B2. The audit only writes its report.
   Saving the final prices is another order, given by the owner after reading the report. It works only if the whole M1
   passes, the report is committed, and the same data and resolutions give the same report again.
4. **Closes that explain a step (N4).** It completes D2, point 3. A close explains the steps around it only if the two sources
   disagreed on it beyond the tolerance of A7, or if its row was replaced (A6). A close on which both sources agree explains
   nothing, whatever its volume or its range.
5. **Cause "step" (N5).** It is valid only for a step that nothing else explains.
6. **Gaps (N6, N9).** A fund other than GLD with fewer than three payments is doubtful until the issuer confirms every year.
   A gap confirmed as empty cannot have a payment inside: the program refuses both together.
7. **Days without high, low or volume.** Their number is reported for each source.

## E3. Readings of addendum 2 confirmed

- If the attempt allowed by a decision fails for a technical reason, another attempt needs another entry.
- "The sources differ" includes the cases that the rules send to the referee even if both agree: a dividend and a split on
  the same day, and a payment of GLD.
- The ratio can also come back after applying the resolved events.

## E4. Accepted without a change

- N7: only dividends and splits are asked of Yahoo. That the report shows no other kind does not prove that there were none.
  A distribution of another kind that Tiingo has would appear as a difference (A8).
- N10: many days without an adjusted close would mean many cases by hand.
- N11: a date that cannot be read is a technical failure, and nothing is saved.
- The two conventions of D2, point 4, leave some room in very volatile days. An amount that is wrong in only one source is
  still caught by A8.

## E5. When the reviews end

Written before the third one. Before the download only two kinds of finding require another change:

- something that would lose or damage, without repair, what the single download saves; or
- something that would let the key, a price or a return, or a date later than 2025-11-30 leave the program.

Any other finding is written down and solved before the audit is run, with its own test and a check of the reviewer. No
threshold changes after the download.
