# Review: Phase 9 M1, team study (`feat/phase-9-m1-team-bar`, HEAD 48ebb6f21c3b157fa4f791908d55d5d520e256ff)

Paths are relative to the repository. Everything was run with invented data in a temporary copy; `git status` of the repository is still clean.

## Result in short

- **STOP: none.** I found no wrong number, no use of the future and no real data.
- **Medium: 6.**
  - Three are rules of the amendment or the design that leave a gap: M1, M3 and M4.
  - One is a disclosure about the pilot: M2.
  - One is about the filter: M5.
  - One is about the tests, which missed 17 of 32 planted errors: M6. The code itself is right at those 17 places.
- **Low: 8.**

## Blocking issues (settle before the run or the merge)

### M1. The open door can refuse a strategy that today's grade accepts
- **Where:** `experiments/phase-9-m1-design.md`, T4 and T7; `experiments/phase-9-amendment-1.md`, A1 and A4.
- **Problem:** a strategy alone gets "indications" with percentile >= 90. In my partial repeat of the pilot, T7 chooses the open door DSR >= 0.50 with percentile >= 95. A strategy with DSR 0.85 and percentile 92 would be "indications" and would still fail the open door. A4 says that paper starts with a candidate that passes the open door, so the better label could not go to paper.
- **Also:** if T7 chooses (0.80, 95, yes), the "open" door is stricter than today's grade. The text does not say what happens then.
- **Would it change something?** Yes, a rule. No number of the study changes.
- **Proposed text (A4):** "Paper starts with a candidate that passes the open door, or that has the label 'indications' or 'pass' (or passes the strict door of a team)."
- **Proposed text (T7, new point 4):** "The open door adds to the other grades and never takes anything from them: what passes today's grade alone, or the strict door in a team, may also go to paper."

### M2. The change of T7 after the pilot probably decides the open door, and the text does not say so
- **Where:** `experiments/phase-9-m1-design.md`, T9, third point.
- **Problem:** the change is disclosed, but not its effect.
- **Measured** (root seed 1, 4,000 worlds, 19-year cases only):

| Candidate | Good alone | Worst false rate |
|---|---|---|
| DSR >= 0.50, percentile >= 90, no later window | 30.9 % | 9.35 % |
| DSR >= 0.50, percentile >= 95, no later window | 28.6 % | 5.75 % |

- With 4,000 worlds the first one is out, because its upper end is 10.29 %. With 20,000 worlds and the same rate, its upper end would be about 9.8 % (estimated), so it would qualify. The old rule would then choose the first one, and the new rule chooses the second.
- **Would it change something?** Yes, probably the choice of the open door. The new rule is the more prudent of the two, so I do not object to it.
- **Proposed text (T9):** "This change can decide the open door: in the pilot, 'recognizes most' pointed to DSR >= 0.50 with percentile >= 90 and no later window, if its upper end stays below 10 % with 20,000 worlds; the new rule points to percentile >= 95."

### M3. The amendment does not say whether paper and real data stay closed for all of Phase 9
- **Where:** `experiments/phase-9-amendment-1.md`, A1, third and fourth points, and line 4.
- **Problem:** D1 of the plan says "None in this phase" for real data. A1 says "Until then [M3] nothing is graded with the open door, and there is no paper". Line 4 says that the amendment wins where the texts differ. Read together, grading and paper could start right after M3, inside Phase 9.
- **Would it change something?** Yes, a rule. Nothing opens before M3.
- **Proposed text:** "D1 of the plan does not change: no real data and no paper in Phase 9, also after M3. The open door is used from the next phase on, with its plan and the yes of `CLAUDE.md`."

### M4. The rule for real money cannot be checked, and the kill switch is missing
- **Where:** `experiments/phase-9-amendment-1.md`, A1, second point.
- **Problem:** the limits decide something, but "the amounts are in the notes of the owner", outside the repository. Lab rule 8 and the Security section of `CLAUDE.md` also ask for a maximum drawdown and a kill switch, and A1 names neither.
- **Would it change something?** Yes, a rule. It is not urgent for the run, because nothing is in force until M3.
- **Proposed text:** "M3 writes in the repository, before any paper, the total limit, the limit per strategy, the maximum drawdown and the kill switch, as amounts or as shares of the total. Without them there is no real money. Lab rules 7 and 8 stay as they are."

### M5. "That question is reviewed" and "what would bring it back" have no procedure
- **Where:** `experiments/phase-9-amendment-1.md`, A2.
- **Problem:** the text does not say who reviews the question, when, what can change, or whether ideas already filtered are judged again. Section 6 of the plan fixes the questions before the search and closes the list with the commit of the finalists. An idea that comes back later would go against that.
- **Would it change something?** Yes, a rule: which ideas become finalists.
- **Proposed text:** "The second helper and the review of a question finish before the commit of the finalists, and before any result is read. If a question changes, that is a dated note, and every idea stopped by it is judged again with the new text. After that commit, a filtered idea can only come back in another search. The owner says whether he already knew the result of an idea on which he decides."

