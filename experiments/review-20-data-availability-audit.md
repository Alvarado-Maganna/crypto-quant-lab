# Review: notebook 20, data availability audit

Branch `feat/20-data-availability-audit`, commits `7348ffa` (docstring) and `7bd9aee` (notebook 20 +
`experiments/data-availability-audit.md`). Reviewed 2026-12-08 against the 8 rules of the review brief.

**Independence note.** This review was written by the same agent that wrote the notebook. It is not the independent
`reviewer` subagent of CLAUDE.md, which the owner asked not to run without permission.

**What was checked, read-only (no file of the notebook or `src/` was changed):**
- `git show 7348ffa`, and the full test suite: **471 passed**.
- Every request in the notebook's code, for its end bound.
- The text of every cell output and of the audit table, searched for value columns (`open`, `high`, `low`, `close`,
  `volume`, `funding_rate`, `markPrice`, `sumOpenInterest`, `price`). The only hits are endpoint names
  (`markPriceKlines`) and the words "open interest".
- The 1h gaps, recomputed from the cached open times.
- Two metadata-only calls to Bybit's `instruments-info` (statuses and counts, no prices), to test finding 1.

## Findings

### 1. Grave: the Bybit survivorship conclusion is wrong for linear perpetuals (rule 5)

**Evidence.** The notebook (section 7, Key takeaway 5) and the audit table read "0 retired" for Bybit linear and
Bybit spot. They take this as "consistent with removing dead pairs from the list". But Bybit's
`/v5/market/instruments-info` returns **only `Trading` instruments by default**. ccxt makes that default call and adds
a second call for `status=PreLaunch` (ccxt `bybit.py`, `fetch_future_markets`). It never asks for `Closed`. A direct
call with `status=Closed` (category `linear`, paged with the cursor) returned **1,094 instruments**: **319 closed USDT
linear perpetuals**, 496 closed USDT linear dated futures, 274 closed USDC instruments and 5 `PendingOpen`. Bybit
keeps its dead linear contracts; the notebook simply did not ask for them. For **spot**, the `status` parameter
was ignored (every call returned the same 383 USDT `Trading` pairs). So for spot, "the API does not expose retired
pairs" is proven; "Bybit deletes them" is not.

**Effect.** It changes a conclusion. The "floor" framing still holds, but the evidence offered for it (Bybit = 0) is
an artefact of the query. For linear perpetuals, Bybit is in fact the **best** source found here of a list of dead
pairs.

**Fix.**
- In `usdt_markets`, add an explicit raw call for Bybit linear with `status=Closed` (paged), and count retired
  perpetuals from it.
- Reword section 7, takeaway 5, the catalog paragraph on cross-sectional universes, and the 4 survivorship rows of the
  table.
- Label the Bybit-spot statement "measured (API exposes no retired spot pairs)", not "documented removal".

### 2. Grave (by the brief's rule 1, "saved"): two files with open-interest values are stored in `data/`

**Evidence.** Section 4b downloads the first Binance metrics file per symbol through `src.data.binance_vision.download`
into `data/20_data_availability/vision/`:
- `BTCUSDT-metrics-2020-09-01.zip`
- `ETHUSDT-metrics-2021-12-01.zip`

