**Fourth review: protocol v2.0, plan and sealed list (only the sentences in the diff)**

This review was read-only, and I loaded no real data. Paths are relative to the repository.

**Summary: 0 high, 1 medium, 4 low. M1 is closed. L1 to L7 are closed; L2 and L4 each leave a new low remark.**

Checks I ran:
- **Seal check:** `scripts/check_seals.py` reports 76 entries and 1 problem, `docs/evaluation-protocol.md` ("changes that are not committed"). This is expected.
- **Version tests:** `pytest tests/test_report.py -k protocol` gives 2 passed. I did not run the full suite.
- **Shift direction:** I compared the PF7 sentence with `src/portfolio_bar.py` (lines 134-135 and 323-328) on an invented index table. `np.roll(weights, s)` puts row m in row (m + s) mod T, as PF7 now says.

## Status of M1 and L1 to L7

| Finding | Status | Evidence |
|---|---|---|
| M1 direction of the shift | Closed | PF7 point 2 matches the study's code and addendum 1, O1. Counting months from 0 or from 1 gives the same circle |
| L1 "slightly easier" | Closed | Plan, section 5: "an easier bar (how much easier was not measured)". Agrees with PF9 and with the dated bullet of the results note |
| L2 question 1 of the filter | Closed, new low remark (B1) | Sealed list lines 118-119 |
| L3 who names the main studies | Closed | PF0 "(named in its sealed list)"; sealed list line 50 names them |
| L4 which Faber update | Closed, new low remark (B2) | Sealed list lines 50-51 and row 1 |
| L5 "total cost is unchanged" | Closed | PF7: "the same list of cost fractions, in another order". True: the cost vector is rolled with the weights (O2) |
| L6 when the drawdown is measured | Closed, small remark (B3) | PF10 |
| L7 criterion for the price source | Closed | Sealed list lines 63-65; same adjustment as PF4 |

## Medium

**A1. "It is the same rule, so it is not counted again" goes against the written counting rule of the trial counter.**

Where: `experiments/phase-8-sealed-list.md`, lines 108-110.

What the written rules say:
- `experiments/trial-counter.md`, lines 47-48 (D3.d): "The same variant re-run after a fix adds 0 [...] Any other variant adds +1 (a changed parameter, definition, **window or dataset** is another variant)."
- Protocol 5.2.f: a new counter starts with "+ 1 for each variant whose result on that stream had already been seen". It has no exception for results seen after the rule was fixed.
- Precedent: experiment 22 added 0 because "the rule **and the data** are identical" (`experiments/22_f41_sma20_reproduction.md`, line 304).

Why the sentence does not settle it:
- The new result covers 2006 to March 2025. Row 1's update has data to 2016, so the window is different. The sealed list does not say whether the funds are the same.
- "Same rule" alone is therefore not the reason the lab's text accepts. Two people could count 18 or 19 for the opening, and 19 or 20 for the N of E1.

What supports the owner's choice:
- Protocol 5.1 defines a variant as "one version of a rule" and does not name the window.
- Row 1 already counts two sources (Faber and its update) as one. So the list was already counting by rule, not by source, but it never says so.
- The declaration itself is good: it gives the date, the source, the period, the direction of the result, and the fact that it covers most of the later window. That agrees with "the later window is not unseen either".

Size of the effect (DERIVED, V (b), 18.8 years):

| N of E1 | SR0 (annual) | A DSR of 0.800 at N = 19 becomes |
|---|---|---|
| 19 | 0.433 | 0.800 |
| 20 | 0.438 | 0.794 |
| 21 | 0.443 | 0.787 |

It is small, but it changes a count, and it could change the label if the DSR lands almost exactly on 0.80. The count must be settled before the seal, because changing it later would be changing a rule after a result.