### M6. The tests miss more than half of the planted errors
- **Where:** `tests/test_team_bar.py`.
- **Measured:** I planted 32 errors, one at a time. 15 were caught and 17 were missed.
- **Caught:**
  - look-ahead of one month, halved cost, wrong kurtosis, shifts from 1;
  - later window of 19 years, crisis correlation, strict limit, reversed ties;
  - minimum of changes, costs x 1, best block, cost of the basket;
  - point estimate instead of upper end, wrong Sharpe ratio of the good strategy, wrong N.
- **Missed:**
  - Worlds: "fat" worlds that are really normal; one fat draw per member; 10 degrees of freedom; crises twice as often.
  - Members: padding members that have skill; `slow` with 0.30; `mostly` held 50 % of the time; `trend` with 6 months; `dip` buying strength.
  - Choice: worst case that skips the crisis worlds, skips the 30 years, or looks at only one N; strict choice read at N = 80 or from the team with 1 good member; open limit of 15 %.
  - Others: later window of 30 years; the same random stream in every block.
- **Would it change something?** Not today: I checked those 17 places and the code is right. But `CLAUDE.md` says that a test is only trusted after it catches planted errors, and any of these would change numbers or the choice in silence.
- **Proposed code.** These 6 tests pass on the current code in about 6 seconds and catch the 17 that were missed. With the present ones, all 32 are caught.

```python
def test_constants_are_those_of_the_design():
    assert (tb.CRISIS_START, tb.CRISIS_MONTHS, tb.CRISIS_DRIFT, tb.CRISIS_VOL, tb.CRISIS_RHO) == (1 / 72, 6, -0.06, 1.5, 0.8)
    assert (tb.T_DOF, tb.LATER, tb.STRICT_LIMIT, tb.OPEN_LIMIT) == (4, {225: 155, 360: 248}, 0.05, 0.10)
    assert tb.SWITCH == {"slow": (0.10, 0.10), "fast": (1 / 3, 1 / 3), "mostly": (0.10, 0.40)}


def test_fat_noise_is_t4_and_common():
    c = dict(years=19, noise="fat", mean=0.0, rho=0.0, members=("slow",) * 2, good=0, skill=False)
    e = np.abs(tb.draw(c, np.random.default_rng(3), 8000)[0]) > 4 * tb.VOL
    assert e.mean() == pytest.approx(0.00481, rel=0.15)           # 2 P(t4 > 4 sqrt 2); a normal gives 0.00006
    assert e[:, :, 1][e[:, :, 0]].mean() > 0.10                   # extreme together; 0.005 with a draw of its own


def test_price_rules_by_hand():
    c = dict(years=19, noise="normal", mean=0.3, rho=0.0, members=("trend", "dip"), good=0, skill=False)
    r, p = tb.draw(c, np.random.default_rng(4), 20)
    for m in range(12, 225):
        assert (p[:, m, 0] == (r[:, m - 12:m, 0].sum(axis=1) > 0)).all()
        assert (p[:, m, 1] == (r[:, m - 3:m, 1].sum(axis=1) < 0)).all()


def test_padding_has_no_skill():
    c = dict(years=19, noise="normal", mean=0.3, rho=0.0, members=("good", "slow", "slow", "slow"), good=1, skill=True)
    r, p = tb.draw(c, np.random.default_rng(5), 4000)
    gap = [r[:, :, i][p[:, :, i]].mean() - r[:, :, i][~p[:, :, i]].mean() for i in range(4)]
    se = 2 * tb.VOL / np.sqrt(4000 * 225)
    assert gap[0] > 20 * se and max(abs(g) for g in gap[1:]) < 5 * se


def test_choice_reads_every_world_and_the_right_row():
    rows = [{**c, "index": i, "n_worlds": 1000, "count": [[0] * len(tb.TRIALS[len(c["members"])]) for _ in tb.CANDIDATES]}
            for i, c in enumerate(tb.cells())]
    for row in rows:
        k = len(row["members"])
        for n in range(len(tb.TRIALS[k])):
            row["count"][0][n] = 9
            if not row["skill"]:
                got = tb.worst_false(rows, tb.CANDIDATES[0], k)
                assert (got["index"], got["n_trials"]) == (row["index"], tb.TRIALS[k][n])
            row["count"][0][n] = 0
    best = (0.95, 90.0, True)                                     # only the reference row and N make this one win
    ref = next(x for x in rows if x["good"] == 4 and x["years"] == 19 and x["noise"] == "normal" and x["rho"] == 0.2)
    ref["count"][tb.CANDIDATES.index(best)][tb.TRIALS[4].index(34)] = 500
    assert tb.choose(rows)["strict"] == best


def test_blocks_have_their_own_stream():
    one, two = tb.run_cell(40, 100, root=1, block=100), tb.run_cell(40, 200, root=1, block=100)
    assert two["sharpe"] != pytest.approx(one["sharpe"], abs=1e-12)
```

## Low (can wait)

