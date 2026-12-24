# Independent review: Phase 8 M0a, protocol v2.0, plan, sealed list and test commit 0f24697

This was a read-only review. I loaded no real data. The only thing I ran was `tests/test_portfolio_bar.py`, which uses synthetic data: 52 passed.

Scope: the uncommitted diff (`CLAUDE.md`, `README.md`, `docs/evaluation-protocol.md`, `experiments/trial-counter.md`), the new files `experiments/phase-8-plan.md` and `experiments/phase-8-sealed-list.md`, and commit `0f246976c9986072b09700227a84eb5e3a650ac7`. I read them against `experiments/phase-8-m0a-decisions.md`, `experiments/phase-8-m0a-decisions-addendum-1.md`, `experiments/phase-8-m0a-results.md`, `experiments/phase-5-plan.md` D10, `src/verdict.py`, `src/report.py` and `src/portfolio_bar.py`.

## Summary: 1 high, 5 medium, 14 low

---

## HIGH

**H1. Section 13 never says how E1 is validated, so section 4 still applies to it as written. This creates a conflict with lab rule 3.**
- Where: `docs/evaluation-protocol.md` lines 932-933 ("this section governs where it differs from sections 0–12"); 4.1.a-b at lines 374-383; 4.1.d; 4.3.a at lines 407-413; `CLAUDE.md` line 15 (lab rule 3, reworded in this diff).
- Problem: PF7 replaces section 6 and PF8 replaces 4.3.b, but nothing replaces 4.1. Read literally, 4.1.b requires an expanding walk-forward whose test folds are calendar years starting 2020-01-01. One careful reader would therefore grade E1 only on 2020-01 to 2025-11 (about 6 years). That fails PF8's 10 years, so E1 becomes "inconclusive" or "not evaluable". Another reader would grade the whole window from about 2007-03. These two readings give different results.
- The whole-window reading also means E1 is graded on data that was never held out from the published studies it resembles (Faber's 2013 update covers 2007-2012). That is in tension with lab rule 3, "out-of-sample or it doesn't count".
- `CLAUDE.md` says to stop and ask the owner when a plan seems to go against a lab rule. The diff also changes the wording of that same rule ("and" becomes "or"). The owner should confirm explicitly.
- Suggested wording (new paragraph before PF1, or in PF8): "**PF0. Validation.** A basket card has one fixed variant and chooses nothing on the data, so 4.1 and 4.3.a do not apply: the whole window of the card, from its first graded month to 2025-11-30, is graded as one period. The optimism is written 'not applicable (no selection: fixed rule, N = 1)'. The published results read before sealing are counted in PF6; the only data that no one has seen is the holdout (section 10). *[owner]*"

## MEDIUM

**M1. For baskets, PF1 fixes when development ends but not when it starts.**
- Where: `docs/evaluation-protocol.md` line 129 (table 1.1: development "2017-08-17 (first day of data) → 2025-11-30"); PF1 at line 935; `experiments/phase-8-sealed-list.md` line 42.
- Problem: PF1 says "as in 1.1", and 1.1 starts development on 2017-08-17. A literal reader could cut E1 to 2017-2025, which again fails PF8.
- Suggested wording for PF1: "For a basket, development starts on the first day of data of each market; the date 2017-08-17 of 1.1 is that of the crypto data."

**M2. The first graded month can be read in two ways.**
- Where: `experiments/phase-8-sealed-list.md` lines 42-44.
- Problem: line 42 says "From the first month in which the seven funds have 12 months of history". Line 43 says "The first graded month is the first one after all seven funds have a last close of month m − 12". The second sentence does not say whether "month" means the decision month m or the graded month m + 1. Readers can disagree by one month (DBC starts 2006-02).
- Suggested wording: "The first graded month g is the earliest month such that each of the seven funds has a close on the last trading day of month g − 13. The last graded month is November 2025."

**M3. The opening value of the traditional counter is slightly in E1's favour.**
- Where: `docs/evaluation-protocol.md` lines 594-596 (5.5, v2.0) and 963-965 (PF6); 5.2.f at lines 529-531; `experiments/phase-8-sealed-list.md` lines 61-73.
- (a) 5.5 says the PF6 counter "does not inherit" the v2.0 meta-rule trial. 5.2.f only excludes meta-rules of *earlier* versions, and its reason is "there were no results on that stream to react to". v2.0 is not an earlier version, and section 13 was written after reading 12 published results on exactly this stream, so that reason does not hold. Either count it (the counter opens at ≥ 15 and E1 takes it to ≥ 16), or write the reason down. Suggested wording: "The counter of PF6 opens with this version; its '+1 because the lab had looked at these markets' also covers this version, which was written after reading those results." Only the owner can choose between the two.
- (b) The counting rule is not applied evenly. Faber's 3/6/9/12-month versions count as 4. "Modified versions of rule 6, counted as one" counts several variants whose results were seen as 1. 5.2.f says "+ 1 for each variant". State how many versions there were, or say why they count as one.
- (c) Moskowitz, Ooi and Pedersen (2012), the 12-month time-series momentum paper, use the same signal as E1 (12-month return above the T-bill). They are excluded as long-short. That exclusion is defensible under PF6, but it is the closest relative E1 has. Name it as such under "Evidence against" or "Relatives", so a later reader does not count E1 as an independent idea.
- The effect on SR0 is small, but every one of these choices goes the same way.

**M4. Costs: 0.29 % per side covers the broker fee and VAT only.**
- Where: `docs/evaluation-protocol.md` lines 958-960 (PF5); `experiments/phase-8-sealed-list.md` line 46.
- Problem: lab rule 2 requires spread and slippage as well. The text labels 0.29 % as "broker fee with VAT", so spread and slippage are absent (DBC, EEM and VNQ are not SPY). Costs × 2 partly covers this, but the base case is what grades.
- Suggested wording: "0.29 % per side (broker fee with VAT, ASSUMED) plus 0.05 % per side for spread and slippage (ASSUMED)." Alternatively, state explicitly that 0.29 % is taken as fee plus spread plus slippage. Fix this before the seal; it cannot be added after a result.
- Note, not graded: as a Mexican resident, the owner pays U.S. withholding tax on dividends. This matters for paper trading (PF12).

**M5. PF13 requires a written filter of published evidence "fixed before reading", and the repo has none.**
- Where: `docs/evaluation-protocol.md` lines 1014-1017; `experiments/phase-8-sealed-list.md` lines 57-59.
- Check: I searched every `.md` file in the repo. The only match is PF13 itself.
- Problem: E1 cannot be shown to have passed PF13. Either point to the filter and its commit, or declare it. Suggested wording for the sealed list: "E1 was chosen before PF13 existed; no filter was written before the reading. The list below is what was read."

## LOW

**L1. A pass may come from the volatility cap rather than the trend signal.** `docs/evaluation-protocol.md` lines 969-972 (PF7.1); sealed list lines 8-9 and 21-23. The benchmark basket has no volatility cap. With real volatility clustering, the cap alone can raise E1's Sharpe ratio, so a label could come from the cap and not the trend. Addendum 1, A2, makes the cap part of the rule, and N4 calibrates the bar to it, so the label rule stands. The risk is in how a result is described later. Add an informational benchmark that cannot be added after a result, and fix the wording.
- New PF7 point 4: "**The same basket with the same volatility cap and no signal**, for information (0 trials): its excess Sharpe ratio, so the card can tell how much of a difference comes from the cap."
- Sealed-list statement: "a trend rule with a volatility cap".

**L2. The equal-risk mix is not fully defined.** PF7.1, lines 970-972. The Sharpe ratio stays exactly the same only if the mix is built from returns, not from an account with drifting weights. Suggested wording: "r_mix = c + k (r_basket − c), with k constant = ratio of the full-window standard deviations of daily excess returns; same graded days and first purchase as the strategy (7.a); base costs." The decisive comparison itself, excess Sharpe vs excess Sharpe net of base costs, is correct.

**L3. Small details of PF9 are not fixed.** Lines 986-991.
- "Mean excess return" should say "mean daily excess return", as in decisions P7.5.
- The tie rule (earliest block) and "sigma 0 counts as not > 0" are only in `experiments/phase-8-m0a-results.md` lines 61-62, not in PF9.
- The "pass" bootstrap has no seed and no definition of a 3-month block (calendar months of trading days). 8.1.a makes the card declare them; say so in PF9.

**L4. "Refuted" can be read later as proof.** Lines 992-993; sealed list lines 50-51. In this bar, "refuted" means only that the bar was not met. The bar misses about 60 % of good rules in S3. Suggested addition to PF9: "For a basket, 'refuted' means that the conditions of 'indications' were not met; it is not evidence that the rule has no skill."

**L5. "At most 4.74 %" claims more than the study shows.** Line 997. Suggested wording: "In the four no-skill worlds of that study, at most 4.74 % (point estimate; the upper end of its 95 % interval is 5.17 %), measured with N = 13."

**L6. Plan and sealed list use different words for a short count.** `experiments/phase-8-plan.md` line 47 says "not run … not evaluable"; sealed list line 50 says "inconclusive". D10 rule 1 still cites 4.3.b, and PF9 replaces only rules 2 and 3. Suggested wording for PF9: "In D10 rule 1, PF8 takes the place of 4.3.b; a count that falls short is 'not run — N5 by design', label 'not evaluable'."

**L7. The random benchmark is weaker than in D10.** D10 uses the percentile against the maximum of N = N_final random strategies. PF9 uses the percentile against single random timings. That is weaker, but it is what the study calibrated. Record it as a deliberate difference.

**L8. The signal differs from the study's in one undeclared way.** Sealed list line 28 lists the study's differences but omits that the study's signal was Σ log(1 + excess) > 0 (decisions P3). E1 instead compares the compounded total return with the compounded cash return. Add it to the list.

**L9. Currency.** 3.1.f (line 290) and 9.a (line 761) say 1,000 USDT; the funds are in USD. Add to section 13: "Amounts are on 1,000 USD (fund prices in U.S. dollars on their listing exchange); the MXN view is not graded."

**L10. Timestamps.** Section 13 does not say how a trading day of a U.S. exchange maps to the UTC index that `assert_no_holdout` (1.2.a) needs. It also does not say when KS1, which runs at 00:00 UTC, is checked for funds. The card should state it.

**L11. Holdout window.** Rule 10.8 requires the freeze commit to fix E1's holdout window. Neither the plan nor the sealed list mentions it. Add "the card fixes it".

**L12. Checklist and scope still read the old way.**
- Checklist line 855 still requires the "4 benchmarks" of section 6. Add "(13, PF7 for baskets)".
- Scope (lines 110-111) speaks of baskets of exchange-traded funds, while PF6 contemplates a basket with a coin, and the plan excludes coins.

**L13. Firmness (8.3.c) cannot be computed for some basket criteria.** The random-timing percentile and the Sharpe difference with the basket have no defined margin in SE. Firmness changes no label, but define it or write "not computed".

**L14. Two sources are not cited.** "1 because the lab had looked at these markets" (PF6) cites no notebook or file. The day the account rebalances, the cash interest and the cost deduction are split between old and new weights in a way PF3-PF5 leave open (very small effect).

---

## Answers to each point

1. **Contradictions.**
   - Section 13 overrides these explicitly: PF5's no exit cost vs 2.1.d; 252 vs √365 (3.1.c); excess returns vs rf = 0 (3.1.b); PF7 vs section 6; PF8 vs 4.3.b; the PF9 verdict ("confirmed" at DSR ≥ 0.80) vs 5.3.g (0.95).
   - Left unresolved: section 4 (H1), the development start (M1), USDT vs USD (L9), D10 rule 1 (L6), the checklist (L12), and the plan vs the sealed list on a short count (L6).
   - Against the decisions file and its addendum: N = 13 vs 15, drift and 21-day months (declared), the signal form (L8, not declared), and the pass threshold of 95 % vs the 80 % of form (b) (declared as not measured).
   - Results note: consistent, with the two tie rules found only there (L3).
2. **Can two careful people get different results?**
   - Dates: yes (H1, M1, M2).
   - Returns: the source and the adjustment are left to the card; acceptable if fixed before the seal.
   - The 12 months, the volatility cap, drift and rebalancing: fixed.
   - Cash rate: fixed, apart from the rebalance-day detail (L14).
   - Costs: the rate is fixed, but spread is missing (M4).
   - Random timing: fixed; O11's rule for an undefined Sharpe ratio is only in the addendum.
   - Minimum sample: fixed.
   - Label: small gaps (L3).
   - Verdict: fixed. Firmness: not fixed (L13).
3. **The equal-risk comparison** is correct in substance: Sharpe ratio of excess returns, the same cost rule, the basket also paying its first purchase, no exit cost for either. The mixing method needs one sentence (L2). The cap is not neutralized (L1).
4. **Counters.** The +1 to BTC, ETH and carry follows 5.5 v1.3. The trial-counter row has 11 columns, and old lines are unchanged (additions only). Opening at 14 follows 5.2.f in form, but three choices favour E1 (M3).
5. **Rule 8.4.c is right about the gap.**
   - `src/report.py` lines 418-422: `is_mixed` flags only opposite signs, so a rule worse in both Sharpe ratio and money is "not mixed".
   - `src/verdict.py` lines 409-420: `phase_label` has no condition against buy & hold.
   - The text that says the code follows later (lines 85-87) is accurate: `PROTOCOL_VERSION = "1.3"` (`src/report.py` line 72).
   - Minor: 8.4.c says "buy & hold", while 8.4.b says "the benchmark named in the hypothesis". For carry cards, BTC buy & hold is an odd bar. Suggested change: "that of the benchmark of 8.4.b".
6. **Claims beyond the study:** L5 and L4, plus the "trend beats" wording in L1. The plan (lines 53-54) and the results note are appropriately modest.
7. **Commit 0f24697 does what it says.** It changes only `tests/test_portfolio_bar.py`.
   - L1: N3 has drift > 0, so flooring before the drift is added would make `r.min()` larger than -0.99, and the test would fail.
   - L2: the new test checks a count above 0 through `evaluate_world` and `run_block`.
   - `RETURN_FLOOR` is read at call time, so the monkeypatch works.
   - All 52 tests pass.
8. **Missing items that are hard to add after a result:** H1 (validation), M4 (spread and slippage), the capped-basket benchmark (L1), M5 (filter statement), the M3 counter choices, the E1 holdout window (L11), the bootstrap seed and tie rules (L3), the equal-risk method (L2), and the currency and timestamp conventions (L9, L10).

## What looks good
- Section 13 is explicit about excess returns, the cash-rate formula, execution timing (closes up to month-end, trade at the next open) and drift, so I found no look-ahead.
- The benchmark is the same basket at equal risk, and the bar was chosen by a rule written before the study ran.
- The pilot's figures and the thin margin (4.74 % against an upper end of 5.17 %) are disclosed.
- The sealed list declares the post-2025-11-30 figures it saw.
- No secrets, data files or user paths appear in the diff; `CLAUDE.md` now uses `Downloads\<name>.md`.

## Verdict
**Request changes.** H1 must be settled by the owner before the seal. M1-M5 should be fixed or explicitly accepted by the owner in writing.
