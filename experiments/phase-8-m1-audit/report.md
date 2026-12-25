# Phase 8, M1. Data audit

Written by `scripts/run_phase8_m1_audit.py` with the rules of `experiments/phase-8-m1-audit-rules.md` and its addenda 1 to 4. It has counts, dates, pass or fail, and the size without sign of the differences between sources. It has no price and no return.

**Result: M1 STOPS.**

- SPY does not pass
- EFA does not pass
- EEM does not pass
- VNQ does not pass
- IEF does not pass
- GLD does not pass
- DBC does not pass

## To read first

- Close resolved or replaced within one session of an ex-date (F3): VNQ 2006-03-17, kept, ex-date 2006-03-20
- Close resolved or replaced within one session of an ex-date (F3): VNQ 2006-09-22, kept, ex-date 2006-09-25
- Close resolved or replaced within one session of an ex-date (F3): VNQ 2006-12-26, kept, ex-date 2006-12-22
- Close resolved or replaced within one session of an ex-date (F3): VNQ 2014-06-23, kept, ex-date 2014-06-24
- Close resolved or replaced within one session of an ex-date (F3): IEF 2006-10-31, kept, ex-date 2006-11-01
- Close resolved or replaced within one session of an ex-date (F3): IEF 2007-01-31, kept, ex-date 2007-02-01

- Expected sessions: 5009
- First graded month: 2007-03
- Expected sessions missing in every fund and source: none
- Closed days present in every fund and source: none

## The seven funds

| Fund | Result | Name in Tiingo | First row | Last row | Sessions | Replaced days | Close disagreements (limit) | First-open disagreements (limit) | Doubtful |
|---|---|---|---|---|---|---|---|---|---|
| SPY | DOES NOT PASS | SPDR S&P 500 ETF Trust | 2006-01-03 | 2025-11-28 | 5009 | 0 | 6 (25) | 0 (11) | 2 |
| EFA | DOES NOT PASS | ISHARES MSCI EAFE ETF  | 2006-01-03 | 2025-11-28 | 5009 | 0 | 15 (25) | 1 (11) | 4 |
| EEM | DOES NOT PASS | ISHARES MSCI EMERGING MARKETS ETF  | 2006-01-03 | 2025-11-28 | 5009 | 0 | 29 (25) | 3 (11) | 5 |
| VNQ | DOES NOT PASS | VANGUARD REAL ESTATE INDEX FUND ETF SHARES | 2006-01-03 | 2025-11-28 | 5009 | 0 | 39 (25) | 8 (11) | 6 |
| IEF | DOES NOT PASS | ISHARES 7-10 YEAR TREASURY BOND ETF  | 2006-01-03 | 2025-11-28 | 5009 | 0 | 9 (25) | 1 (11) | 8 |
| GLD | DOES NOT PASS | SPDR Gold Shares ETF | 2006-01-03 | 2025-11-28 | 5009 | 0 | 8 (25) | 6 (11) | 3 |
| DBC | DOES NOT PASS | Invesco DB Commodity Index Tracking Fund | 2006-02-03 | 2025-11-28 | 4987 | 0 | 68 (24) | 1 (11) | 15 |

## SPY

- DOUBTFUL: 2008, issuer: payments not checked with the issuer
- DOUBTFUL: 2020, issuer: payments not checked with the issuer
- Rows: 5009 in Tiingo, 5009 in Yahoo
- Repeated days: none. Rows on closed days: none
- Rows that count as missing: C3 none; C5 none
- Rows of Yahoo that do not count: repeated none; closed days none; C3 none; C5 none
- Days taken from Yahoo: none. Missing in both: none
- Days without witness: 0. Opens of other days that differ (for information): 4
- Days without high, low or volume: 0 in Tiingo, 0 in Yahoo
- Split after the window undone in Yahoo: no
- Payments used: 79. Splits used: 0. Events resolved: none. Years checked with the issuer: none
- Adjusted close of Tiingo: 5009 days compared, 0 steps, not explained: none

Disagreements between sources:

