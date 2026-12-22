# Phase 7 M3 decisions: the range on BTC (H1, card 38)

> **Written** 2026-12-22, **before** any level, zone, signal, count or return of H1 is computed on market data.
> **What it is.** The "M3 decisions file" of plan TC14: it closes the two points the sealed list leaves open and rewrites
> the Phase 6 run rules for one card.
> **Governed by,** highest first: `docs/evaluation-protocol.md` v1.3; `experiments/phase-7-plan.md` v1.2 with
> `experiments/phase-7-amendment-1.md`; `experiments/phase-7-sealed-list.md` v1.2. If this file differs from any of them,
> they win and the work stops until the owner decides.
> **Adoption.** On 2026-12-22 the owner delegated the choice ("lo dejo a tu consideración", then "dale") after reading the
> two rules, the single search and the warning of RB9 in plain words.
> **Changes nothing sealed:** no level, zone, exit, variant, window, gate, threshold, cost or counter rule.

## 1. The rule

S, R, z = (close − S) / (R − S), the zones and the exits are those of the sealed list. L = `n_bars`.

| # | Topic | Fixed | Why (no data) |
|---|---|---|---|
| RB1 | Variants | L = **90** and **180** bars, in this order (amendment 1). One answer to RB2–RB5 for both | Sealed |
| RB2 | Recognizing a range: **the support was tested** | Among the L bars before the decision bar, some bar i has z(low_i) ≤ 0.20 and a **later** bar j has z(close_j) ≥ 0.50. z uses the S and R of the decision bar | A level is a support only if the price has already come back from it. In a steady fall the price does not return to the middle of its recent range |
| RB3 | Buying again after a break: **leave and come back** | Any close < S, long or flat, starts a waiting. It ends at a bar with z(close) > 0.20. No entry while waiting | After a break, the new low becomes S on the next bar, so the price is again "near the support" at once. Without this rule the strategy could sell and buy again one bar later during a whole fall |
| RB4 | Scope | RB2 and RB3 only limit entries. A position is closed only by the sealed exits | The exits are sealed |
| RB5 | Edges | Comparisons use z in float64, no tolerance. If R > S, z < 0 is the same as close < S. If R = S, z is undefined: no entry, the waiting does not end; close < S still exits and waits. Start: flat, not waiting, at bar index L; NaN before. Levels count existing bars; missing bars are not filled | Closes every case before the count |

New number: **0.50** (the middle). 0.20 and 0.80 are sealed. Code: `src/h1_range.h1_signal`.

## 2. Synthetic counts made before fixing RB2 and RB3 (0 trials, protocol 5.1)

- **Only round trips, time in the market and accepted moments were computed. No return, balance or Sharpe.** Reason: TC7
  forbids a redesign after the count, so a rule that cannot reach 30 round trips had to be seen before the seal.
- **Market:** random walk on 4h bars, 16 steps per bar, Student t (5 degrees of freedom) bar scale, annual volatility 61 %,
  2,160 days, 300 markets, seed 7; twice: log drift 0 and the drift of buy and hold (Sharpe 1.007). Both figures come
  from plan section 4. Also 100 markets with log drift −1.5 per year ("fall") and 25 with a log price pulled to a fixed
  level (half-life 15 bars, standard deviation 6 %; "invented range"); these last parameters are ASSUMED.
- **Looked at: 14 entry filters and the rule without filters.** Medians below: the two drifts, in that order.

| Entry filter | Round trips L = 90 | Round trips L = 180 | Time in the market |
|---|---|---|---|
| None | 351 / 303 | 238 / 191 | 42–49 % |
| First idea: 2 touches of each level, counted from zero after a break | 28 / 28 | 16 / 16 | 3 % |
| RB2 alone | 159 / 146 | 103 / 92 | 19–22 % |
| RB3 alone | 150 / 138 | 85 / 75 | 24–28 % |
| **RB2 and RB3 (chosen)** | **103 / 98** (5th percentile 90 / 84) | **58 / 53** (48 / 44) | **14–16 %** |

- The other ten were variants of the same two ideas (one touch of each level, touches separated by the opposite zone,
  waiting until the middle, a support held for L/2 or L/4 bars, halves of the window at a similar level, two touches of
  the support, and combinations).
- **Does it tell a range from a fall?** Share of the moments near the support that the chosen filter accepts: 53 % and 68 %
  (L = 90 and 180) in the invented range; 17 % and 14 % in the invented fall.
- The first idea was dropped because it would fail N5, not because of any result. These counts do not predict BTC: real
  volatility comes in clusters. They are not evidence of an edge.

## 3. Grading

