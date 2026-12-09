# Independent review: notebook 21 · Costs and evaluability

## Scope

- **Branch:** `feat/21-costs-and-evaluability`. **Commit:** `3c57f84`. **Diff vs `origin/main`:** two files, `notebooks/21_costs_and_evaluability.ipynb` (+291) and `experiments/costs-and-evaluability.md` (+97). No changes to `src/` or `tests/`.
- **Read:** `CLAUDE.md`; `docs/evaluation-protocol.md` §1.1, 2.2, 2.3, 4.1, 4.3.b, 5.2, 5.3; `src/costs.py`, `src/metrics.py` (`_sharpe_se_from_moments`, `psr`, `expected_max_sharpe`, `deflated_sharpe`), `src/validation.py`; the experiment logs 15, 17, 18, 19 and `data-availability-audit.md`.
- **What I ran:**
  - `scripts/run_notebook.py notebooks/21_costs_and_evaluability.ipynb` on a clean kernel. It finished with no errors in about 33 s, with Monte Carlo 1 taking 29.7 s. I compared every saved output with the rerun. They are identical, except for the run timestamp in the generated `.md` and the "33 s" timing line.
  - I then restored both files with `git checkout --`. `git status` is clean.
  - `pytest -q`: **471 passed**.
- **Independent checks (scratch only):**
  - I computed the exact E[max of N standard normals] by numerical integration, to test `expected_max_sharpe` without Monte Carlo noise.
  - I recomputed the section 5b perp rows starting from the funding / candle start date instead of the mark-kline start date.

## Findings

### 1. "What this changes for the catalog" cites the experiment file for numbers that are not in it (medium)
- **Evidence:** In cell 30, the header says "from `experiments/costs-and-evaluability.md`". Its bullets 3–4 then give ≈ 1.44 (walk-forward Sharpe needed at N = 18), ≈ 0.83 / 1.76 and ≈ 0.68 / 1.44 (perp). All of these come from the section 5b table (cell 16), which cell 27 does not write to the file. The file holds only tables 1–4. Table 5 and the Monte Carlo summaries are also missing from it.
- **Why it matters:** The file is meant to be the source for the catalog's "evaluable" column. The single most useful number for that column, "Sharpe needed to pass DSR ≥ 0.95", is only in the notebook.
- **Fix:** Add the 5b table, with its labels, to the `sections` list in cell 27. Optionally add a one-line Monte Carlo summary (formula bias; 50% / 80% detection) labelled *simulated*.

### 2. Key takeaway 5 overstates how precisely the formula's bias is known, and mixes the two V columns (medium)
- **Evidence (cell 21, cell 28):**
  - **Mixed columns.** The range "1.1–2.5% high" is the "relative difference (V sim.)" column. The example in the same sentence ("formula 0.6435 vs simulated 0.6308") uses the V-theory column, where the gap is +2.0%. With V theory the six gaps run from +0.8% to +3.1%.
  - **Gaps vs Monte Carlo noise.** Measured against the shown MC SE, the formula − simulated gaps are 1.1 SE (N = 5 normal), 3.1 SE (N = 18 normal), 2.2 SE (N = 50 normal), 2.4 / 3.4 / 1.7 SE (Student-t). Several are not distinguishable from 0 one by one. The "1.1–2.5%" range is therefore mostly Monte Carlo noise, not a measured property.
  - **The noise-free answer.** I integrated E[max of N standard normals] numerically at T = 3,030. The formula is **+2.55% (N = 5), +1.86% (N = 18), +1.21% (N = 50)** above the exact value, in line with the docstring. For example, exact 0.6318 vs formula 0.6435 at N = 18. The direction of the conclusion ("slightly conservative, about 1–3% high") holds; the stated precision does not.
- **Fix:** Pick one V column in the takeaway. Say that individual gaps are within about 1–3 Monte Carlo SE, and that all six have the same sign. Optionally add the exact-integration line as the reference: it is deterministic and costs microseconds.

