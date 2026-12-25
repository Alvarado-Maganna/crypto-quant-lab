# Sixth review of `feat/phase-8-m1-data` (HEAD `58d12b83fb6fc7698341ac27cf035e6daf1d7927`)

**Verdict: request changes before the owner downloads the files.** The code that settles the disputes does what H3 says. I found no way for the price of the witness to be used, and no price shown. The problem is the reception of the files: a file with 29 to 141 missing sessions is accepted as complete, then cannot be valid, and the program refuses to replace it. The rule behind that must be fixed in writing before any file is compared.

| Level | Findings |
|---|---|
| High | 1: missing sessions (H-1) |
| Medium | 5: wrong fund, doubtful prices decided by hand, what the witness really proves, "equal to the cent", and the seal |
| Low | 6 |

**How I checked.** Invented data only, in temporary copies. I did not run the audit on the real data, open any file of `data/`, use the network, open `.env` or change any repository file.

- Full suite, in five parts: 2,083 passed, 0 failed.
- `scripts/check_seals.py`: 87 entries, 0 problems.
- Committed addendum 5: sha256 `54ff2694efab4e6b5e491b816a0114c639c2e6eb37b9b7b0d6a90e07b7df2ff2`.
- 24 errors planted in the new code, run against its two new test files: 21 caught, 3 survived (L-5).
- 250 random mixtures of faults in one invented fund, with the old code, the new code, and the new code with a correct witness.

## 1. Does the code do what addendum 5 says?

**H2 to H4 and H6: yes, except for one reading that needs a decision (H-1).** Differences from the text:

1. **H2.2 and H2.3, stricter.** A control day on which the witness has no price counts as one on which it does not agree. The addendum does not say so. See H-1.
2. **H1, "a row outside those dates stops the program".** The reception refuses the file, writes it down and asks again. The audit does stop.
3. **H1, when a download is repeated.** The text allows it for an incomplete file or another fund. The code also asks again for wrong columns, repeated dates, a value that is not a number, rows outside the dates, or contradictory parts. Each refusal is recorded.
4. **H1, "one file for each fund".** If the site cuts the answer, a fund can have several files. A day in two of them must have the same open and close.
5. **H1, dates.** The files are asked for from 2006-01-01 to 2017-03-31, as written. DBC is counted from 2006-02-28 at the reception, and from its first row in Tiingo in the audit.
6. **H2.1, units.** "More control days" is measured on closes only, and the same units are used for the opens. The splits undone are those of Yahoo, or the resolved ones.
7. **H3, against step 1 of A7.** The witness goes before the high-low test. See L-1.
8. **H3, "a settled price is a resolved price for the rules on steps".** A close that Yahoo does not have, settled for Tiingo, does not explain a step. This is stricter than H3 and follows E2.4.
9. **H4, opens before March 2007.** They are listed with the side of the witness and settle nothing.
10. **H5 is not enforced.** See M-2.
11. **Not in the addendum:** the reception program, the comparison with the other funds already received, the table "with and without the witness", and the counts around the groups.

**The part requested by the owner (control days inside each group and 20 sessions on each side) decides nothing.** It is computed after the failures and the doubtful days are closed, and nothing reads it later. The report says that it is not in addendum 5. One test compares the result before and after changing those days.

## 2. Is it honest? Is it shaped to pass?

**The main fact is stated clearly.** H0 says that the addendum came after the failure, that it is less strict, and that it was decided knowing that. The report repeats it and shows the count without the witness.

H0 leaves out four things worth adding in a dated note or in the report:

- All seven funds failed, and 13 closes and 3 traded opens were doubtful: 11 closes of DBC, 1 of VNQ and 1 of GLD, and 3 opens of VNQ. H0 mentions only the three funds above the limit of closes.
- The exchange dates do not fit in the same way. The groups of DBC and VNQ end the day **before** the move. The group of EEM starts **after** it. The dates also do not explain why the groups of DBC and VNQ start in August 2008.
- The window ends in March 2017 because of where the disagreements were. H1 gives the date, but not that this was the reason for choosing it.
- The witness was the one that could be downloaded, not one chosen for its independence.

**No percentage looks chosen to save a particular fund.** The structure does favour passing. A skeptical reader would say:

