# Independent review: Phase 8 M4, card 39 (E1), before the seal

Reviewed: `feat/phase-8-m4-e1` at `9db4589187d551d08c21cfefac10e46ac8d4d765`, against `main`. All paths are relative to the repo.

**Limits kept.** I did not open `data/`, call the loader with the real folder, or compute E1's signal or count on real prices. No repository file was changed. My checks ran in temporary clones with invented prices.

## Verdict: READY AFTER CHANGES

I found no error in the rule, the engine, the timing, the costs or the labels. **No finding meets any of the four OE2 conditions**, so by OE2 alone nothing stops the seal.

I still recommend fixing F1 to F4 first. They are in sections 0-5 of the card, which cannot change after the seal. F1 to F3 make the card read better for E1 than the repo's own records do.

**Authorization:** the owner's messages shown to me say "No autorizo [...] cambiar la ficha o una regla" (no change to the card or a rule). If that covers this draft, F1 to F4 wait for the owner. My review does not authorize the edit.

## What I ran

| Check | Result |
|---|---|
| Tests of the card, launcher, basket account, grade, loader and seal check | 508 passed |
| Both notebooks' code cells, in a clone with a sealed card and an invented loader | Worked; details in question 5 |
| 36 planted errors, against the relevant test files only | 25 caught, 11 survived (F5, F6) |
| sha256 of the 5 governing documents and 2 audit records | All match the card |
| DSR ≥ 0.80 reference, normal returns | N = 19: 0.629; 21: 0.639; 22: 0.644; 26: 0.660. The card is right |
| Window lengths | 18.76 and 12.92 years. The card is right |

I did not run the full suite, `run_notebook.py` with a real kernel, or the real launcher against GitHub.

## Findings

### F1. MEDIUM. The card understates the first audit's failure
- **Where:** `experiments/39_trend_seven_markets.md`, section 3, "Known data issues", second bullet.
- **Card:** the witness rules came after "three funds (EEM, VNQ and DBC) had failed the first audit".
- **Repo:** `experiments/phase-8-m1-audit-rules-addendum-6.md`, J6, and `experiments/phase-8-m1-audit/report.md` say "**All seven funds failed the first audit**, and 13 closes (DBC 11, VNQ 1, GLD 1) and 3 opens that trade (VNQ) were doubtful". The three funds are the ones above the limit of closes.
- **Fix:** say that all seven failed, that three were above the limit, and give the doubtful prices.
- **OE2:** none.

### F2. MEDIUM. A required sentence about VNQ is missing
- **Where:** same section, VNQ bullet.
- **Repo:** `experiments/phase-8-m1-audit-rules-addendum-9.md`, M4, says the check covers the total and not each payment, and "a payment with the same wrong date in both sources would not be seen. **The report and the card of E1 say so.**"
- **Card:** it has only the later sentence from addendum 10.
- **Fix:** add that sentence.
- **OE2:** none.

### F3. MEDIUM. Two weak points of the sealed list are not in the card
- **Evidence filter.** The sealed list says "**E1 does not meet question 6**" (20 years of data) and that the owner accepted 18.8. The card never says it. PF13 makes this filter part of the process.
- **Later window.** The sealed list says it "is not unseen either": Faber's later update covers part of it, and the Concretum result covers most of it. Section 3 of the card says only that part of the window had been seen, "hence the later window". A reader may think that 2013-2025 is clean.
- **Fix:** one sentence for each.
- **OE2:** none.

### F4. LOW-MEDIUM. The extra N values stop short of the least favourable reading
- **Where:** card, section 5b; `experiments/phase-8-m4-decisions.md`, OE1.
- N = 21 adds the 2 later results. N = 22 and 26 add the 2026-12-25 readings **to 19, not to 21**. Taking every doubt against E1 gives 19 + 2 + 3 + 4 = **28**, which appears nowhere.
- OE1 also mentions a group of "portfolios against the index" that cannot be counted. Section 5b omits it, so 26 can look like a ceiling.
- **Effect is small:** the Sharpe needed for DSR ≥ 0.80 is about 0.667 with N = 28, against 0.629 with N = 19. The label does not use it.
- **Fix:** add one sentence with 28 and the uncounted group. Adding 28 to `OTHER_N` would also change the code, a test and EK3.
- **OE2:** none (information only).

### F5. MEDIUM. The notebooks' "only once" guards have no test
They work today: I ran them. But these planted errors passed the tests I ran against them:

| Notebook | Guard disabled |
|---|---|
| `notebooks/39_trend_count.ipynb` | Refusal to repeat the count |
| `notebooks/39_trend_count.ipynb` | Writing "counts shown" in the log |
| `notebooks/39_trend_seven_markets.ipynb` | Refusal after "result shown" |
| `notebooks/39_trend_seven_markets.ipynb` | Limit of 3 attempts |
| `notebooks/39_trend_seven_markets.ipynb` | Refusal of another commit |
| Both | Comparison of the audit records with the card |

- The run has a second, well-tested barrier in the launcher. **The count has none.** The audit records are also checked by the loader.
- `tests/` is frozen by the seal, so adding these tests later needs a new seal.
- **OE2:** none. EK4 and EK8 are not section 13 rules, and the guards work.

