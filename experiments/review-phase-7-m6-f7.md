# Review of Phase 7 M6 (reviewer subagent)

Branch `feat/phase-7-m6-polish`, `git diff main...HEAD` at `26267abec993b4740bfb9b029829feef080fced4` (8 commits), main `0c5a2eeab5f27c5d369f0bf4b84893b3f1e1d96c`. Run on 2026-12-23. The findings below are copied word for word by a script from the owner's report `fase7-M6-revision.md`. Its line numbers for `tests/test_check_seals.py` (535, 564-575) count lines of the diff, not of the file. The decisions follow the findings.

---

## Review of feat/phase-7-m6-polish against main (8 commits, 23 files)

I read the whole diff. I checked the CLAUDE.md claims against `docs/evaluation-protocol.md` (5.1, 8.1.b, 8.1.c, 10, 11), `docs/backtester.md` §11, `requirements.txt`, `git config core.autocrlf`, `src/h1_range.py`, `experiments/phase-7-m3-synthetic/counts.py` and the card headers. I did not run the suite and did not open `data/`.

### 1. A statement in the documents, card notes or CLAUDE.md that the code or the protocol contradicts

- **MEDIUM**, `scripts/check_seals.py` lines 8-9 and lines 71 and 78. The docstring says "A file with changes that are not committed is reported too." Only the `whole` group checks `git status` (line 78). The `cards` and `append_only` groups read only `HEAD`. So an uncommitted edit to the sealed part of a closed card, or a rewrite of an old line in `trial-counter.md` or `holdout-log.md`, gets no alarm until someone commits it. Either the docstring or the code is wrong.
- **MEDIUM**, `CLAUDE.md` line 88 (also line 78, "Reviewer: see Review below"). The reviewer now runs only "when the owner's prompt asks for it". Protocol 8.1.b (`docs/evaluation-protocol.md` line 670) says the pre-run/run notebook diff is checked by "the reviewer". The old CLAUDE.md required the reviewer before every PR was approved. The new text weakens that, and for card runs it conflicts with the protocol.
- **LOW**, `CLAUDE.md` line 26. "Every variant that runs with real data adds to them." Protocol 5.1 is more precise: a trial is a variant whose development result was *seen*, a bug-fix re-run adds 0, a refitted benchmark adds 1, and a holdout opening adds too. The CLAUDE.md wording is a simplification that a reader could take literally.
- **LOW**, `experiments/phase-7-m6-hit-rate/hit_rate.py` line 4 against line 16. It says the market generator is "the random walk of phase-7-m3-synthetic/counts.py". The function is the same, but the drifts are different. counts.py uses log drift 0 (`counts.py` line 155). hit_rate.py uses −σ²/2 for the "fair game" row. The text in card 38 §8.4 is correct ("mean return 0"). Only the docstring is imprecise.
- Checked and consistent:
  - Card 38 §8.4 numbers against `hit_rate.md`: 24.5 / 25.0 / 28.3 / 29.7 %, gain/loss 3.09-3.26, and 25.4 % inside all four 5th-95th ranges. The 25.4 % and 49.3 % match card 38 lines 289 and 555.
  - The hit_rate.py signal against `src/h1_range.py`: same 0.20 / 0.50 / 0.80 thresholds, same waiting logic, the window excludes the current bar, no look-ahead.
  - The 0-trial claim matches protocol 5.1 (synthetic data).
  - The kill-switch text matches protocol §12.3.
  - CLAUDE.md citations of protocol 8.1.c, §10 and §11 (path plots) and of backtester.md §11.
  - Python 3.13 and `arch` are in requirements.txt, and `core.autocrlf=true`.

### 2. Anything that changes a result

Nothing found. The `src/` changes in `kill_switch.py`, `report.py` and `verdict.py` are docstring-only. The backtester.md rewrite updates signatures and versions to the code, and `tests/test_docs.py` enforces that. The notes in cards 34, 35, 36 and 38 sit inside §8, the free region, and say "nothing is re-graded". No threshold, number or verdict changed.

### 3. A test that would pass even if the thing it protects broke

