# Review R6: preparation of the card 35 run (before the run, no market data)

**Scope.** Branch `feat/phase-6-m6-run`, HEAD `966cf78d96c22e22eeb480ca24f1003f8d91d524` (commits 263f6b1, e652a46 and 966cf78 on top of main 0fab43a). I reviewed W1–W15, `notebooks/35_f81_regression_pooled.ipynb`, `scripts/run_phase6_m6.py` and the preparation report `C:\Users\Ivan Alejandro\Downloads\fase6-M6-reporte-3-preparar.md`. I read them against protocol v1.2, plan 1.4 (AM14–AM22), U19–U21, card 35 (§2b, §3–5c) and T1–T16, and against the code they use (`src/pooled.py`, `verdict.py`, `f81_ridge.py`, `seal_check.py`, `report.py`, `data/ohlcv.py`, `scripts/run_notebook.py`, `scripts/run_phase6_m4.py`).

**Constraints I kept.**
- I did not open any file in `data/` and did not compute its sha256.
- I did not run the real notebook or the real launcher.
- The real stamp and log do not exist (I checked at the start and at the end).
- The repo was not modified: `git status` is clean and HEAD is unchanged.
- All my tests ran in a private clone at `C:\Users\Ivan Alejandro\AppData\Local\Temp\claude\s\450432680446\scratchpad\r6\clone`, which has no `data/`, using synthetic coins or dummy bytes. No result numbers are reported below.

**Summary:** 0 high, 2 medium, 5 low.

---

## Findings

### 1. Medium. Runs outside the launcher, and a fresh `--log-path`, can get around T7, T13 and T14 once the log has an attempt

**What it is.** There are three gaps:
- The notebook accepts `PHASE6_M6_ATTEMPT` missing. W15 allows this explicitly: it writes `unknown`.
- The notebook checks the stamp only when `ATTEMPT == "1"`.
- The launcher's only stamp check is "stamp exists and the log has no attempt" (`scripts/run_phase6_m6.py`, `check_before`, around lines 120–122).

**Effects.**
- A "Run All" in Jupyter or VS Code after launcher attempt 1 is not detected at all. Such a run uses the real data, writes a stamp line `attempt unknown`, prints results, and the launcher then starts "attempt 2" anyway. So the 3-attempt limit (T7, T14) and the "never run again" rule (T13) are enforced only inside the launcher.
- The notebook itself does not pin its own cells or HEAD. W2 checks `src/`, `tests/`, `requirements.txt`, the documents and the card, but not the notebook. An edited notebook (for example a different `N_FINAL`) passes W2 outside the launcher.
- `--log-path` exists in the real launcher. A new, empty log restarts the attempt numbering. If no stamp exists (three attempts that all failed before the main computation), this allows a 4th attempt. If the stamp exists, the notebook's "attempt 1" check stops it before data is opened, so that case is safe.
- `--stamp-path` changes only the launcher's check, not the file the notebook writes.

**Evidence.** In the clone, with a fake runner calling `launch()`:
- Log = attempt 1 failed; stamp = lines `attempt 1` and `attempt unknown`. The launcher logged `start | attempt 2` and did not stop.
- A stamp line with `attempt 3` while the log has only attempt 1 was also accepted.
- A fresh log with no stamp started `attempt 1` again.
- Mutation: with `N_FINAL = 54` edited into the notebook on disk, W2 (a)–(d) still passed.

**How to reproduce.** Use the R6 launcher script described in "Tests I wrote" (L-1 to L-3) on the clone. For the notebook pin, edit any cell of the clone's notebook and run cells 2–4: W2 passes.

**Proposed fix.** This needs a new decision, W16 in `run-card-35-decisions-3-f6.md`, because W15 says "or `unknown` if the variable is missing". No current rule covers runs outside the launcher after attempt ≥ 1: W6 covers only "stamp and no attempt".
- (a) The notebook stops in block 1, before data, unless `PHASE6_M6_ATTEMPT` is a positive integer.
- (b) The launcher also exports the expected HEAD. The notebook asserts `HEAD == it` and that `git status --porcelain --untracked-files=no` shows at most this notebook.
- (c) The launcher parses the stamp. It stops if any line has an attempt that is not an integer, is not in the log, or appears twice.
- (d) `--log-path` and `--stamp-path` are refused unless the repo has no `data/` directory (rehearsal only), or are moved to a separate rehearsal entry point.

### 2. Medium. W12 treats every `ValueError` as a "data error", including internal-consistency errors raised by `src/`; this conflicts with T7

