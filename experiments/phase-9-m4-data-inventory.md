# Phase 9, M4: data inventory of the finalists

Written on 2026-12-28. It only says WHICH data exist. It does not rank or recommend any idea.

## 1. How it was done (dates, kinds of pages, limits)

- **Date of all the readings:** 2026-12-28. Only web search and reading of web pages. No price service was called.
- **Kinds of pages:** filings in the SEC, pages of issuers, FRED, the Federal Reserve, the French library, the page of Shiller, the World Bank, the Philadelphia Fed, press notes and, when nothing better was found, databases of funds.
- **Mark "SR"** = search result only: the date comes from the text of a search result, and the page itself was not opened. The product pages of iShares refused automatic reading (error 403) after the first ones, so most of the iShares dates are SR. The other pages were read through an automatic reader that answers questions about the page, not line by line.
- **"Active"** means that no closure was found. For iShares funds it also means that the fund is not in the list of closed funds of the issuer. It was not checked with prices.
- **"Fund" and "series" are counted apart.** A yield, an index or a spot price is not something that one can buy. A price of a bond built from yields would be a synthetic series.
- **First date** is the inception written by the source. The first day of trading can be some days later.
- **Not checked:** whether the lab's price sources hold each symbol, above all the closed ones. Tiingo says that it supports delisted tickers "that have not yet been recycled" (SR, https://api.tiingo.com/documentation/appendix/symbology). Nothing was found about closed funds in particular.
- **Files saved by the tools:** when a page was a PDF, the reading tool kept a copy. The text of two was read: the data section of the study of No. 7 to 10, and the documentation of the Survey of Professional Forecasters. No data file was downloaded on purpose. The FRED pages used for the dates (address `/data/...`) also hold the values; the reader was asked for the dates only, and no value was shown.

**Licence of the sources that repeat in the tables**

| Source | Cost | Terms, as the page says | URL |
|---|---|---|---|
| Tiingo | Free account | Free plan "internal use only"; redistribution needs its own licence. SR; the full terms were not opened. | https://api.tiingo.com/documentation |
| FRED | Free | Personal, educational and research use allowed, with citation. **It also says that one may not store, cache or archive its content**, nor use it to train any software or machine learning model. Read by the automatic reader: worth reading in full. | https://fred.stlouisfed.org/legal/ |
| OECD | Free | Content from 1 July 2024: CC BY 4.0 by default. Before: terms close to CC BY 4.0. SR. | https://www.oecd.org/en/about/terms-conditions.html |
| World Bank commodity prices | Free | CC BY | https://www.worldbank.org/en/research/commodity-markets |
| French library | Free | "We do not allow redistribution of the data in any form", and the permission may be withdrawn | https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html |
| Shiller | Free | No licence written on the page, only a notice without warranty | https://shillerdata.com/ |
| MSCI index data | Levels can be searched on its site; bulk history by licence | "Informational, non-commercial purposes only"; no derived works. SR. | https://www.msci.com/legal/index-terms |
| BIS exchange and policy rates | Free | May be downloaded and shared if the source is quoted. SR; the terms page was not opened. | https://data.bis.org/topics/XRU |

For funds, the cost and licence are those of the price source. The tables write "price source" and do not repeat it.

## 2. Shared tables (funds and series)

**What disappeared.** A table of funds here includes the closed ones that were found, and section 4 joins them. No complete public list of all closed funds was found, except the one of iShares (closures from 2012 on).

### 2.1 Sectors and industries of the United States

| Market | Fund or series | Index | First date | Last date | Includes what disappeared | Cost and licence | Source (URL) |
|---|---|---|---|---|---|---|---|
| Materials, energy, financials, industrials, technology, staples, utilities, health, discretionary (9) | XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY (Select Sector SPDR) | Select Sector indexes of the S&P 500 (name of each index not looked at) | 1998-12-16 | Active | A live fund changes its companies by itself | Price source | SR: https://www.sectorspdrs.com/api/documents/by-fullname/General%20Documents/2025%20Investing%20With%20Sector%20SPDRs |
| Real estate sector | XLRE | Same family | 2015-10-07 | Active | Same | Price source | SR: same document |
| Communication sector | XLC | Same family | 2018-06-18 | Active | Same | Price source | SR: same document |
| Telecommunications | IYZ (iShares U.S. Telecommunications) | Today Russell 1000 Telecommunications RIC 22.5/45 Capped. The date of the change of index: not found | 2000-05-22 | Active | Same | Price source | SR: https://www.ishares.com/us/products/239523/ishares-us-telecommunications-etf |
| Industry groups: sets of 5, 10, 12, 17, 30, 38, 48 and 49 | French library, value-weighted. **Index, not a fund** | NYSE, AMEX and Nasdaq stocks by four-digit industry code, set each June | July 1926 (monthly, and 1926-07-01 daily; read for 10, 12, 17, 30 and 49) | Oct 2026 | Comes from CRSP, and its handling of delisted stocks changed in May 2015. The page does not say it in other words | Free; no redistribution | https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/det_10_ind_port.html, and the pages `det_12`, `det_17`, `det_30`, `det_49` |

- **Past values of the French library are rewritten.** Its page says that historical returns can change if CRSP revises its database, and names changes in January 2015, May 2015 and January 2025 (new CRSP format). It is not point-in-time. The page also has "archive" versions of December 2024 (SR: https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/data_library_202412_archive.html).
- **Definitions:** the names of the groups are in zip files that were not downloaded. The sheet of No. 2 names the ten sectors and says that they come from this library, so the set of 10 is the one that fits by its origin.
- **The 20 groups of No. 1:** the list was not found on a page that could be read (the open copy of the study came back empty). The sheet says that they are made by two-digit code. No French set has 20 groups; 17 and 30 are the nearest by number. Whether they can be joined into the 20 is not known without both lists.
- **Funds of industries narrower than a sector:** not searched one by one.

### 2.2 Five classes (No. 4)

| Market | Fund or series | Index | First date | Last date | Includes what disappeared | Cost and licence | Source (URL) |
|---|---|---|---|---|---|---|---|
| U.S. stocks | SPY (SPDR S&P 500 ETF Trust) | S&P 500 | 1993-01-22 (first trade 1993-01-29) | Active | Yes, by the index | Price source | SR: https://www.sec.gov/Archives/edgar/data/884394/000095013607000545/file1.htm ; first trade SR: https://en.wikipedia.org/wiki/SPDR_S%26P_500_ETF_Trust |
| Developed stocks outside the U.S. | EFA (iShares MSCI EAFE) | MSCI EAFE | 2001-08-14 | Active | Yes, by the index | Price source | SR: https://www.etfrc.com/EFA |
| U.S. government bonds, near 10 years | IEF (iShares 7-10 Year Treasury) | ICE US Treasury 7-10 Year; until 2016-04-01 a Barclays index of the same band | 2002-07-22 | Active | Does not apply | Price source | SR: https://www.sec.gov/Archives/edgar/data/886982/000156459019008245/gs-424b2.htm |
| Commodities | GSG (iShares S&P GSCI Commodity-Indexed Trust) | S&P GSCI Total Return | 2006-07-10 | Active | Does not apply | Price source | SR: https://www.ishares.com/us/products/239757/ishares-s-p-gsci-commodity-indexed-trust-gsg |
| Commodities, older, closed | GSP (iPath S&P GSCI ETN) | S&P GSCI Total Return | 2006-06-06 | No longer active; date not found | - | Price source | SR: https://www.sec.gov/Archives/edgar/data/0000312070/000119312515043547/d871242dfwp.htm and https://etfdb.com/etf/GSP/ |
| U.S. real estate companies | IYR (iShares U.S. Real Estate) | Dow Jones U.S. Real Estate, by the source; not the NAREIT index | 2000-06-12 | Active | Yes, by the index | Price source | SR: https://www.etfrc.com/IYR |
| U.S. real estate companies, others | ICF (Cohen & Steers index); VNQ (MSCI US IMI Real Estate 25/50) | See left | ICF 2001-01-29; VNQ 2004-09-23 | Active | Same | Price source | SR: https://www.etfrc.com/ICF and https://etfdb.com/tool/etf-comparison/IYR-VNQ/ |