These zips contain OI values. They are gitignored and never shown, but they contradict section 0 ("only those times
are cached").

**Fix.** Download into a temporary directory and delete it after reading the column names and `create_time`, or
store only the times (as every other cache does). Delete the two existing zips.

### 3. Medium: the spot `aggTrades` request with `fromId=0` has no end bound (rule 2)

**Evidence.** Section 5 calls `publicGetAggTrades({"symbol": ..., "fromId": 0, "limit": 1})` with no
`endTime`. Its answer passes `assert_no_holdout` (through `guarded`) and turned out to be 2024-12-08. Still, the
request itself does not end before the holdout. If the API's window were shorter than the time since 2026-12-01, the
answer would be holdout data, caught only after it arrived. Every other request carries
`endTime`/`until` ≤ 2026-11-30 23:59:59.999, checked one by one:
- Binance klines, forward, through `EndCapped`.
- Bybit klines, backward, through `EndCapped`.
- Both funding loaders (`endTime` = end − 1).
- Both OI endpoints, including the 2021 test and the `limit=300` test.
- `first_id_at` (`min(start + 1 h − 1, END_MS)`).
- The USDⓈ-M refusal test.
- `measured_page`.
- The first-candle loop over 535 pairs.
- The HEAD requests (days ≤ 2026-11-30, months ≤ 2026-10). The two metrics files downloaded are from 2020 and 2021,
  and their stamps pass `assert_no_holdout`.

`load_markets` is a post-holdout snapshot of metadata (no prices); the notebook says so.

**Fix.** Find the oldest served trade with time-bounded requests. For example, bisect on `startTime` with 1-hour
windows that end before `END_MS`. Or document the exception in section 0.

### 4. Medium: the first date of the Binance USDⓈ-M trade files is the first *monthly* file, not the first file (rule 4)

**Evidence.** `first_existing(MONTHS, ...)` only checks monthly zips; it found 2020-01. The perpetual trades from
2019-09-08 (section 1), so daily files for 2019 may exist. The table writes "2020-01 (monthly file)" with label
"measured (first file)", which reads as "first available".

**Fix.** Also bisect the daily files before the first month, or relabel the column "first monthly file".

### 5. Medium: post-inspection labels are wrong in both directions (rule 7)

**Evidence.**
- **Labelled "post-inspection" although fixed before the run:** the funding gap definition (section 2) and the
  1h-only choice for mark and premium (section 3).
- **Changed after inspection without the label:**
  - the `distinct times` / `repeated times` columns of section 4b (added after seeing 576 rows for 288 times);
  - the "aggTrades" / "trades" relabelling of the file rows;
  - the `fmt_span` minutes fix (cosmetic).
- **Labelled correctly:** the retired / not-trading-yet split (section 7).

None of these changes a conclusion. The retired split, however, made the wrong Bybit linear reading of finding 1
look stronger (7 not active became 0 retired).

**Fix.** Label each item by when it was decided: "fixed before the run" or "post-inspection".

### 6. Medium: some "documented" and "measured" labels do not match their source (rule 4)

**Evidence.**
- **Binance OI API row, "documented (30-day rule)":** no source is cited. What *was* measured supports the rule. The
  run started 2026-12-08 00:02 UTC and the first 5m row is 2026-11-08 00:05, so the window is run − 30 days. The
  **23 days** are those 30 minus the 7 holdout days (2026-12-01 → 12-07) that the cut at `HOLDOUT_START` removes.
  So the notebook's explanation is correct. Fix: cite the Binance docs page, or label it "inferred from the
  measured first timestamp".
- **Binance spot aggTrades API row, "measured":** "1,000 rows/call" and "1 h max per time window" are documented,
  not measured here. Fix: split the label.
- **Vision metrics rows:**
  - the frequency "5 min" comes from one file;
  - the stamps were read as UTC (an unverified assumption, written only in the notebook);
  - the first date relies on a monotone bisection.

  None of this appears in the table. Fix: add "(first file only; UTC assumed)" to the row.
- **Survivorship rows, "documented (removal of retired pairs)":** nothing documents it, and for Bybit linear it is
  false (finding 1).

### 7. Minor: the table's legend gives one gap definition, but funding uses another (rule 6)

**Evidence.**
- The legend of `experiments/data-availability-audit.md` says "Gaps = runs of missing steps".
- Funding rows use "intervals longer than the usual one" and write `0 (interval changes: 0)`.
- Inside the notebook both definitions are explained. They are consistent for this data (every interval is 8 h).
- `longest interval: 8 h, ending 2019-09-10 16:00` is an arbitrary tie (`idxmax` of equal values) and carries no
  information.

**Fix.** Give the funding definition in the legend, and write "none" when the longest interval equals the usual one.

### 8. Minor: Bybit OI first dates at fine intervals are isolated rows

**Evidence.**
- For BTC 1h, the first row (2020-07-20 08:00) is followed by a 359-hour hole; continuous data starts 2020-08-04 08:00.
- The 5min, 15min, 30min and 4h first dates (all on 2020-07-20) were found by bisection only. They are probably the
  same isolated rows.
- The table shows them as plain first dates; takeaway 3 explains it only for 1h.

**Fix.** Add "(isolated first row; continuous from 2020-08-04 at 1h)" to the BTC rows.

### 9. Minor: rows-per-day and MB-per-day are statistics of market activity (rule 1, borderline)

**Evidence.** Section 5 prints the median, min and max of aggTrades per day, and the MB per day of the trade files.
They are row counts and file sizes, which the brief asks for (e), not prices or returns. But they are also a measure
of trading activity.

**Fix.** Keep the median, which the estimate needs. Consider dropping min and max. The owner should confirm this
reading of rule 1.

### 10. Minor: reproducibility (rule 8)

**Evidence.**
- **Run order:** execution counts run 1 → 25 with no hidden state. All caches are under `data/20_data_availability/`
  (gitignored), with names from `src.data.ohlcv.cache_path`.
- **"cache" never shows:** the "calls" column promises "cache" when a series is read from `data/`, but the cached info
  keeps the original call count.
- **Rolling endpoints are not cached:** the Binance OI API, the aggTrades depth, market lists and HEAD sizes are
  re-queried on each run, so a later run gives different numbers (shallower OI, then none after 2026-12-31). The run
  time is stamped in the table, but the raw answers are not kept.
- **The cache does not record its end:** `load_or_fetch_window` does not check the window. If `HOLDOUT_START` ever
  moved earlier, a stale cache would be caught by `assert_no_holdout`; if it moved later, the stale cache would be
  silently reused.
- **The runner is not in the repo:** the notebook was executed with a `jupyter_client` runner outside the repo
  (nbconvert is not installed).

**Fix.**
- Write "cache" when a cache is read.
- Save a JSON snapshot of the rolling answers with the run time.
- Store the end in the cache file name; it already holds "to2026-11-30".

### Checked and correct

- **Rule 3:** `7348ffa` changes 2 docstring lines in `src/validation.py` (+2/−1), no logic; 471 tests pass.
- **Rule 6:** the 1h gaps reproduce from the cached times: **28 gaps, 128 missing hours**, longest **33 h**
  (2018-02-08 01:00 → 2018-02-09 09:00, 34-hour step between rows), identical for BTC and ETH.
- **Rule 5, PreLaunch:** `PreLaunch` / `PENDING_TRADING` count neither as dead nor as active (they sit in "not
  trading yet"); the floor framing is stated in section 7 and in the table header.
- **Rule 2, the 23 days:** they come from the cut at `HOLDOUT_START` (finding 6).
- **D3:** no price, rate, OI value, return or statistic of them in any output or in the audit table (findings 2 and
  9 aside).

## Verdict

**Approve with adjustments.** Findings 1 and 2 must be fixed before merging:
- finding 1 changes a stated conclusion and the catalog's view of survivorship data;
- finding 2 breaks the "times only on disk" rule.

Findings 3–6 are label and bound fixes; 7–10 are cleanups. No finding requires redoing the audit: the candle,
funding, mark and OI measurements stand.
