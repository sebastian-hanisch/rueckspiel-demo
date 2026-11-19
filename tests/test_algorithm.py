"""Einheiten des Kerns gegen Handrechnung auf Mini-Duellen (DEMO-PLAYBOOK §1b): Torverteilung, Faltung, Entscheidung nach 2 x 90 Minuten,
Verlängerung, ganzes Duell, bedingte Werte; dazu der Worst-Case am Regler-Maximum."""

import math

import numpy as np
import pytest

import rue_algorithm as A
import rue_constants as C


def test_poisson_pmf_by_hand():
    p = A.poisson_pmf(1.0)
    assert p[0] == pytest.approx(math.exp(-1))
    assert p[1] == pytest.approx(math.exp(-1))
    assert p[2] == pytest.approx(math.exp(-1) / 2)
    assert 1.0 - p.sum() <= C.TAIL_EPS + 1e-15          # Restmasse höchstens TAIL_EPS


def test_poisson_pmf_with_rate_zero_is_a_point_mass():
    assert list(A.poisson_pmf(0.0)) == [1.0]


def test_poisson_pmf_rejects_negative_rates():
    with pytest.raises(ValueError):
        A.poisson_pmf(-0.1)


def test_delta_pmf():
    assert list(A.delta_pmf(2)) == [0.0, 0.0, 1.0]


def test_diff_pmf_by_hand():
    # X in {0, 1} mit 0,5 / 0,5; Y in {0, 1} mit 0,25 / 0,75: P(X-Y = -1) = 0,5 * 0,75, P(0) = 0,5 * 0,25 + 0,5 * 0,75, P(1) = 0,5 * 0,25
    values, probs = A.diff_pmf(np.array([0.5, 0.5]), np.array([0.25, 0.75]))
    assert list(values) == [-1, 0, 1]
    assert list(probs) == pytest.approx([0.375, 0.5, 0.125])


def test_strength_split_by_hand():
    assert A.strength_split(0) == (1.0, 1.0)
    s_r, s_o = A.strength_split(400)                      # 10^(0,5) und 10^(-0,5): Torverhältnis 10
    assert s_r == pytest.approx(math.sqrt(10)) and s_o == pytest.approx(1 / math.sqrt(10))
    assert s_r / s_o == pytest.approx(10.0) and s_r * s_o == pytest.approx(1.0)


def test_make_rates_by_hand():
    r = A.make_rates(1.5, 1.1, 0)
    assert (r.r_home, r.r_away, r.o_home, r.o_away) == (1.5, 1.1, 1.5, 1.1)
    r = A.make_rates(2.0, 1.0, 400)
    assert r.r_home == pytest.approx(2.0 * math.sqrt(10)) and r.o_home == pytest.approx(2.0 / math.sqrt(10))
    assert r.r_away == pytest.approx(1.0 * math.sqrt(10)) and r.o_away == pytest.approx(1.0 / math.sqrt(10))


@pytest.mark.parametrize("elo", [-300, -75, 0, 100, 300])
def test_swapped_equals_the_duel_with_negated_elo(elo):
    r = A.make_rates(1.7, 0.9, elo)
    s, n = A.swapped(r), A.make_rates(1.7, 0.9, -elo)
    assert (s.r_away, s.o_home, s.r_home, s.o_away) == pytest.approx((n.r_away, n.o_home, n.r_home, n.o_away))
    assert A.swapped(A.swapped(r)) == r


def test_no_goals_goes_to_penalties(no_goals):
    for rule in (False, True):
        for et in (False, True):
            out = A.tie_outcome(no_goals, rule, et)
            assert out.by_stage["pen"] == pytest.approx((0.5, 0.5))
            assert out.p_r == pytest.approx(0.5) and out.restmass == pytest.approx(0.0, abs=1e-15)


def test_only_home_goals_by_hand(only_home_goals):
    lam = 1.5
    q = math.exp(-lam)          # P(R trifft im Rückspiel nicht): D = 0
    qe = math.exp(-lam / 3)     # P(R trifft in der Verlängerung nicht)
    out = A.tie_outcome(only_home_goals, away_rule=False, extra_time=True)
    assert out.by_stage["90"][0] == pytest.approx(1 - q) and out.by_stage["90"][1] == 0.0
    assert out.by_stage["et"][0] == pytest.approx(q * (1 - qe))
    assert out.by_stage["pen"][0] == pytest.approx(q * qe / 2) and out.by_stage["pen"][1] == pytest.approx(q * qe / 2)
    assert out.p_r == pytest.approx((1 - q) + q * ((1 - qe) + qe / 2))
    # die Regel ändert hier nichts: O erzielt nie ein Tor, W ist immer 0
    assert A.tie_outcome(only_home_goals, True, True).p_r == pytest.approx(out.p_r)
    # ohne Verlängerung: bei D = 0 sofort das Elfmeterschießen
    assert A.tie_outcome(only_home_goals, False, False).p_r == pytest.approx((1 - q) + q / 2)


