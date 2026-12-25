# Phase 8, M1. Rules of the data audit: addendum 1

Approved by the owner on 2026-12-24, before any Phase 8 price was downloaded. It completes
[`phase-8-m1-audit-rules.md`](phase-8-m1-audit-rules.md), which is not edited. Where they differ, this addendum wins.
It answers the 24 doubts found while the code was written, and adds one protection. No tolerance between sources and no
limit of A6 or A7 changes.

## B1. Incomplete answers (new)

There is one download, so an incomplete answer must not be saved as a complete one. Before anything is saved, these
cases count as a technical failure (A2, point 5): nothing is saved and the download can be repeated.

- A price table of either source has valid dates for fewer than 95 % of the expected sessions of the fund. For DBC they
  count from 2006-02-28.
- DGS3MO has a value on fewer than 95 % of the expected sessions.
- A source brings no dividend at all for a fund other than GLD.

If the same case happens twice for the same table, it is no longer treated as a technical failure: the work stops and
the owner decides. The messages have counts only.

## B2. Rules that change

| Rule | From now on |
|---|---|
| C1 | Another ticker: the fund does not pass. The right ticker with a name that lacks the expected words: **doubtful**. The owner decides with a record of the issuer, for that exact name |
| A3, check | A step is explained only by an event resolved with the issuer or by a day whose close was already resolved. The report lists the explained steps too, each with what explains it |
| C4 and C6 on opens that do not trade | They are listed and need no resolution, because A7 calls those opens information. This includes the opens of days taken from Yahoo. The close of that day keeps its own checks |
| A7, units of Yahoo | The splits undone are those of Yahoo, except on a date whose event was resolved: there, the resolved split is used. The daily comparison stays the same |
| A7, split later than the window | It is undone if the median ratio between the closes of the two sources, rounded, is a whole number of 2 or more (or its inverse) and, after undoing it, the closes agree on at least 99.5 % of the common sessions. The days that do not agree count as disagreements |
| Final prices | Only if the whole M1 passes, the audited open and close, their source, the factor and the resolved events are saved in `data/phase8_m1_audited/`, with their sha256 in `run.json`. A saved set is never overwritten: if a later audit gives another one, the program refuses and the owner is told |

## B3. Readings confirmed

| # | Point | Confirmed reading |
|---|---|---|
| 1 | Late row (A2, point 2) | It is not a technical failure. The program refuses another launch. The cause is corrected, the reviewer reads the change and the owner decides |
| 2 | First or last session absent | It is saved and reported, and A6 judges it, unless B1 applies |
| 3 | Wrong symbol or currency in Yahoo | Technical failure |
| 6 | First row of DBC | The one of Tiingo |
| 7 | Repeated row in Yahoo | That day has no witness |
| 8 | Row taken from Yahoo that fails C4 or C6 | Doubtful, for the close and for the opens that trade |
| 9 | C5 when the session before is missing | Compared with the last row that exists |
| 11 | C4 or C6 while both sources agree | Listed and resolved with A7, but it does not count in the limit |
| 14 | Noise of the numbers of Yahoo | Differences are rounded to 4 decimals of a dollar before they are compared |
| 15 | Days taken from Yahoo in the limits of A7 | They are not disagreements, and they count in the total of sessions |
| 16 | First opens of the month before March 2007 | Listed as key days, for information |
| 17 | Differences in the report | Only in percent, because percent and USD together give the price |
| 18 | Dividends of Yahoo | Also put back in the units of their day |
| 19 | Amounts of the issuer | Written in the units of the day of the payment. Whoever writes them checks it |
| 20 | "One error" in 2008 or 2020 (A8) | Any difference between Tiingo and the issuer above the tolerance of A8, even if already resolved |
| 21 | Usual gap between payments | The median, in calendar days, with at least three payments |
| 22 | GLD | It also needs its record of 2008 and 2020, and any payment goes to the issuer |
| 23 | Rate outside 0 to 8 | M1 stops until its agreement with H.15 is written down |

The numbers are those of the report of the owner on the code of commit `1eed4e9c8868644e9aa67256ba3d2e18234a7816`. The six
that are missing here (4, 5, 10, 12, 13 and 24) are in B2.

## B4. For the record

The changes to C1, to the opens that do not trade and to both points of A7 are less strict than what the code did before.
They were decided without having seen any data.
