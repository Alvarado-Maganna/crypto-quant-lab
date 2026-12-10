# Independent review: protocol report (M3) and trio cards (M4)

Reviewer: independent subagent (general-purpose), 2026-12-09, on branch feat/trio-cards. Saved unedited.

---

## Verdict

Engine side is largely sound — 560 tests pass, the holdout is unreachable, costs × 2 doubles exactly the fee and spread/impact parts for the strategy and every benchmark (funding not involved), the random benchmark is built from the strategy's own executed exposure on the same dates, and the certified known answers copied into the F4.1 card match the stored outputs of notebooks 17/18/19 with the right cells and windows. Two things block approval as-is: (1) `report.py` computes "Max drawdown (USDT)" with a definition that contradicts the protocol text and the notebooks (draft B5), and (2) the F4.2/F4.4 cards are not fully closed pre-registrations — the role of the "DSR bar" (b) in the verdict is undefined, the protocol's own DSR verdict rule (5.3.g) is left out of confirm/refute, and the catalog's written refutation criteria were replaced without a logged deviation. Smaller gaps: 5-seed bootstrap and log-return sensitivities are incomplete (8.3.a), the minimum-sample rule uses 365.25-day years and counts rows, the ±3σ percentile tolerance ignores the noise in the reference figure, and the reproduction-diagnosis procedure has a loophole.

## Findings

**1. PROBLEM — Max drawdown (USDT) is not "the same fall"** — `src/report.py:72-76, 98-104`; `tests/test_report.py:64-72`.
Protocol 3.2: "Max drawdown (USDT) | The same fall in USDT, measured from the peak balance". Notebook 17 (cell 12, "USDT lost peak → trough") uses the deepest-% episode's USDT loss. `drawdown_stats` instead returns the largest USDT fall of any episode ("The two drawdowns can come from different episodes"), and `test_drawdown_hand_b` locks this in. Evidence (synthetic nb17-shaped B&H curve): `max dd % 0.8322 peak 2021-01-01 | max dd USDT 11500.0 peak 2021-01-04` vs deepest-% episode USDT loss 3,640 — real B&H would report the 2021–22 fall, not nb17's 3,640 USDT. Fix: table column = USDT loss of the deepest-% episode from its peak; optionally a separately labelled "largest USDT fall" extra; update B5 and the hand test.

**2. PROBLEM — F4.2/F4.4 verdict not fully closed** — `experiments/23_f42_tsmom20.md:102-122`, `experiments/24_f44_zscore.md:106-127`.
(a) The "DSR bar ≈ 0.77/0.78" (b) is listed under "the two comparisons" with no outcome attached; the confirm/refute table only uses Sharpe > 0.677. (b) Protocol 5.3.g makes min DSR ≥ 0.95 with N = counter after the verdict rule; the cards leave it out. (c) SR₀ is the DSR = 0.5 bar, not 0.95 (catalog: DSR ≥ 0.95 needs ≈ 1.44); the card's 0.77/0.78 uses SE 0.412 while the report computes SR₀ from the strategy's own SE — which governs is unstated. (d) The catalog's refutation criteria (F4.1/F4.2: "does not beat buy & hold in USDT with the same exposure …, DSR < 0.95 with the true N, or the gain comes from one episode"; F4.4: "… with costs ×2, or only in one period") were replaced silently, with no section 8 entry. (e) Sharpe > 0.677 is a significance test vs 0, which protocol 6 calls "too easy" (random with same exposure has median 0.44); the cards pass `percentile_threshold=95` but the percentile plays no part in the verdict. Evidence: card text "(b) the DSR bar with N = 19: SR₀ annual ≈ 0.77 … the report also gives 'DSR ≤ x' … and its distance to 0.95" (no outcome); computed 0.412 × z(N) = 0.7638/0.7737/0.7831 for N = 18/19/20. Fix: a closed decision table (e.g., "confirmed only if Sharpe > 0.677 AND DSR ≤ x with x ≥ 0.95 AND percentile ≥ 95 vs max-of-N; otherwise refuted; N5 → inconclusive"), or explicitly declare (b)/percentile informational; log the deviation from the catalog criteria in section 8; state which SR₀ (0.412-based vs report) is shown; fix the garbled "V = SE², SE annual 0.412, × √365" (should be V = (0.412/√365)², SR₀ daily × √365).

**3. GAP — Source of 0.677 not stated; its bootstrap sensitivity undefined** — cards 23/24 §1, §5a; F4.1 `5c`.
0.677 = 1.645 × 0.412 from `experiments/costs-and-evaluability.md` Table 3 row "5.9 | 2,154 | (a) normal | 0.412 | 0.677" — not cited in any card. It is for 2,154 days and a normal i.i.d. assumption, not this 2,160-day window or the strategy's own skew/kurtosis SE (protocol 3.3.a, 7.b). Protocol 3.3.c requires the verdict to be recomputed with the bootstrap CI wherever a hypothesis uses an SE; the cards don't say how an SE-built threshold is recomputed under that sensitivity. Fix: cite the table row; state 0.677 is a fixed ex-ante number (not recomputed); pre-register the bootstrap sensitivity (e.g., "verdict repeated with the strategy's bootstrap 95% CI lower bound > 0").

