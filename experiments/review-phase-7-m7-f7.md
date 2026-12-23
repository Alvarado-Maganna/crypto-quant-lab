# Review of the Phase 7 close (M7)

> Independent reviewer, 2026-12-23, on commit `1bc1e0ad7e1820cfc9498dd80c0fedff52e613a0`. Its text is kept word for word, except its last list ("Relevant files"), left out because it only had local paths of the owner's computer.
> The reviewer counts 15 low findings; its text lists more separate points than that, and the table at the end answers each one.

## Findings, as written by the reviewer

**Review of `main...feat/phase-7-close` (HEAD `1bc1e0a`): 0 high, 2 medium, 15 low**

This was a read-only review. I changed nothing, ran no notebook, strategy or suite, and did not open `data/`. The diff touches four files: `README.md` (+17 −2), `experiments/phase-7-summary.md` (new, 126 lines), `experiments/phase-7-m2-results.md` (+8) and `experiments/review-phase-7-m6-f7.md` (+5).

## 1. Figures

I checked about 190 items: about 150 in the summary and about 40 in the added README lines. They are numbers, hashes, SHAs, dates, PR numbers and file paths. My sources were cards 35 and 38, amendment 1, the M1 and M2 `results.json` files, the M2 and M4 results notes, `33_frozen_rule.md`, `trial-counter.md`, `holdout-log.md`, `sealed-files.json`, review 2 of M6, and git.

Everything below matches its source:
- **Hashes:** the four governing hashes, taken from the Git blobs. None of those files changed after its merge commit.
- **Card 38:** the whole numbers table, DSR ≤ 0.002, N = 67, percentile 8.5, costs 113.30, loss 371.18 and the hit rates 25.4 / 24.5 / 29.7.
- **Counters:** 64→65→67, 12→13 and 1→2.
- **M1:** P 37.5 % [35.40, 39.64], 38.2 %, 0.3525 and 0 of 2,000.
- **M4:** 7.9 [7.5, 8.3], 2.9 [2.6, 3.2], 5,930 / 8,017, 98.1–99.1 and 35.1–47.1.
- **M2 note:** −0.0165 [−0.0310, −0.0021] and 0.1166 (keys checked in JSON).
- **Card 35:** 27, 0.362, 64, 0.856 / 1.038 and 6,383 / 17,846.
- **Commits and paths:** all merge, seal, pre-run and run SHAs exist with matching messages. `sealed-files.json` has 76 entries (57 + 15 + 4). Every path and README link exists.

What differs or has no source:
- **LOW**, summary lines 107–112. The text gives merge times such as "2026-12-21 18:25:28". Git commit times, converted to UTC, are 1 second earlier in 5 of 6 rows (18:25:27, 19:02:49, 00:18:01, 03:49:19, 05:44:05); only #48 (23:03:56) matches. These times probably come from GitHub's mergedAt, which is not in the repo. The table header calls them UTC merge times, so a reader checking against git finds a mismatch.
- **LOW**, summary lines 82–97. The 16 idea dates and the ideas themselves have no source in the repo. Only the EMA idea is mentioned elsewhere (`phase-7-m2-results.md` line 61). The sealed list makes this table the primary record, so this is acceptable, but it cannot be checked.
- **LOW**, summary line 117 and README line 143. "1,523 tests" has no source in the repo, and I could not verify it read-only.
- **LOW**, summary line 5. "Every figure is copied from the file named next to it." Sections 4 and 5 name no file for most figures. For example, 38.2 %, 35.25 %, 5,930 / 8,017 and the 98.1–99.1 range have no file next to them. Also, 35.25 % comes from `results.json`, while amendment 1 line 43 shows 35.3 %.

## 2. Claims

- **MEDIUM**, summary line 54: "**This range rule had no edge.**"
  - The card supports "refuted, firm; nothing" and "not evidence of edge".
  - It also says the opposite of certainty: "The 95 % interval of the Sharpe (−1.019 to 0.593) still includes small positive values. The run does not prove that the true Sharpe is negative" (`38_range_4h.md` 7g).
  - This is "nothing" read as "does not work". Suggestion: "This range rule showed no edge."
- **MEDIUM**, summary line 68: "(2) Lab rule 3 asks for an embargo, and the walk-forward does not implement one."
  - In the repo, the embargo belongs to the purged k-fold (protocol 4.2.a–b).
  - `docs/backtester.md` lines 343–344 say the walk-forward needs none, because "no training day comes after a test day".
  - A reader would conclude that the graded walk-forward leaks future information, which no source shows. The real gap, if any, is that purged CV is not used.
- **LOW**, summary line 52: "The way to see better is more history or more independent markets, not more attempts." The power map never varied the length of history or the number of markets, so only the "not more attempts" part (N = 65 vs 80) is measured.
- **LOW**, summary line 53: "**No trick creates an edge.**" The source says this for the fair, invented market (`phase-7-m2-results.md` line 42). The bullet is not labelled SYNTHETIC, so it can be read as a fact about real markets.
- **LOW**, summary line 57. A MEASURED figure (25.4 %, BTC) sits next to SYNTHETIC figures (24.5–29.7 %) without labels. The 29.7 % comes from markets with drift (buy and hold Sharpe 1.007), not only zero-mean ones.

## 3. Omissions

