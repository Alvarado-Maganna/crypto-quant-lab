# Independent review of the closing of card 39 (Phase 8, M4)

Reviewed: commit `69f94c695e065d1459dfc08af29b53bfcd6bfa1e`, against the saved outputs of the run commit `9d504d6c0c4d358bd745ab77073c022b5de52018`, and the whole branch against `main` (`dc25e52a82b607476e3955759438dac7b6395129`). Paths are relative to the repository. I did not open `data/`, run any notebook or the launcher, or change any repository file.

**Result:** no number, label or verdict is wrong. Two texts should be corrected before the card is sealed (F1 and F2). The rest is low or informative.

## Blocking issues (text only, before sealing)

**F1. MEDIUM. The capped basket without signal is not next to the label.**
- **Rule:** section 5a of the card says "Next to the label, always: the capped basket without signal, to tell how much comes from the cap and how much from the signal". Protocol 13, PF7 point 4 asks for its excess Sharpe ratio there.
- **Evidence:** in `experiments/39_trend_seven_markets.md`, the label is in Status, 7b and 9, and none of them gives that Sharpe ratio. The figure, 0.331, is only a cell of table 7c. Section 9, takeaway 2, gives only its drawdown (23.82 %). No sentence says what the comparison is for. The run output does show it beside the label (code cell 5).
- **Why it matters:** a reader of the label cannot tell the effect of the cap from the effect of the signal. The checklist row "Benchmarks of PF7: yes" is only partly true until this is fixed.
- **Fix:** one line beside the label in 7b, with 0.331, 0.426 and 0.386.
- **Changes a number, verdict or label:** no.

**F2. LOW, but the sentence is now false. The README says that the engine never ran on real data.**
- **Evidence:** `README.md`, line 145, says of the basket engine: "So far it has only run on invented data." The entry of card 39 in the same file reports a run on market prices.
- **Fix:** correct the sentence in this pull request.
- **Changes a number, verdict or label:** no.

## 1. Numbers against the saved outputs

**No difference found.** I compared by reading every figure in:
- **Card, sections 6 to 9:** the count, the ten conditions of 7b, the 33 cells of 7c, 7d, 7e, the DSR with N = 21, 22 and 26, and the stamps and library versions.
- **Last text cell of the notebook.**
- **README entry:** 2,260 and 3,097 are correct roundings.
- **`experiments/trial-counter.md`:** window, 122 months, commits and label.

Figures worked out afterwards also hold: 0.426 - 0.386 = 0.040, and 18 blocks of 12 months + 9 = 225 months. The 0.63 of takeaway 5 comes from section 5 of the card, not from the run.

## 2. Changes allowed by protocol 8.1.c

**Nothing forbidden changed.**
- **Card:** before the line `## 6.`, only Status and Related notebook(s) differ from seal 1 (`60a91b53e4703441a3349daa4e0308e778e60a51`). The rest is in sections 6 to 9 and the checklist after them, which protocol 11 asks for.
- **Notebook:** only the source of markdown cell 19 changed, from "Pending" to the closing text. All code, outputs, execution counts and metadata equal those of the run commit.
- **Code:** `src/`, `tests/`, `scripts/` and `requirements.txt` have not changed since the seal.

## 3. Conclusion against section 5

**Label and verdict are right.** PF8 is met and three conditions fail (DSR, percentile, later window), so the result is "nothing" and "refuted". "Mixed: yes" is also right.

**Tone:** balanced. The smaller drawdown always comes with the lower final balance, and the later window is stated plainly. I found no sentence clearly more favourable or more negative than the evidence. F3 to F5 are points of precision.

**Another try on the same history:** not opened. Section 9 forbids another window, fund, weight, cap or signal, and closes the holdout for good, as rule 8 requires. The idea in section 8 about protection in large crises says that this history cannot test it.

**F3. LOW. "Three of the eight conditions".** Section 5 numbers seven conditions; 7b shows eight rows because it splits condition 1 into months and years. Section 9 says it reads against section 5 but uses the count of 7b. Suggested: "three of the seven conditions of section 5 (2, 3 and 7)". Changes nothing.

**F4. LOW. Error of one Sharpe ratio against a difference (7f).** The card compares 0.233, the error of the rule's own Sharpe ratio, with its 0.040 advantage over the basket. The error of a difference between two related accounts is another figure, which the run did not compute. The message is still reasonable: the rule beat the basket in 58.4 % of the bootstrap samples. Suggested: say that it is only a rough guide. Changes nothing.

