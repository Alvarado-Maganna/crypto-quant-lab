# Frozen rule: card 33, `donchian_55_20`, 4h (Phase 7, M5)

> Frozen on 2026-12-22 by the commit that adds this file. Plan: TC13 of `experiments/phase-7-plan.md`. Protocol v1.3,
> section 10, rule 8. **Frozen as a record. No exception. The holdout stays closed to this rule.** Adds 0 trials.
> Card 33 is not edited and not re-graded: its label is still `nothing (DSR ≤ 0.690, N = 54)`.

## 1. What is frozen

One variant: **`donchian_55_20` on 4h bars, BTC/USDT spot, long or flat.**

It was chosen mechanically. Card 33 does not name a variant to freeze, so rule 8 applies: the variant chosen in the last
expanding walk-forward fold. That is `donchian_55_20` (card 33, fold 6; the six expanding folds chose it). In the 2-year
rolling sensitivity, folds 3 to 6 chose `donchian_20_10`; rule 8 names the expanding window, so this changes nothing.

## 2. The rule

Section 4 of card 33 is the authority; this is a summary.

| Item | Value |
|---|---|
| Bars | 4h, built from Binance spot 1h klines: `long_flat.resample_bars(h1, "4h")`, then `intraday.drop_incomplete_bars(bars, "4h")`. Missing bars are not filled |
| Entry level | H = highest high of the previous 55 existing bars, current bar excluded |
| Exit level | L = lowest low of the previous 20 existing bars, current bar excluded |
| State | close > H → 1; close < L → 0; both strict; otherwise the previous state |
| Start | state 0 at bar index 55 (0-based), counted from the bar of 2017-08-17 04:00 UTC; not defined before |
| Decision and execution | decided at the close of every bar, executed at the open of the next existing bar |
| Size | the whole account or nothing; no leverage, no short |
| Costs | spot, 0.10 % per side plus the slippage of `src/costs.py` (20.00 bps per round trip of 1,000 USDT) |
| Call | `phase5_signals.f43_signal(bars, n_entry=55, n_exit=20)` |

Nothing above can change. Another length, bar size, coin, filter or exit is another variant and pays its trial.

## 3. Code and data

- **Code commit: `1bf3f5b3d3aa52e0cd9cdd5d31c9662f7e64f25d`**, the pre-run commit of card 33, the code that produced its
  result. Seal: `82bd8047f09dea659b6b13f179fb8fee93cc6712`. Run saved in `8b625228b6f6878b121d4f682ddde74965eef028`.
- When this file was written, the seven files marked "same" in the table were byte for byte the same on `main`.
  `src/search.py` and `src/report.py` had changed (pooled accounts and the protocol version stamp), which is why the
  commit of the run is the one that is frozen.

sha256 of the bytes stored in Git at that commit:

| File | sha256 | On `main` |
|---|---|---|
| `src/phase5_signals.py` | `37f5de74960646891b14c2659419e5d55b787b7811ecd2582b33fa804c836233` | same |
| `src/long_flat.py` | `417561101d6459edf24bfca45efdef371cff096154ce96c92d28ab3d1aa6335b` | same |
| `src/intraday.py` | `0f154050fa86d2d38f2d7019becee45a47066ef7b1b53675e87e72c8518ddf23` | same |
| `src/backtest.py` | `579aba313e7176b617773f6aab210779fce57916bd822c79380859870085e129` | same |
| `src/costs.py` | `f4c89aec7395ac56270c3aa549fe4c83ab457febb43c09012032572d4a1be7f0` | same |
| `src/metrics.py` | `f085e301595a3895cc1cfba7fb3486e9f962ae6f2c5a7fa4ce6a5b0473da2e0a` | same |
| `src/validation.py` | `60948d3c61965c1d92601829236e472f9d47326527b1e1698f46a8c66bf3b93d` | same |
| `src/search.py` | `607d8af2d48f5653950b760f8f134cf5f7eaf08e842cb06a42f53f612019f32d` | changed |
| `src/report.py` | `ceb668c0d7c0b884066ae91bc0fbc22d31daca77b3b625d6966dfdc0263d58d9` | changed |

| Record | sha256 |
|---|---|
| `experiments/33_f43_breakouts_4h.md` | `5090cc60269c6407024d79b614470201b9c5d2cd4d1a81805e58d9984c5e25cd` |
| `notebooks/33_f43_breakouts_4h.ipynb` | `f03216af4d33cb8d17fdbc392a1b7bd25b810002524f63b343e320c67c028d58` |
| 1h klines, 2017-08-17 to 2025-11-30 (quoted from card 33) | `f84a0ccc3d85094f2321b50ecaad338dfcb9e054c6a65316c17ea7104643989e` |
| 1d klines of the benchmarks (quoted from card 33) | `73e802e2cf52a535d96fd56f63845a5b4abb956d358b675ba79e49b1e2009520` |

## 4. Decision on the holdout exception

The owner was asked before this commit, with reasons for and against, and decided **no exception**. His words
(2026-12-22): "nop, estoy de acuerdo que mejor no" ("nope, I agree that it is better not to").

- **Reasons.** The label is "nothing". One year of data has an error of about ±1 in the annual Sharpe, and the rule was
  0.124 above buy and hold (1.131 against 1.007). Rule 7: one year answers "did it collapse?", not "does it have an
  edge?". Opening would add 1 trial and turn that stretch of clean data into "seen" for every rule.
- **Consequences.** No holdout window is fixed (TC13). By rule 8 no later exception is possible for this rule. The
  tables of `experiments/holdout-log.md` stay empty.
- No search of the repository found this rule, or any Donchian rule, run on data after 2025-11-30 (report of 2026-12-22).
  Nobody looks at how it did after that date.

## 5. What happens to the idea

Following trends stays open as an **idea**, not as this rule. The owner wants it considered for Phase 8. If it enters a
sealed list, it does so as a new hypothesis, with its exact rule written before any data, card 33 declared as a relative
already seen, and its own trial. "It almost passed" is not a reason to include it.
