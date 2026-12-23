# Review 2 of Phase 7 M6 (reviewer subagent)

Date: 2026-12-23. Range reviewed: `git diff 26267abec993b4740bfb9b029829feef080fced4...HEAD`, with HEAD `8d6dcc70deb2e1de9ccae1642810ccbf85d0649d` (6 commits), which answers the findings in `experiments/review-phase-7-m6-f7.md`. Part B is the check that protocol 8.1.b asks of the reviewer, for the run notebooks of cards 35 and 38. It was done now, after both cards were closed, because there was no record that a reviewer had done it at the time. The cards are not touched. The findings below are the reviewer's words, unchanged.

---

**Result: no high or medium findings. Three low findings. Part B found no difference in either notebook.**

## (A) Review of `git diff 26267abec993b4740bfb9b029829feef080fced4...HEAD`

The range has 6 commits (c1d0ae4, 626b36f, ad4279b, 178c3ae, fa52e6e, 8d6dcc7) and 10 files. I read the whole diff. I checked it against `docs/evaluation-protocol.md` (1.1.b, 5.1, 8.1.b, 8.1.c) and against the section headings of every card. I ran `python -X utf8 scripts/check_seals.py` once, which only reads Git and the files on disk: "76 sealed entries checked, 0 problem(s)". I did not run the test suite or any notebook, and I did not open `data/`.

### Were the earlier findings really fixed?
- **1.1 and 3.1 (uncommitted changes to cards and append-only files): fixed.**
  - `scripts/check_seals.py` lines 79-96 now check the file on disk in all three groups, after turning Windows line endings into Unix ones.
  - The new tests would fail if the fix broke:
    - `tests/test_check_seals.py` lines 68-75: the card and log changes are left uncommitted, so HEAD is still clean. Only the on-disk check can catch them.
    - Lines 78-81: a file deleted on disk is caught for all three groups. For the card and the log this goes through the error branch.
    - Lines 84-87: this test would fail if the line-ending handling for cards were removed.
- **1.2 (reviewer and protocol 8.1.b): fixed.** See `CLAUDE.md` lines 88-89.
- **1.3 (what adds to the trial counter): fixed.** `CLAUDE.md` line 26 now points to protocol 5.1.
- **1.4 (docstring of `hit_rate.py`): fixed, and it changes nothing.** I compared the code of `hit_rate.py` at 26267ab and at HEAD, leaving out the module docstring: it is identical. `DRIFTS` (line 16) exists as the docstring says. `hit_rate.md` was not touched (last changed in 9371bdb).
- **3.3 (python blocks without a module line): fixed.** `tests/test_docs.py` lines 119-125 and 181-189.
  - The test with the invalid block (`...` used as a parameter, `???`) exercises the new text search.
  - The test with the nested block exercises the new deep search (`ast.walk`).
- **4.1 (outputs not sealed): fixed.**
  - `experiments/sealed-files.json` adds 10 files to `whole` and 2 results notes to `append_only`. The notes are anchored at 0c5a2ee, and neither changed on this branch.
  - Every new `whole` file has a matching lock in `.claude/settings.json`, and the existing test checks that.
  - Every file of experiment 22 onward under `notebooks/` and `experiments/` (named with a leading number) is in the list; I checked by script.
- **4.2, 4.3 and 5.1 to 5.4: written down as stated.** In every card, sections 5b and 5c come before `## 6.`, so "5b and 5c stay sealed" is true.

### New findings
1. **LOW**, `CLAUDE.md` line 35 against protocol 8.1.c (`docs/evaluation-protocol.md` lines 675-676). CLAUDE.md says everything from the line `## 6.` on is free in a closed card. The protocol allows only sections 6-9, and any other change must be logged as a deviation in section 8.
   - In `experiments/38_range_4h.md`, the "## Report checklist" section (line 567) comes after section 9. So CLAUDE.md and the alarm treat it as free, while the protocol does not.
   - CLAUDE.md line 24 says the protocol wins, so nothing is unsafe. But the new sentence writes the mismatch down instead of removing it.
2. **LOW**, `experiments/review-phase-7-m6-f7.md` line 98. The row for finding 5.3 lists `.claude/skills/lab-close/SKILL.md` as a place where it was handled. That file's PR line (line 16) did not change in this range. It already said "only if the owner asked for it"; the only edit there is to step 4. The record is slightly wrong; the rules agree with each other.
3. **LOW**, `CLAUDE.md` line 69 ("the test suite ... run it, wait for it, and read its result before any push") and `lab-close/SKILL.md` step 4 ("Run the full test suite"). The planned push after only three test files does not literally follow these lines. The owner's prompt can decide that, but the report should say so.

### Anything that changes a result
Nothing found.
- No file under `src/`, no card and no notebook changed in this range.
- The `hit_rate.py` code is identical.
- The seal check reports 0 problems.

## (B) The 8.1.b check, done by my own script

I parsed the notebook JSON at both commits and compared it cell by cell. I also listed every line that the raw `git diff` removes.

**notebooks/38_range_4h.ipynb, pre-run d2c0fa60bb461546fda0fb53748e6c3967f4ec61, run 050d00cd065175144c390b9de32c40745d395416**
- Git blobs: e990756045ff471045ddfe9f5b65ba916d25b7a2 (pre-run), 694b27d7781f322e0d8411b3d962f8c8a1c614af (run).
- The pre-run commit has no outputs. All 18 code cells (of 24 cells) have `outputs: []` and `execution_count: null`.
- Nothing changed except outputs and execution counts:
  - The cell count is the same, and every cell has the same type, source, id and cell metadata.
  - The top-level notebook metadata did not change either. nbformat is 4.5 in both.
  - The raw diff removes only 18 `"outputs": [],` lines and 18 `"execution_count": null,` lines.
  - The notebook is the only file that changed between the two commits.
- The card cites both hashes (`experiments/38_range_4h.md` lines 20-21).

**notebooks/35_f81_regression_pooled.ipynb, pre-run 848b42cb89070978ecc013784dcf14130bb9ebb9, run 473b82707f15458377ea81aa993a04994ae5e0ab**
- Git blobs: 0263bd6797c8ebb71dc29096bc87fed6905825ad (pre-run), b2bff9c16ad159e50ca03fcd91d7a804328c1c47 (run).
- The pre-run commit has no outputs. All 16 code cells (of 22 cells) have `outputs: []` and `execution_count: null`.
- Nothing changed except outputs and execution counts:
  - The cell count is the same, and every cell has the same type, source, id and cell metadata.
  - The top-level notebook metadata did not change either. nbformat is 4.5 in both.
  - The raw diff removes only 16 `"outputs": [],` lines and 16 `"execution_count": null,` lines.
  - The notebook is the only file that changed between the two commits.
- The card cites both hashes (`experiments/35_f81_regression_pooled.md` line 29).

## Verdict
Approve. The three findings are low and none blocks the merge.

Relevant files:
- C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\scripts\check_seals.py
- C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\tests\test_check_seals.py
- C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\tests\test_docs.py
- C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\CLAUDE.md
- C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\experiments\review-phase-7-m6-f7.md
- C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\experiments\sealed-files.json
- C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\experiments\38_range_4h.md
- C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\docs\evaluation-protocol.md

The comparison script I wrote is in my scratchpad: C:\Users\Ivan Alejandro\AppData\Local\Temp\claude\s\470152632702\scratchpad\nbcheck.py
