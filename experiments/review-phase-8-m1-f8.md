# Review of `feat/phase-8-m1-data` (HEAD `a8f5507`) against `main`

**Verdict: request changes before the download.** I found no route by which the key, a post-window price, or a real price or return leaks. The adjustment formula is correct. Two defects affect the single download (H1, M1). Others let the audit pass a fund without the evidence the rules ask for (M2, M3).

All tests used invented data in a temporary clone: no network, no `--launch`, `.env` not opened, no repository file changed.
- The 211 tests of the two new files pass, and so does the full suite (1,786 passed).
- The seal check gives 81 entries, 0 problems.

## HIGH (blocking, before the download)

**H1. A table with all its dates but no prices is saved as a complete download.**
- **Where:** `src/fund_audit.py:185-195` (`low_coverage`) and `scripts/download_phase8_m1.py:151,161`. Coverage counts dates in the index and never looks at the prices. The rate is counted correctly, because line 144 uses `dropna()`.
- **Tests, all three logged `complete` and saved:**

| Planted answer for EFA | Audit result |
|---|---|
| Yahoo, every price and volume null | Fails: too many disagreements |
| Tiingo, open and close null on half the rows | Fails: more than 5 replaced days |
| Tiingo, `adjClose` null on every row | 5,009 doubtful items |

- **Why it matters:** the bad data do not pass the audit, but the only download is spent on a purely technical fault. After `complete`, the program refuses a repeat (lines 87-93). `adjClose` is not saved, so its check can never be redone.
- **Rule:** B1 says "valid dates", which can be read either way. Its purpose ("an incomplete answer must not be saved as a complete one") points to counting rows with a valid open and close. The owner should confirm that reading, and whether it covers `adjClose`.

## MEDIUM

**M1. Late data can be logged as a "technical failure", which allows another launch (blocking, before the download).** A2.2 and B3 point 1 say a late row is never technical. Other checks run before the date check:
- `src/data/funds.py:194` checks symbol and currency first. Wrong symbol plus a 2025-12-01 row gave `technical failure`.
- `src/data/funds.py:180` checks for "no rows" first. No rows plus a late dividend gave `technical failure`.
- `src/data/funds.py:129` checks for an hour in the date first. Tiingo rows after the window, one with an hour, gave `technical failure`.

Nothing was saved in any of the three. The date check should come first.

**M2. The issuer's record can be signed by someone who is not the issuer (blocking, before the audit).**
- `src/fund_audit.py:415` accepts `owner`, `issuer` or `H.15` for events, issuer years, gaps and rate alike.
- With `issuer_years` signed `owner`, and again signed `H.15`, the fund passed. An event signed `H.15` was also accepted. By the same line, a rate value may be signed `issuer`.
- A8 requires the issuer's record for 2008 and 2020, and A9 requires H.15 for the rate.

**M3. An event resolution can silently change a date nobody disputes (blocking, before the audit).**
- An unnecessary decision in `days` is refused (`src/fund_audit.py:682-684`). There is no such check for `events` (lines 502 and 648).
- An invented owner dividend of 3.00 on an ordinary day still passed, and changed the first day's factor by 2.8 %.
- A dividend of 9.00 signed `issuer`, against two sources that agreed, also passed.
- The report lists only the date under "Events resolved". A typing error would enter the final prices.
- Resolving an undisputed date is legitimate when the issuer contradicts both sources. So the fix is to require a stated cause (difference, step, gap or issuer year), or to list these cases prominently.

**M4. An unrelated resolved close can hide a wrong dividend.**
- `src/fund_audit.py:604-605,675`: any resolved close on either side of a step "explains" it, even one resolved as `kept`, where nothing changed.
- I halved one 2013 dividend in both sources. The fund failed, as it should. I then added a zero volume the day before, and the fund passed, with the step "explained by" that close.
- The code follows B2 literally, so this is a weakness of the rule. The owner decides whether `kept` should explain a step.

**M5. Payments lost at the start or end of the history are not noticed.**
- `long_gaps` (`src/fund_audit.py:386-393`) looks only between two payments.
- I removed all 11 EFA payments after 2023-01-01 from both sources and from the adjusted close. The fund passed.
- If Tiingo's adjusted close still contains them, they are caught (11 doubtful items).
- A8 does not ask for this check. Counting from the last payment to the end of the window would close the hole.

**M6. The A3 check assumes Tiingo's dividend convention.**
- Our factor uses the previous close. If Tiingo used the close of the ex-date, healthy funds would show false steps above 0.10 %.
- Simulated with invented prices and 79 dividends:

| Dividend | Daily volatility | False steps |
|---|---|---|
| 0.51 % | 1 % or 3 % | 0 |
| 2 % | 3 % | 10 |
| 2 % | 6 % | 29 |

- VNQ in 2008-2009 and DBC would be the most exposed. Each step would need an issuer record, so this costs work and is not a final failure.
- I could not check Tiingo's method offline. Confirm it in their documentation before the launch.

**M7. `resolutions.json` will put dividend amounts in the public repository.** A2.4 says "only counts, dates and hashes go to the repository". The format needs `dividend` and `amount`, and has free text in `reason` and `source`, where someone could write a price. Either declare the exception, or keep the file in `data/` and commit only its hash.