- **L1. "Both give about 0.40 net of costs" was only tested with normal noise** (design, T2; `src/team_bar.py`, line 33). I measured 0.39 to 0.40 with normal noise, 0.41 with fat tails and **0.37 in the crisis worlds**. The choices use normal noise, so none changes. Text: "about 0.40 with normal or fat noise and 0.37 with crises".
- **L2. T8 is ambiguous about padding.** "The contribution of each member is reported" sounds like an output of this study, and the code gives no contribution. Text: "in a real team card, the contribution of each member will be reported (R1, lock 4) and will not decide". Section 4 of the plan asked "what rule would show it"; say plainly that the answer is "none; one was discarded, see T9".
- **L3. `tables.md` does not show everything T8 lists.** The effect of N, correlation and noise is shown only for 19 years and only for today's grade and the chosen doors. The rest is only in `results.json`. Say so in T8.
- **L4. The tie of the later window is not written in T7.** The code prefers the candidate with it (`src/team_bar.py`, line 256). Text for T7, point 3: "then the one with the later window".
- **L5. The study starts at N = 26 alone and 30 in a team, but other counters are lower** (carry, ETH). In a small check at N = 5 and 16, the highest false rate alone at DSR >= 0.50 was 7.9 % (percentile 90) and 4.6 % (percentile 95), so the 10 % limit held there. Add to Limits: "monthly rules, long or in cash, with N of 26 or more; M3 says whether the open door covers anything else".
- **L6. R1 and the 10 %.** R1 says that the 5 % holds "in every world without skill". Add to A1: "the 5 % of R1 is for the strict door; the open one has its own limit".
- **L7. The amendment and the design are not in `experiments/sealed-files.json`,** although the amendment overrides two files that are. The owner may want to add them.
- **L8. The pilot and the two rehearsals leave no output in the repository.** "T6 did not change" and the figures of the rehearsals rest on the word of the author. Say so in T9.

## Your questions

**Does the code do what the design says?** Yes, T1 to T8, except for the wording in L1 to L4.
- **DSR line, percentile, costs, later window and the other conditions:** I wrote a separate, slow grade from the text and `src/metrics.py`. It made **51,520 comparisons with 4,521 passes and 0 differences**, in 23 cases, at N = 30 and 80.
- **Worlds:**
  - The rate of extreme months in the fat worlds is 0.00479, against 0.00481 in theory, and they come together.
  - Crises start with probability 0.01382 per calm month, against 0.01389. Their share is right from the first graded month.
- **Choice of both doors:** I planted a worst case in each world without skill and each N (2,772 places), and `worst_false` found all of them. Limits, value and ties follow T6 and T7.
- **Runner:** with 20 worlds per case it writes its three files, and it refuses a second start. `--smoke` took 48 s and estimates 81 minutes at most for the full run. That is over 10 minutes, but it is invented data, so `CLAUDE.md` allows it.

**Does any member without skill see its own month, or have skill by construction?** No. `trend` and `dip` use only earlier months, and in those worlds the months are independent. `slow`, `fast` and `mostly` are drawn apart from the returns, also when they are padding. The good ones know their season, as the text says. Their only deviation is L1.

**Do the worlds cover R1?** Yes: markets that pay well (up to 1.2), crises together, fat tails, different kinds and padding. All markets of a team have the same mean, and the text says so. I also tried teams that are not in the list: four `mostly`, and one `mostly` with three always held. With DSR >= 0.80 and percentile >= 95 the highest upper end among them was 4.58 %, below the 4.65 % of four `slow`. That choice does not seem to depend on the list.

**Were the rules fixed before the run?** Yes, and the text says what changed after the pilot, except for M2. After the result only the approval of the owner is left; there is nothing to tune. The author already knows the probable answer from the pilot, and T9 gives those figures.

**Does it open real data, paper or money before M3?** No. After M3 it is not clear (M3).

**Does it contradict the protocol?** No. The conflict of paper with section 10, rule 8, is real, and A1 leaves it to M3 openly. The 0 trials of M1 follow 5.1, and the +1 of M3 follows 5.5.

**Does any sentence claim something not measured?** Only L1. My partial repeat of the pilot agrees with T9: 6.22 % and 4.13 % of false passes (T9 says 6.2 % and 4.2 %), and 51.1 % and 50.7 % of good teams. "About 22 changes" is also right (22.9).

## What looks good

- Look-ahead, leakage, costs and seeds are clean, and `sharpe` and the DSR agree with `src/metrics.py`.
- The limits use the upper end of the interval, in every world and at every N, as R1 asks.
- "None qualifies" is a possible and written result for both doors.
- The runner asks for the exact commit and a clean tree, and no secret or data file is committed. The seal check gives 109 entries and 0 problems.

## What I could not check

- The full study, and the 30-year cases of the pilot. I ran 286 of the 620 cases, all of 19 years, with the pilot seed.
- The two earlier rehearsals, the "33 % instead of 71 %" of the discarded rule, and the notes of the owner.
- The whole test suite: I only ran `tests/test_team_bar.py` (32 passed).

**Verdict:** request changes. They are short texts and 6 tests; the calculation does not change.

ready after changes
