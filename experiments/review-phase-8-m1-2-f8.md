# Second review of `feat/phase-8-m1-data` (HEAD `e8351c68a17001deaa3124539f6e94a6b2e92ba6`)

**Verdict: request changes, but few.**
- Of the 16 findings of the first review, 12 are solved, 2 are accepted in writing, 1 is solved except for a variant (M4) and 1 is open (M8, the seal).
- I found no new high finding, and no way to show a price, a return or the key.
- Two new medium findings (N1, N2) need a decision **before the download**, because they cannot be repaired afterwards. Two more (N3, N4) belong **before the audit**.

**How I checked.** Invented data only, in a temporary clone. I used no network and no `--launch` against the real sources. I did not open `.env` or change any repository file.
- The full suite gives 1,859 passed. The two Phase 8 M1 test files give 284 passed.
- `check_seals.py` gives 81 entries, 0 problems.
- The committed addendum 2 has sha256 `68ceaf4228aa3f8b5615b732b339c83b46f9a60213f1e90f65842595c8af8fa0`. The rules file is the same as at `d8ab69f`.

## 1. Findings of the first review

I repeated the cases of H1, M1 to M6, L1 to L3 and L6. The rest I checked by reading, as noted.

| Finding | State | What I saw |
|---|---|---|
| H1 | Solved | The three answers (Yahoo without prices, half of Tiingo empty, no `adjClose`) end in `technical failure` and nothing is saved. A similar case is still open: N2 |
| M1 | Solved | The three cases end in `late data` and nothing is saved. Another launch is refused |
| M2 | Solved | `issuer_years` signed `owner` or `H.15`, and an event signed `H.15`, are refused |
| M3 | Solved | The 3.00 and the 9.00 on undisputed dates are refused. What remains: N3 and N5 |
| M4 | Solved for its case, with a variant open | The halved dividend beside a day without volume no longer passes. The variant is N4 |
| M5 | Solved | Payments removed from 2023 on give "long gap ... since 2022-12-15". See N6 for funds with fewer than three payments |
| M6 | Solved in the code | A volatile fund passes with both conventions, with 0 steps. Which one Tiingo uses is still not checked |
| M7 | Accepted in writing (D2.8) | The program does not check the free text, so whoever writes it must be careful |
| M8 | **Open** | The rules and addenda are in neither `experiments/sealed-files.json` nor `.claude/settings.json`. D5 asks for this before the download |
| L1 | Solved | I changed `trust_env` to `True` and a test failed |
| L2 | Solved | I let a close without witness explain a step and a test failed |
| L3 | Solved | A planted `capitalGains` event is saved by kind and date, without its amount. See N7 |
| L4 | Accepted (D4) | Read only |
| L5 | Solved | Column `open_trades`: 225 opens. Marking all first opens made a test fail |
| L6 | Solved | An interruption after the rename is logged as `complete` |
| L7 | Accepted (D4) | Read only |

That is 12 solved (H1, M1, M2, M3, M5, M6, L1, L2, L3, L5, L6 and M7 by a declared exception), 2 accepted without a change (L4, L7), M4 with its variant, and M8 open.

The first review also noted that the protocol does not mention the Yahoo exception to PF1. That is still true. The exception is declared in A2.6 of the rules.

## 2. Does the code do what addendum 2 says?

Yes in substance. These are all the differences I found:

1. **D1.4, "divided by its value on the last session".** The code uses the last session *that has* a valid adjusted close (`src/fund_audit.py:290-292`). This is harmless.
2. **D1.4, "it lets the check of A3 be repeated".** Not true if an event of Tiingo gives an impossible factor: the whole ratio is saved empty (N1).
3. **D2.2, cause "sources differ".** The code also accepts dates where the sources agree but the rules send the case to the referee: a dividend and a split on the same day, or a payment of GLD. It is explained in the docstring and is reasonable.
4. **D2.2, cause "step".** It also accepts a day that has no adjusted close, and a step that is already explained by a wrong close (N5).
5. **D2.3, "the ratio comes back".** The code also accepts that it comes back *after* applying the resolved events (`src/fund_audit.py:816`). This is logical, but the addendum does not say it.
6. **D2.5.** Closes that were resolved are skipped when it looks at whether the step disappears. "Cannot be checked" is listed together with "REMAINS".
7. **D2.7.** After an event is resolved, the 0.5 % is taken over the resolved amount, not the one of Tiingo. The effect is tiny.
8. **D1.3, "a change of code needs the reviewer first".** The program only checks that `changed` and `read_by` are not empty (N8).
9. **D5.** Not done yet (M8).

## 3. New findings

### HIGH
None.

### MEDIUM

**N1. One absurd dividend or close in Tiingo blocks M1 for good (before the download).**
- **Where:** `src/fund_audit.py:286-289` and `807-808`.
- **Test:** I planted a dividend of 500 in one row of EFA. The download ended `complete` and the saved ratio was empty on every day. With the correct amount from the issuer, the fund still failed: "the adjustment cannot be computed with the events of Tiingo".
- A close divided by 1,000 on the day before an ex-date does the same. There the issuer resolution itself is refused, because no step exists.
- **Why it matters:** the adjusted close is not kept, so the check cannot be redone, and the download cannot be repeated. It is unlikely, but it cannot be undone. The final failure existed before addendum 2; D1.4 was meant to make the check repeatable and does not cover this case.
- **Possible fix:** compute the ratio without the impossible event and mark that date as doubtful, or treat it as a technical failure. The owner decides.