- **Validity does not test independence.** Control days are those on which the two sources already agree. See M-3.
- **The limits of A7 now measure something else.** They count what is not settled, not how often the main source is disputed.
- **Few settlements are needed.** To get under the limit of closes, EEM needs 4 of its 29, VNQ 14 of 39 and DBC 44 of 68. The doubtful prices must also be settled.
- **"Both" counts as settled although it chooses nothing.** See L-2.

The honest wording for the report and the card is: "a second source of unknown origin supports this price", not "the price was confirmed".

## 3. Can something wrong pass because of it?

- **The price used was always the one of Tiingo or Yahoo.** I saw no exception in the 250 mixtures.
- **With a correct witness, no wrong close passed.** Of those 250, 77 passed with and without the witness, 94 only with it, and 79 in neither case. In the 171 that passed, no close inside the window was wrong by more than about twice the tolerance of A7.
- **With a witness that copies a wrong source, a wrong price passes.** See M-3.
- **Dividends and splits.** The witness does not change them. A dividend that only one source has, or that both lack, is still caught inside a settled block (there are tests). One with the wrong date in both sources can pass (L-3).
- **Not valid means that it settles nothing.** This works, separately for closes and opens.

## 4. Could a file be cut, wrong or changed without being noticed?

| Case | What happens |
|---|---|
| Up to 5 % of the sessions missing | Accepted. The counts are shown, without a warning (H-1) |
| Two funds swapped | Accepted. The control days of the audit find it (M-1) |
| A fund already received, given again | Refused, unless one close is empty (M-1) |
| Rows outside the dates, or repeated dates | Refused |
| Last row cut in the middle of the close | Accepted with the cut number (L-4) |
| Changed after the reception | The audit refuses it before opening it |
| Changed in Downloads before the reception | **Cannot be noticed.** The sha256 is of what was received |

## 5. Without the witness, is the result the same?

**Yes, as far as I can check without the real data.** In the 250 mixtures, the old and the new code gave the same prices, events and results. The only change was "more than 100", which H6 asks for. The new code also writes the committed `report.md`, byte by byte, from the committed `results.json`. The mixtures did not include resolved events, which only the existing tests cover. I did not produce the real result again.

## 6. Can a price or a return be shown?

**I found none.** The report adds counts, percentages of agreement and which source the witness supports. `witness.json` has names, sha256, rows, dates, times and reasons. Errors show their type and place, not their text. The screen shows a local folder, so do not paste it into the repository.

## 7. What must be solved, and when

**Before the download:** H-1, M-1, and the rule of M-2, all in writing. Seal addendum 5 (M-5).
**Before the audit is run:** M-4, commit and seal `witness.json`, and the wording of M-3.
**Not blocking:** the low findings.

None of this needs a change in the three percentages.

## Findings

### High

**H-1. The reception accepts files that the audit can never accept.**
- **Where:** `src/data/witness.py` (`enough`), `scripts/import_phase8_m1_witness.py` (`receive`, `main`) and `src/fund_audit.py` (`ThirdWitness`).
- **Test:** I used a perfect witness that lacked only some sessions. With 28 missing of 2,831 it is valid for the closes. With 29 it is not, because the missing days count as disagreements (98.97 %). A file without its 100 oldest sessions was received as complete.
- **Why it matters:** H2.2 asks for 95 % of the sessions, but a missing day also counts against the 99 %. In practice the limit is about 99 %, and the 95 % almost never matters. The complete set is then never replaced, although H1 allows an incomplete file to be repeated. The question would come up after the comparison, when the rule can no longer be chosen cleanly.
- **What to do:** the owner decides now what a control day without a price means. Either it counts against the witness, or the 99 % is taken only over the control days that have a price. In both cases, the reception should list the missing sessions by date and ask again **before** the set is closed.

### Medium

**M-1. A file of the wrong fund can block the reception or stay for ever.**
- **Where:** `scripts/import_phase8_m1_witness.py` (`Reception.check`, `main`).
- **Test 1:** I gave the file of EFA when SPY was asked for. The correct file of EFA was then refused every time with "it has the prices of SPY". The wrong file was the first one, and the program has no way to remove it.
- **Test 2:** with SPY and EFA swapped, both were accepted. The audit would find it, but the complete set cannot be replaced.
- **Test 3:** the file of SPY given as EFA was accepted because one close was empty. `same_prices` treats two empty prices as different.
- **What to do:** let the owner discard a received file, with a record of it. Ignore empty prices in the comparison. Write now what happens if the audit shows that a file is of another fund: who decides, which file is repeated and how it is recorded.

