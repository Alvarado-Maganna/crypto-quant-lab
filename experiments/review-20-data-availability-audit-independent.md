# Independent review: notebook 20, data availability audit

- **Branch:** `feat/20-data-availability-audit`
- **Commits reviewed (all of `main..HEAD`):** `7348ffa` (docstring in `src/validation.py`), `7bd9aee` (notebook 20 + `experiments/data-availability-audit.md`), `3c0b8b6` (self-review file), `6f1e8eb` (adjustments, latest)
- **Date:** 2026-12-08 (UTC)
- **Reviewer:** independent reviewer subagent. I wrote my findings before opening the self-review. The only exception is the last section, which compares the two.

## What I ran and checked

1. **Diffs and history.** I read `git log main..HEAD`, `git show 7348ffa` and `git diff main...HEAD`. I also diffed the notebook source at `7bd9aee` against `6f1e8eb` (cell by cell, extracted with `json.load`) and the audit markdown at both commits.
2. **Tests.** `.venv/Scripts/python.exe -m pytest -q` gives **471 passed**.
3. **Every network request in the notebook, checked for its end bound.** I also read the ccxt 4.5.92 source to confirm that `params["until"]` becomes `endTime` (Binance, `binance.py` line ~5049) and `end` (Bybit, `handle_until_option('end', ...)`). I read the repo loaders: `fetch_raw_funding` sends `endTime = end_ms - 1`, and so does `fetch_bybit_funding`.
4. **Every file under `data/20_data_availability/`** (34 Parquet, 35 JSON).
   - Parquet: schema names and types, pandas metadata keys, and whether `t_ms` equals the index.
   - JSON: every info file printed in full. In the first-candle JSON I checked the types, min/max and null count.
5. **Gaps recomputed independently** from the cached `t_ms` for all 34 Parquet files. This covers expected/obtained rows, number of gaps, longest gap, duplicates, off-grid rows, and the funding interval counts.
6. **Survivorship tables recomputed.**
   - Binance spot: from the cached first-candle JSON plus a fresh `load_markets` snapshot (metadata only).
   - Bybit perpetuals: from fresh `instruments-info` calls (default, `Closed`, `PreLaunch`), paged with the cursor at `limit=1000` and at `limit=200`.
7. **Extra bounded API checks** (all ending before 2026-12-01; only times and counts printed):
   - Bybit linear ETHUSDT klines (D and 60) for 2020-10-01 → 2021-03-19.
   - Bybit ETHUSDT funding history for October 2020.
   - Binance spot BTCUSDT `aggTrades` 1-hour windows on 2024-06-01, 2024-12-07 and 2024-12-08.
8. **Clean-kernel run.**
   - I copied the notebook to `notebooks/_review_copy.ipynb`, ran it with the jupyter_client runner (3 min 14 s, no error, 30 code cells) and compared every cell output with the committed outputs.
   - I then deleted the copy and ran `git checkout -- experiments/data-availability-audit.md`. `git status --short` is empty at the end.

## Findings

### 1. Medium: Bybit `launchTime` is not the listing date for early perpetuals, and the sample check is circular

**Evidence.**
- Cell 53 says: "the year of `launchTime` is still the year of listing". Section 7(b) and Key takeaway 5 build the Bybit year table on it, and say "No closed Bybit perpetual launched before 2021".
- The notebook's own outputs contradict this for **ETHUSDT**:
  - first funding settlement 2020-10-21 08:00 (cell 14);
  - first OI row 2020-10-21 09:00 (cell 29);
  - first trade file 2020-10-21 (cell 35);
  - but `launchTime` = **2021-03-15 00:00**. I checked this with a fresh `instruments-info` call.
