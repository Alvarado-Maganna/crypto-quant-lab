# Seventh review of `feat/phase-8-m1-data` (HEAD `bbed16f1daed1e3521d4b8ed80c6b4bde1803c73`)

**Verdict: approve for the download, once the owner has sealed addendum 6. One point must be settled in writing before the audit is run (M-1).**

The code does what addendum 6 says, apart from the small differences in section 1. I found no way to lose or replace a received file without a record. I found no price or return shown, and the result without the witness did not change.

| Level | Findings |
|---|---|
| High | 0 |
| Medium | 2: a file below 50 % is always called "of another fund" (M-1), and the seal of addendum 6 (M-2) |
| Low | 9 |

**How I checked.** I used invented data only, in temporary copies. I did not run the audit on the real data, open any file of `data/`, use the network, open `.env` or change any repository file. I did read the committed `results.json` and `resolutions.json` in `experiments/phase-8-m1-audit/`.

- **Full suite, in four parts:** 2,130 passed, 0 failed.
- **Seals:** `scripts/check_seals.py` gives 88 entries, 0 problems.
- **Addendum 6:** the committed text has sha256 `750ef909e954aaa6d0ef3428e7129a28f2d6e9fbe2f0d760c4bdb2e5d7e6d37e`.
- **Planted errors:** 24 in the changed code, run against the two witness test files. 23 were caught and 1 survived (L-8).
- **Without the witness:** 200 random mixtures of faults, with the code of `ffe03550f6b318057aab3324865fb674e22bc5f0` and with the current code.
- **Reception:** one session with two swapped funds, a cut file and several discards. I interrupted it before and after each of its 71 disk operations (142 cases) and then resumed it.

## 1. Does the code do what addendum 6 says?

**Yes for J1 to J7.** These are all the differences and readings I found:

1. **J1, window of DBC.** The reception counts its sessions from 2006-02-28. The audit counts them from its first row in Tiingo. See L-1.
2. **J1, missing opens.** Fewer than 95 % of the opens gives a warning. It does not refuse the file. This fits the text, which lets the owner decide.
3. **J2.1, reasons.** Only "incomplete" and "of another fund" can be chosen. The program does not check that the reason is true. See L-5.
4. **J2.1, "only its dates".** The whole range that was asked for that file is asked for again, not only its missing days.
5. **J2.1, after `close`.** If Windows does not allow the folder to be renamed, the set is not closed yet, and the next run still allows a discard. It is recorded, and nothing can have been compared.
6. **J2.2, units.** Each file is measured in its own better units. The fund as a whole uses one kind of units.
7. **J2.2, a file without control closes.** It has no percentage and is not marked as below 50 %. This could only happen with a very short part.
8. **J2.2, the cause.** The report states that a file below 50 % is of another fund. The rule says the same, but it is not always true. See M-1.
9. **J3.** Every entry of `days` is refused, also for days after March 2017 and for prices that are not in doubt. This is the simple reading and it is stricter.
10. **J4.** The report has the wording. The card of E1 does not exist yet.
11. **J7, "equal to the cent".** It means a difference of at most half a cent after rounding to four decimals. If the file is adjusted for splits, the cent is a cent of the adjusted price.

J5 has tests for its three points. J6 is in the report, and its counts match the committed result: 13 closes (DBC 11, VNQ 1, GLD 1), 3 opens of VNQ, and a last disagreement on 2017-03-20.

## 2. The findings of the sixth review

| Finding | State |
|---|---|
| H-1, missing sessions | **Solved.** Coverage and agreement are measured apart, and the missing dates are shown before closing |
| M-1, wrong fund | **Solved before closing**, with a discard that is recorded. After closing there is a written rule, and the code for it is left for later on purpose. See M-1 below |
| M-2, doubtful prices by hand | **Solved.** The program refuses those entries. See L-7 |
| M-3, a copy of one source | **Accepted in writing (J4)** and said in the report. The card is still to be written |
| M-4, equal to the cent | **Solved**, with a test that uses a 3-for-1 split |
| M-5, seal | Addendum 5: **solved**. Addendum 6 and `witness.json`: **open** (M-2 below) |
| L-1, the witness before the high-low test | **Accepted in writing (J5)**, with a test |
| L-2, "both" | **Accepted.** It is counted apart in the report |
| L-3, a dividend with the same wrong date in both sources | **Open.** Addendum 6 does not mention it. It can wait |
| L-4, a row that was cut | **Solved** |
| L-5, planted errors that survived | The one that deserved a test, the choice of units, **now has one**. I did not repeat the other two |
| L-6, the first report | **Solved in the report**, which shows the commit. It must also go in the text of the pull request |
| What H0 left out | **Solved (J6)** |

## 3. Is a rule shaped so that the funds pass? Is there a choice left?

**I found no rule aimed at a particular fund.**

- **J1 is less strict than the earlier code for the closes, and the addendum says so.** A perfect witness that lacks 29 to 141 of 2,831 sessions is now valid. A disputed day without a price is still not settled, so a missing price cannot help a fund directly.
- **J1 is stricter for the opens,** which had no minimum coverage.
- **J3 is stricter.** It removes the largest choice that was left after the comparison.
- **J2.2 leaves one choice after the comparison:** whether to repeat a file below 50 %. It can only help a fund, because its witness was not valid. It is narrow: one file, once, in writing, with a commit, and the first one is kept. M-1 explains what is still unclear.
- **Before closing,** the owner sees which sessions are missing, and the dates in dispute are public. Someone could ask again because a missing day is one of those. This shows nothing about who is right, and it is recorded. I accept it.

