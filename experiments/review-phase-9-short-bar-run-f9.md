# Short check of the run of the study of rules with shorts or debt, and of its seals

**Commit reviewed:** `1edbb9bf99ca35db88122a8be021858a20a2b3e7`, branch `feat/phase-9-short-bar`. Paths are relative to the repository.

**Verdict: approve.** STOP: 0. High: 0. Medium: 0. Low: 3.

- The run and its tables are consistent, and the door comes out of rule V5.
- The five seals are right.
- The three low findings are about wording and records. None changes the door, and none needs a new run or a change to a sealed file.

## Findings

### L1 (low). The accepted door has limits that are not written next to it

- **Place:** `experiments/phase-9-m5-settings-note.md`, last paragraph (accepted door), and `experiments/phase-9-short-bar/tables.md`, the "other markets" rows.
- **Why:** the note gives the door without saying which ideas it leaves out. The tables show good figures for "other markets", but not that the design forbids using that comparison on real markets for now. Someone who reads only these two files could think that the door serves all 16 ideas.
- **Measured, with DSR >= 0.50 and percentile >= 97.5:**
  - The worst upper end of "slow" is 17.18 %.
  - Of the good "premium" rules, 2.7 % are recognized against other dates and 39.8 % against other markets.
- **Exact fix:** a dated note at the end of `experiments/phase-9-m5-settings-note.md`, which is not sealed, and the same text in the PR description:

> Note on the limits of that door (`experiments/phase-9-short-design.md`, V3, V3b and V5): it is not for "slow" (6-9, 6-10 and 6-11), whose worst upper end is 17.18 %, over the limit of 10 %, so these three wait for "no grade". It recognizes 2.7 % of the good "neutral" rules that earn because some markets always pay more. The comparison with other markets recognizes 39.8 % of them, but it cannot be used on real markets until an adjusted version has its own study. The study adds 0 trials, gives no verdict and gives no permission.

### L2 (low). The two sentences on "value" in the crisis worlds are true only in part

- **Place:** `experiments/phase-9-short-design.md`, V2 ("there it passes less often") and V8 ("loses about 0.75 % a year").
- **What is true:** the timing loses, and the reason given is right. In a pilot of 3,000 worlds with a seed of my own, the average size rose from 0.98 in the first month of a crisis to 1.18 in the sixth.
- **What is not exact:**
  - **The loss depends on the world.** With root seed 1 and 3,000 worlds, it goes from 0.49 to 0.78 % a year (standard error 0.02 to 0.03). The 0.75 fits only the worlds with a high mean. In "fat" it is 0, as the text says.
  - **"Less often" fails with mean 0.** Compared with "fat", it holds in 6 of the 8 pairs. In the other two it passes slightly more: 1.09 against 0.87 % (19 years) and 0.79 against 0.71 % (30 years).
  - **It still passes more often than a random signal** in the same crisis worlds in 6 of 8 cases. The largest gap in points is 3.83 against 2.02 % (19 years, mean 0.3).
- **Effect on the result:** none. "slow" does not choose the door, and its worst world is "fat".
- **Exact fix:** add to the same dated note:

> Precision on V2 and V8 of the design: in the crisis worlds the timing of "value" loses between about 0.5 and 0.8 % a year, depending on the world. It passes less often than in the "fat" worlds when the mean is 0.3 or more, but not when it is 0. In 6 of the 8 crisis worlds it still passes more often than a random signal.

### L3 (low). The version of SciPy is not recorded

- **Place:** `experiments/phase-9-short-bar/run.json` ("versions") and `requirements.txt`.
- **Why:** the study uses SciPy (`lfilter` and `norm`). `run.json` records Python, NumPy, pandas and the platform, but not SciPy, and `requirements.txt` does not name it. Repeating the run exactly may need it.
- **Measured:** the environment has SciPy 1.18.1 today. I cannot prove that it was the same during the run, a few hours earlier.
- **Exact fix:** add to the same dated note:

> `run.json` does not record SciPy. The environment had SciPy 1.18.1 when the run was reviewed, on the same day.

For later studies, add SciPy to the versions that the runner saves. That is a separate change.

## 1. Commit 7ef8601

