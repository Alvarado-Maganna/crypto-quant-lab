# The kill switch

Code: [`src/kill_switch.py`](../src/kill_switch.py). Decision B15 of
[`experiments/code-b-decisions-f5.md`](../experiments/code-b-decisions-f5.md). Tests:
[`tests/test_kill_switch.py`](../tests/test_kill_switch.py).

## 1. What it is

Lab rule 8 (`CLAUDE.md`: "Risk before return: position sizing, max drawdown limit, and a kill switch") and plan D9
(`experiments/phase-5-plan.md`). A kill switch is a rule that **stops a strategy** when its losses pass a limit, so a
broken strategy cannot keep losing money. Protocol v1.1 had **no kill-switch section**. Since v1.2, rule KS1 (protocol
section 12) makes this document part of the protocol: the kill switch is mandatory for any rule that goes to paper or
live operation, the owner chooses the trigger rule and the threshold before paper trading, and it is evaluated once a
day at 00:00 UTC for any bar size. In a backtest report it is still a sensitivity (sections 2 and 4).

Since protocol v2.1, paper and the first small money use the limit of OD6 (section 14): a fall of 50 % from the highest value, checked with the
close and sold at the next open. The 30 % below is still the one of the backtest reports.

## 2. The exact rule (B15)

1. Run the strategy's target position with the same engine (`backtest.run_positions`), with costs.
2. The **running peak** is the highest equity so far, starting at the initial balance (1,000 USDT).
3. **Trigger:** the first row whose equity (USDT, after costs, valued at the next open) is ≤ 0.70 × the running
   peak (a fall of 30% from the peak).
4. From the next bar on, the target position is set to 0, so the sale happens at the **open two days after the
   trigger row** (row k → sale at the open of k+2). Why two days, step by step:
   - the engine **decides at the close of t** and **executes at the open of t+1** (as for any signal);
   - row k of the daily table is **valued at the open of k+1**;
   - so the first decision that can use that value is the **close of k+1**, and its sale is at the **open of k+2**.

   The sale pays its costs, like any trade. The delay comes from the engine's convention (decide at a close, trade at
   the next open), with the switch reading the same equity numbers the engine reports.
5. **Never re-entered.** Once triggered, the strategy stays flat until the end of the window.
6. A trigger on the **last active row** has no exit (there is no later open to sell at; `close_at_end` already
   sells).

The code checks that the curve with the switch equals the curve without it up to the day after the trigger row: the
switch cannot change anything before it can act. It is an explicit `if not …: raise AssertionError(...)`, not an
`assert` statement, so it still runs under `python -O` (R3 finding 9).

### 2.1 The alternative R3 proposed (not adopted)

[v2.1] Adopted for paper and the first small money (protocol, OD6). B15 stays for the backtest reports.

R3 proposed a rule closer to plan D9 ("off" as soon as the fall reaches 30%), also without look-ahead: trigger on the
equity **at the close price**, `cash_t + qty_t × close[t]` (minus the estimated sale fee), which is known at the close
of t; then set the target of t to 0 and sell at the **open of t+1**, like any signal of the engine. That is **one day
less of exposure**. Its cost: the trigger uses a second valuation (at the close) that the engine does not use for its
daily table (valued at the next open); on Binance 1d candles the close and the next open are almost equal.

**B15 is kept**, because it uses the same numbers the engine reports, it is simpler, and it is conservative (it sells
one day later, never earlier). The kill switch is only a **sensitivity** here: it does not enter the verdict, the DSR
or the phase label, so this choice cannot change a conclusion. **For the owner, in Phase 6:** choose the real rule
(B15 or the close-price trigger) before a kill switch protects real money.

## 3. The 30% threshold

`KILL_SWITCH_DRAWDOWN = 0.30` is an **owner's assumption** (plan D9), tied to "1x, 100% of the capital", the size used
in Phases 4 and 5. With another size the same threshold would mean another risk. The real position size, and so the
real threshold, is decided in Phase 6.

- **Switching back on = a new version** of the strategy (plan D9: "new version (N10)"), with its own card; it is not
  a parameter to re-tune.
- **The carry (F6.1) declares its own threshold in its card**: its risk is not a 1x directional position.

## 4. How it appears in the report

Every report block (costs × 1 and costs × 2) has one line:

```
- Kill switch at 30% below the running peak, sensitivity (plan D9): no verdict, DSR or label: triggered on <date>
  (equity <x> USDT, peak <y> USDT at <date or the initial balance>); exit <date> at <price> (kill switch sale,
  <cause>); final <z> USDT against <w> USDT without the kill switch
```

or "not triggered (final <z> USDT)". The exit part says why there is (or is not) a sale (R3 finding 7):

| `exit_reason` | Markdown | Meaning |
|---|---|---|
| "kill switch sale" | `exit <date> at <price> (kill switch sale, caused by the switch)` | the first sale after the trigger row; `exit_caused_by_switch` is True: the run without the switch has no sale at that time |
| "kill switch sale" | `… (kill switch sale, a sale the strategy makes anyway, not caused by the switch)` | `exit_caused_by_switch` is False: the strategy itself sells at that open |
| "already flat at the trigger" | `no exit (already flat at the trigger)` | the position was already flat after the trigger row: nothing to sell (the switch only blocks re-entries) |
| "triggered on the last row" | `no exit (triggered on the last row)` | there is no later open to sell at | It is a **sensitivity**: it does **not** enter the verdict, the DSR, the
percentiles or the phase label. The numbers that grade a strategy are always the ones without the switch.

## 5. Limits

- **Valued once a day at the open.** It does not see intraday falls: a crash and rebound inside one day is invisible,
  and a crash is only acted on two opens later (section 2.1 has a rule that acts one open earlier).
- **Exchange outages:** if the exchange is down or the market gaps, the real sale can happen later and at a worse
  price than the next open (execution at the exact open is ASSUMED, as in the engine).
- **The real size is Phase 6's.** At 1x and 100% of the capital, 30% is a large loss; a smaller position would need a
  different threshold.
- **No re-entry logic:** the switch is a stop, not a strategy.

## 6. Worked example (HAND, `tests/test_kill_switch.py`)

Flat fee of 10 bps per side, no spread. Daily opens from 2024-01-01: 100, 100, 90, 80, 70, 60, 65, 70 (each close =
the next open; the last close 70). Always long, from bar 1 (2024-01-02).

| Row (open) | Price → valued at | Equity with the switch (USDT) | Note |
|---|---|---|---|
| 2024-01-02 | 100 → 90 | 899.100899 | buy at 100, fee 0.1% |
| 2024-01-03 | 90 → 80 | 799.200799 | |
| 2024-01-04 | 80 → 70 | **699.3006993006994** | ≤ 0.70 × 1,000 = 700 → **trigger** (peak = the initial 1,000) |
| 2024-01-05 | 70 → 60 | 599.400599 | still long: the target becomes 0 at this close |
| 2024-01-06 | sale at 60 | **598.8011988011989** | exit, fee paid |
| 2024-01-07 | flat | 598.8011988011989 | final |

Without the switch the strategy stays long: …, 649.350649 (valued at 65), then sold at the end at 70:
**698.6013986013987** USDT. In this example the switch sells near the bottom and ends **lower** than without it: a kill
switch limits a disaster, it does not promise a better result.
