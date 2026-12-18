# Phase 6, plan B: decisions for the run of card 35, part 3 (M6)

> **Written** 2026-12-18 (M6, local time), after review R6 (`experiments/review-run-card-35-f6.md`, commit `8368311`) and
> **before** the pre-run commit and any result of a plan B card is computed on market data.
> **What it is.** It adds W16-W20 to W1-W15 (not edited). Where they differ, this file governs. Same place in the
> hierarchy as W1-W15: if it differs from the protocol, plan version 1.4, U1-U21, S1-S17, card 35 or T1, T3-T11, T13-T16,
> they win and the work stops until the owner decides.
> **Why.** R6 findings 1-6 (0 high, 2 medium, 5 low; all accepted). Finding 7 asks only for a fuller rehearsal report.
> **Adoption.** The assistant explained these decisions to the owner in plain words; the owner adopts this file by sending
> the prompt that commits it.
> **Changes nothing:** no rule, variant, window, gate, threshold, seed, cost or counter.

| # | Topic | Fixed |
|---|---|---|
| W16 | Runs only through the launcher (R6 findings 1 and 6; replaces "or `unknown` if the variable is missing" of W15) | (a) The notebook **stops in block 1, before any data file is opened**, unless `PHASE6_M6_ATTEMPT` is a positive integer. (b) The launcher also puts the expected HEAD in `PHASE6_M6_HEAD`. The notebook asserts that HEAD equals it (this is the assertion of the code pin that card 35, 5c, asks for) and that `git status --porcelain --untracked-files=no` shows no change except, at most, this notebook; and that the notebook's cells on disk equal those at HEAD (only outputs may differ). (c) Before every attempt, the launcher reads the stamp of W5 and stops if any line has an attempt that is not an integer, is not a start in its log, or appears twice. (d) The real launcher has **no** command-line option that changes the log or the stamp path. The rehearsal and the tests change them only through the arguments of `launch()`, never from the command line |
| W17 | Data error and code error (R6 finding 2; replaces W12) | A **data error** is a `ValueError`, raised by one of the calls of W11 or W13, that `src/` raises because a number computed from the market data is undefined, NaN, zero where it must be positive, or "not applicable", or because no variant is eligible (W13). Every such message is listed, before the pre-run commit, with file and line, in a constant of the notebook (`DATA_ERRORS`, matched as text). **Any other `ValueError`** of those calls (for example a check that dates, thresholds, `n5_met` or `n_final` agree) is a consistency check of the code: the notebook prints its type and message and **raises it again**, the cell fails, and T7 applies (a fix that touches `src/` → stop, the owner decides). Any other exception type is a code error and is not caught (as W12) |
| W18 | N5 comes first in what is printed (R6 finding 3) | If N5 is not met (`rep.n5`), the decision table already gives "inconclusive (N5)" and the label "not evaluable", even when a data error of W11 stops the verdict. The notebook then prints "inconclusive (N5)", the label "not evaluable", and, apart, the data error caught. Route and counter are unchanged |
| W19 | Fixed paths and the window (R6 findings 4 and 5) | The notebook and the launcher **assert** that the stamp path is `C:\Users\Ivan Alejandro\Downloads\fase6-M6-inicio-calculo-35.txt` and the launcher that the log path is `C:\Users\Ivan Alejandro\Downloads\fase6-M6-bitacora-corrida-35.txt`, so that `USERPROFILE` cannot move them. At the end of block 3, before anything is printed (T5), the notebook asserts that the out-of-sample window of the report is 2020-01-01 → 2025-11-30 with 2,160 days (card 35, 3b); a failure is a code error (T7). Constants that are declared and not used are removed |
| W20 | Scope of W10-W11 (R6, answer 8) | W10 and W11 extend AM17 (b), which needs a verdict, to a verdict that cannot be computed because of a data error. It is a gap fill, written before any result; it can only give "not evaluable", never "indications" or "pass" |

**No outcome authorizes real money.**
