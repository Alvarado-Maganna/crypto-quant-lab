---
name: lab-start
description: Checks the starting point of a lab session on an up-to-date main, without changing any file (merge, seals, counters, holdout, tests). Only the owner runs it.
disable-model-invocation: true
---

Check the starting point of this session. Argument, if any: the number of the pull request that should be merged: `$ARGUMENTS`.

Step 1 moves the working folder to an up-to-date `main`; the rest only reads. Do not edit, commit, push, run notebooks or open files of `data/`. If something does not match, report it and do not fix it.

1. `git status --short` must be empty; if it is not, stop and report. Then `git checkout main` and `git pull --ff-only`.
2. Full SHA of HEAD and its parents. If a pull request number was given, confirm that HEAD is its merge commit.
3. Open pull requests and remote branches that are not merged.
4. `python -X utf8 scripts/check_seals.py`: copy its last line and every line that starts with `CHANGED`.
5. The current values in `experiments/trial-counter.md`, copied from the file, with the line number.
6. Openings and exceptions in `experiments/holdout-log.md`.
7. Number of tests: `python -m pytest --collect-only -q`. Do not run them.

Answer in simple Spanish with a short table: what was checked, what was found, and whether it matches. Save the same text in the owner's Downloads folder as `lab-start-<YYYYMMDD-HHMM>.md`.