### 2.3 Developed countries (stocks)

The 17 funds that began as "WEBS" on 1996-03-12 were read in their first annual report in the SEC: https://www.sec.gov/Archives/edgar/data/0000930667/000093506996000124/0000935069-96-000124.txt (called "WEBS report" below). Their index is the MSCI index of the country; several went later to an "IMI 25/50" version of the same country (read for Austria and Belgium). No source said that a fund of this table became another country.

| Market | Fund or series | Index | First date | Last date | Includes what disappeared | Cost and licence | Source (URL) |
|---|---|---|---|---|---|---|---|
| Australia | EWA | MSCI Australia | 1996-03-12 | Active | See section 4 | Price source | WEBS report |
| Austria | EWO | MSCI Austria IMI 25/50 | 1996-03-12 | Active | Same | Price source | WEBS report; https://sec.gov/Archives/edgar/data/930667/000119312519266084/0001193125-19-266084.txt |
| Belgium | EWK | MSCI Belgium IMI 25/50 | 1996-03-12 | Active | Same | Price source | WEBS report; index SR: https://sec.gov/Archives/edgar/data/930667/000119312514356998/d794832d497.htm |
| Canada | EWC | MSCI Canada | 1996-03-12 | Active | Same | Price source | WEBS report |
| France | EWQ | MSCI France | 1996-03-12 | Active | Same | Price source | WEBS report |
| Germany | EWG | MSCI Germany | 1996-03-12 | Active | Same | Price source | WEBS report |
| Hong Kong | EWH | MSCI Hong Kong | 1996-03-12 | Active | Same | Price source | WEBS report |
| Italy | EWI | MSCI Italy | 1996-03-12 | Active | Same | Price source | WEBS report |
| Japan | EWJ | MSCI Japan | 1996-03-12 | Active | Same | Price source | WEBS report |
| Netherlands | EWN | MSCI Netherlands | 1996-03-12 | Active | Same | Price source | WEBS report |
| Singapore | EWS | MSCI Singapore | 1996-03-12 | Active | Same | Price source | WEBS report |
| Spain | EWP | MSCI Spain | 1996-03-12 | Active | Same | Price source | WEBS report |
| Sweden | EWD | MSCI Sweden | 1996-03-12 | Active | Same | Price source | WEBS report |
| Switzerland | EWL | MSCI Switzerland | 1996-03-12 | Active | Same | Price source | WEBS report |
| United Kingdom | EWU | MSCI United Kingdom | 1996-03-12 | Active | Same | Price source | WEBS report |
| United States | SPY | S&P 500, not the MSCI index | 1993-01-22 | Active | Same | Price source | See 2.2 |
| Israel | EIS | MSCI Israel | 2008-03-26 | Active | Same | Price source | SR: https://www.blackrock.com/us/partner/products/239663/ishares-msci-israel-etf |
| Ireland | EIRL | MSCI Ireland | 2010-05-05 | Active | Same | Price source | SR: https://www.blackrock.com/us/partner/products/239662/ishares-msci-ireland-etf |
| New Zealand | ENZL | MSCI New Zealand | 2010-09-01 | Active | Same | Price source | SR: https://www.blackrock.com/us/partner/products/239672/ishares-msci-new-zealand-etf |
| Norway | NORW (Global X) | MSCI Norway; before 2014-07-15 FTSE Norway 30. On 2021-10-29 it joined with the Nordic fund GXF | 2010-11-09 | Active | Same | Price source | SR: https://wp.globalxetfs.com/content/files/NORW-factsheet.pdf |
| Norway, second | ENOR | MSCI Norway IMI 25/50 | 2012-01-23 | Active | Same | Price source | SR: https://www.blackrock.com/us/individual/products/239673/ishares-msci-norway-etf |
| Greece | GREK (Global X) | MSCI All Greece Select 25/50; until 2016-02-29 a FTSE/ATHEX index | 2011-12-07 | Active | Same | Price source | SR: https://wp.globalxetfs.com/content/files/GREK-factsheet.pdf |
| Denmark | EDEN | MSCI Denmark | 2012-01-25 | Active | Same | Price source | SR: https://www.ishares.com/us/products/239621/ishares-msci-denmark-etf |
| Finland | EFNL | MSCI Finland | 2012-01-25 | Active | Same | Price source | SR: https://www.ishares.com/us/products/239647/ishares-msci-finland-etf |
| Portugal | PGAL (Global X) | FTSE Portugal 20; later MSCI All Portugal Plus 25/50 (renamed 2016-12-06) | 2013-11-12 (two sources say 11-13) | **Closed: last trade 2024-02-16** | - | Price source | SR: https://etfdb.com/etf/PGAL/ and https://www.sec.gov/Archives/edgar/data/1432353/000143235324000014/a497-internationalfundsrel.htm |

24 countries: 23 with an active fund, 1 (Portugal) with only a closed one.

### 2.4 Emerging and other countries (stocks)

| Market | Fund or series | Index | First date | Last date | Includes what disappeared | Cost and licence | Source (URL) |
|---|---|---|---|---|---|---|---|
| Malaysia | EWM | MSCI Malaysia. The issuer announced a change of index for about 2026-12-01 | 1996-03-12 | Active | See section 4 | Price source | WEBS report; change SR: https://www.blackrock.com/us/individual/products/239669/ishares-msci-malaysia-etf |
| Mexico | EWW | MSCI Mexico | 1996-03-12 | Active | Same | Price source | WEBS report |
| South Korea | EWY | MSCI Korea | 2000-05-09 | Active | Same | Price source | SR: https://www.blackrock.com/us/partner/products/239681/ishares-msci-south-korea-etf |
| Taiwan | EWT | MSCI Taiwan | 2000-06-20 | Active | Same | Price source | SR: https://www.blackrock.com/uk/intermediaries/products/239686/ishares-msci-taiwan-etf |
| Brazil | EWZ | MSCI Brazil 25/50 | 2000-07-10 | Active | Same | Price source | SR: https://www.blackrock.com/us/individual/products/239612/ishares-msci-brazil-etf |
| South Africa | EZA | MSCI South Africa | 2003-02-03 | Active | Same | Price source | SR: https://www.blackrock.com/us/individual/products/239680/ishares-msci-south-africa-etf |
| China | FXI (large companies only) | Index not looked at | 2004-10-05 | Active | Same | Price source | SR: https://etfdb.com/etf/FXI/ |
| China, broad market | GXC (S&P China); MCHI (MSCI China) | See left | GXC 2007-03-20; MCHI 2011-03-29 | Active | Same | Price source | SR: https://ssga.com/us/en/intermediary/etfs/spdr-sp-china-etf-gxc and https://www.etfcentral.com/compare-etfs/GXC-vs-MCHI |
| Chile | ECH | MSCI Chile | 2007-11-12 | Active | Same | Price source | SR: https://www.ishares.com/us/products/239618/ishares-msci-chile-etf-ech |
| India | EPI (WisdomTree, weighted by earnings) | Index of WisdomTree | 2008-02-22 | Active | Same | Price source | SR: https://www.trackinsight.com/en/fund/ARCX:EPI |
| India, others | INDA (MSCI India); INP (iPath note, MSCI India) | See left | INDA 2012-02-02; INP 2006-12-19 | INDA active; INP: end not found | Same | Price source | SR: https://www.etfcentral.com/compare-etfs/INDA-vs-EPI and https://www.sec.gov/Archives/edgar/data/0000312070/000119312511147536/dfwp.htm |
| Turkey | TUR | MSCI Turkey | 2008-03-26 | Active | Same | Price source | SR: https://www.blackrock.com/ae/intermediaries/products/239689/ishares-msci-turkey-etf |
| Thailand | THD | MSCI Thailand | 2008-03-26 | Active | Same | Price source | SR: https://www.blackrock.com/us/partner/products/239688/ishares-msci-thailand-etf |
| Indonesia | IDX (VanEck); EIDO (MSCI Indonesia) | See left | IDX 2009-01-15; EIDO 2010-05-05 | Active | Same | Price source | SR: https://www.vaneck.com/mx/es/inversiones/indonesia-index-etf-idx/ and https://www.ishares.com/ch/professionals/en/products/239661/ishares-msci-indonesia-etf |
| Colombia | GXG, today COLO (Global X) | FTSE Colombia 20; from 2014-07-14 MSCI All Colombia Capped; from 2016-08-31 its Select 25/50 version | 2009-02-05 | Active | Same | Price source | SR: https://wp.globalxetfs.com/content/files/GXG-factsheet.pdf |
| Peru | EPU | MSCI All Peru Capped. **Today it is named "Peru and Global Exposure"**, so it may no longer be only Peru; the date of the change was not found | 2009-06-19 | Active | Same | Price source | SR: https://www.ishares.com/us/products/239606/ishares-msci-peru-and-global-exposure-etf-epu |
| Poland | EPOL | MSCI Poland | 2010-05-25 | Active | Same | Price source | SR: https://www.blackrock.com/us/individual/products/239676/ishares-msci-poland-etf |
| Philippines | EPHE | MSCI Philippines | 2010-09-28 | Active | Same | Price source | SR: https://www.ishares.com/uk/professionals/en/products/239675/ishares-msci-philippines-etf |
| Vietnam (No. 11) | VNM (VanEck) | Index not looked at | 2009-08-11 | Active | Same | Price source | SR: https://vaneck.com/etf/equity/VNM |
| Argentina (No. 11) | ARGT (Global X) | FTSE Argentina 20; later MSCI All Argentina 25/50 | 2011-03-02 | Active | Same | Price source | SR: https://www.trackinsight.com/en/fund/ARGT/characteristics |
| Qatar (No. 11) | QAT | MSCI Qatar | 2014-04-29 | Active | Same | Price source | SR: https://www.trackinsight.com/en/fund/QAT |
| United Arab Emirates (No. 11) | UAE | MSCI All UAE Capped | 2014-04-29 | Active | Same | Price source | SR: https://www.blackrock.com/ae/intermediaries/products/264275/ishares-msci-uae-etf |
| Saudi Arabia (No. 11) | KSA | MSCI Saudi Arabia | 2015-09-16 | Active | Same | Price source | SR: https://www.blackrock.com/ae/intermediaries/products/271542/ishares-msci-saudi-arabia-etf |
| Kuwait (No. 11) | KWT | MSCI Kuwait | 2020-09-01 | Active | Same | Price source | SR: https://www.blackrock.com/ae/intermediaries/products/312763/ishares-msci-kuwait-etf |

