# Holdout log

The data are split in time (UTC) into three blocks, defined in `src/validation.py`:

| Block | Dates (UTC) | Use |
|---|---|---|
| Development | up to 2025-11-30 (`DEV_END`) | build, choose and grade rules |
| Seen | 2025-12-01 (`SEEN_START`) → 2026-11-30 | a former holdout, already looked at; descriptive only |
| Holdout | from 2026-12-01 (`HOLDOUT_START`) | never loaded until a frozen rule is ready (policy below) |

Every opening of the holdout is logged in the table at the end of this file, **before** its result is known (date,
rule, card), and its result is added right after. An opening that is not logged here did not follow the policy.

## Policy (fixed 2026-12-06, notebook 19)

1. Only for a **frozen rule** that passed the protocol on the development block (costs, out-of-sample walk-forward,
   DSR with trials) and with a card **pre-registered BEFORE opening it** (exact rule, metrics, and what counts as
   a "disaster").
2. At least **12 months** of accumulated holdout (not before **2027-12-01**).
3. **One opening per rule.** If it fails and is modified, the new version is not tested on the same holdout.
4. Every opening is **logged here** and **adds to the trials counter**.
5. What has been opened becomes **"seen"**; the new holdout starts the next day.
6. **Every notebook calls `assert_no_holdout`.**
7. A holdout of 1–2 years answers **"did it collapse?"**, not **"does it have an edge?"** (SE of Sharpe ≈ 1/√years).
8. *(Added 2026-12-21, protocol v1.3.)*
   **Closed by default.** Following the process (rule 1, "passed this protocol") is not enough. Only a frozen rule
   whose phase label is **"indications"** or **"pass"** (`phase_label()`) may open the holdout.
   - **What is frozen:** one variant, chosen mechanically as the card says before its run; if the card does not say it,
     the variant chosen in the last expanding walk-forward fold. It takes the card's label as it was given; the label is
     not recomputed at the opening.
   - **Window:** the commit that freezes the rule also fixes the first and last day of its holdout window (rule 2 still
     applies). They never change, whenever the opening is run.
   - **Exception:** a rule with another label ("nothing" or "not evaluable"), or with no label, stays closed, unless the
     owner writes an **exception for that one rule**, with its reason, in the table below, **in the same
     commit that freezes it** and before it is run on any data after 2025-11-30. No later exception is possible. Its
     window starts the day after that commit and lasts at least 12 months.
   - An exception changes nothing else: rules 1–7 still apply and the label stays the same. The seen block is not a way
     around this rule: protocol 1.1.b still forbids choosing or grading a rule on it.

## Exceptions (rule 8)

| Date (UTC) | Rule | Label | Reason | Commit |
|---|---|---|---|---|

## Openings

| Date (UTC) | Rule | Card | Result |
|---|---|---|---|

Note (2026-12-26, Phase 8 M4): accidental looks, declared. They are not openings: no data file of these dates was loaded and no rule was computed or graded, so
the two tables above stay as they are and no counter changes. No figure is written here.

- **Holdout dates (from 2026-12-01):** a search extract showed a price of EEM of December 2026 (seen on 2026-12-24). Another one showed amounts of ETH with their value in
  dollars, from which its price on single days can be worked out, one of them 2026-12-25.
- **2026, seen block or exact day not recorded:** prices, payments and returns of VNQ; whether BTC was above a level on one date; the one-day change of BTC and ETH.

None was used to choose anything. The holdout window of card 39 starts on 2027-01-01, after them.

Note (2026-12-27, Phase 9 plan): one more look, declared. It is not an opening: no data file was loaded and no rule was computed or graded. On 2026-12-25 a published comparison between
two funds that hold closed-end funds was read. Its window ends in December 2026, so it includes months of the seen block and days of the holdout. Its rule was already counted (OE1). No figure is written here.

Note (2026-12-27, check review of the Phase 9 plan): the comparison of the note above was read while judging the idea of closed-end fund discounts, and it weighed in the author's opinion of
that idea. The idea has not been run on any data. If it enters the search of Phase 9, it is marked "not blind".

Note (2026-12-27, protocol v2.1): **paper trading is not an opening** (protocol, section 10, rule 8, and section 14). For the same frozen rule, without any change, the months in paper or with small money do not close its own holdout window; the card of the opening says that those months had been watched, and a new version cannot use them. The code of paper may load the earlier prices that the signal needs, only to compute the signal. It computes no return, Sharpe ratio or balance of days before the first day of paper, it is the only code that does not call `assert_no_holdout` (rule 6), and it refuses to grade.

Note (2026-12-27, check review of protocol v2.1): what is said in the note above of the code of paper is also valid for the code of small money (protocol, OD6).

Note (2026-12-29, Phase 9, signal of 6-12): **one download with dates after 2025-11-30, accepted by the owner** (`phase-9-amendment-6.md`, F3). The file of Shiller and the one of the H.15 come whole. A program removed in memory everything after October 2025 before anything was checked, shown or saved. It is not an opening: no rule was computed or graded with those months, and nobody saw them. While looking for the address of the rates, extracts of a search showed the rate of the 3-month bill of some days and months of the seen block. No figure is written here.
