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
- **Status:** sealed 2026-12-27 (seal 1); count passed; run 2026-12-27 (attempt 1) → `verdict: refuted`; `label: nothing (DSR ≤ 0.481, N = 19)`
- **Related notebook(s):** `notebooks/39_trend_count.ipynb` (count only; made once on 2026-12-27, saved in `b5da728b36648b06d738b68f135eb010383f06b5`);
  `notebooks/39_trend_seven_markets.ipynb` (run once on 2026-12-27, attempt 1: pre-run commit `b5da728b36648b06d738b68f135eb010383f06b5`, run commit
  `9d504d6c0c4d358bd745ab77073c022b5de52018`)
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
| 0 | Pre-registered version | 2026-12-27 | sealed list; seal 1 `60a91b5` | — |
| 1 | Run (single, attempt 1; pre-run commit `b5da728`, run commit `9d504d6`) | 2026-12-27 | M4 | 1 trial counted (result seen) |

- **Total variants tried (n):** 1, as planned in section 5b. Counter "traditional markets, long only" after this card: **≥ 19**.

## 7. Results

> *Blocks cherry-picking: every question gets a figure, a sample size, and an honest source label.*

Every number is copied from the outputs saved in `notebooks/39_trend_seven_markets.ipynb` (run commit `9d504d6`); what is worked out afterwards says so. Figures of
the accounts are MEASURED on simulated accounts of 1,000 U.S. dollars, net of costs that are ASSUMED. Errors, intervals, PSR, DSR, percentile and range are DERIVED.
Window, unless said otherwise: 2007-03-01 to 2025-11-28, 4,719 sessions.

### Findings

| Question | Figure | n | Measured or derived |
|---|---|---|---|
| Is there enough evidence of skill after 19 trials? | DSR ≤ 0.481 (needs ≥ 0.80) | 4,719 sessions | DERIVED |
| Does the timing beat chance? | percentile 88.1 (needs ≥ 90) | 201 shifts | DERIVED |
| Does it beat the basket at equal risk, whole window? | Sharpe 0.426 against 0.386: yes | 18.76 years | MEASURED |
| And from 2013-01-02 on? | Sharpe 0.380 against 0.449: no | 12.92 years | MEASURED |
| How much money? | 2,259.98 against 3,096.94 dollars | 18.76 years | MEASURED |
| How deep did it fall? | 13.89 % against 43.48 % | daily closes | MEASURED |

### 7a. Run record

- **Pre-run commit:** `b5da728b36648b06d738b68f135eb010383f06b5`. **Run commit:** `9d504d6c0c4d358bd745ab77073c022b5de52018`. Between them only outputs and execution counts changed (checked by the reviewer).
- **Stamps:** started 2026-12-27 18:21:14 UTC, ended 2026-12-27 18:21:21 UTC. Python 3.13.7, numpy 2.5.4, pandas 3.1.1. Launched by the owner.
- **Seal check and the four checks of EK6:** passed before anything was shown.
- **Review of the run:** `experiments/review-phase-8-m4-run-f8.md` (commit `26c2811de3deafa06a73189e8c57dc6555c4fd1c`): no blocking issue; label and verdict worked out again.

### 7b. Conditions (PF9)

| Condition | Measured | Met |
|---|---|---|
| Months with a change ≥ 30 | 122 | yes |
| Years ≥ 10 | 18.76 | yes |
| DSR ≥ 0.80 (N = 19) | ≤ 0.481 | **no** |
| Percentile ≥ 90 | 88.1 | **no** |
| Sharpe with costs x 2 > 0 | 0.352 | yes |
| Mean without the best 12 months > 0 | 8.093e-05 a day (18 blocks, 9 months left over) | yes |
| Sharpe above the basket, whole window | 0.426 against 0.386 | yes |
| Sharpe above the basket, later window | 0.380 against 0.449 | **no** |
| "Pass": DSR ≥ 0.95 | ≤ 0.481 | no |
| "Pass": bootstrap share ≥ 0.95 | 0.584 | no |

