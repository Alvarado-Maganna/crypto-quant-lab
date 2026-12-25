# Phase 8, M1. Rules of the data audit: addendum 5

Written on 2026-12-24, **after the first audit** (commit `b677531c80c5247ce157d54556a7926e869abc28`), which stopped M1. The owner
approves it by sending the prompt that commits it. The rules and addenda 1 to 4 are not edited. Where they differ, this
addendum wins.

## H0. What was known when this was written

- The result of the first audit: the dates of the disagreements between Tiingo and Yahoo, their size without sign, and that
  EEM, VNQ and DBC are above the limit of closes of A7.
- Public dates that fit the three largest groups: DBC moved to NYSE Arca on 2008-11-25, VNQ on 2008-09-19, and EEM left the
  American Stock Exchange on 2007-02-16. That each source used the close of another exchange is a guess, not checked.
- Nobody had seen a price of the downloaded data, which source was higher, or any result of E1.
- Of the witness below, only this was known: it has 84 rows for DBC from 2008-08-01 to 2008-11-28, the number expected.
  Google Sheets and Stooq were also tried, only to count rows. Google does not allow historical data to be downloaded, and
  Stooq did not answer. No price was seen in any of them.

**This addendum is less strict than the rules the funds failed, and it was decided knowing that they failed.** The report of
M1 and the card of E1 say so. It is the decision that section 4 of the plan leaves to the owner, before any rule is computed.

## H1. The third witness

The historical prices of The Wall Street Journal, downloaded by hand by the owner from its site: one file for each of the
seven funds, from 2006-01-01 to 2017-03-31. The last disagreement is of 2017-03-20.

- A row outside those dates stops the program and that file is not used.
- The files stay in `data/`, never in the repository. Their sha256, rows and dates are committed before they are compared.
- They are downloaded once. It is repeated only if a file is incomplete or is of another fund, and it is written down.
- The program decides nothing with volume, high or low of this source.

## H2. Can it be a witness?

It is checked in each fund, only on **control days**: those on which Tiingo and Yahoo agree (A7), so its answer on the
days in dispute is not used here.

1. Units: its prices are taken as raw or, if they do not fit, as adjusted for splits. Of the two, the one with more control
   days in agreement is used. No other correction is tried.
2. It is valid for the closes of a fund if it has at least 95 % of the sessions of its window and agrees with Tiingo on at
   least 99 % of the control closes, with the tolerance of A7.
3. It is valid for the opens of a fund if it agrees on at least 95 % of the control opens of all days, with the tolerance of
   A7 for opens.
4. If it is not valid, it settles nothing in that fund, and the result of the first audit stands there.

These three percentages are ASSUMED.

## H3. How it settles

Only the closes in dispute, and the opens in dispute that trade (first session of each month, from March 2007). It is
compared with each source, with the tolerance of A7:

| The witness agrees with | Result |
|---|---|
| Tiingo only | The price of Tiingo stays. **Settled** |
| Yahoo only | The price of Yahoo is used. **Settled** |
| Both | The price of Tiingo stays. **Settled** |
| Neither, or it has no price that day | **Not settled:** A7 stays as it was, "kept" up to 1 % and doubtful above it |

- The price used is always the one of Tiingo or the one of Yahoo, never the one of the witness and never an average.
- A session without a witness in Yahoo is settled if this one agrees with Tiingo.
- **Limits of A7:** they do not change. From now on they count only the disagreements that are not settled.
- A settled price is a resolved price for the rules on steps (D2, E2 and F2).

## H4. What it does not prove

The site does not say, in what was read, which exchange or provider its close comes from. It may share its origin with one of the
two sources, and then its agreement proves less. For that reason the report says, for each fund:

- on how many days in dispute it agrees with Tiingo only, with Yahoo only, with both and with neither;
- on how many of them it is equal to the cent to the one it agrees with;
- the same for the three groups: EEM 2007-02-22 to 2007-08-17, VNQ 2008-08-08 to 2008-09-18, and DBC 2008-08-11 to 2008-11-24;
- the key days, one by one.

It decides nothing with these counts. The card of E1 states how many prices come from Yahoo.

## H5. If it is not enough

If a fund is still above a limit, or a doubtful price stays, M1 stops there. **No fourth source is looked for.** The owner
chooses between leaving E1 without running and changing the sealed list with an amendment. No percentage of this addendum
changes after the files are compared.

## H6. Small corrections of the report (L-4 and L-5 of the fifth review)

- If the size of a step cannot be measured, the report says it before the confirmation of the owner.
- A difference above 100 % is shown only as "more than 100".
