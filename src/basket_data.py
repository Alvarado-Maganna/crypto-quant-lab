"""Phase 8, M2: the only door from the audited files to the basket (``experiments/phase-8-m2-decisions.md``, BK14).

``load_basket_data`` gives what ``src/basket.py`` needs: sessions, adjusted closes, adjusted opens of the first session of each
graded month, and the return of cash. It accepts the prices only if the audit of M1 passed and every file is, byte by byte, the
one that was audited; and the rate only if it is the file that was downloaded. Everything is checked before any table is opened.

It computes no signal, no return of a fund and no average. It prints nothing, writes nothing and fills nothing: anything
unexpected raises ``DataRefused`` (or ``HoldoutViolation`` for a date after 2025-11-30). Its messages name files, funds and
dates, never a price.
"""

from __future__ import annotations

import hashlib
import io
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from src import basket, fund_audit
from src.validation import assert_no_holdout

SEALS = "experiments/sealed-files.json"
RUN = "experiments/phase-8-m1-audit/run.json"
DOWNLOAD = "experiments/phase-8-m1-audit/download.json"
AUDITED_FOLDER = "phase8_m1_audited"                 # inside the data folder
RATE_FOLDER = "phase8_m1"
RATE_FILE = "fred_DGS3MO.parquet"
AUDITED_FILES = tuple(f"{kind}{fund}.parquet" for kind in ("", "events_") for fund in fund_audit.FUNDS)      # 14
FUND_COLUMNS = ("open", "close", "open_source", "close_source", "open_trades", "factor")
SOURCES = ("tiingo", "yahoo")                        # the two sources of prices of the audit


class DataRefused(ValueError):
    """The files are not the audited ones, or a table is not what the audit left."""


@dataclass(frozen=True)
class BasketData:
    """What ``load_basket_data`` returns. The columns of the prices are the funds, in the order of ``fund_audit.FUNDS``."""
    sessions: pd.DatetimeIndex       # every session from the first one asked for to the end of development
    closes: pd.DataFrame             # adjusted closes, one row per session
    opens: pd.DataFrame              # adjusted opens of the first session of each graded month, and no other
    cash: pd.Series                  # return of cash, one row per session but the first
    close_sources: pd.DataFrame      # fund x source: how many of the closes returned come from each source
    open_sources: pd.DataFrame       # the same for the opens returned


# --- Before opening any table -----------------------------------------------------------------------------

def _read(path: Path, name: str) -> bytes:
    if not path.is_file():
        raise DataRefused(f"{name} does not exist")
    return path.read_bytes()


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _sealed_json(repo: Path, name: str, seals: dict) -> dict:
    """A record of the audit, read once: the bytes compared with the seal are the ones that are parsed. Its folder is
    ``-text`` in ``.gitattributes``, so the bytes on disk are the ones of Git."""
    raw = _read(repo / name, name)
    if name not in seals or _sha256(raw) != seals[name]:
        raise DataRefused(f"{name} is not the sealed one")
    return json.loads(raw)


def _checked_bytes(repo: Path, data: Path) -> tuple[dict, bytes]:
    """``({fund: bytes of its table}, bytes of the rate)`` after the four checks of BK14, in order."""
    # 1. The records of the audit are the sealed ones
    seals = json.loads(_read(repo / SEALS, SEALS))["whole"]
    run, download = _sealed_json(repo, RUN, seals), _sealed_json(repo, DOWNLOAD, seals)
    # 2. The audit passed, and it left the files expected
    if run.get("passes") is not True:
        raise DataRefused("the audit did not pass: its prices must not be used")
    expected = run.get("audited_files", {})
    if set(expected) != set(AUDITED_FILES):
        raise DataRefused("run.json does not name exactly the 14 audited files")
    # 3. Those files and no other, each one with its sha256
    folder = data / AUDITED_FOLDER
    found = {p.name for p in folder.iterdir()} if folder.is_dir() else set()
    if found != set(expected):
        raise DataRefused(f"{AUDITED_FOLDER}: missing {sorted(set(expected) - found)}, not expected {sorted(found - set(expected))}")
    blobs = {name: _read(folder / name, name) for name in AUDITED_FILES}
    wrong = [name for name, raw in blobs.items() if _sha256(raw) != expected[name]]
    if wrong:
        raise DataRefused(f"not the audited files: {wrong}")
    # 4. The rate that was downloaded, which is also the one that was audited
    downloaded = download["files"][RATE_FILE]["sha256"]
    if run["download"]["files"][RATE_FILE]["sha256"] != downloaded:
        raise DataRefused(f"run.json and download.json do not have the same sha256 of {RATE_FILE}")
    rate = _read(data / RATE_FOLDER / RATE_FILE, RATE_FILE)
    if _sha256(rate) != downloaded:
        raise DataRefused(f"{RATE_FILE} is not the file that was downloaded")
    return {fund: blobs[f"{fund}.parquet"] for fund in fund_audit.FUNDS}, rate


