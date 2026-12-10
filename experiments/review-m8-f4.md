Independent read-only review of feat/backtester-docs-protocol-v1.1 against main (6 commits, cd4e8ca..c29a30c). Every requested change (V0, B1–B9, F1, P1, P2, S1, A1, G1, R1, K1, N1, X1) is in the protocol, tagged [v1.1] and listed in the changes table. TEMPLATE.md, trial-counter.md, the README, the two catalog notes and the report.py docstrings were all updated. The forbidden files are untouched: the diff for cards 22–24, holdout-log.md and notebooks/ is empty. An AST comparison of src/report.py with its docstrings removed is identical between main and the branch, so no executable line changed. `.venv/Scripts/python.exe -m pytest -q` gives 573 passed. The system `python` has no pytest; the project venv does. The two DERIVED SR₀ values recompute exactly with `metrics.expected_max_sharpe` at an annual SE of 0.412: N = 20 gives 0.78309, N = 21 gives 0.79191. The main defects are in the new rules, not in transcription:
- The v1.0 text of 8.3.a–b was left unchanged and contradicts 8.3.c.
- K1 contradicts the protocol's own definition of a dataset (5.2) and the catalog's interpretation rule 3, which nothing annotates. Its rationale can also be gamed.
- P1 does not actually make "written before running" checkable.
- A1 misses that `assert_causal` cannot see non-candle inputs.
- The report still stamps "protocol v1.0" on every output (src/report.py:836).

## Findings

1. **problem.** Where: docs/evaluation-protocol.md:583-591 against :592-602.
   - What: 8.3.a and 8.3.b keep their v1.0 MUST wording: "A verdict is firm only if both hold … the margin to the threshold is ≥ 1 SE … If either fails, the verdict is at threshold". They carry no [v1.1] tag and no pointer. The text that "replaces the reading" of them exists only inside 8.3.c, so a reader of 8.3.a gets the v1.0 rule.
   - 8.3.c also changes 8.3.a.1, although it says "the sensitivities of 8.3.a.1 are kept". v1.0 asks whether the *verdict* changes under a sensitivity. v1.1's refuted-firm asks whether the *specific ≥ 1 SE criterion* keeps failing. The two differ when that criterion flips but another one keeps the verdict "refuted". Card 23 is an example: (iii) flipped under log returns (95.4) and under seed 323 (95.2), while the verdict held (review-m5-m7-f4.md, finding 5).
   - Fix: edit 8.3.a–b inline to say "[v1.1] superseded by 8.3.c; 8.3.a.2 margin measures still apply". State in 8.3.c that the sensitivity test is now per criterion for "refuted, firm".

2. **problem.** Where: docs/evaluation-protocol.md:393-398 against :421-433 (5.2.e); experiments/trial-counter.md:9.
   - What: 5.2 still defines a dataset as exchange + symbol + instrument (spot/perpetual) + frequency + block. It still says "A new dataset starts its own counter" and (5.2.b) "cumulative per dataset". K1(a) puts a price signal traded on the perpetual on the spot counter. K1(b) puts a funding signal traded on spot on a non-dataset counter. Neither line was amended.
   - The trial-counter table still has "Spot counter / Perp counter" columns and no column for the new "funding/basis" counter. So a perpetual price trial has no obvious column.
   - Fix: amend 5.2 and 5.2.b to say "per counter (5.2.e)". Rename the trial-counter columns to "Price counter (BTCUSDT spot 1d dev)" and "Funding/basis counter".

3. **problem.** Where: docs/evaluation-protocol.md:426-428 and Changes table :58; docs/model-catalog.md:136 and :265.
   - What: K1(b) ("applies whether it trades spot or the perpetual (e.g. F6.2 trades spot)") reverses catalog interpretation rule 3. That rule reads "Perp signal traded on spot → counter of the traded series (BTC spot, ≥ 18) … no laundering". Shortlist row 2 (F6.2: "BTC spot counter: ≥ 20 + 4 = N 24 → ≈ 0.97 … interpretation rule 3") is reversed too.
   - The Changes table cites rule 3 as K1's *source* without saying that K1 overrides it. The only catalog notes added are on F4.1 and F4.4, so the catalog now contradicts the protocol on the funding counter, which is the item Phase 5 will use first.
   - Fix: add a dated note to catalog rule 3 and shortlist rows 1–2 ("superseded by protocol v1.1, 5.2.e"), or a protocol sentence saying so explicitly. Add "overrides catalog rule 3" to the K1 row.

