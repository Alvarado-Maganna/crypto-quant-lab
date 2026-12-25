# Eleventh review of feat/phase-8-m1-data (addendum 11)

Reviewed: `97640f53ed504e06c0f4f1d1540bccf0d0227f43` to `1429d28e1e86b08367869496d8e47f4e6d3f0f39`. I ran all my tests of the new code in a temporary copy, with invented data and without `issuer-payments.json`. I did not open that file, a data file or `.env`, use the network, or change the repository. One mistake of mine is at the end.

## Verdict: request changes (one written decision before the draft is compared)

- There is no high finding. The code does what addendum 11 says. The differences are small, and most of them are stricter.
- **M-1 is about the rule, not the code.** If the table of EEM mixes the two units, P1 leads to dividends 3 times too large, and EEM can pass with them. It is unlikely, but the rule can only be changed fairly now, before anybody compares.
- If the owner reads M-1 and accepts P1 as it is, in writing, nothing else in this review stops the third audit.

## 1. Does the code do what addendum 11 says?

| Rule | Result | Notes |
|---|---|---|
| P1 | Yes | The way with more matches is used for all. With a tie or none, EEM does not pass, even if every difference is settled. The report gives both counts, and the sentence of N5 appears whenever units were chosen |
| P2 | Yes | DBC is compared from 2006 to 2022. The rounded comparison works only for DBC, and the report says so |
| P3 | Yes | Nothing changed there |
| P4 | Yes | The audit stops before it opens a price, and the message has no amount |
| P5 | Yes, by the commits | See question 2 |
| L-1 of the tenth review | Yes | "None" no longer appears when a total of VNQ disagrees or there is no record |

The report cites addenda 1 to 11. `report.md`, `results.json`, `run.json` and `resolutions.json` did not change.

**Every difference, or detail that the addendum does not say:**
1. If "multiplied by 3" wins but the split is not settled with the issuer, the units are "not known" and EEM does not pass. This is stricter.
2. If the issuer has no payment before the split, EEM does not pass (0 against 0).
3. An exact half rounds up: 0.605 agrees with 0.61, and 0.615 does not. The addendum does not say how to round a half.
4. An event that was already resolved is not rounded: it is compared with the tolerance of A8 (L-1 below).
5. The rounding covers any DBC amount written with fewer than four decimals, not only the three of the 2008 report. This follows the general sentence of P2.
6. Two DBC payments on one day are refused if one has `decimals`.
7. P4 compares only the years that are written. A missing year does not stop the program, but the fund does not pass.

## 2. Was addendum 11 there before the files were received?

**Yes, by the commits.**

| Commit | Time (UTC-6) | Content |
|---|---|---|
| `4c50062d5914baaba840273d7ad54f5fbdde9dff` | 14:44:58 | Addendum 11, sealed with addendum 10 |
| `97640f53ed504e06c0f4f1d1540bccf0d0227f43` | 14:47:40 | The payments of the issuers |

- The local record of pushes has the same order: 14:45:11 and 14:47:52.
- The limit: commits show when something was saved in Git, not when a file was downloaded, and the two are less than 3 minutes apart.
- `issuer-payments.json` stores a UTC time and a code commit for each file. I could not look at them. They should be later than 20:44:58 UTC, with commit `4c50062...`.
- Both sha256 are the expected ones: `8a759565e2236d377fbfbd69f2c206d42df82151fedd39936de3a47b5b617550` (addendum 11) and `85776fb31ae0839a8d1c19fb77d1e0e195cc5fd3957f3650ad73c0f010e546b3` (payments).

## 3. Is a rule shaped so that the funds pass? Can P1 or P2 hide an error?

**I see no rule shaped so that the funds pass.** P1 closes two ways in which EEM passed wrongly in the tenth review. P4 is stricter. P2 is less strict for three payments, but 15 more years of DBC are now compared.

| | What it can hide | Is it stated? |
|---|---|---|
| P1 | An error of exactly 3 times in both sources | Yes, in the report |
| P1 | A table with mixed units (M-1) | **No** |
| P1 | A weak majority: 1 match against 0, of 10 payments, is enough to choose | Only the counts are shown |
| P2 | An error of up to half a cent in 2006, 2007 and 2008 | Yes. The report does not say that half a cent is about 1.5 % of 0.34 |

## 4. Does the draft state only what its records say?

**As far as the repository shows, yes.**
- The ex-dates follow M3, and each entry says that they are derived.
- The entry of 2022 says that its report does not state expressly that there was only one distribution.
- For the four funds, each entry comes from the table, and what it does not cover is left out.

I could not compare the amounts, dates and addresses of DBC, GLD, VNQ and the split of EEM with their documents.

