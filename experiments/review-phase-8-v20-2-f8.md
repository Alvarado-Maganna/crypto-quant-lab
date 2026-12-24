**Second review: protocol v2.0, plan and sealed list for Phase 8 (uncommitted working tree)**

This was a read-only review and I loaded no real data. Paths below are relative to the repository. I ran three checks:
- **Seal check:** `scripts/check_seals.py` fails with one problem, `docs/evaluation-protocol.md` ("not committed"). That is the expected, deliberate failure. The append-only check on `experiments/trial-counter.md` passes.
- **Version tests:** `pytest tests/test_report.py -k protocol` gives 2 passed.
- **Edits file:** `Downloads/phase-8-v20-edits.json` has sha256 6f3dffa2ff48854bc990c304e34c8e1927c1be79310ff9495a23cd9cfb2b830d, as stated. A script applied its 21 old→new pairs to HEAD. The result matches the disk exactly for the protocol (10 edits), `CLAUDE.md` (4), `README.md` (3), `experiments/trial-counter.md` (3) and `experiments/phase-8-m0a-results.md` (1). Each "old" text appeared exactly once.
- **Copies:** `experiments/phase-8-plan.md` and `experiments/phase-8-sealed-list.md` are byte-identical to the files in Downloads.

## Summary: 0 high, 2 medium, 10 low (new findings)

## Status of the first review's findings

| Finding | Status | Where |
|---|---|---|
| H1 validation | Closed (owner decision) | Protocol PF0, lines 935-941; plan D10, line 27; sealed list lines 46-48 |
| M1 development start | Closed | PF1, lines 943-944 |
| M2 first graded month | Closed | Sealed list lines 43-44 ("month g - 13"; DBC Feb 2006 gives March 2007, consistent) |
| M3(a) +1 for v2.0 | Closed | PF6, lines 974-979; 5.5, line 595 |
| M3(b) uneven counting | Partly closed | Sealed list line 79: "Three kinds of modification" counts 3, but it does not say how many versions of each kind were read |
| M3(c) Moskowitz, Ooi and Pedersen (2012) as closest relative | Closed (it is now counted) | Sealed list lines 64-66 and 85 |
| M4 spread and slippage | Closed | PF5 at 0.34 %; sealed list line 50 |
| M5 filter of evidence | Partly closed | Sealed list lines 101-110: declared, Git does not prove it. This creates new finding N1 |
| L1 volatility cap benchmark | Closed | PF7 point 4; sealed list line 8 |
| L2 equal-risk mix | Closed | PF7 point 1 |
| L3 details of PF9 | Closed | PF9, lines 1003-1010 |
| L4 meaning of "refuted" | Closed | Line 1012 |
| L5 "at most 4.74 %" | Closed | Lines 1019-1020 |
| L6 short count wording | Closed | Lines 1014-1015; plan line 49; sealed list lines 54-55 |
| L7 random benchmark | Closed | PF7 point 2 |
| L8 signal difference | Closed | Sealed list lines 28-29 |
| L9 currency | Closed | PF14 |
| L10 timestamps | Mostly closed | PF2 and PF10. See N8 |
| L11 holdout window | Closed | PF1; sealed list line 60 |
| L12 checklist and scope | Partly closed | The scope and the benchmark line are fixed. Other checklist items are still not mapped for baskets (N7) |
| L13 firmness | Closed | Line 1012 |
| L14 sources | Partly closed | The order of steps at the open is fixed (PF4). The "+1 because published figures had been looked at" (PF6; trial-counter line 38) still cites no file |

## Medium

**N1. E1 fails a question of the filter that the sealed list itself calls required.**
- Where: `experiments/phase-8-sealed-list.md`, lines 106 and 110.
- Line 106 says questions 1, 2 and 6 (free data of 20 years or more) were required. Line 110 says the funds give about 18.8 years, "less than the 20 of question 6".
- Problem: read literally, E1 should not be a candidate, and PF13 (every candidate goes through the same filter) is not met as written. Only the owner can settle this. Pick one:
  - "Question 6 was answered on the data of each asset class (indices), not on the funds; the funds give about 18.8 years of graded months."
  - "E1 does not meet question 6 (18.8 years against 20); the owner accepted it on 2026-12-23 because no fund of the same classes is longer."