4. **problem.** Where: docs/evaluation-protocol.md:421-431 (5.2.e, rule quality).
   - What: K1 classifies by *what the signal reads*, and its Why asserts "Price tries do not make a funding-based Sharpe lucky". No evidence is given, and funding and basis co-move with price trend. A trend rule can be re-expressed through basis (which is computed from prices) or through funding, and so fall from a counter of ≥ 21 to ≥ 1. The DERIVED hurdle for F6.2 then drops from ≈ 0.97 to ≈ 0.58 (N = 5, SE 0.49, recomputed).
   - Uncovered edge cases:
     - Signals reading open interest, volume or mark price: they are neither "price" nor "funding/basis" under (a)/(b).
     - ETH or other-frequency price signals.
     - The BTC+ETH pooling that F6.1/F6.2 plan: the funding counter is named "BTCUSDT" only.
   - Fix: classify mechanically, for example "any input derived from a price series (including basis = perp − spot) is price". Add a check: if a funding/basis rule's position agreement with any already-tried price rule (6.a) is ≥ a pre-set level, it uses the price counter. Define the counter for open interest, volume and mark price, and for ETH/pooled signals.

5. **adjustment.** Where: docs/evaluation-protocol.md:425-433.
   - What: "starts its own counter … at ≥ 1" does not say whether that is the counter *before* the first funding experiment. If it is (like Phase 1 on spot), a 4-variant carry gets N after = 5 and SR₀ ≈ 0.584 (recomputed). Yet the reference beside it is "≈ 0.52 with N = 4".
   - The comparison "≈ 0.90 with N = 18" is stale: under v1.1 the inherited case would be N = 21 + 4 = 25 → 0.979 (recomputed). Also, 0.908 rounds to 0.91; the text copies the catalog's 0.90.
   - Fix: state "counter before = ≥ 1". Recompute the references as N = 5 (≈ 0.58) and N = 25 (≈ 0.98), labelled DERIVED, or drop them.

6. **gap.** Where: docs/evaluation-protocol.md:131-136 (1.2.c), docs/backtester.md:233-239 (section 5).
   - What: `assert_causal` cuts only `bars` (`rule(bars.loc[:d])`, src/backtest.py:315). The engine passes the rule only `bars.loc[:end]` (src/backtest.py:205-206). A funding, open-interest or mark-price series captured in the rule's closure is never cut, so look-ahead through it passes `assert_causal` and also passes `end`. `assert_no_holdout(require_dev=True)` checks only dates on or after 2025-12-01. It does not check dates after a walk-forward `end`, or the timing of an 8-hourly funding print against the daily close.
   - Fix:
     - In 1.2.c, require non-candle inputs to be passed as columns of `bars` (so `.loc[:d]` and `.loc[:end]` cut them), or cut them to the same date inside the rule.
     - Require that the card state the timestamp convention (which funding print is known at the close of t).
     - In backtester.md section 5, add the limit "assert_causal does not see inputs outside bars".

7. **gap.** Where: docs/evaluation-protocol.md:558-562 (8.1.b, P1).
   - What: "without outputs" is not operational. Nothing says what counts (for example every code cell with `outputs: []` and `execution_count: null`) or how a reviewer checks it. The rule also does not require that the run commit change *only* outputs and execution metadata compared with the pre-run commit.
   - Nothing stops someone from running locally, seeing results, clearing the outputs and then making the pre-run commit. This is the exact gap noted in review-m5-m7-f4.md, finding 1 ("nothing rules out earlier runs that were never committed"). Yet 8.1.b implies the pre-run commit removes the "author's word" problem.
   - Fix:
     - Define "without outputs" as above.
     - Require `git diff <pre-run> <run> -- <notebook>` to touch only outputs, execution_count and metadata, with the code-cell sources identical, checked by the reviewer.
     - Say plainly that the pre-run commit proves the code was fixed before the *committed* run, not that no earlier run happened.

8. **gap.** Where: docs/evaluation-protocol.md:370-374 (4.3.b, N1).
   - What:
     - "A card whose rule may trade rarely" has no criterion for who decides that.
     - "From how often the signal changed sign in the data already seen" lets the author compute the trade count on the window that will be graded. The trade count is itself an N5 criterion, so the author can tune thresholds until 30 is cleared without adding a trial.
     - A rule expected to give fewer than 30 round trips still runs and still adds +1 to the counter.
     - The round trip of a two-leg carry ("opening and closing both legs", catalog rule 1) and pooling BTC+ETH to reach 30 are not defined in the protocol.
   - Fix:
     - Make the estimate mandatory for every card.
     - Allow it only from parameters, or from data outside the test window, never from returns. Any parameter change after the estimate is +1 trial.
     - If the expected count is below 30, the card must say so and get the owner's go-ahead before running.
     - Define the two-leg round trip and whether pooling across coins is allowed.

