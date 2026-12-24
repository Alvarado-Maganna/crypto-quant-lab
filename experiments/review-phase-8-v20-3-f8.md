**Third review: protocol v2.0, plan and sealed list (only what changed since review 2)**

This review was read-only, and I loaded no real data. Paths are relative to the repository.

Checks I ran:
- **Seal check:** `scripts/check_seals.py` reports 76 entries and 1 problem, `docs/evaluation-protocol.md` ("changes that are not committed"). That failure is expected.
- **Version tests:** `pytest tests/test_report.py -k protocol` gives 2 passed.
- **Hashes:** sha256 of the Downloads files: plan 706a9845…, list 3de7739e…, edits 630e4bff…. The copies in `experiments/` are byte-identical.
- **Append-only files:** the `git diff HEAD` of `experiments/phase-8-m0a-results.md` and `experiments/trial-counter.md` only adds lines. No old line is rewritten.

## Summary: 0 high, 1 medium, 6 low

## Status of N1 to N12

| Finding | Status | Where |
|---|---|---|
| N1 question 6 | Closed (owner decision written down) | `experiments/phase-8-sealed-list.md` lines 116-118; `experiments/phase-8-plan.md` row D12. See low L2 |
| N2 window of each condition | Closed | `docs/evaluation-protocol.md` PF9, new bullet at lines 1009-1010 |
| N3(a) daily returns | Closed | Sealed list rule 4, line 22 ("daily, close-to-close") |
| N3(b) weights before or after the cap | Closed | PF7 point 2 ("target weights, after the cap") |
| N3(c) cost of a shifted account | Closed | PF7 point 2 ("same fraction of its value"). Matches the study's code (`src/portfolio_bar.py` line 327, cost vector rolled). See L5 |
| N3(d) k in the later window | Closed | PF7 point 1 ("computed again for the later window") |
| N3(e) alarm dates | Closed | PF10; sealed list rule 6. See L6 |
| N3(f) reorderings | Closed | PF11 |
| N3(g) price source | Partly closed | Sealed list line 62 says when the source is chosen, but not by which criterion. See L7 |
| N3, new: direction of the shift | **Open (medium M1)** | PF7 point 2 |
| N4 later window not unseen | Closed | Sealed list lines 49-50; PF0 now says "last month of data". See L3 and L4 |
| N5 "can only" | Closed | PF9 "Why"; results note, new dated bullet |
| N6 "at least 6 of 10" | Closed, with one new overstatement | Plan section 5. See L1 |
| N7 checklist for baskets | Closed | Protocol line 876 maps the five items, and "5.4 does not apply" (5.4 is the USDT decomposition, not the DSR, so there is no clash with "pass") |
| N8 timestamp guard | Closed | PF2 |
| N9 opening value in the V4 row | Closed | V4 row, line 76 |
| N10 "published rule" | Closed | Plan line 8; sealed list line 8. No other file still says "published trend rule". See L2 |
| N11 version test | Partly closed (deferred by the owner) | Plan, M2 row: the known-answer test is planned |
| N12 TEMPLATE.md and test_report.py | Closed (owner decision: commit 1) | — |

Earlier findings that review 2 left partly closed:
- **M3(b):** now closed. Sealed list line 83: "How many versions of each kind it tried was not read".
- **L14:** now closed. PF6 points to the sealed list ("the sealed list declares them").

## Medium

**M1. The direction of the circular shift for random timing is not written, and the two directions give different sets.**
- **Where:** `docs/evaluation-protocol.md`, PF7 point 2, lines 982-987. This text is older than these edits, but it is a step of E1 that two people could compute differently.
- **Why it matters:** "moved in time in a circle by 12, 13, ..., T − 13 months" can mean forward or backward.
  - Shifting backward by s is the same as shifting forward by T − s. So the backward set equals forward shifts 13 to T − 12, which is not the forward set 12 to T − 13.
  - The two sets differ by one shift out of about 202, so the percentile can move by up to about 0.5 points.
  - That changes the label only if the percentile lands near 90, but it is a result that two correct programs could report differently.
- **The study already chose a direction:**
  - `src/portfolio_bar.py` line 134 (O1, confirmed in addendum 1): "the weights of month m are applied at month (m + s) mod T (np.roll by +s). The set 12..T-13 is not symmetric, so the other direction is a different set."
  - The M2 plan tests the engine against the study's code, but neither the protocol nor the sealed list states this direction.
- **Suggested sentence for PF7 point 2:** "A shift by s applies the target weights of graded month m in graded month (m + s) mod T, as in the study (`experiments/phase-8-m0a-decisions-addendum-1.md`, O1)."

## Low

