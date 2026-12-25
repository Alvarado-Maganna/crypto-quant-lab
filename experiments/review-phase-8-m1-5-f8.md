# Fifth review of `feat/phase-8-m1-data` (HEAD `15f788e7baf06791c1573d01184c7b4f58283fd4`)

**Verdict: approve the code. The audit can be run on the real data once the pending seal is applied (M-1).** I found no high finding and no error in the code that must be fixed first.

| Level | Findings |
|---|---|
| High | none |
| Medium | 1, a pending step and not a code error: the seal of addendum 4 and `download.json` |
| Low | 6: two small gaps in the tests and four limits to know when reading the report |

**How I checked.** I used invented data only, in temporary copies. I did not run the audit on the real data, open any file of `data/`, use the network, open `.env` or change any repository file.
- Full suite: 1,948 passed. The two Phase 8 M1 test files alone: 373 passed.
- `scripts/check_seals.py`: 85 entries, 0 problems.
- Committed addendum 4: sha256 `83d6ccf6fdb99e6cd2516a785b9291309e5bc5c48f84615a917db44f9c5160e1`.
- I planted 25 errors in the new code. The tests caught 22, and 3 survived (L-1 and L-2).
- I ran 500 random mixtures of faults around one ex-date of one invented fund, with a simple program answering as issuer and owner. There were no crashes. None of the 442 that passed had an adjusted price more than 0.11 % wrong before the damaged days. The other 58 did not pass. I re-ran 300 of the same cases and read the ones that stayed blocked. The causes were wrong or repeated answers of my program, impossible invented adjusted closes, days missing in both sources, or the refusal of F2.2.

## 1. Findings R1 to R7

I ran the cases of R1, R2, R3, R5, R6 and R7 on the code of `4814d95` and on the code of today. I ran R4 only on the code of today.

| Finding | State | What I saw |
|---|---|---|
| R1 | **Solved** | An amount 19 % too high, and the small dividend typed 2.5 times larger, passed before. Now both are doubtful, with "matches neither source". An amount 0.4 % off still matches and 0.6 % off does not, as A8 says |
| R2 | **Solved** | The invented dividend of 2.00 beside a confirmed event passed before. Now the fund does not pass. The same happens with 0.50, 0.20 and 0.12. One of 0.08 (less than 0.10 % of the price) passes, as F2.1 allows |
| R3 | **Accepted in writing (F3)** | Both late dividends still pass, and both are now listed at the start of the report |
| R4 | **Solved** | With the report and `run.json` committed but not the resolutions, `--save` is refused |
| R5 | **Solved** | The unnecessary gap and the confirmation without an event are refused with a message |
| R6 | **Solved** | A ticker or a name saved as "None" gives a doubtful fund, and the owner can settle it. A really different ticker still fails |
| R7 | **Solved** | The planted error (accepting an adjusted close of 0) is now caught |

None is open.

## 2. Does the new code do what addendum 4 says?

**Yes in substance.** These are the differences I found. None lets a wrong fund pass more easily than the text does, except where I say so.

1. **F1, tolerance.** For Yahoo, the 0.5 % is taken over the amount of Yahoo. D2, point 7 takes it over Tiingo. The effect is tiny.
2. **F1, what is compared.** The dividend and the split must match the same source. If the dividend matches only Tiingo and the split only Yahoo, the answer is "neither" and a confirmation is needed. A payment against no payment never matches, even below 0.001 USD.
3. **F2.1, second convention.** The code also uses the close of the ex-date as Tiingo sent it, or the resolved one if Tiingo sent no valid close. A day without a row in Tiingo counts as a day without an event. The addendum names only the previous close.
4. **F2.1, where the step is measured.** Closes that were resolved are skipped, so the step can cover more than one session.
5. **F2.1, a step that cannot be measured.** If the ratio is missing on one side, the 0.10 % cannot be checked. The confirmation is then enough, as in E2.2.
6. **F2.2, stricter.** The confirmation is also refused if another event lies in the same stretch of resolved closes. An event of Tiingo that was resolved to nothing also counts as "another event".
7. **F2.2, only known events count.** See L-3.
8. **F2.2, order in the report.** The case goes first only after the owner confirms it. See L-4.
9. **F3, which closes.** It includes closes sent to A7 only for their range or volume, even if both sources agree. It does not include a day without a witness, where the price of Tiingo simply stays. In my test, a late dividend beside such a day was caught as a step.
10. **F4, R5.** One refused entry stops the whole audit, and no report is written for any fund. After a correction, the owner may have to delete a gap or a confirmation that is no longer needed. The message names it.
11. **F4, R6.** The program cannot check that `source` is a record of the issuer. The decision goes in the `names` list.
12. **Not in the addendum.** The audit accepts only files whose sha256 are in the committed `download.json`. The rename of the final prices is tried again for up to 15.5 seconds. The report starts with the section "To read first". The first and third make the audit safer or clearer, and the second only affects saving.

No constant with a threshold changed.

## 3. The download

