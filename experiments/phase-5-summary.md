# Phase 5 summary — Intermediate and advanced models

> Closed: 2026-12-11 (phase-close PR). Protocol v1.1; plan `experiments/phase-5-plan.md` (`c2110b0`, not edited). Independent close review: R8, `experiments/review-phase-5-close-f5.md` (0 high, 9 medium, 11 low; all accepted; none changes a label, requires a rerun or adds to the counter).
> Labels used below: MEASURED (computed from committed data or code), ESTIMATED (preflight counts from the signal only), ASSUMED, DERIVED (calculated from other numbers under a stated assumption).

## 1. Question and analogy

**Question:** does any short-list model show *indications* of edge in development, after costs ×2, walk-forward and multiple-testing correction (DSR with the true N)?

**Analogy:** a phase II clinical trial. Calibrated lab (Phase 4) → missing instruments (code A and B) → protocol registered before the first dose (sealed cards) → every dose counts (trial counter) → "promising" is not "approved" (the holdout is phase III).

## 2. Mechanical verdict

Labels come from `phase_label()` and the sealed cards. They are not interpreted.

| Card | Model | Data (development window) | Counter | Trials | N | DSR | Label | Reason |
|---|---|---|---|---|---|---|---|---|
| 25 | F6.2 extreme funding | Binance BTC; USDⓈ-M funding rate; OOS 2021-01-01 → 2025-11-30 | directional | 0 | ≥ 32 | — (not run) | **not evaluable** | not run — N5 by design (estimated round trips 28 / 13, V1 / V2) |
| 26 | F8.1 ridge regression | Binance BTC spot daily; OOS 2020-01-01 → 2025-11-30 | directional | 11 | 32 (counter ≥ 32, floor) | **≤ 0.779** | **not evaluable** | single run: 22 round trips < 30 → inconclusive (N5). Criterion (iv) informative under N5: 1.169 vs 1.127 (0.103 SE). Mixed: no |
| 27 | F4.3 breakouts | Binance BTC spot daily | directional | 0 | ≥ 32 | — (not run) | **not evaluable** | not run — N5 by design (30 / 16, V1 / V2; D5 applied per card, P7) |
| 28 | F6.1 carry | Binance BTC spot + USDⓈ-M perpetual with funding; OOS 2021-01-01 → 2025-11-30 | carry | 0 | ≥ 1 | — (not run) | **not evaluable** | not run — N5 by design (20 / 18, V1 / V2) |
| 29–30 | Layers F7.3 / F7.2 | — | — | 0 | — | — | — | not run — condition not met (no signal card labelled "pass") |

**Answer to the phase question: it cannot be answered.** 4 of 4 short-list models are not evaluable with the data used. This is **not** evidence that no model has edge, and it is **not** evidence of edge.

## 3. What was learned

1. **ESTIMATED / MEASURED.** Every short-list card had at least one variant below 30 round trips (preflight counts from the signal only: F6.2 28 / 13, F4.3 30 / 16, F6.1 20 / 18; D5 applied per card, P7). F8.1 measured 22 round trips in its single run.
2. **MEASURED.** Sealed cards plus the two-step preflight stopped three cards before any trial was spent (0 trials each). Only F8.1 added to the directional counter (+11 → ≥ 32).
3. **Preflight estimates can err upward.** MEASURED: 22 round trips. ASSUMED: proxy of 38 (308 weekly decisions × assumed rate 0.25 / 2). DERIVED: realised rate ≈ 0.14.
4. **Informative only (N5 not met; not evidence of edge).** F8.1 MEASURED: exposure 87.0 %; final balance 17,468 vs buy & hold 12,595 USDT on 1,000; Sharpe 1.169 ± 0.408 vs 1.007 ± 0.420 (gap below 1 SE); max drawdown 69.7 %; 2020 +531.8 %; Sharpe without its best year 0.657. DERIVED: effective N 1.37.
5. **Open question, not graded (N5).** Whether F8.1 differs from buy & hold is a Sharpe-uncertainty question that this phase cannot answer. It is kept apart from the N5 fact (22 < 30).
6. **DERIVED.** At F8.1's turnover (22 round trips in 2,160 days), reaching 30 would need about 2,945 out-of-sample days (≈ 8.1 years), assuming constant turnover.
7. **DERIVED.** "DSR ≤ 0.779" is an upper bound. With N = 32, SR₀ = 0.863.
8. **MEASURED.** Infrastructure: backtest engine, search with refit (5 variants, 18.6 min), kill switch, F8.1 module, kernel `cql-venv` with a smoke test, 819 tests. Leak tests must change the *shape* of the inputs, not only their scale (R5).

**The only structural input for the direction question:** with the data used, the turnover of the short-list rules was too low for every card to meet N5 in the development window. Performance numbers from F8.1 do not enter the direction decision.

## 4. Reproducibility note

Notebook 26 reproduces from commit `2663f2b` (code pinned at `ed45919`) with the kernel `cql-venv`; at HEAD its pin assertion fails by design because `tests/test_f81_ridge.py` gained the post-run shape-change leak test (`ee72e16`). The notebook is not edited. Setup of `cql-venv` and the smoke test: `docs/backtester.md` and `README.md`.

## 5. Direction decision (owner)

Options considered: (1) pool coins (BTC + ETH; needs protocol v1.2 and +1 meta-rule); (2) finer data (4h / 1h); (3) another strategy family; (4) operations without a model (exchange for Mexico, paper trading, real kill switch, tax); (5) pause.

**Owner's decision, in the owner's words (Spanish original, 2026-12-11):**

> "Prefiero investigar antes de setear; tener dirección lo hace divertido. Primero la opción 2 (datos más finos). Si no se llega a nada, la opción 1 (juntar monedas). Si tampoco, después vemos dónde podría estar el pivote. La 4 es buena, pero va después."

**Translation:** "I'd rather research before setting things up; having a direction makes it fun. First option 2 (finer data). If it leads nowhere, option 1 (pool coins). If that doesn't either, we'll then see where the pivot could be. Option 4 is good, but it comes later."

**Conditions accepted with the decision (written before any new data is touched):**

- **C1 · Exit criteria for finer data, fixed in the next phase plan before any count.** Option 2 ends and option 1 starts if any of these happens: (a) the data audit shows no clean 4h candles for the development window; (b) the preflight (counts only) leaves cards below 30 round trips under the D5 rule; (c) estimated annual cost (round trips per year × 40 bps, costs ×2) exceeds a threshold fixed in the plan (proposed: 15 % of capital per year); (d) a model is run and labelled "nothing" or "not evaluable".
- **C2 · 4h first; 1h only if 4h fails,** and this order is written in the plan before the counts are seen.
- **C3 · New cards and the counter.** Cards 22–30 are not re-graded. Re-running models at 4h means new cards and new trials, and SR₀ rises with N.
- Option 1, if reached, needs its own plan and protocol v1.2 (+1 meta-rule).
- Option 4 (operations, paper trading) comes later. Any real money for "plumbing" without a model would need an explicit, written change of the "enter gradually" path by the owner; no result of this phase justifies it.

## 6. Rules carried forward

- The holdout (from 2026-12-01) is not touched; one opening per frozen rule, not before 2027-12-01.
- Cards 22–30 are not re-graded. `experiments/phase-5-plan.md` is not edited.
- Labels are mechanical. "Almost passed" authorises nothing.
- Any new rule goes in a new plan written (and committed) before touching data, and counts if it changes the protocol.
- No result of this phase justifies putting real money in today.
