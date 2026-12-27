# Phase 8, M4: decisions for the card and the run of E1

Status: fixed on 2026-12-26, before any audited price is opened and before the signal of E1 is computed. It applies protocol
v2.0 (section 13), the plan and the sealed list of Phase 8. If they differ from this file, they win.

## Decided by the owner

**OE1. N of the label (2026-12-26).** E1 is graded with N = 19, as the sealed list says. Published long-only results outside
crypto that were read on 2026-12-25, after the counter opened, do not raise the N of E1.

- Why: the rule was already in Git on 2026-12-24 (commit `0ee09fdf0aa50d64fbffc886f77c084c1bb13ac4`), so those readings could not shape it.
- Against: this is the reading more favourable to E1, and 5.1 taken literally leans towards counting them. The card says so.
- Count of the author, a floor: 3 clear results (the long side of a published study of closed-end fund discounts, and two real funds that
  buy such discounts) and 4 doubtful ones (closed-end funds that announce their end, small tender offers, announced mergers, insider
  purchases). One more group of "portfolios against the index" was mentioned without naming its rules and cannot be counted.
- For information, the card also reports the DSR with N = 21 (the sealed list), 22 (19 + 3) and 26 (19 + 3 + 4).
- The 3 clear results are added to the counter "traditional markets, long only" before any other hypothesis uses it.

## Fixed with the prompt that carries this file

**OE2. What stops M4.** A finding of the reviewer stops a step only if it: (1) changes a number, a verdict or a label; (2) lets a
decision use information from its future; (3) opens real data before its turn or shows more than allowed; (4) leaves a rule of
section 13 without a test or a check. Any other finding is written down.

**OE3. Holdout window of E1.** Rule 8 of section 10 asks the commit that freezes the rule to fix it: **2027-01-01 to 2027-12-31**, twelve
whole graded months. It starts in January because a price of EEM of December 2026 was seen by accident (EK9). It opens only if the label is
"indications" or "pass", with its own card, and adds to the counter. This file and the card do not open anything.

## Technical decisions

**EK1. Files.** Card `experiments/39_trend_seven_markets.md`; count `notebooks/39_trend_count.ipynb`; run
`notebooks/39_trend_seven_markets.ipynb`; code `src/trend_card.py`; tests `tests/test_trend_card.py`. The engine, the grade and the
loader are not changed.

**EK2. `src/trend_card.py`.** The constants of the card, and pure functions that receive a `BasketData` already loaded. It does not
import or name the loader's function, reads no file and prints nothing. The two notebooks are the only places that load the real data.

**EK3. Constants.** First session 2006-02-28; first graded month 2007-03; last one 2025-11; later window from 2013-01; cost 0.0034 per side;
N = 19; other N = 21, 22, 26. Seeds: 39 (bootstrap of "pass"), 139 (interval of 95 %), 239 (range of drawdowns). They were chosen from the number of the
card.

**EK4. The count.** After the seal, once. It computes the table of markets held and shows only: graded months, graded sessions, years,
months with a change, and whether PF8 is met. It shows no fund, month, weight, price, return or balance, and does not say how many markets are held.
It does not compute the volatility cap.

**EK5. If the count falls short,** the label is that of `label_not_run`, there is no run and the counter stays at 18.

**EK6. The run.** Everything is computed and checked before anything is shown. The checks stop the notebook without showing a number:

1. calendar: 225 graded months, 4,719 graded sessions, 155 months in the later window, 201 shifts;
2. `Grade` keeps the cost, the three seeds, the first and last month, the later start (2013-01-02) and N of EK3, and `weights_are_capped` is true;
3. the markets held are those of `trend_signal` on the same data, and the count is the one recorded in the card;
4. 19 first opens come from Yahoo, as in the audit, and no more than 126 closes (the audit also covers sessions before 2006-02-28).

**EK7. What the run shows.** Label, verdict and each condition of PF9; metrics of the rule, the basket and the capped basket, and the Sharpe of the
rule at costs x 2; both windows; percentile against the shifts and how many were undefined; the four DSR; balances at equal risk; "mixed";
dates of the alarm; range of worst drawdowns with the real order measured in the same way; balances and drawdowns in a figure. No price, return
or weight of a single fund is printed or saved: the license of the prices is personal.

**EK8. Attempts.** The owner launches the run. A technical failure before any result is shown allows another launch of the same commit, at most
3 in all, each one in the log. A failure after a result was shown stops everything, and the owner decides.

**EK9. Note for the holdout log.** Prompt 1 appends a dated note that declares the accidental looks. It is not an opening: no rule was computed.

**EK10. After the run.** The outputs are saved without interpretation, then come the reviewer, the guided reading, sections 6-9 of the card, the
counter (18 to 19) and the pull request. Nothing else is tried on the same history.