- **Label: "nothing (DSR ≤ 0.481, N = 19)". Verdict: refuted.** Mixed: yes (higher Sharpe, lower final balance). It is reported and does not decide.
- **Next to the label (section 5a, PF7):** the capped basket without signal has an excess Sharpe ratio of **0.331**, the rule 0.426 and the basket always held 0.386. So the cap
  alone did not raise the Sharpe ratio, and what the rule has above the capped basket comes from the signal. The run did not test the differences with the capped basket; the one with the basket is in the bootstrap
  row above (0.584, needs 0.95).
- For information, DSR ≤ 0.464, 0.456 and 0.427 with N = 21, 22 and 26.

### 7c. The three accounts, costs x 1

| | Rule | Basket, always held | Basket with the cap, no signal |
|---|---|---|---|
| Final balance (USD) | 2,259.98 | 3,096.94 | 2,256.54 |
| CAGR | 4.44 % | 6.21 % | 4.43 % |
| Worst drawdown | 13.89 % (231.50 USD) | 43.48 % (529.75 USD) | 23.82 % (384.77 USD) |
| Peak to recovery | 1,168 days | 877 days | 476 days |
| Excess Sharpe ± SE | 0.426 ± 0.233 | 0.386 ± 0.232 | 0.331 ± 0.233 |
| 95 % interval, analytic | -0.030 to 0.882 | -0.068 to 0.841 | -0.126 to 0.789 |
| 95 % interval, bootstrap | 0.032 to 0.848 | -0.007 to 0.821 | -0.071 to 0.779 |
| PSR | 0.966 | 0.952 | 0.922 |
| Sortino / Calmar | 0.585 / 0.320 | 0.541 / 0.143 | 0.450 / 0.186 |
| Costs (USD) | 151.63 | 36.39 | 65.22 |
| Months with a change | 122 | 1 | 1 |
| Mean total weight | 58.4 % | 100.0 % | 84.7 % |
| Exposure: sessions with some market held | 98.7 % | 100.0 % | 100.0 % |
| Hit rate | not applicable | not applicable | not applicable |

### 7d. At equal risk

| Window | Basket mixed with cash, k | Final balance, rule | Final balance, basket |
|---|---|---|---|
| Whole | 0.508 | 2,259.98 | 2,139.06 |
| Later (from 2013-01-02) | 0.610 | 1,684.49 | 1,788.02 |

### 7e. Alarm and range of worst drawdowns

- **Alarm of 30 %, rule only:** it never sounded. The basket always held did cross 30 %.
- **Worst drawdown over 1,000 reorderings, month-end balances:** median 10.36 %, 95th percentile 15.50 %. Real order measured in the same way: 10.41 %; at daily closes, 13.89 %.

### 7f. Limitations

- 18.76 years with few large crises. The standard error of the Sharpe ratio of the rule is 0.233, and its advantage over the basket 0.040 (worked out
  afterwards). This is only a rough guide: the error of the difference between two related accounts is another figure, which the run did not compute. The rule was above the
  basket in 58.4 % of the bootstrap samples.
- The bar misses many good rules (section 5): "nothing" is not evidence that trend following has no value.
- Taxes, currency exchange and withholdings are not in the account. A buyer from Mexico would earn less.
- The seven funds were chosen knowing that they survived, and published results of similar rules had been read (sections 2 and 5b).
- Limits of the prices: section 3. That it was run once rests on the output and on two local logs.

## 8. Deviations (post-inspection)

> *Blocks silent revisions: anything decided after seeing results is labeled, explained, and stays secondary.*

| Change (post-inspection) | Reason | Effect on result |
|---|---|---|
| Section 0: Status and Related notebook(s) | after the single run (protocol 8.1.c) | none: allowed by the seal |

- **Before the seal (0 trials):** eight texts of sections 2 to 5b were corrected or added after the reviews `experiments/review-phase-8-m4-f8.md` and
  `experiments/review-phase-8-m4-check-f8.md`, with the approval of the owner. No rule, number, seed or condition changed.
- **Idea noted after seeing the result (0 trials, nothing computed):** that a trend rule could be studied as protection in large crises. It comes from this history, so
  this history cannot test it. It would be a new hypothesis, with its own yardstick and its own trial.

## 9. Conclusion

> *Blocks recency and narrative bias: the verdict is judged against section 5 only, not against how the results feel.*