- So ETHUSDT sits in the 2021 row of the year table, although it traded from October 2020.
- BTCUSDT shows the same pattern: `launchTime` 2020-03-15, first candle and first funding 2020-03-25.
- The sample check (cell 52) compares `launchTime` with the first **kline**. Bybit's kline history is truncated in the same way (finding 2), so the check can agree while both dates are wrong. The 21/24 "same UTC day" result does not validate `launchTime` as a listing date for older contracts.
- Earliest non-placeholder `launchTime` values: BTCUSDT 2020-03-15; then ADAUSDT and MATICUSDT 2021-01-15; ETHUSDT 2021-03-15. The 2020 row of the table ("1 known") and the claim "nothing closed launched before 2021" are therefore not supported.

**Fix.**
- Cross-check `launchTime` against a source that reaches further back: the first funding settlement (`/v5/market/funding/history`, bisection with an end bound), or the first `public.bybit.com` trade file. Do this at least for every perpetual with `launchTime` before 2022 and for the sample.
- Until then, mark the 2020–2021 rows of the Bybit year table as unreliable, and remove "no closed Bybit perpetual launched before 2021" from takeaway 5 and from the catalog section.

### 2. Medium: Bybit linear ETHUSDT candles start ~5 months after the contract's other data (finding not reported)

**Evidence.**
- Bybit linear ETHUSDT last-price, mark and premium-index 1h candles all start at exactly **2021-03-15 00:00** (cells 7 and 19; I reproduced this from the cache).
- Funding, OI and trade files start **2020-10-21**.
- A bounded request (`/v5/market/kline`, ETHUSDT, D and 60, start 2020-10-01, end 2021-03-19 23:59:59.999) returned rows only from 2021-03-15 00:00 (5 daily, 120 hourly).
- A funding request for October 2020 returned 30 settlements from 1603267200000 ms (2020-10-21 08:00 UTC).
- So Bybit's kline endpoint has **no candles for about the first 145 days** of a contract that traded and paid funding.
- The notebook does not comment on this. Takeaway 1 presents 2021-03-15 as when the history "starts". The catalog section says perpetual OHLCV is usable "from the first dates in the table" and that funding can be measured from the first settlement. Read together, a carry backtest on Bybit ETH would have funding but no candles from 2020-10-21 to 2021-03-14.
- Bybit spot shows the same kind of mismatch in the other direction: candles from 2021-07-05, trade files only from 2022-11-10.

**Fix.**
- Add a short "start dates disagree across data types" note: per perpetual, show the first candle, first funding, first OI and first trade file side by side.
- State in takeaway 1 and in the catalog section that Bybit linear ETHUSDT candles miss the contract's first ~145 days.

### 3. Medium: the Binance OI daily-file rows are labelled "documented" although their numbers were measured

**Evidence.**
- Cell 31 labels both `vision metrics` rows as `documented, partial: first file has (no) duplicated timestamps; not audited`, with "documented by" = `data.binance.vision/?prefix=data/futures/um/daily/metrics/`.
- The notebook's own definition (cell 2) says "documented = taken from the exchange's docs, ccxt's metadata or an API error message, **not counted here**". Every number in these rows *was* counted here:
  - the first-file date, by HEAD bisection;
  - the column names, row count, distinct and repeated stamps, and the 5-minute step, by reading the file.
- The cited "source" is a bucket listing, not documentation.
- The label-corrections table (row 7) shows this as a change *from* the correct "measured" *to* "documented", attributed to the owner's wording.

**Fix.** Use `measured (first file by HEAD bisection; first file read in memory) / partial (gaps not audited)`, and set "documented by" to "—". If the owner wants to keep "documented", define in section 0 what it means for these rows.

### 4. Medium: the section-10 cache check is weaker than the text claims

**Evidence.**
- Cell 61 says the check "fails if any of them could hold a value". For JSON files (cell 62), `bad` is non-empty only when **both** of these hold:
  - (a) the key, lowercased, is in `VALUE_KEYS`;
  - (b) the value is an `int`/`float` (or a list holding one).
- It would therefore pass:
  - values stored as **numeric strings**, which is how Binance and Bybit send prices, rates and OI (for example `{"close": "42000.1"}`);
  - keys outside the list, such as `sumOpenInterest`, `sumOpenInterestValue`, `openInterestValue`, `lastFundingRate`, `turnover`, or `o`/`h`/`l`/`c`/`v`;
  - a raw dump of an API answer as a **list of lists** (klines), because `json_items` yields only dict keys.
