"""Tests for src/validation.py with small synthetic daily indexes (no data, no network)."""

import numpy as np
import pandas as pd
import pytest

from src.validation import (DEV_END, HOLDOUT_START, SEEN_START, HoldoutViolation, assert_no_holdout,
                            purged_kfold_detail, purged_kfold_splits, shuffled_kfold_splits,
                            walk_forward_splits)

DAYS = pd.date_range("2018-03-05", "2025-11-30", freq="D", tz="UTC")
SMALL = pd.date_range("2020-01-01", periods=100, freq="D", tz="UTC")
YEARS = [(f"{y}-01-01", f"{y + 1}-01-01") for y in range(2020, 2026)]


def _all_splits():
    """Every splitter with a few settings, to run the generic checks on all of them."""
    out = {
        "wf expanding": walk_forward_splits(DAYS, YEARS, "expanding", "2018-03-05"),
        "wf rolling 2y": walk_forward_splits(DAYS, YEARS, "rolling", "2018-03-05", rolling_years=2),
        "shuffled": shuffled_kfold_splits(DAYS, 6, seed=19),
    }
    for h, e in [(0, 0), (1, 20), (3, 200)]:
        out[f"purged h={h} e={e}"] = purged_kfold_splits(DAYS, 6, label_horizon=h, embargo=e)
    return out


# --- generic: no train day is also a test day ----------------------------------------------------------

@pytest.mark.parametrize("name", list(_all_splits()))
def test_no_overlap_between_train_and_test(name):
    for train, test in _all_splits()[name]:
        assert np.intersect1d(train, test).size == 0
        assert train.size > 0 and test.size > 0


# --- walk-forward ----------------------------------------------------------------------------------

@pytest.mark.parametrize("mode,years", [("expanding", None), ("rolling", 2)])
def test_walk_forward_train_is_always_before_test(mode, years):
    for train, test in walk_forward_splits(DAYS, YEARS, mode, "2018-03-05", rolling_years=years):
        assert train.max() < test.min()


def test_walk_forward_test_periods_are_the_calendar_years():
    splits = walk_forward_splits(DAYS, YEARS, "expanding", "2018-03-05")
    for (train, test), y in zip(splits, range(2020, 2026)):
        assert (DAYS[test].year == y).all()
    assert DAYS[splits[-1][1]].max() == DAYS[-1]                    # 2025 ends on the last day (2025-11-30)


def test_expanding_starts_at_train_start_and_grows():
    splits = walk_forward_splits(DAYS, YEARS, "expanding", "2018-03-05")
    sizes = [tr.size for tr, _ in splits]
    assert all(DAYS[tr[0]] == pd.Timestamp("2018-03-05", tz="UTC") for tr, _ in splits)
    assert sizes == sorted(sizes) and len(set(sizes)) == len(sizes)
    assert sizes[0] == (pd.Timestamp("2020-01-01") - pd.Timestamp("2018-03-05")).days   # 667 days


def test_rolling_respects_its_length():
    splits = walk_forward_splits(DAYS, YEARS, "rolling", "2018-03-05", rolling_years=2)
    tr0 = DAYS[splits[0][0]]                                         # 2020: clipped at train_start
    assert tr0[0] == pd.Timestamp("2018-03-05", tz="UTC") and tr0[-1] == pd.Timestamp("2019-12-31", tz="UTC")
    for (train, test), (a, _) in zip(splits[1:], YEARS[1:]):
        start = pd.Timestamp(a, tz="UTC")
        tr = DAYS[train]
        assert tr[0] == start - pd.DateOffset(years=2)               # exactly 2 calendar years back
        assert tr[-1] == start - pd.Timedelta(days=1)
        assert train.size in (730, 731)                              # 365 + 365 or 365 + 366 days


