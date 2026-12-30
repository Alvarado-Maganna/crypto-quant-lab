"""Tests of ``src/basket_grade.py`` (Phase 8 M2, part 3: BK11-BK13, BK16, BK18 and BK20).

Invented prices only. The grade is compared with the study of Phase 8 M0a, with numbers worked out by hand, and with a
second version that shares no code with it (``tests/basket_jury.py``).
"""
import inspect
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

import basket_jury as jury
from basket_ledger import ledger
from src import basket as bk
from src import basket_grade as bg
from src import metrics as mt
from src import portfolio_bar as pb
from test_basket_rule import e1_size, long_market, plain, prices, sessions_of, utc

SEEDS = {"seed_pass": 11, "seed_interval": 12, "seed_range": 13}


def close_to(got, expected, rel=1e-9, absolute=1e-12):
    return abs(got - expected) <= max(rel * abs(expected), absolute)


def study_world(kind, index, only_first=False):
    """A world of the study (root 1, not its own) as inputs of the grade. The open is the close before; cash earns 0."""
    r, _ = pb.draw_world(kind, pb.world_rng(pb.WORLD_TYPES.index(kind), index, 1))
    if only_first:
        r[np.arange(len(r)) % 21 != 0] = 0
    days = sessions_of("2006-01", [21] * 239)
    closes = prices(np.vstack([np.zeros((20, 7)), r]), days, list("ABCDEFG"))
    return r, inputs(closes, pd.Series(0.0, index=days[1:]), days, "2007-02")


def inputs(closes, cash, days, first, gap=0.0):
    held = bk.trend_signal(closes, cash, days, first)
    noise = np.random.default_rng(99).normal(0, 1, held.shape) * gap
    return {"closes": closes, "opens": closes.shift(1).loc[held.index] * (1 + noise), "cash": cash, "sessions": days,
            "held": held, "weights": bk.volatility_cap(closes, cash, days, held).weights}


# =========================================================================================================
# a) The whole grade against the study, where both accounts must be the same (BK18)
# =========================================================================================================

@pytest.mark.parametrize("kind, index", [("S3", 0), ("N4", 1), ("S4", 2)])
def test_bridge_with_the_study(kind, index, monkeypatch):
    r, args = study_world(kind, index, only_first=True)
    monkeypatch.setattr(pb, "monthly_costs", lambda weights: np.zeros(len(weights)))
    study = pb.evaluate_returns(r, np.random.default_rng(77))
    got = bg.grade_basket(**args, later="2013-01", rate=0.0, n_trials=13, other_n=(), **{**SEEDS, "seed_pass": 77})
    m = got.measured
    assert (m.percentile, m.bootstrap_share, m.change_months) == (study["percentile"], study["boot_share"], study["switch_months"])
    assert m.mixed == study["mixed"] and got.undefined_shifts == study["undefined_shift_sharpes"]
    pairs = [(m.sharpe_rule, study["sharpe_s"]), (m.sharpe_basket, study["sharpe_b"]), (m.sharpe_x2, study["sharpe_s_x2"]),
             (m.dsr, study["dsr"]), (m.mean_without_best_year, study["mean_ex_best"]),
             (got.metrics["rule"]["final_balance"], 1000 * study["final_s"]),
             (got.metrics["basket"]["final_balance"], 1000 * study["final_b"]),
             (got.metrics["rule"]["max_drawdown"], -study["mdd_s"]), (got.metrics["rule"]["mean_total_weight"], study["mean_total_weight"])]
    assert all(close_to(a, b) for a, b in pairs), pairs
    assert 0 < study["boot_share"] < 1 and 0 < study["percentile"] < 100       # the comparison says something


# =========================================================================================================
# b) Known answer (BK16)
# =========================================================================================================

def known(kind, index):
    _, args = study_world(kind, index)
    return bg.grade_basket(**args, later="2013-01", rate=0.0034, n_trials=19, other_n=(21,), **SEEDS)


def test_a_rule_worse_than_its_basket_gets_nothing():
    got = known("N3", 100)
    m, risk = got.measured, got.equal_risk
    assert m.sharpe_rule < m.sharpe_basket and m.sharpe_rule_later < m.sharpe_basket_later
    assert got.metrics["rule"]["final_balance"] < got.metrics["basket"]["final_balance"]
    assert all(r.final_rule < r.final_basket for r in risk.values()) and m.mixed is False
    later = {name: got.accounts[name].returns.loc[got.later_start:] for name in ("rule", "basket")}
    assert (1 + later["rule"]).prod() < (1 + later["basket"]).prod()
    assert (got.label.label, got.label.verdict) == ("nothing", "refuted")
    assert [name for name, met in got.label.indications.items() if not met] == [
        "Sharpe above the basket, whole window", "Sharpe above the basket, later window"]
    # Without the comparison with the basket it would have been "indications"
    alone = replace(m, sharpe_basket=-np.inf, sharpe_basket_later=-np.inf)
    assert bg.label_and_verdict(alone, n_trials=19).label == "indications"


def test_a_good_rule_passes():
    got = known("S4", 1)
    assert (got.label.label, got.label.verdict) == ("pass", "confirmed")
    assert all(got.label.indications.values()) and all(got.label.passes.values())
    assert list(got.dsr_by_n) == [19, 21] and got.dsr_by_n[21] < got.dsr_by_n[19] == got.measured.dsr
    assert got.label.text == f"pass (DSR ≤ {got.measured.dsr:.3f}, N = 19)"