- The Parquet branch is strong: it requires exactly one column, `t_ms`.
- **The current cache is clean.** I inspected every file. Parquet holds `t_ms` plus a UTC index, and `t_ms` equals the index in all 34 files. The info JSONs hold only counts, ms bounds, labels (`"price": "mark"`), file names and column names. The first-candle JSON holds 789 ints from 1502928000000 to 1795996800000 (2026-11-30) and 4 nulls.
- The risk is future runs, not this one.

**Fix.** Switch the JSON check to an allow-list:
- per file type, the permitted keys;
- numbers allowed only under count or time keys (`rows`, `calls`, `candles`, `*_ms`, ...);
- every other value a non-numeric string;
- reject any top-level list.

### 5. Minor: the label-corrections table mixes real changes with pre-existing items, and two relabels cannot be checked

**Evidence.**
- Three rows are new labels, not changes between `7bd9aee` and `6f1e8eb`. The code and outputs were identical in both commits; the `7bd9aee` audit table already shows "5 min", "aggTrades"/"trades", and "288 repeated times". The rows are:
  - "Minutes in fmt_span";
  - "Trade-file rows named aggTrades/trades";
  - "Distinct / repeated times columns".
- The table header says it lists "every label that changed between the first run (commit `7bd9aee`) and this one". "Label added" would be more accurate than implying a method change.
- Rows 0–1 change "post-inspection" to "pre-specified" ("the first label was wrong"). No commit before the first run records these decisions, so git history cannot verify them; the evidence is the author's statement. They change no conclusion.
- The rest matches the source diff. Checked rows: OI API row, aggTrades bisection, USDⓈ-M first daily file, survivorship rows, `status=Closed`, `PendingOpen`, placeholder, sample check, metrics in memory.

**Fix.** Split the table into "changed in this revision" and "label added to an earlier decision". Add "(author's statement; not verifiable from git)" to rows 0–1.

### 6. Minor: the market-list snapshot carries holdout-period information, and part of it is unexplained

**Evidence.**
- The Bybit year table prints "first date on/after 2026-12-01 (not counted): **4** alive". These are perpetuals that started trading in the holdout (I confirmed: 4 `Trading`, `launchTime` ≥ 2026-12-01).
- Cell 49 says that row "should be 0: every request ends before the holdout". That is true for (a), but (b) says "same columns as (a)" and does not explain the 4.
- More generally, statuses are as of the run (2026-12-08), so a pair that died on 2026-12-03 would count as retired.
- For Bybit perpetuals this can be bounded: all **319/319** closed perpetuals have `deliveryTime` set, the latest being 2026-11-27 09:00, so none closed in the holdout. The notebook does not use this field.
- For Binance (`BREAK`, `SETTLING`) no date is available.

**Fix.**
- Explain the 4 in cell 51.
- Use Bybit `deliveryTime` to show that every closed perpetual closed before 2026-12-01 (this also gives delisting dates for a point-in-time universe).
- State in the markdown header that Binance statuses may include changes from 2026-12-01 to the run time.

### 7. Minor: borderline D3 items (activity statistics)

**Evidence.** Cell 33 prints aggTrades per day as median, **min and max** (e.g. BTC 1,014,104 / 592,366 / 2,026,448). Cell 35 prints MB per day.
- These are row counts and file sizes, so they are within "dates, counts, frequencies and gaps".
- But the min and max across sample days describe trading activity, which correlates with volume, and the sample includes days in the "seen" block.

**My judgement:** not a D3 violation; the median is needed for the size estimate.

**Fix.** Drop min and max, or state in the text that they are activity counts shown only for sizing.

### 8. Minor: small text inaccuracies

