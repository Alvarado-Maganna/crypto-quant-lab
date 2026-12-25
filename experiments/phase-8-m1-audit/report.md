# Phase 8, M1. Data audit

Written by `scripts/run_phase8_m1_audit.py` with the rules of `experiments/phase-8-m1-audit-rules.md` and its addenda 1 to 11. It has counts, dates, pass or fail, and the size without sign of the differences between sources. It has no price and no return.

**Result: M1 passes.**

## What is final and what is pending

**Final: the limits and the prices.** The third witness was used, and no fourth source is looked for (H5).

- SPY: within the limits. Doubtful prices: 0
- EFA: within the limits. Doubtful prices: 0
- EEM: within the limits. Doubtful prices: 0
- VNQ: within the limits. Doubtful prices: 0
- IEF: within the limits. Doubtful prices: 0
- GLD: within the limits. Doubtful prices: 0
- DBC: within the limits. Doubtful prices: 0

EEM is judged by this count, with its split settled (L1). Before it was settled, in the second audit (commit `da26bd124c14f4a06113194fa51c14a98ab18c2c`): closes in dispute 29 without the witness and 0 left, now 29 and 0; first opens in dispute 3 without the witness and 0 left, now 3 and 0.

**Pending: the records of the issuers.** Cases: 0.


**VNQ: 2008, 2020 checked only by the totals of its fiscal years (M4).** This is weaker than A8: it checks the total and not each payment, and a payment with the same wrong date in both sources would not be seen. The tolerance is taken over the total of the year. One payment can be wrong by several times what A8 allows, and two errors can cancel.

**EEM: units of the payments of the issuer (M2).** The units before the split were chosen because they agree with Tiingo. An error of exactly 3 times in both sources would not be seen.

**DBC: rounded amounts of 2006-12-18, 2007-12-17, 2008-12-15 (P2).** The issuer gives these amounts with fewer than four decimals. They agree if the payment of Tiingo, rounded to the same decimals, is equal. This is less strict than A8: with two decimals, up to half a cent. It is only for DBC.

## To read first

- Close resolved or replaced within one session of an ex-date (F3): VNQ 2006-03-17, witness: yahoo, ex-date 2006-03-20
- Close resolved or replaced within one session of an ex-date (F3): VNQ 2006-09-22, witness: yahoo, ex-date 2006-09-25
- Close resolved or replaced within one session of an ex-date (F3): VNQ 2006-12-26, witness: tiingo, ex-date 2006-12-22
- Close resolved or replaced within one session of an ex-date (F3): VNQ 2014-06-23, witness: yahoo, ex-date 2014-06-24
- Close resolved or replaced within one session of an ex-date (F3): IEF 2006-10-31, witness: yahoo, ex-date 2006-11-01
- Close resolved or replaced within one session of an ex-date (F3): IEF 2007-01-31, witness: yahoo, ex-date 2007-02-01

## The third witness

**Addendum 5 is less strict than the rules the funds failed, and it was decided knowing that they failed.** The first audit (commit `b677531c80c5247ce157d54556a7926e869abc28`) stopped M1: EEM, VNQ and DBC were above the limit of closes of A7. The columns "without" are the count of those rules. Only what the witness does not settle counts in the limits.

A settled price means: **"a second source of unknown origin supports this price"**. If the witness copies one of the two sources, it will always be valid and will support that source even where it is wrong. "Both" is counted apart, because it does not say who is right (J4).

What addendum 5 did not say (J6):

- All seven funds failed the first audit, and 13 closes (DBC 11, VNQ 1, GLD 1) and 3 opens that trade (VNQ) were doubtful.
- The exchange dates do not fit in the same way: the groups of DBC and VNQ end the session before the move, and the one of EEM starts after it. The dates do not explain why the groups of DBC and VNQ start in August 2008.
- The window of the witness ends in March 2017 because the last disagreement is of that month.
- The witness was chosen because it could be downloaded, not because it was known to be independent.

| Fund | Valid for closes | Valid for opens | Closes in dispute: without the witness | settled | left (limit) | First opens in dispute: without the witness | settled | left (limit) | Prices of Yahoo used: closes | first opens |
|---|---|---|---|---|---|---|---|---|---|---|
| SPY | yes | yes | 6 | 6 | 0 (25) | 0 | 0 | 0 (11) | 5 | 0 |
| EFA | yes | yes | 15 | 15 | 0 (25) | 1 | 1 | 0 (11) | 9 | 1 |
| EEM | yes | yes | 29 ABOVE THE LIMIT | 29 | 0 (25) | 3 | 3 | 0 (11) | 6 | 3 |
| VNQ | yes | yes | 39 ABOVE THE LIMIT | 39 | 0 (25) | 8 | 8 | 0 (11) | 34 | 8 |
| IEF | yes | yes | 9 | 9 | 0 (25) | 1 | 1 | 0 (11) | 5 | 1 |
| GLD | yes | yes | 8 | 8 | 0 (25) | 6 | 6 | 0 (11) | 5 | 5 |
| DBC | yes | yes | 68 ABOVE THE LIMIT | 68 | 0 (24) | 1 | 1 | 0 (11) | 62 | 1 |

Files that agree with Tiingo on fewer than 50% of their control closes (J2): none. At that share or more, a file is never repeated.

- Expected sessions: 5009
- First graded month: 2007-03
- Expected sessions missing in every fund and source: none
- Closed days present in every fund and source: none

## The seven funds

| Fund | Result | Name in Tiingo | First row | Last row | Sessions | Replaced days | Close disagreements (limit) | First-open disagreements (limit) | Doubtful |
|---|---|---|---|---|---|---|---|---|---|
| SPY | passes | SPDR S&P 500 ETF Trust | 2006-01-03 | 2025-11-28 | 5009 | 0 | 0 (25) | 0 (11) | 0 |
| EFA | passes | ISHARES MSCI EAFE ETF  | 2006-01-03 | 2025-11-28 | 5009 | 0 | 0 (25) | 0 (11) | 0 |
| EEM | passes | ISHARES MSCI EMERGING MARKETS ETF  | 2006-01-03 | 2025-11-28 | 5009 | 0 | 0 (25) | 0 (11) | 0 |
| VNQ | passes | VANGUARD REAL ESTATE INDEX FUND ETF SHARES | 2006-01-03 | 2025-11-28 | 5009 | 0 | 0 (25) | 0 (11) | 0 |
| IEF | passes | ISHARES 7-10 YEAR TREASURY BOND ETF  | 2006-01-03 | 2025-11-28 | 5009 | 0 | 0 (25) | 0 (11) | 0 |
| GLD | passes | SPDR Gold Shares ETF | 2006-01-03 | 2025-11-28 | 5009 | 0 | 0 (25) | 0 (11) | 0 |
| DBC | passes | Invesco DB Commodity Index Tracking Fund | 2006-02-03 | 2025-11-28 | 4987 | 0 | 0 (24) | 0 (11) | 0 |

## SPY

- Rows: 5009 in Tiingo, 5009 in Yahoo
- Repeated days: none. Rows on closed days: none
- Rows that count as missing: C3 none; C5 none
- Rows of Yahoo that do not count: repeated none; closed days none; C3 none; C5 none
- Days taken from Yahoo: none. Missing in both: none
- Days without witness: 0. Opens of other days that differ (for information): 4
- Days without high, low or volume: 0 in Tiingo, 0 in Yahoo
- Split after the window undone in Yahoo: no
- Payments used: 79. Splits used: 0. Events resolved: none. Years checked with the issuer: 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025
- Adjusted close of Tiingo: 5009 days compared, 2 steps, not explained: none
- Differences between Tiingo and the issuer (N1): none
- Step explained: 2015-08-25 to 2015-08-26: close of 2015-08-26, resolved: witness: yahoo; close of 2015-08-27, resolved: witness: yahoo
- Step explained: 2015-08-26 to 2015-08-27: close of 2015-08-26, resolved: witness: yahoo; close of 2015-08-27, resolved: witness: yahoo

Third witness (addenda 5 to 7):

- Units: raw. Control closes in agreement: 2820 taken as raw, 2820 taken as adjusted for splits
- Valid for the closes: it has a price on 2831 of 2831 sessions (100.00 %, at least 95%), and agrees on 2820 of the 2825 control closes with a price (99.82 %, at least 99%). Control closes in all: 2825
- Valid for the opens: it has a price on 2831 of 2831 sessions (100.00 %, at least 95%), and agrees on 2818 of the 2827 control opens with a price (99.68 %, at least 95%). Control opens in all: 2827
- File SPY_1.csv: it agrees on 2820 of its 2825 control closes with a price (99.82 %)
- Rows on days that are not sessions: 4. They are not used

| Days in dispute | Tiingo only | equal to the cent | Yahoo only | equal to the cent | Both | equal to Tiingo | equal to Yahoo | Neither | No price |
|---|---|---|---|---|---|---|---|---|---|
| Closes, all | 1 | 1 | 5 | 5 | 0 | 0 | 0 | 0 | 0 |
| First opens, all | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

Key days in dispute:

| Date | Price | The witness agrees with | Result | Without the witness |
|---|---|---|---|---|
| 2015-08-31 | close | yahoo | witness: yahoo | kept |

Disagreements between sources:

| Date | Price | Key day | Difference (%) | Resolution |
|---|---|---|---|---|
| 2015-08-21 | close | no | 0.101 | witness: tiingo (without the witness: kept) |
| 2015-08-26 | close | no | 0.113 | witness: yahoo (without the witness: kept) |
| 2015-08-27 | close | no | 0.055 | witness: yahoo (without the witness: kept) |
| 2015-08-31 | close | yes | 0.066 | witness: yahoo (without the witness: kept) |
| 2015-09-03 | close | no | 0.051 | witness: yahoo (without the witness: kept) |
| 2015-09-28 | close | no | 0.053 | witness: yahoo (without the witness: kept) |

## EFA

- Rows: 5009 in Tiingo, 5009 in Yahoo
- Repeated days: none. Rows on closed days: none
- Rows that count as missing: C3 none; C5 none
- Rows of Yahoo that do not count: repeated none; closed days none; C3 none; C5 none
- Days taken from Yahoo: none. Missing in both: none
- Days without witness: 0. Opens of other days that differ (for information): 29
- Days without high, low or volume: 0 in Tiingo, 0 in Yahoo
- Split after the window undone in Yahoo: no
- Payments used: 38. Splits used: 0. Events resolved: none. Years checked with the issuer: 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025
- Adjusted close of Tiingo: 5009 days compared, 16 steps, not explained: none
- Differences between Tiingo and the issuer (N1): none
- Step explained: 2006-01-17 to 2006-01-18: close of 2006-01-18, resolved: witness: yahoo
- Step explained: 2006-01-18 to 2006-01-19: close of 2006-01-18, resolved: witness: yahoo
- Step explained: 2006-04-13 to 2006-04-17: close of 2006-04-17, resolved: witness: yahoo
- Step explained: 2006-04-17 to 2006-04-18: close of 2006-04-17, resolved: witness: yahoo
- Step explained: 2006-06-08 to 2006-06-09: close of 2006-06-09, resolved: witness: yahoo
- Step explained: 2006-06-09 to 2006-06-12: close of 2006-06-09, resolved: witness: yahoo
- Step explained: 2007-03-01 to 2007-03-02: close of 2007-03-02, resolved: witness: yahoo
- Step explained: 2007-03-02 to 2007-03-05: close of 2007-03-02, resolved: witness: yahoo
- Step explained: 2007-06-19 to 2007-06-20: close of 2007-06-20, resolved: witness: yahoo
- Step explained: 2007-06-20 to 2007-06-21: close of 2007-06-20, resolved: witness: yahoo
- Step explained: 2007-08-16 to 2007-08-17: close of 2007-08-17, resolved: witness: yahoo
- Step explained: 2007-08-17 to 2007-08-20: close of 2007-08-17, resolved: witness: yahoo
- Step explained: 2011-10-26 to 2011-10-27: close of 2011-10-27, resolved: witness: yahoo
- Step explained: 2011-10-27 to 2011-10-28: close of 2011-10-27, resolved: witness: yahoo
- Step explained: 2014-07-16 to 2014-07-17: close of 2014-07-17, resolved: witness: yahoo
- Step explained: 2014-07-17 to 2014-07-18: close of 2014-07-17, resolved: witness: yahoo

