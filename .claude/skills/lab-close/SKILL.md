---
name: lab-close
description: Check, push and report the current branch at the end of a lab task. It never merges. Only the owner runs it.
disable-model-invocation: true
---

Close the task of the current branch. Extra instructions of the owner, if any: `$ARGUMENTS`.

Do not change any file of the repository. If a step fails, stop there, do not push, and report it.

1. The branch must not be `main`, and `git status --short` must be empty.
2. Read the full `git diff main...HEAD`. List the files that changed, and say if any of them was not part of the task.
3. `python -X utf8 scripts/check_seals.py` must report 0 problems.
4. Run the full test suite. It takes more than 10 minutes: run it in the background, wait for it, and read its result before step 6. Report how many pass, how many fail and the time, and explain any change in the number of tests.
5. Full SHA of every commit of the branch, and the sha256 of every new or changed file, taken from Git.
6. `git push -u origin <branch>`. Open a pull request only if the owner asked for it. Never merge.

Save the report in simple Spanish in the owner's Downloads folder as `lab-close-<branch>-<YYYYMMDD-HHMM>.md` (write each "/" of the branch as "-"), starting with what did not go as expected. In the chat: five lines.