# --- The tables ---------------------------------------------------------------------------------------------

def _table(raw: bytes, columns: tuple, name: str) -> pd.DataFrame:
    table = pd.read_parquet(io.BytesIO(raw))
    missing = [c for c in columns if c not in table.columns]
    if missing:
        raise DataRefused(f"{name}: the table has no {missing}")
    if not isinstance(table.index, pd.DatetimeIndex):
        raise DataRefused(f"{name}: the rows are not dates")
    assert_no_holdout(table, require_dev=True)                             # also refuses dates without a time zone
    if table.index.hasnans or not (table.index.is_monotonic_increasing and table.index.is_unique):
        raise DataRefused(f"{name}: the dates must be sorted and unique")
    return table


def _positive(values: pd.Series, name: str) -> np.ndarray:
    numbers = values.to_numpy(dtype=float)
    bad = ~(np.isfinite(numbers) & (numbers > 0))
    if bad.any():
        raise DataRefused(f"{name} is missing, not finite or not above 0 on {values.index[bad][0]:%Y-%m-%d}")
    return numbers


def _count_sources(sources: pd.Series, name: str) -> list[int]:
    if not sources.isin(SOURCES).all():
        raise DataRefused(f"{name}: a source is not one of {SOURCES}")
    return [int((sources == s).sum()) for s in SOURCES]


def load_basket_data(repo: Path, data: Path, first: str | pd.Timestamp) -> BasketData:
    """The audited prices of the seven funds and the return of cash, ready for ``src/basket.py``.

    - ``repo``: root of the repository, where the records of the audit and their seals are.
    - ``data``: the data folder. It has no default, so no one opens the real one by accident.
    - ``first``: the first session wanted, at 00:00 UTC. DBC has no price in the first days of 2006, so it is asked for
      (E1 uses 2006-02-28). It must be before the first graded month, because the account needs a close before it.

    Adjusted price = raw price x factor of the same day, the same factor for the open and the close (PF4).
    """
    repo, data, first = Path(repo), Path(data), pd.Timestamp(first)
    first = first.tz_localize("UTC") if first.tz is None else first.tz_convert("UTC")
    calendar = fund_audit.expected_sessions()
    if first not in calendar:
        raise DataRefused(f"{first} is not a session of the audit")
    sessions = calendar[calendar >= first]
    # The only opens that the audit resolved: first session of each graded month, taken from the calendar
    firsts = fund_audit.month_edges(calendar)[0]
    months = firsts.strftime("%Y-%m")
    trades = firsts[(months >= fund_audit.FIRST_GRADED_MONTH) & (months <= fund_audit.LAST_GRADED_MONTH)]
    if first >= trades[0]:
        raise DataRefused("the first session must be before the first graded month")

    blobs, rate_bytes = _checked_bytes(repo, data)

    closes, opens, close_counts, open_counts = {}, {}, {}, {}
    for fund in fund_audit.FUNDS:
        table = _table(blobs[fund], FUND_COLUMNS, fund)
        marks = table["open_trades"]
        if marks.dtype != bool or not table.index[marks.to_numpy()].equals(trades):
            raise DataRefused(f"{fund}: the opens marked to trade are not the first session of each graded month")
        table = table[table.index >= first]
        if not table.index.equals(sessions):
            wrong = sessions.symmetric_difference(table.index)
            raise DataRefused(f"{fund}: not the expected sessions ({len(wrong)} missing or not expected, first {wrong[0]:%Y-%m-%d})")
        factor = _positive(table["factor"], f"{fund}: the factor")
        closes[fund] = pd.Series(_positive(table["close"], f"{fund}: the close") * factor, index=sessions)
        traded = table.loc[trades]
        opens[fund] = pd.Series(_positive(traded["open"], f"{fund}: the open") * traded["factor"].to_numpy(dtype=float),
                                index=trades)
        close_counts[fund] = _count_sources(table["close_source"], f"{fund}: the closes")
        open_counts[fund] = _count_sources(traded["open_source"], f"{fund}: the opens")

    rate = _table(rate_bytes, ("rate",), RATE_FILE)["rate"]
    return BasketData(sessions=sessions, closes=pd.DataFrame(closes), opens=pd.DataFrame(opens),
                      cash=basket.cash_returns(rate, sessions),
                      close_sources=pd.DataFrame.from_dict(close_counts, orient="index", columns=list(SOURCES)),
                      open_sources=pd.DataFrame.from_dict(open_counts, orient="index", columns=list(SOURCES)))
