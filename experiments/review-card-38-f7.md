# Review R3: card 38 (H1, range on BTC, 4h), branch `feat/phase-7-m3-range`

Reviewer: independent. I reviewed the code at HEAD `bbc431c` and compared it with `main` (`00aa608`). The diff touches 5 files and nothing else. I read every file the prompt lists. All my tests ran in a `git archive` copy outside the repo (`C:\Users\Ivan Alejandro\AppData\Local\Temp\claude\s\177751205298\scratchpad\r3`, which has no data files). My scripts are in `...\scratchpad\work\`. I did not open any file in `data/` and used no real prices. I wrote nothing to the repo. This report is in English because it will be stored in the repo.

## Measured
- **Tests:** `tests/test_h1_range.py` gives 51 passed. The full suite gives **1,427 passed**, which is 1,376 + 51, with 0 failures (12 min).
- **Governing-document hashes:** the sha256 of all 6 Git blobs (`git show HEAD:<file> | sha256sum`) equals card §0 (lines 25–30). The 1h file hash in card §3 is the same as in card 33 (line 89).
- **My own version of the rule against `h1_signal`:** I wrote it in plain loops from the card §4 text only (`work/mine.py`). On 3,000 invented cases it gives **0 mismatches**. The cases cover integer grids with many ties, prices exactly at z = 0.2 / 0.5 / 0.8, flat bars, completely flat windows (R = S), noisy falls and L in {1, 2, 3, 5, 10, 20, 90, 180}.
- **Deliberate errors (28 mutants of `src/h1_range.py`):** the tests catch 24.
  - Two escapes do not change behaviour:
    - M19 (`min_periods=1`): from bar L on, the shifted window is always full.
    - M22 (the decision bar's own close may count as the "later close"): entry needs z ≤ 0.20, so that close can never reach 0.50.
  - Three escapes do change behaviour, but only in edge cases: M25 (an undefined z when R = S ends the waiting), M26 (when R = S, a close above S exits) and M27 (a 1e-9 tolerance on the break).
  - All four edge-zone mutants are caught: entry 0 and 0.20, exit 0.80, end of waiting > 0.20, upper half 0.50, touch ≤ 0.20 and break `<`. Look-ahead mutants (window without shift) and off-by-one mutants are also caught.
- **Synthetic counts, my own code (`work/counts.py`, my reading of decisions §2, seed 7, 100 markets):**
  - Chosen row (RB2 + RB3): L = 90 gives 110 / 103 round trips (5th percentile 95 / 89). L = 180 gives 60 / 54 (49 / 45). Time in the market 14–16 %. Reported: 103 / 98 (90 / 84), 58 / 53 (48 / 44), 14–16 %.
  - No filter: 360 / 310 and 245 / 197. Reported: 351 / 303 and 238 / 191.
  - With 3 markets: RB2 alone and RB3 alone also land close to the reported figures.
  - Reproduced within about 7 %.
- **"First idea" (2 touches of each level):** four reasonable readings give medians of **6 to 56** round trips for L = 90 and **6 to 31** for L = 180. Reported: 28 / 16.
- **DERIVED figures, recomputed:**
  - 1.645 × 1/√(2,160/365) = **0.6762**.
  - SR₀ (from `metrics.expected_max_sharpe`, SE 0.411): N = 67 gives **0.981**. The same function gives 0.908 at N = 42 and 0.948 at N = 54, matching card 33.
  - Sharpe needed to avoid "mixed" (constant volatility 61 %, buy and hold Sharpe 1.007, growth ≈ μ − σ²/2): **2.32 at 10 %, 1.93 at 15 %, 1.56 at 25 %**. This formula also reproduces the plan's 27 % / 38 % / 62 % (1.509 / 1.327 / 1.132).
  - Cost gate: 0.40 % per round trip at ×2. It passes up to 369 round trips over 2,160 days. This matches `phase6_preflight._cost` (its own hand example 2.4414715719 % reproduces).

## Assumed or not verified
- My synthetic market spreads Student t steps over 16 sub-steps per bar. The decisions file's "bar scale" wording allows other designs, which explains small differences.
- I did not check what the run engine does after 2025-11-30. That convention is inherited from card 33, and I did not re-audit it.

## Findings

| # | Severity | Where | What is wrong | Evidence | Proposed fix |
|---|---|---|---|---|---|
| 1 | Medium | decisions §2 (lines 27–51); card §2 (lines 56–57); sealed list line 19 | The sealed list says the two open points are "written in the card with a reason that uses no data, reviewed by R3 **before any count**". In fact, 15 filters were counted on synthetic data before R3, and "the filter was chosen after them". The text discloses this, but never reconciles it with the sealed wording. There are two readings: "count" means a real-data count, or any count. | sealed-list.md:19; decisions:27–29, 45–50; card:56–57 | In card §2, state the reading explicitly. Suggested wording: "the sealed list's 'count' is read as a count on real data; the choice between 15 filters used synthetic round-trip counts and the share of accepted moments in an ASSUMED invented range; no return was computed; 0 trials (protocol 5.1)". The owner should acknowledge it before the seal. |
| 2 | Medium | decisions §2 | The synthetic study steered the rule choice, but it cannot be reproduced. No script or output is committed. The other 10 filters are described in one sentence. The "first idea" gives 6–56 round trips depending on the reading. In one reasonable reading the first idea **passes** N5 (56 / 31), so "dropped because it would fail N5" cannot be checked. | decisions:40, 45–47, 50; my counts above | Before the seal, commit the script with its seed, the exact definition of all 15 filters and the output table, in `scripts/` or `experiments/` (not `src/` or `tests/`). Cite its hash in the decisions file. |
| 3 | Medium | RB10, RB15 against RB11 and the paragraph after RB13 | RB10 seals the preflight notebook and card sections 0–5. RB15 then requires the run notebook to check that "sealed files [are] equal to the seal". After the preflight, the notebook will hold outputs and §5 will hold filled lines (decisions lines 71–72), so that check fails by design. This is exactly the problem W2 had to patch in Phase 6. | decisions:66, 71–72, 79; run-card-35-decisions-f6.md W2 | Write the run's check now, as W2(b)–(d): code files equal file by file; the notebook compared by cell sources; card §0–5 equal to the commit that holds the preflight lines; and a one-time check that only the listed lines changed after the seal. |
| 4 | Medium | RB13 (4th case), RB17 | "A count was shown and an error that could change it is found → stop, the owner decides" names no default. The owner could see a failing gate, call it an error and re-count until a gate passes. That is choosing after seeing a number. | decisions:69, 81 | Add a mechanical default, as plan §4 does for "code error after P". The error must first be shown by a failing test committed before the second count. Both counts are reported, and the card runs only if **both** counts pass gates (b) and (c). |
| 5 | Low | RB2 rationale against the rule | The rule tests the lower **zone**, not the current support level. A new low can become S at bar t−1, for example a wick below the old S with a close above it, so no break is triggered. The rule can then buy at once, because an older bar touched the zone and a later bar closed in the upper half. The current S itself was never "come back from". | decisions:20; `_tested` in src/h1_range.py:57–60. Example: early low 100, rally to R = 200, wick to 95 at t−1 (close 105), close_t 105.5 → entry. | Reword the reason as "the lower zone was already tested", or say explicitly that S may be newer than the test. No code change is needed. |
| 6 | Low | RB2 rationale | "In a steady fall the price does not return to the middle of its recent range" overstates. The decisions file's own synthetic count accepts 17 % / 14 % of near-support moments in the invented fall. | decisions:20, 48–49 | Write "rarely returns" and cite the 17 % / 14 %. |
| 7 | Low | card §2, "How H1 differs" | "Never holds below the support" is false. The exit is decided at the close and executed at the next open, so the position is held below S for at least one bar, and through any gap. | card:61; card §4 Timing (line 122) | Reword: "it never stays long after a close below the support". |
| 8 | Low | RB17, card §5a | "At most 3 attempts", but it does not define what counts as an attempt (Phase 6 T14) or what happens after the third failure. The closed outcome list contains "not evaluable — technical", but no rule leads to it. | decisions:81; card:196; runs-decisions-2-f6.md T14 | Copy T14. Add: "after 3 failed attempts: stop, 'not evaluable — technical'; the trials count if the RB16 stamp exists". |
| 9 | Low | RB14, RB15, RB16 | Phase 6 safeguards that are missing: W14 (what "unchanged" allows: the stamp, try/except, prints); W16 (attempt number in an environment variable, HEAD assert, `git status` check); W19 (assert the fixed stamp path; assert the report window is 2020-01-01 → 2025-11-30, 2,160 days). These could wait for R4, but the decisions file will be sealed. | decisions:78–80; W14, W16, W19 | Add them to RB14–RB16 before the seal, or state that a later numbered decisions file, written before the pre-run commit, may add them. |
| 10 | Low | RB11, RB13; preflight notebook | The preflight has no attempt log, so "run once" and "no count shown" rest on the operator's word. RB13 also does not cover "a count was shown, the output is incomplete, and no error is found". | decisions:67, 69 | Before computing, append one line (UTC time, HEAD, attempt) to a fixed log in Downloads. Add the missing RB13 case: the shown count stands. |
| 11 | Low | src/h1_range.py; notebook cell 4 | If high, low or close contains a NaN, `h1_signal` keeps the previous state and outputs 0 or 1, never NaN. The preflight's stop on "undefined position" (RB11) would then never fire. The audited file makes this unlikely, but nothing asserts it. | h1_range.py:35–53; notebook cell 4 | Add `assert bars[["open","high","low","close"]].notna().all().all()` in the notebook, or make `h1_signal` reject NaN inputs. |
| 12 | Low | tests/test_h1_range.py | Three behaviour-changing mutants escape: M25, M26 and M27 (R = S cases and the 1e-9 break tolerance). Also, `test_a_rule_that_reads_the_next_bar_is_caught` accepts `ValueError`, so it could pass for a reason unrelated to causality. | mutation run above; test lines 177–186 | Add three small tests: R = S while waiting, long when the window becomes flat, close = S − 1e-12. Expect `AssertionError` and match "uses the future". |
| 13 | Low | card §5 line 145; RB9 | "About 15 % … (DERIVED, synthetic)" is a synthetic **measurement**, not a derivation. "About 1.9" is 1.93. The calculation leaves out costs and assumes time in the market is unrelated to returns, and the text does not say so. | card:145–146; decisions:60 | Label it "measured on synthetic data". Write "≈ 1.93 (DERIVED; costs ignored; constant volatility; exposure independent of returns)". |
| 14 | Low | card §5 count table; notebook | The "Active bars" column comes from `n_active`, which is every 4h bar in the window, not the bars spent in the market. A beginner may read it as time in the market. | card:159; phase5_signals.py:157 | Rename it "bars in window" or add a footnote. |
| 15 | Low | card header against protocol §11 | The card says "complete its checklist", but the checklist is not in the card. Card 33 did the same. The card also has no limitations section. | card:1; protocol:802 | Add the §11 checklist and a "Limitations" line in §7–9 after the run. |
| 16 | Low | card §3 line 88 | "No label horizon and no embargo" sits next to `purge_days=21` in §5c. The text never explains the 21 (it is protocol I5's minimum). | card:88, 235; protocol I5 | Add "purge 21 days, the minimum of I5". |

## Answers to the questions

1. **Contradictions with the sealed list, plan, amendment or protocol.**
   - I found no contradiction in numbers or rules:
     - levels, zones and exits match sealed-list lines 16–17;
     - variants L = 90 and 180 match amendment 1 (line 14);
     - N = 67 = 65 + 2 (TC3, TC9);
     - gates (a)–(c) match TC7 / D5;
     - the window and 2,160 days match TC5;
     - "mixed" is measured against buy and hold (TC9);
     - "nothing says little" is stated (amendment line 15);
     - thresholds 0.676 / 0.95 / 95 are the same as card 33.
   - Nothing sealed was reworded. The open points are #1 (the sealed list's "before any count" read against the synthetic counts) and #3 (internal to RB10 / RB15).
2. **RB2 and RB3.**
   - The decision rules are complete on the 3,000 cases: the order of waiting, entry and exit on the same bar never matters, because the zones do not overlap. RB5 covers the case R = S. Only "touch" and "later close" could be read two ways, and both readings act the same, because the decision bar can never be j.
   - The rule differs from its reason in #5 (it tests the zone, not the level) and #6 (the overstated claim about falls).
3. **Code against card.** They match exactly. My independent version gave 0 mismatches, including ties, flat bars and values on the zone edges.
4. **Future information.**
   - None found. Levels use `shift(1)` over bars t−L … t−1. The "tested" slice is `[t−L, t)`. The decision is executed at the next open.
   - `assert_causal` runs in the tests and in the notebook, with check dates that include bars not opening at 00:00. The look-ahead mutants M11 and M12 are caught.
   - Nothing is fitted, so there is no leakage.
5. **Deliberate errors.** 28 mutants, 24 caught. Of the 4 escapes, M19 and M22 do not change behaviour. M25, M26 and M27 change it only in flat-window or 1e-9 cases (#12).
6. **Synthetic counts.**
   - They are allowed: synthetic data with a declared seed adds 0 trials (protocol 5.1), and no return was computed.
   - I reproduced the chosen row and the no-filter row. I could not reproduce the first idea (#2).
   - Doing them before the seal should be stated more clearly (#1).
7. **DERIVED figures.** All correct (see Measured). The only gaps are wording: 1.93 rather than "about 1.9", and the assumptions not written (#13).
8. **Preflight notebook.**
   - It computes no return and prints only counts, gates and stamps. Every count is printed in cell 8, after all computing in cell 6. The only computed values an exception could print are 0 / 1 signals.
   - It cannot run without a committed seal: it needs a card on disk with the seal line, a commit holding that line, and code, governing documents, card §0–5 and its own cells equal to that commit.
   - It stops on another data file, because the sha256 is checked before the file is read.
   - Remaining gaps are #10 and #11. Also, installed package versions and `pyproject.toml` are not checked; versions are only printed.
9. **Run rules RB10–RB23.** The cases without a written answer are #3, #4, #8, #9 and #10. Of these, #4 lets someone choose after seeing a number.
10. **Template v1.3 and the protocol checklist.** All template sections are present, and §5a / §5b / §5c are complete. Missing: the §11 checklist and limitations (#15). The trials table and execution file and line references are replaced by pointers, as in card 33.
11. **Promises and warnings.** Overstatements: #6 and #7. "Nothing says little", "indications is unlikely", "not evidence of edge" and "no outcome authorizes real money" are all present. A missing warning: the 37.5 % power was measured at 50 % time in the market, and the power at ~15 % with ~100 round trips was never measured. The card hints at this but never says it outright.

## Verdict

**Request changes before the seal.** There are no high findings, and the signal code is correct. Findings 1–4 should be fixed or explicitly accepted by the owner before the Status line becomes "sealed". Findings 5–16 are wording and robustness fixes that do not change the rule.