# =========================================================================================================
# c) The label and the verdict
# =========================================================================================================

PASS = bg.Measured(change_months=30, years=10.0, dsr=0.95, percentile=90.0, sharpe_x2=0.01, mean_without_best_year=1e-9,
                   sharpe_rule=0.8, sharpe_basket=0.5, sharpe_rule_later=0.7, sharpe_basket_later=0.6, bootstrap_share=0.95,
                   mixed=False)                                                # every threshold exactly met
INDICATIONS = replace(PASS, dsr=0.80, bootstrap_share=0.5)
BELOW = {"dsr": np.nextafter(0.80, 0), "percentile": np.nextafter(90, 0), "sharpe_x2": 0.0, "mean_without_best_year": 0.0,
         "sharpe_rule": 0.5, "sharpe_rule_later": 0.6}                         # the last two: equal to the basket


def label(m):
    got = bg.label_and_verdict(m, n_trials=19)
    return got.label, got.verdict


def test_the_exact_thresholds_are_enough():
    assert label(PASS) == ("pass", "confirmed") and label(INDICATIONS) == ("indications", "confirmed")
    assert (475 / 500 >= bg.PASS_SHARE) and 100 * np.mean(np.arange(200) < 180) >= bg.INDICATIONS_PERCENTILE


@pytest.mark.parametrize("name", BELOW)
@pytest.mark.parametrize("start", [PASS, INDICATIONS])
@pytest.mark.parametrize("undefined", [False, True])
def test_each_broken_condition_of_indications_gives_nothing(start, name, undefined):
    broken = replace(start, **{name: np.nan if undefined else BELOW[name]})
    assert label(broken) == ("nothing", "refuted")
    got = bg.label_and_verdict(broken, n_trials=19)
    assert list(got.indications.values()).count(False) == 1


@pytest.mark.parametrize("name", ["dsr", "bootstrap_share"])
def test_each_broken_condition_of_pass_gives_indications(name):
    assert label(replace(PASS, **{name: np.nextafter(0.95, 0)})) == ("indications", "confirmed")
    if name == "bootstrap_share":
        assert label(replace(PASS, **{name: np.nan})) == ("indications", "confirmed")


@pytest.mark.parametrize("start", [PASS, INDICATIONS, replace(PASS, sharpe_rule=0.1)])
@pytest.mark.parametrize("change", [{"change_months": 29}, {"years": np.nextafter(10, 0)}])
def test_too_little_data_after_the_run_is_inconclusive(start, change):
    assert label(replace(start, **change)) == ("not evaluable", "inconclusive")


def test_it_must_also_win_in_the_later_window():
    assert label(replace(PASS, sharpe_rule_later=0.59)) == ("nothing", "refuted")
    assert label(replace(PASS, sharpe_rule=0.49)) == ("nothing", "refuted")


@pytest.mark.parametrize("start", [PASS, INDICATIONS, replace(PASS, sharpe_rule=0.1)])
def test_mixed_is_shown_and_decides_nothing(start):
    results = [bg.label_and_verdict(replace(start, mixed=mixed), n_trials=19) for mixed in (False, True, None)]
    assert [r.mixed for r in results] == [False, True, None]
    assert len({(r.label, r.verdict, r.text) for r in results}) == 1


def test_the_text_says_that_the_dsr_is_an_upper_bound():
    assert bg.label_and_verdict(INDICATIONS, n_trials=19).text == "indications (DSR ≤ 0.800, N = 19)"
    assert bg.label_and_verdict(replace(PASS, dsr=np.nan), n_trials=19).text == "nothing (DSR undefined, N = 19)"


def test_a_short_count_before_the_run_is_not_graded():
    got = bg.label_not_run(bk.Count(change_months=29, years=18.0, enough=False))
    assert (got.run_status, got.label, got.verdict) == ("not run — N5 by design", "not evaluable", None)
    assert got.text == "not evaluable (not run — N5 by design)" and got.indications is got.passes is None
    with pytest.raises(ValueError, match="meets the minimums"):
        bg.label_not_run(bk.Count(change_months=30, years=18.0, enough=True))


# =========================================================================================================
# d) By hand
# =========================================================================================================

def test_alarm_by_hand():
    days = sessions_of("2010-01", [7])
    assert bg.alarm_dates(pd.Series([1000.0, 700, 650, 1000, 690, 1001, 700], index=days)) == [days[1], days[6]]
    # Measured from the peak, and not from the first 1,000 USD
    assert bg.alarm_dates(pd.Series([1000.0, 2000, 1500, 1400, 1300, 900, 2001], index=days)) == [days[3]]
    assert bg.alarm_dates(pd.Series([1000.0, 701, 900, 701, 1000, 701, 701], index=days)) == []


def test_alarm_sounds_at_exactly_30_percent():
    days = sessions_of("2010-01", [2])
    assert bg.alarm_dates(pd.Series([1000.10, 700.07], index=days)) == [days[1]]
    assert bg.alarm_dates(pd.Series([1000.10, 700.08], index=days)) == []
    # 20,000 episodes in cents, each with a higher peak: 1,000.10 and 700.07, 1,000.20 and 700.14, and so on
    tens = np.arange(10_001, 30_001)
    when = pd.date_range("1900-01-01", periods=2 * len(tens), tz="UTC")
    exact = np.column_stack([tens * 10, tens * 7]).ravel() / 100
    assert (exact[1::2] / exact[::2] - 1 > -0.30).sum() > 1000                 # rounding does hide many of them
    assert bg.alarm_dates(pd.Series(exact, index=when)) == list(when[1::2])
    a_cent_less = np.column_stack([tens * 10, tens * 7 + 1]).ravel() / 100
    assert bg.alarm_dates(pd.Series(a_cent_less, index=when)) == []


