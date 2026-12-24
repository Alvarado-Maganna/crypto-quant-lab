# Phase 8 sealed list

Sealed on 2026-12-23 with protocol v2.0, before any Phase 8 price was downloaded. One hypothesis. Nothing else runs on
real data in this phase, and the empty second place is not filled.

## E1. Trend in seven markets

**Statement.** A simple trend rule close to published ones, with a volatility cap, long only and without debt, beats holding the same basket of seven markets at
equal risk (protocol 13, PF7), net of costs.

**Why it could pay.** People react late to news and then follow each other, so moves can last for months. Those who sell
winners early and those who arrive late pay for it. The price of the rule is long periods behind the basket when markets
rise without pause.

**Rule (one variant).**

1. **When.** At the last close of month m, for the whole of month m + 1. Trades at the open of its first trading day.
2. **Signal.** For each market, its total return from the last close of month m - 12 to the last close of month m, compounded. If
   it is above the compounded cash return (protocol 13, PF3) of the same days, the market is held. If not, its share stays in cash.
3. **Base weights.** 1/7 for each market held. The rest is cash. No shorts and no leverage.
4. **Volatility cap.** Take the base weights just decided and hold them constant over every trading day of months m - 2, m - 1 and
   m. The standard deviation (ddof 0) of the daily, close-to-close excess returns of that portfolio, times the square root of 252, is s. All weights
   are multiplied by min(1, 10 % / s); if s is 0, the factor is 1.
5. **Inside the month** the weights drift. At the next monthly open the account returns to its new target (PF4) and pays for the
   difference (PF5).
6. **Alarm.** A drawdown of 30 % from the peak of the full account is reported with the first date of each episode
   (PF10). It does not stop the backtest.

The study of the bar kept weights constant inside the month, used months of 21 days, and took as signal the sum of the logarithms of
1 + the daily excess returns. The rule above is the one that counts.

**Markets.** One broad fund per class, chosen for its class and its length of history, never for its past return.

| Class | Fund |
|---|---|
| U.S. stocks | SPY |
| Developed markets outside the U.S. | EFA |
| Emerging markets | EEM |
| U.S. real estate | VNQ |
| U.S. Treasuries, 7-10 years | IEF |
| Gold | GLD |
| Commodities | DBC |

**Window.** The first graded month g is the earliest month such that each of the seven funds has a close on the last trading day of
month g - 13 (about March 2007, to be confirmed by the audit). The last graded month is November 2025.

**Later window** (protocol 13, PF0): January 2013 to November 2025. It starts after Moskowitz, Ooi and Pedersen (2012) and after the
data of Faber's 2013 update. The whole window contains the fall of 2008, where a similar rule was already known to have
done well. The later window is not unseen either: several rows of the table below and the evidence against E1 cover parts of it.
It only leaves out the years of data of the main studies, which for PF0 are these two. The later update of Faber's rule in row 1 of
that table is not taken as a main study: a summary says that its data reach 2016, and a window from 2017 would last about 8.9 years,
less than the 10 of PF0. The owner fixed 2013 (plan, D10), so part of the later window was already covered by that update.

**Costs.** 0.34 % per side (0.29 % of fee with VAT and 0.05 % of spread and slippage, ASSUMED), and also at × 2.

**Counter.** "Traditional markets, long only": it opens at 18 and E1 takes it to 19, the N of its DSR.

**Label and verdict.** Protocol 13, PF9. E1 must beat its basket in the whole window and in the later one. If the count made before
the run falls short, E1 is not run and its label is "not evaluable".

**Reported whatever the label.** The basket with the same cap and no signal; the dates of the alarm; the range of worst drawdowns;
and the comparison in each of the two windows.

**Prices.** Their source is chosen in the audit, before any rule is computed and before the card is sealed. It is
chosen by completeness and by the adjustment that PF4 requires (dividends and splits, the same factor for the open and the
close), never by returns.

**Holdout.** The commit that freezes the rule fixes its window (protocol, section 10, rule 8).

**After the result.** No other window, fund, weight or signal is tried on the same history, whatever the label.

**Relatives already seen.** Cards 22, 23, 27, 33 and 36: trend rules on BTC and ETH. Card 33 is frozen and is not used. The
closest published relative is Moskowitz, Ooi and Pedersen (2012), which uses the same 12-month signal with shorts: E1 is not an
independent idea.

