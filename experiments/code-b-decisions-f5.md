# Phase 5, code B — design decisions (fixed before any code)

> **Status:** fixed on 2026-12-10 (Phase 5, chat 3), before any code B was written; committed as the first commit of
> the code B branch. Reviewed afterwards by R3 together with the code.
> **Governed by:** `docs/evaluation-protocol.md` v1.1 and `experiments/phase-5-plan.md` (`c2110b0`). Nothing here
> changes either of them. Where this file fills a gap the protocol leaves open, it says so and marks it *[owner]*.
> **Scope:** plan D7-B (verdict, phase label, Sharpe without the best year, non-candle guard, expanding percentile,
> daily funding, kill switch). Cards 22–24 are **not re-graded**: their numbers are used only as test cases.

## Decisions

| # | Decision | Fixed | Why |
|---|---|---|---|
| B1 | Modules | `src/verdict.py`: `Criterion`, `Verdict`, `verdict`, `criteria_from_report`, `phase_label`, `phase_label_inputs`. `src/features.py`: `join_non_candle`, `daily_funding_signal`, `expanding_percentile`. `src/kill_switch.py`: `kill_switch_curve`. `sharpe_ex_best_year` lives in `src/report.py`, next to `yearly_returns`. | `report` must not import `verdict` (no import cycle). |
| B2 | Does the report call `verdict()`? | **No.** `verdict()` is a pure function of criteria; thresholds come from the card. | `build_report` already says "never the verdict": the referee is separate from the scale. |
| B3 | `Criterion` | Fields `name`, `passed`, `margin_se` (absolute distance in SE, protocol 8.3.a.2), `sensitivities` (name → True / False / None). **None (undefined, e.g. a NaN bootstrap CI) counts as a flip: it never helps firmness.** | As cards 23–24 pre-registered ("NaN bootstrap → at threshold"). |
| B4 | Known-answer test (card 22) *[owner]* | `known_answer=True`: N5 does not apply; firmness = "not applicable (known-answer test)"; no "mixed". **Gap:** protocol v1.1 8.3.c does not cover known-answer tests; to be written into the next protocol version. | Card 22 §5: "Inconclusive: not used"; its verdict is about the engine. |
| B5 | Inconclusive | Carries a reason: `"N5"` (protocol 4.3.b / 8.2.b, checked first) or `"card"` (a card's decision table). No firmness (8.3.c). | `phase_label()` needs the reason. |
| B6 | Mixed | A required bool (except known-answer), shown next to any outcome (8.4.b), against the card's benchmark (buy & hold if none). | Text such as "refuted, at threshold, mixed". |
| B7 | `criteria_from_report` | The template of cards 23–24: (i) net annual Sharpe **>** threshold; (ii) minimum DSR **≥** threshold; (iii) percentile **≥** threshold. The percentile source is declared: `"benchmark 3"` (one variant only) or `"max of N, main"`. Sensitivities: log returns, costs × 2, the declared seeds, and the bootstrap version of (i) (lower 95% CI > 0, per seed). Margin of (iii) through the Sharpe value at the threshold (8.3.a.2). | What the cards pre-registered. |
| B8 | Test cases 22–24 (v1.1, re-derived from their §9 and the note under protocol 8.3.c) | 22 → confirmed, firmness not applicable (known answer). 23 → **refuted, at threshold, mixed**. 24 → **refuted, firm, not mixed** (criterion (ii) fails by 2.913 SE and keeps failing under log returns and costs × 2, read from notebook 24's saved outputs). | 24 differs from its v1.0 label "refuted, at threshold": that is exactly the change 8.3.c makes. **No re-grading**: the card keeps its label; this is a test case. |
| B9 | `phase_label()` | The plan's definition, in its order. Constant `"not run — N5 by design"`. A NaN input, a known-answer verdict, or contradictory inputs (N5 met but "inconclusive" by N5, or the reverse; "inconclusive" for a reason other than N5) → `ValueError`. Returns the label, the text "DSR ≤ x (N = n)" and the yes/no of every condition. | The plan asks for an error instead of a guess. |
| B10 | `phase_label_inputs(report, bars, *, n_final)` | If `n_final` equals the report's counter, reuse its numbers; if larger, recompute the minimum DSR (both variances) and the percentile against the max of N with N = `n_final`, seed `seeds[0]`; smaller → `ValueError` (the counter never goes down). | The plan computes the inputs with N_final, at the end of the phase. |
| B11 | Sharpe without the best year | Best year = the calendar year (UTC, by the daily index) with the highest net return in `yearly_returns` of the strategy; partial years included; tie → the earliest. Drop its days; annual Sharpe (ddof 1, × √365) of the rest. Fewer than 2 calendar years → `ValueError` (the report writes "not applicable"). Added to every report block as an informative line. | Plan D10. |
| B12 | Non-candle guard (protocol 1.2.c) | `join_non_candle(bars, series, name)`: `assert_no_holdout(series, require_dev=True)` **before** the join; daily index at 00:00 UTC; no name clash; no filling (missing → NaN); series dates that are not candles are dropped with a warning. Tests: same P&L with and without the column; `assert_causal` catches a rule that reads tomorrow's value of the column; a series with holdout rows is refused. **Limit:** code cannot force a rule to read from `bars` instead of its closure; documented. | Plan D7-B; `docs/backtester.md` §9.3. |
| B13 | `expanding_percentile(x, *, min_periods)` | Past only (s < t), strictly below (protocol 6, B4); NaN values of the past are skipped; NaN when x_t is NaN or fewer than `min_periods` past values; `min_periods` required (the card fixes it). Reuse `market_profile.past_only_percentile` if it already computes exactly this. | Causal; consistent with B4. |
| B14 | `daily_funding_signal` (plan D8) | Holdout check first; each print time rounded to the minute and allowed only at 00:00, 08:00 or 16:00 UTC (else `ValueError`); duplicates after rounding → `ValueError`. Day t = sum of the three prints of day t (the 00:00 print of t+1 belongs to t+1). Fewer than 3 prints → NaN, with a `n_prints` column. Known at the close of day t (last print 16:00). | Rounding tolerates the API's millisecond offsets (e.g. 16:00:00.007, `src/funding.py`). |
| B15 | Kill switch (plan D9) | Trigger: first row whose equity (USDT, after costs) ≤ 0.70 × the running peak (the peak starts at the initial 1,000). The target is set to 0 from the next bar on, so the exit sale happens **at the open two days after the trigger row**; never re-entered. A trigger on the last row has no exit. Reported in the × 1 and × 2 blocks as a **sensitivity** (trigger date, exit date, final USDT, final USDT without it), with no verdict, DSR or label. | Same engine, sale paid. The extra day is causal: the fall is seen at the valuation open; the first decision after it is that day's close. |
| B16 | Documents | New `docs/kill-switch.md` (cites plan D9; the protocol has no kill-switch section). `docs/backtester.md` §3, §5, §9 updated. The protocol, the plan and the cards are not edited. | Session rules. |
| B17 | Plan hash | Report `sha256` of `git show HEAD:experiments/phase-5-plan.md` and `git ls-files --eol` for that file; change nothing. | The working-tree sha256 on Windows (2f7f6dbc…) differs from the one recorded at commit time (1998308758d0…); assumed cause: CRLF checkout. |
| B18 | Git | Branch `feat/phase-5-code-b`, this file as the first commit, one PR, full suite `python -m pytest -q`, merge commit by the owner. | As PR #33. |

## Hand-computed values (DERIVED; computed outside the repo and checked two ways)

- **Sharpe without the best year.** Daily returns 2020: +10%, +10%; 2021: −10%, +5%; 2022: +20%, −10%. Yearly:
  21%, −5.5%, 8% → best 2020. Sharpe of the rest (annual) = **1.662874473660449**; with every day
  6.6298356402380225.
- **Kill switch.** Flat fee 10 bps per side (no spread), opens 100, 100, 90, 80, 70, 60, 65, 70 (daily from
  2024-01-01; each close = the next open; the last close 70), always long, start at bar 1 (2024-01-02). Equity rows:
  899.100899, 799.200799, **699.3006993006994** (row 2024-01-04: ≤ 700 → trigger), 599.400599 (still long),
  sale on 2024-01-06 at 60 → **598.8011988011989** (final). Without the kill switch: …, 649.350649,
  **698.6013986013987**. Peak = the initial 1,000.
- **Expanding percentile.** x = [3, 1, 4, 1, 5, 9, 2], `min_periods` 3 → NaN, NaN, NaN, 0, 100, 100,
  33.333333333333336. x = [1, NaN, 2, 3], `min_periods` 2 → NaN, NaN, NaN, 100.
- **Daily funding.** 2020-01-01: +0.0001 (00:00:00.007), +0.0002 (08:00), −0.00005 (16:00) → **0.00025**;
  2020-01-02: +0.0003 (00:00), +0.0001, +0.0001 → **0.0005**; 2020-01-03: two prints → **NaN**, `n_prints` 2.
- **`phase_label()` boundaries.** Base: refuted, not mixed, N5 met, DSR 0.85, percentile 93, Sharpe × 2 0.4, Sharpe
  without the best year 0.3 → indications. DSR exactly 0.95 with confirmed → pass; confirmed but mixed → nothing;
  confirmed with DSR 0.949 → indications; DSR 0.80 → indications; 0.7999 → nothing; percentile 90 → indications;
  89.9 → nothing; Sharpe × 2 exactly 0 → nothing; Sharpe without the best year 0 or −0.1 → nothing; not run →
  not evaluable; inconclusive by N5 → not evaluable.
