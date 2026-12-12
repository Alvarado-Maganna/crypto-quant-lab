# Phase 6 plan — Finer bars (plan A) → pooled coins (plan B) → new pivot (plan C)

> Written 2026-12-11 (Phase 6 M0) and **committed, together with protocol v1.2, before any 4h, 1h or ETH prices or returns are loaded for research.** Only metadata (first timestamps, gap counts) of Binance spot BTCUSDT/ETHUSDT 1h and ETHUSDT 1d had been seen, in notebook 20 (`experiments/data-availability-audit.md` rows 34, 38, 42); the thresholds of gate (a) were written by Claude without consulting those rows, and this is disclosed here. After the first new data is loaded this file is not edited; any change is a new plan version written before the step it affects, and it counts on the trial counter if it changes the protocol.
> Sources: owner direction decision and C1–C3 in `experiments/phase-5-summary.md` §5 (lines 43–59; sha256 `502eed684fd713f920ac311fd8360e09d563bdb8ef5facb42cb46e01ec207fa3`), protocol v1.2 (`docs/evaluation-protocol.md` §12), `docs/model-catalog.md`, `experiments/phase-5-plan.md` (not edited), R1 review `experiments/review-phase-6-plan-f6.md`.

## 1. Question

With finer bars (4h) **or**, if that is not enough, pooling BTC + ETH, does any model collect enough round trips (N5: ≥ 730 days and ≥ 30 round trips) to be evaluable? If it is evaluable, does it show indications of an edge after costs ×2, walk-forward and DSR with the true N?

Output: a mechanical label per card (D13) and which plan closed the phase and why. **No result of this phase authorizes real money.** "Indications" or "pass" leads to paper trading under the "enter gradually" path, never to money directly.

## 2. Owner decision (verbatim) and conditions

> "Prefiero investigar antes de setear; tener dirección lo hace divertido. Primero la opción 2 (datos más finos). Si no se llega a nada, la opción 1 (juntar monedas). Si tampoco, después vemos dónde podría estar el pivote. La 4 es buena, pero va después."

Translation: "I prefer to investigate before setting things up; having a direction makes it fun. First option 2 (finer data). If that leads nowhere, option 1 (pooling coins). If that fails too, we will see later where the pivot could be. Option 4 is good, but it comes later."

The owner then asked for plan B (ETH) and plan C (new pivot) inside Phase 6, one single protocol v1.2, and a cost threshold fixed in M0 before counting. C1–C3 are those of `phase-5-summary.md` §5. Two readings were fixed by the owner on 2026-12-11 and are written here so they are not read the other way at the close: **C1 is applied per card** (as `phase-5-plan.md` D5): option 2 ends when no plan A card is labelled "indications" or "pass". **C2 is narrowed to gate (b):** 1h only for a card that fails the 4h count gate.

## 3. Decisions (fixed 2026-12-11; owner: "va", details delegated to Claude)