The 16 emerging countries of No. 7 to 10 all have an active fund. The six marked "(No. 11)" are extra.

MSCI country indexes as series: MSCI's own list of first dates gives 1969-12-31 for 18 developed countries: Australia, Austria, Belgium, Canada, Denmark, France, Germany, Hong Kong, Italy, Japan, Netherlands, Norway, Singapore, Spain, Sweden, Switzerland, United Kingdom and United States (SR: https://support.msci.com/documents/1296102/1359536/MSCI+Earliest+Index+History+Dates+-+Q2+2009.pdf/42ceffe5-1863-4765-ade0-87a8bd632146, and a later table at https://support.msci.com/documents/10199/d02bb4ab-557e-4f75-a224-00cc9875cbe7). Index, not a fund. A free download of the whole history was not confirmed.

### 2.5 Government bonds by country

**Series of yields.** FRED copies of the OECD monthly 10-year yield. They are yields, not prices or total returns. The page of each one is `https://fred.stlouisfed.org/data/` plus the code. All reach October or November 2026. Whether past values are revised is not said on those pages. Cost: free (see section 1).

| Market | Series | First date | Fund listed in the U.S. | Status of the fund |
|---|---|---|---|---|
| Australia | IRLTLT01AUM156N | 1969-07 | AUD (PIMCO Australia Bond Index), about 2011-11 | Closed 2014-10-01 |
| Austria | IRLTLT01ATM156N | 1990-01 | Not found | - |
| Belgium | IRLTLT01BEM156N | 1955-01 | Not found | - |
| Canada | IRLTLT01CAM156N | 1955-01 | CAD (PIMCO Canada Bond Index), about 2011-11 | Closed 2014-10-01 |
| Denmark | IRLTLT01DKM156N | 1987-01 | Not found | - |
| Finland | IRLTLT01FIM156N | 1988-01 | Not found | - |
| France | IRLTLT01FRM156N | 1960-01 | Not found | - |
| Germany | IRLTLT01DEM156N | 1956-05 | BUNL (note on Bund futures, 2011-03); BUND (PIMCO, about 2011-11); GGOV (ProShares, 2012-01) | BUND closed 2014-10-01; BUNL no longer active (one source says 2016-09-20); GGOV on a list of closures, date not found |
| Ireland | IRLTLT01IEM156N | 1970-12 | Not found | - |
| Italy | IRLTLT01ITM156N | 1991-03 | ITLY (note on futures, 2011-03) | Due 2021-03-31; real end not found |
| Japan | IRLTLT01JPM156N | 1989-01 | JGBL (note on futures, 2011-03) | Due 2021-03-31; real end not found |
| Netherlands | IRLTLT01NLM156N | 1959-01 | Not found | - |
| New Zealand | IRLTLT01NZM156N | 1970-01 | Not found | - |
| Norway | IRLTLT01NOM156N | 1985-01 | Not found | - |
| Spain | IRLTLT01ESM156N | 1980-01 | Not found | - |
| Sweden | IRLTLT01SEM156N | 1986-12 | Not found | - |
| Switzerland | IRLTLT01CHM156N | 1955-01 | Not found | - |
| United Kingdom | IRLTLT01GBM156N | 1960-01 | Not found | - |
| United States | DGS10, daily (Federal Reserve) | 1962-01-02 | IEF, 2002-07-22 | Active |

Sources of the closed funds (SR): https://rss.globenewswire.com/news-release/2014/08/15/923564/0/en/PIMCO-Plans-to-Launch-Three-New-ETFs-Will-Close-Four-Others.html (PIMCO closures); https://rss.globenewswire.com/news-release/2011/11/01/923831/0/en/PIMCO-Launches-Australia-Canada-and-German-Bond-Index-ETFs.html (PIMCO start); https://cdn.cboe.com/resources/regulation/circulars/products/036-PowerShares-DB-ETNs_BUNL_BUNT_JGBL_JGBT_ITLY_ITLT.pdf (notes); https://uk.investing.com/etfs/db-german-bund-futures-etn (BUNL); https://finance.yahoo.com/news/proshares-launches-german-government-bond-194135842.html and https://www.etf.com/sections/daily-etf-flows/etf-watch-13-proshares-funds-close (GGOV).

19 markets: 19 with a free yield, 1 with an active fund, 5 more with only closed funds or notes (for Italy and Japan the notes were due in 2021 and no page confirmed the closure). A free total-return index of the bonds of one country was not found.

**Curves of yields without coupons (No. 20)**

| Country | Source | First date | URL |
|---|---|---|---|
| United States | Federal Reserve staff curve, daily. It is revised, and the page says it is not an official release. Built without bills | 1961 | https://www.federalreserve.gov/data/nominal-yield-curve.htm |
| Canada | Bank of Canada, daily, 0.25 to 30 years, published with two weeks of delay | Not found | SR: https://www.bankofcanada.ca/rates/interest-rates/bond-yield-curves/ |
| United Kingdom | Bank of England, daily, files on its page | One source says 1979; not confirmed | SR: https://www.bankofengland.co.uk/statistics/yield-curves |
| Norway | Norges Bank, daily | Not found | SR: https://www.norges-bank.no/en/topics/Statistics/zero-coupon-yields |
| Germany | Bundesbank | Not found | SR: https://www.bundesbank.de/en/statistics/money-and-capital-markets/interest-rates-and-yields/term-structure-of-interest-rates |
| Australia | Reserve Bank, table F17. Older data were removed "for commercial reasons" | 2017-01-03 | SR: https://db.nomics.world/RBA/F17-1 |
| Japan | Ministry of Finance, daily yields by term, 1 to 40 years (benchmark yields, not a curve without coupons) | 1974, by a third party | SR: https://www.firecrawl.dev/alexandria/mof-go-jp |
| New Zealand, Sweden, Switzerland | Not found | - | - |