| # | Topic | Fixed |
|---|---|---|
| RB6 | Two variants, one grade | One expanding walk-forward search over the two variants (`report.build_search_report`), as card 33: in each fold the higher in-sample net Sharpe trades; one stitched account; one verdict and one label. The variant to freeze, if the label allows it (protocol section 10, rule 8), is the one chosen in the **last fold** |
| RB7 | N | `N_AFTER` = `N_FINAL` = **67** (65 + 2). If the card does not run, it adds 0 |
| RB8 | "Mixed" | Against buy and hold (TC9) |
| RB9 | What the card must say before the run | (a) **"nothing" says little** (amendment 1). (b) With about 15 % of the time in the market, avoiding "mixed" against buy and hold needs a Sharpe of about **1.9** (DERIVED: constant volatility 61 %, buy and hold Sharpe 1.007; about 2.3 at 10 %, 1.56 at 25 %). The power of 37.5 % was measured at 50 % of the time in the market. So "indications" is unlikely even with an edge. The rule is not loosened for this reason |

## 4. Seal and preflight

| # | Topic | Fixed |
|---|---|---|
| RB10 | The seal | The Status line of card 38 is exactly `- **Status:** sealed YYYY-MM-DD (seal K)`, K = 1 first. The seal commit is the first commit of the history of HEAD whose card has that line with that K. Later commits never move it. Sealed files: `src/`, `tests/`, `requirements.txt`, the preflight notebook, the governing documents of section 0 of the card, and sections 0–5 of the card |
| RB11 | Preflight | `notebooks/38_range_preflight.ipynb`, committed without outputs at the seal, run **once**. Before opening the data file it checks the sealed files and the sha256. It uses positions only, computes everything, and only then prints: days, active bars, round trips, position changes, annual cost, gates. An undefined position inside the window stops it before any count |
| RB12 | Gates | TC7: (a) file; (b) ≥ 730 days and ≥ 30 round trips; (c) round trips / (days / 365) × 0.40 % ≤ 25 %; per variant. **One variant that fails (b) or (c) → the card is not run**, 0 trials, "not evaluable", no redesign and no 1h version. The route names of `phase6_preflight.card_route` ("M4", "A2") mean nothing here; only `run_status` is used |
| RB13 | If the preflight stops | No count shown and no sealed file touched → fix, log in section 8, run again, +0. No count shown and a sealed file must change → stop, the owner decides; new seal K + 1. A count was shown and the output is complete → it is the result. A count was shown and an error that could change it is found → stop, the owner decides; both counts are reported and the second is "not blind" |

After the preflight only these lines of sections 0–5 are filled, each logged in section 8: Status and Related notebook(s),
the count table, run status, stamps and commits.

## 5. Run (only if both variants pass)

| # | Topic | Fixed | From |
|---|---|---|---|
| RB14 | What runs | One notebook, `notebooks/38_range_4h.ipynb`, committed without outputs before the run; the code block of section 5c of the card, unchanged; seeds 38, 138, 238, 338, 438; 1,000 repetitions | T1, W4 |
| RB15 | Checks before any data file is opened | HEAD = the pre-run commit (code pin); sealed files equal to the seal; sha256 of the 1h and 1d files; started by the launcher. After loading: development window, `assert_no_holdout`. A failed check stops the notebook | T10, W2, W16 |
| RB16 | When the 2 trials count | From the stamp written just before the first call to `report.build_search_report` on real data, in `C:\Users\Ivan Alejandro\Downloads\fase7-M3-inicio-calculo-38.txt` (one line per attempt, appended). Whatever happens later, they count once | T4, W5 |
| RB17 | Interruption or error | Interruption: same commit, same seeds, +0. Notebook or launcher error: fix only the error, new commit, +0, logged. A fix that touches `src/`, `tests/` or the rule: stop, the owner decides. Numbers already seen must come out equal; if not, stop. At most **3** attempts. A finished card is never run again | T6, T7, T13, T14 |
| RB18 | Results that cannot be labelled | A `ValueError` that `src/` raises because a number computed from the market data is undefined, or because no variant is eligible in a fold → "not evaluable — label undefined" or "not evaluable — no eligible variant"; everything computed is shown; the trials count. The messages accepted are listed in the notebook before the pre-run commit. Any other exception is a code error (RB17). If N5 fails, "inconclusive (N5)" comes first | W10–W18, AM17 |
| RB19 | Display | Every computation first; computing cells print only stamps and stage names. Nothing is cut; warnings as a count and one example per kind | T5, T16 |
| RB20 | Launch | The owner launches it from PowerShell, plugged in, lid open. New `scripts/run_phase7_m3.py`: one card, expected HEAD, attempt number, keeps Windows awake, own log `fase7-M3-bitacora-corrida-38.txt` in Downloads, never reads a result, makes no commit. Its tests live outside the repo, because `tests/` is sealed | T9, W6, W16 |
| RB21 | Rehearsal | Before the seal for the preflight notebook and before the pre-run commit for the run notebook and launcher: in a temporary clone outside the repo, on synthetic data. Only finished / failed and times are reported | T8, W7 |
| RB22 | Reviewers | R3: this file, the card, the signal, its tests and the preflight notebook, before the seal. R4: the run notebook and the launcher, before the pre-run commit | Plan section 7 |
| RB23 | After the run | Outputs saved without interpretation in the run commit; then sections 6–9 of the card and the counter row (+2 → BTC ≥ 67). The label is the one `phase_label` gives | W9 |

**No outcome authorizes real money.**