**N2. PF9 does not say on which window "pass" and the other conditions are measured.**
- Where: `docs/evaluation-protocol.md`, lines 1003-1010.
- Problem: only the comparison with the basket is named for both windows. The bootstrap of "pass" could be run on the whole window, on the later window, or on both. That choice can change a label between "indications" and "pass".
- Suggested sentence for PF9: "Except where a condition names the later window, every condition, including the bootstrap of 'pass', is measured on the whole window."

## Low

**N3. Choices still left when programming E1 from section 13 and the sealed list alone.**
- (a) **Daily returns:** the volatility cap does not say which daily return it uses. Close-to-close is implied but not written. Add "close-to-close daily returns" to rule 4.
- (b) **Random timing, weights:** PF7 point 2 shifts "the table of weights" but does not say if these are before or after the cap. Write "target weights after the cap".
- (c) **Random timing, cost:** "pays the cost that the original account paid" can mean the same fraction of the account or the same dollars. Write "the same fraction of its value".
- (d) **Equal-risk factor in the later window:** k is computed "over the graded window". For the equal-risk balance of the later window (reported, not graded), say whether k is recomputed on that window.
- (e) **Alarm dates:** PF10 "every date on which the alarm would have sounded" can mean every day at or beyond −30 % or only the first day of each episode. Pick one.
- (f) **PF11 reorderings:** say whether the 3-month blocks are permuted without overlap and what happens to leftover months.
- (g) **Data source:** it is left to the card (PF4). That is acceptable only if the card fixes it before the seal, because the source can move results.

**N4. Honesty of the later window.**
- What is right:
  - The window is well defined: graded months January 2013 to November 2025, about 12.9 years, so it meets the 10 years of PF0.
  - It is read from the same accounts.
  - The Sharpe comparison does not depend on k.
  - PF0 correctly says that only the holdout is unseen.
  - The published evidence already known about this window goes against trend, so the choice does not favour E1.
