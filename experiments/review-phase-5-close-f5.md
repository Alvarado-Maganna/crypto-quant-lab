## R8: independent review of the Phase 5 close (read-only)

**HEAD:** 4b40674054325d0285d4f8e479077ef002c38bc5 (main, clean)
**pytest:** `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` gives **819 passed** in 110 s. The system Python has no pytest, so I used `.venv`. Per-file counts from `--collect-only` include `test_f81_ridge.py` 51, `test_phase5_signals.py` 50 and `test_verdict.py` 83.
**sha256 (git show HEAD:… | sha256sum):**
- `experiments/f81-run-decisions-f5.md` = 14d06565…931b6d. It matches the expected value.
- `experiments/phase-5-plan.md` = 19983087…2fb8084. It matches the value cards 25–30 cite.

**Files read:**
- Protocol and plan: `docs/evaluation-protocol.md` (4.3.b, 5.2.e, 5.3.g, 8.1.c, 8.2), `experiments/phase-5-plan.md`
- Code: `src/verdict.py` (all), `src/f81_ridge.py` (features, label, fit, rule), `src/validation.py` (guards)
- Cards and logs: `experiments/26_f81_regression.md` (all), `experiments/25_*`, `27_*`, `28_*` (§5, §8, §9, Status), `experiments/29_*` and `30_*` (diffs, §9), `experiments/22–24` Status, `experiments/trial-counter.md`, `experiments/review-f81-run-f5.md` (grep), `experiments/cards-decisions-f5.md` (grep)
- Notebooks: committed outputs of `notebooks/26_f81_regression.ipynb` and the code cells of `notebooks/25_30_phase5_preflight.ipynb`, both read via `git show`
- Docs and config: `docs/backtester.md`, `README.md`, `requirements.txt`, the local kernelspec `cql-venv`

No data was read. I only confirmed that cache files exist.

Notebook cell numbers below are 0-based code-cell indices in the notebook JSON.

### Findings