### 3. Perp start date: the choice of the mark-kline date is not documented as a method decision (minor)
- **Evidence (cell 3 `PERP_START`, cells 15–16):**
  - The notebook uses 2019-12-23 (BTCUSDT mark klines, notebook 20).
  - Notebook 20 also lists perp candles from 2019-09-08 and funding from 2019-09-10 (`data-availability-audit.md` line 86).
  - Protocol 2.2.d says execution uses the **last** price (candles), and allows a fallback to the last price where the mark price is missing. So the protocol does not force the mark-kline date as the start.
- **Effect (my recomputation from 2019-09-10):** "after 2 y training" goes from 0.829 / 1.763 to 0.800 / 1.702. "All history" goes from 0.675 / 1.435 to 0.659 / 1.402.
- **Fix:** Add a post-inspection decision P10: "mark-kline start chosen (conservative); with the funding start the bars are about 0.02–0.06 lower". Or switch to 2019-09-10. Either way the catalog conclusion does not change.

### 4. The sentence about V (b) reads the wrong way round (minor)
- **Evidence:** Cell 19 says: "computed with **V (b) = SE²**, which is the smaller of the protocol's two DSRs".
- **What the logs show:** The facts in the notebook are right. V (b) is the **larger** variance (SE 0.35 vs sd 0.196; notebook 18 log, line 158). It gives the **smaller** DSR (notebook 18 (c): 0.9914 main vs 0.9377 V (b) at N = 20). Protocol 5.3.g uses the minimum DSR, and the protocol's "Why" quotes 0.943 with V (b). The grammar, though, makes V (b) "the smaller".
- **Fix:** "...computed with V (b) = SE² (the larger variance), which gives the smaller of the protocol's two DSRs...".

### 5. The "measured" label disagrees with how earlier logs label the same numbers (minor)
- **Evidence:**
  - Cell 10, cell 11 print and the Table 3 note in the file call notebook 17's SE 0.35 "measured". Notebook 17's log (line 129) labels it "measured; **SE DERIVED**".
  - Notebook 19 labels the 0.943 DSR "DERIVED (data, not a verdict)" (line 179). Notebook 21 calls it "measured".
- **Why:** Notebook 21 redefines "measured" as "already published in the repo" (cell 2), which is what the brief asked for. But the same number now carries two different labels in two logs.
- **Fix:** Keep the brief's taxonomy, but write "published (nb 17, DERIVED there)". Or add one sentence to the label legend saying that "measured" here means "published by an earlier notebook, whatever label it carried there".

### 6. Some labels name only how a row was computed, not its assumed or measured inputs (minor)
- **Evidence and fixes:**
  - Table 5, steps 1–2 (cell 18): labelled only "derived", although they use SR 1.2147 (published). Use "derived · SR measured (nb 18/19)".
  - Table 3, version (a) rows: labelled "derived". Normality is an assumption, just as the kurtosis is in (b). Use "derived · normal assumed".
  - Table 1: labelled "derived". The fees are assumed (VIP 0), which the notebook says in the cost cell and the file header but not on the rows. Use "derived · fees assumed".
- Everything else is labelled correctly (see point 8 below).

### 7. Catalog policy is stated as a decision, not proposed to the owner (minor)
- **Evidence (cell 30):** "Holding periods of ≤ 3 days are **out** on costs"; "longer than about 2 months are **out** on evaluability"; "the evaluable band is roughly 1 week to 1–2 months".
- **Why:** These are conclusions that shape the catalog. Under the lab's working rules, conclusions and key assumptions go to the owner, not decided in passing.
- **Fix:** Phrase them as proposals, for example "Proposed for the owner: ...". Also note that at f = 0.5 the evaluability limit is 36 days (about 1.2 months), so "about 2 months" holds only at f = 1.

### 8. The interpretation of f = 1.0 on spot is not stated (minor)
- **Evidence:** Cell 8 says f = 1.0 means "always in a position, flipping from one trade to the next".
- **Problem:** On spot long/flat, a rule that is always in a position makes no round trips at all (that is buy & hold). The f = 1 rows only make sense for long/short (perp) or for an exit followed by an immediate re-entry.
- **Fix:** Add one sentence saying so, and that f = 0.5 is the more natural case for a long/flat spot rule.

