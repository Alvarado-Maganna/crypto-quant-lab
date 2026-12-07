# Review: docs/evaluation-protocol.md v1.0 (PR #25)

- **Reviewed:** 2026-12-06, branch `docs/evaluation-protocol`, commit d6e066f.
- **Against:** the prompt under "## Generating prompt" in the PR description, `src/`, `experiments/TEMPLATE.md`
  and `experiments/holdout-log.md`.
- **Scope:** (1) contradictions with src / TEMPLATE / holdout-log, (2) function names that do not exist,
  (3) figures that differ from the prompt or are new, (4) invented or missing rules, (5) ambiguities that would
  give two people different verdicts, (6) English that is unclear for a beginner.
- **Severity:** **blocking** = can change a verdict or makes the protocol contradict itself; fix before merge.
  **Important** = a reader can apply the rule wrongly without noticing; fix in this PR if possible.
  **Minor** = wording or polish.
- Apart from this file, nothing was edited during this review. Line numbers refer to `docs/evaluation-protocol.md` at d6e066f.

## Summary

| Category | Blocking | Important | Minor |
|---|---|---|---|
| 1. Contradictions | 1 | 4 | 3 |
| 2. Function names | 0 | 0 | 1 |
| 3. Figures | 0 | 0 | 2 |
| 4. Invented / missing rules | 0 | 1 | 3 |
| 5. Ambiguities | 2 | 8 | 5 |
| 6. Beginner English | 0 | 1 | 1 |
| **Total** | **3** | **14** | **15** |

**Function names (2): all names cited exist in `src/`.** Every backticked identifier was grepped, and the dictionary
keys `metrics(run)["final equity"]` and `metrics(run)["time in market (%)"]` were checked in `src/long_flat.py`.

**Figures (3): no figure differs from the prompt.** Every number in the prompt appears with the same value. The
only number not in the prompt is the warm-up example (M-F1).

---

## Blocking

### B1. The N for the DSR verdict is not uniquely defined (5)

- **Where:** 5.2 (lines 257–272), 5.3.e (lines 286–287).
- **Problem:** the verdict uses "the raw N of the cumulative counter", but:
  - the current value is written as a lower bound, "≥ 18" (Phase 1 is "N unknown"), so the number to plug in is
    not stated;
  - it does not say whether the counter is taken **before** or **after** adding this experiment's N.
- **Failure:** for an experiment with 12 variants, one person uses N = 18 and another N = 30. Near the threshold
  that flips the verdict: the protocol's own example shows the DSR (b) going from above 0.95 to 0.943 when N moves
  to 18.
- **Suggested fix:** "N = the counter **after** adding this experiment's variants; Phase 1 counts as 1 until a
  better count exists." (Owner's decision.)

### B2. "Mixed" is not defined, and its "Why" example does not show it (5)

- **Where:** 8.4.b (lines 366–371).
- **Problem:** "If the Sharpe and the final balance point in opposite directions": opposite compared to what (the
  benchmark? the threshold? zero?) is not stated. The example, walk-forward 7,310 USDT vs buy & hold 12,595 USDT
  with Sharpe 0.97 vs 1.01, points in the **same** direction (buy & hold is ahead on both). "A ranking on Sharpe
  alone would hide the money gap" is also not true: the Sharpe ranking also puts buy & hold first.
- **Failure:** one reader applies "mixed" only when the signs disagree (never in the example), another applies it
  when the Sharpe gap is within noise but the money gap is large (the example). Same data, different conclusion.
- **Suggested fix:** the owner states the intended rule. One candidate: "mixed if the Sharpe difference against
  the benchmark is within ± 1 SE while the final balances differ in the other direction, or if their signs
  disagree."

### B3. TEMPLATE.md now says it follows the protocol but applies the DSR only if n > 1 (1)

