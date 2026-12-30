# Phase 9, idea 6-12: how its signal is worked out

Dated 2026-12-29; corrected the same day after its first review (`review-phase-9-6-12-signal-note-f9.md`). It closes the points that `phase-9-sealed-list.md` left open for 6-12. Written before any price of SPY or of the index was opened for this idea and before the signal was worked out. **Nothing of this note changes once it is reviewed, approved and committed;** then it goes into the list of seals with the card, or before. It is not a yes for a download, a count or a run.

Each point was chosen by what exists and by what is closest to the sheet, and in doubt the choice that knows less. No result and no number of changes was looked at. Documentation read on 2026-12-29: the page of Shiller, the terms of FRED, the H.15 release and the download page of the Federal Reserve, and rules of the SEC on dates of reports. While looking for the address of the rates, extracts of a search showed the bill rate of some single days, months and years, up to 2026. None was used to choose anything.

## S1. Earnings

- **Source:** the monthly file of R. Shiller, `ie_data.xls` (link in https://shillerdata.com/), sheet "Data", column "E", **nominal** earnings of the S&P index, as it is; not the columns adjusted for inflation. Its page says that from 1926 they are the four-quarter totals of S&P, filled in between quarters with a straight line. It does not say whether they are "as reported"; the column is used whatever its kind, and no other source is tried. In its column "Date", `.1` is October and `.01` is January.
- **Only the values of March, June, September and December are used,** those of the end of each quarter. The months between them come from a quarter that had not ended, so they are not used.
- **"One month old" is replaced by a delay that does not know the future:** in month m, the value is that of the last quarter that ended **three months before m or earlier**. December is used from March to May; March, from June to August; June, from September to November; September, from December to February.
  **Why three.** A company had up to 90 days after its year to file its annual report, and 45 days after a quarter; from 2003 the dates became shorter for the large ones (SEC releases 33-8128, 33-8477, 33-8507 and 33-8644). Two months would be enough for three of the four quarters if every company closed its year in December, but some close it in other months and then have 90 days, so three are used always. With them almost every report filed on time is out: when the 90 days end on a weekend, the last ones may come one or two days after the decision. One month, as the sheet says, would use quarters that most companies had not reported.
- **What it does not solve:** the file has the figures known today and not those of each date, so later corrections are inside, and nothing in the file says whether its last figures are final. No free source with dates was found (`phase-9-m4-data-inventory.md`, section 2.9). Before 1970 many companies did not report every quarter; those years only feed the threshold. The card says all this.

## S2. Price

- **Source:** the same sheet, column "P", nominal, which is, by its page, the average of the daily closes of the month. S5 cannot check that it is an average. The value of month m is used in month m: its last close is the one of the decision.

**Earnings yield** of month m, in % = 100 x earnings of S1 / price of S2.

## S3. Bills

- **Source:** the secondary market rate of the 3-month Treasury bill, daily, **on a discount basis as it is published**: series `RIFSGFSM03_N.B` of the release H.15 of the Federal Reserve Board. It is the series that FRED shows as DTB3. It is not turned into an investment yield: the series published for the whole period is this one, and one basis is used from 1962 to 2025.
- **From where:** the Board no longer lets anybody choose one series or its dates. Its page still gives one ZIP with all the series of H.15 (https://www.federalreserve.gov/datadownload/Output.aspx?rel=H15&filetype=zip), and only that series is read. **No other source is named: if it is not there from January 1962, 6-12 does not run.**
- **Why not from FRED:** its terms of use forbid storing, caching or archiving its content, and the lab keeps the files that it uses. Phase 8 did save DGS3MO from FRED; what to do with that file is a separate point, still open. The cash of the card (PF3) will say its own source.
- **"The last week" of month m:** the last five days with a published rate, dated **before** the last day of month m. **The last day is, until December 2005, the last day of the month with a published rate; from January 2006, the last trading day of the exchange.** Those dates do not change if the calendar of the lab is made longer. H.15 comes out on working days at 16:15 of New York (its hour of today; that of the 1990s was not checked). A rate dated the day before the last day is out before the trade of the next open; that of the last day may not be.
- **Bill yield** of month m = simple average of those five.

## S4. Signal, threshold and count

- **Spread** of month m = earnings yield minus bill yield, in points of % a year, without rounding.
- **Threshold** of month m = 10th percentile of the spreads from January 1962 to m, both included, linear interpolation (`numpy.percentile`, method "linear").
- **In SPY during month m + 1** if the spread is **above** the threshold. If it is equal or below, in cash.
- **Decisions:** from the end of January 1993, for February 1993, to the end of October 2025, for November 2025: 394 months.
- **Count of PF8:** months in which the position is not that of the month before. To be in SPY in February 1993 counts as an entry from cash.

## S5. Download, checks of the data and their consequence

**The cut.** Neither file lets anybody ask for dates, so both bring months after 2025-11-30. The owner accepts this exception to "no price after that day is downloaded" (PF1) in amendment 6, F3, only like this: a program keeps each file in memory, reads date, price and earnings, or date and rate, and **removes everything after October 2025 before anything is checked, shown or saved.** `data/` keeps only the cut tables, never in Git, and a record with the address, the hour and the sha256 of each original and of each cut table.

Before the signal is worked out:

1. There is a price for every month from January 1962 to October 2025, and earnings for every end of quarter from September 1961 to June 2025, all above zero. If one is missing, the step stops.
2. Between two ends of quarter, the earnings lie on a straight line. A quarter fails if one of its two months inside is missing or is **more than 0.5 % of the value of the line** away from it. If more than 5 % of the quarters since September 1961 fail, the ends of quarter may not be where S1 supposes: the step stops. The 0.5 % was fixed without opening the file: it leaves room for figures rounded to two decimals.
3. The rates cover every month from January 1962 to October 2025, with five days or more in each, between -1 and 20 %, and the five days of "the last week" are not more than 14 days before the last day. If not, the step stops.

"Stops" means that nothing is worked out and it is reported. Then **only a download may be repeated, or an error of reading corrected** with review, without changing source, column, delay, tolerance or rule. If that is not enough, 6-12 does not run.