### 9. Code-quality nits (minor)
- Cell 3 imports `psr` and `sharpe` but never uses them.
- Cell 27: `t2_md = t2.copy()` is a needless copy.
- Cell 24: `sharpe_for_power` runs 100 fixed iterations with no convergence check. That is inconsistent with `min_detectable_daily`, which has one. It converges in practice.
- Cell 27 writes `run_utc` into the generated `.md`, so every rerun changes the tracked file even when no number changes. Consider dropping the time or keeping only the date.
- `docs/model-catalog.md` does not exist yet. Cells 0, 26 and 30 refer to it as if it did; add "(to be created)".

### 10. "Minimum detectable" names what is really the significance threshold (minor, wording)
- In statistics, "minimum detectable effect" usually means the effect detected with about 80% power. Here the term names the 50%-power threshold.
- Section 8 and its "In plain words" note explain this well. Since the catalog reads only the file, consider renaming the Table 3 column to "significance bar (1.96)", or adding "(detected only ~50% of the time; see nb 21 §8)" to the file's Table 3 note.

### 11. The "floors" limitation could cite its evidence (minor)
- Cell 29 says autocorrelation makes the true SE larger. Notebook 17 measured a bootstrap / analytic SE ratio of 1.14–1.22 for SMA(20) (log line 161), which supports this directly. Cite it.

## Points 1–9: what was checked and found correct

1. **D3 (no market data).**
   - The code has no download, file read, `ccxt`, `requests` or `data/` access.
   - The only market numbers are 15.5, 0.35, 0.41, 1.2147 / 0.3535 / 0.943, 2,827 days, sd 0.196 and 2019-12-23. Each is cited, and each matches its log: 15.5 (nb 15, line 117); 0.35 on 3,007 days (nb 17, lines 129 and 181); 0.41 (nb 19, line 168); 1.2147 / 0.3535 (nb 19, lines 33 and 162); 0.943 at N = 18 with V (b) (nb 19, line 179, and protocol 5.3.g); 2,827 days = 7.75 years (nb 18, line 146); sd 0.196 (nb 18, line 158); 2019-12-23 for mark klines (nb 20, line 50).
   - Spreads come in only through `src/costs.py` (notebook 07). The trials counter stays at ≥ 18, and table 5 is clearly not a new trial.
2. **Fees.**
   - The round-trip cost is `2 × per_side_cost(1000, venue, TAKER)` from `src/costs.py`, with no fee typed by hand: spot 20.0016 bps, perp 10.0162 bps. The assert checks 20.00 / 10.02.
   - The check "50 spot round trips = 10.00% (×2 = 20.00%)" is asserted and printed.
   - ×2 doubles fees and spread / impact, as protocol 2.3.a requires. Funding is correctly excluded and never doubled.
3. **Evaluability.**
   - `DEV_END` comes from `src/validation.py`. The two starts are hard-coded from protocol 1.1 (2017-08-17) and 4.1.b (2020-01-01).
   - **P6 is acceptable:** they are fixed protocol constants, documented as post-inspection, and adding constants to `src/` would be out of scope for this notebook. A later PR could add `DEV_START` / `WF_TEST_START` to `src/validation.py`.
   - Day counts are right: 2,161 walk-forward days and 3,028 development days, both ends included.
   - Round trips = 365·f/H × years. The 4.3.b rule (≥ 2 years and ≥ 30 round trips) is applied correctly.
   - The derived limits are correct: ≤ 72.0 / ≤ 36.0 days of holding, ≥ 5.07 round trips a year, 3 months → 23.7 → inconclusive. The development column is correctly called "reference only".