| Date | Price | Key day | Difference (%) | Resolution |
|---|---|---|---|---|
| 2015-08-21 | close | no | 0.101 | kept |
| 2015-08-26 | close | no | 0.113 | kept |
| 2015-08-27 | close | no | 0.055 | kept |
| 2015-08-31 | close | yes | 0.066 | kept |
| 2015-09-03 | close | no | 0.051 | kept |
| 2015-09-28 | close | no | 0.053 | kept |

## EFA

- DOUBTFUL: 2006-12-21, event: long gap without payments since 2006-01-03
- DOUBTFUL: 2007-12-24, event: long gap without payments since 2006-12-21
- DOUBTFUL: 2008, issuer: payments not checked with the issuer
- DOUBTFUL: 2020, issuer: payments not checked with the issuer
- Rows: 5009 in Tiingo, 5009 in Yahoo
- Repeated days: none. Rows on closed days: none
- Rows that count as missing: C3 none; C5 none
- Rows of Yahoo that do not count: repeated none; closed days none; C3 none; C5 none
- Days taken from Yahoo: none. Missing in both: none
- Days without witness: 0. Opens of other days that differ (for information): 29
- Days without high, low or volume: 0 in Tiingo, 0 in Yahoo
- Split after the window undone in Yahoo: no
- Payments used: 38. Splits used: 0. Events resolved: none. Years checked with the issuer: none
- Adjusted close of Tiingo: 5009 days compared, 0 steps, not explained: none

Disagreements between sources:

| Date | Price | Key day | Difference (%) | Resolution |
|---|---|---|---|---|
| 2006-01-18 | close | no | 0.296 | kept |
| 2006-04-17 | close | no | 0.107 | kept |
| 2006-06-09 | close | no | 0.338 | kept |
| 2006-09-05 | close | no | 0.146 | kept |
| 2006-09-15 | close | no | 0.105 | kept |
| 2006-09-26 | close | no | 0.119 | kept |
| 2006-10-04 | close | no | 0.058 | kept |
| 2007-03-02 | close | no | 0.138 | kept |
| 2007-03-30 | close | yes | 0.052 | kept |
| 2007-06-20 | close | no | 0.643 | kept |
| 2007-06-28 | close | no | 0.100 | kept |
| 2007-07-27 | close | no | 0.052 | kept |
| 2007-08-17 | close | no | 0.107 | kept |
| 2007-12-03 | open | yes | 0.338 | kept |
| 2011-10-27 | close | no | 0.253 | kept |
| 2014-07-17 | close | no | 0.781 | kept |

## EEM

- FAILS: A7: too many disagreements in the close
- DOUBTFUL: 2008-07-24, event: the splits differ
- DOUBTFUL: 2006-12-20, event: long gap without payments since 2006-01-03
- DOUBTFUL: 2007-12-24, event: long gap without payments since 2006-12-20
- DOUBTFUL: 2008, issuer: payments not checked with the issuer
- DOUBTFUL: 2020, issuer: payments not checked with the issuer
- Rows: 5009 in Tiingo, 5009 in Yahoo
- Repeated days: none. Rows on closed days: none
- Rows that count as missing: C3 none; C5 none
- Rows of Yahoo that do not count: repeated none; closed days none; C3 none; C5 none
- Days taken from Yahoo: none. Missing in both: none
- Days without witness: 0. Opens of other days that differ (for information): 116
- Days without high, low or volume: 0 in Tiingo, 0 in Yahoo
- Split after the window undone in Yahoo: no
- Payments used: 41. Splits used: 1. Events resolved: none. Years checked with the issuer: none
- Adjusted close of Tiingo: 5009 days compared, 0 steps, not explained: none

Disagreements between sources:

