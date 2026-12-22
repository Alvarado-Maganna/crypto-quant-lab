# Phase 7 M3 decisions, part 2: before the single run of card 38

> **Written** 2026-12-22, after review R4 (`experiments/review-run-card-38-f7.md`, on commit `71617b7`) and **before** the
> pre-run commit and any return, balance or Sharpe of H1 on market data. What was already seen: the preflight counts
> (74 and 42 round trips).
> **What it is.** The numbered file that section 5 of `experiments/phase-7-m3-decisions.md` (RB1–RB23, sealed, not edited)
> allows for gaps of procedure. Where it is more specific, it governs; if it contradicts the sealed texts, they win and
> the work stops until the owner decides.
> **Adoption.** The assistant explains RB24 and RB25 to the owner in plain words; the owner adopts this file by sending the
> prompt that commits it.
> **Changes nothing sealed:** no rule, variant, window, gate, threshold, seed, cost, counter, `src/` or `tests/`.

| # | Topic | Fixed | R4 |
|---|---|---|---|
| RB24 | **An error found after the run has finished** | If it cannot change a computed number (a text, a label of a table), the numbers stand and the card says it; nothing is run again. If it could change one: stop. First, a test that fails because of the error, on invented data, is committed. Then only that error is fixed, and a new numbered decisions file, written before the second run, says how it is launched and, if a sealed file changes, how it is sealed again. The second run adds 0 trials (protocol 5.1) and is reported as "not blind". Both results are reported and **the more severe label is the official one**; from more to less severe: nothing, not evaluable, indications, pass. Without such a test there is no second run. So a second run can never improve the label | 4 |
| RB25 | **No eligible variant, only in the rolling walk-forward** | `report.build_search_report` stops as a whole and `src/` is sealed, so the outcome is "not evaluable — no eligible variant", also when the main walk-forward was complete. The message that names the fold is shown, the 2 trials count and the card is finished. It is accepted before the run: it needs both variants without a defined Sharpe in two years of training | 3 |
| RB26 | Undefined numbers inside `report.build_search_report` | A `ValueError` of that call that `src/` raises because a standard error, a probability, a variance term or V (a) computed from the market data is undefined, NaN or zero is a data error: "not evaluable — label undefined". "No eligible variant" keeps its own outcome. Each message enters `DATA_ERRORS` only if the line of `src/` that raises it is reached with undefined market numbers; the file and line are written next to it | 5 |
| RB27 | How a message is matched | By a regular expression that covers the whole message, not a part of it, with "nan" where the value is printed. **Residual risk, accepted:** a code error can still produce the same message. It can only end in "not evaluable", never in "indications" or "pass" | 6 |
| RB28 | The notebook is tied to the card and to the review | (a) Block 1 checks that the code block of section 5c of the card (fill commit) is, line by line and without the indentation, in the computing cell. (b) Before the stamp of RB16, the round trips of `h1_signal` on the loaded bars, counted with `phase5_signals.preflight_counts`, must be 74 and 42. (c) After the report and before anything is printed: the same count with the rules of `variants` themselves; the settings kept in the report (seeds, repetitions, N, thresholds, purge, rolling years, `train_start`, bar size), the names and order of the variants, and the N used by the label must be those of the card. (d) The launcher holds the sha256 of the notebook's cells and stops if HEAD has others. A difference is a code error (RB17) | 1, 14 |
| RB29 | Outputs of every attempt | The launcher copies the notebook to Downloads right after every attempt whose cells started, finished or failed, with the attempt and the status in the name, and never overwrites a copy. If Downloads has a copy of an attempt that the log does not have, it stops | 2, 9 |
| RB30 | Started by the launcher | Before any data file is opened, the notebook reads the log at its fixed path: its last line must be the start of this attempt at this HEAD | 8 |
| RB31 | Clean repository | The notebook and the launcher use `git status --porcelain --untracked-files=all`: nothing except, at most, this notebook's outputs | 7 |
| RB32 | Display | "Largest fall inside a day" keeps the name of the card with a note: it is the largest fall from the running peak measured at the opens of the 4h bars over the whole window, not the fall of one day. The sentence about the Sharpe of about 1.93 (RB9 b) is added to the ones said before the run. Each variant without selection is shown with its round trips and time in the market. The N is printed as read from the report and from the label. All warnings are counted | 10, 11, 13, 14 |
| RB33 | Two readings | `n_reps=1000` in `phase_label_inputs` is written although the card does not write it: N_final = N of the report, so it is not used. A stop in blocks 1 or 2 counts as an attempt (RB17), and adds no trial if the stamp of RB16 does not exist | 12 |

**Known and accepted:** someone who deletes the log, the stamp and the copies by hand can hide an attempt. No check on this
laptop prevents it; the commits and the owner's word are what remains.

**No outcome authorizes real money.**
