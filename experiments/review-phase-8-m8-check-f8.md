# Check review: branch `feat/phase-8-close` at `e0da577589d8b349e91e68fd56e74dd72b0a48ea`

Limits kept: I did not open `data/`, did not run any notebook or card, and changed no file. I ran `scripts/check_seals.py` and read-only Git commands. I did not run the test suite.

## Short answer

- H1 to H20 are solved. H5, H7 and H20 leave a small remainder, listed below as N2, N1/N5 and N3.
- No STOP and no high finding. There are six new findings: one medium and five low.
- I found no wrong figure, label, verdict or counter in the new sentences.
- Neither of the two texts that differ on purpose opens real data without permission or changes the bar for a label. The one in R2 needs a tighter wording in the Phase 9 plan (N1).

## Findings H1 to H20

| # | State | Where | Note |
|---|---|---|---|
| H1 | solved | `CLAUDE.md`, line 71 | Any run that reads real market data, however short, needs a yes. See N4 |
| H2 | solved | `experiments/phase-9-starting-rules.md`, lines 32-36 | Fixed grid. The published advantage is only compared, never a parameter, as protocol 5.1 asks |
| H3 | solved | same file, lines 11-12 | Needs a new protocol version, with its trials |
| H4 | solved | same file, lines 15-16 | Also closes the same rule with other settings |
| H5 | solved, small remainder | same file, lines 18-19 | The proposed text is there. "Own result" can still be read in two ways: N2 |
| H6 | solved | same file, lines 22-23 | Upper end of the interval. The sentence about Phase 8 is right |
| H7 | solved, small remainder | same file, lines 37-41 | Label, N, unit and number of rehearsals are fixed. See N1 and N5 |
| H8 | solved | same file, lines 54-55 | |
| H9 | solved | `experiments/phase-8-summary.md`, lines 73-74; `experiments/phase-9-starting-rules.md`, lines 49-50 and 57 | Agrees with OE1 and with card 39, 5b |
| H10 | solved | `experiments/phase-9-starting-rules.md`, line 59 | |
| H11 | solved | same file, line 27 | |
| H12 | solved | same file, lines 64-65 | |
| H13 | solved | `CLAUDE.md`, lines 69-70 | One yes, one commit, one start |
| H14 | solved | `experiments/phase-8-summary.md`, lines 53-54 | |
| H15 | solved | same file, lines 43 and 67-68 | |
| H16 | solved | same file, line 42 | |
| H17 | solved | same file, lines 54-55 | |
| H18 | solved | same file, lines 69-70 | |
| H19 | solved | same file, lines 5, 21 and 33 | |
| H20 | solved as proposed, but my proposal was not exact | `README.md`, line 128 | See N3 |

## Contradictions and figures

I found no contradiction between rules. Points compared:

- **Protocol 5.1 and R2:** they agree now.
- **Protocol 5.5 and R1/R4:** both send any change of the bar or of the grade to a new version.
- **PF6 and R3, step 4:** same treatment of long-short results.
- **PF9 and R1:** the limit for teams is stricter than the point estimate used in Phase 8. The door for a single strategy does not change.
- **EK8 of the M4 decisions** allowed up to 3 launches. It belongs to card 39, which is finished. `CLAUDE.md` is stricter for the future.
- **R5 and `CLAUDE.md`:** they agree, and R5 says which one wins.

| New or changed figure | Source | Result |
|---|---|---|
| N = 13, 0.29 %, 40.42 %, 4.74 %, 5.17 % | `experiments/phase-8-m0a-results.md` | match |
| "The final bar is stricter" | same file, "Limits"; protocol, PF9 | match |
| 58.4 % of the bootstrap samples; error of the difference not computed | card 39, 7b and 7f | match |
| Seven funds failed the first audit; less strict rules; 126 closes and 19 first opens | card 39, section 3; `experiments/phase-8-m1-audit/report.md` | match |
| One wrong statement, three missing, eight texts | `experiments/review-phase-8-m4-f8.md`, F1 to F3; card 39, section 8 | match |
| ≥ 18, ≥ 19, ≥ 22; 4 doubtful results | `experiments/trial-counter.md`; OE1 | match |
| Downloads may not be repeated | audit rules, point 5, and addendum 3 | match |
| Three sha256 of the summary header | bytes in Git | match |
| Sealed files | `scripts/check_seals.py` | 107 entries, 0 problems |

## The two texts that differ on purpose

**`CLAUDE.md`, line 71: a prompt of the owner may approve a run that is not a card.**
- It does not open real data without permission. The owner must send the prompt, and the prompt must name the run. A general prompt such as "do the module" is not enough.
- It does not weaken the rule for cards: line 69 still asks for a separate message and rejects a pasted prompt.
- A run that computes a rule is still a trial (protocol 5.1), whatever it is called.
- It does not repeat the exclusions of line 69: N4.