| Date | Price | Key day | Difference (%) | Resolution |
|---|---|---|---|---|
| 2006-01-18 | close | no | 0.640 | kept |
| 2006-08-01 | open | yes | 0.800 | for information |
| 2006-11-01 | open | yes | 0.345 | for information |
| 2007-01-03 | open | yes | 0.389 | for information |
| 2007-02-22 | close | no | 0.127 | kept |
| 2007-02-28 | close | yes | 0.774 | kept |
| 2007-03-05 | close | no | 0.057 | kept |
| 2007-03-07 | close | no | 0.073 | kept |
| 2007-03-08 | close | no | 0.197 | kept |
| 2007-03-13 | close | no | 0.339 | kept |
| 2007-03-16 | close | no | 0.063 | kept |
| 2007-03-19 | close | no | 0.053 | kept |
| 2007-03-20 | close | no | 0.115 | kept |
| 2007-03-23 | close | no | 0.094 | kept |
| 2007-03-26 | close | no | 0.189 | kept |
| 2007-03-28 | close | no | 0.210 | kept |
| 2007-04-02 | close | no | 0.128 | kept |
| 2007-04-03 | close | no | 0.101 | kept |
| 2007-04-05 | close | no | 0.183 | kept |
| 2007-04-13 | close | no | 0.114 | kept |
| 2007-04-23 | close | no | 0.131 | kept |
| 2007-04-25 | close | no | 0.105 | kept |
| 2007-05-31 | close | yes | 0.126 | kept |
| 2007-06-01 | open | yes | 0.273 | kept |
| 2007-06-12 | close | no | 0.056 | kept |
| 2007-06-20 | close | no | 0.634 | kept |
| 2007-07-16 | close | no | 0.057 | kept |
| 2007-07-27 | close | no | 0.418 | kept |
| 2007-08-17 | close | no | 0.529 | kept |
| 2007-10-01 | open | yes | 0.466 | kept |
| 2008-05-01 | open | yes | 0.543 | kept |
| 2009-03-24 | close | no | 0.317 | kept |
| 2011-10-27 | close | no | 0.140 | kept |
| 2012-10-25 | close | no | 0.072 | kept |
| 2017-03-20 | close | no | 0.088 | kept |

## VNQ

- FAILS: A7: too many disagreements in the close
- DOUBTFUL: 2007-06-20, close: A7, step 3
- DOUBTFUL: 2007-12-03, open: A7, step 3
- DOUBTFUL: 2008-06-02, open: A7, step 3
- DOUBTFUL: 2008-07-01, open: A7, step 3
- DOUBTFUL: 2008, issuer: payments not checked with the issuer
- DOUBTFUL: 2020, issuer: payments not checked with the issuer
- Rows: 5009 in Tiingo, 5009 in Yahoo
- Repeated days: none. Rows on closed days: none
- Rows that count as missing: C3 none; C5 none
- Rows of Yahoo that do not count: repeated none; closed days none; C3 none; C5 none
- Days taken from Yahoo: none. Missing in both: none
- Days without witness: 0. Opens of other days that differ (for information): 65
- Days without high, low or volume: 0 in Tiingo, 0 in Yahoo
- Split after the window undone in Yahoo: no
- Payments used: 79. Splits used: 0. Events resolved: none. Years checked with the issuer: none
- Adjusted close of Tiingo: 5009 days compared, 0 steps, not explained: none

Disagreements between sources:

| Date | Price | Key day | Difference (%) | Resolution |
|---|---|---|---|---|
| 2006-03-17 | close | no | 0.592 | kept |
| 2006-09-06 | close | no | 0.126 | kept |
| 2006-09-22 | close | no | 0.949 | kept |
| 2006-09-29 | close | yes | 0.153 | kept |
| 2006-12-26 | close | no | 0.066 | kept |
| 2007-02-28 | close | yes | 0.123 | kept |
| 2007-05-01 | open | yes | 0.290 | kept |
| 2007-06-20 | close | no | 1.505 | doubtful |
| 2007-12-03 | open | yes | 1.315 | doubtful |
| 2008-03-03 | open | yes | 0.388 | kept |
| 2008-04-01 | open | yes | 0.520 | kept |
| 2008-05-01 | open | yes | 0.575 | kept |
| 2008-05-08 | close | no | 0.076 | kept |
| 2008-06-02 | open | yes | 1.446 | doubtful |
| 2008-07-01 | open | yes | 1.335 | doubtful |
| 2008-08-08 | close | no | 0.258 | kept |
| 2008-08-11 | close | no | 0.063 | kept |
| 2008-08-12 | close | no | 0.096 | kept |
| 2008-08-14 | close | no | 0.096 | kept |
| 2008-08-15 | close | no | 0.144 | kept |
| 2008-08-18 | close | no | 0.571 | kept |
| 2008-08-19 | close | no | 0.200 | kept |
| 2008-08-20 | close | no | 0.116 | kept |
| 2008-08-21 | close | no | 0.102 | kept |
| 2008-08-22 | close | no | 0.279 | kept |
| 2008-08-26 | close | no | 0.385 | kept |
| 2008-08-27 | close | no | 0.631 | kept |
| 2008-08-28 | close | no | 0.161 | kept |
| 2008-08-29 | close | yes | 0.374 | kept |
| 2008-09-02 | close | no | 0.113 | kept |
| 2008-09-03 | close | no | 0.143 | kept |
| 2008-09-05 | close | no | 0.147 | kept |
| 2008-09-09 | close | no | 0.523 | kept |
| 2008-09-10 | close | no | 0.130 | kept |
| 2008-09-11 | close | no | 0.611 | kept |
| 2008-09-12 | close | no | 0.700 | kept |
| 2008-09-15 | close | no | 0.322 | kept |
| 2008-09-16 | close | no | 0.521 | kept |
| 2008-09-17 | close | no | 0.276 | kept |
| 2008-09-18 | close | no | 0.143 | kept |
| 2014-06-23 | close | no | 0.856 | kept |
| 2014-07-17 | close | no | 0.980 | kept |
| 2014-08-01 | close | no | 0.691 | kept |
| 2014-08-18 | close | no | 0.207 | kept |
| 2014-08-26 | close | no | 0.853 | kept |
| 2015-09-01 | open | yes | 0.867 | kept |
| 2017-03-20 | close | no | 0.086 | kept |

## IEF

- DOUBTFUL: 2020-02-03, event: long gap without payments since 2019-12-19
- DOUBTFUL: 2021-02-01, event: long gap without payments since 2020-12-17
- DOUBTFUL: 2022-02-01, event: long gap without payments since 2021-12-16
- DOUBTFUL: 2023-02-01, event: long gap without payments since 2022-12-15
- DOUBTFUL: 2024-02-01, event: long gap without payments since 2023-12-14
- DOUBTFUL: 2025-02-03, event: long gap without payments since 2024-12-18
- DOUBTFUL: 2008, issuer: payments not checked with the issuer
- DOUBTFUL: 2020, issuer: payments not checked with the issuer
- Rows: 5009 in Tiingo, 5009 in Yahoo
- Repeated days: none. Rows on closed days: none
- Rows that count as missing: C3 none; C5 none
- Rows of Yahoo that do not count: repeated none; closed days none; C3 none; C5 none
- Days taken from Yahoo: none. Missing in both: none
- Days without witness: 0. Opens of other days that differ (for information): 7
- Days without high, low or volume: 0 in Tiingo, 0 in Yahoo
- Split after the window undone in Yahoo: no
- Payments used: 238. Splits used: 0. Events resolved: none. Years checked with the issuer: none
- Adjusted close of Tiingo: 5009 days compared, 0 steps, not explained: none

Disagreements between sources:

| Date | Price | Key day | Difference (%) | Resolution |
|---|---|---|---|---|
| 2006-08-23 | close | no | 0.061 | kept |
| 2006-09-26 | close | no | 0.120 | kept |
| 2006-10-09 | close | no | 0.133 | kept |
| 2006-10-31 | close | yes | 0.374 | kept |
| 2007-01-31 | close | yes | 0.391 | kept |
| 2007-05-29 | close | no | 0.183 | kept |
| 2007-06-20 | close | no | 0.137 | kept |
| 2007-07-11 | close | no | 0.075 | kept |
| 2007-11-13 | close | no | 0.129 | kept |
| 2008-04-01 | open | yes | 0.715 | kept |

## GLD

