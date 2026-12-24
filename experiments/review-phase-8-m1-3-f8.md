# Third review of `feat/phase-8-m1-data` (HEAD `51bafcbc64b0cf5a6d603b8003578cebbeb40645`)

**Verdict: approve the code for the single download. Request changes before the audit is run.**
- I found **no finding of the first group of E5**, so no code needs to change before the download.
- **One step is still pending before the download: the seal (M8 / D5).** The rules and addenda 1, 2 and 3 are in neither `experiments/sealed-files.json` nor `.claude/settings.json`. It is not one of the two kinds of E5, but D5 orders it. D5 names "both addenda", so addendum 3 must be added too.
- I found 7 new findings, all low and all in the second group of E5 (before the audit).

**How I checked.** I used invented data only, in temporary clones. I used no network and no `--launch` against the real sources. I did not open `.env` or change any repository file.
- Full suite: 1,889 passed. The two Phase 8 M1 test files: 314 passed.
- `check_seals.py`: 81 entries, 0 problems.
- Committed addendum 3: sha256 `df8dd1bb7927ec6e27d18e9aae70692c4b4b8583ff9e863bf1a0a02d482431be`. The rules file is the same as at `d8ab69f`, and addendum 2 has the sha256 that the second review quoted.
- I planted 24 errors on purpose in the new code. 23 were caught and 1 survived (R7).

## 1. Findings N1 to N12

| Finding | State | What I saw when I repeated its case |
|---|---|---|
| N1 | Solved | With a dividend of 500 in EFA, the download is `complete` and the saved adjusted close is whole. The audit marks the date "impossible factor". With the amount of the issuer the fund passes and `--save` works. A close divided by 1,000 is covered by tests that I read and ran |
| N2 | Solved | High, low and volume empty in Tiingo, and the same in Yahoo: `technical failure`, "0 of 5009", nothing saved |
| N3 | Solved for its case | Ten times the true amount: `REMAINS`, doubtful, and the audit saves no prices. Small typing errors still pass: R1 |
| N4 | Solved for its case | Zero volume on the true ex-date: the fund does not pass. The part that addendum 3 allows is R3 |
| N5 | Solved | The dividend of 3.00 beside a close resolved as `kept` is refused |
| N6 | Solved | Two payments ask for every year; three do not |
| N7 | Accepted in writing (E4) | A planted `capitalGains` event is still saved only by kind and date |
| N8 | Solved as E1.3 asks | The `started` line has the commit. The program still does not compare it with what the decision says |
| N9 | Solved in its main part | A gap confirmed as empty with a payment inside is refused. An unnecessary gap decision is still accepted: R5 |
| N10 | Accepted (E4) | 250 days without an adjusted close gave 250 doubtful items |
| N11 | Accepted (E4) | `12/01/2025` gives `technical failure`, and nothing is saved |
| N12 | Solved | I repeated its three surviving changes, and a test now catches each one |

That is 9 solved (N1 to N6, N8, N9, N12) and 3 accepted in writing (N7, N10, N11). None is open as it was written.

## 2. Does the code after `ff02fa8` do what addendum 3 says?

Yes in substance. E1.1, E1.2, E1.3 and E2.4 match. These are all the differences I found:

1. **E2.1.** The cause "impossible factor" is also accepted if the factor was impossible only with the raw close of Tiingo, before that close was resolved (`src/fund_audit.py:836-843`). It is useful when the issuer answers first, but the addendum does not say it.
2. **E2.2.** A confirmation also lets a resolved close explain the steps around it when the ratio does **not** come back (`src/fund_audit.py:370`). The addendum does not say it. See R2.
3. **E2.2.** A confirmation that is not needed, or no longer matches, is ignored without a message.
4. **E2.3.** "The same resolutions" is checked with the sha256 in the committed `run.json`. It is not checked that `resolutions.json` itself is committed. See R4.
5. **E2.3.** `--save` may run with another commit of the code if the report comes out the same. `run.json` records it as `saved_with_commit`.
6. **E2.5.** The cause "step" is also accepted on a day whose adjusted close is missing. The second review had listed this, and E3 does not confirm it.
7. **E2.6.** The three payments are counted after the resolutions, not in the raw data.
8. **E2.7.** The count covers only rows that count. Rows dropped by C3, C5, repetition or a closed day are not in it.

## 3. The download, from the request to the saved files

- **Request.** Both dates are in the 22 requests. The key goes only to Tiingo, in the header, and redirects are not followed.
- **Answer.** Late dates are looked at first, also in other kinds of events. Then come the format and the 95 %.
- **Saving.** It is all or nothing, with a side folder and a rename. Dates are looked at again before the disk.
- **Repeating a check.** From the saved files alone I repeated the check of A3 for the seven funds: 0 steps and 0 days unchecked. The rows, events, ticker, name and rate needed for the other checks are saved too.
- **Trace of later payments.** Multiplying the whole adjusted close by another factor leaves the same saved column, apart from a rounding of about 2e-16.

