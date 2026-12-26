# Phase 8, M2: decisions for the basket engine

Status: fixed on 2026-12-25, before the engine's code exists. It applies protocol v2.0 (8.4.c and section 13) and the sealed
list of Phase 8. If they differ from this file, they win. A small prototype with invented prices was run outside the
repository to check BK4, BK5 and BK7; it graded no rule.

M2 adds **0 trials**. It uses invented data only. It never opens the audited prices, the rate file, the seen block or the holdout.
It does not compute the signal of E1 on real prices: that belongs to M4.

## Decided by the owner

**OD1. What stops M2.** A finding of the reviewer stops the module only if it:

1. changes a number, a verdict or a label;
2. lets a decision use information from its future;
3. touches real data;
4. leaves a rule of section 13 or 8.4.c without a test.

Any other finding is written down and does not open another round.

**OD2. The final bar is not measured again now.** The bar is sealed, so a new study would not change it. It can be done later if
it is needed.

## The account

**BK1. Files.** The engine is `src/basket.py`. `src/backtest.py` (one market) and `src/portfolio_bar.py` (the study) are not
changed.

**BK2. Inputs of the account.** Adjusted closes, one row per session and one column per market; adjusted opens of the **first
session of each graded month only**; cash returns, one per session; target weights, one row per graded month. The other opens
have no way in, because the audit did not resolve them. Any number of markets is accepted.

**BK3. Refusals.** The engine raises an error, and fills nothing, if: a price is missing, not finite or not above 0; a cash return is not
finite; the dates are not at 00:00 UTC, sorted and unique; the sessions are not exactly the expected ones, which the caller
gives; a date is after 2025-11-30 (`assert_no_holdout(..., require_dev=True)`); a graded month is missing between the first
and the last; there is no session before the first graded one; or a weight is not finite, is outside 0 to 1, or a row sums to
more than 1 (tolerance 1e-12).

**BK4. The account, day by day.** It holds 1,000 USD in cash at the last close before the first graded month. The first purchase is
at the first open of that month. At a monthly open, in this order:

1. each holding moves from the last close to the open, and the cash earns the return of that session;
2. the account is valued, V, and the drifted weights are measured on V;
3. the fraction paid is f = rate x sum of |target weight - drifted weight|, over the markets;
4. V x (1 - f) is split with the target weights, and the rest is cash.

That cash earns nothing more until the next session, because the interest of that session was already paid. On the other
sessions holdings move from close to close, cash earns its return, and nothing is traded. There is no exit cost.

**BK5. Two ways to pay.** An account pays either by the rate, as in BK4, or a given list of fractions, one per month
(needed by BK11). At costs x 2 each fraction is exactly twice the one at x 1, because the cost is taken from every part of
the account in the same proportion.

**BK6. Cash (PF3).** The return of a session is y / 100 x n / 365: n is the number of calendar days since the session before, and y the last
value of the rate dated on or before that session before. Days without a value are skipped. A value older than 5 calendar
days is an error (audit rules, A9).

**BK7. Second ledger, for tests only.** A separate, slow and simple account that counts units of each fund and dollars of cash, session by
session. It shares no function with the engine. Balances must agree within 1e-9, relative.

**BK8. Returns and metrics.** Daily return of the account minus the cash return of that session. Sharpe with ddof 1 and 252 days.
Drawdowns use the full account and include the starting balance. Lengths in years are calendar days / 365, first and last graded
session included.

## The rule and the count

**BK9. Signal and cap of E1.** As written in the sealed list. "Above" is strict. The cash return of the 12 months is compounded over the
same sessions as the fund. The cap uses every session of the last three calendar months, whatever their number. No month
length and no number of months is fixed in the code: the calendar gives 225 graded months, not the 226 of the study.

**BK10. Count before the run (PF8).** A function that receives the table of markets held and returns the number of months with a change
and the length of the window. It returns no price, return or balance.

## The grade

**BK11. Comparisons (PF7).** The basket goes through the same account. Shifted accounts take the shifted weights and the shifted fractions
paid, both moved by the same s. Equal risk uses the two standard deviations of the window compared, and is computed again for the
later window. The later window is read from the same accounts, without a new start.

**BK12. Undefined Sharpe.** As in the study (its addendum 1, O11): a strategy without a defined Sharpe fails the conditions that need it; a shift
without one counts as "not below" and stays in the denominator.

**BK13. Labels, alarm and range.** Labels and verdict follow PF9. The seeds have no default: the card gives them. "Mixed" compares
the balances without matching the risk, as in the study (O6), and decides nothing. The alarm sounds at a drawdown of 30 % or more
at a close. The range of PF11 uses month-end balances, so the drawdown of the real order is reported next to it measured in the same
way: the daily one is deeper. The card says that the alarm frequencies of the study are for accounts of 10 years.

**BK14. Door to the real data.** The loader is written and tested in M2 with invented files. It accepts prices only if `run.json` says that the
audit passed and every sha256 matches, and the rate only if it matches the record of the download. It is used for the first time in
M4.

## The old label (8.4.c)

**BK15.** `verdict.phase_label` asks for the Sharpe of the strategy and of its benchmark, and refuses to work without them. "Indications" and
"pass" need the first to be above the second. The study of Phase 7 (`src/power_map.py`) is closed, so it asks for the rule of v1.3 by
name and its results stay the same. No finished card is graded again.

**BK16. Known answer.** With every other condition met, a rule worse than its benchmark in Sharpe and in money gets no "indications" and no "pass",
in the old label and in the one for baskets.

**BK17. Version.** `PROTOCOL_VERSION` moves to 2.0, with its tests and `docs/backtester.md`, in the last code commit of M2 and not before.

## Tests

**BK18. Against the study.** Equality is required where the two rules are the same: markets held and cap (cash at 0, months of 21 sessions), direction
of the shifts, months with a change, and the conditions on one same series. For the whole account it is required in a market
that only moves in the first session of each month, with no gap at the open, no interest and no cost: there the drift inside the
month cannot matter. In general the two accounts differ, because the study keeps weights constant inside the month.

**BK19. No look-ahead.** Changing any price after a decision does not change that decision.

**BK20. Planted errors.** Tests are trusted only after they catch errors planted on purpose, in a temporary copy.

## Order

Part 1: account, cash and second ledger (BK1 to BK8). Part 2: rule and count. Part 3: grade. Part 4: old label, loader and version. Then the
reviewer and the pull request.
