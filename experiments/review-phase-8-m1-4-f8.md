# Review of the change after `151291a8f47a0c51f0ab7da6298b9900c8f44944` in `feat/phase-8-m1-data`

**Verdict: approve. By E5, nothing requires another change before the download.** I found no blocking issue.

Scope: one commit, `cffb9db9b02502017d7517b1e89b1046c21007d5`. It changes `src/data/funds.py` (+12 -7) and `tests/test_phase8_m1_download.py` (+26).

**How I checked**
- I read the diff, all of `src/data/funds.py`, and the code of `scripts/download_phase8_m1.py`.
- I made two temporary clones, one before and one after the change. In each I ran a whole invented download with the real `requests` session and an adapter that records each prepared request and sends nothing. The key was invented and connections were blocked.
- I used no network and no `--launch` run against the sources. I did not open `.env` or `data/`, and I changed no repository file.
- `tests/test_phase8_m1_download.py`: 126 passed. I did not run the full suite.
- `scripts/check_seals.py`: 85 entries, 0 problems.

## 1. Which headers does each of the 22 requests send now?

Measured on the prepared requests, in the order they are sent:

| Requests | Source | User-Agent before | User-Agent now | Authorization |
|---|---|---|---|---|
| 1 | FRED, `DGS3MO` | `Mozilla/5.0` | `python-requests/2.34.2` | none |
| 2 to 8 | Yahoo: SPY, EFA, EEM, VNQ, IEF, GLD, DBC | `Mozilla/5.0` | `Mozilla/5.0` | none |
| 9 to 22 | Tiingo: prices and then card, for each of the same 7 funds | `Mozilla/5.0` | `python-requests/2.34.2` | `Token <key>` |

- All 22 also carry the same three headers as before: `Accept: */*`, `Accept-Encoding: gzip, deflate` and `Connection: keep-alive`.
- The `python-requests` text gives only the library and its version. It names neither the owner nor the project.
- Two things are outside this capture and were not changed. The connection layer adds `Host`. If a source sets a cookie, the session may return it to that same source in a later request.

**The new test protects this.** I planted 9 errors in a temporary clone, and the tests caught all 9:
- The new test caught 7: Yahoo without its header, FRED with Mozilla, Tiingo with Mozilla, Tiingo without the key, the key in the address, a session-wide Mozilla, and an extra header everywhere.
- `test_healthy_download_then_audit` caught the other 2: the key stored in the session, and redirects followed.

## 2. Can the key reach another service, or appear in a message, a log or a file?

**I found no way for that to happen.**
- **Other services.** The key is used in one place, `_tiingo_get` in `src/data/funds.py`. Its two callers use fixed `https://api.tiingo.com/` addresses. The key goes in the header of that one request and is not stored in the session. Redirects are not followed. `trust_env = False` ignores proxies from the environment and `.netrc`.
- **Addresses.** The key is in none of the 22 addresses. This matters because the connection library can write addresses in its debug log.
- **Messages and files.** In my run the invented key was not in the screen output, the debug log, the attempts log or any saved file. The existing tests also pass for a failed connection, an interruption and a 401 answer whose text contains the key.
- The commit contains no secret, data file or local path.

## 3. Did anything else change?

**No.** Only the headers differ between the two captures:

| Item | Result |
|---|---|
| Addresses, dates, parameters, method and order | equal in the 22 requests |
| Timeout (60 s), certificate check, no proxies | equal |
| Pauses | equal: 22 of 1 second |
| Saved tables | 29 Parquet files, all with the same sha256 |
| `scripts/` and `src/fund_audit.py` | no difference in Git |
| Date checks, late-data checks and the 95 % | not in the diff |

- `_get` now requires `headers`, so a source can no longer get the browser header by omission.
- The manifest was not compared byte by byte because it has times. The code that writes it did not change.

## 4. By E5, is another change needed before the download?

**No.**
- **Loss or damage of what is saved:** none found. If a source rejects or ignores the new identification, the attempt ends as a technical failure and nothing is saved.
- **Key, price, return or late date leaving the program:** none found.
- The seal that the third review left pending is now in place. The rules and the three addenda match their sha256 in `experiments/sealed-files.json`.

## Blocking issues

None.

## Non-blocking suggestions

1. **The FRED test is small and used another series.** The comment in `src/data/funds.py` reports 2 tries of each kind with `UNRATE`, not `DGS3MO` with the two dates. It supports the change but does not prove the cause. If FRED fails again, the identification may not be the reason. FRED is asked first, so a failure there stops the attempt before Yahoo and Tiingo are asked.
2. **R1 to R7 of the third review are still open.** This commit does not touch them. E5 leaves them for before the audit is run.

## What looks good

- The change is small, and each source now states its own headers.
- The new test uses the real `requests` machinery and compares the complete set of headers, so an unexpected extra header also fails.
- No signal or return is computed, so costs, overfitting and benchmarks do not apply here. Time units, dates and the look-ahead protections are unchanged.

## What I could not check

- Whether FRED, Yahoo and Tiingo accept these identifications today.
- The owner's FRED test, and the first attempt that the commit message describes (technical failure, nothing saved). Its log is in `data/`, which I did not open. For the same reason I did not check that no download folder or stop is there. The program checks both before it starts.
- The content of `.env`.
