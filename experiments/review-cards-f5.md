# Review R4: Phase 5 cards 25–30 and the preflight (before sealing)

> **Reviewer:** R4 (plan D11), independent. I did not see the conversations that produced this work and judged only the
> repo. **Scope:** branch `feat/phase-5-cards` against `main` (commits ae62a06, 59e8f2f, 7ae0d77, 86cfbed, 67ba077,
> f89b409). **Method:** read-only. I read the plan (`c2110b0`), protocol v1.1, the catalog, the template, the decisions
> P1–P20, code B's decisions, the six cards, `src/phase5_signals.py` and its tests, the notebook at its pre-run and run
> commits, `src/verdict.py`, `src/search.py`, `src/report.py`, `src/backtest.py`, `src/long_flat.py` and the docs.
> I ran `python -m pytest -q` (763 passed). I did not run any backtest, report or notebook, and I loaded no prices or
> funding. The holdout and the seen block were not touched.

## Summary

The structure holds. The plan blob matches its hash. Every card cites `c2110b0`. Between 59e8f2f and HEAD only each
card's Status line and sections 5–9 changed. The pre-run → run diff of the notebook changes only outputs, execution
counts and metadata. The notebook prints only what P6 allows. Every number in the cards matches the saved output.
`preflight_counts` counts round trips the way the engine and `report.min_sample_check` will count a variant run alone.
No D5 decision can flip because of a counting error, because each "not run" card fails on a variant far below 30
(13, 16 and 18).

**Card 26 (F8.1), the only card that runs, cannot be coded in M4 without a new choice.** Its drawdown feature is
defined "from the first bar". But `make_rule` only receives the training bars, which start at `train_start`, while
the returned rule is applied to every bar from 2017-08-17. So the feature would mean different things in training and
in prediction (finding 1).

The other material problems:
- The counter rows that the cards say exist are missing (finding 2).
- The proxy that lets F8.1 run rests on a switching rate whose stated reason does not support it, and it is
  mislabelled as an "upper bound" (finding 3).
- The λ grid makes some variants likely to trade far less than the uniform proxy assumes (finding 4).
- The "no redesign" call was made within 7 minutes of the counts, under a claimed delegation, although P7 reserves it
  for the owner (finding 5).
- Card 30 cannot run on top of F8.1 as written, because its warm-up ends after F8.1's `train_start` (finding 6).
- Cards 29–30 have a section 1 vs section 4 contradiction and unrecorded deviations (finding 7).

Plan D4 counts any fix to sections 1–4 as +1 trial plus a deviation in section 8. Finding 1 needs such a fix before
card 26 is sealed.

## Findings