**M-2. A price that the witness does not settle can still be decided by hand.**
- **Where:** `src/fund_audit.py` (`ask_owner`).
- **Test:** the witness agreed with neither source on a doubtful close. An entry in `resolutions.json` chose Tiingo and the fund passed.
- **Why it matters:** H5 says that if a doubtful price stays, M1 stops there. A7 lets the owner decide it. After the comparison, one or two such days could be all that separates a fund from passing.
- **What to do:** write before the comparison which rule governs. If it is H5, the program should refuse those entries when there is a witness.

**M-3. A copy of either source is always valid and settles everything.**
- **Test:** I made one source wrong on 60 closes in a row, and the witness an exact copy of it. The witness agreed on 100 % of the control days, settled the 60 days for the wrong price, and the fund passed. It happened with Tiingo and with Yahoo as the wrong source.
- **Why it matters:** this is not a code error. H4 admits that the origin may be shared, but no result depends on it. If the witness shares its origin with one source, the rule will nearly always let the funds pass.
- **What to do:** say it in those words in the report and in the card. No new threshold is needed.

**M-4. "Equal to the cent" gives a false low count if the prices come adjusted for splits.**
- **Where:** `src/fund_audit.py` (`ThirdWitness.side`).
- **Test:** I used an invented EEM with a 3-for-1 split in 2008. The witness had the same prices as Yahoo, adjusted for the split and rounded to cents. Of 124 days in the group, only 44 counted as equal to the cent. With raw prices, all 124 did.
- **Why it matters:** this count is the main sign of a shared origin, and EEM is one of the three groups. A low number would look like independence. Settling is not affected.
- **What to do:** compare in the units in which the file came, or add a warning in the report when the units are "adjusted for splits".

**M-5. Addendum 5 is not sealed.**
- **Where:** `experiments/sealed-files.json` and `.claude/settings.json`.
- **What to do:** the owner seals it before the download, and `experiments/phase-8-m1-audit/witness.json` before the audit is run.

### Low

- **L-1. The witness wins over the high-low test.** A close of Tiingo 9 % away from Yahoo and outside both ranges was used because the witness agreed with it. Without the witness, A7 chose Yahoo. It follows H3, and the first audit had no price outside its range, so I expect no effect on the closes and traded opens of today. The same happens on a day that Yahoo does not have.
- **L-2. "Both" can remove a fund from the limit without deciding who is right.** In my test, 60 closes that differed by 0.08 % were all settled as "both". On the real list, 9 closes of EEM differ by 0.1 % or less, and EEM needs only 4 to get under its limit. The report shows this count, and it should be read.
- **L-3. A dividend with the same wrong date in both sources can pass inside a settled block.** I moved one by five sessions and the fund passed. Without the witness, the fund failed only because of the limit. In the groups of VNQ and DBC, the check of 2008 with the issuer covers it. The group of EEM is in 2007 and has no such check. It needs both sources to be wrong.
- **L-4. A row that was cut is not noticed.** A last row that ended inside the close was read as 20 instead of 20.54, and one without a close was read as empty. Requiring six fields in each row would solve it.
- **L-5. Three planted errors survived the two new test files.** They were: choosing the units with the opens, preferring adjusted prices in a tie, and removing the exclusion of impossible events from the H6 message. The code is right today. The first deserves a test.
- **L-6. The new audit will write over the report of the first one.** It stays in Git, and the new report quotes its commit. Keep that commit in the text of the pull request.

## What looks good

- The addendum was committed before the code, and both before the files exist.
- The audit uses only files whose sha256 are committed, and checks them before opening any.
- The report puts the results with and without the witness side by side.
- Exact limits are tested on both sides.
- The diff has no secrets, data files or local paths. No signal or return is computed, so look-ahead in a rule, costs, benchmarks and overfitting do not apply yet.

## What I could not check

- The real data, and the result of the first audit from them.
- The site: that the address works, which columns and units it sends, whether it cuts the answer, and where its closes come from.
- That nobody saw a price while the rows of DBC were counted, and the exchange dates of H0.
- That addendum 5 is the text the owner approved. Its sha256 is above for the comparison.
- Any change made by hand to a file before the program receives it.