def test_expanding_respects_a_later_train_start():
    later = pd.Timestamp("2019-01-01", tz="UTC")                     # after the first day of DAYS
    splits = walk_forward_splits(DAYS, YEARS, "expanding", later)
    for train, test in splits:
        assert DAYS[train].min() == later
        assert DAYS[train].max() == DAYS[test].min() - pd.Timedelta(days=1)
    assert splits[0][0].size == 365                                  # 2019 only


def test_rolling_window_across_29_february():
    start = pd.Timestamp("2024-02-29", tz="UTC")                     # a leap day: 2 years back does not exist
    train, test = walk_forward_splits(DAYS, [("2024-02-29", "2024-03-01")], "rolling", "2018-03-05",
                                      rolling_years=2)[0]
    assert DAYS[test].tolist() == [start]
    assert DAYS[train].min() == pd.Timestamp("2022-02-28", tz="UTC")  # DateOffset rolls back to 28 February
    assert DAYS[train].max() == pd.Timestamp("2024-02-28", tz="UTC")
    assert train.size == 731                                         # 2022-02-28 → 2024-02-28 inclusive


def test_walk_forward_rejects_bad_input():
    with pytest.raises(ValueError):
        walk_forward_splits(DAYS, YEARS, "rolling", "2018-03-05")                 # no rolling_years
    with pytest.raises(ValueError):
        walk_forward_splits(DAYS, YEARS[::-1], "expanding", "2018-03-05")         # not in time order
    with pytest.raises(ValueError):
        walk_forward_splits(DAYS, [("2017-01-01", "2018-01-01")], "expanding")    # empty test
    with pytest.raises(ValueError):
        walk_forward_splits(DAYS.tz_localize(None), YEARS, "expanding")           # not UTC


# --- purged k-fold -----------------------------------------------------------------------------------

@pytest.mark.parametrize("h,e", [(0, 0), (1, 20), (3, 7), (1, 200)])
def test_purged_test_blocks_cover_the_index_once_and_are_contiguous(h, e):
    tests = [te for _, te in purged_kfold_splits(DAYS, 6, h, e)]
    allpos = np.concatenate(tests)
    assert np.array_equal(np.sort(allpos), np.arange(len(DAYS)))     # every day tested exactly once
    assert all(np.all(np.diff(te) == 1) for te in tests)             # one contiguous block each
    assert np.array_equal(allpos, np.arange(len(DAYS)))              # blocks in time order, no shuffling


@pytest.mark.parametrize("h", [1, 3, 10])
def test_no_train_label_overlaps_the_test_span_on_either_side(h):
    for train, test in purged_kfold_splits(DAYS, 6, label_horizon=h, embargo=0):
        a, b_last = test.min(), test.max()
        span_lo, span_hi = a, b_last + h                              # test labels reach b_last + h
        lab_lo, lab_hi = train, train + h                             # each train label [j, j + h]
        overlap = (lab_lo <= span_hi) & (lab_hi >= span_lo)
        assert not overlap.any()


def test_purge_removes_exactly_the_overlapping_days():
    n = len(SMALL)
    for f in purged_kfold_detail(SMALL, 4, label_horizon=2, embargo=0):
        a, b = f["test"].min(), f["test"].max() + 1
        expect = [j for j in (a - 2, a - 1, b, b + 1) if 0 <= j < n]
        assert f["purged"].tolist() == expect
        assert f["embargoed"].size == 0


def test_embargo_removes_exactly_those_days():
    h, e = 1, 5
    with_e = purged_kfold_detail(SMALL, 4, label_horizon=h, embargo=e)
    without = purged_kfold_detail(SMALL, 4, label_horizon=h, embargo=0)
    n = len(SMALL)
    for fe, f0 in zip(with_e, without):
        b = fe["test"].max() + 1
        expect = np.arange(b + h, min(b + h + e, n))                  # the e days after the purged zone
        assert np.array_equal(fe["embargoed"], expect)
        assert np.array_equal(np.setdiff1d(f0["train"], fe["train"]), expect)   # removed from train, nothing else
        assert np.intersect1d(fe["embargoed"], fe["purged"]).size == 0
    assert with_e[-1]["embargoed"].size == 0                          # the last block has nothing after it