**L1. "Slightly easier bar" is stronger than the evidence.**
- Where: `experiments/phase-8-plan.md`, section 5.
- The effect of the later-window condition, N 13 → 19 and 0.34 % costs on recognition was not measured. The condition on the later window alone may be a large step.
- Suggested wording: "with an easier bar (how much easier was not measured)".

**L2. Question 1 of the filter versus the new statement.**
- Where: sealed list, lines 107-110 and 8.
- Question 1 ("is there an exact published rule") was required, and the statement now says E1 is only "close to published ones". Read literally, E1 also fails question 1, and only question 6 is declared as failed.
- The questions were asked of families ("trend, industry leaders, value and carry"), so this is probably fine. Make it explicit: "Questions 1 to 9 were answered for each family; for trend, Faber and Moskowitz, Ooi and Pedersen give exact rules, and E1 is a variant of them."

**L3. PF0 does not say who names "the main studies of its rule".**
- Where: protocol lines 937-938.
- For E1 the window is already fixed, so no effect now. For a future card, add "(named in its sealed list)".

**L4. Faber, row 1 against rows 2-5.**
- Where: sealed list lines 80-81 and 47-50.
- Row 1 cites "a summary of its update ten years later", and rows 2-5 cite "Faber's 2013 update". If these are two different updates, the later one may have data after 2012. Then "It only leaves out the years of data of the main studies" is not fully true for a main study of the 10-month rule.
- Fix: state whether "the update ten years later" is the 2013 update.

**L5. "So the total cost is unchanged" (PF7 point 2) holds for the cost fractions, not for the dollars.**
- A fraction of a different balance is a different amount of money.
- Suggested wording: "so it pays the same list of cost fractions, in another order".

**L6. PF10: say when the drawdown is measured in a backtest, and what a new peak is.**
- The episode rule is clear. The backtest sentence does not say when the drawdown is measured (only paper and live say "with the close"), or whether a new peak means strictly above the old one.
- Suggested wording: "measured at each daily close; a new peak is a close strictly above every earlier one". This is information only, so no label effect.

**L7. The price source has a "when" but no "how".**
- Where: sealed list line 62.
- Suggested addition: "chosen by completeness and by the adjustment that PF4 requires (dividends and splits, the same factor for the open and the close), never by returns".

Cosmetic, not a finding: the new results-note bullet breaks its line before "(for the comparison...". It renders correctly and keeps the old lines untouched.

## Answers to the questions

- **Contradictions created by these edits:**
  - None of substance between files. The counters (18 → 19), the windows, the 0.34 % cost and the 18.8 years agree across the protocol, plan, sealed list, results note and trial counter.
  - The new PF9 bullet makes PF8, the DSR, the percentile, costs ×2, "without the best block" and the bootstrap all whole-window. Only the basket comparison is in both windows, and k is computed again per window. PF7 point 1 says the Sharpe comparison does not depend on k, so this does not move a label.
  - The only near-tension is L2.
- **Steps of E1 two people could compute differently:** only M1 (direction of the shift) still affects a reported number tied to a label. L6 affects reported dates only.
- **Untrue or too-strong sentences:**
  - L1 ("slightly").
  - L5 ("total cost is unchanged" in dollars).
  - Possibly L4 ("only leaves out"), depending on which Faber update row 1 means.
  - The sentence "that point was left 'to be checked'" (sealed list line 116) is not provable from Git, like the rest of that paragraph. It is already covered by "Git does not prove it".
- **Look-ahead, costs, market identity, security:**
  - No new look-ahead. The cap now names close-to-close returns of months m − 2 to m, and the trade is at the next open.
  - The PF2 guard is in place.
  - No secrets, data files or user paths are in the diff.

## What looks good

- Every N1-N12 point was either closed in the text or deferred by the owner on the record (N11 to M2, N12 to commit 1).
- The N1 decision is written honestly ("E1 does not meet question 6"), with its date, its alternative, and the fact that no price had been downloaded.
- The PF9 window rule, the alarm episodes and the PF11 blocks remove the ambiguities of review 2 with one sentence each.
- The append-only files only gained lines.

## Verdict

**Request changes (light).** There is one medium finding (M1, one sentence in PF7 point 2 before the seal). The low findings are wording that is cheap to fix now.

Files reviewed:
- `docs/evaluation-protocol.md`
- `experiments/phase-8-plan.md`
- `experiments/phase-8-sealed-list.md`
- `experiments/phase-8-m0a-results.md`
- `experiments/trial-counter.md`
- reference: `src/portfolio_bar.py` (lines 103, 134-135, 323-328)
- reference: `experiments/phase-8-m0a-decisions.md` (P7)