### 2.6 Commodities

Funds. "Series B" notes replaced the first iPath notes in January 2018, and those were redeemed in June 2023 (2023-06-14 read for aluminium; trading stopped on 2023-06-08 for livestock).

| Market | Fund or note | First date | Last date | Source (URL) |
|---|---|---|---|---|
| Gold | GLD | 2004-11-18 | Active | SR: https://www.ssga.com/us/en/intermediary/etfs/state-street-spdr-gold-shares-gld |
| WTI crude | USO | 2006-04-10 | Active | SR: https://www.sec.gov/Archives/edgar/data/1327068/000119312513080231/d440835d10k.htm |
| Silver | SLV | Trust made 2006-04-21; first trade not found | Active | SR: https://www.sec.gov/Archives/edgar/data/1330568/000119312507063976/d10k.htm |
| Natural gas | UNG | 2007-04-18 | Active | SR: https://www.sec.gov/Archives/edgar/data/1376227/000141057824000105/ung-20231231x10k.htm |
| Gasoline | UGA | 2008-02-26 | Active | SR: same filings of the UNG family |
| Platinum | PPLT; older note PGM (2008-06-24), its end not found | 2010-01-08 | Active | SR: https://etfdb.com/etf/PPLT/ |
| Brent crude | BNO | 2010-06-02 | Active | SR: same filings of the UNG family |
| Corn | CORN | 2010-06-09 | Active | SR: https://www.sec.gov/Archives/edgar/data/1471824/000165495420002485/tct10k2019.htm |
| Soybeans | SOYB | 2011-09-19 | Active | SR: same filing |
| Wheat | WEAT | 2011-09-19 | Active | SR: same filing |
| Sugar | CANE; older closed note SGG (2008-06-24) | 2011-09-19 | Active | SR: same filing |
| Copper | CPER; older closed note JJC (2007-10-23) | 2011-11-15 | Active | SR: https://www.sec.gov/Archives/edgar/data/1479247/000110465920032921/usci-20191231x10k5973f5.htm |
| Nickel | JJN | 2007-10-23 | Closed, June 2023 | iPath table and closure note, below |
| Aluminium | JJU | 2008-06-24 | Closed 2023-06-14 | Same |
| Lead | LD | 2008-06-24 | Closed, June 2023 | Same |
| Tin | JJT | 2008-06-24 | Closed, June 2023 | Same |
| Cocoa | NIB | 2008-06-24 | Closed, June 2023 | Same |
| Coffee | JO | 2008-06-24 | Closed, in the same list of 21 notes by a press article | Same |
| Cotton | BAL | 2008-06-24 | Closed, June 2023 | Same |
| Heating oil | UHN | 2008-04-09 | Closed 2018-09-12 | SR: https://www.sec.gov/Archives/edgar/data/1396877/000114420419015985/tv515909_10k.htm |
| Zinc, soybean oil, soybean meal, gas oil, lean hogs, live cattle, feeder cattle | None found for one commodity alone. Livestock had a joint note, COW (2007-10-23), closed in June 2023 | - | - | - |

- iPath table of first dates, opened: https://www.sec.gov/Archives/edgar/data/0000312070/000119312511201976/dfwp.htm
- iPath closures (SR): https://www.businesswire.com/news/home/20230418005326/en , https://www.wealthmanagement.com/etfs/barclays-to-shut-21-etns-a-year-after-staggering-note-blunder , https://www.etf.com/sections/daily-etf-watch/ipath-etn-redemptions-death-knell-wrapper
- A note (ETN) is a debt of a bank, not a fund.

**Spot prices**

| Source | What it has | First date | How often, delay, revisions | Cost and licence | Source (URL) |
|---|---|---|---|---|---|
| World Bank "Pink Sheet" | Aluminium, copper, nickel, zinc, lead, tin, Brent, WTI, U.S. natural gas, gold, silver, platinum, maize (corn), soybeans, soybean meal, soybean oil, wheat, cotton, coffee, cocoa, sugar. Also beef, which is imported meat and not live cattle | 1960 (SR) | Monthly, near the second business day of the next month (SR). Definitions of several series changed over the years. Revisions: not said | Free, CC BY | https://www.worldbank.org/en/research/commodity-markets ; names: https://thedocs.worldbank.org/en/doc/395981516914586689-0050022018/related/CMO38Pink38Sheet38June382014.txt |
| IMF, on FRED | Nickel and swine were opened; the rest was not | 1992-01 (both) | Monthly | Free; see FRED | https://fred.stlouisfed.org/data/PPORKUSDM and https://fred.stlouisfed.org/data/PNICKUSDM |
| EIA, on FRED | WTI; Brent; heating oil (New York); gasoline (New York, conventional, not RBOB); natural gas (Henry Hub) | 1986-01-02; 1987-05-20; 1986-06-02; 1986-06-02; 1997-01-07 | Daily | Free; see FRED | `https://fred.stlouisfed.org/data/` + DCOILWTICO, DCOILBRENTEU, DHOILNYH, DGASNYH, DHHNGSP |

- Live cattle, feeder cattle and gas oil: no free spot series was found.
- **The gold series of the World Bank is an average of daily prices**, so its monthly value is not the price of the last day. The page does not say it for each of the others.

**Futures**

| Source | What it has | First date | Includes dead contracts | Cost and licence | Source (URL) |
|---|---|---|---|---|---|
| Free history of the first and second contracts | Not found. A forum speaks of an old free set (CHRIS, on Quandl, today Nasdaq Data Link); whether it still exists was not confirmed | - | - | - | SR: https://nexusfi.com/d/data-providers/nasdaq-data-link/ |
| Norgate Data | About 100 futures markets of 11 exchanges, "selective" | Not found | Not said for futures | Paid; personal use by individuals only; the licence limits the use of public AI services with the data | SR: https://norgatedata.com/futurespackage.php and https://norgatedata.com/subscribe/eula.php |
| CME continuous series | Futures of CME | Not found | Not said | Paid licence | SR: https://www.cmegroup.com/market-data/browse-data/catalog/cme-group-continuous-price-series.html |

### 2.7 Real estate of single countries

| Market | Fund or series | First date | Last date | Source (URL) |
|---|---|---|---|---|
| United States | IYR (also ICF and VNQ, see 2.2) | 2000-06-12 | Active | SR: https://www.etfrc.com/IYR |
| Australia, Belgium, France, Germany, Hong Kong, Italy, Japan, Netherlands, Singapore, Sweden, Switzerland, United Kingdom (12) | **No fund of one country found** | - | - | - |
| Regions only, closed | WPS (developed), IFEU (Europe), IFAS (Asia), IFNA (North America), all iShares | Not looked at | 2024-08-12; 2020-08-17; 2015-08-21; 2015-08-21 | https://www.ishares.com/us/products/280769/DEFA |

The FTSE EPRA Nareit country indexes are the series of the study. The page of EPRA says that index data are "only available to EPRA full members": https://epra.com/indexes/index-data

### 2.8 Currencies

