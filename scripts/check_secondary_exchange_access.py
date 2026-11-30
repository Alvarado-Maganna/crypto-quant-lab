"""Can this machine read Bybit's public perpetual data without an API key? Compare with Binance.

For BTC/USDT:USDT (linear perpetual) on Bybit and on Binance USDⓈ-M, with ccxt and **no API key**:

- ticker;
- the last 200 funding rates, the funding interval detected from their timestamps, and the
  earliest funding time available (paginating backwards);
- the last 1,000 1h candles and the earliest 1h candle available (paginating backwards);
- one order-book snapshot (limit 50) and its best bid/ask spread in bps.

Each endpoint prints success or failure. Errors are recorded verbatim; geo-blocks are **not**
worked around (no proxy, no other domain). Backward pagination stops when a page adds nothing
older, or after 5 minutes per exchange (the result is then marked as a lower bound).

All timestamps are Unix **ms** (``unit="ms"``), printed in UTC. Output: a short JSON in
``data/meta/`` (gitignored).

Usage (from the repo root, with the .venv active):

    python scripts/check_secondary_exchange_access.py
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import ccxt
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = REPO_ROOT / "data" / "meta"
SYMBOL = "BTC/USDT:USDT"
EXCHANGES = {"bybit": ccxt.bybit, "binanceusdm": ccxt.binanceusdm}
MAX_SECONDS = 5 * 60          # backward-pagination budget per exchange
H1_MS = 3_600_000


def utc(ms: int | None) -> str | None:
    if ms is None:
        return None
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def call(results: dict, name: str, fn):
    """Run one endpoint call; record success, or the error verbatim."""
    try:
        value = fn()
        results[name] = {"ok": True}
        print(f"  {name:<22} OK")
        return value
    except Exception as exc:  # noqa: BLE001 - we want every failure, verbatim
        results[name] = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
        print(f"  {name:<22} FAILED  {type(exc).__name__}: {exc}")
        return None


def earliest(fetch_page, newest_ms: int, deadline: float) -> tuple[int | None, bool, int]:
    """Walk backwards with ``until`` until a page comes back empty.

    ``fetch_page(until_ms)`` should return timestamps (ms) at or before ``until_ms``.
    Returns (earliest timestamp, complete?, pages fetched). "Complete" means an **empty** page
    was reached. A page with nothing older than what we already have means the exchange ignored
    ``until``; that, or running out of time, returns complete = False.
    """
    oldest, pages = newest_ms, 0
    while time.monotonic() < deadline:
        stamps = fetch_page(oldest - 1)
        pages += 1
        if not stamps:
            return oldest, True, pages
        if min(stamps) >= oldest:
            return oldest, False, pages   # `until` ignored: the start is unknown
        oldest = min(stamps)
    return oldest, False, pages


def check(exchange_id: str) -> dict:
    ex = EXCHANGES[exchange_id]({"enableRateLimit": True})   # no apiKey: public endpoints only
    res: dict = {"symbol": SYMBOL, "endpoints": {}}
    ep = res["endpoints"]
    print(f"\n{exchange_id} {SYMBOL}")

    if call(ep, "load_markets", ex.load_markets) is None:
        return res   # nothing else can work

    ticker = call(ep, "ticker", lambda: ex.fetch_ticker(SYMBOL))
    if ticker:
        res["ticker_last"] = ticker.get("last")
        stamp_time(res, "ticker", ticker.get("timestamp"))

    deadline = time.monotonic() + MAX_SECONDS

    funding = call(ep, "funding_last_200", lambda: ex.fetch_funding_rate_history(SYMBOL, limit=200))
    if funding:
        def parse_funding():
            stamps = sorted(f["timestamp"] for f in funding)
            res["funding_rows"] = len(stamps)
            res["funding_interval_hours_median"] = float(np.median(np.diff(stamps)) / H1_MS)
            res["funding_last_utc"] = utc(stamps[-1])
            return stamps
        stamps = call(ep, "funding_parse", parse_funding)
        if stamps:
            start = call(ep, "funding_earliest", lambda: earliest(
                lambda until: [f["timestamp"] for f in ex.fetch_funding_rate_history(
                    SYMBOL, limit=200, params={"until": until})],
                stamps[0], deadline))
            if start:
                (res["funding_earliest_utc"], res["funding_earliest_complete"],
                 res["funding_pages"]) = utc(start[0]), start[1], start[2]

    candles = call(ep, "ohlcv_1h_last_1000", lambda: ex.fetch_ohlcv(SYMBOL, "1h", limit=1000))
    if candles:
        res["ohlcv_rows"] = len(candles)
        res["ohlcv_last_open_utc"] = utc(candles[-1][0])
        start = call(ep, "ohlcv_1h_earliest", lambda: earliest(
            lambda until: [c[0] for c in ex.fetch_ohlcv(
                SYMBOL, "1h", limit=1000, params={"until": until})],
            candles[0][0], deadline))
        if start:
            res["ohlcv_earliest_utc"], res["ohlcv_earliest_complete"], res["ohlcv_pages"] = (
                utc(start[0]), start[1], start[2])

    book = call(ep, "order_book_50", lambda: ex.fetch_order_book(SYMBOL, limit=50))
    if book:
        def parse_book():
            bid, ask = book["bids"][0][0], book["asks"][0][0]
            mid = (bid + ask) / 2
            # One snapshot, so the "median" spread is this single value (often exactly 1 tick).
            res["spread_bps_snapshot"] = 1e4 * (ask - bid) / mid
            res["book_levels"] = [len(book["bids"]), len(book["asks"])]
            stamp_time(res, "book", book.get("timestamp"), fallback_ms=ex.milliseconds())
            return True
        call(ep, "order_book_parse", parse_book)
    return res


def stamp_time(res: dict, prefix: str, exchange_ms: int | None, fallback_ms: int | None = None):
    """Store a UTC time and say where it came from: the exchange, the local clock, or nowhere."""
    if exchange_ms is not None:
        res[f"{prefix}_time_utc"], res[f"{prefix}_time_source"] = utc(exchange_ms), "exchange"
    elif fallback_ms is not None:
        res[f"{prefix}_time_utc"], res[f"{prefix}_time_source"] = utc(fallback_ms), "local clock"
    else:
        res[f"{prefix}_time_utc"], res[f"{prefix}_time_source"] = None, "not provided by exchange"


def main() -> None:
    run_at = datetime.now(timezone.utc)
    report = {"run_utc": run_at.strftime("%Y-%m-%d %H:%M:%S UTC"), "api_key": False,
              "exchanges": {eid: check(eid) for eid in EXCHANGES}}

    print("\nSummary")
    for eid, r in report["exchanges"].items():
        fails = [k for k, v in r["endpoints"].items() if not v["ok"]]
        print(f"  {eid}: failed endpoints: {fails or 'none'}")
        for key in ("funding_interval_hours_median", "funding_earliest_utc", "funding_earliest_complete",
                    "ohlcv_earliest_utc", "ohlcv_earliest_complete", "spread_bps_snapshot"):
            if key in r:
                print(f"    {key}: {r[key]}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"secondary_exchange_access_{run_at:%Y-%m-%dT%H%MZ}.json"
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nsaved {path.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
