# Phase 5 plan — intermediate and advanced models

> **Status:** registered before any Phase 5 code, fact sheet (ficha), preflight or run.
> **Source:** Phase 5 syllabus v2 (planning chat, 2026-12-10), after independent reviewer R1 (25 findings: 23 accepted, 2 accepted with nuance).
> **Governs:** every Phase 5 experiment. Each Phase 5 fact sheet cites the commit hash of this file. Changing anything here after a fact sheet cites it is a deviation recorded in that fact sheet's §8 (and, when it changes variants, window or thresholds, +1 trial).
> **Precedence:** `docs/evaluation-protocol.md` v1.1 rules over this plan. This plan only adds phase-level decisions the protocol leaves to the owner, and records explicit deviations from `docs/model-catalog.md`.

## Question of the phase

Does any short-list model show **indications** of edge on the development window, after costs ×2, walk-forward and multiple-testing correction (DSR with the true N)?
Output per model: one mechanical label — **pass / indications / nothing / not evaluable** — computed by `phase_label()` (definition below). The pivot question ("try other strategies, coins or markets?") is decided at the end of Phase 5, not before.

## Hard limits

- The holdout (from 2026-12-01) is not touched; first opening not before 2027-12-01, one opening per frozen rule (`experiments/holdout-log.md`).
- The seen block (2025-12-01 → 2026-11-30) is descriptive only and is not used by any Phase 5 decision.
- Development window: 2017-08-17 → 2025-11-30 (BTC spot 1d), per the protocol.
- Nothing from the Phase 4 trio (experiments 22–24) enters the short list. Experiments 22–24 are not re-graded.
- Short list: F6.2 (extreme funding, spot), F8.1 (regression, spot), F4.3 (breakouts), F6.1 (delta-neutral carry); conditional layers F7.3 (MA200 ±2%) and F7.2 (simple σ on/off). F5.1 is out.

## Decisions D1–D14

| # | Decision | Fixed |
|---|---|---|
| D1 | Coins | **BTC only.** Deviation from catalog rows 1–2, recorded here. The alternative (protocol v1.2 with pooling rules, +1 meta-rule) is consciously discarded. ETH is a candidate for the pivot question. |
| D2 | Qualification order (directional) | Catalog order: **F6.2 → F8.1 → F4.3**. F6.1 has its own counter. |
| D3 | Execution order | this plan → code A → code B → **fact sheets of the 4 models (+2 conditional layers) sealed together**, F6.1 with complete operational definitions (weights, rebalancing, round trip, benchmark) → F6.2 → F8.1 → F4.3 → code C → F6.1 → layers (if they apply) → phase verdict. |
| D4 | Preflight (two steps) | (1) Commit §1–4 of the fact sheet (variants, window, thresholds). (2) Preflight with a prior commit without outputs and `assert_no_holdout`; it prints **only aggregate counts** (round trips and OOS days per variant): no series, plots, dates or coefficients. (3) §5 → seal. Changing §1–4 after step 1 = +1 trial and a deviation in §8. **F8.1:** no fitted preflight; estimate by proxy (upper bound: monthly rebalances × assumed switching rate). |
| D5 | Inconclusive by design | Owner decision anticipating protocol 4.3.b: any variant with < 30 estimated round trips or < 730 OOS days → **not run** ("not run — N5 by design", 0 trials, row visible in the trial counter with the hash). **At most one redesign per model**; its variants count +1 from the moment their estimate is written. |
| D6 | Budget | Table below. Counter **floor** ("≥") and **maximum planned N** are kept separate. Layers: +4 per signal that passes; +1 per protocol version; open questions add separately. F8.1: each variable alone and equal weights (benchmarks of its refutation) = +1 each. |
| D7 | Code | **A:** protocol version stamp from a constant; variants > 1 (V(a), effective N, max-of-N with N = variants, optimism with per-fold selection); **walk-forward with per-fold refit, purge/embargo ≥ 21 days and causal scaling** (F8.1); **measure run time** with synthetic N = 4 and N = 34. **B:** `verdict()` (protocol 8.2, 8.3.c, 8.4.b, 4.3.b) with tests = **v1.1 verdicts re-derived** for 22–24 as test cases (no re-grading of fact sheets); `phase_label()` (this file); non-candle guard + test with extra columns; `expanding_percentile` with warm-up and look-ahead test (F6.2); daily funding helper (D8); `docs/kill-switch.md` + kill-switch curve as sensitivity. **C:** two legs at 1x with **fixed weights per leg (0.5/0.5) and a declared rebalancing/delta-tolerance rule**; funding P&L aligned with `funding_events` (hand-computed test); costs ×2 without doubling funding; carry benchmark = carry always on + random on/off blocks. **General fractional sizing: out** (safe for 0/1 signals). |
| D8 | Funding | **Signal:** day t = funding prints at 00:00, 08:00 and 16:00 UTC of day t (the 00:00 print of t+1 is not included). **P&L:** which prints the position of day t+1 pays, aligned with `funding_events`, with a hand-computed test. Assert: prints only at {00, 08, 16} UTC. Report the part without mark price (2019-09-10 → 2019-12-23). |
| D9 | Kill switch (lab rule 8) | Directional: account ≥ 30% below its USDT peak → off; switching back on = new version (N10). **30% = owner assumption**, tied to "1x, 100% of capital" in Phase 5 (real size is decided in Phase 6). Carry: its own threshold declared in its fact sheet. In reports: **kill-switch curve as a sensitivity** (trigger date, final USDT), with no verdict, DSR or label. |
| D10 | Labels (`phase_label()`) | See the exact definition below. Always write "DSR ≤ x". |
| D11 | Reviewers | R1–R8 (R2 and R3 separate): R1 planning · R2 PR A · R3 PR B · R4 fact sheets + preflight before sealing · R5 directional results (batch) · R6 PR C · R7 F6.1 (+ layers) · R8 phase close. |
| D12 | Out of scope | Holdout, seen block, ETH, leverage, F5.1, pivot question. |
| D13 | F4.3 vs twins | Overlap with TSMOM(20)/SMA(20): **informative only** (protocol 6.a, G1). The catalog refutation "almost equal to F4.1/F4.2" is recorded as a deviation. |
| D14 | SR₀ per fact sheet | Each fact sheet recomputes SR₀ with its real OOS window (DERIVED); the table below is a reference. |