| # | Severity | Where | What is wrong | Why it matters | Proposed fix |
|---|---|---|---|---|---|
| 1 | **high** | `experiments/26_f81_regression.md:77`, `:79-81`; `src/search.py:171-186` (`purged_train_bars`: "the only data a `make_rule` receives") | x3 `drawdown` = close_t / max(close_{first bar…t}) − 1. Section 4 also requires every feature and the label to be "defined **inside the training bars** given to `make_rule`". Those bars start at `lo_k` (2018-04-01 expanding; `a_k` − 2 years rolling). The returned `rule_k` is applied to `bars.loc[:end]` from 2017-08-17 (`stitch_target`, `run_search`). So in training the running maximum starts at `lo_k`, and in the in-sample backtest and out of sample it starts at 2017-08-17. The two series differ whenever the maximum before `lo_k` exceeds later closes. The card does not say which domain each side uses. (The MA200, σ30 and 20-day-high features are fixed-length windows, so they agree on both sides once warmed up.) | The coefficients are fitted on one feature and applied to another. M4 would have to choose: (a) a closure over the full bars, which breaks code A's "no other path gives `make_rule` data" and the spirit of 1.2.c; (b) a fixed lookback; or (c) a maximum anchored at `lo_k` in both training and prediction. That is exactly the "new choice" section 4 forbids. The rolling sensitivity would also reset the reference each fold. | The owner chooses one definition before sealing, for example "running maximum from the fold's first training bar `lo_k`, the same in `make_rule` and in `rule_k`", or a fixed window such as max(close_{t−364…t}). Also state that every feature is computed positionally (rows). Record it in section 8 as a pre-run change of section 4: plan D4 → **+1 directional trial (N = 32)**. Then update section 5 (N, SR₀ ≈ 0.863 with SE 0.411) and `n_trials_after` in 5c. |
| 2 | medium | `experiments/trial-counter.md:9-15, 21-22`; cards 25/27/28 §5b ("The counter row is visible in `experiments/trial-counter.md`"); decisions P20 (`cards-decisions-f5.md:34`) | The branch does not touch `trial-counter.md`. None of the six rows P20 requires exists. The file still says the carry counter "has no rows yet". | Three cards state something false. Plan D5 asks for a visible row with the hash, so the counter currently understates what was planned and pre-registered. | Add the rows listed below, with the seal commit hash, in the same PR. |
| 3 | medium | `cards-decisions-f5.md:23-24` (P9, P10); `26_f81_regression.md:144-146, 219` | (a) P9 and P10 together turn F8.1 from "not run by design" (plan D4's monthly proxy needs a switching rate ≥ 0.845) into "run". The run needs rate ≥ 0.195 (floor(308·r/2) ≥ 30), and 0.25 is ASSUMED. The reason given, "a 30-day forecast refreshed every 7 days shares about 3/4 of its window", is about overlap of the labels. It does not imply a sign-change rate of the prediction. (b) Card 26 calls the 38 "an upper-bound proxy". With an assumed rate it is a point guess. The true upper bound is floor(308/2) = 154. (c) The rate was fixed knowing the gate it had to clear. That is not data snooping, but the proxy is not an independent check. (d) If the run gets fewer than 30 round trips, the verdict is "inconclusive (N5)", yet the 10 trials still go to the directional counter. The card does not say so. | The phase's only runnable model depends on one assumption. Honest labelling and explicit owner sign-off are what make it defensible. | Owner confirms P9 and P10 explicitly (in the PR or the card header). Replace "upper-bound proxy" with "assumption-driven estimate (rate ASSUMED 0.25; break-even 0.195; hard upper bound 154)". Add one line: "a run with < 30 round trips → inconclusive; its 10 trials still count". Because section 5 is not sealed yet, these are section 5 edits only. |
| 4 | medium | `26_f81_regression.md:81-87` (ridge on standardized x, intercept unpenalized, λ ∈ {0.001 … 10}) | This is arithmetic, not data. ZᵀZ/n has a diagonal of about 1, so λ = 10 shrinks the slopes by roughly 1/11 (orthogonal case) and ŷ ≈ ȳ. The sign then mostly equals the sign of the training mean, so the position is nearly constant within a fold. λ ∈ {0.001, 0.01, 0.1} shrink by about 0.1%, 1% and 9%, so they are near-duplicates. The proxy applies one rate to all five variants, and P7's per-variant D5 logic cannot be applied to F8.1. | If high-λ variants are chosen in some folds, the stitched strategy can fall below 30 round trips (see finding 3(d)). A variant that is flat over a fold has σ = 0 in sample and is not eligible. A near-constant long variant is close to buy & hold. Either way, "inconclusive" becomes more likely than the 38 suggests. | Do not change the grid silently: that is section 4, +1. At minimum, add a section 5 note that turnover is expected to fall with λ, and that the proxy is uniform across variants. If the owner prefers a grid that does not collapse to ȳ, it is a recorded pre-run change (+1). |
| 5 | medium | Cards 25 / 27 / 28 §5 ("No redesign … the owner delegating the call to the assistant"); P7 (`cards-decisions-f5.md:21`); git: run 67ba077 at 15:39:54, §5 f89b409 at 15:46:53 | P7 says a redesign is "only by the owner's decision after the counts". The record shows the call was made within 7 minutes of the counts by the assistant, under a delegation that is asserted but not evidenced. The decision sets three of four models to "not evaluable", so it changes the conclusions. | A conclusion-changing decision attributed to the owner should carry the owner's own confirmation. The reasons given are consistent with D5 and P7: keeping only V1 = 30 of card 27 would select with the counts, and no variant of 25 or 28 reached 30. | Owner confirms "no redesign" for 25, 27 and 28 in writing (PR comment or card line with date). If the owner wants a redesign, it is the single one D5 allows, and its variants count from when their estimate is written. |
| 6 | medium | `30_f72_sigma_layer.md:39, 53-56`; `search.py:311-317` (`_check_start_after_warmup`) | Card 30 keeps "the window, folds and `train_start` of the signal underneath". σ30 is first defined at bar 30, and the expanding percentile needs 365 past values, so p_t is first defined at about bar 395, around 2018-09-16 (DERIVED, assuming no missing day). The layered signal is NaN until then, while F8.1's `train_start` is 2018-04-01. `run_search` raises `ValueError` ("start … is inside the warm-up"). Card 29's MA200 warms up at bar 199 (2018-03-04) and fits. | If F8.1 passes, card 30 cannot run as sealed. A later `train_start` would be a new choice made after seeing F8.1's result. | Fix now, before the result exists. For example, state that card 30's `train_start` is the first bar with p_t defined plus one day, or lower `min_periods`. Either is a section 3/4 change of a conditional card with 0 trials spent: record it in section 8. |
| 7 | medium | `29_f73_trend_layer.md:24-25` vs `:59`; `30_f72_sigma_layer.md:24-26` vs `:58`; both §8 empty (`29:94-96`, `30:92-94`) | (a) Section 1 says a layer is refuted if "with and without the filter are equal within the error" (card 30: "or everything comes from one period"). Section 4 calls the with/without comparison "informative". As sealed, the layer's own claim is never graded. (b) Section 5 and the preflight are deferred until after the underlying signal's result is known (P16). That departs from plan D3/D4 (all cards sealed together, §5 written before any run), but neither card's section 8 records it. | (a) Without a fix now, a later section 5 must either contradict section 4 or leave the hypothesis untested. (b) The deviation is real, even if mostly mechanical (thresholds by reference to P3). | Before sealing, add the comparison criterion to section 4 in operational form. For example: the difference of net annual Sharpe, layered minus base, on the same days, > 1.645 × SE as an extra `verdict.Criterion`; and "not from one period" = Sharpe without the best year > 0 for the difference. Record it in section 8. Add a section 8 row for the deferral (P16), saying that §5 will only instantiate P3's thresholds and SR₀. |
| 8 | low | `25_f62_extreme_funding.md:54`; `28_f61_carry.md:47`; protocol 4.1.b | The first fold is 2021-01-01, while protocol 4.1.b says "the first starting on 2020-01-01". This is forced by funding data from 2019-09 plus warm-up, but it is not recorded in section 8. | A protocol rule is broken silently, even if harmlessly (neither card runs). | Add a section 8 row in 25 and 28 (forced by data availability; window fixed before any count). |
| 9 | low | `26_f81_regression.md:218` | "BTC only (plan D1); the catalog row pools BTC and ETH": false for F8.1. Catalog row 3 is "BTC spot 1d since 2017", and plan D1 names only rows 1–2 as deviations. | A wrong statement in the deviations log. | Delete the row, or reword it as "no deviation: the catalog row is BTC only". |
| 10 | low | `27_f43_breakouts.md:105-107, 134-136`; plan D5 text ("any variant with < 30 … → not run") vs P7 (per card) | P7 reads D5 more strictly than its text. It was fixed before the counts, so this is not snooping, and it is the reading that avoids selecting with counts. But it is what decides card 27 (V1 = 30 exactly), and card 27's section 8 does not record it. | A reader of the plan alone would expect V1 to run as a single fixed rule. | Add a section 8 row in 27 ("D5 applied per card, decision P7, fixed before the counts"). |
| 11 | low | Cards 25/27/28 §5 and 29/30 §5 (`phase_label(run_status="not run — N5 by design")`); `src/verdict.py:339-340` | `phase_label` has keyword-only parameters with no defaults, so the literal call raises `TypeError`. The docstring says the other arguments "may be None", meaning they must still be passed. | A notational slip. It will surface if anyone runs the call as written in M8. | Write `phase_label(run_status=NOT_RUN_N5, verdict=None, n5_met=None, n_final=None, dsr_min=None, pct_max_n=None, sharpe_costs_x2=None, sharpe_ex_best_year=None)`, or say "label by rule 1 of plan D10". |
| 12 | low | `28_f61_carry.md:18, 95, 109`; `29:42`; `30:41` ("plan M5", "plan M7") | `experiments/phase-5-plan.md` defines no milestones. The only M5/M7 in the repo are Phase 4's (`docs/backtester.md:36-38`, where they mean other things). | Dangling references in sealed sections. | Cite plan D3 (execution order), or define the M-labels in one place and cite that. |
| 13 | low | Cards 25–28 §5; protocol 8.1.d | The cards do not copy the preflight's start/end stamps (2026-12-11 21:39:42 / 21:39:43 UTC). | 8.1.d asks the card to take both stamps from the notebook's output. | Add both stamps next to the pre-run and run hashes. |
| 14 | low | `tests/test_phase5_signals.py:99-106, 122-129, 182-221`; `src/phase5_signals.py:89, 109` | (a) No test checks `preflight_counts` against `backtest.run_positions` + `report.round_trips` on synthetic data. P5's "what was counted is what runs" rests on reading the code. I checked it by reading and found it equivalent. (b) The hand fixtures have no bar with close_t = H_t (f43 entry) or m_t = θ (f61). The mutations `>=` for entry and `>=` for θ survive every test. The exit-side and p ≤ q equalities are covered. | Weakens the claim that the tests can fail on the strict inequalities the cards fix. | Add one synthetic test comparing `round_trips` and the forced exit with the engine. Add one equality bar for f43 entry and one for f61 θ (hand values). |
| 15 | low | Notebook cell 4 (`warnings.simplefilter("ignore", UserWarning)`) | It suppresses `join_non_candle`'s "dropped dates" warning, which would reveal funding days without a candle. Harmless here: `n_active == oos_days` on every window, so no candle is missing out of sample. | It hides a data-quality fact P6 could have printed as a count. | Next time, print the count of dropped dates (an integer, which P6 can allow) instead of suppressing it. |
| 16 | low | `26_f81_regression.md:88-92, 129-131` | (a) B1–B5 are not required to pass `assert_causal` and the code-A leak test, as the variants do. (b) B5's "OLS of y on s" does not say "with intercept" (B1–B4 do, via λ = 0 in the ridge formula). (c) A benchmark that is flat out of sample has an undefined Sharpe, and "max_b" is not defined for it. (d) Criterion (iv) has only "costs x2" as a sensitivity, while 8.3.a.1 lists log returns too. | Small gaps M4 would have to fill. | One sentence each in section 5 (still unsealed) or section 4 (+1 if section 4). Simplest: "benchmarks get `assert_causal` and the leak test; B5 with intercept; flat benchmark → Sharpe 0; (iv) also on log returns". |
| 17 | low | `26_f81_regression.md:29-30, 74-78`; catalog `docs/model-catalog.md:738-739` (M8 common block), `:283` | The catalog wants each ML feature to have "a card or a reason written in advance; otherwise, hypothesis = 0". x3 `drawdown` has neither, only one word in section 1. All four features were looked at descriptively before (MA200 and σ in notebook 10; "near the high" is an open question that "adds to the counter if touched"). That prior exposure is counted (B1–B4 are +1 each) but not disclosed. | Feature choice "built by looking" is the catalog's first ML bias. Disclosure is the protocol's remedy. | Add one section 8 line: "features previously seen descriptively (nb 10, 'near the high'); x3 has no catalog card: its reason is …". |
| 18 | low | Cards 25–28 §1 ("net of costs × 2") vs §5 / P3 (decided at costs × 1, × 2 a sensitivity) | The claim is stronger than the decision table. A "confirmed" at × 1 that fails at × 2 becomes "confirmed, at threshold" (2.3.b), not "refuted". | A wording mismatch; the reader may over-read a confirmation. | Say in section 5 that × 2 enters through firmness (2.3.b). Do not edit section 1. |
| 19 | low | `26_f81_regression.md:142-143`; plan D10 | For F8.1, "indications" ignores criterion (iv). A model that loses to its best single feature (the catalog's refutation) can still be labelled "indications". | This follows the plan, so it is not a conflict, but it should be visible next to the label. | Add to section 5: "the phase label is reported together with criterion (iv)". |
| 20 | low | Notebook cell 8; `26:144-145` | The count of Mondays (308) ignores the Sunday 2019-12-29 decision, which sets the position on 2020-01-01…05. Each fold start can also change the position mid-week (the new `rule_k`'s latest Sunday value). | It does not change the proxy (floor(309 × 0.25 / 2) = 38), but "weekly" is not strictly weekly at the 5 fold boundaries. | Mention it in section 5 as a known detail; no recount needed. |
| 21 | low | `28_f61_carry.md:75-90` | F6.1 operational definitions are complete enough for plan D3 (weights, 5% band, two-leg round trip, benchmarks, 10% kill switch). Three small gaps: (a) "equity" in the 5% rule (spot value + perp margin + unrealized P&L + funding?) is not defined; (b) "liquidation of the short at 1x: reported" sits awkwardly with protocol 2.2.b ("at 1x the account cannot be liquidated", written for longs); (c) "random on/off with the same spells" differs in wording from plan D7-C's "random on/off blocks". | None changes anything now (card not run), but the card is the template if F6.1 returns at the pivot. | Note them in section 9 ("open for a future version"). |
| 22 | low | `30_f72_sigma_layer.md:55`; catalog row C2 (`model-catalog.md:272`) | The catalog says "one window and one threshold fixed in advance"; the card has two thresholds (67, 80). P16 cites "catalog C2" without recording the difference. | An unrecorded deviation from the catalog. | Add a section 8 row. |
| 23 | low | git: ae62a06 15:33:13 and 59e8f2f 15:33:18 | The decisions and the cards were committed 5 seconds apart, so "decisions fixed before any card was written" rests on the author's word. The same holds for "no earlier run" (protocol 8.1.b says so explicitly). | It is inherent, but it should be said rather than implied. | One line in the decisions header: "order of writing not provable from git (5 s apart)". |
| 24 | low | Repo root: untracked `catalog-source-f3.md`, `prompt-model-catalog.md` | Untracked working files. | They must not slip into this PR. | Leave them out of the commit, or move them outside the repo. |

## Counter rows to add (`experiments/trial-counter.md`)

Use the card's **seal commit** (the commit after R4's fixes; today the last commit that changed each card is f89b409).
Plan D2 order: F6.2 → F8.1 → F4.3; F6.1 on its own counter.

| Date | Model | Variant | Dataset | Window (UTC) | Directional BTC counter | Delta-neutral carry counter | Unit | Reason | Card commit | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-11 | F6.2 extreme funding (experiment 25) | `f62_h10`, `f62_h30` (q 10, min_periods 180) | Binance BTC/USDT spot 1d, development; signal from Binance USDⓈ-M BTCUSDT funding | 2021-01-01 → 2025-11-30 | +0 → ≥ 21 | — | trial | plan D5: preflight 28 / 13 round trips (< 30); P7 per card | seal hash (preflight 86cfbed / 67ba077) | not run — N5 by design |
| 2026-12-11 | F8.1 ridge regression (experiment 26) | `ridge_l0.001` … `ridge_l10` (5) + benchmarks B1–B4 single features, B5 equal weights (5) | Binance BTC/USDT spot 1d, development | 2020-01-01 → 2025-11-30 | +10 → ≥ 31 (**+11 → ≥ 32** if finding 1 is fixed as a section 4 change) | — | trial | 5 variants + 5 benchmarks of the refutation (plan D6) | seal hash | planned (run in M4) |
| 2026-12-11 | F4.3 Donchian breakouts (experiment 27) | `donchian_20_10`, `donchian_55_20` | Binance BTC/USDT spot 1d, development | 2020-01-01 → 2025-11-30 | +0 → ≥ 31 (≥ 32) | — | trial | plan D5: preflight 30 / 16 (V2 < 30); P7 per card | seal hash | not run — N5 by design |
| 2026-12-11 | F6.1 delta-neutral carry (experiment 28) | `carry_theta0`, `carry_theta3bp` | Binance BTC/USDT spot + USDⓈ-M BTCUSDT perpetual, 1d, development | 2021-01-01 → 2025-11-30 | — | +0 → ≥ 1 | trial | plan D5: preflight 20 / 18 (< 30) | seal hash | not run — N5 by design |
| 2026-12-11 | F7.3 MA200 layer (experiment 29) | `ma200`, `ma200_band2` | counter of the signal underneath (F8.1 → directional) | that of the signal underneath | +0 today (+2 only if a signal is labelled "pass") | — | trial | plan D6, P16 | seal hash | planned (conditional) |
| 2026-12-11 | F7.2 σ layer (experiment 30) | `sigma30_p67`, `sigma30_p80` | as above | as above | +0 today (+2 only if the condition is met) | — | trial | plan D6, P16 | seal hash | planned (conditional) |

Also update the footer sentence "a delta-neutral … counter … has no rows yet".

## What I checked and found fine

- **Plan identity.** The sha256 of `git show c2110b0:experiments/phase-5-plan.md` is `19983087…2fb8084`, as every
  card cites. The working-tree sha256 differs only because of the CRLF checkout (`i/lf w/crlf`), as code B's B17
  already noted. `git diff c2110b0 HEAD -- experiments/phase-5-plan.md` is empty. All six cards cite `c2110b0`.
- **Sealing (plan D4, protocol 8.1.c).** `git diff 59e8f2f HEAD` on the six cards changes only the Status line and
  sections 5–9; sections 0 (other than Status) through 4 are byte-identical. The code commit (7ae0d77) comes after
  the cards' sections 0–4 and before the pre-run commit, as P5 requires. The decisions file is unchanged since ae62a06.
- **Pre-run → run (protocol 8.1.b).** Same number of cells, every `source` identical. Only outputs, execution
  counts, per-cell execution timestamps and `language_info` changed. The pre-run commit had no outputs. The run's
  HEAD stamp is 86cfbed. Start and end stamps are printed (8.1.d). numpy 2.5.4 and pandas 3.1.1 are asserted. The
  kernelspec (`.venv (3.13.7)` / `python3`) is the same as notebooks 20–24, so I saw nothing "temporary" in the
  metadata, and the version assert guards the environment.
- **What the preflight prints (P6).** Only the stamps, HEAD and versions, "assert_no_holdout passed", six
  "assert_causal passed" lines, the integer table (oos_days, n_active, nan_days, round_trips, position_changes,
  d5_met), the per-card yes/no, card 26's 308 / 0.25 / 38 line, and the count 1 of days with fewer than 3 prints. No
  prices, rates, returns, quantiles, plots or other dates. Data come only from `data/16_...`, with
  `assert_no_holdout(require_dev=True)` on both files and a check on the first bar.
- **Numbers in the cards against the output.** 25: 28/56 and 13/26, 1,794 days. 27: 30/60 and 16/32, 2,160 days.
  28: 20/40 and 18/36, 1,794 days. 26: 308, 0.25, 38. Fewer-than-3-prints days: 1. All match. Recomputed by me
  (DERIVED): 1.645/√(1794/365) = 0.742; 1.645/√(2160/365) = 0.676; SR₀(N 31, SE 0.411) = 0.858; P19 values 0.885,
  0.868, 0.878, 0.385, 0.964; Mondays in [2020-01-01, 2025-11-30) = 308; first F6.2 signal 2019-09-11 + 180 days =
  2020-03-09; first F6.1 signal 2019-09-17; MA200 first defined on bar 199 = 2018-03-04 (a Sunday).
- **`preflight_counts` against the engine.** Active rows = `[start, end)`. That matches `run_positions`:
  `build_segments` drops the last candle (2025-11-30, since the out-of-sample end is
  min(2025-12-01 − 1 day, DEV_END)), and the first candle is long before `start`. The executed position is
  `signal.shift(1)` (`long_flat.positions`). An entry on the first active day counts, because the account starts flat
  and buys. The forced exit counts, as in `report.round_trips` (one buy = one round trip) and
  `min_sample_check(test_days, len(round_trips))`. `oos_days = end − start` = `test_days`. Missing days: n_active =
  oos_days on every window, so there are none out of sample. The stitched strategy can differ from either variant
  only through selection, which does not matter for cards that do not run. No D5 outcome can flip: each card fails on
  a variant at 13, 16 or 18.
- **`src/phase5_signals.py` against the specs.** f62: expanding percentile past-only and strictly below, `p ≤ q`,
  NaN → no trigger, rolling max over `hold` rows, NaN before the first defined p. f43: `shift(1)` then
  `rolling(n, min_periods=n)`, state 0 at index max(n_entry, n_exit), rule applied on that bar, strict inequalities.
  f61: `rolling(window, min_periods=window).mean()`, `m > θ`, NaN m → 0 after the first defined one. All are causal.
  The funding rules read only `bars[col]`, with no closure, and the notebook's lambdas pass their own `b`. I
  re-derived every hand value in the decisions file by hand (f62 percentiles and both signals, both f43 cases, both
  f61 cases, both preflight cases) and they agree.
- **Tests.** Hand values, a look-ahead mutation (`shift(-1)`) caught for each rule, a funding column-dependence
  test, a mixed NaN fixture, a missing-days fixture, argument validation. The suite passes: 763.
- **Funding time convention (1.2.c, plan D8).** Day t = the 00:00, 08:00 and 16:00 prints of t; fewer than 3 → NaN;
  known at the close of t; the 00:00 print of t+1 belongs to t+1. It enters `bars` through `join_non_candle` after
  the holdout check. Cards 25 and 28 state the convention and the window.
- **Card 26 otherwise.** Purge 31 ≥ label horizon 31 (label opens t+1 → t+31), and the label must lie inside the
  training bars. Ridge closed form with an unpenalized intercept, standardizer fitted inside `make_rule`. Sunday
  decision → Monday open. N = 21 + 5 + 5 = 31 is right under 5.2.e (a) and plan D6 (F6.2 not run). Criterion (iii)
  uses N = the variants (protocol 6, benchmark 4, main). The phase label uses N_final through `phase_label_inputs`
  (reuses the report's sensitivity when N_final = 31). Criterion (iv) is a well-formed `verdict.Criterion` (finite
  margin ≥ 0, non-empty sensitivities, unique name). With the floor counter, criterion (ii) is `upper_bound_only`, so
  `_firm_pass_margin` makes any "confirmed" "at threshold", as the card says. The decision table maps onto
  `verdict()` (N5 first, no `card_inconclusive`) and onto `phase_label()` (inconclusive by N5 → not evaluable).
  Seeds 26/126/…/426, the folds (2020-01-01 start, protocol 4.1.b) and the report settings match P3 and P4. The
  file:line references of card 24's engine convention still point to the right lines at HEAD (`long_flat.py:88-89,
  97-98, 112, 115-116, 120-122, 225-247, 228, 239, 256, 281, 338-343`; `costs.py:149-150`).
- **Cards 25, 27, 28.** D5 is applied per card (P7) with labels "not run — N5 by design", 0 trials and "not
  evaluable". The "no redesign" reasoning is consistent with D5 and P7 (see finding 5 for who decided). F6.1 states
  weights, rebalancing band, two-leg round trip, benchmarks and its own 10% kill switch, as plan D3 asks (gaps in
  finding 21).
- **Cards 29–30.** Deferring the preflight (P16) is consistent with plan D3's "layers (if they apply)" and D6's "+4
  per signal that passes". The condition (a "pass" by `phase_label` with N_final before any layer trial) is
  computable before the layers run. See findings 6 and 7 for what is missing.
- **Holdout and seen block.** Nothing in the branch reads data after 2025-11-30. Both data files are from
  `data/16_...`.
