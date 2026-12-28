# Review: Phase 9 amendment 4 and the code of the rehearsals

Reviewed at `b3327893f9ba2539d23e41fda90cfa967f276678`. Invented data only, root seed 1 or my own seeds. No repository file was changed. Paths are relative to the repository.

**Verdict: request changes.** 0 STOP, 1 high, 5 medium, 9 low.
- **The code can stay.** I found no difference that changes a number.
- **The amendment needs text changes before the commit of the finalists.** H1 changes the list from 33 to 31.

## 1. Blocking (high and medium)

### H1 (high). G5, second point: reading 2-5 and 4-5 as "once a month" changes the protocol
Place: `experiments/phase-9-amendment-4.md`, G5 and G6.

Why:
- **OD1** covers "rules that decide once a month" and adds "Another kind of rule needs its own measurement and a later version". By their own sheets, 2-5 and 4-5 decide twice a year. The protocol wins over the amendment.
- **The plan, section 5,** says that baskets that do not trade once a month have no grade today.
- **PF4** returns the account to its target weights at each monthly open. Rule 2-5 holds its countries untouched until the next date. Grading it by PF4 would run a different rule.
- **For 4-5 the random timing test (PF7) does not work well.** The table of weights repeats every 12 months, so a shift of 12, 24, 36... months gives almost the same account. About 1 shift in 12 is a near copy, and only the place of the costs breaks the tie.

I measured this with an invented calendar rule that has real skill (400 worlds for each row):

| Months of history | Advantage over the basket | Worlds with percentile >= 95 |
|---|---|---|
| 288 | about 0.64 | 64 % |
| 300 | about 0.64 | 57 % |
| 293 | about 0.64 | 100 % |
| 288 | about 1.3 | 66 % |
| 300 | about 1.3 | 55 % |

So the grade would depend on whether the number of months is a multiple of 12. The rehearsal cannot show this, because its seasons are random.

**In favour of 2-5:** an invented twice-a-year rule without skill, on 20 markets, passed the open door 1.3 to 5.2 % of the time (4,000 worlds per case). Its false passes are not alarming. That is a reason to measure it properly, not to call it a reading.

Fix in G5, replace the second point with:
> - A rule that decides on fixed dates, fewer than twelve a year, is not covered by OD1 ("rules that decide once a month"). **2-5 and 4-5** wait for "no grade". What would bring them back: a measurement with invented data and a later protocol version, which also says how random timing is done for a rule that repeats every year.

Fix in G6:
- Title: "The list of finalists: 31".
- "**Without a known lack of data (6):** 2-1, 2-2, 2-3, 2-4, 2-7, 6-12."
- Take 4-5 out of the sentence about what the owner knew.
- "3-3 is the duplicate of 2-5, and both wait."

Fix in G8: "The other 15 do not wait for them."

Fix in "The two numbers": 15 ideas, about 53 %; 31 ideas, about 79 %.

### M1 (medium). G5, third point, is not applied alike to 1-2
G5 makes 1-1, 1-3 and 10-3 wait because they hold "the same kinds of market as card 39, with a trend signal of similar length and the funds of the same years". By its sheet, 1-2 holds the same five kinds of market with the same signal as 1-1 ("It is sheet 1-1 on finer markets"). By the words of G5 it would wait too, yet G6 lists it. There is a fair difference (countries and single commodities, not the same broad funds), but it is not written. The same doubt touches 5-6, a trend rule on U.S. bonds, a market that card 39 held.

Fix, replace the first sentence of the third point with:
> - **1-1, 1-3 and 10-3** hold, one broad fund for each class, the same broad markets as card 39, each one by its own trend, with a signal of similar length and the funds of the same years. 1-2 is not here: it holds single countries and single commodities, which card 39 did not hold (filter, Q7: the same signal on other markets is not the same rule). 5-6 is not here: it also goes short and has history from 1962. Both are marked "relative of card 39".

If the owner prefers the literal reading, 1-2 waits and the list has 30.

### M2 (medium). G5, first point, also hits 6-9, 6-10 and 6-11
G5 says that a rule that by its own text never leaves its markets cannot be graded and waits. The sheets of 6-9, 6-10 and 6-11 keep the weight between 50 and 150 %. They never leave, and resizes do not count (PF8). They are in G6 with no word about it. 5-5 and 5-9 are always in, on one side or the other. Without a rule, the study of G8 can end with a grade that three of its 16 ideas can never meet.