def test_the_alarm_includes_its_exact_limit(monkeypatch):
    """With 25 % and a tolerance of 2 ** -40 there is no rounding, so the limit itself can be tested."""
    assert bg.ALARM_TOLERANCE == 1e-12
    monkeypatch.setattr(bg, "ALARM_DRAWDOWN", 0.25)
    monkeypatch.setattr(bg, "ALARM_TOLERANCE", 2.0 ** -40)
    days, limit = sessions_of("2010-01", [2]), 0.75 + 2.0 ** -40
    assert bg.alarm_dates(pd.Series([1.0, limit], index=days)) == [days[1]]
    assert bg.alarm_dates(pd.Series([1.0, np.nextafter(limit, 1)], index=days)) == []


def test_range_by_hand():
    returns = np.array([0.10, 0, -0.20, -0.10])
    got = bg.drawdown_range(returns, seed=1)
    assert len(got.depths) == 1000 and got.blocks == 2
    first, second = np.isclose(got.depths, 0.28, rtol=0, atol=1e-12), np.isclose(got.depths, 0.208, rtol=0, atol=1e-12)
    assert (first | second).all() and first.any() and second.any()
    assert got.real_order == pytest.approx(0.28, rel=1e-12)
    assert got.median == np.median(got.depths) and got.p95 == pytest.approx(0.28, rel=1e-12)


def test_month_end_returns_include_the_first_month():
    days = sessions_of("2009-12", [1, 2, 2])
    balances = pd.Series([1000.0, 500, 1100, 1300, 990], index=days)
    assert bg.monthly_returns(balances, days[[1, 3]]) == pytest.approx([0.10, -0.10], rel=1e-12)


def year_example(first, second, last=5.0):
    """25 months of two sessions with an excess return of 0, except one session in month 3, one in 15 and month 25."""
    days = sessions_of("2010-01", [2] * 25)
    excess = pd.Series(0.0, index=days)
    excess.iloc[5], excess.iloc[29], excess.iloc[48:] = first, second, last
    return excess, days[::2]


@pytest.mark.parametrize("first, second, best, mean", [(0.24, 0.48, 1, 0.01), (0.48, 0.24, 0, 0.01), (0.24, 0.24, 0, 0.01)])
def test_best_year_by_hand(first, second, best, mean):
    got = bg.mean_without_best_year(*year_example(first, second))
    assert (got.best, got.blocks, got.months_left_over) == (best, 2, 1)
    assert got.mean == pytest.approx(mean, rel=1e-12)                          # 0.24 / 24 sessions


def test_the_best_year_is_the_best_compounded_one():
    """+50 % and -40 % add up to more than +5 %, and compound to less."""
    excess, months = year_example(0.5, 0.05)
    excess.iloc[6] = -0.40
    got = bg.mean_without_best_year(excess, months)
    assert got.best == 1 and got.mean == pytest.approx(0.10 / 24, rel=1e-12)


def test_best_year_needs_two_blocks():
    excess, months = year_example(0.1, 0.1)
    with pytest.raises(ValueError, match="two blocks"):
        bg.mean_without_best_year(excess.iloc[:46], months[:23])


# =========================================================================================================
# e) Against the second version: uneven months, interest, gaps and costs
# =========================================================================================================

LATER = "2009-06"


@lru_cache(maxsize=None)
def graded_twice(seed):
    """The grade and the raw material of the second version, on the same invented market. Nobody changes it."""
    closes, cash, days = long_market(seed, k=3, first="2006-01-01", last="2019-12-31")
    args = inputs(closes, cash, days, "2007-02", gap=0.01)
    got = bg.grade_basket(**args, later=LATER, rate=0.0034, n_trials=19, other_n=(1, 21), **SEEDS)
    dates, closes_, cash_ = plain(closes, cash)
    opens_ = {d.date(): row for d, row in args["opens"].to_dict("index").items()}
    weights_ = {d.date(): row for d, row in args["weights"].to_dict("index").items()}
    base_ = {d: dict.fromkeys(closes.columns, 1 / 3) for d in weights_}
    market = (dates, closes_, opens_, cash_)
    rule, fees = ledger(*market, weights_, cost=0.0034)
    return SimpleNamespace(got=got, args=args, market=market, weights=weights_, fees=fees, rule=rule, cash=cash_,
                           double=ledger(*market, weights_, cost=0.0068)[0], basket=ledger(*market, base_, cost=0.0034)[0])


@pytest.fixture(params=[22, 34])
def both(request):
    return graded_twice(request.param)


@pytest.fixture
def one():
    """One market only, for the tests that grade it again."""
    return graded_twice(34)