**N2. Tiingo without high, low or volume is still saved as complete, and the fund passes (before the download).**
- **Where:** `priced_days` (`src/fund_audit.py:195-198`) looks only at open and close, as D1.1 says.
- **Test:** with `high`, `low` and `volume` empty on every row, the download was `complete`. In the audit the fund **passed**: all 5,009 closes were "kept", and 10,018 lines were listed under C4/C6.
- With the same three fields empty in Yahoo, the fund passed and *nothing* was listed.
- **Why it matters:** checks C4 and C6 could not really be done, and the only download was spent. It is the same kind of technical fault as H1.
- The code follows the rules, so this needs a decision of the owner: count those fields in the 95 %, or accept it in writing.

**N3. A typing error in a resolved event passes, and the wrong prices are saved at once (before the audit).**
- **Test:** Yahoo lacked one dividend. I resolved it with ten times the true amount. The screen said "M1 passes" and "audited prices saved". Only a line inside the section of the fund says `REMAINS`.
- I then corrected the amount. The program refused, because a saved set is never overwritten. `run.json` still says `"passes": true` for the wrong set.
- **Why it matters:** D2.5 leaves this case "for the owner to read", but the prices are saved before anyone reads.
- **Possible fix:** do not save while a resolved event has `REMAINS` or "cannot be checked" without a written confirmation. At least, say it on the screen and at the top of the report.

**N4. A dividend dated one session late in both sources can be hidden by a resolved close (before the audit).**
- **Test:** I moved one dividend a session later in both sources. The fund failed, as it should. I then set the volume to zero on the true ex-date, and the fund **passed**.
- The ratio moves and comes back, which is exactly what D2.3 takes as the sign of a bad close.
- **Effect:** the adjusted price is wrong on one day only, by 0.51 % in the example. Both steps appear in the report as explained by the close.
- The code follows D2.3, so this is a weakness of the rule. A close resolved as `kept` because of zero volume, with both sources agreeing, was never wrong, so it should not explain a step.

### LOW

- **N5. A bad close opens the door to an invented event.** Beside a close resolved as `kept`, a dividend of 3.00 with cause "step" was accepted and the fund passed. It is listed twice (changes an agreed event, and `REMAINS`). The fix of N3 would cover it.
- **N6. Gaps need three payments.** A fund with only two payments in the whole history passed without any gap notice. B3 point 21 says so. It matters only if nearly all payments are lost.
- **N7. The request to Yahoo asks only for `div,splits`** (`src/data/funds.py:263`). Yahoo may never send other kinds, so "no other events" in the report does not prove that there were none. I could not check this offline.
- **N8. Nothing compares the code with the decision.** An entry with `"changed": "nothing"` is accepted even if the code changed. The log does not keep the commit of each attempt. Writing it in the log would be enough.
- **N9. A gap can be declared empty and have an event inside.** Both resolutions together were accepted. An unnecessary decision in `gaps` is not refused, unlike one in `days`.
- **N10. Days without an adjusted close cost a lot of work.** Up to 5 % may lack it. With 250 such days, the audit gave 250 doubtful items.
- **N11. A late date that cannot be read is technical.** `12/01/2025` from Tiingo, or seconds sent as text by Yahoo, gave `technical failure`. D1.2 says so, and nothing is saved.
- **N12. Tests.** I planted 22 code changes and 19 were caught. Three survived:
  - ignoring late dates in other kinds of events during the first look: a second check catches it alone, but there is no test with another error in the same answer;
  - accepting a "step" cause on the session *before* the step: this needs a test;
  - the label when an answer is late and also incomplete for the second time: both labels stop the program, so it is harmless.

## 4. Did the changes break something or open a new way?

- **Something that worked:** I found nothing broken. The healthy funds pass and the full suite passes.
- **Save wrong data:** N3, and N2 by accident. Late data was never saved in my tests.
- **Repeat the download:** no new way. A stop needs a committed, unused entry for the last stop. Entries that were uncommitted, used, incomplete or for another stop were refused. As before, deleting the log in `data/` would erase the memory of a stop.
- **Pass a wrong fund:** N2 to N6. Of these, the two-convention rule also leaves some room: in a very volatile invented fund, up to 18 % of the amount of a 2 % dividend could be wrong without a step. A wrong amount in only one source is still caught by A8.
- **Show a price, a return or the key:** I found none. The planted late price did not appear on the screen, in the log or in any file in the cases I ran. Other kinds of events keep only letters of their name and their dates.
- The saved ratio has no trace of later dividends: other products of later payments give the same ratio.

## 5. What must be solved

**Before the download**
1. M8 / D5: the seal.
2. N1: decide and fix, because the information is lost afterwards.
3. N2: decide whether high, low and volume count, or accept it in writing.
4. Optional and cheap: N7 and N8.

**Before the audit**
1. N3: do not save prices silently when a resolved event leaves its step.
2. N4: decide whether a close that was `kept` with both sources agreeing may explain a step.
3. The missing tests of N12. N5 and N9 if N3 is touched.

## What looks good

- Late dates are looked at before the symbol, the prices or the columns.
- Decisions are read from the last commit, not from the disk, and each one is used once.
- Each new threshold is written once, with the number of its rule.
- The report marks events settled by the owner and those that change an agreed event.
- `launch-decisions.json` and `resolutions.json` are empty. The diff has no secrets, data files or local paths.
- No signal or return is computed, so costs, benchmarks and overfitting do not apply here.

## What I could not check

- The real answers of Tiingo, Yahoo and FRED: format, limits, blocks, and whether Yahoo sends other kinds of events.
- Which dividend convention Tiingo uses. Addendum 2 quotes it, and I did not verify it.
- Whether the real funds have empty fields or extreme values like those of N1 and N2.
- The content of `.env`, and any real price.
- The new seal files, which are not in this branch.