Fix, add to G8, first point:
> The study also says how PF8 is met by a rule that only changes its size (6-9, 6-10, 6-11) or its side (5-5, 5-9). Until then they are finalists by G8 and not by an exception to G5. If that version gives them no way to be graded, they wait for "no grade".

1-7 is missing from the list of G5: it never leaves its two markets either. It waits in any case. Add it there.

### M3 (medium). G2 does not say the N of a team
"Its reading and its run" is written for one idea. R1 (lock 4) and section 4 of the plan make a team of 4 with contributions shown add 5, plus the readings of its members. N moves the queue: with an advantage of 0.20, going from N 29 to 45 took the share recognized from 59.4 to 55.8 % (one market, 393 months) and from 61.9 to 57.8 % (ten markets, 320 months). It is also not said which advantage is used for "reaches 50 %" and for the signal "Search" of R4.

Fix, replace the second point of G2 with:
> - N is the counter at the commit of the finalists plus what the card adds. An idea alone adds 2: its reading and its run. A team of k members adds 2k + 1: k readings, 1 for the team and k for the contributions shown (R1, lock 4). The same counter is used for all, whatever their place in the queue. A tie is settled as in A6.
> - "Reaches 50 %" on the page of an idea, and the signal "Search" of R4, are read at the same 0.20.

### M4 (medium). G3 leaves two cases without a rule
1. **A team member whose reading gives an advantage of zero or less.** Teams are named before the readings, and the list does not change after the first run. It is not said whether the team runs without that member.
2. **One study with several finalists.** 1-2, 1-4, 1-5 and 1-15 come from one paper; 2-2 and 2-4 from another; 2-6 and 2-7 from another; 6-1 to 6-4 from another. Reading the first one can show the results of the others before their turn. "One card at a time" is not true for them.

Fix, add to G3:
> - If the reading of a member of a team stops that member, the team is not run and is not formed again without it. The readings count.
> - If a study has several ideas of the list, the reader opens only the tables of the idea whose turn it is. If the result of another one is seen, it adds 1 at that moment, once, and that idea is marked "read before its turn". Its place and its rule do not change, and the condition of zero or less is applied when its turn comes.
> - After a reading, the only published reason not to run an idea is that condition. If the owner decides not to run it for another reason, it is written, and the idea does not come back in this phase.

### M5 (medium). G8: the second sealed list is chosen after seeing results of the first group
The list for shorts and debt is written "after that version". By then, cards of the first group may have run on the same markets and years (stocks, bonds, currencies, commodities). The owner could choose which of the 16 enter after seeing those results. B1 forbids this for the first list.

Fix, add to G8, third point:
> All the ideas of this group that then have data and a grade enter its list, unless the owner has left one out in writing, with a reason taken from its sheet, before the first reading or run of the first group. The order is that of their rehearsal, with the settings of that version. Its teams, if any, are also named before that first reading. The version for this group does not change the grade, the list or the order of the first group; it only adds its trial.

## 2. Non-blocking (low)

- **L1. G8, "An idea of this group that passes can be run on history".** "Passes" comes before the run, so the order is unclear. Replace with: "With a grade in the protocol, an idea of this group can be run on history, with its card and its yes. If it is fit and that version allows it, it can go to paper."
- **L2. G4, fewer markets.** The number of markets is written with the list but may fall after the inventory. Add: "The rehearsal uses the markets that are left. The first number stays written next to it."
- **L3. G4, "price, and licence", then "No price ... is opened".** Say "what the data cost, and licence".
- **L4. The note of the rehearsals has old text.** E4 (N after all finalists were read), E5 (value of each member; amount for a difference of 0) and E7 (value used) no longer hold. G2 wins, but does not name them. Add to G2: "This replaces the N of E4, the value of each member of E5 and the value used of E7."
- **L5. `scripts/run_rehearsals.py`, `plan()`, does not check the numbers.** I gave it N = 0, a team with N = 1, two ideas with different N, 225.5 months and a gap in the numbers (1 and 57). It accepted all of them. A wrong N would move one idea in the queue in silence. Add inside `plan()`:
  ```python
  whole = lambda x: isinstance(x, int) and not isinstance(x, bool)
  if any(not whole(d[k]) for d in settings["ideas"] + teams for k in ("number", "months", "n_trials")):
      raise rpm.RunRefused("number, months and n_trials are whole numbers")
  if min(d["n_trials"] for d in settings["ideas"]) < 27 or len({d["n_trials"] for d in settings["ideas"]}) != 1:
      raise rpm.RunRefused("every idea has the same N, 27 or more (G2)")
  if any(t["n_trials"] != settings["ideas"][0]["n_trials"] - 2 + 2 * len(t["members"]) + 1 for t in teams):
      raise rpm.RunRefused("a team of k adds 2k + 1 (G2)")
  ```
  The last check assumes the text of M3.
