Follows docs/evaluation-protocol.md v2.0 — complete its checklist.
# Experiment 39: E1 · Trend in seven markets

<!--
Phase 8 card (M4), the only hypothesis of the sealed list. Order: decisions, card, code and tests with invented data -> reviewer ->
seal -> count (once) -> pre-run commit -> single run by the owner -> reviewer -> sections 6-9.
After the seal only Status, Related notebook(s) and sections 6-9 change (protocol 8.1.c). The count is written in section 6.
-->

## 0. Header

- **Experiment ID:** 39
- **Protocol version:** v2.0 (section 13 governs)
- **Title:** E1 · Trend in seven markets
- **Date created:** 2026-12-26
- **Status:** sealed 2026-12-27 (seal 1)
- **Related notebook(s):** `notebooks/39_trend_count.ipynb` (count only); `notebooks/39_trend_seven_markets.ipynb` (run)
- **Branch / PR:** `feat/phase-8-m4-e1`
- **Governed by** (sha256 of the Git blob). If this card differs from them, they win:

| File | sha256 |
|---|---|
| `docs/evaluation-protocol.md` | `8098a365cfdfe32d9425a86ea24f704288b25814e613226ed861424cb3f3d572` |
| `experiments/phase-8-plan.md` | `8d6b522b3ae6b803dfd9272399fd481f277f28146ab3fe7b4e59be4e550c9d19` |
| `experiments/phase-8-sealed-list.md` | `77e2fea5800c3872b6f83f254a3af9880adc103ef3c5ec4f6bce2e03880ffaf2` |
| `experiments/phase-8-m2-decisions.md` | `0f41fd8c140aa02919dd3d6a231e976615a53d1434ac50e2ff27cf5e80138223` |
| `experiments/phase-8-m4-decisions.md` | `7a37bd3ca7c3194fbc068e7928b12d833f5808c864eb6d955d56cf1dc0f4b3be` |

## 1. Hypothesis and economic rationale

> *Blocks HARKing (Hypothesizing After the Results are Known): the claim is fixed before the data speaks.*

- **Claim:** a simple trend rule close to published ones, with a volatility cap, long only and without debt, has a higher excess Sharpe ratio than
  the same basket of seven markets always held, net of costs, in the whole window and from 2013 on.
- **Why the edge would exist:** people react late to news and then follow each other, so moves can last for months. Those who sell winners
  early and those who arrive late pay for it. The price of the rule is long periods behind the basket when markets rise without pause. This is an
  assumption, not a finding.

## 2. Pre-registration status

> *Blocks confirmation bias: results that were not predicted cannot confirm a prediction.*

- **Sections 1, 3, 4 and 5 written before any result?** Yes, 2026-12-26: before the signal of E1 was computed on real prices. The rule itself
  was committed on 2026-12-24 (`0ee09fdf0aa50d64fbffc886f77c084c1bb13ac4`). The engine and the grade were written and tested before this card, with invented data only.
- **It is not an independent idea.** Moskowitz, Ooi and Pedersen (2012) use the same 12-month signal, with shorts. Published results read
  before sealing, and a favourable one of a similar rule for 2006 to March 2025, are in the sealed list. Own relatives: cards 22, 23, 27, 33 and 36.
- **Filter of published evidence (PF13):** E1 does not meet question 6 of the sealed list, free data of 20 years or more: it has about 18.8 graded years. The owner
  accepted it on 2026-12-23, before any price was downloaded, choosing between these seven markets and six, without commodities, with about 20 years. The
  author of the questions already knew part of the literature, and Git does not prove that they were written before the search.
- **Evidence against it:** Huang and others (2020) find little predictability asset by asset; after the fall of 2008-2009 a similar rule trailed U.S.
  stocks in six of eight years. Neither was verified here.
- **Seen by accident after the list was committed** (search extracts; no figure is written here, none was used and no rule was computed):
  - EEM: a price of December 2026. VNQ: prices, payments and returns of 2026.
  - DBC and VNQ: prices and returns of some years of the window.
  - S&P 500 (close to SPY): its average yearly return over 10 years; a table by year, 2019-2025, that may include it; its average for
    1998-2011, which can be worked out; and the advantage of some portfolios over the index, 2000-2024.
  - U.S. stocks: returns of groups of past winners and losers in 1932 and in March-May 2009.
  - Published long-only rules outside crypto, read on 2026-12-25: section 5b.

## 3. Data

> *Blocks data snooping: the out-of-sample window is fixed now, so it cannot be moved to where results look good.*

- **Markets:** SPY, EFA, EEM, VNQ, IEF, GLD and DBC, in U.S. dollars. Cash: DGS3MO (FRED).
- **Files:** the 14 audited files of `data/phase8_m1_audited` and the rate of `data/phase8_m1`, opened only by `src/basket_data.py`, which checks each
  sha256 against:

| Record | sha256 |
|---|---|
| `experiments/phase-8-m1-audit/run.json` | `78d39a7612a4a2891e78c6fd1d28a45ebfbf7435efb0181564737b0bd6911d7f` |
| `experiments/phase-8-m1-audit/download.json` | `a284e6fd229c826142eff68b8ff29512c66af1cf550fbb0e246557e7a8c1d6df` |

- **Source:** Tiingo; where it disagreed with Yahoo, the one that a third witness supported. Open and close carry the same factor of dividends and splits.
- **Known data issues:**
  - 126 closes and 19 first opens are from Yahoo: "a second source of unknown origin supports this price". If the witness copies a
    source, it agrees with it even when it is wrong.
  - All seven funds failed the first audit, and 13 closes (DBC 11, VNQ 1, GLD 1) and 3 opens that trade (VNQ) were doubtful. EEM, VNQ and DBC were
    above the limit of closes in dispute. The third witness and its rules are less strict and were decided knowing that the funds
    had failed.
  - EEM: "The units before the split were chosen because they agree with Tiingo. An error of exactly 3 times in both sources would not be seen."
  - VNQ, 2008 and 2020: "The tolerance is taken over the total of the year. One payment can be wrong by several times what A8 allows, and two errors can cancel."
    The check covers the total and not each payment, and a payment with the same wrong date in both sources would not be seen.
  - DBC, 2006 to 2008: payments rounded to cents; half a cent is about 1.5 % of the payment of 2008.
  - If the sources share an error, it goes unnoticed (audit rules, A12).
- **Survivorship:** the seven funds still exist. They were chosen by class and length of history, never by return, but with today's knowledge that they lasted.
- **In-sample / out-of-sample:** not applicable. One fixed rule; the window is graded as one period. Optimism: "not applicable (no selection: fixed rule,
  N = 1)" (PF0). Part of the window had been seen by the literature, hence the later window. **The later window is not unseen either:** a later update of Faber's
  rule covers part of it, and the favourable result of section 2 covers most of it.
- **Holdout (protocol section 10):** not touched. Window of this rule, fixed by the commit that seals this card: **2027-01-01 to 2027-12-31**. Closed by
  default (rule 8). No exception is written with this seal, so with the label "nothing" or "not evaluable" it stays closed for good.

### 3b. Exact dates

> *Blocks window shopping: the exact days are fixed before the run, so the start cannot be moved to where the result looks good.*

- **Graded window:** 2007-03 to 2025-11: first purchase at the open of 2007-03-01, last valuation at the close of 2025-11-28. 225 months, 4,719 sessions,
  18.76 years (DERIVED from the calendar).
- **Later window (PF0):** 2013-01-02 to 2025-11-28: 155 months, 12.92 years. Read from the same accounts, without a new start.
- **First session loaded:** 2006-02-28, the close from which the first 12 months are measured.
- **The account starts in cash,** 1,000 U.S. dollars at the close of 2007-02-28.
- **Not the holdout:** "Development window only; the holdout (from 2026-12-01) and the seen block (2025-12-01 → 2026-11-30) are not touched."

## 4. Method

> *Blocks tuning after the fact: every parameter is written down before the first run.*

- **Rule (one variant),** as in the sealed list, which is the text that counts:
  1. At the last close of month m, for month m + 1.
  2. A market is held if its total return from the last close of month m - 12 to that of month m is strictly above the compounded return of cash over the same sessions.
  3. Base weight 1/7 for each market held; the rest is cash.
  4. Those weights are multiplied by min(1, 10 % / s), with s the yearly volatility (ddof 0, 252) of their daily excess returns over months m - 2, m - 1 and m,
     holding the weights constant over those days. If s is 0, the factor is 1. No shorts and no leverage.
  5. Trades at the open of the first session of the month. Inside the month the weights drift.
- **Code:** `basket.trend_signal`, `basket.volatility_cap`, `basket.run_account`, `basket_grade.grade_basket`; constants in `src/trend_card.py`.
- **Timing:** decided with closes, traded at the next open (PF4). No state beyond the prices.
- **Costs (ASSUMED):** 0.34 % per side: 0.29 % of fee with VAT and 0.05 % of spread and slippage. Also at x 2.
- **Not in the grade:** taxes, currency exchange and withholdings on dividends. A buyer from Mexico would earn less than the account shows.
- **Risk controls:** cap of 10 % and alarm at a drawdown of 30 %, reported and not applied (PF10). In the study, a healthy account with volatility of 10 %
  touched it within **10 years** 26.09, 13.29 and 3.72 % of the time, with true Sharpe ratios of 0.3, 0.5 and 0.8. This account lasts 18.76 years, so its chances are higher.
- **Benchmarks (PF7):** the same basket always held, at equal risk (decides); 201 circular shifts of the weights, 12 to 212 months (decides); the basket
  at full weight and the capped basket without signal (information). "Mixed" is against the basket.
- **Capacity (ASSUMED, not measured):** 1 million U.S. dollars or more. The largest order would be about 143,000 dollars in one fund, once a month. The
  volumes were not looked up.
- **Bias checks:** no look-ahead (tests BK19); the checks of EK6; second implementation in the tests of the engine.