| ID | Sev | File:line / cell | What is wrong | Evidence | Proposed fix | Changes a label? |
|---|---|---|---|---|---|---|
| F1 | medium | Draft "What was learned", item 1 | "No short-list model reaches 30 round trips (estimates 13, 16, 18)" is wrong. F4.3 V1 reached exactly 30, and F6.2 V1 had 28. Plan D5 is applied **per card**: a card stops if any variant is below 30. The draft quotes only the minimum per card. It also labels as MEASURED counts that the cards call "estimated". | `27_f43_breakouts.md:103` (V1 30, D5 met: yes), `:106`, `:137`; `25_*.md:124-125` (28 / 13); `28_*.md:104-105` (20 / 18); plan:29 | Reword: "every short-list card had at least one variant below 30 estimated round trips (preflight counts from the signal only: F6.2 28/13, F4.3 30/16, F6.1 20/18; D5 applied per card, P7); F8.1 measured 22 in its run". | no |
| F2 | medium | Draft "Phase answer" and item 1 | "Not evaluable with BTC spot daily data" misstates what data the models used. F6.2 reads the Binance USDⓈ-M funding rate. F6.1 is spot + perpetual with funding. Both have OOS windows 2021-01-01 → 2025-11-30, not 2020 → 2025. | `trial-counter.md:16,19`; `25_*.md:160`; `28_*.md:140` | Say "Binance BTC daily data, development window (spot; USDⓈ-M funding/perpetual for F6.2/F6.1)". | no |
| F3 | medium | Draft item "ASSUMPTION: F8.1 ≈ B&H with noise (cannot be distinguished with 22 round trips)" | This is a claim about F8.1's performance (no edge) that the phase cannot make under N5, and no committed file states it. It also confuses two mechanisms. Round trips decide N5. Telling F8.1 apart from B&H is a Sharpe-uncertainty question. | Card 26:272 "Mixed: no (Sharpe difference +0.162357)"; nb26 cell 6 (Sharpe 1.169 ± 0.408 vs 1.007 ± 0.420) | Drop it, or relabel as "untested hypothesis, not graded (N5)". Keep "N5 not met (22 < 30)" as a separate fact. | no |
| F4 | medium | `notebooks/26_f81_regression.ipynb` metadata and cell 2; phase-close reproducibility | Notebook 26 cannot be re-run as-is at HEAD. (1) Its pin assertion `git diff ed45919 HEAD -- src/ tests/` is no longer empty: `tests/test_f81_ridge.py` +89 lines, `ee72e16`. (2) The saved kernelspec name is `python3`, which can pick the system Python (numpy 2.3.3), and the numpy assertion then aborts. (3) Kernelspec `cql-venv` exists only in `%APPDATA%\jupyter\kernels`; nothing in the repo says how to create it. | `git diff --stat ed45919 HEAD -- src/ tests/ requirements.txt` gives 1 file, 89 insertions; card 26:394 (deviation c), :242; R5:129-132; grep `cql-venv` finds only card 26:392 and R5:130 | In the close, state that the run reproduces from `2663f2b` with kernel `cql-venv`. Document how to create the kernel, the smoke test, and `nbconvert --ExecutePreprocessor.kernel_name=cql-venv`. Do not edit the notebook. | no |
| F5 | low | Draft item "proxy overestimated (38 vs 22; rate ≈ 0.14 vs 0.25)", labelled MEASURED | Only the 22 is MEASURED. The 38 is an ASSUMED-rate proxy (308 × 0.25 / 2). The 0.14 is DERIVED and approximate (R5: "about 44 position changes"). | Card 26:151-153, :251-253 | Split the labels: MEASURED 22; ASSUMED proxy 38 (rate 0.25); DERIVED realised rate ≈ 0.14. | no |
| F6 | low | Draft item "MEASURED, informative only: … effective N 1.37" | Effective N is DERIVED in the card and the notebook, not MEASURED. The item lines up final balances against B&H with no SE context and without "not evidence of edge". | nb26 cell 9 ("effective N … DERIVED"); card 26:229-231, :304 | Move effective N to DERIVED. Add "informative under N5; not evidence of edge". | no |
| F7 | low | Draft phase question and label list ("hints") | The plan and the code call the label "indications", not "hints". | plan:10-11, :72; `src/verdict.py` `LABELS` | Use "indications". | no |
| F8 | low | Draft table, N and Reason columns | F8.1's N is written "32" while the other rows use "≥ 32". The counter is a floor (5.3.g; plan:80 asks for "the N used"). F6.2's reason "28 in card / 13" is unclear. | `trial-counter.md:17,31`; card 26:127 | Write "32 (counter ≥ 32, floor)" and "28 / 13 (V1 / V2)". | no |
| F9 | low | `experiments/trial-counter.md:17,20,21,31` | The "Card commit" column is not used consistently. The F8.1 row cites `a54db95` (post-run), which conflicts with the column definition ("…before any run"). The F7.3 and F7.2 rows cite `748e45d`, but cards 29 and 30 were last changed in `a54db95`. Counter values are unaffected. | `git log` on cards 26, 29 and 30 | Clarify the column definition, or give both the seal commit and the last-change commit. | no |
| F10 | low | `29_f73_trend_layer.md` Status and :108; `30_f72_sigma_layer.md` Status and :104 | The Status lines say "F8.1 not 'pass'", but the condition is "a signal card is labelled pass" (cards 25, 26, 27). Section 9 still says "*Not run yet.*" Both fixes are in the parts that may change after sealing (8.1.c). | `git diff 748e45d HEAD` on cards 29 and 30 | Status and §9: "not run — condition not met (no signal card 'pass': 25, 27 not run — N5 by design; 26 not evaluable)". | no |
| F11 | low | `26_f81_regression.md:407` (Key takeaways) | "Ahead of buy & hold on this window" can read as a performance claim under N5. Section 9 may change. | Card 26:272 (Sharpe diff +0.162; SE 0.408) | Append "informative under N5; gap below 1 SE; not evidence of edge". | no |
| D1 | medium | `README.md:35` | The roadmap still says Phase 5 "not started". | — | Update status and date, with labels per model: 4/4 not evaluable, F8.1 not evaluable (DSR ≤ 0.779, N = 32). | no |
| D2 | medium | `README.md:97-102` | Stale lines: "several variants are not supported yet"; "Inconclusive: … never triggered on real data". Card 26 is inconclusive (N5) on real data. | Card 26:249-250 | Update. | no |
| D3 | medium | `docs/backtester.md:506-512` | Stale lines: "573 passed" (now 819); "Inconclusive … never triggered on real data"; "Judgement: ready only for single-fixed-variant… no Phase 5 shortlist experiment can run". | pytest output; card 26 §7b | Add a Phase 5 verification row and judgement. | no |
| D4 | medium | `docs/backtester.md:278` | The leak test is described only as prices × 10 from a₃, a change of scale. R5 finding 3 says leak tests must change the **shape** of the inputs, not only their scale. The post-run shape-change test (`ee72e16`) is not documented. | R5:92; card 26:379-381, :394 | Document the rule and the test. | no |
| D5 | medium | `README.md` setup section; `docs/backtester.md` | The kernelspec `cql-venv` and the smoke test before any `nbconvert --ExecutePreprocessor.kernel_name=cql-venv` run are not documented anywhere outside card 26 §8. | grep | Add setup steps. | no |
| D6 | low | `docs/backtester.md:483-494` | The tests table lacks `tests/test_f81_ridge.py` (51) and `tests/test_phase5_signals.py` (50). It has no total (819). | `--collect-only` | Add rows and a total. | no |
| D7 | low | `docs/backtester.md:3-6`, module table ~:255 | `src/f81_ridge.py` (F8.1 features, label, ridge, weekly signal, benchmarks B1–B5, criterion (iv)) and `src/phase5_signals.py` are not listed. | — | Add them. | no |
| D8 | low | `docs/backtester.md:536-539` (§9) | Not updated for the close. Two legs + funding (code C) are now postponed to Phase 6 or the pivot. The Phase 5 results are absent. | `28_*.md:109` | Update. | no |
| D9 | low | `README.md` notebooks list | Notebooks `25_30_phase5_preflight` and `26_f81_regression` are not listed. | — | Add them. | no |

