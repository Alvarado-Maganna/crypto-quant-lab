# Final review: Phase 9 M1, team study (`feat/phase-9-m1-team-bar`, HEAD 11b0d7e90010120e449f88a130be06650f9b26e5, against `main`)

Paths are relative to the repository. I used invented data only and did not open `data/`. The small checks ran in a temporary copy, and `git status` of the repository is still clean.

## Result in short

- **STOP: none.** The numbers and both choices are right, and no real data was touched.
- **Medium: 1.** It is a gap in the new A6. It changes a rule (which ideas wait), but no number and no choice of the study.
- **Low: 7.**

| Door | Choice, repeated with my own code | Worst false rate (upper end) | Recognizes |
|---|---|---|---|
| Strict (team) | DSR >= 0.80, percentile >= 95, later window yes | 4.16 % (4.45 %) | 48.9 % of teams of 4 good (19 years, N = 34) |
| Open | DSR >= 0.50, percentile >= 95, later window no | team 6.02 % (6.36 %); alone 4.88 % (5.18 %) | 29.2 % of good strategies alone (19 years, N = 30) |

## Blocking issue

### M1. A6 does not say what happens to an idea that has no usable advantage
- **Where:** `experiments/phase-9-amendment-1.md`, A6, first line and last bullet.
- **Problem:**
  - A6 says "R2 no longer stops an idea". But R2 also holds a different stop: if the advantage cannot be worked out, "the idea waits". Section 5 of the plan repeats it when one of the four figures is missing.
  - The last bullet of A6 keeps only "what cannot be graded". In section 5 that is one group: shorts, leverage and the like.
  - Three other waits of section 5 are not named: no row in the table, no later window of 10 years, and a missing figure.
  - The amendment wins where the texts differ, so a reader could release those ideas. An idea without a figure would also have no place in the queue.
- **Would it change something?** Yes, a rule: which ideas wait. Nothing depends on it before M4.
- **Proposed text (replaces the first sentence of the last bullet):** "Only the 50 % stops being a reason to wait. The other waits of R2 and of section 5 of the plan stay: an advantage that cannot be worked out, no row in the table, no later window of 10 years, no data, or no grade in the protocol."
- **For the owner to confirm:** an idea whose reduced advantage is zero or negative now goes last, but it may still run. Before, R2 stopped it. If that is not wanted, add: "An idea whose published advantage after costs is zero or negative waits."

## Low (can wait)

- **L1. The order of A6 has three loose ends.**
  - "Just below" does not say what happens when the figure is exactly a value of the grid. R2 says "at least".
  - Ties have no rule, and several ideas can be below the lowest value.
  - The N of the comparison is not fixed.
  - Text, for A6 or for the note before M4: "The value used is the largest one of the grid that is not above the reduced advantage. N is the counter of each idea after all the finalists were read, plus what its own card adds. A tie goes to the idea with more years of data, and then to the order of the list of finalists."
- **L2. The "Why" of A6 says more than was measured.**
  - The first half holds, also in the final run. The highest figure for a good strategy alone is 49.8 %, over all candidates, N, noises and lengths.
  - "R2 would have kept almost all of them waiting" was not measured. It comes from one invented strategy on one market, with an advantage of about 0.10 over its basket.
  - Text: "so R2 would probably have kept many modest ideas waiting (a judgement, not a measurement)".
- **L3. The change of T7 did decide the open door.**
  - T9 says that it "can decide". With `results.json`, the old rule ("recognizes most") chooses DSR >= 0.50, percentile >= 90, no later window. Its upper end is 9.74 %, so it qualifies. The new rule chooses percentile >= 95.
  - This was disclosed before the run, and the new choice is the more prudent one.
  - Text, for a results note or the PR: "The change of T7 made after the pilot decided the open door: the old rule would have chosen percentile >= 90 (31.8 % recognized, worst false rate 9.33 %)."
- **L4. T9 overstates what the earlier reviewer repeated.**
  - It says that the reviewer "repeated the 19-year cases of the pilot and got the same figures". The review says 286 cases, and there are 310 of 19 years. One figure was 4.13 %, against the 4.2 % of T9.
  - Text: "The reviewer repeated 286 of the 310 cases of 19 years and got close figures (6.22 % and 4.13 %)."
- **L5. A total limit cannot be "a share of the total"** (A1, "Limits of real money"). It would be a share of itself, so the repository could not show it.
  - Text: "the total limit as a share of the owner's savings, and the others as shares of that limit".
- **L6. The amendment and the design are still not in `experiments/sealed-files.json`** (L7 of the earlier review). The amendment overrides two files that are sealed. It is a decision of the owner.
  - Text: "The owner adds both files to the sealed list, or a note says why not."
