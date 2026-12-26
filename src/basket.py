"""Phase 8, M2: the basket of several markets (``experiments/phase-8-m2-decisions.md``, BK1-BK6 and BK8-BK10).

The account starts with 1,000 USD and holds several markets at once, long only and without debt. It returns to its target
weights at the open of the first session of each graded month; between those opens the weights drift with prices. It
follows section 13 of the protocol (PF2-PF5).

- ``cash_returns``: what cash earns in each session, from the 3-month rate (BK6).
- ``run_account``: the account (BK3-BK5). It pays either a cost rate or a given list of fractions.
- ``excess_sharpe``, ``worst_drawdown``, ``years_covered``: the metrics of BK8.

The rule of E1 (sealed list of Phase 8), in three separate pieces. None of them receives an open or a balance:

- ``trend_signal``: which markets are held in each graded month (12-month return above that of cash).
- ``volatility_cap``: the target weights of a table of markets held, with the cap of 10 % a year.
- ``count_changes``: the count made before the run (PF8), from the markets held alone.

Nothing here reads a file or fills a missing value: bad inputs raise an error.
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
LOOKBACK_MONTHS = 12                 # E1, rule 2
CAP_MONTHS = 3                       # E1, rule 4
VOLATILITY_CAP = 0.10                # E1, rule 4: annual
MIN_CHANGE_MONTHS = 30               # PF8
MIN_YEARS = 10                       # PF8
SIGMA_ZERO = 1e-12                   # daily; below it a standard deviation is only rounding (see excess_sharpe)


@dataclass(frozen=True)
class Account:
    """What ``run_account`` returns. "Graded" sessions go from the first purchase to the last session."""
    balances: pd.Series              # USD at each close; the first row is INITIAL, at the close before the first purchase
    returns: pd.Series               # daily return of the full account, one row per graded session
    excess: pd.Series                # returns minus the cash return of the same session
    paid: pd.Series                  # fraction of the account paid at each monthly open
    drifted: pd.DataFrame            # weights at each monthly open just before trading (the first row is 0)
    costs: pd.Series                 # the same payment as ``paid``, in USD


@dataclass(frozen=True)
class CappedWeights:
    """What ``volatility_cap`` returns, one row per graded month."""
    weights: pd.DataFrame            # target weights, ready for run_account
    volatility: pd.Series            # annual volatility of the base weights over the last three months
    factor: pd.Series                # what the base weights were multiplied by (1 = the cap did nothing)


@dataclass(frozen=True)
class Count:
    """What ``count_changes`` returns. It holds no price, return or balance."""
    change_months: int               # months in which some market enters or leaves
    years: float                     # length of the graded window
    enough: bool                     # both minimums of PF8 are met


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


def _check_market(closes: pd.DataFrame, cash: pd.Series,
                  sessions: pd.DatetimeIndex) -> tuple[pd.DatetimeIndex, np.ndarray, np.ndarray]:
    """``(sessions, closes, cash returns)`` after every check. The first cash return is NaN: that session has none."""
    sessions = _check_dates(sessions, "sessions")
    _check_same_dates(_check_dates(closes, "closes"), sessions, "closes")
    _check_same_dates(_check_dates(cash, "cash"), sessions[1:], "cash")
    if len(closes.columns) == 0 or not closes.columns.is_unique:
        raise ValueError("closes: at least one market, and each one only once")
    close = _prices(closes, "closes")
    interest = np.concatenate([[np.nan], cash.to_numpy(dtype=float)])
    if not np.isfinite(interest[1:]).all():
        raise ValueError("cash: a return is not finite")
    return sessions, close, interest


def _month_starts(sessions: pd.DatetimeIndex, first) -> np.ndarray:
    """Positions of the first session of every month, from the month of ``first`` to the last month of ``sessions``."""
    month = sessions.year.to_numpy() * 12 + sessions.month.to_numpy()
    starts = np.flatnonzero(np.diff(month, prepend=month[0] - 1))
    starts = starts[month[starts] >= first.year * 12 + first.month]
    if (np.diff(month[starts]) != 1).any():
        raise ValueError("a month between the first and the last one has no session")
    return starts


def _starts_with_history(sessions: pd.DatetimeIndex, first: pd.Period, back: int) -> np.ndarray:
    """``_month_starts`` from ``back`` months before ``first`` (the first graded month), which must all be there."""
    needed = first - back
    starts = _month_starts(sessions, needed)
    if len(starts) == 0 or (sessions[starts[0]].year, sessions[starts[0]].month) != (needed.year, needed.month):
        raise ValueError(f"not enough history: there is no session in {needed}")
    if len(starts) <= back:
        raise ValueError(f"there is no session in the first graded month, {first}")
    return starts


def _check_held(held: pd.DataFrame) -> pd.DatetimeIndex:
    index = _check_dates(held, "held")
    if held.shape[1] == 0 or not all(dtype == bool for dtype in held.dtypes):
        raise ValueError("held: the table must be true or false for at least one market")
    return index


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


# --- The rule of E1 (BK9) -------------------------------------------------------------------------------

def trend_signal(closes: pd.DataFrame, cash: pd.Series, sessions: pd.DatetimeIndex,
                 first: str | pd.Period) -> pd.DataFrame:
    """Markets held (True) in each graded month, one row per month dated at its first session.

    Month g is decided at the last close of the month before, m. A market is held if its growth from the last close of
    month m - 12 to the last close of month m is strictly above the compounded growth of cash over the same sessions.
    ``first`` is the first graded month ("2007-03"); the last one is the last month of ``sessions``.
    """
    sessions, close, interest = _check_market(closes, cash, sessions)
    back = LOOKBACK_MONTHS + 1                                             # from g back to m - 12
    starts = _starts_with_history(sessions, pd.Period(first, freq="M"), back)
    held = np.empty((len(starts) - back, close.shape[1]), dtype=bool)
    for j in range(len(held)):
        old = starts[j + 1] - 1                                            # last session of month m - 12
        new = starts[j + back] - 1                                         # last session of month m
        held[j] = close[new] / close[old] > np.prod(1 + interest[old + 1:new + 1])
    return pd.DataFrame(held, index=sessions[starts[back:]], columns=closes.columns)


def volatility_cap(closes: pd.DataFrame, cash: pd.Series, sessions: pd.DatetimeIndex,
                   held: pd.DataFrame) -> CappedWeights:
    """Target weights of the markets in ``held`` (a table like that of ``trend_signal``), after the volatility cap.

    The base weight of a market held is 1 / number of markets, however many are held. Those weights, kept constant, give
    the daily excess returns of every session of the last three months before the graded one; their standard deviation
    (ddof 0) x sqrt(252) is s, and all the weights are multiplied by min(1, 10 % / s), or by 1 if s is 0.
    """
    sessions, close, interest = _check_market(closes, cash, sessions)
    months = _check_held(held)
    if not held.columns.equals(closes.columns):
        raise ValueError("closes and held must have the same markets in the same order")
    back = CAP_MONTHS + 1                                                  # one more month, for the close before
    starts = _starts_with_history(sessions, pd.Period(year=months[0].year, month=months[0].month, freq="M"), back)
    _check_same_dates(months, sessions[starts[back:]], "held")
    base = held.to_numpy(dtype=float) / close.shape[1]
    volatility, factor = np.empty(len(base)), np.ones(len(base))
    for j in range(len(base)):
        start, end = starts[j + 1], starts[j + back]                       # sessions of months m - 2, m - 1 and m
        excess = close[start:end] / close[start - 1:end - 1] - 1 - interest[start:end, None]
        volatility[j] = (excess @ base[j]).std(ddof=0) * np.sqrt(SESSIONS_PER_YEAR)
        if volatility[j] > 0:
            factor[j] = min(1.0, VOLATILITY_CAP / volatility[j])
    index = sessions[starts[back:]]
    return CappedWeights(weights=pd.DataFrame(base * factor[:, None], index=index, columns=closes.columns),
                         volatility=pd.Series(volatility, index=index, name="volatility"),
                         factor=pd.Series(factor, index=index, name="factor"))


# --- The count before the run (BK10) --------------------------------------------------------------------

def count_changes(held: pd.DataFrame, graded: pd.DatetimeIndex) -> Count:
    """Months in which some market enters or leaves, and the length of the window, against the minimums of PF8.

    ``graded`` holds the graded sessions only, from the first purchase to the last session. The month before the first
    one is all in cash, so holding anything in the first month counts. Several changes in one month count once.
    """
    months = _check_held(held)
    graded = _check_dates(graded, "graded sessions")
    _check_same_dates(months, graded[_month_starts(graded, graded[0])], "held")
    now = held.to_numpy(dtype=bool)
    before = np.vstack([np.zeros((1, now.shape[1]), dtype=bool), now[:-1]])
    changes = int((now != before).any(axis=1).sum())
    years = years_covered(graded)
    return Count(change_months=changes, years=years, enough=changes >= MIN_CHANGE_MONTHS and years >= MIN_YEARS)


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
    sessions, close, interest = _check_market(closes, cash, sessions)
    months = _check_dates(weights, "weights")
    starts = _month_starts(sessions, months[0])
    if len(starts) and starts[0] == 0:
        raise ValueError("there is no session before the first graded one")
    _check_same_dates(months, sessions[starts], "weights")
    _check_same_dates(_check_dates(opens, "opens"), sessions[starts], "opens")
    markets = closes.columns
    if not (opens.columns.equals(markets) and weights.columns.equals(markets)):
        raise ValueError("closes, opens and weights must have the same markets in the same order")
    open_ = _prices(opens, "opens")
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
    paid, costs, drifted = np.empty(len(starts)), np.empty(len(starts)), np.empty_like(target)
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
        costs[m] = value * paid[m]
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
                   drifted=pd.DataFrame(drifted, index=sessions[starts], columns=markets),
                   costs=pd.Series(costs, index=sessions[starts], name="costs"))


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