9. **gap.** Where: src/report.py:836; docs/backtester.md:302-319.
   - What: `_to_markdown` writes "protocol v1.0" into every report. All future v1.1 experiments will carry the wrong version stamp. It cannot be changed in this docs-only branch, but backtester.md section 9 does not list it. Its item 6 lists only the missing `to_markdown` docstring, and section 7 still says "Report complete: Yes".
   - Fix: add to section 9: "report.py:836 stamps 'protocol v1.0'; fix in a code PR before the first v1.1 run."

10. **gap.** Where: docs/backtester.md:207-208, 290-291 (Execution conventions, Limits).
    - What: the limits call the spread + impact "measured". The source in src/costs.py:47-56 is 270 snapshots taken on 2026-11-19, 22:00–22:45 UTC, and the file's comment at :50 calls snapshot impact "a LOWER BOUND of real slippage". Applying that one window to every day from 2017 to 2025 is an assumption, not a measurement, and the lower-bound caveat is missing.
    - Fix: add a limit: "spread + impact measured on one 45-minute window (2026-11-19) and ASSUMED constant over 2017–2025; snapshot impact is a lower bound (costs.py:50)".

11. **adjustment.** Where: docs/backtester.md:279-282.
    - What: "ready for Phase 5 within its scope" sits next to section 9, which says almost the whole shortlist (F4.3, F8.1, F6.1, F6.2) needs several variants, two legs or funding. As written, it can be read as a go-ahead for Phase 5. Also, "Judgement (DERIVED)" uses a label that protocol 9.b defines for amounts.
    - Fix: "Ready only for single-fixed-variant spot 1d long/flat experiments; no Phase 5 shortlist experiment can run on it today (section 9)." Drop the DERIVED label from the judgement.

12. **adjustment.** Where: docs/evaluation-protocol.md:604-607.
    - What: "Card 24's failing criteria (ii) and (iii) failed by 2.913 and 1.694 SE" omits criterion (i), which also failed, by −0.969 SE. Under v1.0 that criterion is the one that made card 24 "at threshold" (review-m5-m7-f4.md:108-109). The note reads as if only two criteria failed.
    - Fix: "Card 24's three criteria all failed: (i) by 0.969 SE, (ii) by 2.913, (iii) by 1.694; v1.0's 'at threshold' came from (i)."

13. **adjustment.** Where: docs/evaluation-protocol.md:598 (8.3.c), experiments/TEMPLATE.md:114-116.
    - What:
      - "Inconclusive (forced by the minimum sample, 8.2.b): no firmness label" covers only the N5 case. Card decision tables also give "inconclusive" for "anything in between".
      - "Keeps failing under every sensitivity" does not say whether the criterion must still fail by ≥ 1 SE, or merely fail.
      - TEMPLATE section 9 still reads "Verdict: confirmed | refuted | inconclusive", with no firmness or "mixed" field.
    - Fix: "any inconclusive has no firmness"; "keeps failing (any margin)". Add "firm / at threshold; mixed" to TEMPLATE section 9.

14. **adjustment.** Where: docs/backtester.md:325-333 (section 10).
    - What:
      - Step 7 adds the trial-counter row *after* the run. Practice and the template do it at pre-registration: TEMPLATE 5b says "also add the row", and the counter rows were "planned" first (commit 5c8dd70).
      - The workflow omits the final `now_utc()` cell (8.1.d), the A1 check and the guided reading required by CLAUDE.md.
    - Fix: move the counter row (status "planned") to step 2 and update it after the run. Add the missing steps.

15. **adjustment.** Where: docs/evaluation-protocol.md:361, 473, 508, 519.
    - What: "No function yet" remains for the walk-forward optimism (4.3.a), the USDT decomposition (5.4), the non-binary random benchmark (benchmark 3) and the max of N random (benchmark 4). The same paragraphs now cite `report.walk_forward_optimism` and `report.shuffle_blocks`, and `report.dsr_usdt_decomposition`, `random_sharpes` and `max_of_n` exist.
    - Fix: replace each with the function name, tagged [v1.1] (v1.0: no function yet), as was done in the 3.2 table.

16. **adjustment.** Where: docs/evaluation-protocol.md:567-569 (8.1.d).
    - What: the rule requires only an *end* stamp, yet it says the card takes "start and end" from the notebook's output. `now_utc()` is a helper defined inside each notebook, not in `src/`, and a beginner will look for it in `src/`.
    - Fix: "the first code cell prints the start time and the last cell the end time with the notebook's `now_utc()` helper".