def test_second_version_sharpes(both):
    m, xs = both.got.measured, {n: jury.excess_of(getattr(both, n), both.cash) for n in ("rule", "double", "basket")}
    later = [d for d in both.rule if (d.year, d.month) >= (2009, 6)]
    assert both.got.later_start.date() == later[0]
    pairs = [(m.sharpe_rule, xs["rule"].values()), (m.sharpe_x2, xs["double"].values()), (m.sharpe_basket, xs["basket"].values()),
             (m.sharpe_rule_later, [xs["rule"][d] for d in later]), (m.sharpe_basket_later, [xs["basket"][d] for d in later])]
    assert all(close_to(a, jury.sharpe_of(b)) for a, b in pairs)
    mean, best = jury.without_best_year(xs["rule"])
    assert close_to(m.mean_without_best_year, mean) and both.got.year_check.best == best


def test_second_version_shifts(both):
    got, dates = both.got, both.market
    n = len(both.weights)
    assert list(got.shift_sharpes.index) == list(range(12, n - 12))            # 12, ..., T - 13
    below = 0
    for s, value in got.shift_sharpes.items():
        balances = jury.shifted_balances(*dates, both.weights, both.fees, s)
        other = jury.sharpe_of(jury.excess_of(balances, both.cash).values())
        assert close_to(value, other), s
        below += other < jury.sharpe_of(jury.excess_of(both.rule, both.cash).values())
    assert got.measured.percentile == pytest.approx(100 * below / len(got.shift_sharpes), rel=1e-12)


def test_second_version_bootstrap(both):
    rule, basket = (jury.excess_of(x, both.cash) for x in (both.rule, both.basket))
    n, rng = len(both.weights), np.random.default_rng(SEEDS["seed_pass"])
    samples = [mt.resample_indices(n, 3, rng).tolist() for _ in range(500)]
    assert len({len(m) for m in jury.months_of(rule)}) >= 5
    assert both.got.measured.bootstrap_share == jury.share_above(rule, basket, samples)


def test_the_two_markets_are_not_trivial(both):
    m, held = both.got.measured, both.args["held"]
    assert 0.1 < m.bootstrap_share < 0.9 and both.args["cash"].nunique() > 1000
    assert held.any(axis=1).any() and not held.any(axis=1).all()
    assert any(graded_twice(seed).got.alarm for seed in (22, 34))


def test_second_version_equal_risk(both):
    rule, basket = (jury.excess_of(x, both.cash) for x in (both.rule, both.basket))
    for name, days in (("whole", list(rule)), ("later", [d for d in rule if (d.year, d.month) >= (2009, 6)])):
        got, other = both.got.equal_risk[name], jury.same_risk(rule, basket, both.cash, days)
        assert got.mixed_with_cash == other[0]
        assert all(close_to(a, b) for a, b in zip((got.k, got.final_rule, got.final_basket), other[1:]))
    assert both.got.equal_risk["whole"].k != both.got.equal_risk["later"].k


def test_second_version_alarm(both):
    first_day = both.market[0][both.market[0].index(next(iter(both.rule))) - 1]
    for name, balances in (("rule", both.rule), ("basket", both.basket)):
        got = bg.alarm_dates(both.got.accounts[name].balances)
        assert [d.date() for d in got] == jury.alarms(balances, first_day)
    assert both.got.alarm == bg.alarm_dates(both.got.accounts["rule"].balances)


def test_second_version_alarm_on_wild_accounts():
    sounded = []
    for seed in range(20):
        rng = np.random.default_rng(seed)
        days = pd.date_range("2010-01-01", periods=600, tz="UTC")
        balances = pd.Series(1000 * np.cumprod(np.append(1.0, 1 + rng.normal(0.002, 0.04, 599))), index=days)
        got = bg.alarm_dates(balances)
        assert got == jury.alarms(dict(balances.iloc[1:]), days[0])
        sounded.append(len(got))
    assert max(sounded) >= 3 and len(set(sounded)) >= 3


