# Phase 9, idea 6-12: how its signal is worked out

Dated 2026-12-29. It closes the points that `phase-9-sealed-list.md` left open for 6-12. Written before any price of SPY or of the index was opened for this idea and before the signal was worked out. **Nothing of this note changes once it is committed.** It is not a yes for a download, a count or a run.

Each point was chosen by what exists and by what is closest to the sheet, and in doubt the choice that knows less. No result and no number of changes was looked at. Documentation read on 2026-12-29: the page of Shiller, the terms of FRED, the H.15 release of the Federal Reserve and rules of the SEC on dates of reports. No figure of prices, earnings or yields was read there.

## S1. Earnings

- **Source:** the monthly file of R. Shiller, `ie_data.xls` (https://shillerdata.com/), column of earnings of the S&P index, as it is. Its page says that from 1926 they are the four-quarter totals of S&P, filled in between quarters with a straight line. It does not say whether they are "as reported"; the column is used whatever its kind, and no other source is tried.
- **Only the values of March, June, September and December are used,** those of the end of each quarter. The months between them come from a quarter that had not ended, so they are not used.
- **"One month old" is replaced by a delay that does not know the future:** in month m, the value is that of the last quarter that ended **three months before m or earlier**. December is used from March to May; March, from June to August; June, from September to November; September, from December to February.
  **Why three.** A company had up to 90 days after its year to file its annual report, and 45 days after a quarter; from 2003 the dates became shorter for the large ones (SEC releases 33-8128, 33-8477, 33-8507 and 33-8644). With three months every report filed on time is out. One month, as the sheet says, would use quarters that most companies had not reported. This is the choice closest to the sheet that does not use what was not public.
- **What it does not solve:** the file has the figures known today and not those of each date, so later corrections are inside. No free source with dates was found (`phase-9-m4-data-inventory.md`, section 2.9). Before 1970 many companies did not report every quarter; those years only feed the threshold. The card says both.

## S2. Price

- **Source:** the same file, column of the price, which is the average of the daily closes of the month. The value of month m is used in month m: its last close is the one of the decision.

**Earnings yield** of month m, in % = 100 x earnings of S1 / price of S2.

## S3. Bills

- **Source:** the secondary market rate of the 3-month Treasury bill, daily, **on a discount basis as it is published**, from the release H.15 of the Federal Reserve Board, downloaded from its own site (https://www.federalreserve.gov/releases/h15/). It is the series that FRED shows as DTB3. It is not turned into an investment yield: the series published for the whole period is this one, and one basis is used from 1962 to 2025.
- **Why not from FRED:** its terms of use forbid storing, caching or archiving its content. The lab keeps the files that it uses, so they are taken from the Board. If its site does not give the series since January 1962, the step stops and it is reported. No other source is chosen without a dated note before the signal is worked out.
- **"The last week" of month m:** the last five days with a published rate, dated **before** the last trading day of month m. H.15 comes out on working days at 16:15 of New York. A rate dated the day before the last trading day is out before the trade of the next open; that of the last day may not be. Before the first year of the exchange calendar that the lab has, the last working day with a published rate takes the place of the last trading day.
- **Bill yield** of month m = simple average of those five.

## S4. Signal, threshold and count

- **Spread** of month m = earnings yield minus bill yield, in points of % a year, without rounding.
- **Threshold** of month m = 10th percentile of the spreads from January 1962 to m, both included, linear interpolation (`numpy.percentile`, method "linear").
- **In SPY during month m + 1** if the spread is **above** the threshold. If it is equal or below, in cash.
- **Decisions:** from the end of January 1993, for February 1993, to the end of October 2025, for November 2025: 394 months.
- **Count of PF8:** months in which the position is not that of the month before. To be in SPY in February 1993 counts as an entry from cash.

## S5. Checks of the data, with their consequence

Before the signal is worked out:

1. The file of Shiller has earnings and price for every month from September 1961 to October 2025, all above zero. One missing month in the quarters used, or in the price: the step stops.
2. Between two ends of quarter, the earnings lie on a straight line. If not in more than 5 % of the quarters since 1961, the ends of quarter may not be where S1 supposes: the step stops.
3. The rates cover every month from January 1962 to October 2025, with five days or more in each, between -1 and 20 %. If not, the step stops.
4. The files are saved in `data/`, never in Git, with their address, hour of download and sha256 in the record of the step.

"Stops" means that nothing is worked out, it is reported, and what to do is decided in a dated note without having seen the signal.