**What it is.** W12 has one exception, "came from a mistake in the notebook → T7". It does not cover a mistake in `src/`. Several `ValueError`s on the W11 path are really code-consistency checks, not data conditions:
- `report.check_same_dates` inside `f81_ridge.criterion_iv` (`src/f81_ridge.py`, lines 371–372). It fires when the benchmark dates do not match the strategy's.
- `verdict.phase_label`: "n5_met is True but the verdict is inconclusive by N5" (`src/verdict.py`, lines 385–388).
- `verdict._check_criteria`: a NaN margin (lines 153–160).

The notebook would turn any of these into the final outcome "not evaluable — label undefined", mark the card finished (T13) and count the trials. T7 says that a fix touching `src/` means "stop, the owner decides". AM17(c) then gives "not evaluable — technical" only if the owner declines the fix. If the owner would fix it, the card could get a real label (nothing / indications / pass). So W12 can change a label, although only through a `src/` bug.

The hierarchy clause in the W files ("T… win and the work stops") arguably already resolves this. But the notebook prints the label mechanically, with no hint that the owner should decide.

**Evidence.** Cell 9 catches every `ValueError` from the three calls. Cell 10 does the same for `phase_label_inputs` and `phase_label`. I forced a `ValueError` in `criterion_iv`, `verdict.verdict`, `phase_label_inputs` and `phase_label` on synthetic data. Each finished with "not evaluable — label undefined" and no error output, so it would log as "finished".

**Proposed fix.** In W16:
- A caught `ValueError` whose source is a consistency check of `src/` follows T7 (stop, the owner decides), not W11. Name those checks as a list: `check_same_dates`, the `n5_met` contradictions, `n_final` below the counter, threshold mismatch, "a pooled report needs…".
- Only these remain "data errors": the "annual SE must be > 0" `ValueError` and the `phase_label` "must be a number" `ValueError`.
- The notebook already prints the message of every caught error (W12), so the reader can tell which kind it was.

### 3. Low. When N5 fails and `criteria_from_report` (or `criterion_iv` / `verdict`) raises, the notebook prints two inconsistent statements

**What it is.** The decision table evaluates N5 first: the verdict should be "inconclusive (N5)", with the label "not evaluable (DSR ≤ x, N = 64)". With W11, the notebook prints both of these:
- in cell 12: "WARNING … The verdict is 'inconclusive (N5)' and the label 'not evaluable'";
- in cells 15–16: "verdict: not computed" and "phase label: not evaluable — label undefined".

The label class ("not evaluable") and the route (plan C) are the same, so no count or route changes. Only the text differs.

**Evidence.** In my scenario "criteria ValueError + N5 not met", the output had both lines.

**Proposed fix.** When `rep.n5["inconclusive_forced"]` is True and the criteria step fails, either print "verdict: inconclusive (N5) per the decision table (criteria not computable: …)", or reword the cell 12 warning to say "the minimum sample is not met". Rule that does not cover it: W11 does not say which of N5 or the caught error comes first.

### 4. Low. The stamp path can be moved by an environment variable, contrary to W15

**What it is.** The notebook (cell 3) and the launcher use `Path.home() / "Downloads" / …`. On Windows, `Path.home()` follows `USERPROFILE`. W15 says "no environment variable can move it", and W5 gives the literal path `C:\Users\Ivan Alejandro\Downloads\fase6-M6-inicio-calculo-35.txt`.

**Evidence.** `USERPROFILE='C:\Temp\elsewhere' python -c "from pathlib import Path; print(Path.home()/'Downloads'/'fase6-M6-inicio-calculo-35.txt')"` printed `C:\Temp\elsewhere\Downloads\fase6-M6-inicio-calculo-35.txt`.

**Proposed fix.** In block 1, assert `STAMP_PATH == Path(r"C:\Users\Ivan Alejandro\Downloads\fase6-M6-inicio-calculo-35.txt")`, or hard-code that path. Do the same in the launcher for `LOG_PATH` and `STAMP_PATH`.

### 5. Low. The out-of-sample window and day count of card §3b are declared but never checked

**What it is.** Cell 3 defines `START, END, N_DAYS = "2020-01-01", "2025-11-30", 2_160` and `N_REPS = 1_000`. None of them is used afterwards: the call passes `n_reps=1000` literally, and `rep.window` and `n5["n_test_days"]` are never compared with 2020-01-01 → 2025-11-30 and 2,160 days. If a warm-up moved the window start, only the printed N5 day count would show it. The test periods are passed explicitly, so this is unlikely.

**Proposed fix.** In block 4, print, without a stop, `rep.window` start and end and `n_test_days` next to the card's values with a yes/no for "equals card §3b". Alternatively, delete the dead constants.

### 6. Low. Card §5c says the code pin is "asserted in the run notebook", but the notebook only prints HEAD

**What it is.** The notebook asserts that `src/`, `tests/` and `requirements.txt` equal the seal (W2 b) and prints HEAD (W2 f). The only check that HEAD is the pre-run commit is the launcher's `--expected-head`. T10 asks only to print HEAD, so there is no conflict with T10. The gap is between the card's word "asserted" and W2/W3.