def test_purged_train_plus_removed_is_everything():
    for f in purged_kfold_detail(DAYS, 6, label_horizon=1, embargo=20):
        parts = np.concatenate([f["train"], f["test"], f["purged"], f["embargoed"]])
        assert np.array_equal(np.sort(parts), np.arange(len(DAYS)))


def test_purged_rejects_bad_input():
    with pytest.raises(ValueError):
        purged_kfold_splits(DAYS, 1)
    with pytest.raises(ValueError):
        purged_kfold_splits(DAYS, 6, label_horizon=-1)
    with pytest.raises(ValueError):
        purged_kfold_splits(DAYS[::-1], 6)                            # not sorted
    with pytest.raises(ValueError):
        purged_kfold_detail(DAYS, 6, label_horizon=1, embargo=2.5)    # not a whole number of days
    with pytest.raises(ValueError):
        purged_kfold_detail(DAYS, 6, label_horizon=1.5, embargo=20)


# --- shuffled k-fold ---------------------------------------------------------------------------------

def test_shuffled_covers_everything_once_and_is_reproducible():
    a = shuffled_kfold_splits(DAYS, 6, seed=19)
    b = shuffled_kfold_splits(DAYS, 6, seed=19)
    c = shuffled_kfold_splits(DAYS, 6, seed=20)
    tests = np.concatenate([te for _, te in a])
    assert np.array_equal(np.sort(tests), np.arange(len(DAYS)))
    assert all(np.array_equal(x[1], y[1]) and np.array_equal(x[0], y[0]) for x, y in zip(a, b))
    assert not all(np.array_equal(x[1], y[1]) for x, y in zip(a, c))
    for train, test in a:
        assert train.size + test.size == len(DAYS)
        assert not np.all(np.diff(test) == 1)                         # scattered, not a block


# --- the holdout guard -----------------------------------------------------------------------------

def test_assert_no_holdout_fails_with_one_holdout_day():
    s = pd.Series(1.0, index=DAYS.append(pd.DatetimeIndex([HOLDOUT_START])))
    with pytest.raises(HoldoutViolation):
        assert_no_holdout(s)
    with pytest.raises(HoldoutViolation):                             # one intraday timestamp is enough
        assert_no_holdout(pd.DatetimeIndex([HOLDOUT_START + pd.Timedelta(hours=5)]))


def test_assert_no_holdout_passes_up_to_dev_end():
    df = pd.DataFrame({"close": 1.0}, index=DAYS)
    assert DAYS.max() == DEV_END
    assert assert_no_holdout(df) is None
    assert assert_no_holdout(df, require_dev=True) is None
    assert assert_no_holdout(pd.Series([], index=pd.DatetimeIndex([], tz="UTC"), dtype=float)) is None


def test_require_dev_refuses_the_seen_block():
    seen = pd.Series(1.0, index=pd.DatetimeIndex([DEV_END, SEEN_START]))
    assert assert_no_holdout(seen) is None                            # not the holdout...
    with pytest.raises(HoldoutViolation):
        assert_no_holdout(seen, require_dev=True)                     # ...but not development either
    late_hour = pd.DatetimeIndex([DEV_END + pd.Timedelta(hours=23, minutes=59)])
    assert assert_no_holdout(late_hour, require_dev=True) is None     # still 2025-11-30


def test_assert_no_holdout_needs_utc_and_an_index():
    with pytest.raises(ValueError):
        assert_no_holdout(pd.Series(1.0, index=pd.date_range("2020-01-01", periods=3)))
    with pytest.raises(TypeError):
        assert_no_holdout([1, 2, 3])


def test_holdout_violation_is_an_assertion_error():
    assert issubclass(HoldoutViolation, AssertionError)