- **L6. The runner tests replace the commit check and do not look at the sizes** (planted errors 7 and 8 below). Add a test that a dirty tree or another hash gives `RunRefused` with no file written, and one that checks the arguments that reach `rehearse_idea`.
- **L7. An output keeps only number, months and N.** Markets, weights, later window and shares can only be found through the commit. If the settings change later, the runner says "already rehearsed" and keeps the old figures. Save the entry of the settings in the JSON, and refuse if a saved entry is different.
- **L8. After a cut, the next start is refused** until the finished files are committed, because the tree is not clean. This is safe, but not written in the docstring. The output folder is also missing from `.gitattributes`. Add `experiments/phase-9-m5-rehearsals/** -text`.
- **L9. No script calls `queue()`,** and E7's "reaches 50 %" is not in the output. Whoever writes the queue must call that function and not sort by hand.

## 3. Answers to the nine questions

**1. Contradictions, or steps without a rule.** One contradiction with the protocol: H1. Steps without a rule: M2, M3, M4 and M5. The rest agrees with sections 5, 13 and 14. The arithmetic of 57 % and 81 % is right.

**2. G5.**
- First point: a correct reading of PF8, but its list is not complete (M2 and 1-7).
- Second point: a change of the protocol (H1).
- Third point: not a reading of PF8 or OD1. It is a new reason to wait, stricter than Q7. The owner may decide it, but it needs a clear criterion (M1).
- Fourth point (6-13): rests on general knowledge about a signal, not on a result. Acceptable, and it is declared. 6-12 is on the edge (about 31 months with a change, 30 needed); say so in the list.

**3. Can a result reach whoever chooses?** Not before the commit, by these texts. After it, there are three doors: several ideas in one paper (M4), not giving the yes after a reading (M4), and the second list (M5).

**4. The list of G6.** I rebuilt it from the reasons in sections 2 and 6 of the draft, taking out the missing advantage. With G5 as written I get the same 33: 8, 9 and 16. No idea that lacks only those things was left out. The differences are H1 (31) and, by its literal words, M1 (30).

**5. What is lost with G2 and G3, and G8.**
- **G2** loses the only information about how good each idea looked. The queue now measures how easy the history is to grade. An idea with a small published advantage can go before one with a large one. With 0.05 the door recognizes about 24 % and with 0.40 about 85 to 89 %; both now get the 0.20 figure. It gains equal treatment, and no published figure moves the order.
- **G3** loses the early discard of ideas with an advantage of zero or less, so rehearsals may be spent on them. The first cards also carry a smaller N than under the old rule. With 15 more readings the difference is about 2 to 4 points of recognition.
- **G8:** I found no way for an idea with shorts or debt to reach a run, paper or money without a grade. No run before the version, paper only if that version allows it, and OD6 keeps money closed. L1 makes the wording safer.

**6. Code against the texts, point by point.**
- **E2** (table, correlations, tails, crisis in proportion, first month, floor): agrees.
- **E3** (seasons, chances of 0.20 and 0.10, separate worlds, tolerance, costs, base weights): agrees.
- **E4** (both grades, smallest N, percentile 95 for a team, later window): agrees.
- **E5:** agrees, except the value of each member, replaced by G2.
- **E6** (sizes, seeds, blocks, teams from 101, order): agrees.
- **E7:** partly. The page has to add the published advantage, the reduced one and "reaches 50 %".
- **N3:** done by hand; the runner has no special mode. **N4:** the code accepts currencies and bonds, and refuses coins. **N5:** agrees. **G2:** 0.20 for all, agrees.

**7. Independent calculation.** My own code, world by world and month by month.