**Proposed fix.** Use fix 1(b): the launcher exports the expected HEAD and the notebook asserts it. Or state in W16 that the assertion of the pin is the launcher's.

### 7. Low. The rehearsal report does not say which branch the synthetic data took, so the main label branch was never exercised; it also lists six section-9 items, not four

**What it is.** In my run of the same synthetic generator (`scripts/time_pooled_report.py`, seed 20261216), the normal path ends with N5 not met, so the label is "not evaluable (DSR ≤ x, N = 64)". So the report's "normal" rehearsals exercised only the inconclusive-N5 display. These were never run in the rehearsal:
- the branch with `n5_met = True` (verdict confirmed or refuted, label with the `checks` loop of cell 16);
- `ValueError` in `criterion_iv`, `verdict`, `phase_label_inputs` and `phase_label`;
- "no eligible variant" in `benchmark_oos`;
- a non-"no eligible" `ValueError` re-raised;
- the W2 negative cases and the data-hash negative case.

I ran all of them (see Tests). All behaved as W2, W11–W13 and T7 say, so no fix to the code is needed. The prompt mentions four section-9 decisions; the report lists six (points 1–6).

**Proposed fix.** Add one line to the report saying which branch each rehearsal copy took, and attach these extra cases.

---

## Answers to the questions

1. **Does the notebook compute exactly §5 and §5c?** Yes. Every statement of the §5c block appears in cells 8–10, in order and with the same arguments:
   - seeds `[35, 135, 235, 335, 435]`, `n_reps=1000`;
   - `N_AFTER = N_FINAL = 64`, `counter_is_floor=True`;
   - purge 31, label horizon 31, rolling 2;
   - thresholds 0.676 / 0.95 / 95, `percentile_source="max of N, main"`;
   - test periods, `train_start` 2018-04-01, variants and benchmarks.

   I checked this with a whitespace-insensitive, in-order match. Data: the two §3 files, sha256 checked before opening, first and last bar 2017-08-17 / 2025-11-30, `assert_no_holdout`.

   Differences, all without numeric effect:
   - (a) the label expression is split into two lines (disclosed);
   - (b) `bars` keeps only open/high/low/close. No code on the run path reads `volume` (grep of `backtest`, `report`, `search`, `f81_ridge`, `pooled`, `costs`, `kill_switch`, `metrics`);
   - (c) the warnings capture and the `if OUTCOME is None` guards, required by T16 and W13 (W14 does not list them by name);
   - (d) `benchmark_oos` is skipped after a "no eligible variant" in `build_pooled_report`;
   - (e) dead constants (finding 5).

   Everything §5 lists is displayed: N5 with effective round trips, (i)–(iv) with (iv) at costs × 2 and with log returns, verdict and firmness, "mixed", gross / effective / ETH-count-0 round trips, union spells, each coin shuffled alone, per coin, SR₀ reference, effective N, rolling walk-forward, optimism, kill switch, ex-best-year, yearly returns, variant and benchmark tables, and the label next to (iv) with "not evidence of edge". The SR₀ reference formula of cell 18 reproduces the card's 0.974 for N 64; the derived constant is not a result.

2. **Can trials be counted when they should not be, or not counted when they should?** I found no path that changes the count beyond finding 1. The stamp is written immediately before `build_pooled_report`, and only after W2 and the data hashes pass (W5). A failure before the stamp adds 0 (T4, AM21). Any stamp means +10, once (W5, W9). `N_AFTER = N_FINAL = 64` is correct: cards 34 and 36 are "not run — N5 by design", and AM18.1 gives 54 + 10. Finding 1 is the only way an attempt can escape the T14 count.

3. **Can a result be seen before everything is computed, or can a label differ from the rules?** Blocks 1–3 print only checks, data descriptives, stage names and times. Warnings are counted silently and shown in block 4. Results appear only from cell 12 on (T5). The labels match the rules in every scenario I forced, except the text and code-error issues of findings 2 and 3.

4. **Can the run use code, documents or data other than the sealed ones?** W2 catches these, and I tested each:
   - (b) catches an edited `src` file, an untracked file in `src/` or `tests/`;
   - (c) catches an edited governing document;
   - (d) catches an edited card 35 §5c;
   - (e) stops before opening a data file with the wrong bytes (AssertionError; `raw` was never created).

   Not covered by W2:
   - the notebook itself and HEAD outside the launcher (finding 1);
   - `scripts/`, which are pinned only through HEAD;
   - cards 34 and 36 sections 0–5 on disk. I changed them in the clone and W2 still passed. This is harmless, because nothing in the run reads them.

