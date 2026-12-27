# Independent review of the single run of card 39 (Phase 8, M4)

Compared: run commit `9d504d6c0c4d358bd745ab77073c022b5de52018` against its parent, the pre-run commit `b5da728b36648b06d738b68f135eb010383f06b5`. Paths are relative to the repository. `data/` was not opened, no notebook or launcher was run, and no repository file was changed.

**Method.** I read the saved outputs, code, card, decisions and protocol, and recomputed what the printed figures allow. I also timed the grade once on invented prices, outside the repository. The daily series are not in the notebook, so I could not recompute the Sharpe ratios, percentile, bootstrap share or drawdowns from their source.

## Blocking issues

None found.

## 1. Did only outputs and execution counts change?

**Yes.**

- The commit changes one file, `notebooks/39_trend_seven_markets.ipynb` (533 insertions, 22 deletions, same file mode).
- Both versions have 21 cells. Every source, cell type and cell metadata is identical, and so is the notebook metadata. Only `outputs` and `execution_count` differ, in the 11 code cells.
- In the pre-run commit every code cell had `outputs: []` and `execution_count: null` (protocol 8.1.b).
- sha256 of the Git blob: `59c99b6eb68b0dbb9e5935a9239aee2cfea6e09ee68d407cca0bbb85fce86231`.
- The file on disk and the attempt 1 copy in Downloads have the same sha256: `34593a57e23012c1599356935dc299aac644d643446ff94bb015324e6ce4a856`. The disk file differs from the blob only in line endings (CRLF against LF).
- The outputs contain no error, user name, local path or fund ticker. The figure's PNG metadata holds only the Matplotlib version.

## 2. Did it run on the sealed code and card, once, with every EK6 check passed?

**Yes, as far as the saved evidence can show.**

**Sealed code and card**
- The output shows seal 1 = `60a91b53e4703441a3349daa4e0308e778e60a51`, HEAD = `b5da728b36648b06d738b68f135eb010383f06b5`, and "seal check passed".
- Checked separately in Git: between the seal and the run commit, only the count line in section 6 of the card and the two notebooks changed. `src/`, `tests/` and `requirements.txt` did not.
- The 5 governing documents and the 2 audit records at HEAD have the sha256 values written in the card.
- `scripts/check_seals.py`: 104 entries, 0 problems.
- The numpy and pandas versions printed match `requirements.txt`.

**Once**
- The output says "attempt 1 of 3". Execution counts run from 1 to 11 without gaps.
- The notebook log and the launcher log each hold one attempt, with the same commit. The launcher log ends in "finished".
- Times agree: launcher 18:21:12 to 18:21:21, notebook 18:21:14 to 18:21:21, "result shown" 18:21:20 (all UTC, 2026-12-27).
- About 5 seconds for the grade is plausible: the same function took 4.3 seconds on invented prices of the same size.

**EK6**
- The notebook prints that the four checks passed. That line can only appear if `trend_card.grade` returns, and each check there raises an error if it fails. I read the code and it covers every item of EK6.
- Items that the outputs confirm separately: 201 shifts; later window from 2013-01-02; N of 19, 21, 22 and 26; 122 months with a change, equal to the card and the count notebook; and 18 blocks of 12 months plus 9 left over = 225 months.

## 3. PF9 worked out again

| Condition | Shown | My answer | Notebook |
|---|---|---|---|
| Months with a change ≥ 30 | 122 | yes | yes |
| Years ≥ 10 | 18.76 | yes | yes |
| DSR ≥ 0.80 (N = 19) | ≤ 0.481 | no | no |
| Percentile ≥ 90 | 88.1 | no | no |
| Sharpe with costs x 2 > 0 | 0.352 | yes | yes |
| Mean without the best 12 months > 0 | 8.093e-05 a day | yes | yes |
| Sharpe above the basket, whole window | 0.426 against 0.386 | yes | yes |
| Sharpe above the basket, later window | 0.380 against 0.449 | no | no |
| "Pass": DSR ≥ 0.95 | ≤ 0.481 | no | no |
| "Pass": bootstrap share ≥ 0.95 | 0.584 | no | no |