- What is missing:
  - The sealed list (lines 46-48) gives only the "after" reasons. It does not say that the later window was also partly seen: row 1 (Faber's "update ten years later", whose data may run past 2012), rows 6-11, the second "evidence against" bullet (after 2008-2009), and the search extracts.
  - PF0 says "starts after the main studies" without saying whether that means their publication or their last month of data. MOP 2012 is a publication date; Faber 2013 refers to its data.
- Suggested wording: "The later window is not unseen: rows 1 and 6-11 and the evidence against E1 cover parts of it. It only leaves out the 2007-2012 data of the main studies." In PF0, write "after the last month of data of the main studies of its rule".

**N5. "They can only make the label harder" is too strong.**
- Where: line 1022, and the new note in `experiments/phase-8-m0a-results.md` (line 44, "The three make the real bar stricter").
- Problem: a higher cost also lowers the basket's Sharpe. So for the basket comparison alone, "only" is not guaranteed, although it is very likely because E1 trades more.
- Suggested wording: "make the label harder (for the comparison with the basket, almost surely, because E1 trades more than its basket)."

**N6. "At least 6 of 10" claims more than the study measured.**
- Where: `experiments/phase-8-plan.md`, line 55.
- The study missed 59.6 % (interval 58.1-61.1). The results note says "about 6 of 10".
- Suggested wording: "about 6 of 10 (measured with a slightly easier bar)".

**N7. The checklist still has items a basket card cannot tick, and an unticked box means "does not pass" (line 817).**
- The items are lines 835 (1,000 USDT), 846 (walk-forward), 847 (2 years and 30 round trips), 851 (USDT decomposition 5.4, ×365) and 857 (firmness).
- Section 13 says it "governs where it differs", so this is legally covered. However, 5.4 is never addressed: it is unclear whether a basket card reports it, and if so with 252 days and in USD.
- Suggested checklist line: "[v2.0] Basket: PF14, PF0, PF8, PF7 and PF9 take the place of the items on 1,000 USDT, the walk-forward, the minimum sample, the four benchmarks and firmness; 5.4 is reported in USD with 252 [or: not applicable]."

**N8. The timestamp convention needs one guard sentence.**
- Where: PF2, line 951.
- Problem: "stored at 00:00 UTC of its own date" puts the open and the close at a time before either price is known. An engine that reads timestamps as "known at" would look ahead.
- Suggested addition: "The timestamp labels the date only; the open and the close of that day are used only as PF4 says."

**N9. The protocol's changes table (row V4, line 76) does not give the opening value of the new counter (≥ 18).** Every other counter's value is given there. Add "traditional markets, long only, opens at ≥ 18 (PF6)".

**N10. The statement says "published trend rule", but the exact rule is not published.**
- Where: sealed list line 8.
- E1 (12 months against cash, 1/7 weights, a portfolio cap of 10 %) is a variant of published rules.
- Suggested wording: "a simple trend rule close to published ones".

**N11. The version test.**
- Where: `tests/test_report.py`, lines 538-546.
- It does what its docstring says: a change to the protocol header, the template (either line) or `PROTOCOL_VERSION` alone makes it fail. It passes now.
- It cannot check that the code meets 8.4.c before `DECLARED_VERSIONS` moves to ("2.0", "2.0"); the comment admits this.
- Suggestion for the code PR: a known-answer test in which a rule worse than its benchmark in both Sharpe and money cannot get "indications" when the code version is 2.0.

**N12. Process note.** `experiments/TEMPLATE.md` and `tests/test_report.py` are changed but are not in the 21 edits or in the owner's list of files. They are listed in "Files touched by v2.0" (lines 85-87) and are not sealed. The owner should confirm them in the commit.

## Answers to the specific questions

- **Do the corrections contradict each other?** Between files, only N1 (inside the sealed list), N6 (plan against results note) and N5. Inside section 13, only the window gap of N2 and the k question of N3(d). PF9 fits the order of rules in D10: "confirmed" means every condition of "indications" is met, and PF8 failing after the run sends the card to rule 1, "not evaluable".
- **Do the numbers agree?** Yes, in every file:
  - Counters: BTC 67→68, ETH 13→14 and carry 2→3 in V4, 5.5 and trial-counter. Traditional markets open at ≥ 18 in PF6, trial-counter, plan D1 and the sealed list, and E1 takes it to 19 (sealed list and results note).
  - The 15 counted rules sum to 15.
  - Costs: 0.34 % in PF5, the sealed list and the results note; 0.29 % only where the text means the study.
  - Windows: about March 2007 to November 2025, and January 2013 to November 2025.
  - Study figures: 4.74 / 5.17 / 40.42 / N = 13 match the results table.
- **Look-ahead, costs, market identity, security:**
  - No look-ahead: the signal and the cap use closes up to the last close of month m and trade at the next open, and the cash rate uses the value dated on or before the start of each interval.
  - Costs include spread and slippage and are also run at ×2.
  - Market identity is stated: USD, the funds' listing exchange (PF14).
  - No secrets, data files or user paths are in the diff.

## What looks good
- All 21 edits apply exactly as the owner authorized, and no other sealed file changed.
- PF0 states openly that only the holdout is unseen.
- The counter choices now go against E1 (+1 for v2.0, MOP counted).
- PF4 and PF5 now fix the order of steps at a rebalance completely.
- The tie rules, the seed and the meaning of "refuted" are now in the protocol.

## Verdict
**Request changes (light).** No high finding. N1 needs one sentence from the owner, and N2 needs one sentence in PF9, both before the seal. The low findings are wording that is cheap now and impossible after a result.
