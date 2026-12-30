"""Protocol v2.1: the team line of PF9 and the open door (section 14). Numbers written by hand: no data."""
from dataclasses import replace

import pytest

from src import basket_grade as bg
from src import doors

NAN = float("nan")
# Every number at its exact limit for the open door
EDGE = bg.Measured(change_months=30, years=10.0, dsr=0.50, percentile=95.0, sharpe_x2=1e-9, mean_without_best_year=1e-9,
                   sharpe_rule=0.4 + 1e-9, sharpe_basket=0.4, sharpe_rule_later=0.1, sharpe_basket_later=0.9,
                   bootstrap_share=0.0, mixed=None)
GOOD = replace(EDGE, dsr=0.80, sharpe_rule_later=0.9, sharpe_basket_later=0.1)


def test_the_exact_limits_are_enough_and_the_later_window_is_not_asked():
    d = doors.open_door(EDGE, n_trials=26, team=False)
    assert d.fit and all(d.conditions.values()) and len(d.conditions) == 7
    assert d.text == "fit for practice (DSR ≤ 0.500, N = 26); not a label"
    assert bg.label_and_verdict(EDGE, n_trials=26).label == "nothing"        # the label does not change


@pytest.mark.parametrize("change", [
    {"change_months": 29}, {"years": 9.99}, {"dsr": 0.4999}, {"dsr": NAN}, {"percentile": 94.99}, {"percentile": NAN},
    {"sharpe_x2": 0.0}, {"sharpe_x2": NAN}, {"mean_without_best_year": 0.0}, {"mean_without_best_year": NAN},
    {"sharpe_rule": 0.4}, {"sharpe_basket": NAN}])
def test_each_broken_condition_closes_the_door(change):
    d = doors.open_door(replace(EDGE, **change), n_trials=30, team=True)
    assert not d.fit and d.text.startswith("not fit for practice") and list(d.conditions.values()).count(False) == 1


def test_the_door_never_uses_the_words_of_a_label():
    for m in (EDGE, GOOD, replace(EDGE, dsr=NAN)):
        text = doors.open_door(m, n_trials=80, team=False).text
        assert "indications" not in text and "pass" not in text


@pytest.mark.parametrize("n, team", [(25, False), (0, False), (True, False), (26.0, False), (29, True), (26, True)])
def test_a_smaller_n_is_refused(n, team):
    with pytest.raises(ValueError, match="30" if team else "26"):
        doors.open_door(EDGE, n_trials=n, team=team)
    assert doors.open_door(EDGE, n_trials=30, team=team).fit


@pytest.mark.parametrize("percentile, alone, team", [(89.9, "nothing", "nothing"), (90.0, "indications", "nothing"),
                                                    (94.99, "indications", "nothing"), (95.0, "indications", "indications")])
def test_a_team_needs_95(percentile, alone, team):
    m = replace(GOOD, percentile=percentile)
    assert bg.label_and_verdict(m, n_trials=30).label == alone
    got = doors.team_label(m, n_trials=30)
    assert got.label == team and got.verdict == ("confirmed" if team == "indications" else "refuted")
    assert got.text == f"{team} (DSR ≤ 0.800, N = 30)" and got.indications["percentile >= 95"] == (percentile >= 95)
    assert "percentile >= 90" not in got.indications


def test_the_other_labels_of_a_team():
    best = replace(GOOD, dsr=0.96, bootstrap_share=0.96)
    assert doors.team_label(best, n_trials=30).label == "pass"
    assert doors.team_label(replace(best, percentile=92.0), n_trials=30).label == "nothing"
    assert doors.team_label(replace(best, sharpe_rule_later=0.0), n_trials=30).label == "nothing"
    short = doors.team_label(replace(best, change_months=5), n_trials=30)
    assert (short.label, short.verdict) == ("not evaluable", "inconclusive")


def test_the_percentile_of_a_card_can_only_be_stricter():
    """Amendment 5: a card may ask for more than the protocol, never for less."""
    for value, fit in ((98.9, False), (99.0, True)):
        d = doors.open_door(replace(EDGE, percentile=value), n_trials=30, team=False, percentile=99)
        assert d.fit is fit and d.conditions["percentile >= 99"] is fit and "percentile >= 95" not in d.conditions
        good = replace(EDGE, dsr=0.90, percentile=value, sharpe_rule=1.0, sharpe_basket=0.5, sharpe_rule_later=1.0, sharpe_basket_later=0.5)
        got = bg.label_and_verdict(good, n_trials=30, percentile=99)
        assert got.label == ("indications" if fit else "nothing") and got.indications["percentile >= 99"] is fit
        assert bg.label_and_verdict(good, n_trials=30).label == "indications"
    for bad in (94, 100, 99.0, True, None):
        with pytest.raises(ValueError):
            doors.open_door(EDGE, n_trials=30, team=False, percentile=bad)
    for bad in (89, 100, 99.0, True, None):
        with pytest.raises(ValueError):
            bg.label_and_verdict(EDGE, n_trials=30, percentile=bad)
