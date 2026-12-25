# Eighth review of `feat/phase-8-m1-data` (HEAD `2d51bf63c668e776ddf7e12ffd665355152c87b5`)

**Verdict: approve. The owner can run the second audit now; no code change is needed. I recommend writing one sentence first, about the split of EEM (M-1).**

The code does what addendum 7 says. I found no rule shaped so that the funds pass, and no price or return shown.

| Level | Findings |
|---|---|
| High | 0 |
| Medium | 1: the count of EEM can change after its split is settled, and no rule says which count is final |
| Low | 7 |

**How I checked.** I used only invented data, in temporary copies. I did not run the audit on the real data, open any file of `data/`, use the network, open `.env` or change a repository file. I did read the committed `report.md`, `resolutions.json` and `witness.json`, and parts of `results.json`, in `experiments/phase-8-m1-audit/`.

- **Full suite:** 2,155 passed, 0 failed, in 15 min 11 s.
- **Seals:** 91 entries, 0 problems. The bytes in Git of addendum 7 have sha256 `9ed6cff87bb880896844ea8c702d1a6d4cb642d1f08247ae619409f3bc2fe120`. Those of `witness.json` have `37333667f53f2ec025711414b1035368b3dba419f51f428497e945ced517d92b`.
- **Planted errors:** 23 in the changed code. All 23 were caught by the two witness test files.
- **Without the witness:** 60 random mixtures of faults, with the code of `97d4f879ab7dc1e915c9604875ea1f0898423957` and with the current code. Prices, events and results were identical once two things were set aside: the doubt of EEM for 2007 (K3) and the new field with the number of addenda.

## 1. Does the code do what addendum 7 says?

**Yes for K1, K2 and K3.** K4 and K5 need no code. These are all the differences and readings I found:

1. **K1, units.** A file is tried in the two units of the *other* fund, and the better one counts. The addendum does not say it, but it follows H2.1.
2. **K1, two funds.** If a file matched two funds, the report would name both. This is not realistic.
3. **K1, no minimum number of days.** See L-3.
4. **K1, what is shown.** For a file below 50 %, the report also gives its counts against each of the other six funds. K1 asks for counts of days, so this fits. A file at 50 % or more is not compared with the others.
5. **K2 is only text.** The "once" is not enforced, because the code to repeat a file does not exist. This is as J2.2 says.
6. **K2 appears for any file below 50 %,** also when that file cannot be repeated.
7. **K3** applies with and without the witness. An error in 2007 opens every year of EEM, as A8 says.
8. **Rows on days that are not sessions** are counted for each fund and never used. This is not in addendum 7. The owner asked for it apart.
9. **`results.json` has a new field, `addenda`,** also without the witness. It decides nothing.

**State of the seventh review**

| Finding | State |
|---|---|
| M-1, "of another fund" | Solved by K1 and K2 |
| M-2, seals | Solved: addendum 6, addendum 7 and `witness.json` are sealed |
| L-1, first day of DBC | No longer a risk, as far as the row count shows: 2,809 rows from 2006-02-03, the number of sessions the audit expects |
| L-6, a dividend with the same wrong date | Solved by K3 for the EEM group. F3 lists the closes beside an ex-date |
| L-8, "both" | Solved, with a test that catches the error |

## 2. Is a rule shaped so that the funds pass? Is a choice left?

**No rule is shaped that way.**

- **K1 is stricter than J2.2:** there must now be evidence of which fund the file belongs to.
- **K3 is stricter:** it adds a year to check.
- **K2** closes the way to a third file or a fourth source.

**One choice is left after the comparison:** whether to repeat a file that K1 identifies. It can only help that fund, because its witness was not valid. It is narrow: one file, once, in writing, with a commit, and the first one is kept. I accept it.

## 3. Do the commits show the order?

**Yes.**

| Step | Commit | Time (UTC-6) |
|---|---|---|
| Addendum 5 | `7742ed251b87a25f1eb78f6b1c21831662df9ca4` | 20:02:02 |
| Addendum 6 | `3cc4698ebf5742d6c547ab6a637eaf4c00df2210` | 20:53:04 |
| Addendum 7, with the seals of 6 and 7 | `260249e87fe103c65a329490b4d6b4e56bd2c053` | 21:50:43 |
| Reception, from `witness.json` | no commit | 21:51:06 to 21:55:19 |
| `witness.json` committed | `97d4f879ab7dc1e915c9604875ea1f0898423957` | 21:55:28 |
| `witness.json` sealed | `7bf05aecf91eeed5afc54d5d1504ef3db6f0645b` | 21:57:03 |
| Code of K3 | `8ace4e8aadfeeaf6dd53b3fb5bb5eef9c63ff3f1` | 22:03:05 |
| Code of K1 and K2 | `2d51bf63c668e776ddf7e12ffd665355152c87b5` | 22:03:06 |

- **The strongest evidence:** `witness.json` says that every file was received with commit `260249e87fe103c65a329490b4d6b4e56bd2c053`, which already holds the three addenda.
- **The local log of pushes agrees.** Addendum 7 was pushed at 21:50:55, before the reception began.
- **No comparison is recorded.** The committed report, results and run record are still those of the first audit.
- **The limit:** all these times come from the clock of one computer. Git cannot prove that nobody compared the files by hand.