**M8. The approved rules and addendum are not in `experiments/sealed-files.json`.** Its Phase 8 entries are the M0a files, the plan and the list. The thresholds "do not change after the download", but no automatic check would notice an edit. The owner adds them, because that file is locked.

## LOW

- **L1.** `trust_env = False` (`scripts/download_phase8_m1.py:109`) stops a `.netrc` file from replacing the key header. I set it to `True` and all 211 tests still passed. Add a test.
- **L2.** Letting a doubtful or no-witness close explain a step (`src/fund_audit.py:604`) also passed all tests. Add a test.
- **L3.** `strip_yahoo` ignores event types other than dividends and splits. A planted `capitalGains` event disappeared without a count. If Yahoo reports distributions that way, a healthy fund would show dividend differences. Counting unknown types is enough.
- **L4.** Expect many manual cases in healthy funds. An invented monthly calendar with two December payments and none in January gave 5 "long gaps". DBC may have years without payments.
- **L5.** The saved audited set includes opens that do not trade and were never resolved, with no mark. M2 must use only the first open of each month.
- **L6.** If the program is interrupted between the rename and `outcome = COMPLETE` (`scripts/download_phase8_m1.py:198-218`), it would say "nothing was saved" although the folder exists. A new launch is still refused. Read from the code, not run.
- **L7.** `diff_pct` narrows the price a little, because prices are in whole cents. For a price of 33.47 and a difference of 0.03 it gives 0.090 %, compatible with 33.33, 44.44, 55.56 and more. It does not identify the price.

## Answers to the questions

**1. Does the code do what the rules say?** Mostly yes.
- *Less than the rules:* M1, M2, and H1 if "valid dates" means valid prices.
- *Allowed by the code, not mentioned in the rules:* M3.
- *Stricter than the rules:* after `complete` no repeat is possible, while A2.5 allows one after a technical failure before the table is read.
- *Extra:* a day without a valid `adjClose` becomes doubtful.
- I found no difference in the thresholds of A3 to A9, B1 or B2.

**2. Are the documents consistent?** On calendar, rate, factor and first graded month, yes. Points of friction:
- PF1 forbids downloading later prices. The Yahoo exception is written only in the audit rules, and the protocol does not mention it. It is declared and approved by the owner, but the protocol should point to it.
- A2.4 conflicts with the resolutions file (M7).

Two careful people could differ on:
- "valid dates" in B1;
- the base of the 0.5 % for dividends (the code uses the first amount, Tiingo's);
- whether a `kept` close explains a step (M4);
- whether issuer payments of the same day are added together (the code refuses repeated dates).

**3. Can anything dated after 2025-11-30 be saved, printed, logged or used?** No price, dividend, split or rate row can.
- Late rows, dividends, splits and rates were all stopped. `save` checks the dates again: I removed the Yahoo event check and the tests still passed.
- Yahoo's current price did not appear in files, screen, log or errors in 10 failure cases.
- Three indirect traces remain, and A3 or A7 permit them. Tiingo's `adjClose` includes later dividends but is used only in memory. Yahoo's saved prices are scaled by any later split. The report says yes or no to "split after the window undone".

**4. Can the key leave the program?** I found no way. It goes only in the header to `api.tiingo.com`, redirects are off, and errors carry only a type and a line. A planted redirect change was caught. See L1.

**5. Is the factor correct?** Yes. 2,000 random cases with dividends and splits together matched an independent formula, C / s − D. There is one `factor` column per day, so open and close share it.

**6. What could go wrong in the download?** H1 and M1. Up to 5 % of sessions may also be missing, and all but one dividend. The owner accepted the first in B1 and B3 point 2, and the audit catches both.

**7. Can a bad fund pass, or a healthy one fail?**
- *Bad funds that pass:*
  - 25 month-end closes wrong by 0.9 % pass, as A7 allows (up to 1 % each, 0.5 % of sessions). Each is listed as a key day.
  - The cases in M2 to M5.
  - Any error both sources share outside the checked years (A12).
- *Healthy funds that fail:* H1; a poor Yahoo witness (more than 25 days absent); and extra manual work from M6, L3 and L4.

**8. Does the report or screen reveal a price or return?** No, apart from the weak hint in L7. A planted dollar difference and a planted signed difference were both caught.

**9. Do the tests catch planted errors?** I planted 20 code changes.
- 16 were caught, including the wrong close in the factor, wrong split units, saving `adjClose`, removing the file hash check and a rate age of 6 days.
- 4 survived. Two are real gaps (L1, L2). One is harmless because of the second check in `save`. One was my own badly built change and proves nothing.
- The tests do not cover H1, M1, M2 or M3.

## What looks good

- The calendar gives 5,009 sessions, and each year matches the session counts I know for the exchange.
- Downloads and audited prices are written all or nothing, and are never overwritten.
- Errors are cleaned of their original content.
- No secrets, data files or local paths are in the diff. Text is in English, dates are UTC and Unix seconds are explicit.
- No signal, return or strategy is computed, so costs, benchmarks and overfitting do not apply here.

## What I could not check

- The real format, limits or blocks of Tiingo, Yahoo and FRED, including whether Yahoo accepts this generic User-Agent.
- Tiingo's adjustment method and its exact fund names.
- Whether Tiingo includes the final date of the request.
- The content of `.env`, and any real price.
- The calendar against an official source: I compared it only with counts I know.
