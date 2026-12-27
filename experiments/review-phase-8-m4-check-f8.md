# Second, limited review: Phase 8 M4, card 39 (E1)

Reviewed: `feat/phase-8-m4-e1` at `175699857aba111e625441c56cd97ffc9574fb22`. Paths are relative to the repo.

**Limits kept.** I did not open `data/` or call the loader with the real folder. I did not compute E1's signal or count on real prices. No repository file was changed, and the work tree was clean at the end. All checks ran in temporary copies with invented data.

## Short answer

- **Code: ready to seal.** F5, F6 and F7 are solved for the errors that the first review named. No finding meets an OE2 condition.
- **Card with the eight changes: ready to seal, after the owner approves them and settles the "once per seal" sentence (finding N1).** That sentence is more permissive than EK4.

## What I ran

| Check | Result (measured) |
|---|---|
| `test_trend_card.py`, `test_run_phase8_m4.py`, `test_basket_data.py` at HEAD | 230 passed |
| Card with the eight changes: `test_trend_card.py`, `test_run_phase8_m4.py`, `test_check_seals.py` | 160 passed |
| sha256 of the card with the eight changes | `e4e080e9709915689d3b71194cfc59a1c9e07b67d502eb260daf02e77120d289`, as the proposal says. Each "before" text appears exactly once |
| Invented seal on that card, then the real `check_seal` for both notebooks | Passes, 5 governing documents |
| Same copy: count notebook shows 81, card says 82, then 81 | 82 refused by the launcher's card check, 81 accepted |
| Planted errors, against the relevant test file | 41 planted, 32 caught, 9 survived |

I did not run the full suite, a real kernel, or the real launcher against GitHub.

## 1. Are F5, F6 and F7 solved?

**F5: yes.** All of these were caught:
- no refusal of a second count, or a refusal that looks at another seal;
- the count printed before it is logged;
- the log overwritten, or written in another folder;
- no refusal after "result shown";
- 2 or 4 attempts instead of 3, and `<=` instead of `<`;
- another commit accepted;
- the audit records not compared, or only the first one, even with the same change in both notebooks.

**F6: yes for the named errors.** Swapped names, the wrong window, the wrong percentile, swapped interval ends, a wrong drawdown curve, `close_sources`, a second name for `data`, and the count written in the log were all caught. A remaining hole is N2.

**F7: yes.** A count that differs stops the launcher before an attempt is used, and it can be corrected. A notebook with no count, two counts, an error, or the line outside standard output is refused. One direction has no test (N3).

## 2. Did the changes add a new problem?

No. The notebooks, `src/` and the card did not change in that commit. The new launcher check only reads Git. The new tests replace the loader and the home folder, so they cannot reach real prices or the real logs.

## Findings

### N1. LOW-MEDIUM. "Once per seal" is looser than EK4 and leaves out two safeguards
- **Where:** proposal, "F8 y F9".
- EK4 says "After the seal, once". The card says that if it differs from the decisions, they win. The proposed sentence allows a second count after a new seal.
- It comes from AM15(e) of `experiments/phase-6-amendment-3.md`, written for the Phase 6 cards. That rule also says "**Stop; the owner decides**", only the error is fixed, and **both counts are reported**. The proposal keeps only "not blind".
- **Fix, for example:** "The count is made once. If an error that could change it is found, everything stops and the owner decides. Only after a new seal could it be repeated; both counts would be reported and the second declared not blind."
- **OE2:** none. It is a process rule, so it needs the owner's explicit yes.

### N2. LOW. A bare value at the end of a cell in the run notebook would not be noticed
- **Where:** `tests/test_trend_card.py`. The count notebook has a check that no cell ends in a bare value. The run notebook does not.
- I added `result` as the last line of the grading cell and all tests passed. Jupyter would display it **before** "result shown" is logged, with weights by fund. With invented data, that text contained fund names.
- `result.accounts["rule"]` and its `.__dict__` also survived as last lines.
- **Today it does not happen:** I checked the last line of every code cell in both notebooks.
- **Fix:** apply the same check to the run notebook, requiring `print`, `display` or `plt.show`.
- **OE2:** none today. If someone made that edit, it would meet condition 3. The seal freezes the notebook, so the edit would have to come before the seal.