Third witness (addenda 5 to 7):

- Units: raw. Control closes in agreement: 2815 taken as raw, 2815 taken as adjusted for splits
- Valid for the closes: it has a price on 2831 of 2831 sessions (100.00 %, at least 95%), and agrees on 2815 of the 2816 control closes with a price (99.96 %, at least 99%). Control closes in all: 2816
- Valid for the opens: it has a price on 2831 of 2831 sessions (100.00 %, at least 95%), and agrees on 2803 of the 2804 control opens with a price (99.96 %, at least 95%). Control opens in all: 2804
- File EFA_1.csv: it agrees on 2815 of its 2816 control closes with a price (99.96 %)
- Rows on days that are not sessions: 2. They are not used

| Days in dispute | Tiingo only | equal to the cent | Yahoo only | equal to the cent | Both | equal to Tiingo | equal to Yahoo | Neither | No price |
|---|---|---|---|---|---|---|---|---|---|
| Closes, all | 6 | 6 | 9 | 9 | 0 | 0 | 0 | 0 | 0 |
| First opens, all | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

Key days in dispute:

| Date | Price | The witness agrees with | Result | Without the witness |
|---|---|---|---|---|
| 2007-03-30 | close | tiingo | witness: tiingo | kept |
| 2007-12-03 | open | yahoo | witness: yahoo | kept |

Disagreements between sources:

| Date | Price | Key day | Difference (%) | Resolution |
|---|---|---|---|---|
| 2006-01-18 | close | no | 0.296 | witness: yahoo (without the witness: kept) |
| 2006-04-17 | close | no | 0.107 | witness: yahoo (without the witness: kept) |
| 2006-06-09 | close | no | 0.338 | witness: yahoo (without the witness: kept) |
| 2006-09-05 | close | no | 0.146 | witness: tiingo (without the witness: kept) |
| 2006-09-15 | close | no | 0.105 | witness: tiingo (without the witness: kept) |
| 2006-09-26 | close | no | 0.119 | witness: tiingo (without the witness: kept) |
| 2006-10-04 | close | no | 0.058 | witness: tiingo (without the witness: kept) |
| 2007-03-02 | close | no | 0.138 | witness: yahoo (without the witness: kept) |
| 2007-03-30 | close | yes | 0.052 | witness: tiingo (without the witness: kept) |
| 2007-06-20 | close | no | 0.643 | witness: yahoo (without the witness: kept) |
| 2007-06-28 | close | no | 0.100 | witness: tiingo (without the witness: kept) |
| 2007-07-27 | close | no | 0.052 | witness: yahoo (without the witness: kept) |
| 2007-08-17 | close | no | 0.107 | witness: yahoo (without the witness: kept) |
| 2007-12-03 | open | yes | 0.338 | witness: yahoo (without the witness: kept) |
| 2011-10-27 | close | no | 0.253 | witness: yahoo (without the witness: kept) |
| 2014-07-17 | close | no | 0.781 | witness: yahoo (without the witness: kept) |

## EEM

- Rows: 5009 in Tiingo, 5009 in Yahoo
- Repeated days: none. Rows on closed days: none
- Rows that count as missing: C3 none; C5 none
- Rows of Yahoo that do not count: repeated none; closed days none; C3 none; C5 none
- Days taken from Yahoo: none. Missing in both: none
- Days without witness: 0. Opens of other days that differ (for information): 116
- Days without high, low or volume: 0 in Tiingo, 0 in Yahoo
- Split after the window undone in Yahoo: no
- Payments used: 41. Splits used: 1. Events resolved: 2008-07-24. Years checked with the issuer: 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025
- Adjusted close of Tiingo: 5009 days compared, 12 steps, not explained: none
- Differences between Tiingo and the issuer (N1): none
- Payments of the issuer before the split of 2008-07-24 (M2 and P1): 3. They agree with Tiingo: 0 as they come and 3 multiplied by 3. Taken all multiplied by 3. The units before the split were chosen because they agree with Tiingo. An error of exactly 3 times in both sources would not be seen.
- Step explained: 2006-01-17 to 2006-01-18: close of 2006-01-18, resolved: witness: yahoo
- Step explained: 2006-01-18 to 2006-01-19: close of 2006-01-18, resolved: witness: yahoo
- Step explained: 2007-06-19 to 2007-06-20: close of 2007-06-20, resolved: witness: yahoo
- Step explained: 2007-06-20 to 2007-06-21: close of 2007-06-20, resolved: witness: yahoo
- Step explained: 2007-07-26 to 2007-07-27: close of 2007-07-27, resolved: witness: yahoo
- Step explained: 2007-07-27 to 2007-07-30: close of 2007-07-27, resolved: witness: yahoo
- Step explained: 2007-08-16 to 2007-08-17: close of 2007-08-17, resolved: witness: yahoo
- Step explained: 2007-08-17 to 2007-08-20: close of 2007-08-17, resolved: witness: yahoo
- Step explained: 2009-03-23 to 2009-03-24: close of 2009-03-24, resolved: witness: yahoo
- Step explained: 2009-03-24 to 2009-03-25: close of 2009-03-24, resolved: witness: yahoo
- Step explained: 2011-10-26 to 2011-10-27: close of 2011-10-27, resolved: witness: yahoo
- Step explained: 2011-10-27 to 2011-10-28: close of 2011-10-27, resolved: witness: yahoo

Events resolved:

| Date | By | Cause | Matches | Step with the resolved amount | Confirmed by the owner |
|---|---|---|---|---|---|
| 2008-07-24 | issuer | sources differ | Yahoo | none | - |

Third witness (addenda 5 to 7):

- Units: adjusted for splits. Control closes in agreement: 2182 taken as raw, 2799 taken as adjusted for splits
- Valid for the closes: it has a price on 2831 of 2831 sessions (100.00 %, at least 95%), and agrees on 2799 of the 2802 control closes with a price (99.89 %, at least 99%). Control closes in all: 2802
- Valid for the opens: it has a price on 2831 of 2831 sessions (100.00 %, at least 95%), and agrees on 2717 of the 2718 control opens with a price (99.96 %, at least 95%). Control opens in all: 2718
- File EEM_1.csv: it agrees on 2799 of its 2802 control closes with a price (99.89 %)
- Rows on days that are not sessions: 1. They are not used

| Days in dispute | Tiingo only | equal to the cent | Yahoo only | equal to the cent | Both | equal to Tiingo | equal to Yahoo | Neither | No price |
|---|---|---|---|---|---|---|---|---|---|
| Closes, all | 23 | 23 | 6 | 6 | 0 | 0 | 0 | 0 | 0 |
| First opens, all | 0 | 0 | 3 | 3 | 0 | 0 | 0 | 0 | 0 |
| Closes, 2007-02-22 to 2007-08-17 | 21 | 21 | 3 | 3 | 0 | 0 | 0 | 0 | 0 |
| First opens, 2007-02-22 to 2007-08-17 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

Agreement with Tiingo on the control days in and around 2007-02-22 to 2007-08-17. For information: it is not in addendum 5, the owner asked for it before the files of the witness were downloaded, and it decides nothing.

| Sessions | Control closes | with a price | it agrees | Control opens | with a price | it agrees |
|---|---|---|---|---|---|---|
| 20 sessions before | 20 | 20 | 20 | 18 | 18 | 18 |
| Inside | 100 | 100 | 99 | 105 | 105 | 105 |
| 20 sessions after | 20 | 20 | 20 | 20 | 20 | 20 |

Key days in dispute:

| Date | Price | The witness agrees with | Result | Without the witness |
|---|---|---|---|---|
| 2006-08-01 | open | yahoo | for information | for information |
| 2006-11-01 | open | yahoo | for information | for information |
| 2007-01-03 | open | yahoo | for information | for information |
| 2007-02-28 | close | tiingo | witness: tiingo | kept |
| 2007-05-31 | close | tiingo | witness: tiingo | kept |
| 2007-06-01 | open | yahoo | witness: yahoo | kept |
| 2007-10-01 | open | yahoo | witness: yahoo | kept |
| 2008-05-01 | open | yahoo | witness: yahoo | kept |

Disagreements between sources:

| Date | Price | Key day | Difference (%) | Resolution |
|---|---|---|---|---|
| 2006-01-18 | close | no | 0.640 | witness: yahoo (without the witness: kept) |
| 2006-08-01 | open | yes | 0.800 | for information (without the witness: for information) |
| 2006-11-01 | open | yes | 0.345 | for information (without the witness: for information) |
| 2007-01-03 | open | yes | 0.389 | for information (without the witness: for information) |
| 2007-02-22 | close | no | 0.127 | witness: tiingo (without the witness: kept) |
| 2007-02-28 | close | yes | 0.774 | witness: tiingo (without the witness: kept) |
| 2007-03-05 | close | no | 0.057 | witness: tiingo (without the witness: kept) |
| 2007-03-07 | close | no | 0.073 | witness: tiingo (without the witness: kept) |
| 2007-03-08 | close | no | 0.197 | witness: tiingo (without the witness: kept) |
| 2007-03-13 | close | no | 0.339 | witness: tiingo (without the witness: kept) |
| 2007-03-16 | close | no | 0.063 | witness: tiingo (without the witness: kept) |
| 2007-03-19 | close | no | 0.053 | witness: tiingo (without the witness: kept) |
| 2007-03-20 | close | no | 0.115 | witness: tiingo (without the witness: kept) |
| 2007-03-23 | close | no | 0.094 | witness: tiingo (without the witness: kept) |
| 2007-03-26 | close | no | 0.189 | witness: tiingo (without the witness: kept) |
| 2007-03-28 | close | no | 0.210 | witness: tiingo (without the witness: kept) |
| 2007-04-02 | close | no | 0.128 | witness: tiingo (without the witness: kept) |
| 2007-04-03 | close | no | 0.101 | witness: tiingo (without the witness: kept) |
| 2007-04-05 | close | no | 0.183 | witness: tiingo (without the witness: kept) |
| 2007-04-13 | close | no | 0.114 | witness: tiingo (without the witness: kept) |
| 2007-04-23 | close | no | 0.131 | witness: tiingo (without the witness: kept) |
| 2007-04-25 | close | no | 0.105 | witness: tiingo (without the witness: kept) |
| 2007-05-31 | close | yes | 0.126 | witness: tiingo (without the witness: kept) |
| 2007-06-01 | open | yes | 0.273 | witness: yahoo (without the witness: kept) |
| 2007-06-12 | close | no | 0.056 | witness: tiingo (without the witness: kept) |
| 2007-06-20 | close | no | 0.634 | witness: yahoo (without the witness: kept) |
| 2007-07-16 | close | no | 0.057 | witness: tiingo (without the witness: kept) |
| 2007-07-27 | close | no | 0.418 | witness: yahoo (without the witness: kept) |
| 2007-08-17 | close | no | 0.529 | witness: yahoo (without the witness: kept) |
| 2007-10-01 | open | yes | 0.466 | witness: yahoo (without the witness: kept) |
| 2008-05-01 | open | yes | 0.543 | witness: yahoo (without the witness: kept) |
| 2009-03-24 | close | no | 0.317 | witness: yahoo (without the witness: kept) |
| 2011-10-27 | close | no | 0.140 | witness: yahoo (without the witness: kept) |
| 2012-10-25 | close | no | 0.072 | witness: tiingo (without the witness: kept) |
| 2017-03-20 | close | no | 0.088 | witness: tiingo (without the witness: kept) |