## 5. Is there a choice left for after the comparison?

**No formal choice for P1, P2 or P4. One case would push somebody to choose: M-1.** The rule gives an answer that looks wrong, so the owner would have to follow it, refuse to confirm, or change the rule after seeing the result.

The years 2023 to 2025 of DBC were not read. If a difference opens them, DBC does not pass until they are. That is written in P2 and is not a free choice.

## 6. Can the owner make the draft, commit it and run the third audit now?

**Not yet, but it is close.**

**Before:**
1. Decide M-1 in writing. If the rule changes, the code needs the change and a test.
2. Seal `experiments/phase-8-m1-audit/issuer-payments.json`. The list has 95 entries and does not have it yet.
3. Make the draft, copy it to `resolutions.json` and commit it. If a case stays without a record, the audit can still run, but that fund does not pass.

**Can wait:** all the low findings.

# Findings

## High

None.

## Medium

**M-1. If the table of EEM mixes the two units, P1 leads to replacing right dividends with others 3 times too large, and EEM passes.**
- **Where:** P1, point 3, of `experiments/phase-8-m1-audit-rules-addendum-11.md`; `units_of_the_day` in `src/fund_audit.py`.
- **What happens:** the chosen way is used for all the old payments, and "no payment is converted on its own". A payment that was already in the units of the day is also multiplied by 3, and the difference must be settled with that amount.
- **Test with invented data:** 6 old payments were divided by 3 and 4 were not. P1 chose "multiplied by 3", 6 against 4. I settled the 4 differences as P1 says, with the confirmation of the owner. **EEM passed, and those 4 dividends were 3 times the right ones,** although Tiingo and Yahoo agreed on them.
- **What protects today:** the first run does not pass. The owner must confirm each amount, and the report says that it "matches neither source" and that the step "REMAINS". So it is not silent.
- **How likely:** low. I do not know how the real table is.
- **What to do:** before comparing, write what happens if a payment that disagrees in the chosen way agrees in the other. One option: then the units are not known, and EEM does not pass. The other: accept P1 as it is and say so.

## Low

- **L-1.** If Tiingo and Yahoo differ on a rounded payment of DBC, it can only be settled with the rounded amount. With 0.6149 in Tiingo and 0.61 in the document, settling with 0.6149 does not pass, and settling with 0.61 does. A more exact amount is replaced by a less exact one. The committed second audit lists no such difference for DBC.
- **L-2.** P4 does not cover DBC, GLD or VNQ, as the addendum says. If somebody writes a DBC amount by hand in `resolutions.json` with fewer decimals, the audit accepts it: 0.19 with two decimals agreed with 0.1948. Compare that file with the draft before the commit.
- **L-3.** The line on differences says "none" for DBC even if only one of its 17 years was read. The other years are listed as pending, so the fund does not pass. "None in the years read" would be clearer.
- **L-4.** For GLD, if the fiscal years that were read do not cover the year, the line says "there is no record of the issuer". There is one, but it is not enough. The fund does not pass.
- **L-5.** The draft does not check that `issuer-payments.json` is committed. The audit checks it later, so nothing false passes.

# What looks good

- **I broke the code in 19 places,** covering P1, P2, P4 and L-1 of the tenth review. The tests caught all 19. A twentieth change survived because it has no effect: the limit of four decimals is checked in two places.
- **Complete suite in my copy: 2,403 passed, 1 failed and 1 skipped, in 20 minutes.** The failure is the seal test, and it comes from my copy: the export changed the line endings. With the original line endings, the first file it reported has its recorded sha256. In the repository, the seal check gives 95 entries and 0 problems. The skipped test needs an old commit that my copy did not have.
- The complete draft with invented payments goes through the whole audit in a test.
- I saw no secret, data file or local path in the new changes.
- There is no strategy here, so look-ahead, costs, benchmarks and overfitting do not apply yet. Dates are in UTC.

# What I could not check

- What `issuer-payments.json` has: units of EEM, years, times and code commit.
- The documents of DBC, GLD, VNQ and EEM, and the numbers copied from them.
- The real draft and the real audit with the new code.
- Whether anybody opened or compared the files. The commits show no comparison, but they cannot prove it.
- The complete prompt of the owner: its middle part was missing. That part has some of the DBC records, so for 2018 to 2022 I could check the draft only against its tests, and not against the prompt.

# One mistake of mine

- A command that prepared my copy was blocked because it named `.env` in a file listing. Nothing in that file was read, and I did not try again.
- Because of that, my next command started the normal test suite inside the repository and not in the copy. I stopped it in less than two minutes. Git shows no change in the repository. A search of the tests found none that names the real `data/` folder, but I did not trace every file that the suite opened.
