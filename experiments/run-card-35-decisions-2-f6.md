# Phase 6, plan B: decisions for the run of card 35, part 2 (M6)

> **Written** 2026-12-18 (M6, local time), after `experiments/run-card-35-decisions-f6.md` (W1-W10, commit `263f6b1`) and
> the stop of the preparation prompt, and **before** any notebook of card 35 exists and any result of a plan B card is
> computed on market data.
> **What it is.** It adds W11-W15 to W1-W10 (not edited). Where the two differ, this file governs. Same place in the
> hierarchy as W1-W10: if it differs from the protocol, plan version 1.4, U1-U21, S1-S17, card 35 or T1, T3-T11, T13-T16,
> they win and the work stops until the owner decides.
> **Why.** W10 named only `criterion_iv` and `verdict.verdict`, but its own example (an annual SE of 0) is raised first by
> `verdict.criteria_from_report` (`src/verdict.py`, lines 290-292), which section 5c calls before them. The preparation
> also found four points that W1-W10 did not say.
> **Adoption.** The assistant explained these decisions to the owner in plain words; the owner adopts this file by sending
> the prompt that commits it.
> **Changes nothing:** no rule, variant, window, gate, threshold, seed, cost or counter.

| # | Topic | Fixed |
|---|---|---|
| W11 | W10, completed (replaces its first sentence) | After `pooled.build_pooled_report` and `pooled.benchmark_oos` have finished, if **`verdict.criteria_from_report`**, **`f81_ridge.criterion_iv`** or **`verdict.verdict`** raises a data error (W12) on real data, the outcome is **"not evaluable — label undefined"**, read as AM17 (b) with AM20: everything already computed is shown, the trials count (W5), the card is finished (T13). It can never give "indications" or "pass". If `verdict.phase_label` or `pooled.phase_label_inputs` raises a data error, T11 with AM20 already decides: the same outcome, with the verdict shown |
| W12 | What a data error and a code error are (mechanical) | A **data error** is a `ValueError` raised by one of the calls named in W11 or W13. Any other exception type (for example `TypeError`, `KeyError`, `AttributeError`, `IndexError`, `NameError`, `AssertionError`, `ZeroDivisionError`) is a **code error**: it is not caught, the cell fails and T7 applies. The notebook prints the type and the message of every caught error. If it is found later that a caught `ValueError` came from a mistake in the notebook (for example, a wrong argument), that is a code error: T7, with the rule of T6 for numbers already seen |
| W13 | AM17 (a) in the notebook | If `pooled.build_pooled_report` or `pooled.benchmark_oos` raises a `ValueError` whose message contains **"no eligible variant"**, the outcome is **"not evaluable — no eligible variant"**: what was computed is shown, the trials count (W5: the stamp was written before), the card is finished. Any other exception of those two calls is not caught: T7 |
| W14 | "Unchanged" (W4) | The code block of section 5c stays unchanged if its calls, their arguments and their order are the same. Adding only these does not change it: the stamp of W5 just before `pooled.build_pooled_report`; `try` / `except ValueError` around the calls of W11 and W13 as those rows say; the assignment of `N_AFTER` and `N_FINAL`; and printing after every computation has finished (T5) |
| W15 | Attempt number, rehearsal place and later decisions | **Attempt:** the launcher puts the attempt number in the environment variable `PHASE6_M6_ATTEMPT`; the notebook writes it in the stamp of W5, or `unknown` if the variable is missing. The stamp is **appended**, never overwritten: one line per attempt that reaches the main computation. The real notebook has the real stamp path fixed; no environment variable can move it. **Rehearsal (W7 a):** the temporary copy runs **inside the temporary local clone** of W7 (b), outside the repo and without `data/`. **Later decisions:** a finding of R6 that changes a decision goes into `experiments/run-card-35-decisions-3-f6.md` (instead of the "-2" of W8), committed before the pre-run commit |

**No outcome authorizes real money.**