- **Only the agreed changes.** N1, N2 and L1 to L5 are applied as the last review wrote them. The rest is the crisis change: one sentence in V2, two in V8, and the new test.
- **Unchanged:** doors, limit, N, costs, choice rule, seed and number of worlds. The functions that grade, count, choose and write the tables have the same source text as in `9f0d665`.
- **First 204 cases:** same list, and identical results in 204 of 204 (40 worlds each, root seed 1).
- **The new test:** it asks for a mean gain of 0 only in "fat" and for "not positive" in "crisis", as described.
- **The two crisis sentences:** see L2.

## 2. The run

| Check | Result |
|---|---|
| Commit in `run.json` | `7ef8601033c37f2e331e48a1d055a368a67be388` |
| Start and end | 2026-12-29 00:01:56 to 01:01:40 UTC, after that commit |
| Versions | Python 3.13.7, NumPy 2.5.4, pandas 3.1.1; the last two match `requirements.txt` |
| Root seed and worlds | 20261230; 20,000 in every case |
| Cases and ladder | 220 cases, equal to `cells()` and in its order; 24 rows |
| Study code, runner, design and its tests | Identical in `7ef8601`, `95de5be` and the reviewed commit |
| Outputs | One set of three files, in one commit (`95de5be`), in all the local history |

The merge changed `src/rehearsal.py` and `tests/test_rehearsal.py`. Both are equal to `main`, and the study does not use them.

## 3. The tables

- **Rebuilt with `sb.tables`:** equal to `tables.md`, byte by byte (15,731 bytes).
- **Recomputed with my own code,** without `values`, `worst` or `choose`:
  - "What V5 compares": 9 of 9 rows equal.
  - Rows of rates by kind and door: all the figures are equal in 99 of 99. In 6 rows my code named another N, because the worst count is the same for several N. The tables show the first one.
  - "The good ones": 32 of 32. The ladder: 24 of 24.

## 4. The door

**V5 gives DSR >= 0.50 and percentile >= 97.5.**

- **Limit:** the three doors with percentile 90 are out (11.99, 11.99 and 11.94 %). The other six stay.
- **Value:** 24.62 points for (0.50, 97.5). The next one is (0.50, 95), with 23.42.
- **Tie:** the lead is 1.20 points, so there is no tie. With a tie between these two, the most demanding would be the same door.

**What the other rules give with that door** (figures only; the decisions belong to the owner):

| Rule | Figure | Condition written in the design |
|---|---|---|
| V5 (5), "slow", without the condition of changes | Worst upper end 17.18 % ("value", 19 years, fat, mean 0.9, N = 26) | Over 10 %: the door is not for "slow" |
| V3, rule of "slow" | Same figure. The lowest of the nine doors is 15.55 %. Without the "value" worlds it would be 5.41 %. With the condition of 30 months, 0 worlds pass | Over 10 %: 6-9, 6-10 and 6-11 wait for "no grade" |
| V5 (5), "mix" | Worst upper end 3.24 % | 10 % or less: met |
| V5 (6), good ones recognized (19 years, fat, N = 34) | timing 25.7 %, tilt 18.9 %, trend 34.4 %, neutral 34.1 %, twice 31.1 % | None is under 10 % |
| V3b, comparison with other markets | Recognizes 39.8 % of "premium"; worst upper end 1.22 % | Both figures are met, but the design forbids its use on real markets until an adjusted version has its own study |

## 5. Seals

- **New entries:** 5, and the 5 sha256 match the bytes in Git.
- **Earlier entries:** none changed or removed against `origin/main`. `scripts/check_seals.py` reports 136 entries and 0 problems.
- **Locks:** the 5 matching ones were added in `.claude/settings.json`, and nothing else changed there.
- **Line endings:** `.gitattributes` keeps the output folder byte by byte.
- **Should another file be sealed?** I see no need. The code can be recovered from the run commit, and the lab does not seal code or reviews.
- **Should one of the 5 stay open?** No. The inventory has points marked "not checked", so what is learned later goes in a dated note elsewhere.

## 6. Is anything misleading?

- 0 trials, no verdict and no permission are written in the design, and the first two also in the results and the tables. "Not in force" is in the design and in the note of the owner's decisions.
- What is missing is the scope of the door: L1.

## What looks good

- The cases that show the problem of "slow" were added before the run, and the run confirms them.
- V8 says what had been seen before the run and which points are not blind.
- No real prices, secrets or local paths in the diff.

## What I could not check

- That the figures of `results.json` come from that seed: repeating the run is not allowed. They are close to the pilots with root seed 1.
- That nobody started the study before without saving it. Git shows only one output.
- The full test suite, which was running apart. I did not run it.
- The dates and sources of the data inventory. I checked only its seal.