- **Takeaway 2:** "premium-index candles have 1–2 missing hours per series". Bybit ETHUSDT premium has 0; 3 of 4 series have gaps.
- **Limitations, "The bisection assumes no hole at the start … and Bybit's first OI":** the Bybit OI bisection asks "any row in [2018-01-01, d]?". That question is monotone in d even with holes, so it needs no such assumption. The assumption is real for the HEAD file bisections and for the spot `aggTrades` hour bisection; the latter is not listed in Limitations.
- **Funding "longest interval: 8 h, ending 2019-09-10 16:00":** an `idxmax` tie among equal intervals; it carries no information.
- **Cell 62, `is_number`:** a collapsed line continuation (`or         isinstance`) hurts readability.

**Fix.** Correct the wording; write "none" when the longest interval equals the usual one; reflow `is_number`.

### 9. Minor: hard-coded run numbers outside "Key takeaways" go stale

**Evidence.** Rolling endpoints change on every run. Between the committed run (02:56 UTC) and mine (03:06 UTC):
- the Binance OI first stamp moved from 03:00 to 03:10;
- the 5m rows went from 6588 to 6586;
- the spot `aggTrades` oldest trade moved from 2024-12-08 02:00 to 03:00;
- bisection calls went from 18 to 19.

Fixed numbers sit outside Key takeaways: cell 25 ("about 30 days … last ~7"), Limitations ("21 of 24", "4 perpetuals"), the catalog section ("23 days", "128 missing hours", "more than 150 GB"), and the corrections table ("576 rows for 288"). Takeaway 4 says "found with 18 requests"; that is now 19.

**Fix.** Compute these from variables, or tag them "(run of 2026-12-08 02:56 UTC)".

### 10. Minor: the clean-kernel run exercises the cache, not the download paths

**Evidence.**
- The fresh-kernel run read every OHLCV, funding, mark/premium, Bybit OI 1h/1d and metrics series from `data/`. The download paths (`binance_times`, `bybit_times`, funding loaders, `bybit_oi_times`, `metrics_stamps.fetch`) were not executed in this review, nor in the committed run (its "calls" values come from the cached info).
- The code paths look correct on reading, and every request in them carries an end bound (see "Checked and correct").

**Fix (optional).** Before the PR, run once with an empty `data/20_data_availability/` (about 1–2 h of API calls), or note in the notebook that the committed outputs come from a warm cache.

## Checked and correct

- **Docstring commit `7348ffa`.** It changes 1 line into 2 in the module docstring of `src/validation.py`, with no logic change. **471 passed.**
- **Holdout, request bounds.** Every data request carries an end bound at or before `END_MS` = 2026-11-30 23:59:59.999:
  - **Binance spot and USDⓈ-M klines** (including mark/premium, `measured_page` and the 793-pair first-candle loop): `EndCapped` sets `until`, which ccxt maps to `endTime`.
  - **Bybit klines:** `EndCapped` sets `until`, which ccxt maps to `end`, inclusive, lowered page by page. The `bybit_first_candle` raw call has `end = min(start + 998 d, END_MS)`.
  - **Funding:** both loaders send `endTime = HOLDOUT_MS - 1`.
  - **Binance OI:** paging uses `endTime = END_MS` and lower; the 2021 test ends 2021-01-30.
  - **Bybit OI:** bisection and paging use `endTime = min(end, END_MS)`; the `limit=300` test uses `END_MS`.
  - **Spot `aggTrades`:** the hour windows use `min(start + 1 h - 1 ms, END_MS)`; the `fromId` test carries `endTime = END_MS`; the USDⓈ-M test ends 2025-01-15 00:01.
  - **HEAD requests:** days ≤ 2026-11-30, months ≤ 2026-10, sample days ≤ 2026-11-16 (asserted).
  - **Metrics files read:** only 2020-09-01 and 2021-12-01.
  - **No end bound, justified as metadata snapshots:** `load_markets` (Binance spot and USDⓈ-M; also the implicit Bybit `load_markets` inside ccxt) and Bybit `instruments-info`. They hold no prices, and section 7 and the markdown header say they are run-time snapshots.
  - **Not called** (no time parameter or 48-hour window): `historicalTrades`, `recent-trade`, USDⓈ-M `aggTrades` for data.