17. **adjustment.** Where: docs/evaluation-protocol.md:41-68 (Changes table).
    - What: the Section column omits section 11 for S1, N1 and F1, which all added or changed checklist lines (:680-686, :709-710). It also omits the template and the trial counter.
    - Fix: add "11" to those rows and a "files touched" note.

18. **adjustment.** Where: docs/evaluation-protocol.md:527-531 (6.a, G1); :426-427.
    - What:
      - The 99% threshold and the "≥ 1" floor carry no source and no label ([owner] or [post-inspection]), although the header says every number comes from a notebook.
      - "Twin" is defined only by example, while the report computes agreement with SMA(20) for *every* experiment (`position_agreement_sma20`).
      - The ≥ 1 floor cites notebooks 13, 20 and 21 but omits notebooks/05_funding_rates.ipynb, the dedicated funding study.
    - Fix: label 99% as a choice (owner or post-inspection), define "twin" (or say the flag applies to the SMA(20) agreement), and add notebook 05 to the list.

19. **adjustment.** Where: docs/model-catalog.md:380-383 (F4.4 note).
    - What: the note says "any other definition is another trial", but it leaves out two parts of the fixed definition: the first-bar reading (previous state 0, rule applied on that bar; card 24:299) and the data start of 2017-08-17 (card 24:76, :297).
    - Fix: add both.

20. **adjustment.** Where: src/report.py:13 (module docstring, B3).
    - What: the protocol marks B3 **provisional** (:509), but the report.py docstrings do not.
    - Fix: add "(provisional)" to the B3 line and to the `shuffle_blocks` docstring.

21. **adjustment.** Where: docs/backtester.md, throughout; README.md:28-36.
    - What:
      - Milestone codes (M2, M3–M4, M8), N5, SE, DSR, SR₀, V (a), "effective N", "round trip" and "warm-up" are used without definition at first use. CLAUDE.md requires a beginner-readable text.
      - In the README roadmap, only Phase 4 has a status. Phases 0–3, which are done, are blank and read as not done.
      - The branch uses the `feat/` prefix for a docs-only change (CLAUDE.md lists `docs/...`).
    - Fix: add a short glossary or inline definitions, fill in statuses for Phases 0–3, and use a `docs/` prefix for future docs-only branches.

## Areas checked with no finding

- Forbidden files: `git diff --stat main...branch` for experiments/22_*, 23_*, 24_*, holdout-log.md and notebooks/ is empty.
- Code safety:
  - only src/report.py changed (27+/26−);
  - the AST without docstrings is identical between main and the branch;
  - the only addition is the `to_markdown` docstring.
- Tests: 573 passed (venv). Collected per file: 25 / 30 / 47, matching backtester.md section 6. `grep -c n_variants tests/test_report.py` = 0, as claimed.
- DERIVED SR₀: 0.783092 (N = 20) and 0.791908 (N = 21) recomputed; the card-24 figure 0.783092 matches.
- Counter: ≥ 21 is consistent in the protocol (5.2, 5.5), TEMPLATE, trial-counter.md and the README. No stale "pending v1.1" or "DRAFT" remains in src/. The remaining "v1.0" and "≥ 18" mentions are historical, apart from findings 3 and 9.
- file:line citations in backtester.md:
  - src/backtest.py:74, 107-113, 116-132, 125, 135-139, 156, 158, 166-171, 169, 205-206, 298-320 and docstring lines 10-31;
  - src/report.py:707 and :711.
  All match.
- README and backtester.md figures for experiments 22–24 match cards 22–24 and review-m5-m7-f4.md:
  - experiment 22: 20,753.56, 0.884, 4,149.00, 0.782, 127, 6,203.75, 0.760, 161, 7,869.82, 0.741, 89.7 in [86.1, 92.5], 17 PASS;
  - experiment 23: 1.122331, 0.815, 94.7, 10,030.98, 12,594.54, 1.007, 116, 84.58%, 2,160 days;
  - experiment 24: 0.267479, 0.102, 38.7, 1,166.23, 33, 21.06%, 55.78.
  The F1 margins (0.750, 0.024, 2.913, 1.694) and 731→730 are also sourced.
- B1–B9 are present in the protocol at the stated sections, with [v1.1, was draft Bx] tags, and agree with the report.py docstrings and TEMPLATE 5c.
- R1/5.3.h, X1/2.2.b and the section 0 scope wording are present and consistent. The A1 checklist and template lines are present.
- Links and anchors (#changes-from-v10, backtester.md section anchors, relative links to src/, tests/ and notebooks/) resolve to existing files.

**Totals:** 4 problems (1, 2, 3, 4), 5 gaps (6, 7, 8, 9, 10), 12 adjustments (5, 11–21).