## 4. Can the reception lose, mix up or replace a file?

- **Lose or replace: I found no way.** In the 142 interruptions, every file announced as received was in the final set or in the list of discarded files. The sha256 of the disk always matched the record. A name is never used twice.
- **Mix up: yes, two funds can still be swapped.** The program cannot see it if neither is known to be wrong, and the closing table does not show it. The audit does, with the percentage of each file. See also L-4.
- **By hand:** the program cannot notice a file changed in Downloads before it is received. Nor can it record somebody deleting the folder in `data/` before `witness.json` is committed.

## 5. Without the witness, is the result the same?

**Yes, as far as I can check without the real data.** The 200 mixtures gave identical results, prices and events, or the same error (49 cases). They included missing days, decisions by hand and resolved events. The code also writes the committed `report.md` again, byte by byte, from the committed `results.json`.

## 6. Can a price or a return be shown?

**I found none.** The new texts have counts, percentages of days, dates, file names and sha256. Messages about bad files do not repeat their content. The screen shows a local folder, so do not paste it into the repository.

## 7. What must be solved, and when

**Before the download:**
- Seal addendum 6 (M-2).

**While downloading.** These need no change of code, but they cannot be repaired after writing `close`:
- Compare the fund in the address with the fund of the file, every time. After a discard, follow the address on the screen.
- If DBC lacks more than about 120 closes or opens, ask for it again before closing (L-1).
- Do not open the files in the incoming folder with Excel (L-3).
- Keep the Downloads copy of anything discarded (L-5).

**Before the audit is run:** M-1, and commit and seal `witness.json`.

**Later:** the card of E1 (J4), the text of the pull request (L-6 of the sixth review), and the other low findings.

## Findings

### High

None.

### Medium

**M-1. A file below 50 % is always called "of another fund", and that can be false.**
- **Where:** J2.2, and `src/fund_audit.py` (`ThirdWitness`, `witness_overview`, `witness_section`).
- **Test:** I gave the right file for each of the seven funds, with invented prices adjusted for dividends. All seven agreed on 0 % of the control closes. The report said "so they are of another fund" and that they can be asked for again.
- **Why it matters:** the units of the site are not known yet. If its prices are adjusted in another way, the report would give a false cause. It would also open the only repetition allowed after the comparison.
- **What to do, before the audit is run:** write down that a file is repeated only if there is evidence of another fund. For example, it agrees with the Tiingo closes of one of the other six. Also write what happens if the second file is below 50 % too. Until then, the report should say "below 50 %: it may be of another fund, or adjusted in another way". No percentage needs to change.

**M-2. Addendum 6 is not sealed.**
- **Where:** `experiments/sealed-files.json` and `.claude/settings.json`.
- **What to do:** the owner seals it before the download, and `experiments/phase-8-m1-audit/witness.json` before the audit.

### Low

- **L-1. The reception and the audit can disagree about DBC.** The reception expects 2,793 sessions, and the audit 2,809 if DBC starts on 2006-02-03. If the file has no rows in February 2006 and lacks about 125 to 139 more sessions, the reception gives no warning and the audit says it is not valid. I saw it in a test with 126 to 139, where DBC starts one session later. It is unlikely.
- **L-2. An interruption during the final cleaning leaves copies in Downloads.** If it happens after `witness.json` is written, the next run says that the set is complete and does not delete or mention them. Nothing is lost. The owner deletes them by hand.
- **L-3. A damaged file in the incoming folder blocks everything.** The program refuses to start, so that file cannot be discarded. It is safe, but it needs a decision of the owner or a change of code.
- **L-4. A discard in the middle of another fund can cause a swap.** I discarded EFA while EEM was being asked for, and then gave the right file of EFA. It was received as EEM, because the prices of EFA were no longer there to compare. The audit would find it.
- **L-5. The discarded file itself is not kept.** Only its sha256, dates and reason stay, so nobody can check the reason later unless the copy in Downloads is kept.
- **L-6. L-3 of the sixth review has no written answer.** A dividend with the same wrong date in both sources can still pass inside a settled block.
- **L-7. J3 depends on `witness.json` being in the last commit.** If someone removed it after the comparison, decisions by hand would be possible again. Git would show it, and EEM, VNQ and DBC would be above their limits again, so M1 would not pass that way.
- **L-8. One planted error survived.** If the report counted "both" for a fund where the witness is not valid, no test would fail. The code is right today, and it only affects the text.
- **L-9. Style.** `witness_overview` has a line of about 200 characters, and there are two blank lines inside the class `Reception`.

## What looks good

- The addendum was committed before the code, and both before the files exist.
- A discard is written down before the file is deleted, and an interruption in between is finished in the next run.
- Only the exact word `close` closes the set.
- The limits of J1 and J2.2 are tested on both sides, and the thresholds are written once with their rule.
- The report puts what weakens the witness next to the result.
- The diff has no secrets, data files or local paths. Dates are in UTC. No signal or return is computed, so look-ahead in a strategy, costs, benchmarks and overfitting do not apply yet.

## What I could not check

- The real data, and the result of the first audit from them.
- The site: its address, columns, units, whether it cuts the answer, and where its closes come from.
- Whether anybody opens or compares the files by hand before closing the set.
- The guess about the exchange dates in J6. I only compared its counts with the committed result.
- That addendum 6 is the text the owner approved. Its sha256 is above for the comparison.
- An interruption by a power cut in the middle of writing a file. I only stopped the program before and after each operation.