- **LOW**, summary line 55. Only the losing M4 case is given. In storms_flat the dial ends with more money than its twin: median ratio 1.07, Sharpe +0.107 [0.100, 0.113] (`phase-7-m4-results.md` line 28). The headline "not a source of profit" still holds against buy and hold (line 63).
- **LOW**, summary line 63. Card 38's checklist has a second "no": the full metrics table has no row for the max-of-N random benchmark (`38_range_4h.md`, Costs and metrics). The summary implies that the plots were its only unticked item.
- **LOW**, summary section 2. Card 38's own limits are missing:
  - survivorship not ruled out (7f);
  - additional slippage of 0 ASSUMED (7g);
  - entry filter chosen after synthetic counts (7g).
- **LOW**, summary line 65. Only M2 defects "point 2" and "grid" are listed. Three others in `phase-7-m2-results.md` lines 53–55 are not: point 3c is weak in the rebound market, point 6 mixes the trick with costs, and the Sharpe flatters martingale 1x.
- **LOW**, README lines 137–138. They list only the three synthetic modules. They do not mention `src/h1_range.py` (added in Phase 7, commit `6adb058`), the only Phase 7 module used on real data.

## 4. Rules

I found nothing that contradicts the plan, the sealed list, amendment 1, the trial counter or the holdout log:
- Counters, budget and TC15 match.
- No label is regraded.
- The ideas table states 0 trials and "not a commitment".
- The summary does what the sealed list asks of the close: ideas with dates, none tested on real data.

Low findings:
- **LOW**, summary line 121: "only for a rule with 'indications' or 'pass' (protocol, section 10, rule 8)". Rule 8 also allows an owner exception, written in the commit that freezes the rule. As a rule carried forward, this says less than the protocol.
- **LOW**, summary line 68: "Protocol 8.1.c leaves free only sections 6 to 9". 8.1.c also frees Status and Related notebook(s) (protocol lines 675–676).
- **LOW**, summary line 72: "a reading of the old verdicts that changes no label". It has no source and sits close to the "no regrade" rule. It should say clearly that no card is re-read for grading.
- **LOW**, summary line 78: "Dates are Mexico City time." The data conventions in `CLAUDE.md` say "All timestamps in UTC".

## 5. Dated notes

- **`phase-7-m2-results.md` lines 63–69.** The figures and JSON keys are correct, and the 95 % interval equals mean ± 1.96 SE. Point 6 of the filter is judged in the friendly market (streaks), so this nuance from the fair market rightly changes no answer. The diff only adds lines. The file is `append_only` anchored at `0c5a2ee`.
- **`review-phase-7-m6-f7.md` lines 100–104.** The note is correct:
  - `.claude/skills/lab-close/SKILL.md` was created in `26267ab`, with line 16 "Open a pull request only if the owner asked for it."
  - Between `26267ab` and `edc1d06` only step 4 changed (commit `178c3ae`).
  - Review 2, finding 2, says the same. The diff only adds lines.
- **LOW**, `phase-7-m2-results.md` line 65: "in the point about point 6 above" is awkward. Suggestion: "in the bullet 'Point 6 mixes the trick with costs' above".

## 6. Language and Markdown

- **LOW**, summary lines 34 and 114. "Attempt" has two meanings: "Attempt budget: up to 2, both spent" (attempts = variants, plan TC4) and "One run, attempt 1" (the run number). A reader may think one of the two attempts was left unused.
- **LOW**, summary line 54: "Costs do not explain it". Here "it" refers to "had no edge"; the card says "the loss".
- **LOW**, summary line 68: "The protocol rules." An outsider may read "rules" as a noun. "The protocol prevails" is clearer.
- **LOW**, summary lines 3–5. Three consecutive `>` lines with no blank line between them render as one paragraph. This is the same as in the Phase 6 summary.
- Every table has a consistent column count, and there are no stray `+ ` bullets. Bytes in Git are LF and UTF-8.

**Totals: 0 high, 2 medium, 15 low.**

## Decisions

Sent by the owner with the M7 prompt 3 (2026-12-23). None of these changes a label, a number of a card or a counter.

| Finding | Decision |
|---|---|
| Medium: "This range rule had no edge" | Accepted. "Showed no edge", with the interval of the Sharpe |
| Medium: the embargo | Accepted. The text now says that the walk-forward needs none and that this is not a leak |
| Merge times 1 second apart from git | Accepted. The header says that they are the times GitHub reports |
| Ideas and dates without a source | Accepted. The table says that they come from a notebook outside the repository |
| 1,523 tests without a source | Accepted. The suite passed with 1,523 tests on this branch; the summary gives the date |
| "Every figure is copied from the file named next to it" | Accepted. Section 3 names the file of each block. 35.25 % stays: it is the exact value of `results.json` |
| More history or more markets was not measured | Accepted. Labelled DERIVED; Phase 8 has to measure it |
| "No trick creates an edge" | Accepted. Limited to the invented fair market |
| Hit rate without labels | Accepted. The four figures are given, with their labels |
| Only the losing case of M4 | Accepted. Both cases are given |
| Second "no" in the checklist of card 38 | Accepted |
| Limits of card 38 | Accepted. Added to section 2 |
| Three more defects of the M2 filter | Accepted |
| `src/h1_range.py` not in the README | Accepted |
| Rule 8 also allows an owner exception | Accepted |
| 8.1.c also frees Status and Related notebook(s) | Accepted |
| "A reading of the old verdicts" | Accepted. It says that no card is regraded and nothing is run |
| Mexico City time | Not applied. The UTC rule of `CLAUDE.md` is for data; these are dates of a notebook, and the table states the time zone |
| "The point about point 6" | Accepted |
| Two meanings of "attempt" | Accepted |
| "Costs do not explain it" | Accepted |
| "The protocol rules" | Accepted. "Prevails" |
| Three quoted lines render as one paragraph | Accepted |