- Three conditions of "indications" are not met, and PF8 is met. PF9 therefore gives label **"nothing"** and verdict **"refuted"**, as shown.
- Rounding cannot change any answer. For example, 88.1 is 177 of 201 shifts, and 90 needs 181.
- "Mixed: True" is right under 8.4.b: the rule has the higher Sharpe (0.426 against 0.386) and the lower final balance (2,259.98 against 3,096.94). It decides nothing.

## 4. Do the numbers agree with each other?

**Yes. I found no inconsistency.**

- **Four DSR:** worked out from the rounded Sharpe and its error, the possible ranges contain every value shown.

| N | Range from the rounded inputs | Shown |
|---|---|---|
| 19 | 0.478 to 0.483 | 0.481 |
| 21 | 0.460 to 0.465 | 0.464 |
| 22 | 0.452 to 0.457 | 0.456 |
| 26 | 0.424 to 0.429 | 0.427 |

  All four imply the same ratio of Sharpe to error (1.830 to 1.832), and they fall as N rises.
- **PSR and analytic intervals:** they follow from Sharpe and error for the three accounts, within rounding.
- **Dates and years:** 2007-03-01 to 2025-11-28, both included, is 6,848 days / 365 = 18.76. The later window gives 12.92.
- **CAGR and Calmar:** CAGR recomputed from the final balances gives 4.44 %, 6.21 % and 4.43 %. Calmar gives 0.320, 0.143 and 0.186. All match.
- **Drawdowns:** percentage and dollars imply peaks of about 1,667, 1,218 and 1,615 dollars, which fit the figure. For the rule, the daily drawdown (13.89 %) is deeper than the month-end one (10.41 %), as it must be.
- **Alarm:** "it never sounded" fits the rule's worst drawdown of 13.89 %.
- **Equal risk:** in each window the order of the balances is the same as that of the Sharpe ratios. The whole-window balances, k and Sharpe ratios are compatible with one volatility of the rule (about 7.3 % a year) and one cash return (about 1.5 % a year). These two are my estimates.
- **Costs:** the fall in Sharpe from 0.426 to 0.352 at costs x 2 fits the 151.63 dollars of costs shown. This is approximate.
- **Bootstrap share:** 0.584 is exactly 292 of 500.

## 5. EK7: anything missing or forbidden?

- **Missing:** nothing. Every item of EK7 is shown.
- **Forbidden:** nothing. No price, return or weight of a single fund appears. "Mean total weight" is the total of each account, not of a fund.

## Findings

None changes a number, the label or the verdict, and none meets OE2.

**F1. Low (limit of the evidence).** Part of EK6 cannot be checked from the outputs alone. The notebook prints one fixed sentence for the four checks. The 4,719 sessions, the 155 later months, the cost, the three seeds, `weights_are_capped` and the counts of Yahoo prices are not printed by the run. They rest on the sealed code stopping if a check fails. Evidence: code cell 4 and `src/trend_card.py`, `_check_sources` to `_check_settings`. EK7 does not ask for them.

**F2. Low (limit of the evidence).** "Once" rests on the output and on two local, editable logs outside the repository. They agree, but they cannot prove that no other run happened elsewhere. Protocol 8.1.b states this same limit.

**F3. Informative (wording).** The alarm line does not say that it is about the rule only. In the figure, the always-held basket crosses the 30 % line (worst drawdown 43.48 %), so a reader could take "it never sounded" as covering all three accounts. The text above it and PF10 refer to the rule. Evidence: code cell 9 and the figure.

**F4. Informative (pending, as planned).** Sections 7 to 9 of the card, the notebook's "Findings", "Key takeaways" and "Limitations", and the counter (still ≥ 18) are not filled in. EK10 puts them after this review. Until then, the counter does not include this run.

## What looks good

- The commit holds one file, and only outputs and execution counts changed.
- Seal, HEAD, count, logs and outputs tell the same story.
- Every figure that can be recomputed from the page agrees.

## Verdict

**Approve the run commit** as a faithful record of the run. This covers only the integrity and internal consistency of the record, not the merit of the strategy. No finding needs a change before the next step of EK10.