## VNQ

- Rows: 5009 in Tiingo, 5009 in Yahoo
- Repeated days: none. Rows on closed days: none
- Rows that count as missing: C3 none; C5 none
- Rows of Yahoo that do not count: repeated none; closed days none; C3 none; C5 none
- Days taken from Yahoo: none. Missing in both: none
- Days without witness: 0. Opens of other days that differ (for information): 65
- Days without high, low or volume: 0 in Tiingo, 0 in Yahoo
- Split after the window undone in Yahoo: no
- Payments used: 79. Splits used: 0. Events resolved: none. Years checked with the issuer: none
- Adjusted close of Tiingo: 5009 days compared, 39 steps, not explained: none
- Differences between Tiingo and the issuer (N1): none
- Fiscal years of the issuer (M4): 2007-02-01 to 2008-01-31 agrees, 2008-02-01 to 2009-01-31 agrees, 2019-02-01 to 2020-01-31 agrees, 2020-02-01 to 2021-01-31 agrees
- Years checked only by those totals: 2008, 2020. This is weaker than A8: it checks the total and not each payment, and a payment with the same wrong date in both sources would not be seen. The tolerance is taken over the total of the year. One payment can be wrong by several times what A8 allows, and two errors can cancel.
- Step explained: 2006-03-16 to 2006-03-17: close of 2006-03-17, resolved: witness: yahoo
- Step explained: 2006-03-17 to 2006-03-20: close of 2006-03-17, resolved: witness: yahoo
- Step explained: 2006-09-21 to 2006-09-22: close of 2006-09-22, resolved: witness: yahoo
- Step explained: 2006-09-22 to 2006-09-25: close of 2006-09-22, resolved: witness: yahoo
- Step explained: 2007-06-19 to 2007-06-20: close of 2007-06-20, resolved: witness: yahoo
- Step explained: 2007-06-20 to 2007-06-21: close of 2007-06-20, resolved: witness: yahoo
- Step explained: 2008-08-07 to 2008-08-08: close of 2008-08-08, resolved: witness: yahoo; close of 2008-08-11, resolved: witness: yahoo; close of 2008-08-12, resolved: witness: yahoo
- Step explained: 2008-08-08 to 2008-08-11: close of 2008-08-08, resolved: witness: yahoo; close of 2008-08-11, resolved: witness: yahoo; close of 2008-08-12, resolved: witness: yahoo
- Step explained: 2008-08-15 to 2008-08-18: close of 2008-08-14, resolved: witness: yahoo; close of 2008-08-15, resolved: witness: yahoo; close of 2008-08-18, resolved: witness: yahoo; close of 2008-08-19, resolved: witness: yahoo; close of 2008-08-20, resolved: witness: yahoo; close of 2008-08-21, resolved: witness: yahoo; close of 2008-08-22, resolved: witness: yahoo
- Step explained: 2008-08-18 to 2008-08-19: close of 2008-08-14, resolved: witness: yahoo; close of 2008-08-15, resolved: witness: yahoo; close of 2008-08-18, resolved: witness: yahoo; close of 2008-08-19, resolved: witness: yahoo; close of 2008-08-20, resolved: witness: yahoo; close of 2008-08-21, resolved: witness: yahoo; close of 2008-08-22, resolved: witness: yahoo
- Step explained: 2008-08-21 to 2008-08-22: close of 2008-08-14, resolved: witness: yahoo; close of 2008-08-15, resolved: witness: yahoo; close of 2008-08-18, resolved: witness: yahoo; close of 2008-08-19, resolved: witness: yahoo; close of 2008-08-20, resolved: witness: yahoo; close of 2008-08-21, resolved: witness: yahoo; close of 2008-08-22, resolved: witness: yahoo
- Step explained: 2008-08-22 to 2008-08-25: close of 2008-08-14, resolved: witness: yahoo; close of 2008-08-15, resolved: witness: yahoo; close of 2008-08-18, resolved: witness: yahoo; close of 2008-08-19, resolved: witness: yahoo; close of 2008-08-20, resolved: witness: yahoo; close of 2008-08-21, resolved: witness: yahoo; close of 2008-08-22, resolved: witness: yahoo
- Step explained: 2008-08-25 to 2008-08-26: close of 2008-08-26, resolved: witness: yahoo; close of 2008-08-27, resolved: witness: yahoo; close of 2008-08-28, resolved: witness: yahoo; close of 2008-08-29, resolved: witness: yahoo; close of 2008-09-02, resolved: witness: yahoo; close of 2008-09-03, resolved: witness: yahoo
- Step explained: 2008-08-26 to 2008-08-27: close of 2008-08-26, resolved: witness: yahoo; close of 2008-08-27, resolved: witness: yahoo; close of 2008-08-28, resolved: witness: yahoo; close of 2008-08-29, resolved: witness: yahoo; close of 2008-09-02, resolved: witness: yahoo; close of 2008-09-03, resolved: witness: yahoo
- Step explained: 2008-08-27 to 2008-08-28: close of 2008-08-26, resolved: witness: yahoo; close of 2008-08-27, resolved: witness: yahoo; close of 2008-08-28, resolved: witness: yahoo; close of 2008-08-29, resolved: witness: yahoo; close of 2008-09-02, resolved: witness: yahoo; close of 2008-09-03, resolved: witness: yahoo
- Step explained: 2008-08-28 to 2008-08-29: close of 2008-08-26, resolved: witness: yahoo; close of 2008-08-27, resolved: witness: yahoo; close of 2008-08-28, resolved: witness: yahoo; close of 2008-08-29, resolved: witness: yahoo; close of 2008-09-02, resolved: witness: yahoo; close of 2008-09-03, resolved: witness: yahoo
- Step explained: 2008-08-29 to 2008-09-02: close of 2008-08-26, resolved: witness: yahoo; close of 2008-08-27, resolved: witness: yahoo; close of 2008-08-28, resolved: witness: yahoo; close of 2008-08-29, resolved: witness: yahoo; close of 2008-09-02, resolved: witness: yahoo; close of 2008-09-03, resolved: witness: yahoo
- Step explained: 2008-09-03 to 2008-09-04: close of 2008-08-26, resolved: witness: yahoo; close of 2008-08-27, resolved: witness: yahoo; close of 2008-08-28, resolved: witness: yahoo; close of 2008-08-29, resolved: witness: yahoo; close of 2008-09-02, resolved: witness: yahoo; close of 2008-09-03, resolved: witness: yahoo
- Step explained: 2008-09-04 to 2008-09-05: close of 2008-09-05, resolved: witness: yahoo
- Step explained: 2008-09-05 to 2008-09-08: close of 2008-09-05, resolved: witness: yahoo
- Step explained: 2008-09-08 to 2008-09-09: close of 2008-09-09, resolved: witness: yahoo; close of 2008-09-10, resolved: witness: yahoo; close of 2008-09-11, resolved: witness: yahoo; close of 2008-09-12, resolved: witness: yahoo; close of 2008-09-15, resolved: witness: yahoo; close of 2008-09-16, resolved: witness: yahoo; close of 2008-09-17, resolved: witness: yahoo; close of 2008-09-18, resolved: witness: yahoo
- Step explained: 2008-09-09 to 2008-09-10: close of 2008-09-09, resolved: witness: yahoo; close of 2008-09-10, resolved: witness: yahoo; close of 2008-09-11, resolved: witness: yahoo; close of 2008-09-12, resolved: witness: yahoo; close of 2008-09-15, resolved: witness: yahoo; close of 2008-09-16, resolved: witness: yahoo; close of 2008-09-17, resolved: witness: yahoo; close of 2008-09-18, resolved: witness: yahoo
- Step explained: 2008-09-10 to 2008-09-11: close of 2008-09-09, resolved: witness: yahoo; close of 2008-09-10, resolved: witness: yahoo; close of 2008-09-11, resolved: witness: yahoo; close of 2008-09-12, resolved: witness: yahoo; close of 2008-09-15, resolved: witness: yahoo; close of 2008-09-16, resolved: witness: yahoo; close of 2008-09-17, resolved: witness: yahoo; close of 2008-09-18, resolved: witness: yahoo
- Step explained: 2008-09-11 to 2008-09-12: close of 2008-09-09, resolved: witness: yahoo; close of 2008-09-10, resolved: witness: yahoo; close of 2008-09-11, resolved: witness: yahoo; close of 2008-09-12, resolved: witness: yahoo; close of 2008-09-15, resolved: witness: yahoo; close of 2008-09-16, resolved: witness: yahoo; close of 2008-09-17, resolved: witness: yahoo; close of 2008-09-18, resolved: witness: yahoo
- Step explained: 2008-09-12 to 2008-09-15: close of 2008-09-09, resolved: witness: yahoo; close of 2008-09-10, resolved: witness: yahoo; close of 2008-09-11, resolved: witness: yahoo; close of 2008-09-12, resolved: witness: yahoo; close of 2008-09-15, resolved: witness: yahoo; close of 2008-09-16, resolved: witness: yahoo; close of 2008-09-17, resolved: witness: yahoo; close of 2008-09-18, resolved: witness: yahoo
- Step explained: 2008-09-15 to 2008-09-16: close of 2008-09-09, resolved: witness: yahoo; close of 2008-09-10, resolved: witness: yahoo; close of 2008-09-11, resolved: witness: yahoo; close of 2008-09-12, resolved: witness: yahoo; close of 2008-09-15, resolved: witness: yahoo; close of 2008-09-16, resolved: witness: yahoo; close of 2008-09-17, resolved: witness: yahoo; close of 2008-09-18, resolved: witness: yahoo
- Step explained: 2008-09-16 to 2008-09-17: close of 2008-09-09, resolved: witness: yahoo; close of 2008-09-10, resolved: witness: yahoo; close of 2008-09-11, resolved: witness: yahoo; close of 2008-09-12, resolved: witness: yahoo; close of 2008-09-15, resolved: witness: yahoo; close of 2008-09-16, resolved: witness: yahoo; close of 2008-09-17, resolved: witness: yahoo; close of 2008-09-18, resolved: witness: yahoo
- Step explained: 2008-09-17 to 2008-09-18: close of 2008-09-09, resolved: witness: yahoo; close of 2008-09-10, resolved: witness: yahoo; close of 2008-09-11, resolved: witness: yahoo; close of 2008-09-12, resolved: witness: yahoo; close of 2008-09-15, resolved: witness: yahoo; close of 2008-09-16, resolved: witness: yahoo; close of 2008-09-17, resolved: witness: yahoo; close of 2008-09-18, resolved: witness: yahoo
- Step explained: 2008-09-18 to 2008-09-19: close of 2008-09-09, resolved: witness: yahoo; close of 2008-09-10, resolved: witness: yahoo; close of 2008-09-11, resolved: witness: yahoo; close of 2008-09-12, resolved: witness: yahoo; close of 2008-09-15, resolved: witness: yahoo; close of 2008-09-16, resolved: witness: yahoo; close of 2008-09-17, resolved: witness: yahoo; close of 2008-09-18, resolved: witness: yahoo
- Step explained: 2014-06-20 to 2014-06-23: close of 2014-06-23, resolved: witness: yahoo
- Step explained: 2014-06-23 to 2014-06-24: close of 2014-06-23, resolved: witness: yahoo
- Step explained: 2014-07-16 to 2014-07-17: close of 2014-07-17, resolved: witness: yahoo
- Step explained: 2014-07-17 to 2014-07-18: close of 2014-07-17, resolved: witness: yahoo
- Step explained: 2014-07-31 to 2014-08-01: close of 2014-08-01, resolved: witness: yahoo
- Step explained: 2014-08-01 to 2014-08-04: close of 2014-08-01, resolved: witness: yahoo
- Step explained: 2014-08-15 to 2014-08-18: close of 2014-08-18, resolved: witness: yahoo
- Step explained: 2014-08-18 to 2014-08-19: close of 2014-08-18, resolved: witness: yahoo
- Step explained: 2014-08-25 to 2014-08-26: close of 2014-08-26, resolved: witness: yahoo
- Step explained: 2014-08-26 to 2014-08-27: close of 2014-08-26, resolved: witness: yahoo