- **Holdout, answers.** Every answer goes through `assert_no_holdout`: `EndCapped`/`guarded` check the raw rows; `times_frame`, `cached`, the OI index, the metrics stamps, the listing dates and the launch-check dates are checked again.
- **D3 on disk.** All 34 Parquet files hold only `t_ms` plus a UTC index. All JSONs hold only counts, ms bounds, labels and column names. The first-candle JSON holds only ms times < `HOLDOUT_START` or null. The metrics zips of the first run are gone, and no zip or CSV is left.
- **D3 in outputs, markdown and audit table.** No price, funding rate, OI value, return or value statistic appears; the metrics column *names* are shown, not their values. Borderline items: see finding 7.
- **Gaps reproduce exactly** from the cached times:
  - Binance spot 1h, BTC and ETH: 81,300/81,428 rows, 28 gaps, 128 missing, longest 2018-02-08 01:00 → 2018-02-09 09:00 (33 h).
  - Every 1d series has 0 gaps.
  - Premium index: Binance 1 gap (2020-12-01 23:00); Bybit BTC 1 gap (2020-10-19 09:00–10:00).
  - Bybit BTC OI 1h: one 359-h hole after the first row.
  - Funding: all intervals 8 h (7,915 / 7,681 / 7,323 / 6,694).
  - Metrics: BTC first file 576 rows, 288 distinct; ETH 288/288.
- **Survivorship tables reproduce exactly.**
  - Binance spot by year: 6/18/68/158/127/40/58/63/102/149, 4 unknown. All 793 listed pairs are in the cache and none extra.
  - Bybit perpetuals: 843 Trading, 319 Closed, 7 PreLaunch, 3 PendingOpen. By year 1/99/86/119/216/241/392, 4 placeholders (BCH, LINK, LTC, XTZ), 4 launched on or after the holdout.
- **`status=Closed` cursor pagination works:** 1,094 instruments in 2 pages at `limit=1000`, the same set as 6 pages at `limit=200`.
- **Bybit spot ignores `status=Closed`:** confirmed.
- **Counts are presented as a floor** everywhere: section 7, the year tables, the markdown header and takeaway 5.
- **Placeholder `launchTime` 2018-01-01 00:00 is reasonably justified.** Exactly 4 perpetuals share it; the next earliest is BTCUSDT 2020-03-15, Bybit's first USDT perpetual. Suggestion: date these 4 by their first candle or funding settlement instead of "unavailable".
- **Spot `aggTrades` depth is really rolling.** Bounded windows on 2024-06-01 and 2024-12-07 returned 0 rows. At 03:07 UTC the 2024-12-08 02:00 window was empty and the 03:00 window was not; 730 days moving hour by hour.
- **Labels.** Every row whose label contains "documented" has a non-"—" source. The assertion in cell 58 enforces it and passes. Apart from finding 3, the measured/documented/estimate labels match what the code does.
- **The corrections table is consistent with the `7bd9aee` → `6f1e8eb` source diff** (with the caveats of finding 5).
- **Clean-kernel run.** The notebook runs top to bottom with no hidden state and no error. Outputs are identical to the committed ones except the run stamp, timings and the rolling endpoints (Binance OI API, spot `aggTrades` depth), which is expected. `git status` was clean after cleanup.
- **Conventions.** UTC everywhere; Unix units stated (`unit="ms"`); no secrets, no data files committed (`data/*` is gitignored); English throughout.

## Verdict

**Approve with adjustments.** No grave issue was found: the holdout bounds, D3 on disk and in outputs, and the gap and survivorship computations all hold and reproduce.

Fix before merge:
- **Findings 1 and 2.** They change what the catalog will say about Bybit start dates and the early-year universe.
- **Finding 3.** A label that contradicts the notebook's own definitions.
- **Finding 4.** A safety check that claims more than it checks.

Findings 5–10 are cleanups.

## Comparison with the self-review

### (a) Found here, not in the self-review