5. **Cuts, errors, retries and a second run.** Inside the launcher, the behaviour matches T6, T7, T13, T14, W5, W6 and W15, which I tested:
   - after a hard cut (a start with no end, outputs on disk, the stamp present), it copies the notebook and starts attempt 2;
   - with no log but outputs on disk, it stops;
   - with 3 attempts, it stops;
   - when the card is finished, it runs nothing (the report's L1 case).

   Two runs on synthetic data gave identical results, so T6 ("the new numbers must be equal") can be met. Outside the launcher, and with `--log-path`, it does not match: finding 1.

6. **Does the rehearsal prove what the report says?** Yes, for the cases it lists. What is missing is listed in finding 7; I covered those cases and they pass.

7. **Section 9 decisions.** None conflicts with a rule:
   - 1, skipping `benchmark_oos`: fits AM17(a), "report cannot be completed", and W13;
   - 2, the label split: same calls, arguments and order (W14);
   - 3, OHLC only: no numeric effect, as checked above;
   - 4, private `seal_check` functions: read-only, as W2 says;
   - 5 and 6: process only.

8. **Do W1–W15 conflict with each other or with the rules?** No contradiction between W rows. W15 replaces "-2" in W8 consistently. Two points:
   - W12 against T7 (finding 2);
   - W10 and W11 extend AM17(b), which requires "there is a verdict", to cases with no verdict. This fills a gap and was adopted before any result, but it goes beyond the AM16 mandate (plan-A dependencies). It should be stated as a gap fill.

   W15's "no environment variable can move it" is not true (finding 4).

9. **Anything else that could change a conclusion, count or label?** Nothing beyond findings 1–3.

## Checked, no problem found

- The W2 seal checks (a)–(f).
- Seal 1 is `4a8fefb`. In sections 0–5 of card 35, `4a8fefb` → `e31cf20` changes only Related notebook(s) and the AM7 lines; `e31cf20` equals `0fab43a`.
- `src/`, `tests/` and `requirements.txt` are unchanged since the seal.
- The data hash check runs before any file is loaded. `load_or_fetch_window` never downloads.
- The holdout and seen block are not touched.
- `N_AFTER = N_FINAL = 64`, and `phase_label_inputs` reuses the report's numbers at equal N (T3 not used).
- The stamp is appended and written just before `build_pooled_report`, with UTC, HEAD and attempt.
- The launcher's checks: HEAD, battery, damaged or cut log, outputs at HEAD, T13 via `m4.is_finished`, 3 attempts, copy before a retry, no commit.
- `run_notebook` passes the environment to the kernel, and its 12-hour per-cell cap is well above the estimated 78 minutes.
- Synthetic results are deterministic.
- The four sha256 values in report §2.
- Everything is in English, and the notebook is committed without outputs.

## Tests I wrote (all outside the repo, in `C:\Users\Ivan Alejandro\AppData\Local\Temp\claude\s\450432680446\scratchpad\r6\`)

- `harness.py <clone> w2` runs cells 2–4 of the clone's notebook. I used it for 10 mutations: src edit, untracked src file, untracked tests file, governing document, card 35 §5c, card 35 §9 (free), `scripts/run_notebook.py`, notebook `N_FINAL`, card 36 Status on disk, card 34 §0–5.
- `harness.py <clone> paths` runs the notebook on synthetic coins with `n_reps=2` and the stamp redirected to `r6\stamps\`. It covers these scenarios:
  - the normal run;
  - N5 forced to fail;
  - `ValueError` in `criterion_iv`, `verdict.verdict`, `phase_label_inputs` and `phase_label`;
  - `KeyError` in `phase_label` (the cell fails, T7);
  - "no eligible variant" in `benchmark_oos` and in `build_pooled_report`;
  - another `ValueError` in `benchmark_oos` (re-raised);
  - a criteria `ValueError` with N5 failed.

  A separate run forces N5 to be met, which exercises the label `checks` branch.
- `det.py`: two separate processes give the same digest of the report, benchmark table, label and verdict.
- Data-hash negative test: dummy bytes at the two cache paths of the clone. Cell 6 stops with AssertionError before reading; the dummy files were deleted afterwards.
- Launcher tests through `launch()` with a fake runner on the clone:
  - L-1: an outside run after attempt 1 is not detected;
  - L-2: a stamp attempt that is not in the log is not detected;
  - L-3: a fresh log restarts the numbering;
  - L-4: 3 attempts → stop;
  - L-5: a hard cut with outputs → copy, then attempt 2;
  - L-6: no log but outputs → stop.

**Verdict:** request changes. There are no high findings. Findings 1 and 2 should be settled in `experiments/run-card-35-decisions-3-f6.md`, with the matching notebook and launcher changes, before the pre-run commit (W8, W15). Findings 3–7 are optional clarity fixes.