def test_second_version_range(both):
    returns = jury.month_returns(both.rule)
    n_blocks = -(-len(returns) // 3)
    rng = np.random.default_rng(SEEDS["seed_range"])
    depths = [jury.deepest(jury.reordered(returns, rng.permutation(n_blocks).tolist())) for _ in range(1000)]
    got = both.got.drawdown_range
    assert len(returns) % 3 == 2 and got.blocks == n_blocks                    # there is a shorter block
    assert np.abs(got.depths - depths).max() <= 1e-9
    assert close_to(got.real_order, jury.deepest(returns)) and close_to(got.median, sorted(depths)[499] / 2 + sorted(depths)[500] / 2)
    assert got.p95 == pytest.approx(np.quantile(depths, 0.95), rel=1e-9) and got.median < got.p95


# =========================================================================================================
# DSR and the metrics of 3.2 and 3.3
# =========================================================================================================

def test_dsr_uses_daily_values_raw_kurtosis_and_v_b(both):
    x = both.got.accounts["rule"].excess.to_numpy()
    n, sr = len(x), x.mean() / x.std(ddof=1)
    z = (x - x.mean()) / x.std(ddof=0)
    moment = mt.moments(x)
    assert moment["raw kurtosis"] == pytest.approx((z ** 4).mean(), rel=1e-2)   # raw, not excess
    se = np.sqrt((1 - moment["skewness"] * sr + (moment["raw kurtosis"] - 1) / 4 * sr ** 2) / (n - 1))
    for trials, value in both.got.dsr_by_n.items():
        best_of_n = mt.expected_max_sharpe(trials, se ** 2)
        assert value == pytest.approx(mt._STD_NORMAL.cdf((sr - best_of_n) / se), rel=1e-9)
    assert both.got.dsr_by_n[1] == pytest.approx(mt.psr(x), rel=1e-12)


def test_metrics_against_plain_formulas(both):
    got = both.got
    for name, row in got.metrics.items():
        account = got.accounts[name]
        x, balances = account.excess.to_numpy(), account.balances.to_numpy()
        years = ((account.returns.index[-1] - account.returns.index[0]).days + 1) / 365
        assert row["final_balance"] == balances[-1]
        assert row["cagr"] == pytest.approx((balances[-1] / 1000) ** (1 / years) - 1, rel=1e-12)
        falls = 1 - balances / np.maximum.accumulate(balances)
        low = int(falls.argmax())
        peak = int(balances[:low + 1].argmax())
        assert row["max_drawdown"] == pytest.approx(falls.max(), rel=1e-12)
        assert row["max_drawdown_usd"] == pytest.approx(balances[peak] - balances[low], rel=1e-12)
        back = np.flatnonzero(balances[low:] >= balances[peak])
        dates = account.balances.index
        end = dates[low + back[0]] if back.size else dates[-1]
        text = f"{(end - dates[peak]).days} days"
        assert row["peak_to_recovery"] == (text if back.size else f"not recovered, ≥ {text}")
        assert row["recovered"] is bool(back.size)
        assert row["sharpe"] == pytest.approx(x.mean() / x.std(ddof=1) * np.sqrt(252), rel=1e-12)
        assert row["sharpe_se"] == pytest.approx(mt.sharpe_standard_error(x) * np.sqrt(252), rel=1e-12)
        assert row["ci_analytic"] == pytest.approx((row["sharpe"] - 1.96 * row["sharpe_se"], row["sharpe"] + 1.96 * row["sharpe_se"]))
        assert row["ci_bootstrap"][0] < row["sharpe"] < row["ci_bootstrap"][1]
        assert row["psr"] == mt.psr(x)
        assert row["sortino"] == pytest.approx(x.mean() / np.sqrt((np.minimum(x, 0) ** 2).mean()) * np.sqrt(252), rel=1e-12)
        assert row["calmar"] == pytest.approx(row["cagr"] / row["max_drawdown"], rel=1e-12)
        assert row["hit_rate"] == "not applicable"
    assert got.metrics["basket"]["change_months"] == got.metrics["capped_basket"]["change_months"] == 1
    assert got.metrics["rule"]["change_months"] == got.measured.change_months > 1


def test_the_bootstrap_interval_is_that_of_the_protocol(both):
    x = both.got.accounts["rule"].excess.to_numpy()
    _, low, high = mt.bootstrap_ci(x, stat=lambda v: v.mean() / v.std(ddof=1) * np.sqrt(252), n_boot=5000, level=0.95,
                                   block_len=20, seed=SEEDS["seed_interval"])
    assert both.got.metrics["rule"]["ci_bootstrap"] == pytest.approx((low, high), rel=1e-9)


def test_costs_in_dollars_and_exposure(both):
    dollars, weight, invested, sessions = 0.0, 0.0, 0, 0
    dates, closes, opens, cash = both.market
    units, money = dict.fromkeys(both.weights[next(iter(both.weights))], 0.0), 1000.0
    for month in jury.months_of(both.rule):
        first = month[0]
        value = money * (1 + cash[first]) + sum(units[f] * opens[first][f] for f in units)
        dollars += both.fees[first] * value
        left, target = value * (1 - both.fees[first]), both.weights[first]
        units = {f: left * target[f] / opens[first][f] for f in units}
        money = left * (1 - sum(target.values()))
        for day in month[1:]:
            money *= 1 + cash[day]
        weight += sum(target.values())
        sessions += len(month)
        invested += len(month) if sum(target.values()) > 0 else 0
    row = both.got.metrics["rule"]
    assert row["costs_usd"] == pytest.approx(dollars, rel=1e-9) and dollars > 0
    assert row["mean_total_weight"] == pytest.approx(weight / len(both.weights), rel=1e-12)
    assert row["sessions_invested"] == pytest.approx(invested / sessions, rel=1e-12) and row["sessions_invested"] < 1
    assert both.got.metrics["basket"]["sessions_invested"] == 1


def test_each_row_uses_the_weights_of_its_own_account(both):
    args = both.args
    always = pd.DataFrame(True, index=args["held"].index, columns=args["held"].columns)
    capped = bk.volatility_cap(args["closes"], args["cash"], args["sessions"], always).weights
    mean = {name: row["mean_total_weight"] for name, row in both.got.metrics.items()}
    assert mean["capped_basket"] == pytest.approx(capped.to_numpy().sum() / len(capped), rel=1e-12)
    assert mean["basket"] == pytest.approx(1, rel=1e-12) and mean["rule"] < mean["capped_basket"] < 0.9


def test_the_length_of_the_later_window(both):
    later = [d for d in both.rule if (d.year, d.month) >= (2009, 6)]
    assert both.got.later_years == ((later[-1] - later[0]).days + 1) / 365 < both.got.measured.years - 2


def test_the_first_peak_is_dated_at_the_close_before_the_first_purchase():
    """The account falls from the first session: its peak is the 1,000 USD of Friday the 29th, three days before."""
    days = utc("2010-01-29").append(pd.date_range("2010-02-01", periods=28, tz="UTC"))
    closes = pd.DataFrame({"A": 100 - np.arange(29.0)}, index=days)
    first = days[1:2]
    held = pd.DataFrame({"A": [True]}, index=first)
    account = bk.run_account(closes, closes.iloc[:1].set_axis(first), pd.Series(0.0, index=days[1:]), held * 1.0, days, rate=0.0)
    row = bg.metrics_row(account, held * 1.0, held, seed=1)
    assert row["peak_to_recovery"] == "not recovered, ≥ 30 days" and row["recovered"] is False


def test_mixed_compares_the_accounts_at_costs_x_1():
    """At 0.5 % the rule has the higher Sharpe ratio and ends above the basket. At costs x 2 it would end below it."""
    closes, cash, days = long_market(27, k=3, first="2006-01-01", last="2019-12-31")
    args = inputs(closes, cash, days, "2007-02", gap=0.01)
    got = bg.grade_basket(**args, later=LATER, rate=0.005, n_trials=19, other_n=(), **SEEDS)
    m, final = got.measured, {name: a.balances.iloc[-1] for name, a in got.accounts.items()}
    assert min(m.sharpe_rule, m.sharpe_x2) > m.sharpe_basket and final["rule"] > final["basket"] > final["rule_x2"]
    assert m.mixed is False


# =========================================================================================================
# What the grade was run with
# =========================================================================================================

def test_the_result_shows_what_it_was_run_with(both):
    got = both.got
    assert (got.rate, got.seed_pass, got.seed_interval, got.seed_range) == (0.0034, 11, 12, 13)
    assert (str(got.first_month), str(got.last_month)) == ("2007-02", "2019-12")
    assert got.weights_are_capped is True


def test_the_result_shows_other_values_and_weights_without_the_cap(one):
    base = one.args["held"] / 3
    got = grade(one, weights=base, rate=0.001, seed_pass=5, seed_interval=6, seed_range=7)
    assert (got.rate, got.seed_pass, got.seed_interval, got.seed_range) == (0.001, 5, 6, 7)
    assert got.weights_are_capped is False and got.accounts["rule"].balances.iloc[-1] > 0


@pytest.mark.parametrize("change, capped", [(-5e-13, True), (-2e-12, False)])
def test_one_different_weight_is_enough(one, change, capped):
    weights = one.args["weights"].copy()
    row = int(np.flatnonzero(weights.iloc[:, 1] > 0)[0])
    weights.iloc[row, 1] += change
    assert grade(one, weights=weights).weights_are_capped is capped


def test_the_graded_months_are_those_of_the_table(one):
    """A table that starts one month later is accepted, and the result says so."""
    later = {name: one.args[name].iloc[1:] for name in ("opens", "held", "weights")}
    got = grade(one, **later)
    assert (str(got.first_month), str(got.last_month)) == ("2007-03", "2019-12") and got.weights_are_capped is True


def test_the_accounts_are_the_ones_of_pf7(both):
    a, args = both.got.accounts, both.args
    assert list(a) == ["rule", "rule_x2", "basket", "capped_basket"]
    assert np.abs(a["rule_x2"].paid - 2 * a["rule"].paid).max() <= 1e-15
    always = pd.DataFrame(True, index=args["held"].index, columns=args["held"].columns)
    capped = bk.volatility_cap(args["closes"], args["cash"], args["sessions"], always).weights
    market = [args[n] for n in ("closes", "opens", "cash")]
    assert (bk.run_account(*market, capped, args["sessions"], rate=0.0034).balances == a["capped_basket"].balances).all()
    assert a["basket"].balances.iloc[-1] == pytest.approx(list(both.basket.values())[-1], rel=1e-9)


# =========================================================================================================
# f) Properties
# =========================================================================================================

def test_mixing_with_cash_does_not_change_the_sharpe(both):
    a, risk = both.got.accounts, both.got.equal_risk["whole"]
    x = a[risk.mixed_with_cash].excess
    c = both.args["cash"].loc[x.index]
    mixed = c + risk.k * (a[risk.mixed_with_cash].returns - c)
    assert bk.excess_sharpe(mixed - c) == pytest.approx(bk.excess_sharpe(x), rel=1e-9)
    other = a["basket" if risk.mixed_with_cash == "rule" else "rule"].excess
    assert (mixed - c).std() == pytest.approx(other.std(), rel=1e-9) and risk.k < 1


def shift_calls(args, monkeypatch, first_shift=12, last=13):
    """The accounts that the grade runs with a list of fractions, in order."""
    calls, real = [], bk.run_account

    def spy(closes, opens, cash, weights, sessions, **payment):
        out = real(closes, opens, cash, weights, sessions, **payment)
        if "fractions" in payment:
            calls.append((weights, payment["fractions"], out))
        return out
    monkeypatch.setattr(bk, "run_account", spy)
    monkeypatch.setattr(bg, "FIRST_SHIFT", first_shift)
    monkeypatch.setattr(bg, "LAST_SHIFT_FROM_END", last)
    got = bg.grade_basket(**args, later=LATER, rate=0.0034, n_trials=19, other_n=(), **SEEDS)
    return got, calls


def test_shift_0_is_the_original_account_and_every_shift_pays_the_same_fractions(one, monkeypatch):
    got, calls = shift_calls(one.args, monkeypatch, first_shift=0, last=1)
    rule, weights = got.accounts["rule"], one.args["weights"]
    assert len(calls) == len(weights) and list(got.shift_sharpes.index) == list(range(len(weights)))
    assert np.abs(calls[0][2].balances / rule.balances - 1).max() <= 1e-12
    for s, (table, fractions, out) in enumerate(calls):
        assert sorted(out.paid) == sorted(rule.paid)
        assert (table.iloc[s].to_numpy() == weights.iloc[0].to_numpy()).all()  # the first month is now month s
        assert fractions.iloc[s] == rule.paid.iloc[0]
    assert got.accounts["rule"].paid.nunique() > 50


def same(a, b):
    """Two grades with the same numbers."""
    return (a.label == b.label and a.measured == b.measured and a.equal_risk == b.equal_risk and a.alarm == b.alarm
            and a.metrics == b.metrics and (a.shift_sharpes == b.shift_sharpes).all()
            and (a.drawdown_range.depths == b.drawdown_range.depths).all())


def test_the_same_seeds_give_the_same_grade_and_each_seed_moves_its_own_number(one):
    def again(**changes):
        return bg.grade_basket(**one.args, later=LATER, rate=0.0034, n_trials=19, other_n=(1, 21), **{**SEEDS, **changes})
    base = one.got
    assert same(base, again())
    other = again(seed_pass=1, seed_interval=2, seed_range=3)
    assert other.measured.bootstrap_share != base.measured.bootstrap_share
    assert other.metrics["rule"]["ci_bootstrap"] != base.metrics["rule"]["ci_bootstrap"]
    assert (other.drawdown_range.depths != base.drawdown_range.depths).any()
    assert replace(other.measured, bootstrap_share=0) == replace(base.measured, bootstrap_share=0)


def test_the_grade_uses_the_percentile_of_the_card(one):
    """Amendment 5: only the condition of the percentile changes."""
    got = bg.grade_basket(**one.args, later=LATER, rate=0.0034, n_trials=19, other_n=(1, 21), **SEEDS, percentile=99)
    assert got.measured == one.got.measured and "percentile >= 90" in one.got.label.indications
    assert got.label.indications["percentile >= 99"] == (got.measured.percentile >= 99) and "percentile >= 90" not in got.label.indications
    with pytest.raises(ValueError):
        bg.grade_basket(**one.args, later=LATER, rate=0.0034, n_trials=19, other_n=(1, 21), **SEEDS, percentile=89)


def test_the_k_of_the_later_window_uses_only_that_window(one):
    """Other prices before the month that precedes the later window: its k stays, and that of the whole window moves."""
    args = dict(one.args)
    before = args["sessions"] < pd.Timestamp("2009-04-01", tz="UTC")
    wild = np.random.default_rng(3).normal(1, 0.05, (before.sum(), 3))
    args["closes"] = args["closes"].copy()
    args["closes"].loc[before] *= wild
    got = bg.grade_basket(**args, later=LATER, rate=0.0034, n_trials=19, other_n=(), **SEEDS)
    assert got.equal_risk["later"].k == pytest.approx(one.got.equal_risk["later"].k, rel=1e-9)
    assert got.equal_risk["later"].final_basket == pytest.approx(one.got.equal_risk["later"].final_basket, rel=1e-9)
    assert abs(got.equal_risk["whole"].k / one.got.equal_risk["whole"].k - 1) > 0.01


def test_equal_risk_can_mix_either_account():
    days = pd.date_range("2010-01-01", periods=4, tz="UTC")
    calm, wild = pd.Series([0.01, -0.01, 0.01, -0.01], index=days), pd.Series([0.04, -0.04, 0.04, -0.04], index=days)
    cash = pd.Series(0.001, index=days)
    a, b = bg.equal_risk(calm, wild, cash), bg.equal_risk(wild, calm, cash)
    assert (a.mixed_with_cash, b.mixed_with_cash) == ("basket", "rule") and a.k == b.k == pytest.approx(0.25)
    assert a.final_rule == b.final_basket == pytest.approx(1000 * (1.011 * 0.991) ** 2)
    assert a.final_basket == pytest.approx(a.final_rule)
    same_risk = bg.equal_risk(calm, calm, cash)
    assert same_risk.mixed_with_cash is None and same_risk.k == 1


# =========================================================================================================
# BK12: undefined Sharpe ratios
# =========================================================================================================

def test_a_rule_that_is_always_in_cash_does_not_stop_the_grade(one):
    args = dict(one.args)
    args["held"] = args["held"] & False
    args["weights"] = args["weights"] * 0.0
    got = bg.grade_basket(**args, later=LATER, rate=0.0034, n_trials=19, other_n=(), **SEEDS)
    m, row = got.measured, got.metrics["rule"]
    assert all(np.isnan(x) for x in (m.sharpe_rule, m.sharpe_rule_later, m.sharpe_x2, m.dsr, m.percentile))
    assert m.bootstrap_share == 0 and m.mixed is None and m.change_months == 0
    assert all(np.isnan(row[n]) for n in ("sharpe", "sharpe_se", "psr", "sortino", "calmar")) and np.isnan(row["ci_bootstrap"]).all()
    assert got.undefined_shifts == len(got.shift_sharpes) and row["sessions_invested"] == 0 and row["costs_usd"] == 0
    assert (got.label.label, got.label.verdict) == ("not evaluable", "inconclusive")


def test_an_undefined_shift_is_not_below_and_stays_in_the_denominator(one, monkeypatch):
    real, seen = bg._sharpe, []

    def first_shifts_undefined(x):
        seen.append(1)
        return np.nan if len(seen) <= 30 else real(x)
    monkeypatch.setattr(bg, "_sharpe", first_shifts_undefined)                 # the shifts are the first ones measured
    got = bg.grade_basket(**one.args, later=LATER, rate=0.0034, n_trials=19, other_n=(), **SEEDS)
    base = one.got
    below = (base.shift_sharpes.iloc[30:] < base.measured.sharpe_rule).sum()
    assert got.undefined_shifts == 30 and (base.shift_sharpes.iloc[:30] < base.measured.sharpe_rule).any()
    assert got.measured.percentile == pytest.approx(100 * below / len(base.shift_sharpes), rel=1e-12)


def test_a_shift_equal_to_the_rule_is_not_below(one):
    """Always the same weights and no cost: every shifted account is the original one."""
    args = dict(one.args)
    args["held"] = args["held"] | True
    args["weights"] = args["held"] / 4
    got = bg.grade_basket(**args, later=LATER, rate=0.0, n_trials=19, other_n=(), **SEEDS)
    assert (got.shift_sharpes == got.measured.sharpe_rule).all() and got.measured.percentile == 0


def test_a_sample_without_a_sharpe_ratio_counts_as_not_above():
    days = sessions_of("2010-01", [3] * 6)
    noise = pd.Series(np.tile([0.02, -0.01, 0.01], 6), index=days)
    flat = pd.Series(np.tile([1e-14, -1e-14, 0], 6), index=days)
    assert bg.bootstrap_share(noise, -noise, days[::3], 1) == 1
    assert bg.bootstrap_share(noise, flat, days[::3], 1) == 0 == bg.bootstrap_share(flat, -noise, days[::3], 1)
    assert bg.bootstrap_share(noise, noise, days[::3], 1) == 0


# =========================================================================================================
# g) The size of E1, with invented prices
# =========================================================================================================

def test_the_size_of_e1():
    closes, cash, days = e1_size()
    args = inputs(closes, cash, days, "2007-03", gap=0.002)
    got = bg.grade_basket(**args, later="2013-01", rate=0.0034, n_trials=19, other_n=(21,), **SEEDS)
    assert len(args["weights"]) == 225 and len(got.shift_sharpes) == 201
    assert (got.year_check.blocks, got.year_check.months_left_over, got.drawdown_range.blocks) == (18, 9, 75)
    assert (args["weights"].index >= got.later_start).sum() == 155 and got.later_start == utc("2013-01-02")[0]
    assert got.measured.years == bk.years_covered(got.accounts["rule"].returns.index)


# =========================================================================================================
# Refusals
# =========================================================================================================

def grade(both, **changes):
    return bg.grade_basket(**{**both.args, "later": LATER, "rate": 0.0034, "n_trials": 19, "other_n": (), **SEEDS, **changes})


def test_refuses_a_bad_later_window(one):
    for later in ("2007-02", "2006-05"):
        with pytest.raises(ValueError, match="must start after the first graded month, 2007-02"):
            grade(one, later=later)
    with pytest.raises(ValueError, match="after the last graded month"):
        grade(one, later="2020-01")
    with pytest.raises(ValueError, match="less than 10"):
        grade(one, later="2010-02")
    names = one.args["weights"].index
    graded = one.got.accounts["rule"].returns.index
    assert bg._later_position(graded, names, pd.Period("2007-03", "M")) == graded.searchsorted(names[1])


@pytest.mark.parametrize("name", list(SEEDS) + ["n_trials"])
@pytest.mark.parametrize("value", [None, 1.0, True, -1])
def test_refuses_a_bad_seed_or_n(one, name, value):
    with pytest.raises(ValueError, match=f"{name} must be a whole number"):
        grade(one, **{name: value})


def test_refuses_an_n_of_0(one):
    with pytest.raises(ValueError, match="n_trials must be"):
        grade(one, n_trials=0)
    with pytest.raises(ValueError, match="other_n must be"):
        grade(one, other_n=(21, 0))


def test_refuses_a_table_held_that_is_not_that_of_the_weights(one):
    held = one.args["held"].copy()
    held.iloc[5, 0] = not held.iloc[5, 0]
    with pytest.raises(ValueError, match="do not describe the same markets"):
        grade(one, held=held)
    with pytest.raises(ValueError, match="do not describe the same markets"):
        grade(one, held=one.args["held"][one.args["held"].columns[::-1]])


def test_seeds_and_n_have_no_default():
    parameters = inspect.signature(bg.grade_basket).parameters
    assert [name for name, p in parameters.items() if p.default is not inspect.Parameter.empty] == ["percentile"]


def test_the_thresholds_are_those_of_the_protocol():
    assert (bg.INDICATIONS_DSR, bg.INDICATIONS_PERCENTILE, bg.PASS_DSR, bg.PASS_SHARE) == (0.80, 90, 0.95, 0.95)
    assert (bg.BOOT_SAMPLES, bg.BOOT_BLOCK_MONTHS, bg.RANGE_SAMPLES, bg.RANGE_BLOCK_MONTHS) == (500, 3, 1000, 3)
    assert (bg.ALARM_DRAWDOWN, bg.LATER_MIN_YEARS, bk.MIN_YEARS, bk.MIN_CHANGE_MONTHS) == (0.30, 10, 10, 30)
