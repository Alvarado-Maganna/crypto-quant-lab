# The kill switch

Code: [`src/kill_switch.py`](../src/kill_switch.py). Decision B15 of
[`experiments/code-b-decisions-f5.md`](../experiments/code-b-decisions-f5.md). Tests:
[`tests/test_kill_switch.py`](../tests/test_kill_switch.py).

## 1. What it is

Lab rule 8 (`CLAUDE.md`: "Risk before return: position sizing, max drawdown limit, and a kill switch") and plan D9
(`experiments/phase-5-plan.md`). A kill switch is a rule that **stops a strategy** when its losses pass a limit, so a
broken strategy cannot keep losing money. Protocol v1.1 has **no kill-switch section**: this document and plan D9 are
its only sources.

## 2. The exact rule (B15)

1. Run the strategy's target position with the same engine (`backtest.run_positions`), with costs.
2. The **running peak** is the highest equity so far, starting at the initial balance (1,000 USDT).
3. **Trigger:** the first row whose equity (USDT, after costs, valued at the next open) is ≤ 0.70 × the running
   peak (a fall of 30% from the peak).
4. From the next bar on, the target position is set to 0. The rows of the daily table are valued at the next open, so:
   - the fall is **seen** at the open that values the trigger row;
   - the first decision after that is the **close** of that day;
   - the sale happens at the **open two days after the trigger row**.

   The sale pays its costs, like any trade. This extra day is what causality costs: the switch cannot sell at a price
   it has not seen yet.
5. **Never re-entered.** Once triggered, the strategy stays flat until the end of the window.
6. A trigger on the **last active row** has no exit (there is no later open to sell at; `close_at_end` already
   sells).

The code checks (an `assert`) that the curve with the switch equals the curve without it up to the day after the
trigger row: the switch cannot change anything before it can act.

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
  (equity <x> USDT, peak <y> USDT at <date or the initial balance>); exit <date> at <price>; final <z> USDT against
  <w> USDT without the kill switch
```

or "not triggered (final <z> USDT)". It is a **sensitivity**: it does **not** enter the verdict, the DSR, the
percentiles or the phase label. The numbers that grade a strategy are always the ones without the switch.

## 5. Limits

- **Valued once a day at the open.** It does not see intraday falls: a crash and rebound inside one day is invisible,
  and a crash is only acted on two opens later.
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
