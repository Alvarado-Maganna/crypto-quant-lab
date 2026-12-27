# Second check of the closing texts of card 39 (Phase 8, M4)

Reviewed: commit `22019a5167b147bf99483d23233aabdb88521abd` against its parent `1cf752870b9aaf9dbe7f33d0fe457efa220e101b`. I compared it with the saved outputs of `notebooks/39_trend_seven_markets.ipynb`, the code in `src/`, and protocol sections 11 and 13. Paths are relative to the repository. I did not open `data/`, run any notebook, or change any file.

**Result:** the seven findings are solved. No number, label or verdict is false. One new sentence is inexact (G1, low). Two checklist points are worth knowing before the seal (G2 and G3).

## Blocking issues

None.

## 1. Are the findings solved?

| Finding | Solved | Evidence |
|---|---|---|
| F1 capped basket next to the label | yes | 7b, directly under the label: 0.331, 0.426 and 0.386, with what the comparison is for (PF7, point 4). One sentence is inexact: G1 |
| F2 README sentence | yes | `README.md`, line 145, now says that the engine first ran on market prices in card 39. The M2 decisions leave the signal on real prices to M4, and the only notebooks that use the engine are the two of card 39 |
| F3 "eight conditions" | yes | Section 9 names conditions 2, 3 and 7 of the seven in section 5, and explains the extra row of 7b |
| F4 error against a difference | yes | 7f calls it a rough guide and says that the error of the difference was not computed |
| F5 two sentences | yes | Takeaway 5 now speaks of the DSR condition alone. Takeaway 2 gives the recovery times |
| F7 checklist items | yes | Rows added for effective N, raw kurtosis, exposure and hit rate, resizes, other inputs, same days and protocol version. See G2 and G3 |
| F8 "section 0" of the notebook | yes | It now cites section 8 and the first and last code cells, where the plots and stamps are |

## 2. Are the added numbers and statements true?

**Numbers: all match the saved outputs.**
- **Sharpe ratios:** 0.331, 0.426 and 0.386.
- **Exposure:** 98.7 %, 100.0 % and 100.0 %. The label "sessions with some market held" matches the code (`metrics_row`, `sessions_invested`).
- **Recovery:** 1,168, 877 and 476 days. `drawdown_stats` measures them on the deepest fall, from peak to recovery, so "recover from it" is right.
- **Bootstrap:** 58.4 % is the share 0.584. It equals the mean total weight of the rule by coincidence; both are in the outputs.
- **Error and advantage:** 0.233, and 0.426 - 0.386 = 0.040.
- **Reference:** about 0.63 is in section 5 of the card.
- **Sessions:** 4,719.

**Statements: true, with these points.**

**G1. LOW. "No test says whether these differences are more than chance" (7b).**
- **Why it is inexact:** the paragraph gives three Sharpe ratios. For one pair, the rule against the basket always held, the run did make a comparison by resampling: the bootstrap share of "pass", 0.584 when 0.95 was needed. It is in the table just above and in 7f. For the capped basket the sentence is true: the run made no such comparison.
- **False number, label or verdict:** no. **False statement:** in part, read literally, for that one pair. It does not favour the rule.
- **Suggested text:** "The run did not test the differences with the capped basket; the one with the basket is in the bootstrap row above (0.584, needs 0.95)."

**G2. LOW. Two rows now say "no" (raw kurtosis, and resizes reported apart).**
- **They are true:** the DSR uses raw kurtosis (`deflated` in `src/basket_grade.py`), and neither value is in the outputs.
- **What is missing:** protocol 11 says "An unticked box means the experiment does not pass", and section 13 does not list these two items among those it replaces. The card does not say what the two "no" mean. They are gaps in the report and do not enter any condition of PF9, so "nothing" and "refuted" stay the same.
- **False number, label, verdict or statement:** no.
- **Suggested:** one line under the table saying this. The owner decides whether it is enough.

**G3. INFORMATIVE. "Inputs that are not prices, with their window: yes, section 3".**
- Section 3 names the cash rate DGS3MO and its file, but not its window or its date convention, which protocol 11 asks the card to declare. The dates come from 3b, and the convention from PF3 of the protocol. "Checked by the loader" is true (sha256 and the date limit).
- **False number, label or verdict:** no. **False statement:** no, but the reference is incomplete. Citing "3 and 3b; protocol PF3" would be exact.

**G4. INFORMATIVE. "What the rule has above the capped basket comes from the signal" (7b).**
- It holds by construction: same funds, cost rate and cap rule, and only the signal differs. It includes the indirect effects of the signal: a different cap factor, more cash (mean weight 58.4 % against 84.7 %) and higher costs (151.63 against 65.22 dollars). It follows PF7, point 4. It should not be read as proof of skill, which the card does not claim.
- **Anything false:** no.

## 3. Did anything else change?

**No.**
- The commit changes only `README.md` (one sentence) and `experiments/39_trend_seven_markets.md` (7b, 7c, 7f, 9 and the checklist).
- Before the line `## 6.`, this commit changes nothing. Against seal 1, only Status and Related notebook(s) differ, as protocol 8.1.c allows.
- `src/`, `tests/`, `scripts/` and `requirements.txt` equal those of the run commit. The notebook is not in this commit.
- `scripts/check_seals.py`: 104 entries, 0 problems. The seal tests pass (66). I did not run the full suite.
- No secrets, data or local paths were added.

## Summary

| Finding | Severity | False number, label or verdict | False statement |
|---|---|---|---|
| G1 "no test" sentence | Low | no | in part, for one of the pairs |
| G2 two "no" without their meaning | Low | no | no |
| G3 window of the cash rate | Informative | no | no, incomplete reference |
| G4 reach of "comes from the signal" | Informative | no | no |

## What looks good

- The unfavourable facts are now more visible: the longer recovery, and the two items that the report does not show.
- The commit message describes the change correctly.

## Verdict

**Approve: ready to seal and merge.** None of these points blocks. If the owner wants G1, G2 or G3 in the text, it should be done before sealing: after that, sections 6 to 9 accept only dated notes, and the checklist after section 9 is closed.