### N3. LOW. Small test gaps
- **Launcher:** changing `!=` to `>` survived, because the test only tries a card number that is too high. A number that is too low has no test. The code is correct. Fix: also try 80.
- **Run notebook:** replacing `tc.recorded_count(card)` with a fixed number survived, because the test's `grade` ignores that argument.
- **Figure:** a wrong currency in the axis label, a linear scale, or the alarm line at -20 % survived. All three are correct today.
- **Not a real gap:** reading the count notebook from disk instead of HEAD survived, but the launcher has already checked that both are equal.
- **OE2:** none.

### N4. LOW. Still open from the first review
- `experiments/phase-8-m4-decisions.md` is not in `experiments/sealed-files.json`. The card's hash protects it until the run, not afterwards.
- `experiments/trial-counter.md` does not mention the 3 results that OE1 promises to add before any other hypothesis.
- **OE2:** none. Neither has to be done before the seal.

## 3. The proposed changes, one by one

None changes a number, a threshold or a condition of the grade.

| Change | True? | Solves it? | Changes a rule? | Still favourable to E1? |
|---|---|---|---|---|
| **F1** first audit | Yes, matches J6 and the audit report | Yes | No | Slightly. Addendum 5 asks the card to say that the less strict rules were "decided knowing that they failed"; "came after that" is softer |
| **F2** VNQ | Yes, matches M4 of addendum 9 | Yes | No | No |
| **F3a** filter | Yes | Yes | No | Slightly. It omits two facts of the sealed list: the owner chose between seven markets and six with about 20 years, and the author of the questions already knew part of the literature |
| **F3b** later window | Yes. The favourable result reaches March 2025: 147 of 155 months | Yes | No | No |
| **F4** N = 28 | Yes. I get 0.667 with normal returns | Yes | No, and 28 is not added to the code | No. "Every doubt together" is a little strong, but "none of these figures is a ceiling" corrects it |
| **F8/F9** "once" | Partly | F9 yes, F8 partly | **Yes, a process rule (N1)** | Slightly: it opens the door to a second count |
| **Question 1** rule wording | Yes, matches points 3 and 4 of the sealed list | Yes for these words | No | No |
| **Question 9** holdout | Yes, matches rule 8 of section 10 | Yes | No. It states what already follows | No |

**Anything missing?** Only optional points:
- "decided knowing that they failed" in F1;
- the two omitted facts in F3a;
- the first review's wording points that remain: the PF11 range (1,000 reorderings, blocks of 3 months) and that the "pass" blocks are circular. Protocol section 13 already fixes both.

## 4. What else would I regret not fixing before the seal?

1. **N1:** the only proposed sentence that could later be used to justify something the decisions do not allow.
2. **N2:** a small test that cannot be added after the seal without sealing again.
3. **The holdout:** if the owner wants an exception for "nothing" or "not evaluable", it must be in the seal commit. The proposed text says there is none, so approving it is that decision.

If any proposed text changes, the sha256 written in the proposal no longer applies and must be calculated again.

## Review summary

- **Blocking issues:** none under OE2.
- **Non-blocking:** N1 to N4. I recommend N1 and N2 before the seal.
- **What looks good:**
  - The new tests run the real notebook cells.
  - Every displayed number has its own known value.
  - A typing error in the count no longer uses an attempt.
  - The proposal mostly adds declarations against E1.

## The two answers

1. **Is the code ready to seal? YES.** N2 and N3 are recommended improvements, not conditions.
2. **Would the card be ready to seal with those changes? YES, on two conditions:** the owner approves the eight texts, and the owner either corrects the "once per seal" sentence as in N1 or accepts it knowingly. Without the changes, F1 to F4 of the first review remain open: declarations that are missing or softer than the repo's own records.

**Verdict: approve the code. For the card, request the N1 correction or the owner's explicit acceptance.** This review does not authorize the edit; that belongs to the owner.