- **`launchTime` is not the listing date for early perpetuals** (ETHUSDT 2021-03-15 vs trading from 2020-10-21), and the kline-based sample check is circular (finding 1).
- **Bybit linear ETHUSDT kline history is truncated by ~145 days** compared with its funding, OI and trade files (finding 2).
- **The vision-metrics rows were relabelled from "measured" to "documented"** in `6f1e8eb`, against the notebook's definitions (finding 3). This was introduced by the revision, so the self-review could not have seen it.
- **The section-10 cache check is weak** for JSON: numeric strings, unlisted keys, and bare lists (finding 4). Section 10 is new in `6f1e8eb`.
- **The corrections table** lists pre-existing items as changes, and two pre-specified relabels cannot be verified (finding 5).
- **Holdout-period metadata:** 4 perpetuals launched on or after 2026-12-01 are printed but not explained, and Bybit `deliveryTime` could prove that no closed perpetual closed in the holdout (finding 6).
- **Stale hard-coded numbers** (e.g. "18 requests", now 19), the wrong "assumes no hole" claim for the Bybit OI bisection, and "1–2 missing hours per series" (findings 8 and 9).
- **The clean-kernel run exercises only the cache paths** (finding 10).

### (b) Found by the self-review, not by me

- **Self-review findings 1–6** (Bybit `status=Closed`, metrics zips on disk, `fromId=0` without an end bound, first monthly vs first daily file, pre/post-inspection labels, missing doc sources) were about `7bd9aee` and are fixed in `6f1e8eb`. I verified that each fix is present. I would have caught 2–4 on the first version, since my end-bound and cache checks target exactly these; they are not open findings today.
- **Self-review 7:** the audit legend's gap definition does not cover funding. I flagged only the meaningless "longest interval".
- **Self-review 8:** the fine-interval Bybit BTC OI first dates are probably isolated rows.
- **Self-review 10:**
  - the "calls" column never shows "cache";
  - rolling answers are not snapshotted;
  - `load_or_fetch_window` does not check the cached window;
  - the runner is not in the repo.

### (c) Are self-review findings 7, 8, 9, 10 still valid in `6f1e8eb`?

- **7: still valid.**
  - The markdown legend (cell 58 header, and `experiments/data-availability-audit.md` line 15) still reads only "Gaps = runs of missing steps between the first and last row".
  - The funding rows still write `0 (interval changes: 0)` and `longest gap` = `8 h, ending 2019-09-10 16:00` (cell 17; cell 14 output), the `idxmax` tie.
- **8: still valid.**
  - The Bybit OI rows for BTC 5min/15min/30min/4h still show plain first dates 2020-07-20 07:50/08:00 with "not measured" (cell 29 output and audit table).
  - The BTC 1d series starts 2020-08-05 and the 1h series has the 359-h hole from 2020-07-20 09:00 (reproduced from the cache).
  - No "isolated first row" note was added.
- **9: still valid.**
  - Cell 33 still prints the median, min and max of aggTrades per day (BTC 1,014,104 / 592,366 / 2,026,448).
  - Cell 35 still prints MB per day.
  - I agree with the self-review that this is borderline, not a violation (my finding 7).
- **10: still valid, all parts.**
  - **"cache" never shows:** `audit_series` uses `info.get("calls", "cache")`, but every cached info JSON holds `"calls"` (e.g. `binance_BTCUSDT_1h_..._last.info.json` has `"calls": 82`). The table shows 82 even though the series was read from disk in 0.0 s (cell 7 output).
  - **Rolling answers are not snapshotted:** my re-run 10 minutes later changed the Binance OI and `aggTrades` rows (finding 9).
  - **`load_or_fetch_window` does not validate the window:** `src/data/ohlcv.py` lines 344–361 are unchanged; only the file name holds `to2026-11-30`.
  - **The runner is still outside the repo.**

Relevant files (repo-relative):
- `notebooks/20_data_availability_audit.ipynb`
- `experiments/data-availability-audit.md`
- `experiments/review-20-data-availability-audit.md`
- `src/validation.py`
- `src/data/ohlcv.py`
- `data/20_data_availability/` (gitignored cache, inspected read-only)