Third witness (addenda 5 to 7):

- Units: raw. Control closes in agreement: 2792 taken as raw, 2792 taken as adjusted for splits
- Valid for the closes: it has a price on 2831 of 2831 sessions (100.00 %, at least 95%), and agrees on 2792 of the 2792 control closes with a price (100.00 %, at least 99%). Control closes in all: 2792
- Valid for the opens: it has a price on 2831 of 2831 sessions (100.00 %, at least 95%), and agrees on 2761 of the 2761 control opens with a price (100.00 %, at least 95%). Control opens in all: 2761
- File VNQ_1.csv: it agrees on 2792 of its 2792 control closes with a price (100.00 %)
- Rows on days that are not sessions: 4. They are not used

| Days in dispute | Tiingo only | equal to the cent | Yahoo only | equal to the cent | Both | equal to Tiingo | equal to Yahoo | Neither | No price |
|---|---|---|---|---|---|---|---|---|---|
| Closes, all | 5 | 5 | 34 | 34 | 0 | 0 | 0 | 0 | 0 |
| First opens, all | 0 | 0 | 8 | 8 | 0 | 0 | 0 | 0 | 0 |
| Closes, 2008-08-08 to 2008-09-18 | 0 | 0 | 25 | 25 | 0 | 0 | 0 | 0 | 0 |
| First opens, 2008-08-08 to 2008-09-18 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

Agreement with Tiingo on the control days in and around 2008-08-08 to 2008-09-18. For information: it is not in addendum 5, the owner asked for it before the files of the witness were downloaded, and it decides nothing.

| Sessions | Control closes | with a price | it agrees | Control opens | with a price | it agrees |
|---|---|---|---|---|---|---|
| 20 sessions before | 20 | 20 | 20 | 19 | 19 | 19 |
| Inside | 4 | 4 | 4 | 28 | 28 | 28 |
| 20 sessions after | 20 | 20 | 20 | 20 | 20 | 20 |

Key days in dispute:

| Date | Price | The witness agrees with | Result | Without the witness |
|---|---|---|---|---|
| 2006-09-29 | close | tiingo | witness: tiingo | kept |
| 2007-02-28 | close | tiingo | witness: tiingo | kept |
| 2007-05-01 | open | yahoo | witness: yahoo | kept |
| 2007-12-03 | open | yahoo | witness: yahoo | doubtful |
| 2008-03-03 | open | yahoo | witness: yahoo | kept |
| 2008-04-01 | open | yahoo | witness: yahoo | kept |
| 2008-05-01 | open | yahoo | witness: yahoo | kept |
| 2008-06-02 | open | yahoo | witness: yahoo | doubtful |
| 2008-07-01 | open | yahoo | witness: yahoo | doubtful |
| 2008-08-29 | close | yahoo | witness: yahoo | kept |
| 2015-09-01 | open | yahoo | witness: yahoo | kept |

Disagreements between sources:

| Date | Price | Key day | Difference (%) | Resolution |
|---|---|---|---|---|
| 2006-03-17 | close | no | 0.592 | witness: yahoo (without the witness: kept) |
| 2006-09-06 | close | no | 0.126 | witness: tiingo (without the witness: kept) |
| 2006-09-22 | close | no | 0.949 | witness: yahoo (without the witness: kept) |
| 2006-09-29 | close | yes | 0.153 | witness: tiingo (without the witness: kept) |
| 2006-12-26 | close | no | 0.066 | witness: tiingo (without the witness: kept) |
| 2007-02-28 | close | yes | 0.123 | witness: tiingo (without the witness: kept) |
| 2007-05-01 | open | yes | 0.290 | witness: yahoo (without the witness: kept) |
| 2007-06-20 | close | no | 1.505 | witness: yahoo (without the witness: doubtful) |
| 2007-12-03 | open | yes | 1.315 | witness: yahoo (without the witness: doubtful) |
| 2008-03-03 | open | yes | 0.388 | witness: yahoo (without the witness: kept) |
| 2008-04-01 | open | yes | 0.520 | witness: yahoo (without the witness: kept) |
| 2008-05-01 | open | yes | 0.575 | witness: yahoo (without the witness: kept) |
| 2008-05-08 | close | no | 0.076 | witness: yahoo (without the witness: kept) |
| 2008-06-02 | open | yes | 1.446 | witness: yahoo (without the witness: doubtful) |
| 2008-07-01 | open | yes | 1.335 | witness: yahoo (without the witness: doubtful) |
| 2008-08-08 | close | no | 0.258 | witness: yahoo (without the witness: kept) |
| 2008-08-11 | close | no | 0.063 | witness: yahoo (without the witness: kept) |
| 2008-08-12 | close | no | 0.096 | witness: yahoo (without the witness: kept) |
| 2008-08-14 | close | no | 0.096 | witness: yahoo (without the witness: kept) |
| 2008-08-15 | close | no | 0.144 | witness: yahoo (without the witness: kept) |
| 2008-08-18 | close | no | 0.571 | witness: yahoo (without the witness: kept) |
| 2008-08-19 | close | no | 0.200 | witness: yahoo (without the witness: kept) |
| 2008-08-20 | close | no | 0.116 | witness: yahoo (without the witness: kept) |
| 2008-08-21 | close | no | 0.102 | witness: yahoo (without the witness: kept) |
| 2008-08-22 | close | no | 0.279 | witness: yahoo (without the witness: kept) |
| 2008-08-26 | close | no | 0.385 | witness: yahoo (without the witness: kept) |
| 2008-08-27 | close | no | 0.631 | witness: yahoo (without the witness: kept) |
| 2008-08-28 | close | no | 0.161 | witness: yahoo (without the witness: kept) |
| 2008-08-29 | close | yes | 0.374 | witness: yahoo (without the witness: kept) |
| 2008-09-02 | close | no | 0.113 | witness: yahoo (without the witness: kept) |
| 2008-09-03 | close | no | 0.143 | witness: yahoo (without the witness: kept) |
| 2008-09-05 | close | no | 0.147 | witness: yahoo (without the witness: kept) |
| 2008-09-09 | close | no | 0.523 | witness: yahoo (without the witness: kept) |
| 2008-09-10 | close | no | 0.130 | witness: yahoo (without the witness: kept) |
| 2008-09-11 | close | no | 0.611 | witness: yahoo (without the witness: kept) |
| 2008-09-12 | close | no | 0.700 | witness: yahoo (without the witness: kept) |
| 2008-09-15 | close | no | 0.322 | witness: yahoo (without the witness: kept) |
| 2008-09-16 | close | no | 0.521 | witness: yahoo (without the witness: kept) |
| 2008-09-17 | close | no | 0.276 | witness: yahoo (without the witness: kept) |
| 2008-09-18 | close | no | 0.143 | witness: yahoo (without the witness: kept) |
| 2014-06-23 | close | no | 0.856 | witness: yahoo (without the witness: kept) |
| 2014-07-17 | close | no | 0.980 | witness: yahoo (without the witness: kept) |
| 2014-08-01 | close | no | 0.691 | witness: yahoo (without the witness: kept) |
| 2014-08-18 | close | no | 0.207 | witness: yahoo (without the witness: kept) |
| 2014-08-26 | close | no | 0.853 | witness: yahoo (without the witness: kept) |
| 2015-09-01 | open | yes | 0.867 | witness: yahoo (without the witness: kept) |
| 2017-03-20 | close | no | 0.086 | witness: tiingo (without the witness: kept) |

## IEF

- Rows: 5009 in Tiingo, 5009 in Yahoo
- Repeated days: none. Rows on closed days: none
- Rows that count as missing: C3 none; C5 none
- Rows of Yahoo that do not count: repeated none; closed days none; C3 none; C5 none
- Days taken from Yahoo: none. Missing in both: none
- Days without witness: 0. Opens of other days that differ (for information): 7
- Days without high, low or volume: 0 in Tiingo, 0 in Yahoo
- Split after the window undone in Yahoo: no
- Payments used: 238. Splits used: 0. Events resolved: none. Years checked with the issuer: 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025
- Adjusted close of Tiingo: 5009 days compared, 8 steps, not explained: none
- Differences between Tiingo and the issuer (N1): none
- Step explained: 2006-10-30 to 2006-10-31: close of 2006-10-31, resolved: witness: yahoo
- Step explained: 2006-10-31 to 2006-11-01: close of 2006-10-31, resolved: witness: yahoo
- Step explained: 2007-01-30 to 2007-01-31: close of 2007-01-31, resolved: witness: yahoo
- Step explained: 2007-01-31 to 2007-02-01: close of 2007-01-31, resolved: witness: yahoo
- Step explained: 2007-05-25 to 2007-05-29: close of 2007-05-29, resolved: witness: yahoo
- Step explained: 2007-05-29 to 2007-05-30: close of 2007-05-29, resolved: witness: yahoo
- Step explained: 2007-06-19 to 2007-06-20: close of 2007-06-20, resolved: witness: yahoo
- Step explained: 2007-06-20 to 2007-06-21: close of 2007-06-20, resolved: witness: yahoo

Third witness (addenda 5 to 7):

- Units: raw. Control closes in agreement: 2820 taken as raw, 2820 taken as adjusted for splits
- Valid for the closes: it has a price on 2831 of 2831 sessions (100.00 %, at least 95%), and agrees on 2820 of the 2822 control closes with a price (99.92 %, at least 99%). Control closes in all: 2822
- Valid for the opens: it has a price on 2831 of 2831 sessions (100.00 %, at least 95%), and agrees on 2823 of the 2823 control opens with a price (100.00 %, at least 95%). Control opens in all: 2823
- File IEF_1.csv: it agrees on 2820 of its 2822 control closes with a price (99.92 %)
- Rows on days that are not sessions: 2. They are not used

| Days in dispute | Tiingo only | equal to the cent | Yahoo only | equal to the cent | Both | equal to Tiingo | equal to Yahoo | Neither | No price |
|---|---|---|---|---|---|---|---|---|---|
| Closes, all | 4 | 4 | 5 | 5 | 0 | 0 | 0 | 0 | 0 |
| First opens, all | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

Key days in dispute:

| Date | Price | The witness agrees with | Result | Without the witness |
|---|---|---|---|---|
| 2006-10-31 | close | yahoo | witness: yahoo | kept |
| 2007-01-31 | close | yahoo | witness: yahoo | kept |
| 2008-04-01 | open | yahoo | witness: yahoo | kept |

Disagreements between sources:

| Date | Price | Key day | Difference (%) | Resolution |
|---|---|---|---|---|
| 2006-08-23 | close | no | 0.061 | witness: tiingo (without the witness: kept) |
| 2006-09-26 | close | no | 0.120 | witness: tiingo (without the witness: kept) |
| 2006-10-09 | close | no | 0.133 | witness: tiingo (without the witness: kept) |
| 2006-10-31 | close | yes | 0.374 | witness: yahoo (without the witness: kept) |
| 2007-01-31 | close | yes | 0.391 | witness: yahoo (without the witness: kept) |
| 2007-05-29 | close | no | 0.183 | witness: yahoo (without the witness: kept) |
| 2007-06-20 | close | no | 0.137 | witness: yahoo (without the witness: kept) |
| 2007-07-11 | close | no | 0.075 | witness: yahoo (without the witness: kept) |
| 2007-11-13 | close | no | 0.129 | witness: tiingo (without the witness: kept) |
| 2008-04-01 | open | yes | 0.715 | witness: yahoo (without the witness: kept) |

## GLD

- Rows: 5009 in Tiingo, 5009 in Yahoo
- Repeated days: none. Rows on closed days: none
- Rows that count as missing: C3 none; C5 none
- Rows of Yahoo that do not count: repeated none; closed days none; C3 none; C5 none
- Days taken from Yahoo: none. Missing in both: none
- Days without witness: 0. Opens of other days that differ (for information): 74
- Days without high, low or volume: 0 in Tiingo, 0 in Yahoo
- Split after the window undone in Yahoo: no
- Payments used: 0. Splits used: 0. Events resolved: none. Years checked with the issuer: 2008, 2020
- Adjusted close of Tiingo: 5009 days compared, 8 steps, not explained: none
- Differences between Tiingo and the issuer (N1): none
- Step explained: 2006-01-17 to 2006-01-18: close of 2006-01-18, resolved: witness: yahoo
- Step explained: 2006-01-18 to 2006-01-19: close of 2006-01-18, resolved: witness: yahoo
- Step explained: 2006-06-08 to 2006-06-09: close of 2006-06-09, resolved: witness: yahoo
- Step explained: 2006-06-09 to 2006-06-12: close of 2006-06-09, resolved: witness: yahoo
- Step explained: 2007-06-19 to 2007-06-20: close of 2007-06-20, resolved: witness: yahoo
- Step explained: 2007-06-20 to 2007-06-21: close of 2007-06-20, resolved: witness: yahoo
- Step explained: 2007-08-16 to 2007-08-17: close of 2007-08-17, resolved: witness: yahoo
- Step explained: 2007-08-17 to 2007-08-20: close of 2007-08-17, resolved: witness: yahoo

Third witness (addenda 5 to 7):

- Units: raw. Control closes in agreement: 2823 taken as raw, 2823 taken as adjusted for splits
- Valid for the closes: it has a price on 2831 of 2831 sessions (100.00 %, at least 95%), and agrees on 2823 of the 2823 control closes with a price (100.00 %, at least 99%). Control closes in all: 2823
- Valid for the opens: it has a price on 2831 of 2831 sessions (100.00 %, at least 95%), and agrees on 2753 of the 2753 control opens with a price (100.00 %, at least 95%). Control opens in all: 2753
- File GLD_1.csv: it agrees on 2823 of its 2823 control closes with a price (100.00 %)
- Rows on days that are not sessions: 0. They are not used

| Days in dispute | Tiingo only | equal to the cent | Yahoo only | equal to the cent | Both | equal to Tiingo | equal to Yahoo | Neither | No price |
|---|---|---|---|---|---|---|---|---|---|
| Closes, all | 3 | 3 | 5 | 5 | 0 | 0 | 0 | 0 | 0 |
| First opens, all | 1 | 1 | 5 | 5 | 0 | 0 | 0 | 0 | 0 |

Key days in dispute:

| Date | Price | The witness agrees with | Result | Without the witness |
|---|---|---|---|---|
| 2006-06-01 | open | yahoo | for information | for information |
| 2007-04-02 | open | yahoo | witness: yahoo | kept |
| 2007-05-01 | open | yahoo | witness: yahoo | kept |
| 2007-06-01 | open | yahoo | witness: yahoo | kept |
| 2008-05-01 | open | yahoo | witness: yahoo | kept |
| 2008-11-03 | open | yahoo | witness: yahoo | kept |
| 2010-10-01 | open | tiingo | witness: tiingo | kept |

Disagreements between sources:

| Date | Price | Key day | Difference (%) | Resolution |
|---|---|---|---|---|
| 2006-01-18 | close | no | 0.807 | witness: yahoo (without the witness: kept) |
| 2006-06-01 | open | yes | 0.433 | for information (without the witness: for information) |
| 2006-06-09 | close | no | 1.155 | witness: yahoo (without the witness: doubtful) |
| 2007-01-26 | close | no | 0.109 | witness: tiingo (without the witness: kept) |
| 2007-02-21 | close | no | 0.104 | witness: tiingo (without the witness: kept) |
| 2007-04-02 | open | yes | 0.612 | witness: yahoo (without the witness: kept) |
| 2007-05-01 | open | yes | 0.311 | witness: yahoo (without the witness: kept) |
| 2007-06-01 | open | yes | 0.740 | witness: yahoo (without the witness: kept) |
| 2007-06-20 | close | no | 0.507 | witness: yahoo (without the witness: kept) |
| 2007-08-17 | close | no | 0.154 | witness: yahoo (without the witness: kept) |
| 2008-05-01 | open | yes | 0.321 | witness: yahoo (without the witness: kept) |
| 2008-11-03 | open | yes | 0.294 | witness: yahoo (without the witness: kept) |
| 2009-03-24 | close | no | 0.055 | witness: yahoo (without the witness: kept) |
| 2010-10-01 | open | yes | 0.629 | witness: tiingo (without the witness: kept) |
| 2011-10-27 | close | no | 0.229 | witness: tiingo (without the witness: kept) |

## DBC