### Checked and OK

- **A. Table vs sources.** Every label re-derives mechanically:
  - F6.2, F4.3 and F6.1 hit `run_status = "not run — N5 by design"`, which is plan D10 rule 1 and `phase_label` returns "not evaluable" first (`src/verdict.py`).
  - F8.1: 22 round trips < 30, so the verdict is "inconclusive (N5)" and the label is "not evaluable (DSR ≤ 0.779, N = 32)" (card 26:249-250, 267, 276; nb26 cells 7-8).
  - Trials 11, DSR ≤ 0.779, and (iv) 1.169 vs 1.127 at 0.103 SE match card 26:262 and nb26 cell 7. Mixed: no (card 26:272).
  - Preflight counts 28/13, 30/16 and 20/18 match the cards.
  - Every DSR is written "DSR ≤ x". The draft never says "(iv) passes".
  - The notebook's own output line "criterion (iv): passes" (cell 8) is covered by the disclaimer at card 26:264. It is not repeated in the draft.
- **B. Counter.** The directional counter sums correctly: 18 (inherited: 1 + 1 + 12 + 4), then +0 (F4.1), +1 (F4.2) = 19, +1 (F4.4) = 20, +1 (protocol v1.1) = 21, +0 (F6.2), +11 (F8.1 = 5 variants + 5 benchmarks + 1 change of section 4) = **32**. Further checks:
  - Carry is ≥ 1 with F6.1 adding +0.
  - F6.2, F4.3 and F6.1 have 0 trials each. F7.3 and F7.2 add +0.
  - Statuses match the cards (counter lines 11-21; card 26:181-186).
- **C. Cards.**
  - Cards 25, 27 and 28 are unchanged since the seal `748e45d`.
  - Card 26 changed after the seal only in the header Status / Related notebooks and §6–9 (diff hunks at :14 and from :219, and §6 starts at :214).
  - Cards 29 and 30 changed only in their Status line.
  - Cards 22–24 are unchanged since `a59aa71` (Phase 4).
  - The plan and the protocol are unchanged since `c2110b0`.
  - No re-grading.
- **D. "What was learned".**
  - Numbers that check against sources: 17,467.70 / 12,594.54 on 1,000 USDT; max DD 69.67 %; exposure 87.0 % (nb26 cell 6); 2020 +531.8 %; Sharpe without the best year 0.657 (cell 9; card 26:351); effective N 1.37; SR₀ 0.863046 (cell 9); "+11 → ≥ 32"; 819 tests (measured here).
  - The ~2,950-day figure is DERIVED correctly from committed numbers: 30/22 × 2,160 = 2,945 days, about 8.1 years, under the stated constant-turnover assumption.
  - Label and claim problems are listed in F3, F5 and F6.
- **E. Docs.** Gaps are listed only, in D1–D9. Nothing was written.
- **F. Holdout.**
  - `assert_no_holdout(require_dev=True)` plus `max ≤ DEV_END` checks run on the candles in nb26 cell 3 and on the candles and funding in nb25 cell 4.
  - The caches used end on 2025-11-30, and neither notebook downloads anything (`no_download`).
  - `search.check_folds` raises if a fold passes `DEV_END`.
  - `src/f81_ridge.py` and `src/phase5_signals.py` hold no date ≥ 2025-12-01.
  - `f81_label` reads the future only inside `train_bars`. The purge of 31 days is ≥ the 31-day label horizon.
  - `holdout-log.md` has not been touched since 2026-12-06.
- **G. Other.** `requirements.txt` pins numpy 2.5.4, which matches the run. The only other issue is F4 (reproducibility at HEAD).

**Counts:** 0 high, 9 medium (F1–F4, D1–D5), 11 low (F5–F11, D6–D9).

Nothing requires a rerun, a re-grade or a +1 to the counter. Every finding is about wording, labels, docs or reproducibility notes. No sealed section, threshold, variant or result is affected, and every phase label stays "not evaluable" as derived.