- **Verdict:** refuted. **Label:** "nothing (DSR ≤ 0.481, N = 19)". **Firmness:** not computed for baskets. **Mixed:** yes.
- **Reading against section 5:** the sample is sufficient, so this is a graded result. Three of the seven conditions of section 5 are not met: 2 (the DSR), by far;
  3 (the percentile), by little; and 7 (the later window). Table 7b splits condition 1 into two rows. The rule was not better than its basket from 2013 on.
- **Key takeaways:**
  1. 1,000 dollars became 2,259.98 with the rule and 3,096.94 with the basket always held.
  2. Its worst drawdown was 13.89 %, against 43.48 % of the basket and 23.82 % of the capped basket without signal. It took longer to recover from it: 1,168 days,
     against 877 and 476.
  3. At equal risk it ended a little above the basket in the whole window (2,259.98 against 2,139.06) and below it from 2013 on (1,684.49 against 1,788.02).
  4. It beat 88.1 % of the same rule moved to other dates. The bar was 90 %.
  5. The DSR condition alone needed an excess Sharpe ratio of about 0.63 (section 5), and the rule had 0.426.
- **What it does not show:** that trend following has no value, that the opposite works, or that the smaller drawdown would repeat.
- **Next step:** no paper trading in this phase. No other window, fund, weight, cap or signal is tried on this history. The holdout of this rule stays closed for good (rule 8).
- **No outcome authorizes real money.**

## Report checklist (protocol v2.0, section 11)

Section 13 takes the place of the items on 1,000 USDT, the walk-forward, the minimum sample, the four benchmarks and firmness. Two items are not met, raw kurtosis and the resizes
reported apart. By the protocol, an unticked item means that the experiment does not pass the checklist. Both are gaps of the report: they change no number, label or verdict.

| Item | Met | Evidence |
|---|---|---|
| The key numbers of the previous notebook reproduce | yes | the count, 122 months, reproduced in the run |
| No holdout or seen block loaded | yes | last session 2025-11-28; the loader refuses later dates |
| Windows, hypothesis, parameters and seeds written before the run | yes | sections 1 to 5c, seal 1 |
| Card sealed; later changes logged | yes | section 8 |
| Notebook committed without outputs; pre-run and run commits cited | yes | 7a |
| Expected changes counted from the signal alone (PF8) | yes | section 6 |
| Counter chosen by the return stream; N before and after | yes | section 5b; `experiments/trial-counter.md` |
| Accounts start with 1,000 U.S. dollars (PF14) | yes | 7c |
| Costs at x 1 and x 2 | yes | 7b and 7c; at x 2 only the Sharpe ratio of the rule is shown (EK7) |
| Metrics of the rule and the benchmarks; Sharpe with errors and intervals; PSR | yes | 7c |
| DSR with N = the counter after, as an upper bound | yes | 7b |
| Effective N | yes | 1: one fixed variant, so the counter is used without adjustment (5.3.f) |
| Raw kurtosis | no | the DSR uses it (`src/basket_grade.py`), but the run did not show its value |
| Both V and decomposition of the search in money | not applicable | one fixed rule: there was no search among variants; V (b) is used (section 5) |
| Exposure and hit rate | yes | 7c; hit rate is "not applicable" (section 5c) |
| Resizes not counted as round trips and reported apart | no | PF8 counts months with a change of market, not resizes; their number is not shown |
| Inputs that are not prices, with their window | yes | the cash rate DGS3MO: sections 3 and 3b of the card, and PF3; checked by the loader |
| Same days for every account, thresholds included | yes | the three accounts use the same 4,719 sessions |
| Protocol version stated | yes | section 0 and first line |
| Benchmarks of PF7 | yes | 7b to 7d |
| Verdict, label and "mixed" | yes | 7b |
| Every amount labelled | yes | section 7 |
| Path plots and stamps | yes | section 8 of the notebook; its first and last code cells; 7a |
| Findings, up to five takeaways and limitations | yes | 7, 9 and 7f |
| Section 13 followed: excess returns, 252 days, alarm quoted from the study | yes | section 4 |
| Bars other than 1d; pooled coins; perpetuals; synthetic-only study | not applicable | daily prices of funds |
| Label "indications" or "pass" above its basket | not applicable | the label is "nothing" |
