# Check: the fixes of amendment 4 and of the runner of the rehearsals

Checked at `32750956cf84171964b7e58d6b4211f02a09fa4d`, against `93a8122aa706b52c7fd962a0a5617de3463722c6`. Invented data only, root seed 1. No repository file was changed. Paths are relative to the repository.

**Verdict: request changes, two short texts only (N1 and N2). The code can stay.** 0 STOP, 0 high, 2 medium, 6 low.

`src/rehearsal.py` did not change: same bytes in Git at both commits. The list of 31 is right.

## 1. Finding by finding

| # | Status | Difference from the fix of the review |
|---|---|---|
| H1 | Dealt with | None. G5, G6, G8 and "The two numbers" all changed |
| M1 | Dealt with | Text as proposed, but the reason given for 1-2 is not true as written (N2) |
| M2 | Dealt with | Text as proposed, but its list of examples is short (N3). 1-7 was added |
| M3 | Dealt with | None |
| M4 | Partly | Text as proposed. It leaves one case open: the other members of a stopped team (N1) |
| M5 | Dealt with | None |
| L1 to L4 | Dealt with | None that matters |
| L5 | Dealt with | Same checks, written with `type(...) is not int`. The lowest N accepted is too low (N4), and `later` is not checked (N5) |
| L6 | Dealt with | Commit check tested on a real temporary Git repository. Sizes, seed and weights tested too |
| L7 | Dealt with | Stricter than asked: a team also keeps the entries of its members, and nothing starts if any saved entry differs |
| L8 | Dealt with | Docstring and `.gitattributes` |
| L9 | Dealt with | `--queue` calls `rehearsal.queue` |

E7 also asks for the published advantage and the reduced one. They are not in the output. That is right: under G3 nobody has read them yet, so they go on the page of the idea later.

## 2. New findings

### N1 (medium). G3: the other members of a stopped team have no rule
Place: `experiments/phase-9-amendment-4.md`, G3, fourth point.

Why:
- The text says that the team is not run or formed again. It does not say whether the other members can run alone.
- B1 suggests no ("in one of the two, not in both"; the list does not change after the first run).
- The last point of G3 suggests yes: "the only published reason not to run an idea is that condition", and they did not meet it.
- Someone would have to decide this after reading results.

Replace the fourth point with:
> - The members of a team are read one by one, in the order of the list, just before its card. If a reading stops one, the rest are not read, the team is not run and is not formed again without it. Its other members do not run alone in this phase, because the list does not change (B1). The readings done count. The same holds if a member is lost in its data audit.

### N2 (medium). G5: the reason that keeps 1-2 is not true as written, and the header does not say that it helps an idea
Place: G5, third point, and the paragraph "Completed on 2026-12-28".

Why:
- G5 says that card 39 did not hold "single countries and single commodities". It held SPY (one country), VNQ (real estate of one country), IEF (bonds of one country) and GLD (one commodity).
- The distinction is still fair, because most of the 95 markets are others. The reason just has to be exact.
- The header says that the changes "only make a rule clearer or stricter". By the literal words of the first version, 1-2 would wait. Writing the reason that keeps it in is the only change that is easier than those words. The owner should see that when he confirms.

In G5, replace the sentence about 1-2 with:
> 1-2 is not here: most of its 95 markets are single countries and single commodities that card 39 did not hold, although it did hold four of that kind (SPY, VNQ, IEF and GLD) (filter, Q7: the same signal on other markets is not the same rule).

In the header, replace "The changes only make a rule clearer or stricter." with:
> The changes make a rule clearer or stricter, with one exception: by the literal words of the first version of G5, 1-2 would wait, and the reason why it stays is now written. If the owner prefers the literal reading, 1-2 waits and the list has 30.

### N3 (low). G8: other ideas of the group never leave their markets either
By their sheets, 5-8 holds every currency long or short. 1-8 adds three signs, so it is never out, and 1-9 contains it. In 5-1 to 5-4 and 4-7, a market can only be out in the exact middle of the ranking, and with an even number of markets none is. The text names only 5-5 and 5-9.

Replace "by a rule that only changes its size (6-9, 6-10, 6-11) or its side (5-5, 5-9)" with:
> by any rule of this group that never leaves its markets and only changes its size or its side (for example 6-9, 6-10 and 6-11, or 5-5, 5-8 and 5-9; the study looks at the 16)

### N4 (low). `MIN_N = 27` accepts the two most likely mistakes
Place: `scripts/run_rehearsals.py`, line 45.

- After G7 the counter is 27, so an idea alone has N = 29.
- The runner accepts 27. That is what comes out if the "+2" is forgotten, or if 2 is added to the old counter of 25.
- The comment is also wrong: the smallest N of OD1 is 26.
- The 27 came from the code in the earlier review. All ideas would share the mistake, so the order would hardly move, but the shares would come out slightly high.

Fix: `MIN_N = 29    # the counter after G7 of amendment 4 (27), plus the reading and the run`. Change the N = 26 case of `test_wrong_n_is_refused` to 28. The dated note of G7 in `experiments/trial-counter.md` still has to be written with the commit of the finalists.

### N5 (low). `later` is not checked as a whole number
`plan()` accepts `later = 155.5`, for an idea and for a team. The run then stops with a `TypeError` in the middle, maybe after hours of other ideas. No wrong figure is written. Add in `plan()`:
```python
if any(d["later"] is not None and type(d["later"]) is not int for d in settings["ideas"] + teams):
    raise rpm.RunRefused("later is a whole number or null")
```