| Market | Fund in the U.S. | First date | Status | Spot series (Federal Reserve, on FRED), daily | First date |
|---|---|---|---|---|---|
| Euro | FXE | 2005-12-09 (SR: https://www.aaii.com/etf/ticker/FXE) | Active | DEXUSEU | 1999-01-04 |
| German mark, before the euro | - | - | - | EXGEUS, monthly | 1971-01 to 2001-12 |
| Canadian dollar | FXC | 2006-06-21 (SR: https://www.aaii.com/etf/ticker/FXC) | Active | DEXCAUS | 1971-01-04 |
| Australian dollar | FXA | 2006-06-26 (SR: https://www.sec.gov/Archives/edgar/data/1353614/000156459023002359/fxa-10k_20221231.htm) | Active | DEXUSAL | 1971-01-04 (SR) |
| Pound | FXB | 2006-06-26 (SR: https://www.sec.gov/Archives/edgar/data/1353611/000089706907000168/cmw2535.htm) | Active | DEXUSUK | 1971-01-04 (SR) |
| Swiss franc | FXF | 2006-06-26 (SR: https://www.sec.gov/Archives/edgar/data/1353615/000119312526083569/fxf-20251231.htm) | Active | DEXSZUS | 1971-01-04 |
| Yen | FXY | 2007-02-13 (SR: https://www.sec.gov/Archives/edgar/data/1353613/000095017024019051/fxy-20231231.htm) | Active | DEXJPUS | 1971-01-04 |
| Swedish krona | FXS | June 2006, day not found | **Closed in early 2020**; exact last day not found (SR: https://capedge.com/company/1353616/FXS) | DEXSDUS | 1971-01-04 (SR) |
| New Zealand dollar | BNZ (WisdomTree) | Not found | **Became another market on 2011-10-25**: a debt fund of Australia and New Zealand, AUNZ (SR: https://www.businesswire.com/news/home/20111025005312/en/WisdomTree-Australia-Zealand-Debt-Fund-AUNZ-Trading). WisdomTree later closed funds; the end of AUNZ was not found | DEXUSNZ | 1971-01-04 |
| Norwegian krone | Not found | - | - | DEXNOUS | 1971-01-04 (SR) |
| U.S. dollar | Cash or bills; also UUP, a fund on a dollar index, 2007-02-20 (SR: https://www.invesco.com/us/financial-products/etfs/product-detail?ticker=UUP) | - | Active | Base of the pairs | - |

- Spot pages: `https://fred.stlouisfed.org/data/` + the code. The four marked SR come from https://alfred.stlouisfed.org/release?rid=17 and nearby lists.
- The H.10 table of the Federal Reserve also has 24 countries with no FRED in between: https://www.federalreserve.gov/releases/h10/hist/ . The BIS has about 190 economies (SR: https://data.bis.org/topics/XRU).
- Forward prices of currencies: no free source found.
- A joint fund, DBV (G10 Currency Harvest), was on a list of closures with last trade 2023-03-30 (SR: https://www.etf.com/sections/daily-etf-watch/invesco-close-26-etfs-shakeup-its-listings).

### 2.9 Signals that are not prices

| Signal | Free source | First date | How often and how late | Revised? | Source (URL) |
|---|---|---|---|---|---|
| Earnings of the S&P 500, last four quarters | Shiller, `ie_data.xls` | 1871-01 | Monthly numbers made by a straight line between quarters since 1926. **The publication date of each quarter is not there**, so a monthly value uses a later quarter. Date of the last update: not on the page | Not point-in-time, by the way it is built | https://shillerdata.com/ |
| Earnings as published, with dates | Not found for free. Copies of a sheet of S&P exist on other sites; the official page was not found | - | - | - | SR: https://docs.google.com/spreadsheets/d/1aDliXrnu5nYfmJ_Prb045aJfDGOL0yLi/edit |
| Price of the S&P 500, average of the month | Shiller | 1871-01 | It is the average of the daily closes of the month | - | https://shillerdata.com/ |
| 3-month bill, daily | DTB3 (discount basis) | 1954-01-04 | Daily | Not said | https://fred.stlouisfed.org/data/DTB3 |
| 3-month bill, monthly | TB3MS | 1934-01 | Monthly | Not said | https://fred.stlouisfed.org/data/TB3MS |
| 3-month constant maturity, already used by the lab | DGS3MO | 1981-09-01 | Daily | Not said | https://fred.stlouisfed.org/data/DGS3MO |
| 1-year and 10-year U.S. yields | DGS1, DGS10 | 1962-01-02 both | Daily | Not said | https://fred.stlouisfed.org/data/DGS1 and https://fred.stlouisfed.org/data/DGS10 |
| Forecast of inflation, 10 years | Survey of Professional Forecasters, `Inflation.xlsx` | First survey 1991:Q4 | Every quarter | A survey is a record of its date. The page does not speak of revisions | https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/inflation-forecasts |
| Forecast of inflation before 1991 | Same page, `Additional-CPIE10.xlsx`, "from other sources" | Not found | - | - | Same page |
| Daily return of U.S. stocks | French library | 1926-07-01 for the daily industry files; the start of the daily market file was not read | Daily, about two months late on the day of reading | Yes, rewritten | https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html |
| Book-to-market of a country index | **Not found for free as a monthly history.** The French library sorts the stocks of each country by it (since 1975 or later, once a year, in December) and the reader did not find the ratio of the whole country. MSCI sells its data by licence | - | - | - | https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/int_country_port_formed.html |
| Consumer prices, 10 countries | OECD, see below | See below | Monthly; Australia and New Zealand every quarter | The FRED copies show the last version. ALFRED keeps old versions of FRED series; not checked for these | See below |
| Short interest rates, 10 countries | OECD, see below | See below | Monthly | Not said | See below |
| Correlation implied by options | Cboe, COR indexes, published since July 2021. Older history and a free file: not confirmed | - | Daily | - | SR: https://ir.cboe.com/news/news-details/2021/Cboe-Announces-Launch-of-New-Cboe-3-Month-Implied-Correlation-Index-07-01-2021/default.aspx |
| Prices of options on the index and its stocks | OptionMetrics IvyDB US. **Paid**, price on request, or by a university | 1996-01 | Once a year at universities | - | SR: https://optionmetrics.com/united-states/ and https://libguides.princeton.edu/econ-finance/options |

**Consumer prices and short rates by country** (pages `https://fred.stlouisfed.org/data/` + the code)

| Country | Consumer prices | First date | Last date of the FRED copy | 3-month rate | First date |
|---|---|---|---|---|---|
| Australia | AUSCPIALLQINMEI (quarterly) | 1948-07 | 2025-01 | IR3TIB01AUM156N | 1968-01 |
| Canada | CANCPIALLMINMEI | 1914-01 | 2025-03 | IR3TIB01CAM156N | 1956-01 |
| Germany | DEUCPIALLMINMEI | 1955-01 | 2025-03 | IR3TIB01DEM156N | 1960-01 |
| Japan | JPNCPIALLMINMEI | 1955-01 | **2021-06** | IR3TIB01JPM156N (overnight rate IRSTCI01JPM156N: 1985-07) | **2002-04** |
| New Zealand | NZLCPIALLQINMEI (quarterly) | 1914-04 | 2025-01 | IR3TIB01NZM156N | 1973-12 |
| Norway | NORCPIALLMINMEI | 1955-01 | 2025-04 | IR3TIB01NOM156N | 1979-01 |
| Sweden | SWECPIALLMINMEI | 1955-01 | 2025-03 | IR3TIB01SEM156N | 1982-01 |
| Switzerland | CHECPIALLMINMEI | 1955-01 | 2025-04 | IR3TIB01CHM156N (overnight rate IRSTCI01CHM156N: 1972-01) | **1999-07** |
| United Kingdom | GBRCPIALLMINMEI | 1955-01 | 2025-03 | IR3TIB01GBM156N (stops at 2026-01) | 1957-01 |
| United States | CPIAUCNS (not a copy of the OECD) | 1913-01 | 2026-11 | IR3TIB01USM156N | 1964-06 |

**The FRED copies of the consumer prices of the other nine countries stopped in 2025 (Japan in 2021).** The OECD still publishes them in its own site (SR: https://www.oecd.org/en/data/insights/data-explainers/2024/07/consumer-price-indices-frequently-asked-questions-faqs.html), which was not opened.

**Last date on the site of the OECD: not confirmed, country by country.** The page of the indicator answered with an error (403). The release of 3 December 2026 covers October 2026 for 36 OECD countries, and the results name only Japan among the other nine (SR: https://www.oecd.org/en/data/insights/statistical-releases/2026/12/consumer-prices-oecd-updated-3-december-2026.html). For Norway, Sweden, Switzerland, the United Kingdom, Canada, Germany, Australia and New Zealand: not confirmed.

### 2.10 Broad funds of a class (No. 8)

All from search results (SR); no page of an issuer was opened. "Oldest" means the oldest found: no source with the full list of funds was read.

| Market | Fund or series | Index | First date | Last date | Includes what disappeared | Cost and licence | Source (URL) |
|---|---|---|---|---|---|---|---|
| Emerging stocks, broad | EEM, iShares MSCI Emerging Markets | MSCI Emerging Markets (Net) | 2003-04-07 | Active | Not found | Price source | SR: https://www.blackrock.com/us/individual/products/239637/ishares-msci-emerging-markets-etf |
| Emerging stocks, older and closed | ADRE, BLDRS Emerging Markets 50 ADR (about 50 receipts, not broad) | S&P or BNY Mellon index of 50 emerging receipts; the name differs between sources | 2002-11-13 | Closed; last close 2023-03-30 | Not found | Price source | SR: https://finance.yahoo.com/quote/adre/ and https://www.fool.com/quote/nasdaq/adre/ |
| World government bonds, outside the U.S. | BWX, SPDR Bloomberg International Treasury Bond | Bloomberg Global Treasury ex-US Capped: government bonds, investment grade, fixed rate, in local currency | 2007-10-02 | Active | Not found | Price source | SR: https://www.ssga.com/us/en/intermediary/etfs/spdr-bloomberg-international-treasury-bond-etf-bwx |
| World real estate companies, outside the U.S. | RWX, SPDR Dow Jones International Real Estate | Dow Jones Global ex-U.S. Select Real Estate Securities | 2006-12-15 (another site: 2006-12-14) | Active | Not found | Price source | SR: https://www.ssga.com/us/en/individual/etfs/state-street-spdr-dow-jones-international-real-estate-etf-rwx |
| World real estate companies, with the U.S. | RWO, SPDR Dow Jones Global Real Estate | Not found | 2008-05-07 | Active | Not found | Price source | SR: https://double.finance/p/stock/RWO/VNQ |

- **Currency hedge of BWX: not confirmed.** The index holds bonds in local currency, which suggests no hedge, but no text that says it was found.
- One result says that government bonds are not all of what BWX holds.
- World government bonds of all countries with the U.S.: no fund found.
- Next by date: VWO, 2005-03-04 (SR: https://etfdb.com/etfs/region/emerging-markets/); IGOV, 2009-01-21 (SR: https://www.ishares.com/us/products/239830/ishares-international-treasury-bond-etf); REET, 2014-07-08 (SR: https://etfdb.com/etfs/sector/real-estate/).

## 3. By idea

"Markets with data" counts active funds first. Closed funds and series that cannot be bought are written apart. The sum of months is for whoever asked for this file.

### No. 1, idea 2-1
- **Markets with data / markets:** as funds, not known out of 20. As an index, the French library covers the same exchanges since July 1926, but in 17 or 30 groups and not in these 20.
- **At least half:** cannot be said. The list of the 20 groups was not found. The nine oldest sector funds plus XLRE, XLC and IYZ are wider than the 20 groups.
- **Signal data:** the same prices.
- **Missing:** the list of the 20 groups; a table that matches them with the French groups or with funds; a search of funds narrower than a sector.
- **Starts last:** not known.

### No. 2, idea 2-2
- **Markets with data / markets:** as an index, 10 / 10 (French library, 10 groups, since July 1926). As funds, 9 / 10 have a fund of similar name, by my own reading of the names: non-durables XLP, manufacturing XLI, energy XLE, technology XLK, telecommunications IYZ, shops XLY, health XLV, utilities XLU, other XLF. Durable goods: none found. They are similar, not the same groups.
- **At least half:** yes in both.
- **Signal data:** the same prices.
- **Missing:** a fund of durable goods. The past of the French library is rewritten.
- **Starts last:** telecommunications, IYZ, 2000-05-22.

### No. 3, idea 2-3
- **Markets with data / markets:** 11 / 11 sector funds. The filter uses the S&P 500 (SPY, 1993-01-22).
- **At least half:** yes. Nine since 1998-12-16.
- **Signal data:** the same prices.
- **Missing:** nothing found missing. How the content of the older funds changed when XLRE and XLC were born was not looked at.
- **Starts last:** communication, XLC, 2018-06-18 (before it, real estate, XLRE, 2015-10-07).

### No. 4, idea 2-4
- **Markets with data / markets:** 5 / 5 (SPY, EFA, IEF, GSG, IYR).
- **At least half:** yes.
- **Signal data:** the same prices.
- **Missing:** a fund on the NAREIT index itself was not looked for; IYR follows a Dow Jones index.
- **Starts last:** commodities, GSG, 2006-07-10.

### No. 5, idea 2-7
- **Markets with data / markets:** 18 / 18, if the 18 countries are those that MSCI dates from 1969-12-31 (section 2.4). The study's own table was not opened.
- **At least half:** yes. 16 countries start in 1996 or before (15 funds of 1996-03-12, and the United States).
- **Signal data:** the same prices.
- **Missing:** nothing found missing for the 18. Before the funds, the MSCI history is by licence.
- **Starts last:** Denmark, EDEN, 2012-01-25 (before it, Norway, NORW, 2010-11-09).

### No. 6, idea 6-12
- **Markets with data / markets:** 1 / 1 (SPY, 1993-01-22).
- **At least half:** yes.
- **Signal data:** earnings and monthly average price, Shiller, 1871; bill yield, DTB3 daily since 1954-01-04. They reach back before January 1962, where the threshold starts.
- **Missing:** earnings with their publication date. In Shiller the months are a straight line between quarters. The rule takes earnings "one month old", and the real delay was not found.
- **Starts last:** the fund, 1993.

### No. 7, idea 1-2
- **Markets with data / markets:** **52 / 95** with an active fund: 23 of 24 developed stock markets, 16 of 16 emerging, 1 of 19 government bonds, 11 of 23 commodities, 1 of 13 real estate.
- **At least half:** yes for the 95 together. No for bonds, commodities and real estate, each one taken alone.
- **With closed funds too:** 66 / 95. The 14 more are Portugal, five bond markets (Australia, Canada, Germany, Italy, Japan) and eight commodities (aluminium, cocoa, coffee, cotton, heating oil, lead, nickel, tin).
- **Never found (29):** 13 bond markets, 12 real estate markets, and lean hogs, live cattle, soybean oil and zinc.
- **Signal data:** a price index for stocks and real estate, an excess-return index for commodities, a total-return index for bonds. The study uses MSCI, Thomson Financial, DJ-UBS and FTSE/EPRA. No free full history of them was found. Yields of 19 / 19 bond markets are free. Bills: DTB3 or DGS3MO.
- **Starts last:** Denmark and Finland, 2012-01-25.

### No. 8, idea 1-4
- **Markets, half, missing and last start:** as No. 7: 52 / 95, yes.
- **Signal data:** as No. 7, and the broad index of each class. Broad funds seen here: EFA (2001-08-14) and GSG (2006-07-10). Added later (2.10, search results only): EEM (2003-04-07), BWX (2007-10-02, government bonds outside the U.S.) and RWX (2006-12-15, real estate outside the U.S.). **The broad signal of the five classes starts last with BWX, 2007-10-02.**
- **To know:** the rule takes the top half inside each class, and two classes (bonds and real estate) have one active fund each. It chooses among markets whose funds closed (14 of the 66).

### No. 9, idea 1-5
- **Markets, half, missing and last start:** as No. 7: 52 / 95, yes.
- **Signal data:** the same prices.
- **To know:** it ranks all the markets together, and 14 of the 66 with a fund at some time have only closed ones.

### No. 10, idea 1-15
- **Markets, half, missing and last start:** as No. 7: 52 / 95, yes.
- **Signal data:** the same prices.
- **To know:** as No. 8, half of a class with one fund.

### No. 11, idea 2-6
- **Markets with data / markets:** **45 countries** with an active fund were found, out of 70: 23 developed, the 16 emerging of No. 7, and Vietnam, Argentina, Qatar, the United Arab Emirates, Saudi Arabia and Kuwait. The list of the 70 was not found, so it is not checked that the 45 are all in it.
- **At least half:** yes, if the 45 are among the 70. 44 of them have ten years or more up to 2025-11-30; Kuwait does not.
- **Closed ones found:** Russia (two funds), Egypt, Nigeria, Pakistan and Portugal.
- **Signal data:** the same prices.
- **Missing:** the list of the 70 countries. Other small countries (for example of Europe, Africa or the Middle East) were not searched one by one. One joint fund of frontier markets, FM, closed on 2025-01-06.
- **Starts last:** Kuwait, KWT, 2020-09-01 (before it, Saudi Arabia, KSA, 2015-09-16).

### No. 12, idea 6-1
- **Markets with data / markets:** prices, 17 / 18 with an active fund. Portugal has only a closed one (2013-11-12 to 2024-02-16).
- **At least half:** yes for prices. **For the signal, 0 / 18.**
- **Signal data:** the book-to-market ratio of the country index. No free monthly history was found. MSCI has it by licence. The French library gives baskets sorted by the ratio inside each country, once a year.
- **Missing:** the signal.
- **Starts last:** Denmark, 2012-01-25 (Portugal, 2013-11-12, if the closed fund is used).

### No. 13, idea 6-2
- **Markets with data / markets:** 7 / 10 that can be held: six active funds (euro, Australian and Canadian dollars, pound, yen, Swiss franc) and the U.S. dollar as cash. The Swedish fund closed, the New Zealand one became another market, and no Norwegian one was found.
- **At least half:** yes. Spot rates, consumer prices and short rates: 10 / 10.
- **Signal data:** spot since 1971-01-04 (mark until 2001, then the euro since 1999). Consumer prices since 1955 or before. Australia and New Zealand every quarter. The FRED copies stopped in 2025 (Japan, 2021), so the OECD's own site is needed; its last date for each country is not confirmed (2.9). No publication dates and no point-in-time version were found.
- **Missing:** forwards. The Swiss 3-month rate starts in 1999-07 and the Japanese one in 2002-04; overnight rates start in 1972 and 1985.
- **Starts last:** the yen fund, FXY, 2007-02-13.

### No. 14, idea 6-3
- **Markets with data / markets:** 1 / 10 with an active fund (United States). Closed ones: Germany, Canada, Australia, Japan.
- **At least half:** **no** with funds. Yields, 10 / 10.
- **Signal data:** the 10-year yields, monthly (daily for the United States), free. The last of the ten to start is Japan, 1989-01.
- **Missing:** prices or total returns of the bonds of nine countries. A price made from yields would be synthetic.
- **Starts last:** the only fund, IEF, 2002-07-22.

### No. 15, idea 6-4
- **Markets with data / markets:** 12 / 27 with an active fund: copper, Brent, corn, soybeans, wheat, WTI, gasoline, natural gas, gold, silver, sugar, platinum.
- **At least half:** **no** (14 are needed). With closed notes and funds too, 20 / 27: aluminium, nickel, lead, tin, heating oil, cotton, coffee and cocoa are the other eight.
- **Never found (7):** zinc, gas oil, live cattle, feeder cattle, lean hogs, soybean meal, soybean oil.
- **Signal data:** free spot prices for 24 / 27, counting two that are close and not the same: swine for lean hogs, and conventional gasoline for RBOB. 21 are from the World Bank, monthly, since 1960. None for live cattle, feeder cattle and gas oil.
- **Missing:** a free history of the futures.
- **Starts last:** copper, CPER, 2011-11-15.

### No. 16, idea 1-8
- **Markets with data / markets:** 0 / 67 as free futures. The study's list was not opened, so funds were not matched one by one.
- **At least half:** no with futures.
- **Signal data:** the same prices.
- **What exists by kind:** country stock funds (2.3), free bond yields (2.5), spot currencies since 1971 (2.8), monthly spot prices of commodities (2.6). Paid: Norgate, about 100 futures markets.
- **Missing:** free futures, their dead contracts, and the first year of the paid ones.
- **Starts last:** not known.

### No. 17, idea 1-9
- **Markets with data / markets:** 2 / 69 for sure: U.S. stocks (SPY, 1993) and the U.S. 10-year bond (IEF, 2002). The other 67 as in No. 16.
- **At least half:** no with futures.
- **Signal data and missing:** as No. 16.
- **Starts last:** of the two parts found, IEF, 2002-07-22.

### No. 18, idea 4-7
- **Markets with data / markets:** 0 / 56 as free futures. The list was not opened.
- **At least half:** no with futures.
- **Signal data:** daily prices are needed (one and five years). The free spot prices of most commodities are monthly, and so are the OECD yields.
- **Missing:** daily futures. Paid sources as in No. 16.
- **Starts last:** not known.

### No. 19, idea 5-1
- **Markets with data / markets:** spot prices, 10 / 20 for sure (the ten of No. 13). The names of the 20 were not looked up; the Federal Reserve table has 24 countries and the BIS about 190 economies.
- **At least half:** yes for spot, just at half with what was checked. As active funds, 7 / 20 for sure.
- **Signal data:** one-month forwards: no free source found. Short rates of the ten are free and monthly (2.9).
- **Missing:** forwards, and the list. Of the currencies replaced by the euro, only the mark was looked at.
- **Starts last:** the euro, 1999 (with the mark before it).

### No. 20, idea 5-2
- **Markets with data / markets:** 10-year yields, 10 / 10. Yields without coupons of 9 and 10 years: a free page of a central bank or ministry for 7 / 10 (United States, Canada, United Kingdom, Norway, Germany, Australia, and Japan with benchmark yields). The first date is known for three.
- **At least half:** yes for the yields. No for active funds (1 / 10).
- **Signal data:** the same curves, and the 3-month rates (2.9).
- **Missing:** curves for New Zealand, Sweden and Switzerland; first dates of several; bond futures.
- **Starts last:** Australia, 2017-01-03, because older data were removed.

### No. 21, idea 5-3
- **Markets with data / markets:** 13 / 13 as country funds (2.3). 0 / 13 for the futures that make the signal.
- **At least half:** yes for the markets, no for the signal.
- **Signal data:** price of the nearest future of each index: no free history found.
- **Missing:** the signal.
- **Starts last:** Norway, NORW, 2010-11-09.

### No. 22, idea 5-4
- **Markets with data / markets:** 0 / 24 for the first and second futures.
- **At least half:** no.
- **Signal data:** it needs two contracts of each commodity. Spot prices do not give it.
- **Missing:** free futures. The list was not opened.
- **Starts last:** not known.

### No. 23, idea 5-5
- **Markets with data / markets:** 1 / 1. Yields since 1962-01-02; fund IEF since 2002-07-22.
- **At least half:** yes.
- **Signal data:** DGS10 and DGS1, daily, since 1962-01-02.
- **Missing:** a ready free total-return index of the 10-year bond was not found; the study builds it from yields.
- **Starts last:** DGS3MO, 1981-09-01 (DTB3 has 3-month bills since 1954).

### No. 24, idea 5-6
- **Markets with data / markets:** 1 / 1, as No. 23.
- **At least half:** yes.
- **Signal data:** the same yields, daily.
- **Missing and last start:** as No. 23.

### No. 25, idea 5-7
- **Markets with data / markets:** 1 / 1, as No. 23.
- **At least half:** yes.
- **Signal data:** daily U.S. stocks, French library (rewritten when updated), and the yields.
- **Missing and last start:** as No. 23.

### No. 26, idea 5-8
- **Markets with data / markets:** spot and short rates, 9 / 9. Active funds, 6 / 9.
- **At least half:** yes.
- **Signal data:** 3-month rates, monthly. The rule can use the interest rate or the forward; only the first was found free.
- **Missing:** forwards; short funds or futures were not looked for.
- **Starts last:** the Japanese 3-month rate, 2002-04 (overnight, 1985-07); Swiss, 1999-07 (overnight, 1972-01).

### No. 27, idea 5-9
- **Markets with data / markets:** as No. 26: 9 / 9 spot and rates, 6 / 9 active funds.
- **At least half:** yes.
- **Signal data:** the same rates and that of the dollar (1964-06).
- **Missing:** as No. 26. UUP is a fund on the dollar, and its index is not nine equal parts.
- **Starts last:** as No. 26.

### No. 28, idea 6-9
- **Markets with data / markets:** 1 / 1 (SPY, 1993-01-22; Shiller's index since 1871-01).
- **At least half:** yes.
- **Signal data:** ten years of real earnings and the real price, Shiller, since 1871. The price is the average of the month. Not point-in-time.
- **Missing:** publication dates of the earnings. Cost of borrowing: not looked for.
- **Starts last:** the fund, 1993.

### No. 29, idea 6-10
- **Markets with data / markets:** 1 / 1, as No. 28.
- **At least half:** yes.
- **Signal data:** as No. 28, and a return above cash: TB3MS since 1934-01.
- **Missing and last start:** as No. 28.

### No. 30, idea 6-11
- **Markets with data / markets:** 1 / 1 (DGS10, 1962-01-02; IEF, 2002-07-22).
- **At least half:** yes.
- **Signal data:** 10-year forecast of inflation, Survey of Professional Forecasters, every quarter since 1991:Q4.
- **Missing:** the first date of the file with older surveys; the estimate used before the surveys. With 60 years of window, the years before 1991 depend on them.
- **Starts last:** the fund, 2002.

### No. 31, idea 8-5
- **Markets with data / markets:** 1 / 1 (SPY).
- **At least half:** yes for the market. The signal has no free source with its history.
- **Signal data:** options on the index and on each stock: OptionMetrics, since January 1996, paid. Cboe publishes an implied correlation since July 2021; its method was not compared with that of the study.
- **Missing:** the options, the intraday prices, and the members and weights of the index at each date with the companies that left.
- **Starts last:** the signal.

## 4. Closed funds found

| Market | Fund | First date | Last date | Source (URL) |
|---|---|---|---|---|
| Australia, France, Germany, Hong Kong, Italy, Japan, South Africa, United Kingdom, United States | CountryBaskets, nine funds | March 1996 | Early 1997; final payments of eight of them on 1997-03-14 and 1997-03-21 | SR: https://www.americanbanker.com/news/deutsche-bank-to-liquidate-fledgling-country-index-fund and https://www.govinfo.gov/content/pkg/FR-1998-10-01/html/98-26278.htm |
| Portugal | PGAL | 2013-11-12 | 2024-02-16 | See 2.3 |
| Pakistan | PAK | 2015-04-22 | 2024-02-16 | SR: https://etfdb.com/etf/pak and https://www.prnewswire.com/news-releases/global-x-etfs-to-liquidate-19-etfs-302039841.html |
| Nigeria | NGE | 2013 (day not found) | About 2023-07-28 | SR: https://prnewswire.com/news-releases/global-x-etfs-to-liquidate-msci-nigeria-etf-nge-301858690.html |
| Egypt | EGPT | Not found | 2024-03-21 | SR: https://vaneck.com/funds/EGPT.aspx |
| Russia | RSX | 2007-04-24 | Stopped 2022-03-04; delisted 2023-01-12 | SR: https://www.vaneck.com/us/en/blogs/investment-outlook/rsx-rsxj-liquidation-faq/ |
| Russia | ERUS | 2010-11-09 | Last trade 2022-03-03 | SR: https://blackrock.com/us/individual/products/239677/ishares-msci-russia-capped-etf |
| Colombia (second fund) | ICOL | Not looked at | 2022-08-22 | https://www.ishares.com/us/products/280769/DEFA |
| China (second fund) | FCHI | Not looked at | 2015-08-21 | Same |
| Argentina (second fund) | AGT | Not looked at | 2022-08-22 | Same |
| Frontier markets | FM | Not looked at | 2025-01-06 | Same |
| Real estate by region | WPS, IFEU, IFAS, IFNA | Not looked at | See 2.7 | Same |
| Bonds: Germany, Canada, Australia, Italy, Japan | BUND, CAD, AUD, BUNL, GGOV, ITLY, JGBL | 2011 to 2012 | See 2.5 | See 2.5 |
| Commodities | JJN, JJU, LD, JJT, NIB, JO, BAL, COW, SGG, JJC, UHN, GSP | See 2.6 | See 2.6 | See 2.6 |
| Gold and silver by futures | DGL, DBS | Not looked at | DGL about 2023-03-10; DBS, March 2023 | SR: https://capedge.com/filing/1367306/0001193125-23-013243/8K and the ETF.com list of 2.8 |
| Swedish krona | FXS | June 2006 | Early 2020 | See 2.8 |
| Currencies, joint | DBV | Not found | 2023-03-30 | See 2.8 |

Funds of small companies, with currency hedge or of one sector inside a country were left out of this table; several are in the list of iShares.

## 5. Not found

- The list of the 20 groups of No. 1 and of the 70 countries of No. 11. The lists of No. 5, 16, 18, 19 and 22 were not looked up in the studies.
- An active U.S. fund for: Portugal; 18 of the 19 bond markets; 12 of the 13 real estate markets; aluminium, nickel, lead, tin, zinc, heating oil, gas oil, cotton, coffee, cocoa, soybean meal, soybean oil, lean hogs, live cattle, feeder cattle; the Swedish, Norwegian and New Zealand currencies.
- A free monthly history of the book-to-market ratio of country indexes.
- A free history of futures (first and second contracts), of currency forwards, and of the FTSE EPRA and DJ-UBS indexes by market.
- A free total-return index of the government bonds of each country.
- Earnings of the S&P 500 with the date on which each figure was published.
- First dates of: the curves of Canada, Norway and Germany; the older inflation surveys; EGPT; NGE; BNZ; the first trade of SLV; the day of FXS.
- Last dates of: GSP, INP, GGOV, ITLY, JGBL, PGM; the exact last day of FXS.
- Free spot prices of live cattle, feeder cattle and gas oil.
- Whether FRED, OECD and World Bank series are revised, series by series.
- The full terms of Tiingo, and whether it keeps the prices of the closed funds of section 4.

## 6. Results or prices seen by accident, and data sections of studies that were opened

**Data sections opened**
- Study of No. 7 to 10 (Clare and others, 2012): section 2, "Data", for the list of the 95 markets. The sheet does not have the list.

**Results seen**
1. **Same study, No. 7 to 10. My mistake:** I printed more lines than the data section and read the start of section 3.1. It had, for the five broad classes and their equal basket, the kind of figures "compound return", "ratio of return to risk" and "largest fall", and sentences that compare them. It is the part of the idea 1-1, which waits. No figure of the four finalists (sections 3.2, 3.4, 3.5 and 4) was seen.
2. **No. 1 (idea 2-1):** the summary of a search for the list of the 20 groups said in words how the result of the study came out, and that a later study argued with it. No figure. The query named the authors, which made this more likely.
3. **India, search result:** one sentence that compares two India funds, in words.
4. **Portugal and Egypt, search results:** two headlines with words about the direction of a fund.

**Prices, yields or values seen, all in search results**
- Global X pages of Norway, Greece, Colombia and Argentina: price of the fund, and for some the change of the day, in the title of the result.
- A page of the Portugal fund: price of the fund.
- Egypt fund: last price and final payment.
- A joint agriculture note of iPath (JJA): final payment.
- USO: price of the first day.
- Norway fund (ENOR): one yield of the fund.
- FRED, Australian dollar: the rate of one day.
- Survey of Professional Forecasters: one forecast of inflation and the change of another.
- Broad funds of 2.10: EEM, price of the fund and its size; BWX, weights and size of the fund; ADRE, its last closing price.
- Releases of the OECD: one rate of change of energy prices (Japan), a level passed by the energy prices of four countries, and counts of countries where inflation went up or down.
