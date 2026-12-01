"""HTTP 418 (IP banned) and 403/451 (access denied) must stop a download at once, never be retried.

Retrying a 418 makes Binance's ban longer. Uses fakes only: no network.
"""

import ccxt
import pytest

from src.data.funding import call_with_retry
from src.data.ohlcv import fetch_page_with_retry, retry_after_seconds, stop_code


class FailingExchange:
    """``fetch_ohlcv`` raises ``error`` on every call and counts the calls."""

    def __init__(self, error):
        self.error = error
        self.calls = 0

    def fetch_ohlcv(self, *args, **kwargs):
        self.calls += 1
        raise self.error


@pytest.mark.parametrize("message, kind", [
    ("binance GET https://api.binance.com 418 I'm a teapot", "418"),
    ("binance 403 Forbidden", "403"),
    ("binance 451 Unavailable For Legal Reasons", "451"),
])
def test_ohlcv_stops_on_ban_or_block_without_retry(message, kind):
    exchange = FailingExchange(ccxt.DDoSProtection(message))
    sleeps = []
    with pytest.raises(PermissionError, match=kind):
        fetch_page_with_retry(exchange, "BTC/USDT", "1m", 0, 10, sleep=sleeps.append)
    assert exchange.calls == 1 and sleeps == []          # one call, no wait, no retry


def test_ohlcv_still_retries_a_rate_limit():
    exchange = FailingExchange(ccxt.RateLimitExceeded("binance 429 Too Many Requests"))
    sleeps = []
    with pytest.raises(RuntimeError, match="Still failing"):
        fetch_page_with_retry(exchange, "BTC/USDT", "1m", 0, 10, max_retries=2,
                              sleep=sleeps.append)
    assert exchange.calls == 3 and sleeps == [1.0, 2.0]


class RateLimitedOnce:
    """First call fails with HTTP 429 and a ``Retry-After`` header; the second call succeeds."""

    def __init__(self, retry_after):
        self.calls = 0
        self.last_response_headers = {"Retry-After": retry_after}

    def fetch_ohlcv(self, *args, **kwargs):
        self.calls += 1
        if self.calls == 1:
            raise ccxt.RateLimitExceeded("binance 429 Too Many Requests")
        return [[0, 1.0, 1.0, 1.0, 1.0, 1.0]]


def test_ohlcv_429_waits_at_least_retry_after():
    exchange = RateLimitedOnce("7")
    sleeps = []
    page = fetch_page_with_retry(exchange, "BTC/USDT", "1d", 0, 10, sleep=sleeps.append)
    assert page and exchange.calls == 2 and sleeps == [7.0]   # server's 7 s beats our 1 s


def test_ohlcv_429_keeps_own_backoff_when_retry_after_is_shorter_or_bad():
    for header in ("0", "Wed, 21 Oct 2026 07:28:00 GMT"):
        exchange, sleeps = RateLimitedOnce(header), []
        fetch_page_with_retry(exchange, "BTC/USDT", "1d", 0, 10, sleep=sleeps.append)
        assert sleeps == [1.0]


def test_retry_after_seconds_reads_header_case_insensitively():
    class Fake:
        last_response_headers = {"retry-after": "3"}

    assert retry_after_seconds(Fake()) == 3.0
    assert retry_after_seconds(object()) is None


def test_ohlcv_418_message_says_ip_ban_and_do_not_retry():
    exchange = FailingExchange(ccxt.DDoSProtection("binance 418 I'm a teapot"))
    exchange.last_response_headers = {"Retry-After": "120"}   # even with a header: no retry
    with pytest.raises(PermissionError, match="BANNED.*Do NOT retry"):
        fetch_page_with_retry(exchange, "BTC/USDT", "1d", 0, 10, sleep=lambda s: None)
    assert exchange.calls == 1


def test_ohlcv_429_with_huge_retry_after_stops_instead_of_sleeping():
    exchange, sleeps = RateLimitedOnce("3600"), []
    with pytest.raises(RuntimeError, match="Retry-After"):
        fetch_page_with_retry(exchange, "BTC/USDT", "1d", 0, 10, sleep=sleeps.append)
    assert exchange.calls == 1 and sleeps == []


def test_stop_code_ignores_digits_inside_a_timestamp():
    assert stop_code("since=1760119200418 timed out", ("418",)) is None
    assert stop_code("HTTP 418 I'm a teapot", ("418",)) == "418"


def test_funding_stops_on_418_without_retry():
    calls, sleeps = [], []

    def fetch(params):
        calls.append(params)
        raise ccxt.DDoSProtection("binanceusdm 418 I'm a teapot")

    with pytest.raises(PermissionError, match="418"):
        call_with_retry(fetch, {}, sleep=sleeps.append)
    assert len(calls) == 1 and sleeps == []
