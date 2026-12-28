# Phase 9, M1: design of the team study (synthetic data only)

Status: fixed on 2026-12-27, before its run, and completed the same day after its review (`review-phase-9-m1-design-f9.md`), which changed no calculation. It follows section 4 of `phase-9-plan.md`, R1 of `phase-9-starting-rules.md` and `phase-9-amendment-1.md`.
The study adds **0 trials** (protocol 5.1): it loads no real price, gives no verdict on any strategy and is not evidence of an edge. It re-grades no card.
Code: `src/team_bar.py`; runner: `scripts/run_team_bar.py`; tests: `tests/test_team_bar.py`.

## Question

Can a team be graded as one hypothesis without letting through teams that have no skill? And how much would a more open door, only for practice, let in of each?

## T1. Markets

Monthly returns in excess of cash. 225 graded months (18.75 years, "19") and 360 (30 years), after 12 of warm-up. One market per member, 18 % of
volatility a year, all with the same mean Sharpe ratio. Correlation 0, 0.2, 0.5 and 0.8. Three kinds of noise:

- **normal**;
- **fat:** Student t with 4 degrees of freedom, scaled to the same variance, with one common draw per month, so extreme months are extreme for all;
- **crisis:** each calm month a crisis starts with probability 1/72. It lasts 6 months, in which every market has a mean of -6 % a month, 1.5 times the
  volatility and a correlation of 0.8. Calm months earn what keeps the long-run mean. **This is the world of crises that section 5 of the plan asks for (R2).**

Returns below -99 % are set to -99 %. All these numbers are ASSUMED.

## T2. Members

Each member trades its own market: every month it holds it or stays in cash. A team gives 1/4 to each; a strategy graded alone is one member.

- **Without skill:** `slow` changes at random with probability 0.10 a month; `fast`, 1/3; `mostly` is held 80 % of the time; `trend` holds if the last 12 months
  add up to more than 0; `dip`, if the last 3 add up to less than 0. The last two read past prices, which say nothing about the future in the worlds
  where they are used. They are not used in the crisis worlds, where the past does say something.
- **Teams without skill:** four `slow`; and one of different kinds: `trend`, `dip`, `fast` and `mostly` (in crisis: `slow`, `fast` and two `mostly`).
- **Good:** its market alternates good and bad seasons and the member knows which one it is. In a team the season changes with probability 0.10 a month and moves the yearly
  Sharpe ratio by 0.317; alone, 0.20 and 0.365. Both give about 0.40 net of costs with normal or fat noise, and 0.37
  with crises, on markets of 0.3.
- **Padding:** teams with 4, 3, 2 and 1 good members, the rest `slow`.

Costs: 0.34 % of every change of weight, first purchase included (PF5). Drift of weights inside a month and monthly rebalancing are ignored.

## T3. Conditions of every candidate

Those of PF8 and PF9, on monthly returns: 30 months with a change; Sharpe ratio above that of the basket always held; above 0 with costs x 2; mean above 0
without the best block of 12 months; DSR with V (b); percentile against the shifts in a circle, 12 to T - 13 months; and the later window (last 155 months of 225, 248 of 360).
N = 30, 34, 40, 60 and 80 for a team; the same and 26 for a strategy alone.

## T4. Candidates

- **Strict door:** DSR >= 0.80, 0.90 or 0.95, with percentile >= 90, 92.5, 95 or 97.5. All with the later window. The first one is the grade of today.
- **Open door:** DSR >= 0.50, 0.65 or 0.80, with percentile >= 80, 90 or 95, with and without the condition of the later window.

## T5. Size and seeds

20,000 worlds for each of 620 cases: means of 0, 0.3, 0.45, 0.6, 0.75, 0.9 and 1.2 without skill, and 0.3 with skill. Root seed 20261228; each block of 1,000 worlds has its own
stream, `SeedSequence([root, case, block])`. Smoke runs use root seed 1 and are never reported.

## T6. Choice of the strict door (teams)

1. It stays if the upper end of the 95 % interval (Wilson) of its false passes is **5 % or less in every world without skill, at both lengths and at every N**.
2. Of those, the one that recognizes most teams of 4 good members (19 years, normal noise, correlation 0.2, N = 34).
3. Less than 1 point apart is a tie, and a tie goes to the most demanding: DSR first, then percentile.
4. **If none stays, there is no door for a team.** The door for a single strategy does not change in any case.

## T7. Choice of the open door (practice; alone or in a team)

1. It stays if that upper end is **10 % or less**, for teams and for strategies alone.
2. Of those, the one with the largest difference between the good strategies that it recognizes alone (19 years, N = 30) and its worst rate of false passes.
3. The same rule for ties, and then the one with the later window. If none stays, there is no open door.
4. The open door adds to the other grades and never takes anything from them: what passes today's grade alone, or the strict door in a team, may also go to paper.

The 10 % is a judgement of the owner, not a measurement. Neither choice is in force until the owner approves it and a protocol version defines it.

## T8. What is reported

For every candidate, **its two numbers**: how many without skill it lets through, and how many good ones it recognizes. Padding, N, correlation, noise and length. Tables only.
`tables.md` shows N, correlation and noise for 19 years, for today's grade and the chosen doors; the rest is in `results.json`.
Padding does not choose anything here. In a real team card the contribution of each member will be reported (R1, lock 4) and will not decide *[owner]*. Section 4 of the plan asked what rule would show
padding: none does; one was discarded, see T9.

## T9. What the author had already seen

- **Two rehearsals of 2026-12-27, outside the repository** (N = 23, normal noise, 10,000 worlds): a team of 4 good was recognized 54.8 % of the time, one good strategy alone 11.6 %, a team of
  2 good and 2 of padding 17.2 %; the worst rate of false passes was 5.04 % in one and 5.18 % in the other.
- **A pilot of this design, with this code,** root seed 1 and 4,000 worlds per case, before this text. Today's grade let through 6.2 % of the teams without skill in the worst case, and DSR >= 0.80 with
  percentile >= 95, 4.2 %, recognizing 51 % of the good teams in both cases.
- **Two things changed after the pilot.** The good strategy graded alone had about 22 changes in 19 years, below the minimum of 30, so nothing could be measured: it now changes season twice as often. And
  point 2 of T7 was "the one that recognizes most": it now subtracts the false passes, because in the pilot 2 points more of good ones cost 4 more of bad ones. **This change can decide the open door:** in the pilot, "recognizes most" pointed to DSR >= 0.50 with percentile >= 90 and no later window, if
  its upper end stays below 10 % with 20,000 worlds; the new rule points to percentile >= 95. T6 did not change.
- A rule against padding ("removing any member must not improve the team") was discarded before this design: in a quick count, teams of 4 good members would have passed 33 % of the time instead of 71 %.
- The rehearsals, the pilot and that count left no output in the repository: their figures, and the order of the changes, rest on the word of the author. The reviewer repeated the 19-year cases of the pilot and got the same figures.

## Limits

Monthly data, not daily; members of equal weight and value; each one times a single market; correlation between markets and not between strategies; a skill that never fades; invented crises.
Monthly rules, long or in cash, with N of 26 or more: M3 says whether the open door covers anything else.
"Every world" means every world of this list.