**4. GAP — 8.3.a sensitivities incomplete in the report** — `src/report.py:576, 637-638, 463`.
Bootstrap CI uses only the main seed (protocol 8.3.a: "5 seeds (of the random benchmarks and the bootstrap)"); at costs × 2 only the main seed. Log returns: only the strategy/benchmark log Sharpe is given — no log-return DSR, PSR, or max-of-N threshold/percentile, so a verdict using them cannot be recomputed under log returns. Fix: loop the bootstrap over all seeds; add log-return DSR/PSR/percentile-threshold, or state per card that those sensitivities do not apply.

**5. ADJUSTMENT — Minimum-sample uses 365.25 and counts rows** — `src/report.py:47, 359-367, 644`; `tests/test_report.py:259-262`; deviation rows in cards 23/24.
2 years = 2 × 365.25 → 731 days, conflicting with protocol 3.1.e (years = days/365) and the lab's own Table 3 ("2 | 730"); it also uses `meta["n_days"]` (rows), while CAGR uses calendar days. Evidence: `min_sample_check(730, 40)` → `days_ok: False, inconclusive_forced: True`. No effect for the 2,160-day windows, but inconsistent. Fix: 2 × 365 = 730 calendar days (meta end − start), or raise for v1.1; don't label it "post-inspection" while the code is pinned.

**6. ADJUSTMENT — F4.1 run C tolerance ignores reference noise** — `experiments/22_f41_sma20_reproduction.md:136-146`.
σ = √(0.893·0.107/1000) ≈ 0.98 treats 89.3 as the truth, but 89.3 is itself a 1,000-path MC estimate (with interleaved RNG). The difference of two estimates has σ ≈ 1.38 → [86.4, 92.2] fails a correct engine ≈ 3.6% of the time, not 0.27%. Evidence: computed P(outside) = 0.0359; nb18 cell 28 seeds 18–22 mean 89.32, sample sd 0.76. Also missing: deterministic window-C figures that an engine bug would change exactly (nb18 cell 10: SMA(20) Sharpe 0.760, 6,203.8 USDT, 161 round trips; B&H 0.741, 7,869.8 USDT). Fix: centre on 89.32 (5 seeds) with σ ≈ 0.98·√(1 + 1/5) ≈ 1.07 → [86.1, 92.5], or widen to ±3·1.38; add the deterministic window-C figures as strict criteria (±1 USDT, exact round trips).

**7. GAP — Diagnosis procedure can become convention snooping** — `experiments/22_f41_sma20_reproduction.md:153-157`.
"A convention changed without a test → +1 trial" implies a convention changed *with* a synthetic test costs 0; no cap on diagnosis attempts; no rule for who decides "engine error" vs "notebook error" before seeing whether the fix restores the figure. F4.2/F4.4 pin only `src/report.py@0b0a010`, not backtest/long_flat/costs/metrics, which a fix would change. Fix: a difference is a bug only if the code violates its documented convention (docstring/protocol/card), with the synthetic test written from that documentation before the re-run; any change to a documented convention = protocol version bump + 1 trial regardless of outcome; log every attempt, cap attempts; pin the full repo commit in all three cards and state that a post-diagnosis re-pin is logged as a deviation in cards 23/24.

**8. ADJUSTMENT — F4.2 "twin" diagnosis has no threshold** — `experiments/23_f42_tsmom20.md:92-94`; catalog trio table "very different results = bug".
"No expected value is fixed" for position agreement, yet the catalog treats "very different results" as a bug — decided after seeing. Fix: pre-fix a trigger (e.g., agreement < X% or Sharpe gap > Y → engine audit before any verdict), or state it is informational and cannot change the verdict or trigger a re-run.

**9. ADJUSTMENT — F4.4 state depends on the first bar passed to the rule** — `experiments/24_f44_zscore.md:52-55, 72-73`.
"The state starts at 0 … at the first bar with a defined z (the 20th bar of data)"; `backtest.run` passes `bars.loc[:end]` as received, so the 2019-12-31 position depends on which first date the notebook loads. `assert_causal` can't detect this (both calls share the same first bar). Practically the state resets at the first z ≥ 0, so dependence should vanish quickly. Fix: pin "bars passed to the rule start at 2017-08-17 00:00 UTC (first Binance candle)"; state gaps are counted in rows (as the F4.2 card does); report the state at the 2019-12-31 close.

**10. ADJUSTMENT — Asymmetric Sharpe criterion** — card 22 §5a.A/B.
"Sharpe equal to 0.88 / 0.78 at 2 decimals" with weights 0.884/0.782 accepts [0.875, 0.885) / [0.775, 0.785): 0.8851 fails while 0.8751 passes. Fix: |Sharpe − 0.884| ≤ 0.001 (exact reproduction is expected: same `run_long_flat`/`close_at_end`, same window), or |Δ| ≤ 0.005.