**The owner should choose one:**
- **Option 1, keep 18 and write the counting unit.** Replace "It is the same rule, so it is not counted again." with: "Published results are counted once per rule, whatever the source, the window or the funds, as row 1 already does with Faber's paper and its later update. This differs from the trials that the lab runs itself, where another window or dataset is another variant (`experiments/trial-counter.md`, D3.d). Under that stricter count the opening would be 20 and the N of E1 would be 21. The counter is a floor." To make it a rule and not a one-off, add to PF6 after "listed in the sealed list": "A published rule counts once, whatever the source, the window or the funds."
- **Option 2, count by D3.d.** Row 1's later update and the Concretum result each add 1. The opening becomes 20 and E1 takes it to 21. This changes PF6, the sealed list (lines 55 and 79, and the table), plan D1, the trial counter and the results note. Adding only the Concretum result (19 and 20) would leave row 1 counted by a different rule.

Option 1 needs fewer changes and matches how the list was built. Option 2 is stricter and needs no new rule. Both are defensible; the present sentence is not enough.

## Low

**B1. "The questions were answered for each family, not for E1 itself" clashes with "E1 does not meet question 6".**
- Where: sealed list lines 118-119 against line 124. Question 6 was applied to the seven funds of E1. PF13 also says "Every **candidate** goes through the same written filter".
- Suggested wording: "The questions were answered for each family. Question 6 was then checked for the seven funds of E1 (see below). For question 1, Faber and Moskowitz, Ooi and Pedersen give exact rules for trend, and E1 is a variant close to them."

**B2. The reason for leaving out the later Faber update is circular, and its consequence is not stated.**
- Where: sealed list lines 50-51. The update is "not one of them" because its data reach 2016, "inside the later window". But PF0 says that the main studies set the window, not the reverse.
- If the update were a main study, the later window would start in January 2017 and last about 8.9 years, below the 10 that PF0 requires.
- It does not make the result ambiguous, because the window is fixed and named (owner decision D10).
- Suggested wording: "The later update of Faber's rule in row 1 is not taken as a main study: a summary says that its data reach 2016, and a window from 2017 would last about 8.9 years, less than the 10 of PF0. The owner fixed 2013 (plan, D10), so part of the later window was already covered by that update."

**B3. PF10: the first peak is not named.**
- "A close strictly above every earlier one" does not say whether the initial balance counts as a peak. Protocol 3.2.b says that the running peak starts at the initial balance. This affects reported dates only, and only if the account falls from the start.
- Suggested wording: "a new peak is a close strictly above the initial balance and every earlier close (3.2.b)".

**B4. The declaration's order of events rests on the author's word.**
- Where: sealed list lines 108-110, "with E1 already fixed" and "were not changed after reading it". The sealed list has not been committed yet, so Git cannot show it. Protocol 8.1.b asks that such claims be written that way when there is no commit.
- Suggested addition: "This order rests on the author's word: the list was not yet committed, so Git does not prove it."

## Answers to the questions

- **Contradictions with other text:** A1 (against D3.d) and B1 (inside the sealed list). I found no others in the diff.
- **Untrue statements:** none that I can show. "It covers most of the later window" is correct: January 2013 to March 2025 is 147 of its 155 months. I did not check the published figures or dates (Concretum, Faber); line 77 already says that none was verified.
- **Steps that two people could compute differently:** the shift is now unambiguous. Only the count in A1 remains, plus the minor reporting point in B3.
- **Is the declaration consistent with the counting rules?** Declaring it is right, and consistent with PF1 and PF6. Not counting it is defensible under 5.1, but it conflicts with the literal text of D3.d. The reason must be written, or the result counted.

## Outside the diff

- **Low, already covered:** `experiments/phase-8-m0a-results.md`, lines 41-42, still says that E1 goes "to 15" and that the bar is "slightly stricter". The dated bullet below corrects it, and the file is append-only, so leave it.
- I found no high or medium problem outside the diff. `experiments/trial-counter.md` lines 47-48 would change only if the owner prefers to write the counting unit there, as a dated note.

## What looks good

- The M1 sentence is exact and cites its source, and it agrees with the code.
- The price source now has a criterion that excludes returns, which closes a way to choose data by its result.
- The declaration of a favourable result seen late is honest and specific.
- I saw no look-ahead, missing cost, secret, data file or user path in the diff.

## Verdict

**Request changes (one short point).** Only A1 needs a decision before the seal: one or two sentences, or two more trials. B1 to B4 are wording and do not block.
