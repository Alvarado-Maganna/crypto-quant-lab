"""Phase 8, M2: the account of a basket of several markets (``experiments/phase-8-m2-decisions.md``, BK1-BK6 and BK8).

One account of 1,000 USD that holds several markets at once, long only and without debt. It returns to its target
weights at the open of the first session of each graded month; between those opens the weights drift with prices. It
follows section 13 of the protocol (PF2-PF5).

- ``cash_returns``: what cash earns in each session, from the 3-month rate (BK6).
- ``run_account``: the account (BK3-BK5). It pays either a cost rate or a given list of fractions.
- ``excess_sharpe``, ``worst_drawdown``, ``years_covered``: the metrics of BK8.

Nothing here computes a signal, reads a file or fills a missing value: bad inputs raise an error.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.metrics import max_drawdown, sharpe
from src.validation import assert_no_holdout

INITIAL = 1_000.0                    # USD, all in cash before the first purchase
SESSIONS_PER_YEAR = 252              # PF2: only to annualize the Sharpe ratio
CALENDAR_DAYS = 365                  # BK6 (interest) and BK8 (lengths in years)
RATE_MAX_AGE_DAYS = 5                # BK6: a value of exactly 5 calendar days is still accepted
SUM_TOLERANCE = 1e-12                # BK3: rounding allowed in the sum of the weights of a month
SIGMA_ZERO = 1e-12                   # daily; below it a standard deviation is only rounding (see excess_sharpe)


@dataclass(frozen=True)
class Account:
    """What ``run_account`` returns. "Graded" sessions go from the first purchase to the last session."""
    balances: pd.Series              # USD at each close; the first row is INITIAL, at the close before the first purchase
    returns: pd.Series               # daily return of the full account, one row per graded session
    excess: pd.Series                # returns minus the cash return of the same session
    paid: pd.Series                  # fraction of the account paid at each monthly open
    drifted: pd.DataFrame            # weights at each monthly open just before trading (the first row is 0)


# --- Checks (BK3) ---------------------------------------------------------------------------------------

def _check_dates(obj, name: str) -> pd.DatetimeIndex:
    """Dates at 00:00 UTC, sorted, unique and inside the development block."""
    assert_no_holdout(obj, require_dev=True)                       # also refuses dates without a time zone
    index = obj if isinstance(obj, pd.DatetimeIndex) else obj.index
    if len(index) == 0:
        raise ValueError(f"{name}: no dates")
    if index.hasnans:
        raise ValueError(f"{name}: a date is missing")
    index = index.tz_convert("UTC")
    if not (index == index.normalize()).all():
        raise ValueError(f"{name}: every date must be at 00:00 UTC")
    if not (index.is_monotonic_increasing and index.is_unique):
        raise ValueError(f"{name}: the dates must be sorted and unique")
    return index


def _check_same_dates(index: pd.DatetimeIndex, expected: pd.DatetimeIndex, name: str) -> None:
    if not index.equals(expected):
        missing, extra = expected.difference(index), index.difference(expected)
        raise ValueError(f"{name}: not the expected dates ({len(missing)} missing, first {list(missing[:1])}; "
                         f"{len(extra)} not expected, first {list(extra[:1])})")


def _prices(table: pd.DataFrame, name: str) -> np.ndarray:
    values = table.to_numpy(dtype=float)
    if not (np.isfinite(values) & (values > 0)).all():
        raise ValueError(f"{name}: a price is missing, not finite or not above 0")
    return values


def _monthly_opens(sessions: pd.DatetimeIndex, first: pd.Timestamp) -> np.ndarray:
    """Positions of the first session of every month, from the month of ``first`` to the last month of ``sessions``."""
    month = sessions.year.to_numpy() * 12 + sessions.month.to_numpy()
    starts = np.flatnonzero(np.diff(month, prepend=month[0] - 1))
    starts = starts[month[starts] >= first.year * 12 + first.month]
    if (np.diff(month[starts]) != 1).any():
        raise ValueError("a graded month has no session")
    if len(starts) and starts[0] == 0:
        raise ValueError("there is no session before the first graded one")
    return starts


# --- Cash (BK6) -----------------------------------------------------------------------------------------

def cash_returns(rate: pd.Series, sessions: pd.DatetimeIndex) -> pd.Series:
    """Return of cash in each session but the first: ``y / 100 * n / 365``.

    ``n`` is the number of calendar days since the session before, and ``y`` (percent a year) the last published value
    dated on or before that session before, so the rate of the day itself is never used. NaN in ``rate`` means "not
    published" and is skipped. The first session has no session before, so it has no row.
    """
    sessions = _check_dates(sessions, "sessions")
    _check_dates(rate, "rate")
    published = rate.dropna()
    if not np.isfinite(published.to_numpy(dtype=float)).all():
        raise ValueError("rate: a value is not finite")
    before, today = sessions[:-1], sessions[1:]
    position = published.index.searchsorted(before, side="right") - 1
    if (position < 0).any():
        raise ValueError(f"rate: no value on or before {before[position < 0][0]:%Y-%m-%d}")
    age = (before - published.index[position]).days
    if (age > RATE_MAX_AGE_DAYS).any():
        raise ValueError(f"rate: the last value is more than {RATE_MAX_AGE_DAYS} calendar days old on "
                         f"{before[age > RATE_MAX_AGE_DAYS][0]:%Y-%m-%d}")
    y = published.to_numpy(dtype=float)[position]
    days = (today - before).days.to_numpy()
    return pd.Series(y / 100 * days / CALENDAR_DAYS, index=today, name="cash")


# --- The account (BK3-BK5) ------------------------------------------------------------------------------

def run_account(closes: pd.DataFrame, opens: pd.DataFrame, cash: pd.Series, weights: pd.DataFrame,
                sessions: pd.DatetimeIndex, *, rate: float | None = None,
                fractions: pd.Series | None = None) -> Account:
    """The balance of the account at every close, from the close before the first purchase to the last session.

    - ``closes``: adjusted closes, one row per session and one column per market. Rows before the first graded month
      are allowed (only the last of them is used).
    - ``opens``: adjusted opens of the first session of each graded month, and no other row.
    - ``cash``: return of cash, one row per session but the first (as ``cash_returns`` gives it).
    - ``weights``: target weights, with the same dates and columns as ``opens``. What is missing to 1 is cash.
    - ``sessions``: the sessions that must be there; ``closes`` is refused if its dates are not exactly these.
    - ``rate`` or ``fractions``, exactly one: a cost per side (0.01 = 1 %), or the fraction of the account to pay at
      each monthly open.

    The graded months go from the first row of ``weights`` to the last month of ``sessions``.
    """
    # 1. Refusals
    sessions = _check_dates(sessions, "sessions")
    _check_same_dates(_check_dates(closes, "closes"), sessions, "closes")
    _check_same_dates(_check_dates(cash, "cash"), sessions[1:], "cash")
    months = _check_dates(weights, "weights")
    starts = _monthly_opens(sessions, months[0])
    _check_same_dates(months, sessions[starts], "weights")
    _check_same_dates(_check_dates(opens, "opens"), sessions[starts], "opens")
    markets = closes.columns
    if len(markets) == 0 or not markets.is_unique:
        raise ValueError("closes: at least one market, and each one only once")
    if not (opens.columns.equals(markets) and weights.columns.equals(markets)):
        raise ValueError("closes, opens and weights must have the same markets in the same order")
    close, open_ = _prices(closes, "closes"), _prices(opens, "opens")
    interest = np.concatenate([[np.nan], cash.to_numpy(dtype=float)])      # the first session has none
    if not np.isfinite(interest[1:]).all():
        raise ValueError("cash: a return is not finite")
    target = weights.to_numpy(dtype=float)
    if not (np.isfinite(target) & (target >= 0) & (target <= 1)).all():
        raise ValueError("weights: a weight is not finite or is outside 0 to 1")
    if (target.sum(axis=1) > 1 + SUM_TOLERANCE).any():
        raise ValueError("weights: a month sums to more than 1")
    if (rate is None) == (fractions is None):
        raise ValueError("give either a cost rate or a list of fractions, and only one of them")
    if rate is not None and not (np.isfinite(rate) and rate >= 0):
        raise ValueError("rate: it must be finite and not negative")
    given = None
    if fractions is not None:
        _check_same_dates(_check_dates(fractions, "fractions"), sessions[starts], "fractions")
        given = fractions.to_numpy(dtype=float)

    # 2. The account, one month at a time
    first = starts[0]
    balance = np.empty(len(sessions) - first + 1)
    balance[0] = INITIAL
    paid, drifted = np.empty(len(starts)), np.empty_like(target)
    holdings, money = np.zeros(len(markets)), INITIAL                      # USD in each market, USD in cash
    ends = np.append(starts[1:], len(sessions))
    for m, (start, end) in enumerate(zip(starts, ends)):
        # The monthly open, in the order of BK4
        holdings = holdings * open_[m] / close[start - 1]                  # last close -> open, with the old weights
        money = money * (1 + interest[start])                              # the interest of the whole session
        value = holdings.sum() + money
        drifted[m] = holdings / value
        paid[m] = given[m] if rate is None else rate * np.abs(target[m] - drifted[m]).sum()
        if not 0 <= paid[m] < 1:                                           # also catches NaN
            raise ValueError(f"the fraction paid on {sessions[start]:%Y-%m-%d} is not between 0 and 1")
        left = value * (1 - paid[m])
        holdings, money = left * target[m], left * (1 - target[m].sum())
        # The closes of the month: nothing is traded, each part grows on its own
        growth = close[start:end] / open_[m]
        cash_growth = np.cumprod(np.append(1.0, 1 + interest[start + 1:end]))      # 1: already paid at the open
        balance[start - first + 1:end - first + 1] = growth @ holdings + money * cash_growth
        holdings, money = holdings * growth[-1], money * cash_growth[-1]

    # 3. Returns
    graded = sessions[first:]
    returns = balance[1:] / balance[:-1] - 1
    return Account(balances=pd.Series(balance, index=sessions[first - 1:], name="balance"),
                   returns=pd.Series(returns, index=graded, name="return"),
                   excess=pd.Series(returns - interest[first:], index=graded, name="excess"),
                   paid=pd.Series(paid, index=sessions[starts], name="paid"),
                   drifted=pd.DataFrame(drifted, index=sessions[starts], columns=markets))


# --- Metrics (BK8) --------------------------------------------------------------------------------------

def excess_sharpe(excess: pd.Series) -> float:
    """Annual Sharpe ratio of daily excess returns (ddof 1, 252 days).

    ``ValueError`` if it is undefined, as ``metrics.sharpe`` does. An account that is always in cash has excess returns
    of about 1e-16 instead of 0, because of rounding: ``SIGMA_ZERO`` stops that noise from giving a ratio.
    """
    values = np.asarray(excess, dtype=float)
    if not np.isfinite(values).all():
        raise ValueError("an excess return is not finite")
    if len(values) >= 2 and values.std(ddof=1) < SIGMA_ZERO:
        raise ValueError("sigma is 0: the Sharpe ratio is undefined")
    return sharpe(values, SESSIONS_PER_YEAR)


def worst_drawdown(account: Account) -> float:
    """Deepest fall from a peak, as a negative fraction, on the full account (interest and starting balance included)."""
    return max_drawdown(account.balances)


def years_covered(graded: pd.DatetimeIndex) -> float:
    """Calendar days from the first to the last graded session, both included, divided by 365."""
    return ((graded[-1] - graded[0]).days + 1) / CALENDAR_DAYS