**11. ADJUSTMENT — `build_report` runs the rule before validating bars** — `src/report.py:625-628, 494-499`.
`_warmup` calls `rule(bars.loc[:end])` before any `_check_bars`. No leak (rule only sees ≤ end), but it breaks the protocol 1.2.a ordering and gives an unclear error for a naive index. Evidence: bars to 2026-03-19 → rule called once, then `HoldoutViolation`; naive index → `TypeError: Cannot compare tz-naive and tz-aware…` instead of the documented `ValueError`. Fix: call `backtest._check_bars(bars)` first in `build_report`.

**12. ADJUSTMENT — Seeds not enforced** — `src/report.py:620-622`.
`seeds=[None]` is accepted (verified) → non-reproducible random benchmarks. Fix: require ints; reject `None`.

**13. ADJUSTMENT — One zero-variance bootstrap resample → whole CI NaN** — `src/report.py:445-463`.
`np.quantile` with any NaN returns NaN. Evidence (synthetic, 2,160 days): ≈1.9% exposure (5 spells) → CI NaN in 5/5 seeds; 2.8% (10 spells) and above → 0/5. Acceptable for F4.4 because a rule that rarely trades (< 30 round trips) is already forced "inconclusive" by N5, but no card says what a NaN CI means for firmness. Fix: pre-register "NaN bootstrap CI → firmness 'at threshold'", and report the count of NaN resamples.

**14. ADJUSTMENT — DSR margin under a floor counter is one-sided** — `src/report.py:588-590, 705-712`.
With "DSR ≤ x", the margin/"≥ 1 SE: yes" is meaningful only if x < 0.95; if x > 0.95 it is an upper bound and cannot show a firm pass. Fix: flag it in the output.

**15. ADJUSTMENT — Exposure counted in days** — `src/report.py:422`.
Share of days, while protocol 3.2 cites `metrics(run)["time in market (%)"]` (duration-weighted). Equal without gaps; nb17–19 had 0 gaps. Fix: weight by duration or document.

**16. ADJUSTMENT — Draft-list and catalog inconsistencies.**
B8 is missing from every B-list (code docstring, template, cards) with no explanation; the cards' B5 omits "running peak starts at the initial balance" (in `report.py:15, 72`). Catalog card F4.1 says "Own trials 1 (fixed)" while card 22 / trio table say 0.

**17. GAP — Important behaviour untested** — `tests/test_report.py`.
HAND tests are independent but cover only small formulas (verified: Φ⁻¹(.99) − Φ⁻¹(.95) = 0.68149; z(20) ≈ 1.90 → SR₀ 0.03801; tolerances 1e-9 / 1e-6 USDT are tight). Untested: a hand value for `metrics_row` (CAGR years = days/365, Calmar, Sortino, annual SE); buy & hold paying exactly 2 sides inside `build_report`; exact ×2 doubling for the benchmark and random rows (I verified it holds: cost/notional ratio 2.000000 for strategy, B&H, SMA20); `HoldoutViolation` via `build_report`; `None` seed rejection; log-return Sharpe; "mixed" flag in the report; drawdown/N5 with missing days. Fix: add these tests; `test_min_sample_hand` should change with finding 5.

**Checked and consistent:** nb17 cells 12/14/20/32 (20,753.56 USDT, Sharpe 0.884, 3,007 days from 2017-09-06); nb19 cell 16 (SMA(20) fixed 4,149.0 USDT, Sharpe 0.782, 127 round trips, 2020-01-01 → 2025-11-30, 2,160 returns, new account; cell 35 "0.78 ± 0.41; 4,149 USDT"); nb18 cell 8 (window 2018-03-05, 2,827 days) and cell 28 (89.3 seed 18; 89.8/90.2/88.2/89.1); nb18 restarts the account at 2018-03-05 as the new engine does. Day counts 3,007 / 2,160 / 2,827 correct; warm-ups SMA(20) 20, TSMOM 21 bars, consistent with `_warmup`. Trial counts consistent across the three cards, template and `trial-counter.md` (≥18 → ≥18 → ≥19 → ≥20, "≥", unit "variant"), matching the catalog's ≥18 → ≥20 and DSR bars 0.764/0.774/0.783. No expected result for F4.2/F4.4 in either card. Conventions: simple returns, rf 0, ddof 1, √365, raw kurtosis in DSR, V(b) = daily SE², strict "<" percentile (as nb18), `np.quantile` linear (as nb18's `np.percentile`). Holdout/look-ahead: nothing in `src/report.py` can use data after t or reach > 2025-11-30; every run goes through `_check_bars(require_dev=True)` and `_check_end`.

**Test count:** `.venv` pytest -q → **560 passed** (34 in `tests/test_report.py`).