## Published results read before sealing

None was verified here. Most were read in summaries or extracts, not in the full papers.

**Counted in the opening of the counter: 15.**

| # | Rule | Source read |
|---|---|---|
| 1 | 10-month moving average, several asset classes | Faber, and a summary of its update ten years later (not the 2013 one) |
| 2-5 | The same with 3, 6, 9 and 12 months | Summary of Faber's 2013 update |
| 6 | Breakouts on 48 U.S. industries | Zarattini and Antonacci, as quoted in arXiv 2412.14361 |
| 7-9 | Three kinds of modification of rule 6 | arXiv 2412.14361. How many versions of each kind it tried was not read |
| 10 | The ten strongest of 49 U.S. industries | Public repository |
| 11 | Vigilant asset allocation | Extract of the paper |
| 12 | Sector rotation by valuation (Shiller CAPE) | Summary |
| 13 | Sector rotation by business cycle | Extract of a study |
| 14 | Momentum with sector funds | Vanstone and others. It was not clear whether it is long only; it is counted |
| 15 | 12-month trend in 58 futures, long-short | Moskowitz, Ooi and Pedersen (2012). Counted because it uses the signal of E1 |

**Long-short rules or other return streams, not counted.** Huang, Li, Wang and Zhou
(2020); Hurst, Ooi and Pedersen; Moskowitz and Grinblatt (1999); Swinkels and Tjong-A-Tjoe (2008); momentum in sector funds
(2014); Ehsani and Linnainmaa; Asness, Moskowitz and Pedersen (2013); Arnott and others (2021); Koijen and others; intraday trend
on Nasdaq and SPY; candlestick signals on Dow Jones stocks.

**Evidence against E1.**

- Huang and others (2020) find little predictability asset by asset, and a rule that only uses the average past return does
  about as well.
- After the fall of 2008-2009, a similar rule trailed U.S. stocks in six of eight years.

**Declared.** Some search extracts showed figures that include months after 2025-11-30: U.S. industries, and yearly returns of
a few funds. No price was downloaded.

On 2026-12-23, with E1 already fixed and while the dates of row 1 were being checked, a search extract showed a favourable result of
the rule of row 1 for 2006 to March 2025 (Concretum Research, 2026). It covers most of the later window. The signal,
markets, window, weights and costs of E1 were not changed after reading it. This order rests on the author's word: the list was not
yet committed, so Git does not prove it.

**How published results are counted.** Once per rule, whatever the source, the window or the funds, as row 1 already does with
Faber's paper and its later update. So the result of Concretum Research adds 0. This differs from the trials that the lab runs itself,
where another window or dataset is another variant (`experiments/trial-counter.md`, D3.d). If those two later results were counted
apart, the opening would be 20 and the N of E1 would be 21. This reading is the more favourable one to E1, so its card also reports,
for information, the DSR with N = 21. The label uses N = 19. The counter is a floor.

## Filter of published evidence

The same nine questions were asked of trend, industry leaders, value and carry: (1) is there an exact published rule; (2) who pays
and why; (3) is there evidence after publication; (4) for a long-only monthly version without debt; (5) after costs; (6) free
data of 20 years or more; (7) can it be bought with funds; (8) does it fail at different moments than the others; (9) its
worst published stretch. Questions 1, 2 and 6 were required; then 3 and 4 weighed most, and 8 for a defender. The highest Sharpe
ratio was not a criterion. The questions were answered for each family. Question 6 was then checked for the seven funds of E1 (see
below). For question 1, Faber and Moskowitz, Ooi and Pedersen give exact rules for trend, and E1 is a variant close to them.

The questions were written in the project notes on 2026-12-23 before the search, **but not in this repository, so Git does not prove
it**. Their author already knew part of this literature.

**E1 does not meet question 6.** When the filter was answered, that point was left "to be checked"; the seven funds give about
18.8 graded years. The owner accepted it on 2026-12-23, before any price was downloaded, choosing between these seven markets and
six markets, without commodities, with about 20 years.

## Bench, not in this list

- **Industry leaders:** a published study reports that the effect fades around 2000, and a near-identical test is public.
- **Value:** the evidence read needs shorts.
- **Carry:** reported to fall in global recessions, so it is not a defence.