- **MEDIUM**, `tests/test_check_seals.py` line 535 (`test_a_change_that_is_not_committed_is_caught`). It covers only the `whole` file (PLAN). It would keep passing while cards and append-only files miss uncommitted changes, which they do today (finding 1.1).
- **LOW**, `tests/test_check_seals.py` lines 564-575. The lock test checks that the strings are present in `.claude/settings.json`, not that Claude Code reads `Edit(/path)` as relative to the project root. If the path form were read differently, the test would still pass. Only the manual check in step 4 shows the lock really works.
- **LOW**, `tests/test_docs.py` lines 117-118. A python block that does not start with `# src/…` and does not parse is skipped silently. So a broken API-like block that is missing its module header escapes both checks.
- Good: the planted-error tests exist for the alarm (7 committed changes, deletions, allowed notes), for the docs (old version, missing argument, different default) and for the template (plot cell removed).

### 4. A sealed file missing from, or wrongly in, the sealed list (`experiments/sealed-files.json`)

- **MEDIUM**, `experiments/sealed-files.json` lines 221-269. The `whole` group seals `notebooks/37_myth_kitchen.ipynb` and `experiments/phase-7-m3-synthetic/counts.{py,md}`. It does not seal:
  - the committed run outputs that `.gitattributes` keeps byte-identical: `experiments/phase-7-m1-power-map/{markets.csv,results.json,run.json}`, `phase-7-m2-myths/{results.json,run.json}` and `phase-7-m4-vol-target/{example_market.csv,results.json,run.json}`;
  - `experiments/phase-7-m2-results.md` and `phase-7-m4-results.md`.

  M2 ran on real data, so its notebook is sealed but its results are not. This is inconsistent unless it was decided on purpose, and if so it should be stated.