## 5. Success and failure criteria

> *Blocks moving the goalposts: "good enough" is defined before the result is known. All figures net of costs.*

**Said before the run:** "nothing" says little. In its reference world the study recognized about 4 of 10 good rules, with an easier bar than this one.
"Refuted" means that the conditions were not met, not that trend following has no value.

**Count before the run (PF8),** once, after the seal, from the signal alone: at least 10 years and 30 different months with a change. If it falls short: "not run — N5
by design", label "not evaluable", 0 trials. The result of the count is written in section 6. The count is made once. If an error that
could change it is found, everything stops and the owner decides. Only after a new seal could it be repeated; both counts would be reported and the second
declared not blind. It is launched with `scripts/run_notebook.py`, never in an interactive session.

**Indications: every one of these,** whole window and costs x 1 unless it says otherwise:

| # | Condition |
|---|---|
| 1 | At least 10 years and at least 30 different months with a change |
| 2 | DSR ≥ 0.80 with N = 19 and V (b) |
| 3 | Percentile ≥ 90 against the shifts, strictly below |
| 4 | Excess Sharpe ratio with costs x 2 above 0 |
| 5 | Mean daily excess return above 0 without the best block of 12 months (18 blocks; the last 9 months stay out of this condition) |
| 6 | Excess Sharpe ratio above that of the basket, whole window |
| 7 | The same, later window |

**Pass:** all of them, DSR ≥ 0.95, and an excess Sharpe ratio above that of the basket in at least 95 % of 500 bootstrap samples (blocks of 3 months).

| Outcome | Criterion |
|---|---|
| **Confirmed** | every condition of "indications" is met |
| **Inconclusive** | condition 1 is not met after the run |
| **Refuted** | any other case |

- **Firmness:** not computed for baskets (PF9).
- **Reference (DERIVED; normal returns):** DSR ≥ 0.80 needs a yearly excess Sharpe ratio of about 0.63 with N = 19, and about 0.64, 0.64 and 0.66 with 21, 22 and 26.

### 5a. Pre-fixed outcomes and tolerance

> *Blocks deciding after the fact: the list of possible outcomes is closed before the run.*

- **Closed list:** not run (data refused); not run — N5 by design; confirmed with label "indications" or "pass"; refuted with label "nothing"; inconclusive
  with label "not evaluable"; not evaluable — technical (3 failed attempts).
- **What follows:** "indications" or "pass": paper trading, with how close it must be to the simulation written first. "Nothing": no paper in this phase.
  In every case no other window, fund, weight or signal is tried on the same history, and no outcome authorizes real money.
- **Next to the label, always:** the capped basket without signal, to tell how much comes from the cap and how much from the signal.

## 5b. Trials

> *Blocks selection bias: the best of N tries looks good even with no edge.*

- **Written on:** 2026-12-26, before the count and the run.
- **N (this experiment):** 1 if it runs, 0 if not.
- **Counter:** "traditional markets, long only" (PF6). **Before:** ≥ 18. **After:** ≥ 19, the N of the DSR. It is a floor, so "DSR ≤ x".
- **For information, DSR also with N = 21, 22 and 26.** 21: the sealed list, if two later results of a counted rule were counted apart. 22 and 26: 19 plus the 3 clear, or
  the 3 clear and 4 doubtful, published long-only results read on 2026-12-25. Every doubt together would be 28 (19 + 2 + 3 + 4), which needs a Sharpe ratio of about
  0.67; it is not computed in the run. One more group, "portfolios against the index", could not be counted, so none of these figures is a ceiling.
- **Declared:** N = 19 is the reading more favourable to E1. The owner decided it on 2026-12-26 because the rule was in Git before those readings. Protocol 5.1,
  taken literally, leans towards counting them. The 3 clear ones are added to the counter before any other hypothesis uses it (M4 decisions, OE1).

## 5c. Seeds and report settings

> *Blocks seed shopping and setting tuning: seeds and report parameters are fixed before the run.*

- **Seeds:** 39 (bootstrap of "pass"), 139 (interval of 95 %), 239 (range of worst drawdowns).
- **Settings:**

```python
grade_basket(closes, opens, cash, sessions, held, weights, later="2013-01", rate=0.0034, n_trials=19,
             other_n=(21, 22, 26), seed_pass=39, seed_interval=139, seed_range=239)
```

- **Reading, not a written rule:** "hit rate" is "not applicable", and the months with a change take the place of round trips.
- **Code pin:** the full pre-run commit, cited in section 7; its `src/`, `tests/` and `requirements.txt` equal those of the seal.

## 6. Variants log

**Count before the run:** 122 months with a change; graded months: 225; graded sessions: 4719; years: 18.76

| # | What changed | Date | Why | Result |
|---|---|---|---|---|
| 0 | Pre-registered version | | | |

- **Total variants tried (n):**

## 7. Results

Pending.

## 8. Deviations (post-inspection)

| Change (post-inspection) | Reason | Effect on result |
|---|---|---|
| | | |

## 9. Conclusion

Pending.
