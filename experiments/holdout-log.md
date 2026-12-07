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

## Openings

| Date (UTC) | Rule | Card | Result |
|---|---|---|---|