| # | Decision | Fixed rule |
|---|---|---|
| D1 | Bars | **4h first.** 1h only for a card that fails (b) and passes (c) at 4h (D12). No 1h after (a), (c) or (d), including a 4h run labelled "not evaluable" because its real round trips were < 30. 1h is audited as a bar size of its own only if a card reaches A2. |
| D1.1 | 4h source | **Built from Binance spot BTCUSDT 1h klines** with `resample_bars` (00:00 UTC grid). A 4h bar with any missing hour is a **missing bar**. A missing bar is skipped: no decision at it, the held position continues, and the return up to the next available open is attributed to that next bar; indicators count existing bars only. The 1h klines are raw material for 4h; no 1h card, count or run before A2. |
| D2 | Windows | Binance spot. Development 2017-08-17 → 2025-11-30 (bars that close at or before 2025-12-01 00:00 UTC, protocol I2). Seen block 2025-12-01 → 2026-11-30 and holdout from 2026-12-01: untouched; holdout opening not before 2027-12-01. `assert_no_holdout` on every bar size and coin. **Each 4h (or 1h) card keeps the OOS start of its Phase 5 card** (as recorded in `experiments/trial-counter.md` / the card). |
| D3 | Plan A models | The directional entries of the catalog order used in Phase 5 (`phase-5-plan.md` D2): **F6.2 → F8.1 → F4.3**, all three, in that order, as new cards **31 (F6.2-4h), 32 (F8.1-4h), 33 (F4.3-4h)**. Chosen by that rule, not by any Phase 5 number. Out: F6.1 (own counter; full version needs code C) and the Phase 4 trio (F4.1, F4.2, F4.4). |
| D3.1 | Conversion rule | Every parameter the Phase 5 card counts in rows keeps the **same number, now in bars** (SMA(20) → 20 bars; `hold` H → H bars; `min_periods` 180 → 180 bars; F8.1 label horizon 30 → 30 bars). Same variants (V1/V2 …) with the same values. Two exceptions, chosen before any data (owner choice, delegated to Claude): **F8.1** decides at the close of the bar that opens Sunday 00:00 UTC and every 28 h after it by timestamp, re-anchored each Sunday (6 decisions per week); **F6.2** keeps its feature as the sum of the last 3 funding prints (24 h) known under protocol I7, not "3 bars". |
| D3.2 | Layers | F7.3 / F7.2: same numbers in bars (MA200 → 200 bars), only under the same condition as `phase-5-plan.md` (unchanged), run after M4 and before M8. |
| D4 | Protocol | One v1.2, committed with this plan; +1 meta-trial once. |
| D5 | Cost gate (c) | Annual cost = estimated round trips / (OOS calendar days / 365) × 0.40 % (costs ×2, simple, uncompounded, unrounded), **per variant**, from the preflight. **If any variant of a card is > 25 %, the card is not run** ("not run — cost gate", 0 trials). Exactly 25 % passes. Same threshold for 1h and, per coin, for plan B. Fixed by the owner on 2026-12-11 before any count. Reference (DERIVED, compounded): 25 % ≈ 62.5 round trips/year; on 1,000 USDT, (1 − 0.004)^62.5 ⇒ ≈ 222 USDT/year lost to costs, so a rule must earn ≈ +28.5 %/year before costs just to break even. |
| D6 | Costs | Spot 20 bps per round trip (DERIVED, notebook `21`), perpetual 10.02 bps; evaluation ×2; ×3 informative for bars below 1d (protocol I8). Assumption: intraday spread may be larger than measured. |
| D7 | Counter | Binance BTCUSDT spot directional: ≥ 32, +1 for v1.2 → **≥ 33** before any card. Every run card adds its variants (protocol I9, PC3); **F8.1 cards also add +1 per refitted benchmark (B1–B5), as `phase-5-plan.md` D6.** Cards not run add 0. ETHUSDT spot directional: opened at ≥ 1 by v1.2; plan B cards add to both. Carry ≥ 1, unchanged. SR₀ rises with N: that is the honest price of searching more. |
| D8 | Plan C | Session without data: rebuild the pivot table with what was learned (other family, operation phase, pause, other) and the owner decides in his own words. Nothing is run. |
| D9 | Out of scope | Holdout, seen block, re-grading cards 22–30, editing `phase-5-plan.md`, real money, leverage, operation phase (comes later), code C (two legs + funding), pooling a carry. |
| D10 | Plan B bars | **Always 1d**, however plan A ended. Fixed now so it is not chosen after seeing why A failed. |
| D11 | Pooling | Protocol PC1–PC4 on Binance spot BTCUSDT + ETHUSDT. Plan B cards: F6.2, F8.1, F4.3 at 1d, numbered after the last plan A card, sealed together. **Variants = exactly those of cards 25–27 (same values).** F6.2 reads each coin's own Binance funding (ETH from 2019-11-27 per notebook 20 metadata). F8.1 is fitted per coin with the card 26 settings. The BTC sleeve repeats 1d positions already seen in cards 25–27: disclosed, and counted as new trials. |
| D12 | Route | Section 4. The preflight **always computes both (b) and (c)** for every variant before routing. |
| D13 | Labels | `phase_label()` with the rules and thresholds of `phase-5-plan.md` D10, unchanged. N_final for plan A = directional counter after every plan A card that runs (4h and A2), before layers; for plan B = after every plan B card. Cards not run for (a), (b), (c) or a condition not met are reported as "not run — <reason>" and route as "not evaluable". M2 extends `run_status` in the code, with tests. |
| D14 | F8.1 preflight | F8.1-4h estimated round trips = decision points in the OOS window × 0.25 (ASSUMED, the card 26 value) / 2, for both (b) and (c). The measured 1d rate is not used. Plan B F8.1: same formula per coin. |