### N6 (low). The mark "relative of card 39" is not given to all
The sheets of 2-4 and 6-10 also say "Relative of card 39". Replace "Both are marked" with "1-2, 2-4, 5-6 and 6-10 are marked". Neither one has to wait: 2-4 compares classes with each other, and 6-10 is one market with half of its signal from price.

### N7 (low). G3: an idea that waits can also be in the same study
1-1, 1-3 and 1-16 come from the paper of 1-2, and 6-13 from that of 6-12. The new point speaks only of "ideas of the list". R3, step 3 already counts an accidental look, but the mark is missing. Add at the end of that point:
> The same holds for an idea that waits: it adds 1 and is marked "not blind".

### N8 (low). Four gaps in the tests of `--queue` and of the runner
See section 4, below the table of planted errors.

## 3. Does anything new contradict the texts, or make something easier?
- **Contradictions:** none with protocol v2.1, the plan, the starting rules or amendments 1 to 3. H1 is solved in line with OD1 and section 5 of the plan.
- **Steps without a rule:** N1.
- **1-2 and 5-6:** see N2 for 1-2. For 5-6 the reason holds: its sheet says that it goes short and has data from 1962. It cannot run before the version of G8.
- **N of a team:** 2k + 1 agrees with R1, lock 4 and with section 4 of the plan. A team of 4 adds 5, plus 4 readings, so 9. With the counter at 27 that is N = 36. An idea alone has 29. Both are above the smallest N of OD1 (30 and 26).
- **Easier than before?** Against the first version of this amendment, only the point about 1-2. The lower N compared with E4 was already in the first version, and it affects only the queue, not the grade of a card.
- **Figures of "The two numbers":** right. 1 - 0.951^15 = 52.9 % and 1 - 0.951^31 = 78.9 %.

## 4. Does the code do what it says?
Yes. I also ran the whole path with invented data (root seed 1, 4,000 worlds to find and 2,000 to count): two ideas and a team, then `--queue`. The order, the 50 %, today's grade, "not possible" and the count of the signal "Search" came out right.

- **`--queue` with a missing output:** refused, and nothing is written.
- **Order:** it comes from `rehearsal.queue`.
- **"Reaches 50 %":** uses the share without rounding, and the docstring says so. So 49.99 % ties with 50 % in the order but does not "reach" it. The texts do not settle this, and the choice is the strict one.
- **Teams:** they enter the queue and are left out of the count of "Search". This is right, because R4 speaks of ideas.
- **Commit:** `--queue` does not ask for a clean tree or a commit. That is acceptable, because it computes nothing new and compares the saved settings.

**Planted errors: 36 in a temporary copy.** One turned out to change nothing, so 35 count: **28 caught, 7 not caught.**

| Not caught | Does it matter? |
|---|---|
| `MIN_N` of 28 and not 27 | See N4 |
| A team adds k + 3 and not 2k + 1 (the same with k = 2) | Yes: the test has only a team of 2 |
| Today's grade is taken from the first value of the grid and not from 0.20 | Yes: the test uses the same figure for all the values |
| `queue.md` shows today's grade in the column of the open door | Yes: the test reads only the row "not possible" |
| The saved root seed is wrong | Little: only the record would be wrong |
| The number inside an output is not compared | No: only with a file changed by hand |
| The queue accepts an empty list | No: `plan()` already refuses it |

Fix of N8:
- In `test_wrong_n_is_refused`, add a team of 4 with N = 30 - 2 + 9 = 37 that is accepted, and with 35 that is refused.
- In the fixture `runner`, make `today` change with the value of the grid, for example `round(g + 0.05, 2)`. It then gives 0.25 at 0.20.
- In `test_queue_mode`, also check `"| 2 | 101 | t | 225 | 33 | 50.00 % | 25.00 % | yes |" in text`.
- In `test_an_output_keeps_its_settings...`, check `one["root_seed"] == rh.ROOT_SEED`.

## 5. The list of G6
I rebuilt it with a script from the reasons in section 2 of the draft: I took out the missing advantage (G1), let through data (G4) and shorts or debt (G8), and removed the ideas of G5.

**It gives the same 31: 6, 9 and 16, with the same names in each group.** No idea that lacks only those things was left out. From the rules in their sheets, none of the 31 decides on fixed dates fewer than twelve times a year, so H1 is applied to all alike. The one that depends on a judgement is 1-2 (N2).

## 6. What looks good
- The new texts are the ones the review gave, with no unannounced change.
- The new tests for the commit, the sizes, the weights and the saved settings do catch their errors.
- No secrets, data files or local paths in the new changes. `scripts/check_seals.py`: 115 entries, 0 problems.
- `tests/test_rehearsal.py`: 34 passed in my copy.

## 7. What I could not check
- I did not run the full test suite, as asked, nor the full runner, nor `--smoke`, and I never used root seed 20261229.
- I read the sheets of the 31 ideas and of those in G5, not the studies. The sheet of 1-2 does not list its 95 markets, so I cannot say how many of them card 39 also held.
- For the ideas that wait for other reasons, I used the reasons of the draft and did not judge them again.
- The dated note of G7 and the commit of the finalists do not exist yet.
- What the owner knew about each idea rests on his word.
- I am a language model and may remember published studies. I used none of that and wrote no result.
