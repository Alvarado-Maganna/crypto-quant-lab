# Phase 5, F8.1 run (card 26) — code decisions (fixed before any code or run)

> **Status:** fixed on 2026-12-11 (Phase 5, chat 5 "F8.1 run", M4), before any F8.1 code was written and before any
> run; committed as the first commit of the branch `feat/phase-5-f81-run`. Reviewed afterwards by R5 together with
> the code, the notebook and the result.
> **Governed by:** `docs/evaluation-protocol.md` v1.1; `experiments/phase-5-plan.md` (`c2110b0`; Git blob sha256
> `1998308758d0df911cb4df93bdfad6b4748d1ad7f8268bfc955e91c7b2fb8084`); `experiments/cards-decisions-f5.md` (P1–P20);
> card `experiments/26_f81_regression.md` (sealed, `748e45d`). Nothing here changes any of them. These decisions only
> fix what sections 4 and 5 of card 26 leave open (names, where the code lives, edge cases, how it is tested).
> **Repo state when fixed:** `main` = `6e984fc` (merge of PR #35), 768 tests.
> **Owner confirmation:** the owner asked for the assistant's opinion and, under the owner's standing rule for these
> chats ("if I say 'va' / ask what you think, you give your opinion and fix it as is"), adopted E1–E17 unchanged.

## Reading of card 26 section 4 (no change to sections 1–4)

- The label y_t = ln(open_{t+31} / open_{t+1}) counts **rows** (bars), like the feature windows ("every window counts
  rows"). Leak-free by construction: `make_rule` only receives bars dated before `a_k − 31 days`, so a label that
  does not fit inside them is NaN and the row does not enter training.
- `make_rule` computes the features **from the training bars only**; the prediction rule computes them from the bars
  it receives. With row-counted windows both give the same value on every row where both are defined (tested).
- A row enters training or prediction only if all four features are defined (card 3b "Warm-up"); this applies to the
  benchmarks too (B1–B4 do not predict on rows where another feature is still undefined).

## Decisions

| # | Decision | Fixed | Why |
|---|---|---|---|
| E1 | Branch and this file | Branch `feat/phase-5-f81-run`; this file is its first commit (sha256 checked). | "Written before" lives in the repo. |
| E2 | Where the code lives | **New module `src/f81_ridge.py`**, tests `tests/test_f81_ridge.py`. `src/phase5_signals.py` and the engine (`backtest`, `search`, `report`, `verdict`) are not touched. | P5: changing `phase5_signals` functions = +1 for the cards using them; card 26 §5c: the pin changes only the F8.1 code and the notebook. |
| E3 | Functions | `f81_features(bars, *, ma=200, sd=30, dd=200, hi=20) -> DataFrame` (columns `dist_ma200`, `sigma30`, `drawdown200`, `dist_high20`); `f81_label(bars, *, h=30) -> Series` (y_t = ln(open_{t+1+h} / open_{t+1}), row shifts); `ridge_fit(Z, y, lam) -> (intercept, b)`; `weekly_signal(pred) -> Series`; `make_ridge_rule(lam, **windows) -> make_rule`; `make_benchmark_rule(kind, **windows) -> make_rule` with kind in `"x1"…"x4"`, `"equal"`; `benchmark_oos(bars, benchmarks, test_periods, *, train_start, purge_days, label_horizon_days) -> dict`; `criterion_iv(rep, bench) -> verdict.Criterion`. Docstrings cite card 26 and this file. | One function per idea, each tested alone. |
| E4 | Windows as arguments | Windows and h are keyword arguments whose defaults are the card's values (200, 30, 200, 20; h = 30). The notebook uses the defaults and asserts them. | HAND values with windows of 2–3 rows; the rule does not change. |
| E5 | Training rows | **Daily** rows of `train_bars` with x1–x4 and the label defined. `search.fit_standardizer` is fitted on **those same rows**; the ridge on their standardized values. | Card §4 ("training rows"; overlapping daily labels only used to fit). |
| E6 | Ridge solve | `b = np.linalg.solve(ZᵀZ/n + λI, Zᵀ(y − ȳ)/n)`, intercept ȳ, n = training rows; never an explicit inverse. Z is centered (standardized on the same rows), so the intercept is ȳ. | Same formula as card §4, numerically safer. |
| E7 | Sunday | `index.dayofweek == 6` (UTC). A Sunday missing from the data = no decision that week; the previous position carries. Other days: the value of the most recent Sunday close (forward fill). NaN before the first Sunday with every feature defined. | Card §4 "Signal". |
| E8 | A Sunday with an undefined prediction after the first defined one | Keeps the previous position (no decision). Tested. The notebook prints how many such Sundays exist in the bars (a count only; expected 0 with row-counted windows and no NaN candles). | Not covered by the card; made visible. |
| E9 | Tie ŷ = 0 | Flat (0): the card's strict `>`. Tested with an exact 0.0; the mutation to `>=` must fail. | Ties on every strict inequality. |
| E10 | B5 | ρ_j = Pearson correlation of z_j with y on the training rows; w_j = `np.sign(ρ_j)` (`sign(0) = 0`: that feature weighs 0); s = mean_j w_j·z_j; OLS of y on s **with an intercept**. s with σ = 0 → `ValueError`. B1–B4: OLS with an intercept on one standardized feature (= `ridge_fit` with λ = 0). | Card §4 and §5 ("B5's OLS has an intercept"). |
| E11 | How the benchmarks run | `search.run_search(bars, benchmarks, folds, end, mode="expanding", train_start=…, purge_days=31, label_horizon_days=31)` (it refits per fold and runs `backtest.assert_causal` on every `rule_k`); its `chosen` is **ignored** (benchmarks not eligible); out-of-sample series from `search.variant_oos_results` at `cost_scale` 1 and 2. Per benchmark: net annual Sharpe × 1 and × 2 (`report.annual_sharpe`) and log-return Sharpe × 1 (`report.log_sharpe`); a series with σ = 0 → Sharpe 0 (card §5). The dates must equal the strategy's (`report.check_same_dates`). | Public functions only; no engine change. |
| E12 | Criterion (iv) | `verdict.Criterion(name="beats every benchmark (catalog refutation)", passed=sr > max_b, margin_se=abs(sr − max_b)/se, sensitivities={"costs x2": sr_x2 > max_b_x2, "log returns": sr_log > max_b_log}, upper_bound_only=False)`; sr = `rep.base["rows"]["strategy"]["sharpe"]`, se = `rep.base["rows"]["strategy"]["sharpe_se"]`, sr_x2 = `rep.x2["rows"]["strategy"]["sharpe"]`, sr_log = `rep.base["uncertainty"]["strategy"]["sharpe_log"]`. | Card §5; same sources as `criteria_from_report`. |
| E13 | Verdict and label | `c1, c2, c3 = verdict.criteria_from_report(rep, sharpe_threshold=0.676, dsr_threshold=0.95, percentile_threshold=95, percentile_source="max of N, main")`; `v = verdict.verdict([c1, c2, c3, c4], n5=rep.n5, mixed=rep.base["mixed"]["mixed"])`; `phase_label(run_status=verdict.RUN, verdict=v, **phase_label_inputs(rep, btc, n_final=32))`. Reported with "DSR ≤ x", N = 32 and criterion (iv). | Card §5; no hand-made verdict. |
| E14 | Tests | HAND values below (atol 1e-9; signals exact, NaN equals NaN); training features = prediction features; `backtest.assert_causal` on every rule; a code-A-style leak test (prices × 10 from a₃: choices, in-sample Sharpes, standardizer, ridge coefficients and positions up to a₃ unchanged) for the ridge and for the benchmarks; mutations that must fail: `>=` for `>`, a feature read with `shift(-1)`, `ddof=0`, label with h − 1, standardizer fitted on all the bars. | Lab habit. |
| E15 | Notebook | `notebooks/26_f81_regression.ipynb`, modelled on notebook 24 (constants with `card:line`, stamps, HEAD, pin diff empty, numpy 2.5.4, data only from `data/16_…` without download, `assert_no_holdout`, missing-day count, quick HAND checks, the run, verdict table (i)–(iv) with margins and sensitivities, firmness, phase label, everything section 5 lists as informative, a per-fold table with the chosen λ). | Card §5 and nothing else. |
| E16 | Pin | The commit adding `src/f81_ridge.py` + `tests/test_f81_ridge.py` is the pin (card §5c); the notebook is committed after it and asserts `git diff --stat <pin> HEAD -- src/ tests/ requirements.txt` is empty. | Card §5c. |
| E17 | Run time | Printed by the notebook. Estimate 20–35 min (DERIVED from `docs/backtester.md` §3.5). | To separate the wait. |

## Hand-computed values (DERIVED; computed outside the repo, two independent implementations agree)

Path A: pure Python loops (`math` only, Gauss–Jordan solve). Path B: pandas `rolling` + numpy, ridge by augmented
least squares `[Z; √(nλ)·I] b = [y − ȳ; 0]`. Largest difference ≤ 6e-16; signals identical.

### `ridge_fit` alone

Z = [[1, 1], [2, 2.2], [−1, −0.8], [−2, −2.4]] (columns already centered), y = [1.5, 1.9, −0.1, −1.3], n = 4.
Intercept 0.5 in every case.

| λ | b₁ | b₂ |
|---|---|---|
| 0 | 0.1714285714 | 0.5714285714 |
| 0.25 | 0.3344155844 | 0.3928571429 |
| 2.5 | 0.2478072884 | 0.2767140210 |

### `weekly_signal` alone

Daily UTC index 2024-01-01 (Monday) … 36 days; Sundays at positions 6, 13, 20, 27, 34.
pred = [NaN, NaN, NaN, 5, 5, 5, **NaN**, 5, 5, 5, 5, 5, 5, **0.2**, 5, 5, 5, 5, 5, 5, **0.0**, 5, 5, 5, 5, 5, 5, **NaN**,
5, 5, 5, 5, 5, 5, **0.3**, 5] (non-Sunday values must be ignored).
Expected: positions 0–12 NaN; 13–19 → 1; 20–33 → 0 (20: tie 0.0 is flat; 27: NaN Sunday keeps 0); 34–35 → 1.

### Full fixture (features, label, `make_ridge_rule`, `make_benchmark_rule`)

40 daily UTC bars from 2024-01-01. Windows ma = 3, sd = 2, dd = 3, hi = 2; h = 3. Training bars = `bars.iloc[:30]`;
the rule is applied to all 40 bars.

```
close = [100.0, 103.72, 106.94, 112.26, 110.4, 110.27, 109.0, 106.88, 104.33, 101.86, 102.95, 98.99, 99.23, 100.73,
         103.35, 106.76, 110.53, 117.15, 117.15, 119.14, 119.91, 119.44, 117.88, 115.58, 116.01, 110.65, 108.98,
         108.35, 108.97, 110.82, 113.71, 120.28, 121.05, 124.54, 127.27, 128.92, 129.33, 128.51, 129.69, 124.26]
open  = [100.0] + close[:-1]
high  = [101.0, 104.72, 107.94, 113.26, 113.26, 111.4, 111.27, 110.0, 107.88, 105.33, 103.95, 103.95, 100.23, 101.73,
         104.35, 107.76, 111.53, 118.15, 118.15, 120.14, 120.91, 120.91, 120.44, 118.88, 117.01, 117.01, 111.65,
         109.98, 109.97, 111.82, 114.71, 121.28, 122.05, 125.54, 128.27, 129.92, 130.33, 130.33, 130.69, 130.69]
low   = [99.0, 99.0, 102.72, 105.94, 109.4, 109.27, 108.0, 105.88, 103.33, 100.86, 100.86, 97.99, 97.99, 98.23, 99.73,
         102.35, 105.76, 109.53, 116.15, 116.15, 118.14, 118.44, 116.88, 114.58, 114.58, 109.65, 107.98, 107.35,
         107.35, 107.97, 109.82, 112.71, 119.28, 120.05, 123.54, 126.27, 127.92, 127.51, 127.51, 123.26]
```

Features (x1 `dist_ma200`, x2 `sigma30`, x3 `drawdown200`, x4 `dist_high20`):

| row | x1 | x2 | x3 | x4 |
|---|---|---|---|---|
| 0 | NaN | NaN | NaN | NaN |
| 1 | NaN | NaN | NaN | −0.0095492743 |
| 2 | 0.0327045645 | 0.0042085623 | 0.0 | −0.0092644062 |
| 3 | 0.0429208473 | 0.0127114544 | 0.0 | −0.0088292425 |
| 17 | 0.0508611410 | 0.0165919317 | 0.0 | −0.0084638172 |
| 18 | 0.0191978656 | 0.0411311199 | 0.0 | −0.0084638172 |
| 29 | 0.0131651125 | 0.0078692227 | 0.0 | −0.0089429440 |

(Rows 17–18 have equal closes: x3 = 0 at an exact tie with the running maximum.)

Label (h = 3) on all 40 bars: y[0:6] = [0.1156474235, 0.0624151732, 0.0306639743, −0.0294697273, −0.0324034241,
−0.0553729513]; y[35] = 0.0059549304; y[36:40] = NaN.

Training (on `bars.iloc[:30]`): rows 2…25 (24 rows). Standardizer: mean = [0.0039297857, 0.0146057008,
−0.0154413084, −0.0242106242], std (ddof 1) = [0.0227309357, 0.0134057830, 0.0170764028, 0.0170020197].
Intercept (every model) = −0.0012329979.

| model | slopes | prediction at Sundays 6 / 13 / 20 / 27 / 34 |
|---|---|---|
| ridge λ 0.1 | [0.0287707591, 0.0052015630, 0.0023905917, −0.0076211516] | −0.0200790417 / 0.0010110878 / −0.0014602285 / −0.0189514187 / 0.0151604447 |
| ridge λ 10 | [0.0021306988, 0.0003150715, 0.0013841703, 0.0012754719] | −0.0021070858 / 0.0016108190 / 0.0016046068 / −0.0034599333 / 0.0029004026 |
| B1 (x1) | [0.0266080076] | −0.0153134670 / 0.0068534280 / 0.0057674142 / −0.0162902596 / 0.0222647353 |
| B2 (x2) | [0.0028570434] | −0.0027776283 / −0.0024497172 / −0.0027782120 / −0.0029276874 / −0.0033301487 |
| B3 (x3) | [0.0188818902] | 0.0018189815 / 0.0158409194 / 0.0158409194 / −0.0071430744 / 0.0158409194 |
| B4 (x4) | [0.0177407437] | 0.0015495039 / 0.0137725133 / 0.0153995923 / −0.0068113045 / 0.0158947708 |
| B5 (equal) | [0.0311963686] (on s); ρ = [0.4593126542, 0.0493188438, 0.3259428986, 0.3062442038] | −0.0070927940 / 0.0114648071 / 0.0109650551 / −0.0151660074 / 0.0145116203 |

Signals on the 40 bars (positions 0–5 NaN in every model; then by Sunday blocks 6–12 / 13–19 / 20–26 / 27–33 / 34–39):

| model | 6–12 | 13–19 | 20–26 | 27–33 | 34–39 |
|---|---|---|---|---|---|
| ridge λ 0.1 | 0 | 1 | 0 | 0 | 1 |
| ridge λ 10 | 0 | 1 | 1 | 0 | 1 |
| B1 | 0 | 1 | 1 | 0 | 1 |
| B2 | 0 | 0 | 0 | 0 | 0 |
| B3 | 1 | 1 | 1 | 0 | 1 |
| B4 | 1 | 1 | 1 | 0 | 1 |
| B5 | 0 | 1 | 1 | 0 | 1 |

(Ridge λ 0.1 and λ 10 differ at Sunday 20: the shrinkage changes the sign of the forecast.)