- Rows: 4987 in Tiingo, 4986 in Yahoo
- Repeated days: none. Rows on closed days: none
- Rows that count as missing: C3 none; C5 none
- Rows of Yahoo that do not count: repeated none; closed days none; C3 none; C5 none
- Days taken from Yahoo: none. Missing in both: none
- Days without witness: 1. Opens of other days that differ (for information): 51
- Days without high, low or volume: 0 in Tiingo, 0 in Yahoo
- Split after the window undone in Yahoo: no
- Payments used: 8. Splits used: 0. Events resolved: none. Years checked with the issuer: 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022
- Adjusted close of Tiingo: 4987 days compared, 72 steps, not explained: none
- Differences between Tiingo and the issuer (N1): none
- Rounded amounts of the issuer (P2): 2006-12-18, 2007-12-17, 2008-12-15. The issuer gives these amounts with fewer than four decimals. They agree if the payment of Tiingo, rounded to the same decimals, is equal. This is less strict than A8: with two decimals, up to half a cent. It is only for DBC.
- Step explained: 2006-06-08 to 2006-06-09: close of 2006-06-09, resolved: witness: yahoo
- Step explained: 2006-06-09 to 2006-06-12: close of 2006-06-09, resolved: witness: yahoo
- Step explained: 2008-05-07 to 2008-05-08: close of 2008-05-08, resolved: witness: yahoo
- Step explained: 2008-08-08 to 2008-08-11: close of 2008-08-11, resolved: witness: yahoo
- Step explained: 2008-08-11 to 2008-08-12: close of 2008-08-11, resolved: witness: yahoo
- Step explained: 2008-08-12 to 2008-08-13: close of 2008-08-13, resolved: witness: yahoo; close of 2008-08-14, resolved: witness: yahoo; close of 2008-08-15, resolved: witness: yahoo
- Step explained: 2008-08-13 to 2008-08-14: close of 2008-08-13, resolved: witness: yahoo; close of 2008-08-14, resolved: witness: yahoo; close of 2008-08-15, resolved: witness: yahoo
- Step explained: 2008-08-15 to 2008-08-18: close of 2008-08-13, resolved: witness: yahoo; close of 2008-08-14, resolved: witness: yahoo; close of 2008-08-15, resolved: witness: yahoo
- Step explained: 2008-08-18 to 2008-08-19: close of 2008-08-19, resolved: witness: yahoo; close of 2008-08-20, resolved: witness: yahoo; close of 2008-08-21, resolved: witness: yahoo; close of 2008-08-22, resolved: witness: yahoo; close of 2008-08-25, resolved: witness: yahoo; close of 2008-08-26, resolved: witness: yahoo; close of 2008-08-27, resolved: witness: yahoo; close of 2008-08-28, resolved: witness: yahoo; close of 2008-08-29, resolved: witness: yahoo
- Step explained: 2008-08-21 to 2008-08-22: close of 2008-08-19, resolved: witness: yahoo; close of 2008-08-20, resolved: witness: yahoo; close of 2008-08-21, resolved: witness: yahoo; close of 2008-08-22, resolved: witness: yahoo; close of 2008-08-25, resolved: witness: yahoo; close of 2008-08-26, resolved: witness: yahoo; close of 2008-08-27, resolved: witness: yahoo; close of 2008-08-28, resolved: witness: yahoo; close of 2008-08-29, resolved: witness: yahoo
- Step explained: 2008-08-22 to 2008-08-25: close of 2008-08-19, resolved: witness: yahoo; close of 2008-08-20, resolved: witness: yahoo; close of 2008-08-21, resolved: witness: yahoo; close of 2008-08-22, resolved: witness: yahoo; close of 2008-08-25, resolved: witness: yahoo; close of 2008-08-26, resolved: witness: yahoo; close of 2008-08-27, resolved: witness: yahoo; close of 2008-08-28, resolved: witness: yahoo; close of 2008-08-29, resolved: witness: yahoo
- Step explained: 2008-08-26 to 2008-08-27: close of 2008-08-19, resolved: witness: yahoo; close of 2008-08-20, resolved: witness: yahoo; close of 2008-08-21, resolved: witness: yahoo; close of 2008-08-22, resolved: witness: yahoo; close of 2008-08-25, resolved: witness: yahoo; close of 2008-08-26, resolved: witness: yahoo; close of 2008-08-27, resolved: witness: yahoo; close of 2008-08-28, resolved: witness: yahoo; close of 2008-08-29, resolved: witness: yahoo
- Step explained: 2008-08-27 to 2008-08-28: close of 2008-08-19, resolved: witness: yahoo; close of 2008-08-20, resolved: witness: yahoo; close of 2008-08-21, resolved: witness: yahoo; close of 2008-08-22, resolved: witness: yahoo; close of 2008-08-25, resolved: witness: yahoo; close of 2008-08-26, resolved: witness: yahoo; close of 2008-08-27, resolved: witness: yahoo; close of 2008-08-28, resolved: witness: yahoo; close of 2008-08-29, resolved: witness: yahoo
- Step explained: 2008-08-28 to 2008-08-29: close of 2008-08-19, resolved: witness: yahoo; close of 2008-08-20, resolved: witness: yahoo; close of 2008-08-21, resolved: witness: yahoo; close of 2008-08-22, resolved: witness: yahoo; close of 2008-08-25, resolved: witness: yahoo; close of 2008-08-26, resolved: witness: yahoo; close of 2008-08-27, resolved: witness: yahoo; close of 2008-08-28, resolved: witness: yahoo; close of 2008-08-29, resolved: witness: yahoo
- Step explained: 2008-08-29 to 2008-09-02: close of 2008-08-19, resolved: witness: yahoo; close of 2008-08-20, resolved: witness: yahoo; close of 2008-08-21, resolved: witness: yahoo; close of 2008-08-22, resolved: witness: yahoo; close of 2008-08-25, resolved: witness: yahoo; close of 2008-08-26, resolved: witness: yahoo; close of 2008-08-27, resolved: witness: yahoo; close of 2008-08-28, resolved: witness: yahoo; close of 2008-08-29, resolved: witness: yahoo
- Step explained: 2008-09-04 to 2008-09-05: close of 2008-09-05, resolved: witness: yahoo
- Step explained: 2008-09-05 to 2008-09-08: close of 2008-09-05, resolved: witness: yahoo
- Step explained: 2008-09-12 to 2008-09-15: close of 2008-09-15, resolved: witness: yahoo; close of 2008-09-16, resolved: witness: yahoo; close of 2008-09-17, resolved: witness: yahoo; close of 2008-09-18, resolved: witness: yahoo; close of 2008-09-19, resolved: witness: yahoo; close of 2008-09-22, resolved: witness: yahoo; close of 2008-09-23, resolved: witness: yahoo; close of 2008-09-24, resolved: witness: yahoo
- Step explained: 2008-09-16 to 2008-09-17: close of 2008-09-15, resolved: witness: yahoo; close of 2008-09-16, resolved: witness: yahoo; close of 2008-09-17, resolved: witness: yahoo; close of 2008-09-18, resolved: witness: yahoo; close of 2008-09-19, resolved: witness: yahoo; close of 2008-09-22, resolved: witness: yahoo; close of 2008-09-23, resolved: witness: yahoo; close of 2008-09-24, resolved: witness: yahoo
- Step explained: 2008-09-17 to 2008-09-18: close of 2008-09-15, resolved: witness: yahoo; close of 2008-09-16, resolved: witness: yahoo; close of 2008-09-17, resolved: witness: yahoo; close of 2008-09-18, resolved: witness: yahoo; close of 2008-09-19, resolved: witness: yahoo; close of 2008-09-22, resolved: witness: yahoo; close of 2008-09-23, resolved: witness: yahoo; close of 2008-09-24, resolved: witness: yahoo
- Step explained: 2008-09-18 to 2008-09-19: close of 2008-09-15, resolved: witness: yahoo; close of 2008-09-16, resolved: witness: yahoo; close of 2008-09-17, resolved: witness: yahoo; close of 2008-09-18, resolved: witness: yahoo; close of 2008-09-19, resolved: witness: yahoo; close of 2008-09-22, resolved: witness: yahoo; close of 2008-09-23, resolved: witness: yahoo; close of 2008-09-24, resolved: witness: yahoo
- Step explained: 2008-09-19 to 2008-09-22: close of 2008-09-15, resolved: witness: yahoo; close of 2008-09-16, resolved: witness: yahoo; close of 2008-09-17, resolved: witness: yahoo; close of 2008-09-18, resolved: witness: yahoo; close of 2008-09-19, resolved: witness: yahoo; close of 2008-09-22, resolved: witness: yahoo; close of 2008-09-23, resolved: witness: yahoo; close of 2008-09-24, resolved: witness: yahoo
- Step explained: 2008-09-22 to 2008-09-23: close of 2008-09-15, resolved: witness: yahoo; close of 2008-09-16, resolved: witness: yahoo; close of 2008-09-17, resolved: witness: yahoo; close of 2008-09-18, resolved: witness: yahoo; close of 2008-09-19, resolved: witness: yahoo; close of 2008-09-22, resolved: witness: yahoo; close of 2008-09-23, resolved: witness: yahoo; close of 2008-09-24, resolved: witness: yahoo
- Step explained: 2008-09-23 to 2008-09-24: close of 2008-09-15, resolved: witness: yahoo; close of 2008-09-16, resolved: witness: yahoo; close of 2008-09-17, resolved: witness: yahoo; close of 2008-09-18, resolved: witness: yahoo; close of 2008-09-19, resolved: witness: yahoo; close of 2008-09-22, resolved: witness: yahoo; close of 2008-09-23, resolved: witness: yahoo; close of 2008-09-24, resolved: witness: yahoo
- Step explained: 2008-09-24 to 2008-09-25: close of 2008-09-15, resolved: witness: yahoo; close of 2008-09-16, resolved: witness: yahoo; close of 2008-09-17, resolved: witness: yahoo; close of 2008-09-18, resolved: witness: yahoo; close of 2008-09-19, resolved: witness: yahoo; close of 2008-09-22, resolved: witness: yahoo; close of 2008-09-23, resolved: witness: yahoo; close of 2008-09-24, resolved: witness: yahoo
- Step explained: 2008-09-25 to 2008-09-26: close of 2008-09-26, resolved: witness: yahoo
- Step explained: 2008-09-26 to 2008-09-29: close of 2008-09-26, resolved: witness: yahoo
- Step explained: 2008-09-29 to 2008-09-30: close of 2008-09-30, resolved: witness: yahoo
- Step explained: 2008-09-30 to 2008-10-01: close of 2008-09-30, resolved: witness: yahoo
- Step explained: 2008-10-01 to 2008-10-02: close of 2008-10-02, resolved: witness: yahoo
- Step explained: 2008-10-02 to 2008-10-03: close of 2008-10-02, resolved: witness: yahoo
- Step explained: 2008-10-03 to 2008-10-06: close of 2008-10-06, resolved: witness: yahoo; close of 2008-10-07, resolved: witness: yahoo; close of 2008-10-08, resolved: witness: yahoo; close of 2008-10-09, resolved: witness: yahoo; close of 2008-10-10, resolved: witness: yahoo; close of 2008-10-13, resolved: witness: yahoo; close of 2008-10-14, resolved: witness: yahoo; close of 2008-10-15, resolved: witness: yahoo; close of 2008-10-16, resolved: witness: yahoo; close of 2008-10-17, resolved: witness: yahoo
- Step explained: 2008-10-06 to 2008-10-07: close of 2008-10-06, resolved: witness: yahoo; close of 2008-10-07, resolved: witness: yahoo; close of 2008-10-08, resolved: witness: yahoo; close of 2008-10-09, resolved: witness: yahoo; close of 2008-10-10, resolved: witness: yahoo; close of 2008-10-13, resolved: witness: yahoo; close of 2008-10-14, resolved: witness: yahoo; close of 2008-10-15, resolved: witness: yahoo; close of 2008-10-16, resolved: witness: yahoo; close of 2008-10-17, resolved: witness: yahoo
- Step explained: 2008-10-07 to 2008-10-08: close of 2008-10-06, resolved: witness: yahoo; close of 2008-10-07, resolved: witness: yahoo; close of 2008-10-08, resolved: witness: yahoo; close of 2008-10-09, resolved: witness: yahoo; close of 2008-10-10, resolved: witness: yahoo; close of 2008-10-13, resolved: witness: yahoo; close of 2008-10-14, resolved: witness: yahoo; close of 2008-10-15, resolved: witness: yahoo; close of 2008-10-16, resolved: witness: yahoo; close of 2008-10-17, resolved: witness: yahoo
- Step explained: 2008-10-08 to 2008-10-09: close of 2008-10-06, resolved: witness: yahoo; close of 2008-10-07, resolved: witness: yahoo; close of 2008-10-08, resolved: witness: yahoo; close of 2008-10-09, resolved: witness: yahoo; close of 2008-10-10, resolved: witness: yahoo; close of 2008-10-13, resolved: witness: yahoo; close of 2008-10-14, resolved: witness: yahoo; close of 2008-10-15, resolved: witness: yahoo; close of 2008-10-16, resolved: witness: yahoo; close of 2008-10-17, resolved: witness: yahoo
- Step explained: 2008-10-09 to 2008-10-10: close of 2008-10-06, resolved: witness: yahoo; close of 2008-10-07, resolved: witness: yahoo; close of 2008-10-08, resolved: witness: yahoo; close of 2008-10-09, resolved: witness: yahoo; close of 2008-10-10, resolved: witness: yahoo; close of 2008-10-13, resolved: witness: yahoo; close of 2008-10-14, resolved: witness: yahoo; close of 2008-10-15, resolved: witness: yahoo; close of 2008-10-16, resolved: witness: yahoo; close of 2008-10-17, resolved: witness: yahoo
- Step explained: 2008-10-10 to 2008-10-13: close of 2008-10-06, resolved: witness: yahoo; close of 2008-10-07, resolved: witness: yahoo; close of 2008-10-08, resolved: witness: yahoo; close of 2008-10-09, resolved: witness: yahoo; close of 2008-10-10, resolved: witness: yahoo; close of 2008-10-13, resolved: witness: yahoo; close of 2008-10-14, resolved: witness: yahoo; close of 2008-10-15, resolved: witness: yahoo; close of 2008-10-16, resolved: witness: yahoo; close of 2008-10-17, resolved: witness: yahoo
- Step explained: 2008-10-13 to 2008-10-14: close of 2008-10-06, resolved: witness: yahoo; close of 2008-10-07, resolved: witness: yahoo; close of 2008-10-08, resolved: witness: yahoo; close of 2008-10-09, resolved: witness: yahoo; close of 2008-10-10, resolved: witness: yahoo; close of 2008-10-13, resolved: witness: yahoo; close of 2008-10-14, resolved: witness: yahoo; close of 2008-10-15, resolved: witness: yahoo; close of 2008-10-16, resolved: witness: yahoo; close of 2008-10-17, resolved: witness: yahoo
- Step explained: 2008-10-14 to 2008-10-15: close of 2008-10-06, resolved: witness: yahoo; close of 2008-10-07, resolved: witness: yahoo; close of 2008-10-08, resolved: witness: yahoo; close of 2008-10-09, resolved: witness: yahoo; close of 2008-10-10, resolved: witness: yahoo; close of 2008-10-13, resolved: witness: yahoo; close of 2008-10-14, resolved: witness: yahoo; close of 2008-10-15, resolved: witness: yahoo; close of 2008-10-16, resolved: witness: yahoo; close of 2008-10-17, resolved: witness: yahoo
- Step explained: 2008-10-15 to 2008-10-16: close of 2008-10-06, resolved: witness: yahoo; close of 2008-10-07, resolved: witness: yahoo; close of 2008-10-08, resolved: witness: yahoo; close of 2008-10-09, resolved: witness: yahoo; close of 2008-10-10, resolved: witness: yahoo; close of 2008-10-13, resolved: witness: yahoo; close of 2008-10-14, resolved: witness: yahoo; close of 2008-10-15, resolved: witness: yahoo; close of 2008-10-16, resolved: witness: yahoo; close of 2008-10-17, resolved: witness: yahoo
- Step explained: 2008-10-16 to 2008-10-17: close of 2008-10-06, resolved: witness: yahoo; close of 2008-10-07, resolved: witness: yahoo; close of 2008-10-08, resolved: witness: yahoo; close of 2008-10-09, resolved: witness: yahoo; close of 2008-10-10, resolved: witness: yahoo; close of 2008-10-13, resolved: witness: yahoo; close of 2008-10-14, resolved: witness: yahoo; close of 2008-10-15, resolved: witness: yahoo; close of 2008-10-16, resolved: witness: yahoo; close of 2008-10-17, resolved: witness: yahoo
- Step explained: 2008-10-17 to 2008-10-20: close of 2008-10-06, resolved: witness: yahoo; close of 2008-10-07, resolved: witness: yahoo; close of 2008-10-08, resolved: witness: yahoo; close of 2008-10-09, resolved: witness: yahoo; close of 2008-10-10, resolved: witness: yahoo; close of 2008-10-13, resolved: witness: yahoo; close of 2008-10-14, resolved: witness: yahoo; close of 2008-10-15, resolved: witness: yahoo; close of 2008-10-16, resolved: witness: yahoo; close of 2008-10-17, resolved: witness: yahoo
- Step explained: 2008-10-20 to 2008-10-21: close of 2008-10-21, resolved: witness: yahoo; close of 2008-10-22, resolved: witness: yahoo
- Step explained: 2008-10-21 to 2008-10-22: close of 2008-10-21, resolved: witness: yahoo; close of 2008-10-22, resolved: witness: yahoo
- Step explained: 2008-10-22 to 2008-10-23: close of 2008-10-21, resolved: witness: yahoo; close of 2008-10-22, resolved: witness: yahoo
- Step explained: 2008-10-23 to 2008-10-24: close of 2008-10-24, resolved: witness: yahoo; close of 2008-10-27, resolved: witness: yahoo; close of 2008-10-28, resolved: witness: yahoo; close of 2008-10-29, resolved: witness: yahoo; close of 2008-10-30, resolved: witness: yahoo; close of 2008-10-31, resolved: witness: yahoo; close of 2008-11-03, resolved: witness: yahoo; close of 2008-11-04, resolved: witness: yahoo; close of 2008-11-05, resolved: witness: yahoo; close of 2008-11-06, resolved: witness: yahoo; close of 2008-11-07, resolved: witness: yahoo; close of 2008-11-10, resolved: witness: yahoo; close of 2008-11-11, resolved: witness: yahoo; close of 2008-11-12, resolved: witness: yahoo
- Step explained: 2008-10-24 to 2008-10-27: close of 2008-10-24, resolved: witness: yahoo; close of 2008-10-27, resolved: witness: yahoo; close of 2008-10-28, resolved: witness: yahoo; close of 2008-10-29, resolved: witness: yahoo; close of 2008-10-30, resolved: witness: yahoo; close of 2008-10-31, resolved: witness: yahoo; close of 2008-11-03, resolved: witness: yahoo; close of 2008-11-04, resolved: witness: yahoo; close of 2008-11-05, resolved: witness: yahoo; close of 2008-11-06, resolved: witness: yahoo; close of 2008-11-07, resolved: witness: yahoo; close of 2008-11-10, resolved: witness: yahoo; close of 2008-11-11, resolved: witness: yahoo; close of 2008-11-12, resolved: witness: yahoo
- Step explained: 2008-10-28 to 2008-10-29: close of 2008-10-24, resolved: witness: yahoo; close of 2008-10-27, resolved: witness: yahoo; close of 2008-10-28, resolved: witness: yahoo; close of 2008-10-29, resolved: witness: yahoo; close of 2008-10-30, resolved: witness: yahoo; close of 2008-10-31, resolved: witness: yahoo; close of 2008-11-03, resolved: witness: yahoo; close of 2008-11-04, resolved: witness: yahoo; close of 2008-11-05, resolved: witness: yahoo; close of 2008-11-06, resolved: witness: yahoo; close of 2008-11-07, resolved: witness: yahoo; close of 2008-11-10, resolved: witness: yahoo; close of 2008-11-11, resolved: witness: yahoo; close of 2008-11-12, resolved: witness: yahoo
- Step explained: 2008-10-29 to 2008-10-30: close of 2008-10-24, resolved: witness: yahoo; close of 2008-10-27, resolved: witness: yahoo; close of 2008-10-28, resolved: witness: yahoo; close of 2008-10-29, resolved: witness: yahoo; close of 2008-10-30, resolved: witness: yahoo; close of 2008-10-31, resolved: witness: yahoo; close of 2008-11-03, resolved: witness: yahoo; close of 2008-11-04, resolved: witness: yahoo; close of 2008-11-05, resolved: witness: yahoo; close of 2008-11-06, resolved: witness: yahoo; close of 2008-11-07, resolved: witness: yahoo; close of 2008-11-10, resolved: witness: yahoo; close of 2008-11-11, resolved: witness: yahoo; close of 2008-11-12, resolved: witness: yahoo
- Step explained: 2008-10-30 to 2008-10-31: close of 2008-10-24, resolved: witness: yahoo; close of 2008-10-27, resolved: witness: yahoo; close of 2008-10-28, resolved: witness: yahoo; close of 2008-10-29, resolved: witness: yahoo; close of 2008-10-30, resolved: witness: yahoo; close of 2008-10-31, resolved: witness: yahoo; close of 2008-11-03, resolved: witness: yahoo; close of 2008-11-04, resolved: witness: yahoo; close of 2008-11-05, resolved: witness: yahoo; close of 2008-11-06, resolved: witness: yahoo; close of 2008-11-07, resolved: witness: yahoo; close of 2008-11-10, resolved: witness: yahoo; close of 2008-11-11, resolved: witness: yahoo; close of 2008-11-12, resolved: witness: yahoo
- Step explained: 2008-10-31 to 2008-11-03: close of 2008-10-24, resolved: witness: yahoo; close of 2008-10-27, resolved: witness: yahoo; close of 2008-10-28, resolved: witness: yahoo; close of 2008-10-29, resolved: witness: yahoo; close of 2008-10-30, resolved: witness: yahoo; close of 2008-10-31, resolved: witness: yahoo; close of 2008-11-03, resolved: witness: yahoo; close of 2008-11-04, resolved: witness: yahoo; close of 2008-11-05, resolved: witness: yahoo; close of 2008-11-06, resolved: witness: yahoo; close of 2008-11-07, resolved: witness: yahoo; close of 2008-11-10, resolved: witness: yahoo; close of 2008-11-11, resolved: witness: yahoo; close of 2008-11-12, resolved: witness: yahoo
- Step explained: 2008-11-03 to 2008-11-04: close of 2008-10-24, resolved: witness: yahoo; close of 2008-10-27, resolved: witness: yahoo; close of 2008-10-28, resolved: witness: yahoo; close of 2008-10-29, resolved: witness: yahoo; close of 2008-10-30, resolved: witness: yahoo; close of 2008-10-31, resolved: witness: yahoo; close of 2008-11-03, resolved: witness: yahoo; close of 2008-11-04, resolved: witness: yahoo; close of 2008-11-05, resolved: witness: yahoo; close of 2008-11-06, resolved: witness: yahoo; close of 2008-11-07, resolved: witness: yahoo; close of 2008-11-10, resolved: witness: yahoo; close of 2008-11-11, resolved: witness: yahoo; close of 2008-11-12, resolved: witness: yahoo
- Step explained: 2008-11-04 to 2008-11-05: close of 2008-10-24, resolved: witness: yahoo; close of 2008-10-27, resolved: witness: yahoo; close of 2008-10-28, resolved: witness: yahoo; close of 2008-10-29, resolved: witness: yahoo; close of 2008-10-30, resolved: witness: yahoo; close of 2008-10-31, resolved: witness: yahoo; close of 2008-11-03, resolved: witness: yahoo; close of 2008-11-04, resolved: witness: yahoo; close of 2008-11-05, resolved: witness: yahoo; close of 2008-11-06, resolved: witness: yahoo; close of 2008-11-07, resolved: witness: yahoo; close of 2008-11-10, resolved: witness: yahoo; close of 2008-11-11, resolved: witness: yahoo; close of 2008-11-12, resolved: witness: yahoo
- Step explained: 2008-11-05 to 2008-11-06: close of 2008-10-24, resolved: witness: yahoo; close of 2008-10-27, resolved: witness: yahoo; close of 2008-10-28, resolved: witness: yahoo; close of 2008-10-29, resolved: witness: yahoo; close of 2008-10-30, resolved: witness: yahoo; close of 2008-10-31, resolved: witness: yahoo; close of 2008-11-03, resolved: witness: yahoo; close of 2008-11-04, resolved: witness: yahoo; close of 2008-11-05, resolved: witness: yahoo; close of 2008-11-06, resolved: witness: yahoo; close of 2008-11-07, resolved: witness: yahoo; close of 2008-11-10, resolved: witness: yahoo; close of 2008-11-11, resolved: witness: yahoo; close of 2008-11-12, resolved: witness: yahoo
- Step explained: 2008-11-06 to 2008-11-07: close of 2008-10-24, resolved: witness: yahoo; close of 2008-10-27, resolved: witness: yahoo; close of 2008-10-28, resolved: witness: yahoo; close of 2008-10-29, resolved: witness: yahoo; close of 2008-10-30, resolved: witness: yahoo; close of 2008-10-31, resolved: witness: yahoo; close of 2008-11-03, resolved: witness: yahoo; close of 2008-11-04, resolved: witness: yahoo; close of 2008-11-05, resolved: witness: yahoo; close of 2008-11-06, resolved: witness: yahoo; close of 2008-11-07, resolved: witness: yahoo; close of 2008-11-10, resolved: witness: yahoo; close of 2008-11-11, resolved: witness: yahoo; close of 2008-11-12, resolved: witness: yahoo
- Step explained: 2008-11-07 to 2008-11-10: close of 2008-10-24, resolved: witness: yahoo; close of 2008-10-27, resolved: witness: yahoo; close of 2008-10-28, resolved: witness: yahoo; close of 2008-10-29, resolved: witness: yahoo; close of 2008-10-30, resolved: witness: yahoo; close of 2008-10-31, resolved: witness: yahoo; close of 2008-11-03, resolved: witness: yahoo; close of 2008-11-04, resolved: witness: yahoo; close of 2008-11-05, resolved: witness: yahoo; close of 2008-11-06, resolved: witness: yahoo; close of 2008-11-07, resolved: witness: yahoo; close of 2008-11-10, resolved: witness: yahoo; close of 2008-11-11, resolved: witness: yahoo; close of 2008-11-12, resolved: witness: yahoo
- Step explained: 2008-11-10 to 2008-11-11: close of 2008-10-24, resolved: witness: yahoo; close of 2008-10-27, resolved: witness: yahoo; close of 2008-10-28, resolved: witness: yahoo; close of 2008-10-29, resolved: witness: yahoo; close of 2008-10-30, resolved: witness: yahoo; close of 2008-10-31, resolved: witness: yahoo; close of 2008-11-03, resolved: witness: yahoo; close of 2008-11-04, resolved: witness: yahoo; close of 2008-11-05, resolved: witness: yahoo; close of 2008-11-06, resolved: witness: yahoo; close of 2008-11-07, resolved: witness: yahoo; close of 2008-11-10, resolved: witness: yahoo; close of 2008-11-11, resolved: witness: yahoo; close of 2008-11-12, resolved: witness: yahoo
- Step explained: 2008-11-12 to 2008-11-13: close of 2008-10-24, resolved: witness: yahoo; close of 2008-10-27, resolved: witness: yahoo; close of 2008-10-28, resolved: witness: yahoo; close of 2008-10-29, resolved: witness: yahoo; close of 2008-10-30, resolved: witness: yahoo; close of 2008-10-31, resolved: witness: yahoo; close of 2008-11-03, resolved: witness: yahoo; close of 2008-11-04, resolved: witness: yahoo; close of 2008-11-05, resolved: witness: yahoo; close of 2008-11-06, resolved: witness: yahoo; close of 2008-11-07, resolved: witness: yahoo; close of 2008-11-10, resolved: witness: yahoo; close of 2008-11-11, resolved: witness: yahoo; close of 2008-11-12, resolved: witness: yahoo
- Step explained: 2008-11-13 to 2008-11-14: close of 2008-11-14, resolved: witness: yahoo
- Step explained: 2008-11-14 to 2008-11-17: close of 2008-11-14, resolved: witness: yahoo
- Step explained: 2008-11-17 to 2008-11-18: close of 2008-11-18, resolved: witness: yahoo
- Step explained: 2008-11-18 to 2008-11-19: close of 2008-11-18, resolved: witness: yahoo
- Step explained: 2008-11-19 to 2008-11-20: close of 2008-11-20, resolved: witness: yahoo; close of 2008-11-21, resolved: witness: yahoo; close of 2008-11-24, resolved: witness: yahoo
- Step explained: 2008-11-20 to 2008-11-21: close of 2008-11-20, resolved: witness: yahoo; close of 2008-11-21, resolved: witness: yahoo; close of 2008-11-24, resolved: witness: yahoo
- Step explained: 2008-11-21 to 2008-11-24: close of 2008-11-20, resolved: witness: yahoo; close of 2008-11-21, resolved: witness: yahoo; close of 2008-11-24, resolved: witness: yahoo
- Step explained: 2008-11-24 to 2008-11-25: close of 2008-11-20, resolved: witness: yahoo; close of 2008-11-21, resolved: witness: yahoo; close of 2008-11-24, resolved: witness: yahoo
- Step explained: 2011-10-26 to 2011-10-27: close of 2011-10-27, resolved: witness: yahoo
- Step explained: 2011-10-27 to 2011-10-28: close of 2011-10-27, resolved: witness: yahoo
- Step explained: 2014-08-15 to 2014-08-18: close of 2014-08-18, resolved: witness: yahoo
- Step explained: 2014-08-18 to 2014-08-19: close of 2014-08-18, resolved: witness: yahoo
- Step explained: 2014-08-22 to 2014-08-25: close of 2014-08-25, resolved: witness: yahoo
- Step explained: 2014-08-25 to 2014-08-26: close of 2014-08-25, resolved: witness: yahoo