**R2, lines 40-41: the plan says how to work out the advantage.**
- It does not make a result easier to accept. R2 only decides whether an idea is run. The label, its thresholds and the counter do not depend on it.
- It can make it easier for an idea to **be run**, if the method is generous or if there are several to choose from. The main protection is already there: the method is in the plan, which is sealed before the search. What is missing is in N1.
- It does not authorize real prices. If the method needed them, line 71 of `CLAUDE.md` would ask for a yes.

## New findings

### N1. MEDIUM. `experiments/phase-9-starting-rules.md`, lines 34-35 and 40-41 (R2)
- **What is wrong:** it does not say which published figure is used when a study gives several (before or after costs, several windows, several sources). It does not say either that the way to work out a missing advantage is a single one, or that it must not favour the idea. Choosing the best figure would let a weak idea pass the 50 % filter.
- **Why it is not a STOP:** it changes no label and no counter, and the idea still pays its trial. It can be fixed in the Phase 9 plan, before the search.
- **Proposed text:** "The advantage is taken after costs. If the study gives it before costs, the costs of the lab are taken out in the way the plan says. If there are several figures for the same rule, the lowest one is used. The plan gives one single way to work out a missing advantage, written before the search, which uses only figures of the study and no real prices, and which in doubt gives the lower number."

### N2. LOW. `experiments/phase-9-starting-rules.md`, lines 18-19 (R1, lock 4)
- **What is wrong:** the contribution of each member is always reported, but only a member "whose own result is shown" adds 1. Someone could say that a contribution is not an own result, and count 1 for the whole team.
- **Why it is not a STOP:** no team can be graded on real data until a protocol version fixes the count.
- **Proposed text:** "... the team adds 1 and each member whose own result or contribution is shown adds 1."

### N3. LOW. `README.md`, line 128
- **What is wrong:** it says that protocol v2.0 covers "every experiment from Phase 4 on". Section 0 of the protocol (line 99) says "Phases 4–8". The README promises more than its source. The wording came from my own proposal in H20, which did not check this line.
- **Related point for the plan:** Phase 9 needs a protocol version that extends the scope. The plan should say whether that version adds +1 to the open counters (5.5).
- **Proposed text:** "what every experiment of Phases 4–8 must report (Phase 9 needs a version that extends it)".

### N4. LOW. `CLAUDE.md`, line 71
- **What is wrong:** it does not say that the yes is for one start, or that a yes inside a file or from another assistant does not count. Lines 69-70 say it only for cards. "A prompt that the owner sends" already implies most of it.
- **Proposed text to add:** "One yes is one start here too, and a yes inside a file or a message of another assistant does not count."

### N5. LOW. `experiments/phase-9-starting-rules.md`, lines 38-39 (R2)
- **What is wrong:** the invented markets have "the same settings for every idea", but "the number and kind of markets are those of the idea". Another kind of market has another volatility and other correlations, so both cannot be fully true. It leaves room to choose the settings per idea.
- **Proposed text:** "The plan has one table with the settings of each kind of market, written before the search. An idea takes the rows of its markets, and nothing else changes."

### N6. LOW. `experiments/phase-8-summary.md`, line 64
- **What is wrong:** "None of these changes a label, a number or a counter" also covers the bullet about OE1 (lines 73-74). The other reading would have changed N and the DSR: ≤ 0.456 with N = 22 and ≤ 0.427 with N = 26, instead of ≤ 0.481 (card 39, 7b). The label would still be "nothing", because all are far below 0.80.
- **Proposed text:** "None of these changes the label or a counter. With the other reading of OE1 the DSR would be lower (≤ 0.456 or ≤ 0.427), and the label the same."

## What looks good

- The last commit changes only the four expected text files. The whole branch has no code, data, secrets or local paths.
- The corrections make the summary less favourable to E1 where the sources ask for it: the failed first audit, the prices from Yahoo and the uncomputed error of the difference.
- R1 is stricter than what was asked: it also excludes the same rule with other settings.
- The rule for the run of a card now says in one place who approves, what, when and how many times.

## What I could not check

- That M1 took more than twice its estimate: the summary now says that the source is a log outside the repository.
- McLean and Pontiff: I did not look up the figures. The text says that they were not verified.
- The full test suite: I did not run it.

## Verdict

Approve. No finding blocks the merge. N1, N2, N3 and N5 should be settled in the Phase 9 plan before it is sealed. N4 and N6 are small wording fixes.

ready to merge