**F5. INFORMATIVE. Two sentences that could say a little more.**
- **Takeaway 5:** "It needed an excess Sharpe ratio of about 0.63" is true only for the DSR condition, not for the whole label.
- **Recovery time:** the rule fell less but took longer to recover (1,168 days, against 877 and 476). This is in 7c but not in the findings or takeaways, which mention only the smaller fall.

## 4. Counter

**Correct.**
- **Order:** card 39 first (18 to 19, the N of its label), then the 3 clear published results of OE1 (19 to 22).
- **Reasons:** the row names the 3 results, the date of the owner's decision, and why they come after card 39. This matches OE1 and EK10.
- **Other counters:** unchanged (68, 14 and 3).
- **Older lines:** none changed or removed in `experiments/trial-counter.md` or `experiments/holdout-log.md`.

**F6. INFORMATIVE.** The new row does not mention the 4 doubtful results left out. They are in the decisions file and in section 5b of the card. The counter is a floor, so the figure is still valid.

## 5. Checklist

The answers are true, except for the part of PF7 in F1 and these points.

**F7. LOW. Items of protocol 11 with no row, or with an inexact answer.**
- **Effective N:** the card says "not applicable". Protocol 5.3.f says that with one fixed variant it is 1 and the counter is used unadjusted. Write that.
- **Raw kurtosis:** the item is dropped without a word. The code uses it (`src/basket_grade.py`, line 204), but neither the notebook nor the card shows its value.
- **Exposure:** protocol 3.2 requires this column, and hit rate. The notebook shows both ("sessions_invested": 98.7 %, 100.0 % and 100.0 %; hit rate: not applicable). Table 7c leaves them out.
- **Items without a row:** inputs that are not candles (here, the cash rate), same days for every account, protocol version stated, and resizes reported apart. I found no breach in the first three. Resizes are not reported apart in the card or the notebook; PF8 only says that they do not count.
- **Changes a number, verdict or label:** no.

**F8. INFORMATIVE.** The evidence for plots and stamps cites "sections 0 and 8 of the notebook". The notebook has no section 0: the start stamp is in the first code cell.

## 6. Whole branch against `main`

**Nothing found that should not be merged.**
- **Secrets and data:** none. No file of `data/`, no Parquet or CSV, no `.env`.
- **User names or local paths:** none in the 17 changed files.
- **Prices of single funds:** none in the notebook outputs.
- **Sealed files:** `scripts/check_seals.py` gives 104 entries and 0 problems. The changes to `experiments/sealed-files.json` and `.claude/settings.json` add the M4 decisions and move the reference commit of the holdout log.
- **Tests:** I ran the four related groups (card, launcher, loader and seals): 300 passed, 1 skipped. I did not run the full suite.
- **Look-ahead, leakage and costs:** no problem found in `src/trend_card.py`. It decides with closes up to month end, trades at the next open, and charges costs to the rule and its benchmarks. The loader refuses dates after 2025-11-30.

**F9. INFORMATIVE (pending, as planned).** The card and the two notebooks of experiment 39 are not yet in `experiments/sealed-files.json`. The reference commit of `experiments/trial-counter.md` there is still an old one (`0c5a2eeab5f27c5d369f0bf4b84893b3f1e1d96c`), so the automatic check does not yet protect the new lines.

## Summary

| Finding | Severity | Changes a number, verdict or label |
|---|---|---|
| F1 capped basket not next to the label | Medium | no |
| F2 false sentence in the README | Low, fix before merge | no |
| F3 "eight conditions" | Low | no |
| F4 error against a difference | Low | no |
| F5 two sentences | Informative | no |
| F6 doubtful results not in the row | Informative | no |
| F7 checklist items | Low | no |
| F8 reference to section 0 | Informative | no |
| F9 seals pending | Informative | no |

## What looks good

- Every figure compared matches the saved outputs, and amounts carry their source.
- Unfavourable results are stated plainly: less money, a worse later window, and the percentile below its bar.
- The counter keeps the N of the label apart from the later additions.

## Limits of this review

- The daily series are not saved in the notebook, so I compared the texts with the outputs and did not recompute them from prices.
- A shell command to read the protocol was refused by the edit lock on that file. I read the sections I needed with the read tool. Nothing was changed.

## Verdict

**Request changes: ready after changes.** F1 and F2 are short text corrections and need no new run. F3, F4 and F7 are best fixed at the same time, because after sealing the card accepts only dated notes. Then seal the card and the notebooks, and it is ready to merge.