- **Where:** 5.3 / 5.3.e vs `experiments/TEMPLATE.md` section 5 ("Deflated Sharpe > 0.95 if more than one variant
  was tried") and section 7 ("Deflated Sharpe if n > 1").
- **Problem:** the protocol requires the DSR with the **cumulative** N (≥ 18 already) for every experiment. The
  template, whose first line now says "Follows docs/evaluation-protocol.md v1.0", skips the DSR for a single-variant
  experiment.
- **Failure:** a one-variant experiment that follows the template reports no DSR and is "supported". Under the
  protocol it must pass DSR ≥ 0.95 with N ≥ 18.
- **Suggested fix:** in a later PR (this one may add only one line to TEMPLATE.md), align the template's wording;
  meanwhile, add in 5.3 a sentence saying the DSR applies even when this experiment has N = 1.

---

## Important

### I1. Verdict words and "out-of-sample" mean different things in TEMPLATE.md (1)

- The protocol says **confirmed / refuted / inconclusive** (8.2); the template says **supported / refuted /
  inconclusive** (sections 5 and 9).
- The template's "**Out-of-sample (final test)** — touched exactly once" is the holdout. In the protocol,
  "out-of-sample" means the walk-forward test folds **inside** the development block (4.1, 4.3.b). A reader can
  apply the "≥ 2 years out-of-sample" rule to the wrong block.
- **Fix:** add one line in 4 saying "out-of-sample here = the walk-forward test folds; the template's 'final test'
  is the holdout (section 10)", and use one verdict word.

### I2. Buy & hold "closed with `close_at_end`" fails on perpetuals (1)

- **Where:** 2.1.d (lines 125–127).
- `close_at_end` is **spot only**: it raises `ValueError` for a run with funding (its docstring: "the perpetual exit
  is not modelled here"). The rule as written cannot be followed for a perpetual buy & hold.
- **Fix:** "on spot, with `close_at_end`; on perpetuals, no function yet".

### I3. The seen block: "descriptive only" vs "not used yet" (1)

- **Where:** 1.1 table and 1.1.b vs `experiments/holdout-log.md` ("not used yet") and the `src/validation.py`
  docstring ("not used yet").
- The protocol allows plots and summaries of the seen block; the other two files suggest no use at all. Already
  reported in the PR; still open. The prompt asks for "descriptive only", so the other two files are the ones to
  align (in a later PR).

### I4. TEMPLATE.md has no "counter before / after" fields (1)

- **Where:** 5.2.a requires them "in the Trials field of TEMPLATE.md (section 5b)"; section 5b has only a
  "Cumulative N" column. Already reported in the PR; it is the field B1 depends on.

### I5. Missing "Why:" lines (4)

- The prompt asks for **one "Why:" line per rule**. Many rules have none: 1.2.b, 1.3.a–b (one shared), 2.1.a–c,
  2.1.e, 3.1.a–d (one shared), 3.2, 3.3.a–d, 4.1.a–d, 4.2.a–b, 5.1, 5.2, 5.3.a–e, 5.5, 8.1–8.3, all of 9, and all of 10.
- Most could get a reason without a number (e.g. 9.e: "a drawdown measured from 1,000 understates a loss made after
  a gain"), so the "lab figures only" rule is not an obstacle.

### I6. Sharpe SE: daily or annual? (5)

- **Where:** 3.3.a, 4.3 Why, 8.3.a(2).
- `sharpe_standard_error` returns the **per-period (daily)** SE; it must be multiplied by √365 with
  `annualize_sharpe`. The protocol does not say so, but its figures (0.97 ± 0.41) are annual.
- **Failure:** someone compares an annual margin with a daily SE in the "≥ 1 SE" firmness rule and calls every
  verdict "firm".

### I7. The bootstrap gives an interval, not an SE (5)

- **Where:** 3.3.b–c, checklist line 423.
- `bootstrap_ci` returns `(estimate, low, high)`, and `n_boot` (default 5,000) is not stated. "Sharpe ± SE (analytic
  + bootstrap)" cannot be filled in the same way by two people: one reports the 95% interval, the other the standard
  deviation of the resamples. 8.3.a(1) also says "the bootstrap SE" is a sensitivity, without saying what changes the
  verdict.
- **Fix:** define the bootstrap SE (e.g. half the width of the 68% interval) or say that the interval is reported
  and the verdict is checked against its lower bound. (Owner's decision.)

### I8. DSR inputs that fail silently (5)

- **Where:** 5.3.a–c.
- `deflated_sharpe` needs the **raw** kurtosis (normal = 3). Section 5 does not repeat this. Passing the excess
  kurtosis gives a wrong DSR with no error.
- V (b) "SE² of the chosen Sharpe" must be the **daily** SE squared. "Daily" is said for the Sharpe ratios but not
  for V.
- **Fix:** one line: "skew and raw kurtosis from `moments`; V (b) = (daily SE)²".

### I9. "Margin to the threshold ≥ 1 SE" when the threshold is not a Sharpe (5)

- **Where:** 8.3.a(2).
- The verdict thresholds include a DSR of 0.95 and the 95th percentile, which are not in Sharpe units. Which SE
  applies to them is not defined.
- **Failure:** two people give different firmness labels for the same DSR of 0.96.

### I10. Costs × 2: which costs? (5)

- **Where:** 2.2.a ("every per-side cost doubled").
- It does not say whether funding and the spread + impact are doubled, or only the fees. No helper exists either
  (`per_side_parts` has `stress_bps` and `flat_round_trip_bps`, but nothing for "× 2"), and the text does not say
  "no function yet".
- This touches a key assumption (costs): owner's decision.

### I11. Funding: mark vs last price, and margin mode, are left open (5)

- **Where:** 2.1.e.
- The note says Binance uses the mark price and notebook 12 used the last price, but no rule picks one.
  `run_long_flat` also has two funding modes (`"from_position"` and `"margin"`, the latter with `mmr` /
  `MMR_BTCUSDT`), and the protocol says nothing about which one is the base case.
- Both are key assumptions listed in the generating prompt (mark vs last, margin/MMR): owner's decision. They are
  not in the prompt's content, so they stay open in v1.0; the doc could say so explicitly ("open: …") as it does
  for the seen block.

### I12. The ≥ 30 round trips rule: what counts (5)

- **Where:** 4.3.b, and the Round trips row in 3.2.
- `long_flat.round_trips` includes a final row for a position still open at the end (`open_at_end = True`).
  The protocol does not say whether it counts, nor whether round trips are summed over all walk-forward folds.
- **Failure:** 30 vs 29 round trips flips "inconclusive" vs a real verdict.

### I13. Optimism, USDT decomposition and max of N random are not defined well enough to compute (5)

- **Optimism (4.3.a):** "in-sample Sharpe" of what: the full-development best variant (the 1.215 of notebook 19),
  or the average over folds of each fold's in-sample winner?
- **USDT decomposition (5.4.a):** "excess result" over what (buy & hold? the 1,000 USDT start? 0)? The method of
  notebook 18 is not described, so the 143 / 257 USDT example cannot be reproduced from the text.
- **Max of N random (6.4):** how many repetitions, which seed, and which metric's percentile (Sharpe or final
  balance) are not stated. Benchmark 3 says 1,000 simulations; benchmark 4 says only "repeated".

### I14. Technical terms used without a one-line definition (6)

The prompt asks for a one-line definition at first use. Missing:
**Sharpe ratio** (first used in 1.3, defined only in the 3.2 table), **spread**, **impact**, **perpetual**,
**mark price / last-trade price**, **look-ahead**, **fold** (used in 4.1.c before 4.2), **label** and
**feature** (4.2), **lookback**, **σ**, **percentile**, **seed**, **spell** (6.3), **censored** (3.2.a),
**frozen rule** and **card** (10.1), **1d** (5.2), **VIP 0 / BNB discount** (2.1.b).

---

## Minor

### Contradictions (1)

- **M-C1.** TEMPLATE.md section 4 allows execution "at <price: open / VWAP / ...>"; the protocol fixes the open of
  t+1 (2.1.f).
- **M-C2.** TEMPLATE.md section 4 lists 3 benchmarks; the protocol requires 4 (section 6).
- **M-C3.** Holdout rules: rule 7 adds "(the SE of an annual Sharpe ≈ 1/√years)", which is not in holdout-log.md
  (it is in the prompt; already reported). The log's preamble says an opening is logged **before** its result is
  known; rule 4 of the protocol leaves this out. Substance otherwise matches.

### Function names (2)

- **M-N1.** 2.1.e says the funding rate is "applied with" `FUNDING_SOURCE`, but that constant is a source **label**
  (a string), not code that applies anything. `funding_events` / `funding_payment` are the right citations.

### Figures (3)

- **M-F1.** The warm-up example "20 days for an SMA(20)" (1.3) is not in the prompt, and it is off by one in the
  code: `sma_signal` is NaN for the first 19 bars, gives its first signal at bar 20, and with `next_open` the first
  position is at bar 21.
- **M-F2.** "0.97 ± 0.41" (4.3 Why) does not say whether ± is 1 SE or a 95% interval, which breaks the doc's own
  rule 3.4.

### Invented / missing rules (4)

- **M-R1. Rules not in the prompt (all consistent with it, but they should be labelled post-inspection or
  removed):** 1.1.a (development only), 1.2.b (SHOULD use `require_dev=True`), 1.3.b (start = first day after
  warm-up), 2.1.a (gross figures MAY appear), 2.1.f (`"same_bar"` MUST NOT), 3.2.a (censored drawdowns), and in 0:
  "the SMA rules of notebooks 17–19 are teaching examples, not candidates".
- **M-R2.** 5.2 table: "Phase 1 counted as at least 1" is an inference (the prompt says only "N unknown"); it is
  what makes 1 + 12 + 4 reach ≥ 18. It should be labelled post-inspection.
- **M-R3.** The keyword list defines MUST / MUST NOT / SHOULD but the text also uses **MAY** (2.1.a, 4.2.a).

### Ambiguities (5)

- **M-A1.** CAGR years: `long_flat.metrics` uses years of 365.25 days; Sharpe uses √365; the protocol does not fix
  the year length for CAGR / Calmar.
- **M-A2.** Walk-forward folds: with yearly test periods from 2020-01-01 and the development block ending
  2025-11-30, the last fold has 11 months. Not stated whether that is acceptable.
- **M-A3.** "5 seeds" (8.3.a): seeds of what (the random benchmarks? the bootstrap?), and which ones.
- **M-A4.** "Cumulative per dataset" (5.2.b): is BTCUSDT perp 1d, or spot 1h, a new dataset with a counter at 0?
- **M-A5.** The default initial capital of `run_long_flat` (and `sizing.simulate`) is **10,000** USDT; 9.a requires
  1,000. A reader who uses the defaults gets every USDT figure × 10. One line ("pass `initial=1_000`") avoids it.

### Beginner English (6)

- **M-E1.** Phrases a beginner will not parse:
  - "the squares divided by ALL days" (Sortino row);
  - "SR\* (called SR0 here)": two names for one thing; pick one;
  - "the 95% range of the rest";
  - "the future chooses the variant";
  - "raise the protocol version" (to 1.1? 2.0?);
  - "uncompounded";
  - "point in opposite directions".

---

## Design notes (not defects, for the owner)

- With "≥ 30 round trips", a low-turnover rule (e.g. a slow trend rule with a few trades a year) can never be
  refuted, only "inconclusive". That may be intended; it is worth saying it out loud in 4.3.b.
- The hit rate uses `net_ret`, which for the last row is marked at the final price, not sold (when
  `open_at_end = True`).

---

## Resolution (2026-12-06, same PR)

Applied to `docs/evaluation-protocol.md`, `experiments/TEMPLATE.md` and `experiments/holdout-log.md`. In the
protocol, owner decisions are tagged **[owner]** and small choices **[post-inspection]**.

| Item | Resolution |
|---|---|
| B1 | [owner] N = counter after (before + this experiment's N); a floor counter makes the DSR an upper bound ("DSR ≤ x"). 5.3.g |
| B2 | [owner] "Mixed" = Sharpe difference and final-balance difference vs the benchmark have opposite signs; example notebook 17 (0.98 vs 0.88; 17,617 vs 20,754 USDT). Notebook 19 kept as "same Sharpe ≠ same money". 8.4 |
| B3 | [owner] TEMPLATE.md: DSR always, N of B1; 5b gets "Cumulative counter before / after". |
| I1 | Out-of-sample defined in 4 (test folds; the template's "final test" = holdout); TEMPLATE uses confirmed / refuted / inconclusive. |
| I2 | [owner] Buy & hold on perpetuals: no function yet, exit cost applied by hand. 2.1.d |
| I3 | holdout-log.md: seen = "descriptive only". The `src/validation.py` docstring still says "not used yet" (no change to `src/` in this PR). |
| I4 | See B3. |
| I5 | One "Why:" per rule or rule group added. |
| I6 | [owner] Sharpe and SE annualized (√365); DSR daily. 3.1.c |
| I7 | [owner] Two 95% CIs (analytic and block bootstrap); checklist reworded. 3.3 |
| I8 | [owner] Raw kurtosis (normal = 3) from `moments`; excess kurtosis gives a wrong DSR silently. V (b) = (daily SE)². 5.3.c, 5.3.e |
| I9 | [post-inspection] Margin in Sharpe units, or |Φ⁻¹(value) − Φ⁻¹(threshold)| ≥ 1 for DSR / PSR. 8.3 |
| I10 | [owner] × 2 doubles fees, spread and slippage (all `per_side_parts`); funding not doubled, reported as MEASURED. 2.3 |
| I11 | [owner] Funding on mark price, execution on last price, ASSUMED, check in Phase 6; perpetuals 1x `from_position` only, margin mode out until v1.1. 2.2 |
| I12 | [owner] Forced exit counts; minimum applies to strategies only. [post-inspection] summed over all test folds. 4.3.b |
| I13 | [post-inspection] Optimism and USDT decomposition defined as in notebooks 19 and 18; max of N random = 1,000 repetitions, declared seed, net Sharpe. |
| I14 | Definitions added at first use. |
| Minor | C1–C2 fixed in TEMPLATE.md; C3 rule 4 now says "before its result is known"; N1 reworded; F1 warm-up example corrected (first position at bar 21); F2 "± 1 SE" added; R1–R2 tagged [post-inspection]; R3 MAY defined; A1 CAGR years = days / 365; A2 last 11-month fold accepted; A3 seeds = random benchmarks and bootstrap; A4 dataset defined; A5 `initial=1_000`; E1 phrases rewritten. |
| New gap | [post-inspection] With a single variant V (a) cannot be computed: V (b) alone is used and stated. 5.3.e |
