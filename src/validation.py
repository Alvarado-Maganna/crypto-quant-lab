"""Time-series validation: the data blocks, walk-forward and k-fold splitters (notebook 19, M10).

The data are split in time into three blocks (all dates UTC):

- **development** (up to ``DEV_END`` = 2025-11-30): everything a notebook may use to build and grade a rule;
- **seen** (``SEEN_START`` = 2025-12-01 to 2026-11-30): a former holdout that has been opened; descriptive only
  (used to describe the data, never to choose or grade a rule);
- **holdout** (from ``HOLDOUT_START`` = 2026-12-01): never loaded until a frozen rule is ready (see
  ``experiments/holdout-log.md``). ``assert_no_holdout`` enforces this in every notebook.

The splitters work on a sorted ``pd.DatetimeIndex`` (one row per observation, e.g. one per day) and return a
list of ``(train_idx, test_idx)`` pairs of **integer positions** (sorted NumPy arrays), so they can index any
array or Series aligned with that index (``x.iloc[train_idx]``). "Train" is the data used to choose (fit) a
rule; "test" is the data used to grade it.

- ``walk_forward_splits``: train only on the past of each test period (expanding or rolling window).
- ``purged_kfold_splits``: k contiguous blocks; each block is the test once, the rest is train, minus the
  observations whose label overlaps the test block (purge) and an embargo after it (Lopez de Prado 2018, ch. 7).
- ``shuffled_kfold_splits``: random days in each fold. WRONG for time series; here only as a demonstration.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

DEV_END = pd.Timestamp("2025-11-30", tz="UTC")        # last day of the development block
SEEN_START = pd.Timestamp("2025-12-01", tz="UTC")     # first day of the seen block
HOLDOUT_START = pd.Timestamp("2026-12-01", tz="UTC")  # first day of the holdout: never load it


class HoldoutViolation(AssertionError):
    """Data from a block the caller must not use (the holdout, or after ``DEV_END``)."""


def _datetime_index(obj):
    """The DatetimeIndex of a Series / DataFrame, or ``obj`` itself if it is one; must be tz-aware UTC."""
    idx = obj if isinstance(obj, pd.DatetimeIndex) else getattr(obj, "index", None)
    if not isinstance(idx, pd.DatetimeIndex):
        raise TypeError("need a pd.DatetimeIndex, or a Series / DataFrame indexed by one")
    if idx.tz is None:
        raise ValueError("the index has no time zone: every timestamp in this repo must be UTC")
    return idx.tz_convert("UTC")


def assert_no_holdout(obj, require_dev=False):
    """Raise ``HoldoutViolation`` if any timestamp of ``obj``'s index is on or after ``HOLDOUT_START``.

    ``require_dev=True`` also refuses anything after the development block (a timestamp on or after
    ``SEEN_START``, i.e. later than 2025-11-30 at any hour). ``obj``: a tz-aware DatetimeIndex, or a
    Series / DataFrame indexed by one. Returns None when the check passes. It is a plain ``raise``, not an
    ``assert`` statement, so it still runs under ``python -O``.
    """
    idx = _datetime_index(obj)
    if len(idx) == 0:
        return None
    n_hold = int((idx >= HOLDOUT_START).sum())
    if n_hold:
        raise HoldoutViolation(f"{n_hold} timestamp(s) on or after the holdout start "
                               f"{HOLDOUT_START:%Y-%m-%d} UTC (first: {idx[idx >= HOLDOUT_START].min()})")
    if require_dev:
        n_late = int((idx >= SEEN_START).sum())
        if n_late:
            raise HoldoutViolation(f"{n_late} timestamp(s) after the development block "
                                   f"(> {DEV_END:%Y-%m-%d} UTC; first: {idx[idx >= SEEN_START].min()})")
    return None


def _check_index(index):
    idx = _datetime_index(index)
    if not (idx.is_monotonic_increasing and idx.is_unique):
        raise ValueError("the index must be sorted and without duplicates")
    return idx


def _utc(ts):
    t = pd.Timestamp(ts)
    return t.tz_localize("UTC") if t.tz is None else t.tz_convert("UTC")


def walk_forward_splits(index, test_periods, mode="expanding", train_start=None, rolling_years=None):
    """Walk-forward splits: for each test period, train on (part of) the time before it.

    - ``test_periods``: list of ``(start, end)`` pairs, **end excluded** (e.g. ``("2020-01-01",
      "2021-01-01")`` is the calendar year 2020). Read as UTC. Periods must not overlap.
    - ``mode="expanding"``: train = every observation from ``train_start`` (default: the first one) up to
      the test start (excluded). The train window grows fold after fold.
    - ``mode="rolling"``: train = the last ``rolling_years`` calendar years before the test start (from
      ``test start - rolling_years years``, but never before ``train_start``). The window slides.

    Returns a list of ``(train_idx, test_idx)`` integer positions. By construction every train position is
    before every test position (no look-ahead). A fold with an empty train or test raises ``ValueError``.
    """
    idx = _check_index(index)
    if mode not in ("expanding", "rolling"):
        raise ValueError("mode must be 'expanding' or 'rolling'")
    if mode == "rolling" and (rolling_years is None or rolling_years <= 0):
        raise ValueError("rolling mode needs rolling_years > 0")
    first = idx[0] if train_start is None else _utc(train_start)
    periods = [(_utc(a), _utc(b)) for a, b in test_periods]
    for (a, b), nxt in zip(periods, periods[1:] + [None]):
        if not a < b:
            raise ValueError(f"empty test period {a} -> {b}")
        if nxt is not None and nxt[0] < b:
            raise ValueError("test periods must be in time order and must not overlap")
    pos = np.arange(len(idx))
    out = []
    for a, b in periods:
        lo = first if mode == "expanding" else max(first, a - pd.DateOffset(years=rolling_years))
        train = pos[(idx >= lo) & (idx < a)]
        test = pos[(idx >= a) & (idx < b)]
        if train.size == 0 or test.size == 0:
            raise ValueError(f"fold {a:%Y-%m-%d} -> {b:%Y-%m-%d}: empty train ({train.size}) or test ({test.size})")
        out.append((train, test))
    return out


def purged_kfold_detail(index, k, label_horizon=0, embargo=0):
    """Purged k-fold with every set shown: one dict per fold with ``train``, ``test``, ``purged``,
    ``embargoed`` (integer positions). ``purged_kfold_splits`` returns only ``(train, test)``.

    The index is cut into ``k`` contiguous blocks (``np.array_split``: sizes differ by at most 1; no
    shuffling). Observation i has a label that spans positions ``[i, i + label_horizon]`` (e.g. a return that
    is only known ``label_horizon`` rows later). For the test block ``[a, b - 1]``, whose labels span
    ``[a, b - 1 + label_horizon]``:

    - **purged**: the non-test positions whose label ``[j, j + h]`` overlaps that span, on both sides:
      ``a - h <= j < a`` before the block and ``b <= j <= b - 1 + h`` after it;
    - **embargoed**: the next ``embargo`` positions after the purged zone, ``b + h`` to ``b + h + embargo - 1``
      (cut at the end of the data), because what follows the test block may still be correlated with it;
    - **train**: everything else.

    Choosing ``label_horizon``: for daily returns from the open of day t to the open of day t+1, day t's label
    ends exactly where day t+1's begins, so consecutive labels only touch. ``label_horizon = 1`` treats that
    shared endpoint as an overlap: a conservative choice that purges one extra day on each side of the block.
    """
    idx = _check_index(index)
    n = len(idx)
    if not 2 <= k <= n:
        raise ValueError("need 2 <= k <= number of observations")
    if label_horizon < 0 or embargo < 0 or int(label_horizon) != label_horizon or int(embargo) != embargo:
        raise ValueError("label_horizon and embargo must be integers >= 0")
    h, e = int(label_horizon), int(embargo)
    pos = np.arange(n)
    out = []
    for block in np.array_split(pos, k):
        a, b = int(block[0]), int(block[-1]) + 1
        purged = pos[((pos >= a - h) & (pos < a)) | ((pos >= b) & (pos <= b - 1 + h))]
        embargoed = pos[(pos >= b + h) & (pos < b + h + e)]
        drop = np.zeros(n, dtype=bool)
        drop[a:b] = True
        drop[purged] = True
        drop[embargoed] = True
        out.append({"train": pos[~drop], "test": block.copy(), "purged": purged, "embargoed": embargoed})
    return out


def purged_kfold_splits(index, k, label_horizon=0, embargo=0):
    """Purged k-fold with embargo: list of ``(train_idx, test_idx)``; see ``purged_kfold_detail``.

    Note: unlike walk-forward, the train set still contains blocks that come AFTER the test block (the
    rule is chosen partly with the future); purging and the embargo only remove the observations next to it.
    """
    return [(f["train"], f["test"]) for f in purged_kfold_detail(index, k, label_horizon, embargo)]


def shuffled_kfold_splits(index, k, seed):
    """Ordinary k-fold with shuffled days: ONLY to demonstrate the mistake, never to validate a rule.

    The positions are shuffled with ``np.random.default_rng(seed)`` and cut into ``k`` folds; each fold's
    test days are scattered through the whole history and its train days sit right next to them (the day
    before and the day after), so information leaks from test to train. Same seed, same folds. Every
    position is a test position exactly once; train = all the other positions. Test positions are sorted.
    """
    idx = _check_index(index)
    n = len(idx)
    if not 2 <= k <= n:
        raise ValueError("need 2 <= k <= number of observations")
    perm = np.random.default_rng(seed).permutation(n)
    pos = np.arange(n)
    out = []
    for chunk in np.array_split(perm, k):
        test = np.sort(chunk)
        out.append((np.setdiff1d(pos, test, assume_unique=True), test))
    return out
