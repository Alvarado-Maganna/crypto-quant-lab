"""Download the funding-rate history of a Bybit linear perpetual (notebook 13, cross-check).

Endpoint: ``GET https://api.bybit.com/v5/market/funding/history`` (public, no API key), called
through ccxt's raw method ``publicGetV5MarketFundingHistory`` so the rows come back unchanged.

Measured on 2026-11-30 with ccxt 4.5.92 (BTCUSDT, ``category="linear"``):
- Rows come **newest first**; ``limit`` up to 200; ``endTime`` is inclusive. We page
  **backwards**: each page asks for ``endTime = oldest time received - 1``.
- ``fundingRateTimestamp`` is a string of Unix **milliseconds**, UTC; ``fundingRate`` a string.
- The earliest BTCUSDT row is 2020-03-25 16:00 UTC (also found by
  ``scripts/check_secondary_exchange_access.py``, 2026-11-30 03:31 UTC).
- Rate limit: Bybit answers ``retCode 10006`` ("Too many visits"), which ccxt raises as
  ``RateLimitExceeded``. We back off and retry it. HTTP 403 / 451 / 418 stop at once
  (``PermissionError``): they are not fixed by waiting, or waiting is required.

Low request rate on purpose: ``pause_s`` (default 1.5 s) between pages.
"""

from __future__ import annotations

import time

import pandas as pd

from src.data.ohlcv import stop_code

BYBIT_FUNDING_MAX_LIMIT = 200
STOP_CODES = ("403", "418", "451")
RATE_LIMIT_CODE = "10006"


def call_bybit(fn, params, max_retries=4, base_pause_s=10.0, sleep=time.sleep):
    """Call ``fn(params)``. Back off on rate limits (10, 20, 40, 80 s); stop on 403/418/451.

    Also checks Bybit's own ``retCode`` in the JSON (0 = OK); a non-zero code other than
    10006 is raised as ``RuntimeError`` with the message verbatim.
    """
    try:
        from ccxt import NetworkError
    except ImportError:  # pragma: no cover - ccxt is a declared dependency
        NetworkError = OSError
    for attempt in range(max_retries + 1):
        try:
            response = fn(params)
        except NetworkError as error:
            message = str(error)
            if stop_code(message, STOP_CODES):
                raise PermissionError(f"Bybit refused access, stop (do not retry): {message}") \
                    from error
            if attempt == max_retries:
                raise RuntimeError(f"Still failing after {max_retries} retries: {message}") \
                    from error
            sleep(base_pause_s * 2**attempt)
            continue
        code = str(response.get("retCode", "0"))
        if code == "0":
            return response
        if code == RATE_LIMIT_CODE and attempt < max_retries:
            sleep(base_pause_s * 2**attempt)
            continue
        raise RuntimeError(f"Bybit retCode {code}: {response.get('retMsg')}")
    raise RuntimeError("unreachable")  # pragma: no cover


def fetch_bybit_funding(fetch_page, symbol, start_ms, end_ms, limit=BYBIT_FUNDING_MAX_LIMIT,
                        pause_s=1.5, sleep=time.sleep, max_pages=1000, **retry_kwargs):
    """Every funding row of ``symbol`` with ``start_ms <= time < end_ms``, oldest first.

    ``fetch_page(params) -> dict`` is one raw call (in the notebook,
    ``ccxt.bybit().publicGetV5MarketFundingHistory``; in tests, a fake). Pages go backwards
    from ``end_ms - 1`` and stop when a page is empty, or reaches ``start_ms``. A page whose
    oldest row is after the requested ``endTime`` (stuck paging) raises ``RuntimeError``.

    Returns a DataFrame indexed by ``funding_time_utc`` (parsed with ``unit="ms"``) with
    ``funding_time_ms``, ``funding_rate`` (float), ``funding_rate_str`` (as sent) and ``symbol``.
    Exact duplicates are dropped; one time with two different rates raises.
    """
    if end_ms <= start_ms:
        raise ValueError("end_ms must be after start_ms")
    rows, until = [], int(end_ms) - 1
    for page_number in range(max_pages):
        if page_number:
            sleep(pause_s)
        params = {"category": "linear", "symbol": symbol, "endTime": until, "limit": limit}
        page = call_bybit(fetch_page, params, sleep=sleep, **retry_kwargs)["result"]["list"]
        if not page:
            break
        rows.extend(page)
        oldest = min(int(r["fundingRateTimestamp"]) for r in page)
        if oldest > until:   # the page ignored endTime: paging would loop on the same rows
            raise RuntimeError(f"Bybit page stuck for {symbol}: oldest row {oldest} is after "
                               f"endTime {until}; the download would be incomplete")
        if oldest <= start_ms:   # reached the start
            break
        until = oldest - 1
    else:
        raise RuntimeError(f"Hit max_pages={max_pages} for {symbol}")
    return bybit_funding_frame(rows, symbol, start_ms, end_ms)


def bybit_funding_frame(rows, symbol, start_ms, end_ms):
    """Raw rows -> clean DataFrame in ``[start_ms, end_ms)``, oldest first (see above)."""
    columns = ["funding_time_ms", "funding_rate", "funding_rate_str", "symbol"]
    if not rows:
        empty = pd.DataFrame(columns=columns)
        empty.index = pd.DatetimeIndex([], tz="UTC", name="funding_time_utc")
        return empty
    df = pd.DataFrame(rows)
    out = pd.DataFrame({
        "funding_time_ms": df["fundingRateTimestamp"].astype("int64"),
        "funding_rate": df["fundingRate"].astype(float),
        "funding_rate_str": df["fundingRate"].astype(str),
        "symbol": df["symbol"].astype(str),
    })
    if (out["symbol"] != symbol).any():
        raise ValueError(f"Rows for another symbol than {symbol}")
    out = out[(out["funding_time_ms"] >= start_ms) & (out["funding_time_ms"] < end_ms)]
    out = out.drop_duplicates()
    if out["funding_time_ms"].duplicated().any():
        bad = out.loc[out["funding_time_ms"].duplicated(keep=False), "funding_time_ms"].unique()
        raise ValueError(f"Conflicting Bybit funding rows at: {list(bad)}")
    out = out.sort_values("funding_time_ms", kind="stable")
    out.index = pd.to_datetime(out["funding_time_ms"], unit="ms", utc=True)
    out.index.name = "funding_time_utc"
    return out