- **LOW**: notebooks 00-21 already ran and are not in the list. CLAUDE.md line 37 ("A notebook that already ran is not edited") covers them, but the alarm does not. That is acceptable if the scope is "Phase 5 onward", but it is not written anywhere.
- **LOW**: `experiments/33_f43_breakouts_4h.md` is under `whole`, not `cards`. So card 33 cannot take dated notes in §6-9, while CLAUDE.md line 35 says closed cards keep §6-9 free. This is probably intentional (frozen rule), but CLAUDE.md does not mention the exception.
- **LOW**, `scripts/check_seals.py` line 37. The free region of a card is "everything from the first `## 6.`". Card 38 has a "## Report checklist" section after §9 (line 567) that is therefore free. CLAUDE.md line 35 says only §6-9.
- Checked and correct: every `whole` path has a matching `Edit(/…)` rule. `append_only` points to `0c5a2ee` (the merge commit of PR #51, which is on main). The 15 cards in `cards` are exactly the existing cards 22-32 and 34-38, all with closed or "not run" status.

### 5. A rule in CLAUDE.md that is ambiguous or conflicts with another

- **MEDIUM**, `CLAUDE.md` line 24. "If this file differs from them, they win" applies to the whole file, including the "Lab rules (non-negotiable)" (lines 10-20). A phase plan could then override a non-negotiable rule. It should say that the lab rules are excluded.
- **LOW**, `CLAUDE.md` line 77 against line 69. Notebook cycle step 2 says to run the notebook top to bottom. Line 69 says long runs are launched by the owner ("Prepare it; do not start it"). Who runs a card notebook is unclear.
- **LOW**, `CLAUDE.md` line 80 against `.claude/skills/lab-close/SKILL.md` line 16. The cycle says "open the PR with `gh`". lab-close says "Open a pull request only if the owner asked for it."
- **LOW**, `.claude/skills/lab-start/SKILL.md` line 9 against line 11. It says "Read only", then runs `git checkout main` and `git pull --ff-only`, which change the working tree and branch.

### Standard financial checks
There is no new strategy code. hit_rate.py has no look-ahead (windows end at t−1). Costs are a 20 bps threshold, and the output columns are identical before and after costs; that is plausible because wins only occur at z ≥ 0.80. It uses invented prices only, nothing is committed from `data/`, and there are no secrets. `Read(./.env)` is denied. Everything is in English.

### What looks good
- The alarm hashes the Git blob, so it is robust to CRLF.
- `--fill` never overwrites a recorded hash, and an empty entry counts as a problem.
- The append-only check is a correct ordered-subsequence test.
- The docs signature test is strong.
- `src/` changes are docstring-only.
- Both skills have `disable-model-invocation: true`.

### Verdict
**Request changes**, but small ones. Before merge, fix or document:
1. The uncommitted-change gap for cards and append-only files: docstring, code and test (findings 1.1 and 3.1).
2. Which phase-7 output folders and results files belong in the list (4.1).
3. Exclude the lab rules from "they win" (5.1).
4. Make the reviewer requirement fit protocol 8.1.b (1.2).

The rest is non-blocking.

Files: `C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\scripts\check_seals.py`, `C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\tests\test_check_seals.py`, `C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\experiments\sealed-files.json`, `C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\CLAUDE.md`, `C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\.claude\skills\lab-start\SKILL.md`, `C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\.claude\skills\lab-close\SKILL.md`, `C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\experiments\phase-7-m6-hit-rate\hit_rate.py`, `C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\tests\test_docs.py`.

---

## How each finding was handled

Decided by the owner in the M6 prompt 4 (2026-12-23). None of these changes a number, threshold, evaluation rule, verdict or counter.

| Finding | Decision | Where |
|---|---|---|
| 1.1 and 3.1: the alarm misses uncommitted changes to cards and append-only files | Accepted. `scripts/check_seals.py` also checks the file on disk in the three groups; new tests cover a change and a deletion on disk for each group, and Windows line endings | `scripts/check_seals.py`, `tests/test_check_seals.py` |
| 1.2: reviewer and protocol 8.1.b | Accepted. Every PR with code, a card or a rule needs the reviewer before the merge; after a card run the review includes the comparison of the pre-run and run commits. The owner decides when it is launched | `CLAUDE.md`, section Review |
| 1.3: what adds to the trial counter | Accepted. The text points to protocol 5.1 | `CLAUDE.md`, section What rules an experiment |
| 1.4: docstring of `hit_rate.py` | Accepted. Only the docstring changes (checked with `ast`); a new run gives `hit_rate.md` byte for byte | `experiments/phase-7-m6-hit-rate/hit_rate.py` |
| 2: anything that changes a result | Nothing found; nothing to do | — |
| 3.2: the lock test does not prove that the lock closes | Accepted as a limit. The lock was tested by hand in M6 prompt 3: an edit of `experiments/phase-7-sealed-list.md` was refused | — |
| 3.3: python blocks without a module line in `tests/test_docs.py` | Accepted. A block that defines a function or class without `# src/<module>.py` now fails, at any depth and also when it is not valid Python; four planted blocks show it | `tests/test_docs.py` |
| 4.1: outputs of M1, M2, M4 and M6 not sealed | Accepted. The four output folders enter `whole`; the results notes of M2 and M4 enter `append_only`, because M7 adds a dated nuance to the M2 note. **Correction to the finding:** M2 used invented prices, not real data (TC11 of `experiments/phase-7-plan.md`: M1, M2 and M4 use synthetic data only and add 0 trials) | `experiments/sealed-files.json`, `.claude/settings.json` |
| 4.2: notebooks 00-21 not in the list | Accepted, written down: the list covers experiment 22 onward; the rule "a notebook that already ran is not edited" covers all of them | `CLAUDE.md`, `scripts/check_seals.py` docstring |
| 4.3: card 33 under `whole` | Accepted, written down: card 33 is frozen and nothing in it changes | `CLAUDE.md`, section Sealed files |
| 4.4: text after section 9 is free | Accepted, written down: in a closed card everything from the line `## 6.` on is free, for dated notes (sections 5b and 5c, where a card has them, stay sealed) | `CLAUDE.md`, `scripts/check_seals.py` docstring |
| 5.1: "they win" and the eight lab rules | Accepted. The lab rules are the exception; if a plan seems to go against one, the owner is asked | `CLAUDE.md`, line 24 |
| 5.2: who runs a notebook | Accepted. A card run with real data, and any run of more than about 10 minutes, is launched by the owner; the test suite is run and read before any push | `CLAUDE.md` |
| 5.3: when the PR is opened | Accepted. The PR is opened with `gh` when the owner's prompt asks for it | `CLAUDE.md`, `.claude/skills/lab-close/SKILL.md` |
| 5.4: "Read only" in `/lab-start` | Accepted. Step 1 moves the working folder to an up-to-date `main`; the rest only reads | `.claude/skills/lab-start/SKILL.md` |

Note (2026-12-23, Phase 7 close): row 5.3 names `.claude/skills/lab-close/SKILL.md` as a place where the finding was
attended. That file already said "Open a pull request only if the owner asked for it." when it was created (`26267ab`);
the change for this finding is only in `CLAUDE.md`. Review 2 (`experiments/review-phase-7-m6-2-f7.md`) says it too. The
row is not rewritten.