### Budget and reference bars (SR₀ = expected maximum by chance; DERIVED)

| Model | Counter | Max trials | N after (floor) | Annual SE | SR₀ |
|---|---|---|---|---|---|
| F6.1 delta-neutral carry | Carry (≥ 1) | ≤ 4 | 5 | 0.49 | 0.58 |
| F6.2 extreme funding (spot) | Directional (≥ 21) | ≤ 4 | 25 | 0.49 | 0.98 |
| F8.1 regression (spot) | Directional | 5 + ≤ 6 benchmarks | 36 | 0.412 | 0.885 |
| F4.3 breakouts | Directional | ≤ 4 | 40 | 0.412 | 0.902 |
| Layers (per signal that passes) | Its signal's counter | +4 | 44 (one signal) / 48 (two) | 0.412 | 0.917 / 0.931 |

If F6.2 does not run (D5): F8.1 → 32 (0.865), F4.3 → 36 (0.885). DSR ≥ 0.95 requires much more than SR₀.
**Warning (assumption, catalog figures):** BTC only, F6.1 ≈ 17 and F6.2 ≈ 25 round trips → probably "not evaluable". The preflight decides.

## `phase_label()` — exact definition (D10)

`phase_label()` is a **phase-level label**. It never changes the protocol verdict returned by `verdict()`; it reads it.

### Inputs (one model, computed at the end of Phase 5)

- `run_status`: `"run"` or `"not run — N5 by design"` (D5).
- `verdict`: the protocol v1.1 verdict of the fact sheet (8.2–8.4) as returned by `verdict()`, including its strength (firm / at threshold) and whether it is "mixed" against the fact sheet's benchmark.
- `n5_met`: protocol 4.3.b satisfied (≥ 730 OOS days and ≥ 30 round trips).
- `N_final`: the value of **the model's own trial counter** (directional or carry, protocol 5.2.e) **at the end of Phase 5, before any layer trials**.
- `dsr_min`: min(DSR with V(a), DSR with V(b)) computed with N = `N_final`, reported as "DSR ≤ x".
- `pct_max_N`: percentile of the strategy's OOS Sharpe against the distribution of the **maximum of N random strategies with N = `N_final`** (protocol 6.4 sensitivity), seed `seeds[0]`.
- `sharpe_costs_x2`: Sharpe of the same concatenated OOS series with costs ×2.
- `sharpe_ex_best_year`: Sharpe of the same concatenated OOS series excluding its best year (calendar year with the highest simple return of the strategy in OOS; partial years included).

### Rules (evaluated in this order; the first match wins)

1. **not evaluable** — `run_status == "not run — N5 by design"`, or `verdict` is "inconclusive" because protocol 4.3.b (N5) is not met. Not evaluable ≠ nothing: it is reported separately. If `verdict` is "inconclusive" for any reason other than N5, `phase_label()` raises an error instead of guessing; the case goes to the owner and to reviewer R3/R8.
2. **pass** — all of: `verdict` is "confirmed" (firm or at threshold); not "mixed"; `dsr_min` ≥ 0.95.
3. **indications** — not pass, and all of: `n5_met`; `dsr_min` ≥ 0.80; `pct_max_N` ≥ 90; `sharpe_costs_x2` > 0; not "mixed"; `sharpe_ex_best_year` > 0.
4. **nothing** — everything else.

### Notes

- The DSR that decides always uses the trial counter (`N_final`). The effective N from variant correlations is informative only.
- Sharpe ratios entering V(a)/V(b) and the DSR are daily (not annualized); annualized values are for display only.
- "Indications" is not edge. "Pass" is not approval: only the holdout (not before 2027-12-01) can confirm a frozen rule.
- Every label is reported with "DSR ≤ x" and the N used.