What it can still save incomplete or odd:
- **By rule.** An answer with a repeated row, or with 13 missing days, is saved as `complete`, and then the fund cannot pass (C2, A6). The rules decide this, and B1 only stops an answer below 95 %.
- **A null ticker or name** is saved as the text "None" (R6).
- **A stop that repeats.** If Tiingo sent a negative adjusted close on many days, every attempt would stop, also after a decision, until the code changed. Nothing would be saved wrong.
- **Two launches at once.** I ran one launch inside another. The saved set was whole and loaded correctly. In theory, two that save within the same second could mix files, so launch it once and wait.
- **The rename.** If another program holds a file at that moment, the attempt fails as technical and may be repeated.

**Advice, not a finding:** `data/` is not in Git, so there is only one copy of the download. Copy the folder to another disk as soon as it ends.

## 4. Did the changes open a new way?

- **Save wrong data:** not in the download. In the audit, saving is safer than before, because it is a separate order after a committed report. R1 and R2 remain.
- **Repeat the download:** no. As before, deleting the log in `data/` would erase the memory of a stop.
- **Pass a wrong fund:** R2 is a new way. R1 and R3 are what is left of N3 and N4.
- **Show a price, a return or the key:** I found none. The new fields of the report are counts, dates and yes/no. An interruption whose text had the key left no trace of it in the log.

## 5. New findings

All of them go in **"solved before the audit"**. The reason is the same for all: they do not change what the download saves, and they let no key, price, return or late date out.

**R1 (low). A small typing error in a resolved dividend passes, and the report says "none".**
- **Where:** `step_left`, `src/fund_audit.py:349-358`.
- **Test:** Yahoo lacked one dividend of about 0.5 % of the price. An amount 19 % too high passed without a doubt; 25 % too high was caught. With a dividend of 0.06 % of the price, an amount 2.5 times the true one passed.
- **Why:** the check sees only errors above 0.10 % of the price. "None" does not mean that the amount is right.
- **Possible fix:** say in the report whether the resolved amount matches Tiingo, Yahoo or neither, and ask for a confirmation if neither.

**R2 (low). A confirmed event can hide another wrong dividend beside it.**
- **Where:** `src/fund_audit.py:370`.
- **Test:** on one ex-date the closes differed by 0.1 %. The next day had an invented dividend of 2.00 in both sources. The fund did not pass, as it should. When the event of the first day was resolved with another amount and confirmed, the fund **passed**.
- **Why:** the confirmation removes the condition that the ratio comes back, whatever the size of what is left. This error stays in every earlier price. It needs several rare faults together, and the report still lists the steps as explained.
- **Possible fix:** accept only the change that the confirmed event itself produces.

**R3 (low). The late dividend of N4 still passes if the two closes differ a little.**
- **Test:** a dividend one session late in both sources, with the closes of the true ex-date 0.1 % apart: the fund passed, and both steps were explained by the close `kept`. It also passed when that day was missing in Tiingo and taken from Yahoo, with no step at all.
- The code follows E2.4. The adjusted price is wrong on one day only, by about the size of the dividend.
- **What to do:** accept it in writing, or read those lines by hand. No threshold needs to change.

**R4 (low). Final prices can be saved with a `resolutions.json` that was never committed.**
- **Where:** `scripts/run_phase8_m1_audit.py:121-132`.
- **Test:** I committed the report and `run.json`, but not the resolutions. `--save` worked. Git then had only the sha256 of the decisions, not the decisions.
- **Possible fix:** compare the file with the one in the last commit.

**R5 (low). Decisions that are not needed are accepted in silence.**
- A gap that was not in doubt was accepted, and so was a confirmation of an event that does not exist. Unnecessary decisions in `days` and `events` are refused.
- **Possible fix:** refuse them, or list them in the report.

**R6 (low). A null ticker or name is saved as the word "None".**
- **Where:** `src/data/funds.py:208`.
- **Test:** with a null ticker, the download was `complete` and the fund failed with "C1: the ticker is not the one of the fund". There is no resolution for a ticker. A null name is only doubtful, and the owner can settle it.
- **Why it is not in the first group:** no price is lost, and the fund that was asked for is known from the request and the file name. The audit can be changed later to treat "None" as missing. It is also unlikely.

**R7 (low). One missing test.** Accepting an adjusted close of 0 as valid changed nothing in the two test files. The code is right today (`src/fund_audit.py:292`), but no test protects it.

## What looks good

- E1.1 is simpler than the ratio it replaces, and no other column can spoil it.
- A step is no longer explained by a close on which both sources agree.
- A confirmation is tied to the exact date, dividend and split, and stops working if one changes.
- The new tests repeat the cases of the second review, with the opposite case beside them.
- `launch-decisions.json` and `resolutions.json` have no entries. The diff has no secrets, data files or local paths.
- No signal or return is computed, so costs, benchmarks and overfitting do not apply here.

## What I could not check

- The real answers of Tiingo, Yahoo and FRED: format, limits, blocks, and whether a field can be null.
- Which dividend convention Tiingo uses.
- Whether the real funds have dividends small enough for R1 to matter.
- The content of `.env`, and any real price.
- The new seal files, which are not in this branch.
- That `experiments/phase-8-m1-audit-rules-addendum-3.md` is the text the owner approved. I give its sha256 above so that it can be compared.