- **L7. Today's grade for a strategy alone also goes above 5 % in the worst case.** It lets through 5.21 % (5.53 %) with N = 26, in the 30-year crisis world. This breaks no rule: T6 is only for teams, and the door for a single strategy does not change. M3 or the close should say it, so that nobody reads "5 %" as true for that door too.
  - Text: "The 5 % holds for the strict door of a team. Today's grade alone reached 5.21 % (upper end 5.53 %) in its worst world."

## Your questions

### Are M1 to M6 and L1 to L8 settled?

| Finding | State |
|---|---|
| M1 | Settled, in A4 and T7 point 4. The results also bound the two routes together: whatever passes today's grade or the open door also passes DSR >= 0.50 with percentile >= 90 and no later window. That one stays under 10 % (upper end 9.74 % for teams, 8.55 % alone) |
| M2 | Settled. See L3 for the outcome |
| M3 | Settled: no real data and no paper in Phase 9, also after M3 |
| M4 | Settled, except for the wording in L5 |
| M5 | Settled |
| M6 | Settled. The 38 tests pass. I planted 11 errors again, 10 of them of the kinds that were missed before, and all 11 were caught |
| L1 to L6 | Settled. For L1 I measured 0.40 to 0.41 with normal and fat noise, and 0.37 to 0.38 with crises |
| L7 | Open, see L6 |
| L8 | Settled, with the wording in L4 |

### A6 against the other texts
- **R2:** it openly replaces the stop at 50 %, and also "if no value of the grid is recognized, the idea waits". That is clear. The gap is M1.
- **R4:** no contradiction. The "Search" signal stays and only asks for a review. If real ideas are as modest as the invented one, it will probably light up often (my estimate).
- **Protocol 5.1:** no contradiction. The whole grid is simulated for every idea, and the published figure is only used afterwards to read it. It is never a parameter.
- **Section 5 of the plan:** see M1. The grid, the table and "one rehearsal per idea" do not change.
- **D1 and `CLAUDE.md`:** the queue does not authorize any run.

### Did the reviewed code run, and only once?
- **Same code:** `src/team_bar.py` and `scripts/run_team_bar.py` are byte for byte the same in 48ebb6f (reviewed), 6b2daf1 (run) and HEAD.
- **Right commit:** `run.json` names 6b2daf18a0b4f7d222bb22fbfc4541832b5d3759, which holds the final design and amendment. HEAD adds only the three output files.
- **Once:** everything in the repository agrees with one run.
  - The output folder appears in a single commit, and the runner refuses to start if it exists.
  - The run started 18 seconds after its commit, lasted 3,202 seconds, and its output was committed 5 seconds after it ended. There was no time for a second full run at that commit.
  - The repository cannot show a start that was stopped early.

### Numbers
- **Structure:** 620 cases, 20,000 worlds each, root seed 20261228, with the cases in the order of the design. In every case a stricter candidate or a higher N never lets more through.
- **Choices:** my own code, with its own Wilson interval, gives the same two doors.
  - Strict: 7 of 12 candidates stay, and no other is within 1 point.
  - Open: 14 of 18 stay. The first two are 0.7 points apart (23.2 and 22.5), so it is a tie. The tie rule and the highest value point to the same one.
- **Cases repeated with `run_cell` and the official seed:** 9 (141, 232, 242, 254, 259, 261, 457, 538 and 571). They include the worst cases and the reference cases of both chosen doors. **All the counts are identical**, and so are the mean Sharpe ratios.
- **`tables.md`:** made again from `results.json`, it is identical, character by character.

### Does any file claim more than what was measured?
Only the sentences in L2 and L4. `tables.md` and `results.json` say that they are synthetic data, with no verdict and no evidence of an edge.

## What looks good

- The price rules use only earlier months, costs are charged, and the seeds are declared. There is no training set that could leak.
- The limit uses the upper end of the worst case, over every world and every N. That is the prudent side.
- Today's grade did not qualify as the strict door of a team (upper end 6.31 %). The study made that demand harder, as section 4 of the plan asks.
- No secrets, data files or local paths are in the diff. The seal check gives 109 entries and 0 problems.

## What I could not check

- The other 611 cases, which I did not run again.
- The whole test suite. I ran only `tests/test_team_bar.py`.
- The pilot, the rehearsals, the discarded rule against padding, and the notes of the owner. They are not in the repository.
- Whether there was an earlier start that left no trace.
- Seven of the 17 errors that were missed before. I did not plant those again.

**Verdict:** request changes. It is one short text in A6. The study, its numbers and both choices stand, and nothing has to run again.

ready after changes