### F6. LOW-MEDIUM. A wrong display would not be noticed
These also survived in `tests/test_trend_card.py`:
- swapping the names "rule" and "basket" in the metrics table;
- printing whole-window Sharpe ratios in the later-window condition;
- printing the 95th percentile as the median drawdown;
- printing `data.close_sources` (a table by fund) in the run notebook;
- writing prices in the count notebook's log. The test looks only at `print` and `display`, not `log`.

I read those cells one by one and **they are correct now**. A test with a different known value in each field would protect them.
- **OE2:** none today.

### F7. LOW. A typing error in the recorded count blocks the run
- I recorded the count plus 1. The run stopped correctly and showed no result. After the correction it refused with "an earlier attempt used another commit".
- The launcher checks only that a count line exists (`scripts/run_phase8_m4.py`, `check_card`), not that it equals the count notebook's output.
- **Fix:** compare both numbers in the launcher, or copy the number by script and check it before the pre-run commit.
- **OE2:** none.

### F8. LOW. "Once" means "once per seal"
- EK4 and the card say once. The count notebook allows it again with seal 2, and I confirmed it. This follows AM15 of `experiments/phase-6-amendment-3.md`, but neither the card nor EK4 says so. AM15(e) also asks to declare a second count "not blind".
- **OE2:** none.

### F9. LOW. Smaller points
- Nothing says how the count is launched. Use `scripts/run_notebook.py`: an interactive session would leave the prices in memory.
- `experiments/trial-counter.md` has no note of the 3 results that OE1 promises to add later. Today only the decisions file and the card remember it.
- `experiments/phase-8-m4-decisions.md` is not in `experiments/sealed-files.json`; the M2 decisions are. The card's hash protects it until the run.
- The seal check covers `src/`, `tests/` and `requirements.txt`, but not `scripts/`. The launcher is protected only by its clean-HEAD check.
- In `src/trend_card.py`, `grade` compares `held` with a second call to the same function, so that check cannot fail in normal use. The real protection is the M2 tests.

## Answers to the questions

**1. Same rule as the sealed list and section 13?** Yes for signal, weights, cap, costs, windows, benchmarks, conditions and N. Wording differences, none of which changes a number:
- the card omits "if s is 0, the factor is 1";
- it does not say that the base weights are held constant when s is measured;
- it does not say "no shorts and no leverage" in the rule (the claim says "long only and without debt");
- it does not describe the PF11 range (1,000 reorderings, blocks of 3 months), only its seed;
- it does not say that the "pass" blocks are circular.

The sealed list wins in all of them. Missing from what PF13 and the audit rules ask: F2 and F3.

**2. Does the code run what the card says?** Yes. The tests read the constants from the card's text, and EK6 checks cost, seeds, months, later start and N at run time. The 12-month signal, 3-month cap, 10 % and 252 days are not checked at run time, but changing any of them failed a test, and the seal freezes `src/`.

**3. Information from the future?** None found. The signal and the cap end at the last close before the graded month, and trades use the next open. Moving either one session forward was caught. Cash uses the last rate dated on or before the previous session, as PF3 says; publication may lag by a day, which is negligible.

**4. Can the count or the run show too much?** Not as written. The count showed exactly five lines, and its log holds no count. The run prints nothing of the result before EK6 passes; it prints only the count already in the card. Failed checks give a name, never a number. F6 is about future edits.

**5. Can a result be seen and the run repeated?** Not by the normal routes.
- An unsealed card, a missing count, a second count and a second run were all refused before the loader was called.
- "Result shown" is written before the first number.
- The launcher's tests cover deleted, damaged and contradictory logs, and unexplained copies.
- **What remains:** someone who deletes both logs and the copies, or runs the notebook directly with another user folder, could repeat it. Local files cannot prevent that.

**6. Are the declarations right?** The counter (18 to 19), the hashes, 126 closes, 19 opens, the alarm figures and the holdout window agree with the repo. The holdout window is twelve whole months and ends after 2027-12-01, as rule 2 asks. More favourable than the facts: F1, F2 and F3. I cannot verify the accidental looks or the 3 + 4 count: they rest on the author's word.

**7. Is N = 19 described fairly?** Mostly yes. The card says that it is the favourable reading, that the owner chose it, and that 5.1 taken literally leans the other way.
- **For:** the rule was in Git on 2026-12-24 (`0ee09fdf0aa50d64fbffc886f77c084c1bb13ac4`, confirmed), so later readings could not shape it.
- **Against, and missing:** F4.

**8. What has no test?** I found no section 13 rule and no EK6 check without one. I removed the source, held, minimum-sample, calendar and settings checks one at a time, and each removal was caught. The gaps are EK4 and EK8 inside the notebooks (F5) and the display (F6).

**9. What would you regret after the seal?**
1. F1 to F3: wrong or missing declarations that could later be corrected only as deviations.
2. F5: tests that cannot be added without a new seal.
3. F7: losing the run to a typing error.
4. **Holdout:** by rule 8, an exception must be in the same commit that freezes the rule. If E1 is sealed without one and gets "nothing" or "not evaluable", its holdout stays closed for good. That is the default and seems intended, but the owner should know it.

## Blocking issues
None under OE2. I recommend F1 to F4 before the seal, and F5 if a change to `tests/` is allowed.

## What looks good
- Everything is computed and checked before anything is shown.
- The launcher is careful, and all six errors planted in it were caught.
- The cells that show the result are tested with six very different markets, including undefined Sharpe ratios.
- Costs are applied to the rule and to the basket, and also at x 2.
- I saw no secrets, data files or outputs in the diff.

**Final: ready after changes.**