## 4. Gates and route (C1)

Gates are applied **per card** (cite V1/V2 …).

- **(a) Data.** Binance spot BTCUSDT 4h (D1.1) is not clean if any of: (i) first bar opens later than 2017-08-18 00:00 UTC or last bar does not open at 2025-11-30 20:00 UTC; (ii) missing bars > 1 % of expected bars; (iii) any single gap > 3 calendar days; (iv) bars cannot be aligned to the 00:00 UTC grid (I1); (v) on **complete days only**, 4h bars compounded to 1d disagree with the audited 1d candles (close differs by > 0.01 %) on > 0.1 % of those days. Same criteria for 1h (A2) and for Binance spot ETHUSDT 1d (plan B; (v) compares nothing for 1d). For cards that use funding, the funding series audited in notebook 20 is used as is. Failing (a) ends plan A (or B).
- **(b) Count.** Preflight (counts only, no returns): any variant with < 30 estimated round trips or < 730 OOS days → card not run.
- **(c) Cost.** D5.
- **(d) Run.** A run labelled "nothing" or "not evaluable" (D13).

Route:

1. **M1** audit 4h → (a) fails → plan B.
2. **M2** intraday code + tests (I1–I10, D1.1 missing bars, D13 `run_status`) + `scripts/run_notebook.py` fixed (kernel `cql-venv` + smoke test) before any run; adding `jupyter`/`nbconvert` to `requirements.txt` is confirmed with the owner there.
3. **M3** cards 31–33 sealed together → preflight 4h → (b) and (c) for every variant.
   - Fails (b), passes (c) → **A2**: audit 1h (a), 1h version as a new card (same conversion rule in 1h bars), preflight 1h → (b), (c). Failing again → out of plan A.
   - Fails (c) → out of plan A (1h would only cost more).
4. **M4** one run per surviving card (4h and A2 survivors), in D3 order, kernel `cql-venv` + smoke test; layers per D3.2.
5. If **any** plan A card is labelled "indications" or "pass" → **M8** close (next: paper trading). Otherwise → **plan B**.
6. **M5** ETH 1d audit (a), pooling code, plan B cards sealed together, joint preflight ((b) with effective round trips, (c) per coin) → **M6** runs → "indications"/"pass" → M8; otherwise → **plan C (M7)** → M8.

"Almost passes" and "almost 30" authorize nothing: no new variant, bar size or coin outside this route.

## 5. Fixed facts

N5: ≥ 730 days and ≥ 30 round trips. Costs: spot 20.00 bps, perp 10.02 bps (×2 evaluation). Measured in notebook 20: Binance spot BTCUSDT 1d from 2017-08-17 (3,028, 0 missing); funding 8 h from 2019-09-10; mark from 2019-12-23; metadata only: BTCUSDT 1h from 2017-08-17 04:00 with 28 gaps (128 h), ETHUSDT 1h similar, ETHUSDT 1d from 2017-08-17 with 0 gaps. Tests on `main` before this PR: 819 (stated in docs; the PR runs the full suite). Data live on the owner's machine.

## 6. Reviewers

R1 (done: `experiments/review-phase-6-plan-f6.md`), R2 intraday code, R3 plan A cards + preflight, R4 plan A runs, R5 plan B cards + preflight, R6 plan B runs, R8 close. Only those on the route taken are called. Each is a fresh subagent; the owner pasting the prompt is the permission.

## 7. R1 findings and how they were applied

All 22 findings accepted (H20 with one change: each card keeps its Phase 5 OOS start instead of 2020-01-01 for all; H9: pooling limited to directional experiments, carry unchanged). H1 → D13 · H2 → D1.1, (a)(i), (a)(v) · H3 → header, §5, (a) · H4 → I6 · H5 → §2 · H6 → D14 · H7 → D7 · H8 → D11 · H9 → PC1, PC3, D7 · H10–H12, H15–H17, H22 → protocol blocks (H12 without renaming the heading "Changes from v1.0", so existing links keep working) · H13 → D12 · H14 → KS1 · H18 → "Binance" throughout, I9 · H19 → D5 · H20 → D2, D3.2, route step 4 · H21 → D3.1.