## 4. Can the second audit give a wrong result, or need a decision after it?

I found no error in the code that would give a wrong result.

**What to know before reading it:**

- **The report will say "M1 STOPS", whatever the witness says.** `resolutions.json` is empty, so the years of the issuer, several gaps and the split of EEM are still pending. In a test with a perfect witness and no issuer record, all seven funds failed.
- **What is final under H5 and J3** is a fund above a limit of A7, or a doubtful *close* or *open*. Doubts marked "event" or "issuer" are pending work.
- **M-1** is the one case where these two are mixed.

## 5. Can a price or a return be shown?

**I found none.** The new texts have only counts, percentages of days, file names and fund names. A test runs the whole program with two swapped files and looks for prices in the screen, `report.md`, `results.json` and `run.json`. The diff has no secret, data file or local path with a user name.

## 6. Can the owner run it now?

**Yes.**

**Before (recommended, no code):** write the sentence of M-1.

**Just after:** commit the result as it is, before adding any resolution. The program writes over the files of the first audit, which stay in Git at `b677531c80c5247ce157d54556a7926e869abc28`.

**Can wait:**
- the records of the issuer, including EEM 2007;
- the code to repeat a file, only if K1 identifies one (L-1);
- the card of E1 with the wording of J4;
- the text of the pull request, which must keep the first audit in sight;
- the other low findings.

## Findings

### High

None.

### Medium

**M-1. The count of EEM can change when its split is settled, and no rule says which count is final.**
- **Where:** `src/fund_audit.py`, `audit_fund` (the variable `undone`), with B2 of addendum 1 and H5 of addendum 5.
- **What happens:** the first audit left the split of EEM on 2008-07-24 doubtful, because the factors of the two sources differ. Until it is settled, the factor of Yahoo converts the prices of Yahoo before that day. It also converts those of the witness, if its file is adjusted for splits. Once the issuer settles it, the settled factor is used and the disagreements are counted again. The group of EEM is before that day.
- **Test:** with invented prices and a factor wrong by 0.04 %, a fund without the witness had 30 disagreements (limit 25) and failed. After the split was settled it had 0. With a valid witness it was within the limit both times.
- **Why it matters:** EEM had 29 disagreements with a limit of 25. H5 says that M1 "stops there" if a fund is above a limit. If EEM came out slightly above it, someone would have to decide, after seeing it, whether the stop is final.
- **How likely:** low. A large error in the factor would have given hundreds of disagreements. It is also not a free choice, because the factor must be that of the issuer.
- **What to do:** before the run, write that the count of EEM is judged after its split is settled with the issuer. Settling the split first also works.

### Low

- **L-1. Repeating a file has no written procedure yet.** `witness.json` is sealed, and the audit accepts only the files it lists. A second file would need new code, a new record and a change of the seal. Two swapped funds would mean two repetitions, although the right prices are already there under the wrong names. It is left for later on purpose.
- **L-2. Some files have rows on days that are not sessions.** `witness.json` alone shows it. There are 2,831 sessions, so SPY and VNQ (2,835 rows each) have at least 4 such rows, EFA and IEF (2,833) at least 2, and EEM (2,832) at least 1. The report gives the count and no dates. They change nothing, and a file with all its dates moved by one session came out as not valid in my test.
- **L-3. K1 has no minimum number of days.** A file with a single control close was identified as another fund by that one day. It cannot matter with the files received, because each fund has one file with about as many rows as sessions.
- **L-4. `witness.json` names only addenda 5 and 6 in `rules`.** The list is fixed in `scripts/import_phase8_m1_witness.py`. The commit written beside it does contain addendum 7. Do not edit the sealed file; mention it in the pull request.
- **L-5. The first lines of the report do not separate what is final from what is pending.** "M1 STOPS" is the same for both. The reason is in the section of each fund.
- **L-6. The K2 paragraph can confuse.** It speaks of "a second file" also when the line above says that the file is not repeated.
- **L-7. Style.** `src/fund_audit.py` still has a line of about 200 characters in `witness_overview`, and in the report some sentences start in lower case after a full stop.

## What looks good

- The new rules are stricter than the ones they replace, and they were pushed before the reception began.
- The 50 % and 99 % limits are written once, with their rule, and are tested on both sides.
- Seven right files adjusted for dividends are no longer called "of another fund".
- The two code commits are small, and each one covers its own rules.
- No signal, weight or return is computed, so look-ahead in a strategy, costs, benchmarks and overfitting do not apply yet. Dates are in UTC.

## What I could not check

- The real data and the files of the witness: their units, their adjustment, or whether two funds are swapped.
- What the factors of the EEM split are in each source. The report only says that they differ.
- Where the closes of the site come from, and whether they copy one of the two sources (J4).
- Whether anybody opened or compared the files by hand, and whether the computer clock was right.
- The state of the branch on GitHub. I only read the local log of pushes.
- That addendum 7 is the text the owner approved. Its sha256 is above for the comparison.