Third witness (addenda 5 to 7):

- Units: raw. Control closes in agreement: 2740 taken as raw, 2740 taken as adjusted for splits
- Valid for the closes: it has a price on 2809 of 2809 sessions (100.00 %, at least 95%), and agrees on 2740 of the 2741 control closes with a price (99.96 %, at least 99%). Control closes in all: 2741
- Valid for the opens: it has a price on 2809 of 2809 sessions (100.00 %, at least 95%), and agrees on 2757 of the 2757 control opens with a price (100.00 %, at least 95%). Control opens in all: 2757
- File DBC_1.csv: it agrees on 2740 of its 2741 control closes with a price (99.96 %)
- Rows on days that are not sessions: 0. They are not used

| Days in dispute | Tiingo only | equal to the cent | Yahoo only | equal to the cent | Both | equal to Tiingo | equal to Yahoo | Neither | No price |
|---|---|---|---|---|---|---|---|---|---|
| Closes, all | 6 | 6 | 62 | 62 | 0 | 0 | 0 | 0 | 0 |
| First opens, all | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| Closes, 2008-08-11 to 2008-11-24 | 0 | 0 | 57 | 57 | 0 | 0 | 0 | 0 | 0 |
| First opens, 2008-08-11 to 2008-11-24 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

Agreement with Tiingo on the control days in and around 2008-08-11 to 2008-11-24. For information: it is not in addendum 5, the owner asked for it before the files of the witness were downloaded, and it decides nothing.