- DOUBTFUL: 2006-06-09, close: A7, step 3
- DOUBTFUL: 2008, issuer: payments not checked with the issuer
- DOUBTFUL: 2020, issuer: payments not checked with the issuer
- Rows: 5009 in Tiingo, 5009 in Yahoo
- Repeated days: none. Rows on closed days: none
- Rows that count as missing: C3 none; C5 none
- Rows of Yahoo that do not count: repeated none; closed days none; C3 none; C5 none
- Days taken from Yahoo: none. Missing in both: none
- Days without witness: 0. Opens of other days that differ (for information): 74
- Days without high, low or volume: 0 in Tiingo, 0 in Yahoo
- Split after the window undone in Yahoo: no
- Payments used: 0. Splits used: 0. Events resolved: none. Years checked with the issuer: none
- Adjusted close of Tiingo: 5009 days compared, 0 steps, not explained: none

Disagreements between sources:

| Date | Price | Key day | Difference (%) | Resolution |
|---|---|---|---|---|
| 2006-01-18 | close | no | 0.807 | kept |
| 2006-06-01 | open | yes | 0.433 | for information |
| 2006-06-09 | close | no | 1.155 | doubtful |
| 2007-01-26 | close | no | 0.109 | kept |
| 2007-02-21 | close | no | 0.104 | kept |
| 2007-04-02 | open | yes | 0.612 | kept |
| 2007-05-01 | open | yes | 0.311 | kept |
| 2007-06-01 | open | yes | 0.740 | kept |
| 2007-06-20 | close | no | 0.507 | kept |
| 2007-08-17 | close | no | 0.154 | kept |
| 2008-05-01 | open | yes | 0.321 | kept |
| 2008-11-03 | open | yes | 0.294 | kept |
| 2009-03-24 | close | no | 0.055 | kept |
| 2010-10-01 | open | yes | 0.629 | kept |
| 2011-10-27 | close | no | 0.229 | kept |

## DBC

- FAILS: A7: too many disagreements in the close
- DOUBTFUL: 2008-09-17, close: A7, step 3
- DOUBTFUL: 2008-09-22, close: A7, step 3
- DOUBTFUL: 2008-10-06, close: A7, step 3
- DOUBTFUL: 2008-10-07, close: A7, step 3
- DOUBTFUL: 2008-10-09, close: A7, step 3
- DOUBTFUL: 2008-10-14, close: A7, step 3
- DOUBTFUL: 2008-10-31, close: A7, step 3
- DOUBTFUL: 2008-11-04, close: A7, step 3
- DOUBTFUL: 2008-11-11, close: A7, step 3
- DOUBTFUL: 2008-11-12, close: A7, step 3
- DOUBTFUL: 2008-11-20, close: A7, step 3
- DOUBTFUL: 2018-12-24, event: long gap without payments since 2008-12-15
- DOUBTFUL: 2022-12-19, event: long gap without payments since 2019-12-23
- DOUBTFUL: 2008, issuer: payments not checked with the issuer
- DOUBTFUL: 2020, issuer: payments not checked with the issuer
- Rows: 4987 in Tiingo, 4986 in Yahoo
- Repeated days: none. Rows on closed days: none
- Rows that count as missing: C3 none; C5 none
- Rows of Yahoo that do not count: repeated none; closed days none; C3 none; C5 none
- Days taken from Yahoo: none. Missing in both: none
- Days without witness: 1. Opens of other days that differ (for information): 51
- Days without high, low or volume: 0 in Tiingo, 0 in Yahoo
- Split after the window undone in Yahoo: no
- Payments used: 8. Splits used: 0. Events resolved: none. Years checked with the issuer: none
- Adjusted close of Tiingo: 4987 days compared, 0 steps, not explained: none

Disagreements between sources:

| Date | Price | Key day | Difference (%) | Resolution |
|---|---|---|---|---|
| 2006-02-03 | close | no | no witness | no witness |
| 2006-02-03 | open | yes | no witness | for information |
| 2006-06-09 | close | no | 0.398 | kept |
| 2006-10-09 | close | no | 0.572 | kept |
| 2006-10-16 | close | no | 0.164 | kept |
| 2006-11-03 | close | no | 0.364 | kept |
| 2007-01-05 | close | no | 0.431 | kept |
| 2007-02-28 | close | yes | 0.316 | kept |
| 2008-05-01 | open | yes | 0.296 | kept |
| 2008-05-08 | close | no | 0.100 | kept |
| 2008-08-11 | close | no | 0.269 | kept |
| 2008-08-13 | close | no | 0.145 | kept |
| 2008-08-14 | close | no | 0.529 | kept |
| 2008-08-15 | close | no | 0.536 | kept |
| 2008-08-19 | close | no | 0.316 | kept |
| 2008-08-20 | close | no | 0.365 | kept |
| 2008-08-21 | close | no | 0.350 | kept |
| 2008-08-22 | close | no | 0.182 | kept |
| 2008-08-25 | close | no | 0.104 | kept |
| 2008-08-26 | close | no | 0.078 | kept |
| 2008-08-27 | close | no | 0.171 | kept |
| 2008-08-28 | close | no | 0.211 | kept |
| 2008-08-29 | close | yes | 0.553 | kept |
| 2008-09-05 | close | no | 0.309 | kept |
| 2008-09-11 | close | no | 0.088 | kept |
| 2008-09-15 | close | no | 0.152 | kept |
| 2008-09-16 | close | no | 0.186 | kept |
| 2008-09-17 | close | no | 1.365 | doubtful |
| 2008-09-18 | close | no | 0.180 | kept |
| 2008-09-19 | close | no | 0.607 | kept |
| 2008-09-22 | close | no | 1.385 | doubtful |
| 2008-09-23 | close | no | 0.564 | kept |
| 2008-09-24 | close | no | 0.171 | kept |
| 2008-09-26 | close | no | 0.425 | kept |
| 2008-09-30 | close | yes | 0.743 | kept |
| 2008-10-02 | close | no | 0.319 | kept |
| 2008-10-06 | close | no | 2.825 | doubtful |
| 2008-10-07 | close | no | 1.202 | doubtful |
| 2008-10-08 | close | no | 0.233 | kept |
| 2008-10-09 | close | no | 2.220 | doubtful |
| 2008-10-10 | close | no | 0.905 | kept |
| 2008-10-13 | close | no | 0.311 | kept |
| 2008-10-14 | close | no | 1.391 | doubtful |
| 2008-10-15 | close | no | 0.624 | kept |
| 2008-10-16 | close | no | 0.450 | kept |
| 2008-10-17 | close | no | 0.629 | kept |
| 2008-10-21 | close | no | 0.151 | kept |
| 2008-10-22 | close | no | 0.640 | kept |
| 2008-10-24 | close | no | 0.818 | kept |
| 2008-10-27 | close | no | 0.166 | kept |
| 2008-10-28 | close | no | 0.161 | kept |
| 2008-10-29 | close | no | 0.153 | kept |
| 2008-10-30 | close | no | 0.594 | kept |
| 2008-10-31 | close | yes | 3.971 | doubtful |
| 2008-11-03 | close | no | 0.672 | kept |
| 2008-11-04 | close | no | 2.052 | doubtful |
| 2008-11-05 | close | no | 0.234 | kept |
| 2008-11-06 | close | no | 0.690 | kept |
| 2008-11-07 | close | no | 0.810 | kept |
| 2008-11-10 | close | no | 0.243 | kept |
| 2008-11-11 | close | no | 1.384 | doubtful |
| 2008-11-12 | close | no | 1.427 | doubtful |
| 2008-11-14 | close | no | 0.849 | kept |
| 2008-11-18 | close | no | 0.484 | kept |
| 2008-11-20 | close | no | 1.606 | doubtful |
| 2008-11-21 | close | no | 0.908 | kept |
| 2008-11-24 | close | no | 0.734 | kept |
| 2011-10-27 | close | no | 0.319 | kept |
| 2014-08-18 | close | no | 0.202 | kept |
| 2014-08-25 | close | no | 0.565 | kept |

## Rate DGS3MO

- Result: passes
- Rows: 5194, from 2006-01-03 to 2025-11-28. Empty days: 213
- Sessions whose last value is more than 5 days old: none
- Values outside the limits: none. Not checked with H.15: none
