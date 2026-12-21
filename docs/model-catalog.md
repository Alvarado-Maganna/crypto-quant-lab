# Model catalog

**Catalog version 1 (2026-12-09) · Phase 3 deliverable · No backtest results**

This catalog lists and ranks the candidate models for BTC/USDT (Binance/Bybit, reference capital 1,000 USDT, as defined in protocol 3.1.f and 9.a)
**without testing any of them**. Every card is scored with a rubric fixed before any family was reviewed. No number
in this document comes from a new backtest: "seen" figures come from earlier notebooks (Phases 1–2) and are quoted
as they were published. The BTCUSDT spot 1d trial counter stays at **≥ 18** (unchanged), and the holdout was not
touched.

Contents:
[How to read this catalog](#how-to-read-this-catalog) ·
[Key to codes](#key-to-codes) ·
[Scoring rubric](#scoring-rubric) ·
[Interpretation rules v2](#interpretation-rules-v2) ·
[Results](#results) ·
[Phase 4 trio](#phase-4-trio) ·
[Phase 5 shortlist](#phase-5-shortlist) ·
[Perps and leverage](#perps-and-leverage) ·
[Model cards](#model-cards) ·
[Carry-forward issues](#carry-forward-issues) ·
[Provenance](#provenance)

---

## How to read this catalog

### The card (13 fields + field 14 for "out" models)

| # | Field | Notes |
|---|---|---|
| 1 | Name & family | |
| 2 | Economic hypothesis | Source + who loses + what refutes it |
| 3 | Alpha or overlay | |
| 4 | Complexity (1–5) | |
| 5 | Data | Measured by notebook `20` |
| 6 | Frequency & costs | Derived from notebook `21` |
| 7 | Statistical assumptions | |
| 8 | Evaluability | N5 + trial budget |
| 9 | Typical biases | |
| 10 | Prior evidence | "Published, not verified here" or "seen" (with the trial counter) |
| 11 | Portfolio value | |
| 12 | Spot → perp nuance | |
| 13 | Target phase | Target phase, or "out" with the reason |
| 14 | What it would take | Only for "out" or "maybe" cards: what it would take to bring it in |

### Labels

Every figure keeps its label.

| Source (es) | Here (en) |
|---|---|
| medido | measured |
| supuesto | assumed |
| DERIVED | derived |
| publicado, no verificado aquí | published, not verified here |
| visto | seen (cited from earlier notebooks; BTC spot 1d trials are in the ≥ 18 counter) |
| estimate | estimate |
| documented | documented |
| DERIVED a mano | derived by hand |

Notation: '×2' means the stress rule (costs doubled); '20 bps (40 ×2)' = 20 bps at ×1, 40 bps at ×2.

### Two distinctions

- **"Out" = not judgeable with what we have.** It does not mean "doesn't work".
- **Family ≠ model ≠ variant.** A family groups models; a model is one card (e.g. F4.1); a variant is one version
  of a model. **A variant is a trial.**

---

## Key to codes

**(a) N-codes → evaluation protocol v1.0**, mapped by content:

| Code | Meaning | Protocol section |
|---|---|---|
| N1 | Mechanical robustness (firmness) | 8.2–8.3 |
| N2 | DSR with N = trial counter | 5.2, 5.3.g |
| N5 | Minimum sample: ≥ 2 years and ≥ 30 out-of-sample round trips | 4.3.b (and 8.2.b) |
| N6 | Costs ×2 (funding not doubled) | 2.3.a |
| N7 | "Mixed" verdict | 8.4.b |
| N8 | Fixed SMA(20) as the reference | 6 (benchmark 2) |
| N10 | Every change = new version + 1 trial | 5.5 |

**(b) Phase 3 decisions D1–D5:**

| Code | Decision |
|---|---|
| D1 | Scope: ~25–30 models, 8 families; out models listed with reason |
| D2 | Depth and evidence labels |
| D3 | No notebook computes P&L or predictive power |
| D4 | Reuse of `src/` |
| D5 | Selection: fixed rubric, Phase 4 trio as backtester tests, Phase 5 shortlist of 4–6 with trial budget |

**(c) M0–M9** = the modules of Phase 3.

**(d) Rules:** rules 1–10 and H1–H3 are the **interpretation rules** of this catalog (written "interpretation
rule 7"), as opposed to **"lab rule 8"** (kill switch).

---

## Scoring rubric

Fixed on **2026-12-07 17:45, before any family was reviewed**. The weights may not change.

**Score = (25·C + 25·E + 20·H + 15·D + 15·P) / 3**, scale 0–100; each criterion scores 0–3.

| Criterion | Weight | 3 | 2 | 1 | 0 |
|---|---|---|---|---|---|
| C · Survives costs ×2 (annual cost drag) | 25 | < 2% | 2–5% | 5–10% | > 10% |
| E · Evaluable (N5) | 25 | ≥ 30 round trips in walk-forward, 1 asset, ≤ 5 own trials | ≥ 30 but 6–20 trials or 2 datasets | Only by pooling assets or with short history (perp) | Not reached → **out** |
| H · Economic hypothesis | 20 | Clear source + who loses + what refutes it | Plausible source, vague counterparty | "It was published and it works" | Describes the backtest |
| D · Measured data | 15 | Complete since ≤ 2018 | Since 2019–2020 | Partial / gaps / unresolved survivorship | Not available for free → **out** |
| P · Portfolio value | 15 | Another return source (carry, neutral) | Same asset, but another horizon or another source | Similar to what was seen | Almost identical to what was seen |

- **Filters:** 0 on D or 0 on E = out. **Tie-break:** lower complexity, then fewer trials.
- Trials in E = the model's own trials; the BTC spot 1d counter ≥ 18 is penalized in P.
- **If something looks wrong:** weights may not change; both scores are reported and the original score governs.
- "Evaluable" column: power is one-tailed (~2.49 SE), consistent with DSR ≥ 0.95; nb 21 reports the two-tailed 2.8 as reference.

---

## Interpretation rules v2

Approved 2026-12-09. They went through an independent reviewer **before scoring**, and they change neither weights
nor anchors.

Cross-cutting rule: where a rule fills a gap in the anchors, two scores are reported and **the literal score
governs**.

| # | Rule |
|---|---|
| 1 | N5 to the letter: round trip = opening and closing both legs; collecting funding is not a trade. Carry always on → E = 0. Carry with an exit rule, pooling BTC and ETH, with the card's assumed figure (4 cycles/year × 4.2 years × 2 ≈ 34) → E = 1 (assumed). Counting funding periods as observations = proposal for v1.1 |
| 2 | F5.4 + F6.1 = a single economic model; the entry threshold fixed in advance = +1 trial; k thresholds = k trials. E with the committed variant. F6.3 separate. At most one model from this return source enters the shortlist |
| 3 | Perp signal traded on spot → counter of the traded series (BTC spot, ≥ 18). History cut by the signal (from 2019-09; walk-forward ~4.2 years, SE ≈ 0.49, DSR hurdle (expected max Sharpe of N trials, derived) with N = 18 ≈ 0.90). What was tested on spot still counts on perp (no "laundering"). "Does the perp counter start at 1?" remains open, only for signals that never went through spot |
| 4 | Data not measured → D = 1 literal (governs); D = 0 as second score. D = the worst of the sources the model needs. If something with unmeasured data reaches the shortlist, auditing metadata is the first step of Phase 5 |
| 5 | Cross-asset → D = 1 (point-in-time universe unresolved). F5.3 = only ETH/BTC fixed in advance: D = 1 (chosen knowing ETH survived), 1 trial declared |
| 6 | The fixed portfolio (weights fixed in advance among strategies that already passed on their own; 1 trial; inherits its components' counters) is the default combination and the fair rival of F7.5 and F8.5. F7.5 and F8.5 are scored but **cannot enter the shortlist** until their components pass on their own |
| 7 | One global kill switch (lab rule 8), the same for all strategies, written before any backtest: outside the rubric and the DSR; changing it = new version (N10). F7.4 is scored only as stops + DD limit |
| 8 | ML: the inherited counter of features already searched goes to P and to the DSR; own trials go to E. ML N = Σ feature counters + declared grid (hyperparameters × feature sets × labels) |
| 9 | Seeds: average over a set fixed in advance = 1 trial; if a single seed is traded, each seed looked at = 1 trial; changing the set = N10; the dispersion is reported |
| 10 | Overlays: the overlay's own costs; E = N5 of the reference signal (F4.1 with fixed SMA(20), BTC spot long/flat, holding assumed weeks–months) + the overlay's own trials; P ≤ 1 if it brings no new source. "Out" cards are scored, but phase decision D1 governs (they stay out even if they pass the filters). The "overlay" versions of F6.2 and F6.4 = 2 trials of their alpha card |
| H1 | > 20 own trials → E = 1 (the anchor does not cover it: second score). "Countable" = finite grid declared in advance; if it cannot be counted → E = 0 |
| H2 | Fees from `src/costs.py` ×2; the number of trades with its label. No annual figure nor assumed count in the card → C = 0. No fee table (options) → C = 0 |
| H3 | Ranges in a card → the committed variant is scored; without commitment, the worst end; the best goes as second score |

*Protocol v1.1 note on rule 3 (2026-12-10): rule 3 is kept (protocol v1.1, 5.2.e (a)): a directional position,
on spot or on the perpetual, uses the BTC spot directional counter whatever its signal reads.*

---

## Results

Final scores, applied to the 29 cards at once. "Alt" = the second score; the literal score governs.

| Rank | Card | C | E | H | D | P | Score | Alt | M9 status |
|---|---|---|---|---|---|---|---|---|---|
| 1 | F4.1 Moving-average crossover | 2 | 3 | 3 | 3 | 0 | 76.7 | — | Phase 4 trio (backtester test) |
| 2 | F4.2 TSMOM | 2 | 3 | 3 | 3 | 0 | 76.7 | — | Phase 4 trio (backtester test) |
| 3 | F7.3 Trend filter | 3 | 2 | 2 | 3 | 1 | 75.0 | — | Shortlist, conditional overlay C1 |
| 4 | F7.2 σ filter | 3 | 2 | 2 | 3 | 1 | 75.0 | second scorer: 60.0 (C2 · E2 · H1 · D3 · P1), reading each change as a round trip; owner kept C = 3 | Shortlist, conditional overlay C2; cost via proxy (assumed) |
| 5 | F4.4 Short-term reversal | 0 | 3 | 3 | 3 | 2 | 70.0 | — | Phase 4 trio (backtester test) |
| 6 | F6.1 Funding carry | 2 | 1 | 3 | 2 | 3 | 70.0 | 70.0, out (always-on: 1 cycle/yr ≈ 0.60% → C = 3; E = 0) | Shortlist #1 |
| 7 | F6.3 Quarterly basis | 2 | 1 | 3 | 1 | 3 | 65.0 | out (D = 0) | Not selected (same return source as F6.1; data not measured) |
| 8 | F6.2 Extreme funding | 2 | 1 | 3 | 2 | 2 | 65.0 | out (E = 0 with a single asset) | Shortlist #2 |
| 9 | F8.1 Linear/logistic regression | 0 | 3 | 2 | 3 | 1 | 58.3 | 75.0 (monthly label, C = 2) | Shortlist #3 |
| 10 | F4.3 Breakouts | 0 | 2 | 3 | 3 | 1 | 56.7 | 81.7 (C = 2, E = 3) | Shortlist #4 |
| 11 | F5.1 Cross-sectional momentum | 1 | 1 | 3 | 1 | 3 | 56.7 | — | Not selected; first to enter if a point-in-time universe exists |
| 12 | F5.4 Perp–spot basis | 0 | 1 | 3 | 2 | 3 | 53.3 | 78.3 (1 cycle/year, C = 3) | Inside F6.1 as a trial (interpretation rule 2) |
| 13 | F7.4 Stops / DD limit | 0 | 2 | 2 | 3 | 1 | 50.0 | — | Not selected; the global kill switch goes with everything that reaches real money (Phase 6) |
| 14 | F7.1 Volatility targeting | 0 | 2 | 2 | 3 | 1 | 50.0 | 66.7 (10% adjustment, C = 2) | Not selected; already in `src/sizing.py` (with/without check once the backtester exists) |
| 15 | F5.2 Cross-sectional reversal | 0 | 1 | 3 | 1 | 3 | 48.3 | — | Not selected |
| 16 | F4.5 Calendar (Sunday) | 0 | 1 | 2 | 3 | 2 | 46.7 | 63.3 (E = 3 if it were a prior hypothesis) | Not selected |
| 17 | F7.5 Regime switch | 0 | 1 | 2 | 3 | 1 | 41.7 | — | Not eligible (interpretation rule 6) |
| 18 | F8.5 Meta-model | 0 | 1 | 2 | 2 | 1 | 36.7 | — | Not eligible (interpretation rule 6) |
| 19 | F5.3 ETH/BTC pairs | 0 | 1 | 1 | 1 | 3 | 35.0 | — | Not selected |
| 20 | F8.3 Sequence models | 0 | 1 | 1 | 3 | 1 | 35.0 | out (E = 0 if the grid is not declared) | Not selected (phase decision D1: "maybe Phase 5") |
| 21 | F8.2 Gradient boosting | 0 | 1 | 2 | 1 | 1 | 31.7 | — | Not selected |
| — | F8.10 Events (listings) | 0 | 1 | 3 | 1 | 3 | 48.3 | halving: E = 0 → out | **Out** (phase decision D1) |
| — | F8.9 On-chain and sentiment | 0 | 1 | 3 | 1 | 2 | 43.3 | out (D = 0) | **Out** (phase decision D1) |
| — | F8.7 Arbitrage | 0 | 0 | 3 | 1 | 3 | 40.0 | — | **Out** (E filter + phase decision D1) |
| — | F8.8 L2 order book | 0 | 0 | 3 | 1 | 3 | 40.0 | — | **Out** (E filter + phase decision D1) |
| — | F8.6 Market making / HFT | 0 | 0 | 3 | 1 | 3 | 40.0 | — | **Out** (E filter + phase decision D1) |
| — | F6.4 OI and cascades | 0 | 0 | 3 | 1 | 2 | 35.0 | 43.3 (E = 1) | **Out** (E filter: no prior event count) |
| — | F8.11 Options | 0 | 0 | 3 | 1 | 2 | 35.0 | — | **Out** (E filter + phase decision D1) |
| — | F8.4 RL | 0 | 0 | 0 | 1 | 0 | 5.0 | — | **Out** (E filter + phase decision D1) |

Tie-break note: F4.4 ranks first: its Phase 4 variant is committed (1 trial, rule H3) vs ≤ 4 for F6.1.

### Short reasons per card (figures with their label)

- **F4.1:** C 4.8% monthly ×2 (derived) · E holding ≤ 36 days, 1 trial (assumed) · H complete · D spot since 2017
  (measured) · P almost identical to what was seen (≥ 18).
- **F4.2:** same as F4.1; C ≤ 4.8% with monthly review (derived).
- **F4.3:** C worst end, weekly ×2 ≈ 20.9% (derived; best: 4.8% monthly) · E 1–4 fixed trials, double if searched;
  no commitment → 8 → 2 · H anchoring and stops · P similar to what was seen ("near the high").
- **F4.4:** C weekly 20.9% / daily 146% ×2 spot (derived) · E one indicator, fixed threshold · H liquidity
  provision · P another horizon and another source.
- **F4.5:** C weekly cell ≈ 20.8% (derived) · E the Sunday cell came from looking at 168 cells → 168 trials → 1
  (H1) · H weak structural, vague counterparty · D 1h with 128 h missing in 2017–2018, before the walk-forward
  (measured) · P another horizon.
- **F5.1:** C ≈ 5.2% at 50% weekly rotation ×2 perp (derived; rotation assumed) · E perp history + 3–12 trials ·
  D point-in-time universe unresolved · P neutral.
- **F5.2:** C 10.4% weekly per leg ×2 (derived); the rest as F5.1.
- **F5.3:** C ≈ 20.8% weekly, two legs (derived) · H the card says the link is weak · D pair chosen knowing ETH
  survived.
- **F5.4:** C "plenty of round trips if intraday" × 0.60% per cycle ×2 (derived) → > 10% · E perp history · D
  2019-09; mark 2019-12-23 (measured).
- **F6.1:** C 4 cycles ≈ 2.4% ×2 (derived; cycles assumed) · E pooling BTC+ETH ≈ 34 (assumed) · H complete risk
  premium · D 2019 (measured). Alt (always on): 1 cycle/yr ≈ 0.60% → C = 3; E = 0 → out (70.0).
- **F6.2:** C 6 events × 0.40% ≈ 2.4% (assumed) · E 6 × 4.2 ≈ 25 < 30 with one asset; pooling two ≈ 50 → 1
  (assumed) · P same asset, another source.
- **F6.3:** C ≈ 2.4% ×2 (assumed) · E derived in notebook `21`: 23.7 < 30 on one asset; pooling → 1 · D not
  measured → 1 literal.
- **F6.4:** C no annual figure → 0 (H2) · E no prior event count → 0 · D OI partial, liquidations not measured → 1.
- **F7.1:** C 10.4% (50% weekly adjustment, worst end) vs 2.1% (10%) (derived) · E N5 of the reference + 3–9 trials
  → 2 · H statistical regularity, nobody loses · P no new source.
- **F7.2:** C proxy with what was seen in notebook `10`: 33–65 changes in ~8.3 years, 10 bps per change → ≈ 1.6% ×2
  (assumed: the count is of the MA200, not of σ) · E 4–12 trials · P similar to what was seen.
- **F7.3:** C 33 episodes in ~8.3 years ≈ 1.6% ×2 (seen in notebook `10` → derived) · E 2–6 trials.
- **F7.4:** C no stop count → 0 (H2) · E 3–6 trials · H survival, no counterparty.
- **F7.5:** C inherits the 0 of F4.4 · E 27 combinations > 20 → 1.
- **F8.1:** C weekly label 20.9% (worst) vs monthly 4.8% · E floor of 5 trials on spot · H inherited from its
  features · P combines what is already catalogued.
- **F8.2:** C as F8.1 · E 100+ trials → 1 · D cross-asset version → 1.
- **F8.3:** C hourly/daily 146% (derived) · E "hundreds" of trials, countable → 1 · H vague.
- **F8.4:** E uncountable trials → 0 · H none of its own · D the simulator would need L2 → 1.
- **F8.5:** C inherits its components' costs · E > 20 trials · D the shortest component (perp).
- **F8.6:** C thousands of trades per day; maker ≈ 4 bps vs spread 0.0016 bps (derived / measured, nb 07) · E impossible
  without an order-book simulator.
- **F8.7:** C ≈ 30 bps per cycle, many cycles (derived) · E the candles invent opportunities.
- **F8.8:** C seconds–minutes · E no L2 history.
- **F8.9:** C weekly 20.9% · E dozens of metrics → 1 · D not measured → 1 literal.
- **F8.10:** C ~30 listings × 0.40% ≈ 12% (assumed "dozens") · E listings pooling coins → 1; halving n = 2 → 0.
- **F8.11:** C no fee table → 0 · E outside protocol v1.0.

### Second independent scorer

A second scorer (blind, same rubric and rules) gave the same score on **20 of 29** cards. Differences resolved:
F4.3 was adjusted (E 3 → 2: the card does not commit fixed trials; H3); F4.5, F6.2, F6.4, F7.2, F7.5 and F8.5 were
kept, with a written reason; F8.4 and F8.10 are out in both cases.

---

## Phase 4 trio

**Backtester tests, not bets.**

| Model | Minimal variant (fixed 2026-12-09) | What it tests in the backtester | Trials |
|---|---|---|---|
| F4.1 | Price vs fixed SMA(20) (N8), BTCUSDT spot 1d, long/flat, development window | Known-answer test: reproduce what was seen (out-of-sample 0.78 and 4,149 USDT; 89th percentile against its random benchmark) within a tolerance fixed by the Phase 4 card | 0 new if the rule and the data are identical |
| F4.2 | TSMOM, N = 20 days fixed on 2026-12-09, daily review, long/flat, same data | Twin of F4.1: very different results = bug | +1 |
| F4.4 | z-score = distance of the price to its SMA(20) in units of 20-day σ (past only); buy at z ≤ −2, exit at z ≥ 0 (conventional threshold, assumed); long/flat, spot 1d | Asymmetric entry/exit, rare signals, rolling σ without look-ahead; if it comes out "inconclusive" by N5, it is still useful | +1 |

BTC spot 1d trial counter after Phase 4: ≥ 18 → ≥ 20 (DSR hurdle (expected max Sharpe of N trials, derived) ≈ 0.76 → ≈ 0.78). The verdict is about the
backtester, not about the strategy. None of the three is spot → perp.

---

## Phase 5 shortlist

In order.

| # | Model | Dataset | Trial budget / DSR hurdle (expected max Sharpe of N trials, derived) | What would refute it | Spot → perp |
|---|---|---|---|---|---|
| 1 | F6.1 Funding carry (includes F5.4 as a trial) | BTC and ETH: spot + Binance USDⓈ-M perp; 8 h funding since 2019-09-10; mark since 2019-12-23 (measured); walk-forward ~4.2 years, SE ≈ 0.49; pooling BTC and ETH | ≤ 4 (exit rule 1 + up to 3 entry thresholds). Counter from 1: N = 4 → 0.52; inheriting 18: N = 22 → 0.95 | Funding − two-leg costs ×2 − negative periods ≤ 0 in walk-forward; one event wipes out the accumulated gains (worst DD in USDT); DSR < 0.95 with the declared N; < 30 round trips pooled → inconclusive (assumed ≈ 34, little margin) | Always crosses; "does the perp counter start at 1?" applies here → resolve in v1.1 before the first trial |
| 2 | F6.2 Extreme funding | Signal: Binance funding since 2019-09-10; trade: BTC and ETH spot 1d long/flat; ~4.2 years | ≤ 4 (threshold and exit; overlay version = 2 of those 4). BTC spot counter: ≥ 20 + 4 = N 24, SE 0.49 → ≈ 0.97 | Return after an extreme not different from normal with costs ×2; everything from one period (2021–2022); < 30 events pooling BTC and ETH → inconclusive (assumed ≈ 50 from "6 per year") | Perp signal traded on spot → spot counter (interpretation rule 3) |
| 3 | F8.1 Linear/logistic regression | BTC spot 1d since 2017 (measured); spot features only (≤ 5, each with a card); monthly label fixed on 2026-12-09 | 5 (regularization × 1 set × 1 label). Inherits the counter: ≥ 20 + 5 = N 25, SE 0.412 → ≈ 0.82 | Does not beat the best single feature nor equal weights out-of-sample; DSR < 0.95 | Spot; with a perp feature → ~4.2 years and interpretation rule 3 |
| 4 | F4.3 Breakouts | BTC spot 1d since 2017 (measured) | ≤ 4 (entry/exit N fixed; holding committed in the prior card). ≥ 20 + 4 = N 24 → ≈ 0.82 | Return after a breakout no better than any other day with costs ×2; almost the same as F4.1/F4.2 (adds nothing); DSR < 0.95 | Spot long/flat; the short version would be perp (outside this list) |
| C1 | F7.3 Trend filter (conditional) | Spot MA200 (measured) | 2 (MA200 + ±2% band, fixed in advance), added to the counter of the signal underneath | With filter = without filter within the error, on the same signal; improvement from a single period | If it sits on the carry, it crosses (inherits its counter) |
| C2 | F7.2 σ filter (conditional) | No new data (measured) | 2 (simple σ, one window and one threshold fixed in advance; GARCH = another trial) | As C1; all the improvement comes from the regime change 4.40% → 2.20% (n ≈ 1) | Does not cross unless σ is read from the perp |

*Protocol v1.1 note on rows 1 and 2 (2026-12-10): rule 3 is kept (5.2.e (a)); F6.1 carry, if delta-neutral,
uses its own counter from ≥ 1 (5.2.e (b)); F6.2 trades spot and uses the directional counter, now ≥ 21 plus its
variants. The numbers in the table are unchanged.*

*Protocol v1.3 note (2026-12-21): the "≥ 21" above is the value at v1.1. Current values are only in
`experiments/trial-counter.md`.*

- The overlays are not tested until their signal passes on its own; they spend no trials before that.
- Total budget ≈ 17 new trials on three datasets (+ overlays only if their signal passes). DSR ≥ 0.95 asks for much
  more than these thresholds (≈ 1.44+ on spot, derived in notebook `21`).
- For Phase 5, three things to write: (1) resolve the perp counter in v1.1 before the first carry trial; (2) each
  prior card commits the frequency and the counting unit (change vs round trip); (3) the open questions (SMA(20),
  SMA search, "near the high") still belong to Phase 5 and add to the counter if touched.

Outside the list, and how they would come back: F5.1 (first to enter with a historical record of listings); F6.3 (if
F6.1 fails for a perp-specific reason + a metadata mini-audit); F7.1 (with/without check once the backtester exists);
F7.4 (the global kill switch goes with everything that reaches real money); F5.2, F4.5, F5.3, F8.2, F8.3 (what their
card says).

---

## Perps and leverage

Perps: yes, at 1x, as a hedge leg (carry) or a short leg (cross-asset). No leverage in protocol v1.0; any change = a
new protocol version (N10). Spot has no leverage; margin on spot (a loan from the exchange) is not in the protocol.
Volatility targeting with exposure > 1 is capped at 1x. Seen in Phase 1: at 10x, liquidation comes at ≈ −9.6%.

---

## Model cards

29 draft cards, grouped by family. Each common block appears once, at the start of its group. The score line under
each title comes from [Results](#results); "Target phase" is the M9 status of that table.

### Common blocks (M4–M6)

- **Spot (M4):** Binance spot 1d/1h since 2017-08-17, complete; 1h with 128 h missing in 2017–2018 (worst gap 33 h,
  2018-02-08) (measured). Walk-forward 5.92 years: SE 0.412, one-tailed significance threshold (z × SE) 0.677, DSR hurdle (expected max Sharpe of N trials, derived)
  with N = 18 0.762; DSR ≥ 0.95 with N = 18 ≈ 1.44 (≈ 1.7 with autocorrelation (derived by hand: floor × 1.2, assumed; not in nb 21)) (derived). N5: holding ≤ 72 days (f = 1)
  or ≤ 36 (f = 0.5) (derived). Cost drag ×2 spot: 1 day 146%, 1 week 20.9%, 1 month 4.8% (f = 1) (derived).
- **Perps (M5, M6):** Binance USDⓈ-M since 2019-09-08; Bybit linear since 2020-03-25; 8 h funding since 2019-09-10;
  Binance mark since 2019-12-23; Bybit ETHUSDT 145 days of funding without candles (measured). Survivorship (floor):
  Binance spot 258/793 retired; USDⓈ-M 136/913; Bybit perps 319 closed; Bybit spot does not expose them; Binance
  serves `BREAK` candles; 2020 listings on Binance spot, 63% retired (measured). Cost drag ×2 perp per leg: daily
  73%, weekly 10.4%, monthly 2.4% (derived). Sharpe needed for DSR ≥ 0.95 after 2 years of training (nb 21, Table 5b): 0.83 if the perp
  counter starts at 1, 1.76 if it inherits 18 (derived). Measured spread negligible (0.0016 bps, BTC spot; notebook 07 / `src/costs.py`, one 45-min window, a
  lower bound); the spread of small coins not measured.
- **Current perp assumptions:** funding on mark and execution on last (assumed → Phase 6); v1.0 only 1x
  (`from_position`); isolated-margin discount (open question); exchange risk outside the backtest.
- **Spot → perp nuance and "does the perp counter start at 1?":** noted in every card that crosses; unresolved.
- **Hand-derived figures used in the cards** (verified by independent arithmetic; none changes rank): DSR hurdle (expected max Sharpe of N trials, derived)
  (SE 0.412) N = 38 ≈ 0.89, N = 45 ≈ 0.92, N = 118 ≈ 1.07, N = 186 ≈ 1.13, N = 1,018 ≈ 1.34; SE with perps (~4.2
  years) ≈ 0.49; walk-forward with Bybit OI ~3.3 years; weekly rotation 10% / 50% / 100% on perp ×2 ≈ 1.0% / 5.2% /
  10.4%; two legs 30.02 bps ≈ 3.0 USDT per cycle (6.0 ×2) → minimum basis ~0.60%; funding 0.01%/8h = 10.95% per year
  ≈ 110 USDT, −0.01% for 3 months ≈ −27 USDT; weekly cell ×2 ≈ 20.8% (52 weeks; the 20.9% of notebook `21` uses
  365/7).

### Single-asset (M4)

#### F4.1 · Moving-average crossover

Score: 76.7 (C2 · E3 · H3 · D3 · P0)

| Field | Content |
|---|---|
| Name & family | Price vs SMA, or short SMA vs long SMA · Trend |
| Economic hypothesis | Behavioral (under-reaction, then FOMO) + a possible premium for holding through drops. Who loses: whoever sells early or buys late. Refuted if: it does not beat buy & hold in USDT with the same exposure in walk-forward, DSR < 0.95 with the true N, or the gain comes from one episode |
| Alpha or overlay | Alpha |
| Complexity (1–5) | 1 |
| Data | Binance spot 1d since 2017-08-17 (measured) |
| Frequency & costs | Weeks–months (assumed). Monthly ×2: 4.8% (f = 1), ≈ 2.4% (f ≈ 0.5) (derived) |
| Statistical assumptions | Positive autocorrelation at weeks–months (at 1d almost zero: seen); stable parameter (it was not: seen); heavy tails (kurtosis 15.5) |
| Evaluability | N5 likely with holding ≤ 36 days. Own trials 1 (fixed) or ≥ 20 (search). Inherits counter ≥ 18 → DSR ≥ 0.95 asks for ≈ 1.44+ |
| Typical biases | Choosing the length by looking; executing on the same candle (look-ahead); dependence on 2017 and 2020–21 |
| Prior evidence | Seen: SMA(20) place 10/12, 89th percentile, 0.78 and 4,149 USDT; SMA(40) 1.21 ± 0.35, DSR 0.943 (N = 18); search 0.97 ± 0.41, 7,310 vs 12,595 USDT. Published, not verified here: moving averages on futures/stocks, weaken after publication |
| Portfolio value | Almost identical to what was seen |
| Spot → perp nuance | Only if long/short → perp; counter 1 or 18 unresolved |
| Target phase | Phase 4 trio (backtester test). Card: minimal variant = one fixed SMA (N8: SMA(20)) |

*Phase 4 note (2026-12-10): the fixed SMA(20) trial was already counted in notebook 17, so experiment 22 (a
reproduction) added +0 ([`experiments/trial-counter.md`](../experiments/trial-counter.md)). Perpetual counter: see
protocol v1.1, 5.2.e.*

#### F4.2 · TSMOM

Score: 76.7 (C2 · E3 · H3 · D3 · P0)

| Field | Content |
|---|---|
| Name & family | Long if the N-day return > 0 · Trend |
| Economic hypothesis | Behavioral + a possible risk premium. Who loses: contrarians and late buyers. Refuted if: as F4.1, and not distinguishable from the crossover with a similar N |
| Alpha or overlay | Alpha |
| Complexity (1–5) | 1 |
| Data | As F4.1 (measured) |
| Frequency & costs | Monthly review: ≤ 4.8% ×2 (derived); daily review near zero flip-flops (assumed) |
| Statistical assumptions | As F4.1; the sign of the return is noisy with heavy tails |
| Evaluability | As F4.1; own trials 1 with a fixed N; highly correlated with the crossover → in practice it shares the counter 18 |
| Typical biases | As F4.1; choosing N "as in the paper" after seeing the data |
| Prior evidence | Published, not verified here: traditional futures and crypto studies. Seen: only relatives (SMA) |
| Portfolio value | Almost identical to what was seen |
| Spot → perp nuance | The classic long/short version = perp |
| Target phase | Phase 4 trio (backtester test). Card: minimal variant = one N fixed in advance, long/flat |

#### F4.3 · Breakouts (breakout / Donchian)

Score: 56.7 (C0 · E2 · H3 · D3 · P1)

| Field | Content |
|---|---|
| Name & family | Breaking the N-day high/low · Trend |
| Economic hypothesis | Behavioral and structural (anchoring to highs, clustered stops). Who loses: whoever sells at the high, forced shorts. Refuted if: the return after a breakout is no better than any other day, with costs |
| Alpha or overlay | Alpha |
| Complexity (1–5) | 2 (entry N and exit N) |
| Data | As F4.1 (measured) |
| Frequency & costs | Weeks (assumed): between 20.9% (weekly) and 4.8% (monthly) ×2, f = 1; less with f < 1 (derived) |
| Statistical assumptions | As F4.1; heavy tails both help and hurt |
| Evaluability | N5 depends on N. Own trials 1–4 (fixed), double if searched. Shares the counter with trend |
| Typical biases | A high that includes today's candle (look-ahead); N chosen by looking |
| Prior evidence | Seen: "near the high" 34.7 bps t+1, 42 episodes, p 0.14–0.19. Published, not verified here: "turtle"-type rules |
| Portfolio value | Similar to what was seen |
| Spot → perp nuance | Short on breaking the low = perp |
| Target phase | Shortlist #4 |

#### F4.4 · Short-term reversal (z-score / RSI / Bollinger)

Score: 70.0 (C0 · E3 · H3 · D3 · P2)

| Field | Content |
|---|---|
| Name & family | Buy the "excessive" drop, exit on the way back · Reversal |
| Economic hypothesis | Liquidity provision to forced/impatient sellers. Who loses: the seller in a hurry. Refuted if: the return after an extreme drop is not higher than normal with costs ×2, or only in one period |
| Alpha or overlay | Alpha |
| Complexity (1–5) | 2 (RSI/Bollinger/z = variants of the same model → trials) |
| Data | Spot 1d (measured); 1h with 128 h missing (measured); no trades nor L2 |
| Frequency & costs | What weighs most. 1 day: 146% spot / 73% perp ×2; 1 week: 20.9% / 10.4% (derived) |
| Statistical assumptions | Stationarity of the distance to the mean; the σ regime change 4.40% → 2.20% (seen) breaks fixed thresholds; short negative autocorrelation only as a hint (VR 0.881, seen) |
| Evaluability | Plenty of round trips; the problem is costs. Own trials 10–30 if searched |
| Typical biases | 3 indicators as "3 models"; threshold chosen by looking; σ from the whole sample (look-ahead) |
| Prior evidence | Published, not verified here: short-term reversal in stocks; crypto mixed. Seen: the VR hint |
| Portfolio value | Same asset, another horizon and another source; the only M4 model that goes against the trend |
| Spot → perp nuance | Perp halves the cost (73% vs 146%), but it crosses: counter 1 or 18 |
| Target phase | Phase 4 trio (backtester test). Card: minimal variant = one indicator, threshold fixed in advance, slow horizon (days–weeks) |

*Phase 4 note (2026-12-10): the z-score definition used is the one fixed in
[card 24](../experiments/24_f44_zscore.md), section 4 and section 8 (σ of the price over 20 closes including day t,
ddof 1, entry ≤ −2, exit ≥ 0, state carried; bars passed to the rule start on 2017-08-17 (card 24, section 4); the
state starts at the first bar where SMA20 and σ exist, with previous state 0 and the rule applied on that bar (card
24, section 8); σ = 0 keeps the state). Any other definition is another trial.*

#### F4.5 · Calendar (day of the week, hour of the day)

Score: 46.7 (C0 · E1 · H2 · D3 · P2)

| Field | Content |
|---|---|
| Name & family | Long only in certain cells of the clock · Calendar |
| Economic hypothesis | Weak structural (liquidity hours, funding hour). Who loses: vague. Refuted if: the pattern does not repeat outside the window where it was found |
| Alpha or overlay | Alpha (or an hour filter = overlay, M7) |
| Complexity (1–5) | 1 per cell, 168 cells |
| Data | Spot 1h (measured; 128 h missing in 2017–2018) |
| Frequency & costs | One weekly cell ≈ 20.8% ×2 spot; one daily hour = 146% (derived by hand) |
| Statistical assumptions | Stable pattern; independent cells (they are not) |
| Evaluability | With one fixed cell: plenty of round trips. Search = 168 trials: DSR hurdle (expected max Sharpe of N trials, derived) ≈ 0.76 → ≈ 1.13 (derived by hand) |
| Typical biases | Multiple comparisons; time zones |
| Prior evidence | Seen: Sunday 22–23 UTC (unresolved). Published, not verified here: day-of-week effects in BTC, mixed |
| Portfolio value | Another horizon, little capital at work |
| Spot → perp nuance | Only if traded on perp or if the hypothesis is the funding hour |
| Target phase | Not selected |

### Cross-asset (M5)

All four cross to perp. Common blocks: [Common blocks (M4–M6)](#common-blocks-m4m6).

#### F5.1 · Cross-sectional momentum

Score: 56.7 (C1 · E1 · H3 · D1 · P3)

| Field | Content |
|---|---|
| Name & family | Long the k strongest, short the k weakest; weekly/monthly rebalance · Cross-asset |
| Economic hypothesis | Behavioral (attention and new money chase the fashionable coins; slow diffusion). Who loses: whoever holds laggards or sells strong coins early. Refuted if: strong − weak ≤ 0 with costs ×2 in a point-in-time universe, or it disappears when retired coins are included |
| Alpha or overlay | Alpha |
| Complexity (1–5) | 3 (universe, window, k, rebalance) |
| Data | Perp candles per coin (measured); point-in-time universe not available; survivorship unresolved (floor measured) |
| Frequency & costs | Weekly 50% → 26×/year ≈ 2.6% perp, ≈ 5.2% ×2 (derived; rotation assumed) |
| Statistical assumptions | Stable ranking; cryptos highly correlated (assumed); heavy tails in small coins |
| Evaluability | Plenty of round trips; ~4.2 years of walk-forward, SE ≈ 0.49 (derived by hand). Own trials 3–12. Counter 1 or 18 |
| Typical biases | Survivorship (favors the model); today's list; tiny coins with unmeasured spread; look-ahead in the rebalance |
| Prior evidence | Published, not verified here: stocks and crypto studies. Seen: nothing |
| Portfolio value | Another source (neutral) if long/short; long only ≈ BTC beta |
| Spot → perp nuance | Crosses (short leg) |
| Target phase | Not selected; first to enter if a point-in-time universe exists. Card: requirement = point-in-time universe |

#### F5.2 · Cross-sectional reversal

Score: 48.3 (C0 · E1 · H3 · D1 · P3)

| Field | Content |
|---|---|
| Name & family | Long the biggest losers, short the biggest winners (day/week) · Cross-asset |
| Economic hypothesis | Liquidity across coins (short-term flows push too far). Who loses: whoever trades in a hurry. Refuted if: the relative rebound ≤ costs ×2 of both legs |
| Alpha or overlay | Alpha |
| Complexity (1–5) | 3 |
| Data | As F5.1 |
| Frequency & costs | What weighs most: daily 73% ×2 per leg; weekly 10.4% per leg (derived) |
| Statistical assumptions | Short negative relative autocorrelation; small differences compared with costs (assumed) |
| Evaluability | Plenty of round trips; trials as F5.1 |
| Typical biases | Those of F5.1 + spread bounce in small coins |
| Prior evidence | Published, not verified here: reversal in stocks; crypto mixed. Seen: nothing |
| Portfolio value | Another source, another horizon; opposite to F5.1 in the short run |
| Spot → perp nuance | Crosses |
| Target phase | Not selected |

#### F5.3 · Cointegrated pairs

Score: 35.0 (C0 · E1 · H1 · D1 · P3)

| Field | Content |
|---|---|
| Name & family | Two "tied" coins (e.g. ETH/BTC); when the distance opens → long the cheap one, short the expensive one · Cross-asset |
| Economic hypothesis | Weak in crypto: what ties two coins together? The strong mechanism (the same asset wrapped or elsewhere) is already arbitrage (out). Who loses: vague. Refuted if: the leash does not hold out-of-sample |
| Alpha or overlay | Alpha |
| Complexity (1–5) | 3 (pair, hedge-ratio window, thresholds) |
| Data | BTC and ETH on Binance spot (measured, among the 16 series of notebook `20`); perps since 2019 |
| Frequency & costs | Weekly ≈ 10.4% ×2 per leg, ≈ 20.8% for both (derived by hand; holding assumed) |
| Statistical assumptions | Stable cointegration — seen: BTC perp–spot without cointegration in 2022–2023; moving hedge ratio |
| Evaluability | Round trips likely. 30 coins = 435 pairs: choosing "the best" = 435 trials |
| Typical biases | Hedge ratio from the whole sample; pairs chosen by looking; survivorship |
| Prior evidence | Published, not verified here: pairs in stocks, they decay. Seen: perp–spot without cointegration |
| Portfolio value | Another source (neutral) if the leash existed |
| Spot → perp nuance | Crosses |
| Target phase | Not selected. Card: if it ever enters, a single pair fixed in advance |

#### F5.4 · Perp–spot basis

Score: 53.3 (C0 · E1 · H3 · D2 · P3)

| Field | Content |
|---|---|
| Name & family | Perp expensive vs spot → short perp + long spot, close on convergence · Cross-asset (bridge to M6) |
| Economic hypothesis | Structural (leveraged traders pay a premium; arbitrage limited by capital and risk). Who loses: the impatient leveraged trader. Refuted if: the basis does not converge faster than what the two legs cost |
| Alpha or overlay | Alpha |
| Complexity (1–5) | 2 |
| Data | Overlapping spot and perp since 2019-09-08; mark since 2019-12-23 (measured). No L2: we do not know whether both prices were executable at the same time (assumed) |
| Frequency & costs | 30.02 bps ≈ 3.0 USDT per cycle (6.0 ×2); the basis must open > ~0.60% to break even at ×2 (derived by hand) |
| Statistical assumptions | Stationary basis — seen: no cointegration in 2022–2023; it opens in panics |
| Evaluability | Plenty of round trips if intraday; ~4.2 years; trials 1–4; counter 1 or 18 |
| Typical biases | Non-simultaneous prices; last vs mark; executing at the candle price; if it goes down to seconds = arbitrage (out) |
| Prior evidence | Published, not verified here: wide basis in bull periods. Seen: no cointegration |
| Portfolio value | Another source (neutral); overlaps with F6.1 |
| Spot → perp nuance | The one that crosses most (both datasets at once); only a positive basis is tradable (no short on spot) |
| Target phase | Inside F6.1 as a trial (interpretation rule 2) |

### Derivatives (M6)

All four cross to perp. Common blocks: [Common blocks (M4–M6)](#common-blocks-m4m6).

#### F6.1 · Funding carry (long spot + short perp)

Score: 70.0 (C2 · E1 · H3 · D2 · P3)

| Field | Content |
|---|---|
| Name & family | Cash-and-carry; funding is collected · Derivatives / carry |
| Economic hypothesis | Risk premium. Who pays: leveraged longs (convenience, capital). It stops paying with less appetite for leverage or more competing capital (decay). Refuted if: funding − costs ×2 − negative periods ≤ 0 in walk-forward, or one event erases the accumulated gains |
| Alpha or overlay | Alpha (carry, no direction) |
| Complexity (1–5) | 2 |
| Data | Funding, spot and perp since 2019-09; mark since 2019-12-23 (measured) |
| Frequency & costs | The cheapest: 1 cycle/year ≈ 0.60% ×2; 4 cycles ≈ 2.4% (derived by hand; cycles assumed) |
| Statistical assumptions | Persistence of the funding sign (funding by period: open question); left tail (a high Sharpe can hide risk) |
| Evaluability | Always on, it has almost no round trips → "inconclusive" by N5 (resolved in interpretation rule 1). Trials 1 (always on) or 2–4 (exit rule) |
| Typical biases | Funding without subtracting both legs; liquidation of the short leg in rallies; a single exchange; mark/last misaligned |
| Prior evidence | Seen: funding per year (notebook `13`). Published, not verified here: high carry/basis in bull markets, compressing |
| Portfolio value | Another source (carry, neutral) |
| Spot → perp nuance | Crosses (both datasets) |
| Target phase | Shortlist #1 |

#### F6.2 · Extreme funding as a contrarian signal

Score: 65.0 (C2 · E1 · H3 · D2 · P2)

| Field | Content |
|---|---|
| Name & family | Extreme funding → bet against it; or buy spot with very negative funding · Derivatives / positioning |
| Economic hypothesis | Behavioral and structural (crowded positions → fragility → liquidations). Who loses: late leveraged traders. Refuted if: the return after an extreme is not different from normal with costs ×2 |
| Alpha or overlay | Alpha (or an overlay that switches off trend, M7) |
| Complexity (1–5) | 2 |
| Data | Funding since 2019-09-10 (measured); spot since 2017, but the signal only since 2019 |
| Frequency & costs | Few events: e.g. 6 × 0.40% ≈ 2.4% ×2 spot (derived by hand; events assumed) |
| Statistical assumptions | "Extreme" is not stationary (funding by period); a percentile from the whole sample = look-ahead |
| Evaluability | N5 risk (rare events; not counted now = snooping). Relative of "near the high" (42 episodes, seen). Trials 4–9 |
| Typical biases | Threshold chosen with famous episodes (May 2021, November 2022); global percentile |
| Prior evidence | Published, not verified here: isolated cases. Seen: funding per year (notebook `13`) |
| Portfolio value | Same asset, another source (positioning) |
| Spot → perp nuance | Crosses: perp signal, trade on spot → spot counter (interpretation rule 3) |
| Target phase | Shortlist #2 |

#### F6.3 · Quarterly futures basis

Score: 65.0 (C2 · E1 · H3 · D1 · P3)

| Field | Content |
|---|---|
| Name & family | Long spot + short quarterly future until expiry · Derivatives / carry with a date |
| Economic hypothesis | Risk premium with contractual convergence at expiry (if the exchange survives). Who pays: whoever wants leveraged exposure with a date. Refuted if: annualized basis ≤ costs ×2 |
| Alpha or overlay | Alpha (carry) |
| Complexity (1–5) | 2 |
| Data | Not measured: notebook `20` did not audit quarterlies nor expired contracts |
| Frequency & costs | 4 cycles/year ≈ 1.2%, ≈ 2.4% ×2 assuming perp fees (assumed); settlement fee at expiry not measured |
| Statistical assumptions | Contractual convergence; in between, the basis can widen and call for margin |
| Evaluability | Derived in notebook `21`: quarterly = 23.7 round trips < 30 → "inconclusive" (N5); only by pooling assets. Trials 1 |
| Typical biases | Contract survivorship; mixing quarterly with perp |
| Prior evidence | Published, not verified here: high basis in 2020–2021, then compressed. Seen: nothing |
| Portfolio value | Another source (carry), overlaps with F6.1 and F5.4 |
| Spot → perp nuance | Crosses to a third dataset (futures with expiry) |
| Target phase | Not selected (same return source as F6.1; data not measured) |

#### F6.4 · OI and liquidation cascades

Score: 35.0 (C0 · E0 · H3 · D1 · P2)

| Field | Content |
|---|---|
| Name & family | High OI + sharp move: (a) follow the cascade or (b) buy when it ends · Derivatives / forced flow |
| Economic hypothesis | Structural (forced selling pushes too far). Who loses: the liquidated. Refuted if: after a cascade, behavior is not different from normal with costs. (a) and (b) are opposites: 2 models or 2 trials |
| Alpha or overlay | Alpha (or a "do not open with high OI" overlay, M7) |
| Complexity (1–5) | 4 |
| Data | Partial OI (measured): Bybit since 2020 (BTC continuous since 2020-08-04); Binance files since 2020-09-01, duplicated timestamps, not audited; Binance API useless. Liquidation history: not measured. Published, not verified here: partial public liquidation feeds |
| Frequency & costs | Hours–days, few events; cost drag depends on the events (assumed); intraday spot 20 bps (40 ×2) |
| Statistical assumptions | Rare tail events; non-stationary OI |
| Evaluability | Unknown events (not counted: snooping); high N5 risk; ~3.3 years of walk-forward (derived by hand). Trials 4–10 |
| Typical biases | "Cascade" defined with the famous ones; duplicated timestamps; liquidations underestimated |
| Prior evidence | Published, not verified here: case analyses. Seen: nothing |
| Portfolio value | Another source (forced flow), short horizon |
| Spot → perp nuance | Crosses |
| Target phase | **Out** (E filter: no prior event count) |
| What it would take | not filled (card drafted before scoring; out by the E filter) |

### Overlays (M7)

**Common block (M7):**

- Data: Binance spot 1d/1h since 2017-08-17, complete; 1h with 128 h missing (measured). σ and MA200 come from the
  same candles.
- Already seen (open): log σ 69.4% per year; daily σ regime change 4.40% → 2.20%; GARCH magnet 77.5%; σ 1h ≠ σ 1d
  (VR 0.881).
- Phase 1 (seen): volatility targeting lowers DD by ~0.6 pp only with σ streaks, hurts without them, reacts late
  (notebook `11`). MA200: 33 episodes, median 5.5 days; with a ±2% band, 17 (58/41 days); t+1 return above 16.4 bps
  vs below 3.9, ~1 SE, not distinguishable; σ terciles from the whole sample change 36.4% of the labels; expanding vs
  rolling disagree on 31.3% of the days; 65 vs 33 changes (assumed 650 vs 330 bps) (notebook `10`). Stop with 100
  bps of slippage: ruin 33% → 54%; 10× liquidation ≈ −9.6% (notebook `11`).
- Own costs: weekly rebalance 10% ≈ 2.1% ×2, 50% ≈ 10.4% ×2 on spot; perp half of that (derived by hand).
- Evaluation: the same signal with overlay vs without overlay in the same walk-forward. N5 = that of the signal.
  The overlay inherits the signal's counter and adds its own trials. On BTC spot: DSR hurdle (expected max Sharpe of N trials, derived) 0.762 (N = 18), ≈ 0.89
  (N = 38), ≈ 0.92 (N = 45) (derived).
- Reporting: an improvement in one figure that worsens another = "mixed" (N7).

#### F7.1 · Volatility targeting (`src/sizing.py`)

Score: 50.0 (C0 · E2 · H2 · D3 · P1)

| Field | Content |
|---|---|
| Name & family | Exposure = target σ ÷ recent σ (past only), with a cap · Sizing overlay |
| Economic hypothesis | Not a return source; a statistical regularity: σ has memory and return does not rise in proportion. Nobody loses on the other side. Refuted if: with the same signal it neither lowers DD nor raises the Sharpe out-of-sample, or the improvement comes only from the σ regime change |
| Alpha or overlay | Overlay |
| Complexity (1–5) | 2 (window, target, cap) |
| Data | Common block (measured) |
| Frequency & costs | Weekly rebalance 10–50% ≈ 2.1–10.4% ×2 on spot (derived by hand; adjustment assumed). No-rebalance bands lower it, but they are another parameter |
| Statistical assumptions | Clustered σ; stable σ → return relation (assumed); heavy tails: recent σ underestimates jumps |
| Evaluability | N5 of the signal. Own trials 3–9. On BTC spot it adds to the ≥ 18 |
| Typical biases | σ from the whole sample; target chosen by looking at the final DD; crediting it with the 4.40 → 2.20 regime change |
| Prior evidence | Seen: ~0.6 pp of DD with streaks, hurts without them (notebook `11`). Published, not verified here: raises the Sharpe in stocks/futures; null in some assets |
| Portfolio value | Not another source; equalizes risk across strategies |
| Spot → perp nuance | Only if exposure > 1 → perp (v1.0 only 1x; capped at 1x) |
| Target phase | Not selected; already in `src/sizing.py` (with/without check once the backtester exists) |

#### F7.2 · σ filter (simple σ or GARCH)

Score: 75.0 (C3 · E2 · H2 · D3 · P1)

| Field | Content |
|---|---|
| Name & family | Switch off/reduce the signal with high σ (or the reverse) · Regime overlay |
| Economic hypothesis | Weak: high σ comes with drops and whipsaws. Who loses: nobody clear. Refuted if: the signal does not perform worse in high σ out-of-sample, or everything comes from one period |
| Alpha or overlay | Overlay |
| Complexity (1–5) | 2 (simple σ); 3 (GARCH) |
| Data | Common block (measured) |
| Frequency & costs | Each regime change = one side (10 bps, from 65 changes = 650 bps seen in nb 10); a round trip = 2 changes = 20 bps, 40 bps ×2 on spot; depends on the whipsaw (65 vs 33 changes, seen in notebook `10`) |
| Statistical assumptions | Regime change 4.40% → 2.20% (seen): a fixed threshold goes stale; expanding vs rolling 31.3% in disagreement (seen); GARCH magnet 77.5% (seen, open) |
| Evaluability | N5 of the signal, with fewer trades. Own trials 4–12. σ vs GARCH = 2 trials, not 2 models |
| Typical biases | Terciles from the whole sample (36.4%, seen); one regime change = n ≈ 1; acting on the same close |
| Prior evidence | Seen: notebook `10` (descriptive only, no P&L). Published, not verified here: GARCH forecasts σ; filtering by σ, mixed |
| Portfolio value | Not another source |
| Spot → perp nuance | Does not cross, unless σ is read from the perp |
| Target phase | Shortlist, conditional overlay C2; cost via proxy (assumed) |

#### F7.3 · Trend filter

Score: 75.0 (C3 · E2 · H2 · D3 · P1)

| Field | Content |
|---|---|
| Name & family | Trade the signal only above (or below) the MA200 · Regime overlay (direction) |
| Economic hypothesis | Reversal and carry suffer in strong trends; the filter switches them off there. Refuted if: with and without filter equal out-of-sample |
| Alpha or overlay | Overlay only on top of another signal. "Buy & hold only above the MA200" is F4.1 (counter ≥ 18) |
| Complexity (1–5) | 2 (length + band) |
| Data | Common block (measured) |
| Frequency & costs | Seen (notebook `10`): 33 episodes, median 5.5 days; with a ±2% band, 17 (58/41 days). Each regime change = one side (10 bps, from 65 changes = 650 bps seen in nb 10); a round trip = 2 changes = 20 bps, 40 bps ×2 on spot |
| Statistical assumptions | Strategies behave differently depending on direction (assumed); MA200 lag |
| Evaluability | N5 of the signal underneath. Own trials 2–6. Another length = another trend trial |
| Typical biases | 200 "because it is famous" after looking; band chosen by looking at the whipsaw |
| Prior evidence | Seen: t+1 above 16.4 vs below 3.9 bps, ~1 SE (notebook `10`). Published, not verified here: MA200 filters in stocks |
| Portfolio value | Similar to what was seen |
| Spot → perp nuance | Crosses if the signal underneath is a perp signal (carry) |
| Target phase | Shortlist, conditional overlay C1. Card: only after its signal passes on its own |

#### F7.4 · Stops, drawdown limit and kill switch (lab rule 8)

Score: 50.0 (C0 · E2 · H2 · D3 · P1)

| Field | Content |
|---|---|
| Name & family | Stop per trade; DD limit that reduces/switches off; kill switch written in cold blood · Brake overlay |
| Economic hypothesis | It does not seek return: survival (ruin control). Refuted if: it does not lower DD/ruin vs the same signal, or it costs more than it saves |
| Alpha or overlay | Overlay |
| Complexity (1–5) | 1 (kill switch) to 2 (stop + limit) |
| Data | Common block (measured); daily candles do not see slippage (floor) |
| Frequency & costs | Tight stops multiply round trips; the kill switch is almost free (assumed) |
| Statistical assumptions | Continuous price (false: jumps, tails); liquidation by mark before the stop (10× ≈ −9.6%, seen) |
| Evaluability | The kill switch is not evaluated by Sharpe and adds no trials (interpretation rule 7). Stops/limits: own trials 3–6 if searched |
| Typical biases | Level chosen by looking at famous drops; backtest without slippage (ruin 33% → 54% with 100 bps, seen) |
| Prior evidence | Seen: notebook `11`. Published, not verified here: stops lower return in trend, help in reversal (mixed) |
| Portfolio value | Not another source; protects all of them |
| Spot → perp nuance | On perp, liquidation before the stop: crosses |
| Target phase | Not selected; the global kill switch goes with everything that reaches real money (Phase 6), outside the rubric |

#### F7.5 · Regime switch between strategies (regime switching)

Score: 41.7 (C0 · E1 · H2 · D3 · P1)

| Field | Content |
|---|---|
| Name & family | Trend → F4.1/F4.2; range → F4.4 · Combination overlay |
| Economic hypothesis | Each strategy wins in its own climate. Refuted if: it does not beat the fixed 50/50 portfolio of the same two out-of-sample |
| Alpha or overlay | Overlay |
| Complexity (1–5) | 4 |
| Data | Common block (measured) |
| Frequency & costs | Those of the two strategies + one round trip per regime change |
| Statistical assumptions | Regime detected in time (MA200 lags, vol targeting late: seen); regimes that repeat (few episodes in 8 years) |
| Evaluability | Only after each strategy passes on its own. 27 combinations → N = 45, DSR hurdle (expected max Sharpe of N trials, derived) ≈ 0.92 (derived by hand). N5 risk |
| Typical biases | Regimes from the whole sample; learning the two σ periods (n ≈ 1) |
| Prior evidence | Published, not verified here: Markov models, mixed. Seen: nothing |
| Portfolio value | Same asset; combines sources already catalogued |
| Spot → perp nuance | Crosses if any of them is a perp strategy |
| Target phase | Not eligible (interpretation rule 6) |

**Note · Fixed portfolio of strategies (not a card):** weights fixed in advance (50/50 or equal risk with F7.1) among
strategies that already passed on their own; 1 trial if the weights are equal; the fair rival of F7.5 and F8.5.

**Note · "Overlay" versions of M6:** F6.2 as an overlay = do not open trend with extreme funding; F6.4 as an overlay
= do not open with high OI. They are scored with their alpha card as 2 trials of the same model (interpretation rule 10).

### Machine learning (M8)

**Common block (ML, M8):**

- The model brings no hypothesis of its own: it inherits it from its features (each with a card or a reason written
  in advance; otherwise, hypothesis = 0).
- Data: spot candles only since 2017-08-17 (measured), ~3,000 days. With funding/mark: since 2019-09 / 2019-12 →
  walk-forward ~4.2 years, SE ≈ 0.49 (derived by hand). With OI: ~3.3 years. Each perp feature shortens the history
  of the whole model.
- Costs: set by the label horizon. Cost drag ×2 spot: daily 146%, weekly 20.9%, monthly 4.8%; perp half (derived).
- Evaluability: trial floor = combinations × features × labels × families (× seeds). On BTC spot, DSR hurdle (expected max Sharpe of N trials, derived): N = 118 → ≈ 1.07;
  N = 1,018 → ≈ 1.34 (derived by hand). Purged CV mandatory. ~60 days per parameter with 50 features.
- Seen: no ML.

#### F8.1 · Linear or logistic regression with features

Score: 58.3 (C0 · E3 · H2 · D3 · P1)

| Field | Content |
|---|---|
| Name & family | Weighted sum of features → expected return (linear) or probability of going up (logistic) · ML |
| Economic hypothesis | Those of its features, in a straight line. Refuted if: it does not beat the best single feature nor equal weights out-of-sample |
| Alpha or overlay | Alpha |
| Complexity (1–5) | 2–3 |
| Data | Common block |
| Frequency & costs | Weekly/monthly label: 20.9% / 4.8% ×2 spot (derived) |
| Statistical assumptions | Linear and stable relation; weakly correlated features (the trend ones are correlated); stationarity |
| Evaluability | Parameters = features + 1. Trials: feature sets × 3–5 regularization levels; 5 as a floor |
| Typical biases | Features built by looking; normalizing with the whole sample; overlapping labels without purging |
| Prior evidence | Published, not verified here: in stocks, small and unstable signals |
| Portfolio value | Same asset; combines sources already catalogued |
| Spot → perp nuance | Common block |
| Target phase | Shortlist #3. Card: ≤ 5 features with a card, regularization fixed in advance, monthly label |

#### F8.2 · Gradient boosting (LightGBM)

Score: 31.7 (C0 · E1 · H2 · D1 · P1)

| Field | Content |
|---|---|
| Name & family | Hundreds of small trees; each one corrects the previous one · ML |
| Economic hypothesis | Those of the features + their interactions. Refuted if: it does not beat F8.1 with the same features out-of-sample |
| Alpha or overlay | Alpha |
| Complexity (1–5) | 4 |
| Data | Common block. Natural version: cross-asset (30 coins × days) → crosses to perp and brings the unresolved point-in-time universe |
| Frequency & costs | Common block |
| Statistical assumptions | Interactions that repeat; it does not extrapolate outside the range seen |
| Evaluability | Parameters: thousands. A typical grid → 100+ trials (N = 118 → DSR hurdle (expected max Sharpe of N trials, derived) ≈ 1.07) |
| Typical biases | Grid tuned with the validation set; feature importance used to "improve"; leaks through overlapping labels |
| Prior evidence | Published, not verified here: in stocks with thousands of assets and decades; in crypto, high Sharpes with publication bias |
| Portfolio value | Same as F8.1 |
| Spot → perp nuance | Cross-asset always crosses |
| Target phase | Not selected |

#### F8.3 · Sequence models (LSTM / transformers)

Score: 35.0 (C0 · E1 · H1 · D3 · P1)

| Field | Content |
|---|---|
| Name & family | Networks that read the series in order and "remember" long patterns · Deep ML |
| Economic hypothesis | Vague ("there are patterns the features do not capture"); counterparty: nobody clear. Refuted if: it does not beat F8.1/F8.2 out-of-sample |
| Alpha or overlay | Alpha |
| Complexity (1–5) | 5 |
| Data | Spot 1h ~72,000 hours (derived by hand), 128 h missing (measured) |
| Frequency & costs | Hourly/daily → 146% ×2 spot (derived); only with a slow label |
| Statistical assumptions | Stable patterns over 8 years with one regime change; many data points per parameter (not met) |
| Evaluability | Parameters: tens of thousands to millions against ~3,000 days. Trials: architecture × size × rate × epochs × seed → hundreds |
| Typical biases | Stopping epoch chosen by looking at the validation set; trying seeds until it works |
| Prior evidence | Published, not verified here: many crypto papers, few with honest costs and walk-forward |
| Portfolio value | Same as F8.1 |
| Spot → perp nuance | Common block |
| Target phase | Not selected (phase decision D1: "maybe Phase 5") |
| What it would take | More data per parameter (many assets, or trades/L2); an F8.2 rival that has already passed; a trial budget fixed in advance, seeds included |

#### F8.4 · Reinforcement learning (RL)

Score: 5.0 (C0 · E0 · H0 · D1 · P0)

| Field | Content |
|---|---|
| Name & family | An agent learns a policy (buy/sell/wait) by trial and error in a simulator · ML |
| Economic hypothesis | None of its own. Refuted if: it does not beat a simple rule with the same inputs |
| Alpha or overlay | Alpha (and sizing at the same time) |
| Complexity (1–5) | 5 |
| Data | The simulator is our history: it replays ~3,000 days thousands of times and memorizes them. No impact nor L2 |
| Frequency & costs | It learns to exploit the cost model; costs ×2 in the simulator mandatory (assumed) |
| Statistical assumptions | My order does not move the price; stationary environment (false: seen) |
| Evaluability | Uncountable trials; not even the floor is reliable |
| Typical biases | Reward tuned by looking; it learns the simulator's flaws |
| Prior evidence | Published, not verified here: successes in games with perfect simulators; in trading, rarely replicated |
| Portfolio value | Undefined |
| Spot → perp nuance | Crosses if it trades short or with leverage |
| Target phase | **Out** (E filter + phase decision D1). Card: out (phase decision D1): no simulator other than the same past; uncountable trials |
| What it would take | A simulator that generates new, credible paths (book and impact); declarable trials; a case where size and execution matter. The closest: RL only for executing an already-tested signal (Phase 6+) |

#### F8.5 · Meta-model that combines signals

Score: 36.7 (C0 · E1 · H2 · D2 · P1)

| Field | Content |
|---|---|
| Name & family | Inputs = outputs of catalogued strategies; it learns how much weight to give each one (stacking) · ML / combination |
| Economic hypothesis | Those of the components + that their optimal weights change in a predictable way. Refuted if: it does not beat the fixed portfolio of the same strategies out-of-sample |
| Alpha or overlay | Learned combination overlay |
| Complexity (1–5) | 4 |
| Data | Those of the components; the shortest one sets the history |
| Frequency & costs | Those of the components + reallocating weights |
| Statistical assumptions | Few strategies, but highly correlated |
| Evaluability | Only after each component passes on its own. Trials = those of all components + those of the meta-model |
| Typical biases | Training on outputs of components optimized in the same window; choosing components by looking |
| Prior evidence | Published, not verified here: equal weights are usually hard to beat |
| Portfolio value | Combines sources already catalogued |
| Spot → perp nuance | Crosses if any component is a perp strategy |
| Target phase | Not eligible (interpretation rule 6) |

### Out of scope (M8)

**Common block (out, M8):**

- High-frequency data (measured, notebook `20`): trades only in bulk files (~51 GB Binance spot BTC, ~155 GB Bybit
  linear BTC; estimate); spot aggTrades API: rolling window of 730 days. L2, on-chain, sentiment and options: not
  audited.
- Costs: taker round trip 20.00 bps spot / 10.02 bps perp; perp maker ≈ 4 bps round trip (assumes a maker fill).
  Measured BTC spread (notebook 07 / `src/costs.py`, one 45-min window, a lower bound): perp maker ≈ 4 bps =
  ~2,500× the BTC spot spread (0.0016 bps); ~250× the perp spread (0.0162 bps).
- Five boxes: latency · infrastructure/capital · data (paid or revised) · tiny n · instrument outside the protocol.
  "Out" = not judgeable with what we have, not "doesn't work".

#### F8.6 · Market making and HFT

Score: 40.0 (C0 · E0 · H3 · D1 · P3)

| Field | Content |
|---|---|
| Name & family | Quote buy and sell at the same time and collect the spread (MM); react in milliseconds (HFT) · Microstructure |
| Economic hypothesis | Liquidity provision. Who loses: whoever crosses the spread in a hurry. Refuted if: spread collected − adverse selection ≤ fees |
| Alpha or overlay | Alpha |
| Complexity (1–5) | 5 |
| Data | Trades in bulk files (measured); L2 not measured; candles are useless |
| Frequency & costs | Thousands of trades per day. BTC spot spread 0.0016 bps (nb 07) vs maker ≈ 4 bps. Real MMs with zero or negative fees (published, not verified here) |
| Statistical assumptions | Order queue, latency, impact: invisible in candles |
| Evaluability | Impossible without an order-book simulator |
| Typical biases | Fill at the candle price; ignoring adverse selection |
| Prior evidence | Published, not verified here: firms with colocation |
| Portfolio value | Another source (service), uncorrelated |
| Spot → perp nuance | In both; crosses |
| Target phase | **Out** (E filter + phase decision D1). Card: out: latency + fees + data |
| What it would take | Maker fee ≤ 0 (volume of millions per month); a server next to the exchange; L2 + trades with a queue simulator; capital for inventory |

#### F8.7 · Cross-exchange and triangular arbitrage

Score: 40.0 (C0 · E0 · H3 · D1 · P3)

| Field | Content |
|---|---|
| Name & family | Buy where it is cheap and sell where it is expensive; BTC→ETH→USDT→BTC (triangular) · Arbitrage |
| Economic hypothesis | Structural: fragmented markets, slow capital. Who loses: whoever trades on the misaligned exchange. Refuted if: executable differences < costs of all legs |
| Alpha or overlay | Alpha |
| Complexity (1–5) | 4 |
| Data | Binance and Bybit candles (measured), but they do not say whether both prices were executable in the same second; L2 not measured |
| Frequency & costs | Triangular ≈ 30 bps per cycle (60 ×2). Cross-exchange: 20 bps per side on spot + withdrawals (not measured) |
| Statistical assumptions | Simultaneous execution; prior balance on both exchanges |
| Evaluability | Many events only with data at the second level; the candles invent opportunities |
| Typical biases | Non-simultaneous closes; withdrawal fees; others get there first |
| Prior evidence | Published, not verified here: large gaps in 2017–2018, then compressed |
| Portfolio value | Another source (structural) |
| Spot → perp nuance | Spot vs perp on the same exchange = F5.4 |
| Target phase | **Out** (E filter + phase decision D1). Card: out: infrastructure, split capital, latency |
| What it would take | Funded accounts on 2+ exchanges accessible from Mexico (Phase 6); synchronized trades/L2; a low-latency bot; measuring withdrawal fees. Bridge: the slow version = one more trial of F5.4 |

#### F8.8 · L2 order book

Score: 40.0 (C0 · E0 · H3 · D1 · P3)

| Field | Content |
|---|---|
| Name & family | Buyer/seller imbalance in the book → next move · Microstructure |
| Economic hypothesis | Flow: large visible orders anticipate pressure. Who loses: whoever shows their order. Refuted if: the imbalance does not predict beyond costs |
| Alpha or overlay | Alpha (or an execution overlay) |
| Complexity (1–5) | 4–5 |
| Data | Not measured. Free history via API: assumed there is none |
| Frequency & costs | Seconds–minutes → huge cost drag |
| Statistical assumptions | Visible orders are real (not always: spoofing) |
| Evaluability | No history; millions of highly correlated observations |
| Typical biases | Snapshots without an exact timestamp; spoofing |
| Prior evidence | Published, not verified here: prediction over seconds that is eaten by costs |
| Portfolio value | Another source, very short horizon |
| Spot → perp nuance | Crosses if it is the perp book |
| Target phase | **Out** (E filter + phase decision D1). Card: out: data + latency |
| What it would take | Record L2 from today (in 2 years it reaches N5, new history) or pay for data. Realistic use: execution overlay for a tested slow signal (Phase 6) |

#### F8.9 · On-chain and sentiment

Score: 43.3 (C0 · E1 · H3 · D1 · P2)

| Field | Content |
|---|---|
| Name & family | On-chain (flows to exchanges, active addresses, whales); sentiment (fear/greed, social media, news) · Alternative data |
| Economic hypothesis | Behavioral (euphoria/panic) and flow. Who loses: whoever sells in panic or buys in euphoria. Refuted if: it does not predict beyond what the price already says |
| Alpha or overlay | Alpha or overlay |
| Complexity (1–5) | 3–4 |
| Data | Not measured. On-chain: mostly paid and revised (look-ahead) (published, not verified here). Sentiment: some free indices since ~2018; point-in-time doubtful |
| Frequency & costs | Daily → weekly: 20.9% ×2 spot if it rotates every week (derived) |
| Statistical assumptions | Today's data about 2021 = what was visible in 2021 (almost never) |
| Evaluability | Trials: dozens of metrics → easy snooping |
| Typical biases | Revised data; a metric that "anticipated" 2021 |
| Prior evidence | Published, not verified here: vendor reports (conflict of interest) |
| Portfolio value | Another source on the same asset |
| Spot → perp nuance | Does not cross if traded on spot |
| Target phase | **Out** (phase decision D1). Card: out: paid or revised data |
| What it would take | A source with documented point-in-time history, or record it from today; audit metadata; one metric with a hypothesis before looking |

#### F8.10 · Events (listings, halvings)

Score: 48.3 (C0 · E1 · H3 · D1 · P3)

| Field | Content |
|---|---|
| Name & family | Halving: buy before/after. Listings: trade a coin when a large exchange lists it · Events |
| Economic hypothesis | Halving: issuance cut, known in advance. Listings: attention and new money; whoever buys late loses. Refuted if: no abnormal return with costs ×2 |
| Alpha or overlay | Alpha |
| Complexity (1–5) | 2 |
| Data | Halvings: 2 in our data (seen). Listings: first candle per pair (measured), no historical record of announcements; 63% of 2020 listings retired (measured) |
| Frequency & costs | Halving: 1 round trip every ~4 years. Listings: dozens per year, 40 bps ×2 on spot each + spread of new coins (not measured) |
| Statistical assumptions | Halving: n = 2. Listings: open of the first executable candle (false in the first minutes) |
| Evaluability | Halving n = 2 → never judgeable (N5). Listings: enough n, but no point-in-time announcements and survivorship unresolved |
| Typical biases | Window chosen afterwards; survivorship |
| Prior evidence | Seen: halving, mechanism vs narrative (Phase 1). Published, not verified here: listing-day rises that reverse |
| Portfolio value | Halving: nothing new. Listings: another source (attention) |
| Spot → perp nuance | Perp listings: crosses |
| Target phase | **Out** (phase decision D1). Card: out: tiny n (halving); point-in-time data and execution (listings) |
| What it would take | Halving: nothing (n = 2). Listings: historical record of announcements with time; spread and depth of new coins; execution within minutes. The closest on this list to "later" |

#### F8.11 · Options (e.g. selling volatility)

Score: 35.0 (C0 · E0 · H3 · D1 · P2)

| Field | Content |
|---|---|
| Name & family | Sell options while hedging the direction; it earns if realized σ < implied σ · Derivatives / volatility premium |
| Economic hypothesis | Risk premium (variance risk premium). Who loses: whoever buys insurance (and accepts it). Refuted if: premium − losses in jumps − costs ×2 ≤ 0, or one event erases years |
| Alpha or overlay | Alpha (volatility carry) |
| Complexity (1–5) | 5 |
| Data | Not measured; free history doubtful; liquidity outside Binance/Bybit spot (published, not verified here) |
| Frequency & costs | Options fees and spreads not measured (assumed: much wider than spot) |
| Statistical assumptions | Huge left tail: kurtosis 15.5 (seen); clustered σ (seen) |
| Evaluability | Outside protocol v1.0 (spot and perps 1x only); the Sharpe measures this tail poorly |
| Typical biases | Backtest without large jumps; "average" premium from a calm period |
| Prior evidence | Published, not verified here: implied > realized on average in BTC and stocks |
| Portfolio value | Another source (volatility), but correlated on the worst days with everything long BTC |
| Spot → perp nuance | Third instrument + hedge on perp |
| Target phase | **Out** (E filter + phase decision D1). Card: out: instrument outside the protocol, data not measured, tail |
| What it would take | Protocol v1.x with options; metadata audit of options history; an options exchange accessible from Mexico (Phase 6); tail metrics (ES, worst day). Bridge: implied σ as a feature or overlay (F7.2) with point-in-time data |

---

## Carry-forward issues

- Does the perp counter start at 1 or inherit 18? Sharpe needed for DSR ≥ 0.95 after 2 years of training (nb 21, Table 5b):
  0.83 if the perp counter starts at 1, 1.76 if it inherits 18. Separately, for the carry, DSR hurdle (expected max Sharpe of N trials, derived): 0.52 vs 0.95. → v1.1.
- Point-in-time universe across coins (Bybit spot does not expose retired pairs; no historical record of listings).
- Binance OI files since 2020-09-01 with duplicated timestamps, not audited.
- Not audited: quarterly futures, liquidation history, spread of small coins, L2, on-chain, sentiment, options.
- Proposal for v1.1: N5 for continuous positions (carry).

---

## Provenance

- **Data (measured):** [notebook 20 · Data availability audit](../notebooks/20_data_availability_audit.ipynb), log
  [`experiments/data-availability-audit.md`](../experiments/data-availability-audit.md).
- **Costs and evaluability (derived):** [notebook 21 · Costs and evaluability](../notebooks/21_costs_and_evaluability.ipynb),
  log [`experiments/costs-and-evaluability.md`](../experiments/costs-and-evaluability.md); fees from
  [`src/costs.py`](../src/costs.py).
- **Rules and terminology:** [Evaluation protocol v1.0](evaluation-protocol.md).
- **Earlier notebooks cited as "seen":**
  [07 · Execution costs](../notebooks/07_execution_costs.ipynb) (spreads),
  [15 · Return distributions](../notebooks/15_return_distributions.ipynb) (kurtosis 15.5),
  [10 · Regimes](../notebooks/10_regimes.ipynb),
  [11 · Position sizing](../notebooks/11_position_sizing.ipynb),
  [13 · Market profile](../notebooks/13_market_profile.ipynb),
  [17 · Performance metrics](../notebooks/17_performance_metrics.ipynb),
  [18 · Overfitting and the Deflated Sharpe Ratio](../notebooks/18_overfitting_and_deflated_sharpe.ipynb),
  [19 · Time series validation](../notebooks/19_time_series_validation.ipynb).
- The hand-derived figures were verified with independent arithmetic; none changes rank.