- **Did the download code change? No.** `src/data/funds.py` and `scripts/download_phase8_m1.py` are the same Git objects as at `4814d95`. The script imports some functions from `src/fund_audit.py`, and those did not change.
- **Can the audit change, move or delete the downloaded data? I found no way.** I ran an audit, a commit and a `--save` while recording every write, rename and deletion inside the invented `data/phase8_m1`. There were none. The files, their times and the log of attempts stayed the same.
- `--save` writes only in `data/phase8_m1_audited` and its temporary `.partial` folder.
- An extra file (I tried `desktop.ini`) or a changed manifest makes the audit refuse. It does not repair or delete anything.
- `download.json` lists 29 files with sha256, rows and dates, and the three attempts. It has no price and no local path.

## 4. Can a price or a return be shown?

**I found no price and no return printed.**
- I made a report with many faults at once and compared each decimal number in it with the invented prices and amounts. The only match was `0.596`. It is the expected percent difference of the close that I changed, and matches one amount by chance.
- In the report, the only decimal numbers that come from the data are the differences in percent. Amounts never appear, only "matches: Tiingo", "Yahoo", "both" or "neither".
- `resolutions.json` will have amounts of the issuer. D2, point 8 allows it.
- Errors show their type and the line of code, never their text.
- L-5 is a rare case in which a price could be worked out.
- The screen shows the full path of the local folder. The files to commit do not. Do not paste the screen in the repository.

## 5. Before the audit is run on the real data

**Only M-1.** The low findings can wait, because the audit can be run again and none of them changes a threshold.

A first audit that says "M1 STOPS" is expected. `resolutions.json` is empty, and 2008 and 2020 must be checked with the issuer for the seven funds.

## Findings

### High
None.

### Medium

**M-1. Addendum 4 and `download.json` are not sealed.**
- **Where:** `experiments/sealed-files.json` and `.claude/settings.json`.
- **Why it matters:** they hold the rules of the audit and the list of the data to be audited. Without the seal, a later change to them would not be noticed by the control. They should be locked before anyone sees a result.
- **What to do:** the owner applies the seal, and then the audit is run.

### Low

**L-1. The F3 list is not tested for a date that only Yahoo has.**
- **Where:** `src/fund_audit.py:1004`.
- **Test:** I removed the dates of Yahoo from that list and all the tests of the audit passed. The code is right today.
- **What to do:** add a test with a dividend that only Yahoo sends, resolved to nothing, beside a resolved close.

**L-2. Two other protections have no test of their own.**
- **The manifest.** Without the comparison of the sha256 of `manifest.json` (`scripts/run_phase8_m1_audit.py`, `check_download`), all tests pass. The manifest holds the ticker and the name of each fund. I changed only a name, and the code refused it, so it works today.
- **"Another event" of F2.2.** If the events of Tiingo that were resolved to nothing stop counting (`src/fund_audit.py:972`), all tests pass.

**L-3. A confirmation of F2.2 can still hide a dividend that neither source has.**
- **Test:** the factor of Tiingo was impossible, the close of the ex-date was also resolved, and a real dividend of the next session was missing in both sources. The fund **passed** after the confirmation. Without the resolved close, it did not pass.
- **Why:** the step cannot be measured, and the program cannot know about an event that nobody sent. It follows the text of F2.2, was already so before this change, and needs several rare faults together.
- **What to do:** if the report has a line "CONFIRMED STEP THAT CANNOT BE MEASURED", check with the issuer that the sessions beside it had no payment.

**L-4. The impossible factor is not announced before the confirmation.**
- **Where:** `src/fund_audit.py:969-975`.
- **Test:** without the confirmation, the report says only "step with the resolved event: REMAINS". The owner is not told that the size of the step cannot be checked, which is what matters when deciding.
- **What to do:** say it in that line, or read the first section again after confirming.

**L-5. A very large difference in percent could let someone work out a price.**
- **Where:** `src/fund_audit.py:854`. This code did not change.
- **Why:** the difference has three decimals. If one source sent a close of a few cents instead of about 100 dollars, the percent would have many digits and only a few prices would fit. D4 accepts that the percent "narrows the price a little", and here it narrows it a lot.
- **What to do:** if such a line appears, look at it before committing the report. Showing "more than 100" would be enough.

**L-6. Some controls are not complete.**
- A decision in `names` or `issuer_years` that is not needed is still accepted in silence. By reading the code, the same is true of `rate`. F4 asks to refuse only gaps and confirmations.
- `download.json` has the sha256 of the log of attempts, but the audit does not compare it. The log is copied to `run.json`, so a change could be seen there.

## What looks good

- The data to audit were fixed in a commit before any result was seen.
- A confirmation now has a measured limit. It no longer covers whatever is beside it.
- The new tests have the case that passes and the one that does not.
- If Windows blocks the rename for a moment, saving now waits and tries again, and leaves nothing half done.
- The diff has no secrets, data files or local paths.
- No signal or return is computed, so costs, benchmarks and overfitting do not apply here.

## What I could not check

- The real data, the manifest and the log of attempts. I did not compare the sha256 of `download.json` with the real files, or confirm that nobody opened them.
- How many cases by hand the real data will give, and which dividend convention Tiingo uses.
- That addendum 4 is the text the owner approved. I give its sha256 above for the comparison.
- The new seal files, which are not in this branch.
- A folder blocked by Windows for real. I only ran the test that imitates it.