| Sessions | Control closes | with a price | it agrees | Control opens | with a price | it agrees |
|---|---|---|---|---|---|---|
| 20 sessions before | 20 | 20 | 20 | 20 | 20 | 20 |
| Inside | 18 | 18 | 18 | 75 | 75 | 75 |
| 20 sessions after | 20 | 20 | 20 | 18 | 18 | 18 |

Key days in dispute:

| Date | Price | The witness agrees with | Result | Without the witness |
|---|---|---|---|---|
| 2006-02-03 | open | tiingo | for information | for information |
| 2007-02-28 | close | tiingo | witness: tiingo | kept |
| 2008-05-01 | open | yahoo | witness: yahoo | kept |
| 2008-08-29 | close | yahoo | witness: yahoo | kept |
| 2008-09-30 | close | yahoo | witness: yahoo | kept |
| 2008-10-31 | close | yahoo | witness: yahoo | doubtful |

Disagreements between sources:

| Date | Price | Key day | Difference (%) | Resolution |
|---|---|---|---|---|
| 2006-02-03 | close | no | no witness | witness: tiingo (without the witness: no witness) |
| 2006-02-03 | open | yes | no witness | for information (without the witness: for information) |
| 2006-06-09 | close | no | 0.398 | witness: yahoo (without the witness: kept) |
| 2006-10-09 | close | no | 0.572 | witness: tiingo (without the witness: kept) |
| 2006-10-16 | close | no | 0.164 | witness: tiingo (without the witness: kept) |
| 2006-11-03 | close | no | 0.364 | witness: tiingo (without the witness: kept) |
| 2007-01-05 | close | no | 0.431 | witness: tiingo (without the witness: kept) |
| 2007-02-28 | close | yes | 0.316 | witness: tiingo (without the witness: kept) |
| 2008-05-01 | open | yes | 0.296 | witness: yahoo (without the witness: kept) |
| 2008-05-08 | close | no | 0.100 | witness: yahoo (without the witness: kept) |
| 2008-08-11 | close | no | 0.269 | witness: yahoo (without the witness: kept) |
| 2008-08-13 | close | no | 0.145 | witness: yahoo (without the witness: kept) |
| 2008-08-14 | close | no | 0.529 | witness: yahoo (without the witness: kept) |
| 2008-08-15 | close | no | 0.536 | witness: yahoo (without the witness: kept) |
| 2008-08-19 | close | no | 0.316 | witness: yahoo (without the witness: kept) |
| 2008-08-20 | close | no | 0.365 | witness: yahoo (without the witness: kept) |
| 2008-08-21 | close | no | 0.350 | witness: yahoo (without the witness: kept) |
| 2008-08-22 | close | no | 0.182 | witness: yahoo (without the witness: kept) |
| 2008-08-25 | close | no | 0.104 | witness: yahoo (without the witness: kept) |
| 2008-08-26 | close | no | 0.078 | witness: yahoo (without the witness: kept) |
| 2008-08-27 | close | no | 0.171 | witness: yahoo (without the witness: kept) |
| 2008-08-28 | close | no | 0.211 | witness: yahoo (without the witness: kept) |
| 2008-08-29 | close | yes | 0.553 | witness: yahoo (without the witness: kept) |
| 2008-09-05 | close | no | 0.309 | witness: yahoo (without the witness: kept) |
| 2008-09-11 | close | no | 0.088 | witness: yahoo (without the witness: kept) |
| 2008-09-15 | close | no | 0.152 | witness: yahoo (without the witness: kept) |
| 2008-09-16 | close | no | 0.186 | witness: yahoo (without the witness: kept) |
| 2008-09-17 | close | no | 1.365 | witness: yahoo (without the witness: doubtful) |
| 2008-09-18 | close | no | 0.180 | witness: yahoo (without the witness: kept) |
| 2008-09-19 | close | no | 0.607 | witness: yahoo (without the witness: kept) |
| 2008-09-22 | close | no | 1.385 | witness: yahoo (without the witness: doubtful) |
| 2008-09-23 | close | no | 0.564 | witness: yahoo (without the witness: kept) |
| 2008-09-24 | close | no | 0.171 | witness: yahoo (without the witness: kept) |
| 2008-09-26 | close | no | 0.425 | witness: yahoo (without the witness: kept) |
| 2008-09-30 | close | yes | 0.743 | witness: yahoo (without the witness: kept) |
| 2008-10-02 | close | no | 0.319 | witness: yahoo (without the witness: kept) |
| 2008-10-06 | close | no | 2.825 | witness: yahoo (without the witness: doubtful) |
| 2008-10-07 | close | no | 1.202 | witness: yahoo (without the witness: doubtful) |
| 2008-10-08 | close | no | 0.233 | witness: yahoo (without the witness: kept) |
| 2008-10-09 | close | no | 2.220 | witness: yahoo (without the witness: doubtful) |
| 2008-10-10 | close | no | 0.905 | witness: yahoo (without the witness: kept) |
| 2008-10-13 | close | no | 0.311 | witness: yahoo (without the witness: kept) |
| 2008-10-14 | close | no | 1.391 | witness: yahoo (without the witness: doubtful) |
| 2008-10-15 | close | no | 0.624 | witness: yahoo (without the witness: kept) |
| 2008-10-16 | close | no | 0.450 | witness: yahoo (without the witness: kept) |
| 2008-10-17 | close | no | 0.629 | witness: yahoo (without the witness: kept) |
| 2008-10-21 | close | no | 0.151 | witness: yahoo (without the witness: kept) |
| 2008-10-22 | close | no | 0.640 | witness: yahoo (without the witness: kept) |
| 2008-10-24 | close | no | 0.818 | witness: yahoo (without the witness: kept) |
| 2008-10-27 | close | no | 0.166 | witness: yahoo (without the witness: kept) |
| 2008-10-28 | close | no | 0.161 | witness: yahoo (without the witness: kept) |
| 2008-10-29 | close | no | 0.153 | witness: yahoo (without the witness: kept) |
| 2008-10-30 | close | no | 0.594 | witness: yahoo (without the witness: kept) |
| 2008-10-31 | close | yes | 3.971 | witness: yahoo (without the witness: doubtful) |
| 2008-11-03 | close | no | 0.672 | witness: yahoo (without the witness: kept) |
| 2008-11-04 | close | no | 2.052 | witness: yahoo (without the witness: doubtful) |
| 2008-11-05 | close | no | 0.234 | witness: yahoo (without the witness: kept) |
| 2008-11-06 | close | no | 0.690 | witness: yahoo (without the witness: kept) |
| 2008-11-07 | close | no | 0.810 | witness: yahoo (without the witness: kept) |
| 2008-11-10 | close | no | 0.243 | witness: yahoo (without the witness: kept) |
| 2008-11-11 | close | no | 1.384 | witness: yahoo (without the witness: doubtful) |
| 2008-11-12 | close | no | 1.427 | witness: yahoo (without the witness: doubtful) |
| 2008-11-14 | close | no | 0.849 | witness: yahoo (without the witness: kept) |
| 2008-11-18 | close | no | 0.484 | witness: yahoo (without the witness: kept) |
| 2008-11-20 | close | no | 1.606 | witness: yahoo (without the witness: doubtful) |
| 2008-11-21 | close | no | 0.908 | witness: yahoo (without the witness: kept) |
| 2008-11-24 | close | no | 0.734 | witness: yahoo (without the witness: kept) |
| 2011-10-27 | close | no | 0.319 | witness: yahoo (without the witness: kept) |
| 2014-08-18 | close | no | 0.202 | witness: yahoo (without the witness: kept) |
| 2014-08-25 | close | no | 0.565 | witness: yahoo (without the witness: kept) |

## Rate DGS3MO

- Result: passes
- Rows: 5194, from 2006-01-03 to 2025-11-28. Empty days: 213
- Sessions whose last value is more than 5 days old: none
- Values outside the limits: none. Not checked with H.15: none