| What | Difference |
|---|---|
| Costs and basket, same worlds | 4e-19 at most |
| Percentile, same worlds | 0 |
| Both grades and "only changes", 1,200 worlds (one market; three with unequal weights; team with a shared market) | 0 mismatches |
| Markets from my own generator, five kinds: yearly Sharpe ratio / volatility / correlation / quantiles | 0.018 / 0.0013 / 0.0036 / 0.014 at most |
| Advantage given by the code's amounts, in my worlds (targets 0.20 and 0.40) | one market 0.198 and 0.409; three markets 0.211 and 0.400 (error about 0.004) |

Share recognized, open door / today's grade, in %:

| Case | Mine (3,000 worlds) | Code (4,000 worlds) |
|---|---|---|
| One market, 0.20 | 40.1 / 21.8 | 38.9 / 21.6 |
| One market, 0.40 | 69.4 / 48.5 | 67.6 / 46.3 |
| Three markets, 0.20 | 53.1 / 33.3 | 53.7 / 33.5 |
| Three markets, 0.40 | 82.6 / 63.6 | 83.2 / 64.9 |
| Team with a shared market, 0.20, N 36 | 53.9 / 33.6 | 52.2 / 32.5 |

The advantages 0.409 (one market) and 0.211 (three) are 2 to 3 standard errors from their targets. The code finds its amounts with few worlds here (4,000; the real run uses 10,000), so I see no error. The search for the amounts worked in 45 settings (5 kinds; 1, 3 and 18 markets; 120, 225 and 360 months). Worst miss: 0.0005, and 0.005 is allowed.

**8. Planted errors: 38 in a temporary copy; 28 caught, 10 not caught.** Not caught:
1. Percentile counts ties as below.
2. A team uses the smallest N of a single strategy (26, not 30).
3. Today's grade uses the smallest N of the open door.
4. The tolerance of the amount is 0.5 and not 0.005.
5. The floor of -99 % is missing in the count.
6. The floor is missing when the amount is measured.
7. The runner does not check the commit.
8. The runner uses 2,000 worlds and not 20,000.
9. The runner ignores the weights of an idea.
10. The share is divided by full blocks and not by the number of worlds.

Errors 1, 5, 6 and 10 should not matter in the real run (ties and that floor practically never happen, and 20,000 is a whole number of blocks). 2 and 3 do not matter with N of 30 or more in a team and 27 or more alone. **7, 8 and 9 deserve a test.** For 9, give one idea of `settings()` two markets and weights, and check them in the call.

**9. Decisions, favour, runner.**
- **Decisions of its own:** small checks only (weights add up to 1 at most; a team has two or more ideas). No decision that changes a result.
- **Favour:** no line treats one idea in another way. The method itself prefers long histories and many markets, by design of G2. It can favour an idea only through a wrong N (L5).
- **Repeat:** it does not repeat an idea that has a file. If someone deletes the file it runs again, with the same seeds and the same figures.
- **Without a commit:** no. It asks for a clean tree and the full hash, by reading the code; no new test covers it.
- **Workers:** an idea and a team gave identical results without workers, with 1 and with 3.

## 4. What looks good
- No look-ahead: positions, costs and seasons are lined up by month. An error that moved them was caught.
- Finding and counting use different worlds, and the seeds do not depend on the workers.
- Costs include the first purchase, and two members on the same market pay only the net change.
- No secrets, no data files and no local paths in the amendment.
- The amendment says plainly that its two numbers were not measured.
- `tests/test_rehearsal.py`: 27 passed. `scripts/check_seals.py`: 115 entries, 0 problems.

## 5. What I could not check
- I did not run the full test suite, `--smoke` or the full runner, and I never used root seed 20261229.
- I read the sheets, not the studies. Whether the sheets are right, and whether a study shows the results of several ideas in the same table, is not checked.
- I read in full only part of the sheets, mainly those of place 1 and place 2. For the other finalists I read the rule and some answers.
- The start dates of the funds in the sheets are general knowledge of the helpers.
- What the owner knew about each idea rests on his word.
- The figures for the calendar rule (400 worlds) and the twice-a-year rule (4,000) are approximate. They show the problem; they are not the measurement that OD1 asks for.
- I am a language model and may remember published studies. I used none of that and wrote no result.
