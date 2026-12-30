# Phase 9, idea 2-7: rules of the audit of its prices, with two sources

Dated 2026-12-30; corrected the same day after its first review (`review-phase-9-2-7-audit-rules-f9.md`). Written after the count of 2-7 (45 or 46 months with a change, `phase-9-2-7-count-2/count.json`) and before any of its prices was looked at and any result was worked out. Decided by the owner. **Nothing of these rules changes once they are reviewed, approved and committed.** They are the whole audit that G1 of `phase-9-amendment-7.md` asks for, and they settle March 1996, as H3 of amendment 8 asks. They are not a yes for a download or for running the audit.

What was known when they were written: the rows and the dates of the files; that the 15 country funds start on 1996-04-01 in Tiingo and on 1996-03-18 in Yahoo; that 93 of 5,664 monthly returns differ by more than 0.5 points between the sources, in 15 of the 16 funds; and the two counts.

**The idea.** The audit of Phase 8 settled each difference with the issuer of the fund, one by one, and took about half a day for seven funds. Here **each source is taken to the end by itself and the card is graded with both.** A difference between them that does not change the grade needs no referee, and one that does is seen.

This audit works out no signal, rank, weight, account or grade, and compares no fund with another.

## D1. Sessions

- The calendar of Phase 8 (A4) from 2003-08-29, the close before the first graded month, to 2025-11-28, without 2004-06-11, a day of mourning in which the exchange was closed: 5,599 sessions. The opens that trade are the first of each graded month: 267.
- A row on a day that is not in it is left out and counted. Its dividend, if there is one, goes to the next session.
- Before 2003-08-29 only the ends of month are used, as W2 of the note says.

## D2. What is missing

- **A session without a valid close** in one source takes the return of that day of the other source. At most five in each fund and source, never two in a row.
- **In the window, the end of a month is the close of its last session,** also when that close was taken from the other source. The three sessions of tolerance of W2 are only for the months before.
- **An open that trades** is valid if it is above 0 and inside the low and the high of its day, with 0.01 USD of tolerance. If it is not, it takes the ratio between the open and the close of that day of the other source. At most 13 in each fund and source (5 %).
- **What one source takes from the other has no witness.** If what is taken (the return of the day, or the ratio between open and close) is over 5 points, it is settled like a gross difference (D4).
- Over those limits, missing in both, or without the close of 2003-08-29: **the audit stops and the owner decides.** No price is filled with the one of the day before, and none is interpolated.
- All that is taken from the other source is listed. The limits are those of Phase 8 (A6 and A7).

## D3. March 1996

The same rule: a fund without that close takes the return of April 1996 of the other source. It is used only to rank the first part, bought for October 2000 and held until September 2003. So the rule and the window of the sealed list stay as they are. In that month the two grades are not independent, and the card says so.

## D4. What differs

- **Counted:** daily returns, ratios of open to close, and monthly returns that differ by more than 0.5 points, by fund. Nothing is done with them: each source keeps its own number.
- **Gross:** over 5 points, in a day or an open of the window, or in a month before it. Such a size is an error in one of the two, not a detail. Each one is settled **before the card** with a document (the issuer, the SEC or the exchange), in a dated file, reviewed, for what the document says and not for its effect on a result, which nobody knows yet. If no document settles it, the owner decides whether 2-7 waits.

## D5. What both could have wrong

If both sources copied the same error, they agree. Two lists look for it without a document:

- **Big moves:** a day in which the return of a fund is over 25 %, up or down, in both sources, **from the first close that both have** and not only in the window: it could be a split that both forgot. Each one is settled like a gross difference.
- **Years without a payment** in either source, from 1997 to 2024, and payments that differ by more than 0.001 USD or 0.5 %. For information, with the rows that copy the one before and the closes out of the range of their day.

**The rest is checked only if the card passes something** (a label, or the open door with its percentile): before any paper, the payments of the 16 funds in the fiscal years that include 2008 and 2020 are compared with the reports of their issuers, by someone who does not read the returns of those pages. **If one is wrong in both sources, the label or the door is withdrawn and there is no paper.** The card is not graded again. If the card passes nothing, this check is not done, and the card says so.

## D6. How the card uses them

1. The card is graded **twice**, with the prices of each source and everything else the same, in one run.
2. **A condition is met only if it is met with both.** The label, the verdict, the door and the percentile of amendment 5 come from that. Both columns are shown.
3. It is one fixed variant and one trial: nothing is chosen between the two, because the stricter one stands.
4. **If one passes and the other does not, the card does not pass, and that is final** (`CLAUDE.md`: no finished card is graded again). *[owner]* He chose it knowing that an error in one source can make him lose a good idea.
5. The count of PF8 after the seal is done with each source, with D3, and both must reach 30.

## D7. Cash

The rate of PF3 is the 3-month constant maturity of H.15. It is taken from the ZIP of the Federal Reserve Board, series `RIFLGFCM03_N.B`, and not from FRED, whose terms forbid keeping its content. It is cut at November 2025 in memory before anything is checked, shown or saved. **This extends to this rate the exception of F3 of amendment 6,** which was only for the signal of 6-12: the ZIP brings all the dates, and FRED did let one ask for them. What it costs: for a moment the computer has rates after the cut, and only the program, reviewed before, protects them. On every session the last value is at most five days old, as `src/basket.py` asks.

## D8. Result

**It passes** if nothing stops it (D2, D3 and D7) and no gross difference nor big move is left to settle. The report has counts, dates and the size of the differences between sources, without their sign: no price, no return, no rank. The adjusted prices of each source stay in `data/`, with their sha256 in the record; the card uses those files and no other, and only if the record says that the audit passed.

**If a document corrects a price, a dividend or a split, or confirms that a gross difference or a big move is real,** that goes in a dated file with its document, reviewed; the downloaded files do not change; and the audit is done again, with another yes, in another folder, with that file and nothing else changed. Its record takes the place of the first one, which stays. All of this is before the card.

**What it could cost.** **An error that both sources share is seen only if it moves a day over 25 %.** A false fall of 20 % in both would pass. So would an error that one source takes from the other, under 5 points. It could make the card pass or fail wrongly. If it passes, the check of D5 comes before any paper; if it fails, a good idea could be lost, and the card says it. The numbers of these rules (0.5, 5 and 25 points, five closes and 13 opens) are judgements: how many errors they catch was not measured.