def test_only_o_away_goals_by_hand_with_and_without_the_rule(only_o_away_goals):
    lam = 1.5
    q = math.exp(-lam)
    qe = math.exp(-lam / 3)
    no_rule = A.tie_outcome(only_o_away_goals, False, True)
    assert no_rule.by_stage["90"] == pytest.approx((0.0, 1 - q))
    assert no_rule.by_stage["et"] == pytest.approx((0.0, q * (1 - qe)))      # in der Verlängerung trifft nur O
    assert no_rule.by_stage["pen"] == pytest.approx((q * qe / 2, q * qe / 2))
    rule = A.tie_outcome(only_o_away_goals, True, True)
    assert rule.by_stage["90"] == pytest.approx((0.0, 1 - q))                # D = -x12 < 0: die Gesamttore entscheiden schon, die Regel greift nur bei D = 0
    assert rule.by_stage["away"] == pytest.approx((0.0, 0.0))
    assert rule.by_stage["et"] == pytest.approx((0.0, q * (1 - qe)))         # e_R = 0 < e_O: die Tore entscheiden schon, die Regel greift nicht
    assert rule.by_stage["et_away"] == pytest.approx((0.0, 0.0))             # gleiche Verlängerungstore gibt es nur bei 0 : 0, also kein Auswärtstor von O
    assert rule.by_stage["pen"] == pytest.approx((q * qe / 2, q * qe / 2))
    assert rule.p_r == pytest.approx(no_rule.p_r)                           # hier ändert die Regel nur die Stufe, nicht den Sieger


def test_away_rule_decides_by_the_sum_over_equal_away_and_home_goals():
    # R trifft nur auswärts (Hinspiel), O nur daheim (Hinspiel), beide mit Mittel 1: D = y21 - x11, W = y21 >= 0.
    r = A.Rates(r_away=1.0, o_home=1.0, r_home=0.0, o_away=0.0)
    p = A.poisson_pmf(1.0)
    both_equal_positive = sum(p[k] ** 2 for k in range(1, len(p)))           # D = 0 und W > 0: Auswärtstore entscheiden für R
    both_zero = p[0] ** 2                                                  # D = 0 und W = 0: Verlängerung bzw. Elfmeterschießen
    s = A.decide_after_90(r, away_rule=True)
    assert s["r_away"] == pytest.approx(both_equal_positive) and s["o_away"] == 0.0 and s["level"] == pytest.approx(both_zero)
    s = A.decide_after_90(r, away_rule=False)
    assert s["r_away"] == 0.0 and s["level"] == pytest.approx(both_equal_positive + both_zero)


def test_fixed_first_leg_by_hand(no_goals):
    # Hinspiel schon 1 : 0 für O (Tore O, Tore R), danach fallen keine Tore: O kommt in der Summe weiter.
    out = A.tie_outcome(no_goals, False, True, leg1=(1, 0))
    assert out.by_stage["90"] == (0.0, 1.0)
    # 0 : 1 für R: R kommt weiter
    assert A.tie_outcome(no_goals, False, True, leg1=(0, 1)).by_stage["90"] == (1.0, 0.0)
    # 1 : 1: ohne Regel Elfmeterschießen (ohne Verlängerungstore), mit Regel entscheidet R's Auswärtstor
    assert A.tie_outcome(no_goals, False, False, leg1=(1, 1)).by_stage["pen"] == pytest.approx((0.5, 0.5))
    assert A.tie_outcome(no_goals, True, False, leg1=(1, 1)).by_stage["away"] == (1.0, 0.0)


def test_value_after_90_by_hand(only_home_goals):
    assert A.value_after_90(only_home_goals, False, True, 1, 0) == 1.0
    assert A.value_after_90(only_home_goals, False, True, -2, -2) == 0.0
    assert A.value_after_90(only_home_goals, True, True, 0, 2) == 1.0       # mit Regel: Auswärtstore von R
    assert A.value_after_90(only_home_goals, True, True, 0, -1) == 0.0
    qe = math.exp(-1.5 / 3)
    assert A.value_after_90(only_home_goals, True, True, 0, 0) == pytest.approx((1 - qe) + qe / 2)
    assert A.value_after_90(only_home_goals, False, True, 0, 5) == pytest.approx((1 - qe) + qe / 2)   # ohne Regel zählt W nicht
    assert A.value_after_90(only_home_goals, False, False, 0, 0) == 0.5


def test_value_at_level_respects_pen_p(only_home_goals):
    qe = math.exp(-1.5 / 3)
    assert A.value_at_level(only_home_goals, False, True, pen_p=0.7) == pytest.approx((1 - qe) + 0.7 * qe)
    assert A.value_at_level(only_home_goals, False, False, pen_p=0.7) == 0.7


def test_pen_p_moves_p_r_by_the_penalty_share():
    r = A.make_rates(1.5, 1.1, 50)
    base = A.tie_outcome(r, True, True)
    shifted = A.tie_outcome(r, True, True, pen_p=0.6)
    share = sum(base.by_stage["pen"])
    assert shifted.p_r - base.p_r == pytest.approx(0.1 * share)


def test_worst_case_at_the_slider_maximum_is_finite_and_complete():
    r = A.make_rates(C.LAM_HOME_MAX, C.LAM_AWAY_MAX, C.ELO_MAX)
    out = A.tie_outcome(r, True, True)
    assert abs(out.restmass) < 1e-10
    assert 0.0 <= out.p_r <= 1.0 and 0.0 <= out.p_o <= 1.0