4. **Sharpe standard errors.**
   - The formula √((1 − skew·SR + (kurt − 1)/4·SR²)/(n − 1)) uses raw kurtosis 18.5, which is correct (protocol 5.3.c).
   - The private helper is the exact formula behind the public function. Cell 5 asserts that they agree to 1e-12 on a synthetic series, so if the private API changes, the notebook fails loudly. Documenting it under P1 is enough for now. Re-implementing the formula inline would duplicate code and be worse. A public wrapper could be added to `src/` later, with a test.
   - **The P2 fixed point is correct.** SR = z·SE(SR) is exactly PSR = Φ(z) in `_psr_from_moments`, which evaluates the SE at SR. It differs from the naive 1.96 × SE(0) by +0.03% to +2.39%.
   - The checks 0.347 ≈ 0.35 (8.3 years) and 0.412 ≈ 0.41 (5.9 years) pass. They are rough comparisons, because notebooks 17 and 19 used non-zero Sharpe ratios and the sample moments, but the orders of magnitude match. The reading note on why (a) ≈ (b) is correct.
5. **DSR bar.**
   - `expected_max_sharpe` gets a daily V, and the result is annualized by √365. Units are consistent, and the N = 18, 8.3-year check gives 0.644.
   - **P4 is correct and an improvement on the brief.** DSR ≥ 0.95 is one-sided, Φ(1.645) = 0.95. The brief's 1.96 is the two-sided 95% level, which equals PSR ≥ 0.975.
   - Section 5b: "needed = bar + 1.645·SE(0)" is a sound approximation. At SR ≈ 1.4 per year, evaluating the SE at SR changes it by about 0.1% (normal) and about 1.2% (kurtosis 18.5).
   - The perp rows and their assumptions are labelled; the start-date choice is covered by finding 3.
6. **Table 5.**
   - Step 3 (2,827 days, measured SE 0.3535 used both as the SE and in V) gives 0.9432 vs 0.943. Step 1 gives 0.9501.
   - Re-running step 2 through `deflated_sharpe` gives 0.9363 vs 0.9365, and the gap is explained.
   - Table 5 is not presented as a new trial.
   - The facts about V (b) are correct (larger V, minimum DSR, the protocol's choice); only the wording is off (finding 4).
7. **Monte Carlo.**
   - Seeds are fixed (21 and 22) and the rerun reproduces every number. The counts are 2,000 repetitions × N × 3,030 days, and 5,000 repetitions for power.
   - **Normalizing the Student-t variance is not needed.** The Sharpe ratio does not depend on scale, and the mean is zero.
   - ν = 4 + 6/15.5 gives a population excess kurtosis of 15.5. Its fourth moment is finite, so the SE formula applies, although the sample kurtosis would be very noisy.
   - **Conclusions:**
     - **~50% detection at the threshold:** supported (50.4% ± 0.7, 50.0% ± 0.7).
     - **~2.8 SE needed for 80%:** supported (1.154 / 0.412 = 2.80; 1.986 / 0.708 = 2.81; 79.8% and 79.6% ± 0.6).
     - **"Formula 1.1–2.5% high":** right in direction and size, but overstated in precision (finding 2).
8. **Labels.** Every table row in the notebook and in the file has a label, and the pre-specified / post-inspection decisions are listed (P1–P9). The exceptions are findings 5 and 6, plus the missing P10 from finding 3.
9. **Runs and prose.**
   - The notebook runs top to bottom on a clean kernel, the outputs reproduce, the files were restored, and the tree is clean. 471 tests pass.
   - Every prose number in Key takeaways, Limitations and "What this changes for the catalog" matches the saved outputs: 146.0 / 1,460 / 73.1, 20.9 / 10.4, 4.8 / 2.4, 72 / 36 days, 5.07, 23.7, 0.412 / 0.807 / 0.810, 50.0% / 1.154 / 79.6%, 0.644 / 0.762, 0.008–0.010, 0.147–0.174, 1.44, 0.9432 / 0.9501, 48.7 / 24.4, 0.83 / 1.76, 0.68 / 1.44, sd 0.196. The two exceptions are the V-column mix in takeaway 5 (finding 2) and the attribution to the file in cell 30 (finding 1).
   - Everything is in English, all timestamps are UTC, and no secrets or data files are committed.

## Verdict

**Approve with adjustments.** I found no look-ahead, leakage, cost or unit error, and the D3 boundary holds. Fix findings 1 and 2 (medium) before merging. Findings 3–11 are small text, label or code edits.
