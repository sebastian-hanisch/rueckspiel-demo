"""Eigenschaftstests (ORACLE-PLAYBOOK §5.2): Aussagen, die für das Modell gelten müssen, ohne dass man das richtige Ergebnis kennt.

Jede Eigenschaft ist eine belegte Aussage über das Modell (unabhängige Poisson-Tore, Verlängerung im Stadion von R, Elfmeterschießen mit fester Chance), nicht
nur das heutige Verhalten des Codes."""

import numpy as np
import pytest

import rue_algorithm as A
import rue_constants as C
import rue_evaluation as ev
import rue_scenario as S
from rue_rng import SplitMix64

RULES = [(False, False), (False, True), (True, False), (True, True)]


@pytest.mark.parametrize("rule, et", RULES)
def test_probabilities_are_valid_and_sum_to_one_minus_the_restmass(rule, et):
    for i in range(20):
        rng = np.random.default_rng(i)
        r = A.make_rates(float(rng.uniform(0.5, 2.5)), float(rng.uniform(0.3, 2.0)), int(rng.integers(-12, 13)) * 25)
        out = A.tie_outcome(r, rule, et)
        assert 0.0 <= out.p_r <= 1.0 and 0.0 <= out.p_o <= 1.0
        assert all(m >= -1e-15 for pair in out.by_stage.values() for m in pair)
        assert abs(out.p_r + out.p_o - 1.0) < 1e-10 and out.restmass >= -1e-12


@pytest.mark.parametrize("rule, et", RULES)
def test_a_stronger_team_never_lowers_its_chance(rule, et):
    """Mehr Elo für R (Torraten von R rauf, die von O runter) senkt die Chance von R nie, auf dem ganzen Elo-Raster."""
    values = [A.tie_outcome(A.make_rates(1.5, 1.1, d), rule, et).p_r for d in range(C.ELO_MIN, C.ELO_MAX + 1, C.ELO_STEP)]
    assert all(b >= a - 1e-12 for a, b in zip(values, values[1:]))
    assert values[0] < 0.05 and values[-1] > 0.95


@pytest.mark.parametrize("rule, et", RULES)
def test_second_leg_value_is_symmetric_in_the_elo_gap(rule, et):
    """Δ(d) = P_R(d) + P_R(−d) − 1 (bis auf die Restmasse), also gerade in d."""
    for d in (25, 100, 300):
        assert ev.second_leg_value(A.make_rates(1.6, 1.0, d), rule, et) == pytest.approx(ev.second_leg_value(A.make_rates(1.6, 1.0, -d), rule, et), abs=1e-11)


@pytest.mark.parametrize("rule", [False, True])
def test_total_probability_over_the_first_leg(rule):
    """Gesetz der totalen Wahrscheinlichkeit: Summe über alle Hinspiel-Ergebnisse von P(Ergebnis) mal P(R weiter | Ergebnis) ist P(R weiter)."""
    r = A.make_rates(1.5, 1.1, 75)
    p_o, p_r = A.poisson_pmf(r.o_home), A.poisson_pmf(r.r_away)
    total = 0.0
    for x, px in enumerate(p_o):
        for y, py in enumerate(p_r):
            total += px * py * A.tie_outcome(r, rule, True, leg1=(x, y)).p_r
    assert total == pytest.approx(A.tie_outcome(r, rule, True).p_r, abs=1e-9)


def test_a_home_win_in_the_first_leg_helps_o_and_an_away_win_helps_r():
    r = A.make_rates(1.5, 1.1, 0)
    o_leads = A.tie_outcome(r, False, True, leg1=(2, 0)).p_r
    level = A.tie_outcome(r, False, True, leg1=(1, 1)).p_r
    r_leads = A.tie_outcome(r, False, True, leg1=(0, 2)).p_r
    assert o_leads < level < r_leads


@pytest.mark.parametrize("lh, lg", [(1.3, 0.9), (1.0, 1.0), (0.9, 1.3), (2.0, 0.6)])
def test_extra_time_value_has_the_sign_of_the_home_advantage_without_the_rule(lh, lg):
    """Ohne Regel, mit Verlängerung: der Wert des Rückspiel-Heimrechts hat das Vorzeichen von Heim-Mittel minus Auswärts-Mittel (gemessen auf dem Raster der Elo-Abstände)."""
    for d in (0, 100, -100, 250):
        v = ev.second_leg_value(A.make_rates(lh, lg, d), False, True)
        if lh > lg:
            assert v > 1e-6, (lh, lg, d)
        elif lh < lg:
            assert v < -1e-6, (lh, lg, d)
        else:
            assert abs(v) < 1e-11


def test_penalty_chance_enters_linearly():
    r = A.make_rates(1.5, 1.1, 30)
    vals = [A.tie_outcome(r, False, True, pen_p=p).p_r for p in (0.0, 0.25, 0.5, 0.75, 1.0)]
    diffs = np.diff(vals)
    assert diffs == pytest.approx([diffs[0]] * 4, abs=1e-12) and diffs[0] > 0


def test_same_seed_gives_the_same_tie_and_a_different_seed_usually_not():
    r = A.make_rates(1.5, 1.1, 0)
    a = S.simulate_tie(r, True, True, SplitMix64(5))
    b = S.simulate_tie(r, True, True, SplitMix64(5))
    assert a == b
    others = {S.simulate_tie(r, True, True, SplitMix64(s)) for s in range(6, 26)}
    assert len(others) > 1
    assert S.monte_carlo(r, False, True, 500, 3) == S.monte_carlo(r, False, True, 500, 3)


def test_a_simulated_tie_is_consistent_with_its_own_stage():
    r = A.make_rates(1.5, 1.1, 0)
    rng = SplitMix64(99)
    seen = set()
    for _ in range(3000):
        for rule, et in RULES:
            t = S.simulate_tie(r, rule, et, rng)
            seen.add(t.stage)
            if t.stage == "90":
                assert t.diff != 0 and (t.diff > 0) == (t.winner == "R")
            elif t.stage == "away":
                assert rule and t.diff == 0 and t.away_diff != 0 and (t.away_diff > 0) == (t.winner == "R")
            elif t.stage == "et":
                assert et and t.diff == 0 and t.et_r != t.et_o and (t.et_r > t.et_o) == (t.winner == "R")
            elif t.stage == "et_away":
                assert rule and et and t.et_r == t.et_o > 0 and t.winner == "O"
            else:
                assert t.diff == 0 and t.penalties_r is not None and (t.winner == "R") == t.penalties_r
    assert seen == set(C.STAGES)          # jede Stufe kommt vor (Zweigtest: keine tote Stufe)


def test_every_rule_changes_the_result_on_at_least_one_instance():
    """Zweigtest: jede Variante weicht auf mindestens einer Instanz von der Nachbarvariante ab (keine tote Einstellung)."""
    r = A.make_rates(1.5, 1.1, 0)
    assert A.tie_outcome(r, False, False).p_r != pytest.approx(A.tie_outcome(r, False, True).p_r, abs=1e-6)      # Verlängerung
    assert A.tie_outcome(r, False, True).p_r != pytest.approx(A.tie_outcome(r, True, True).p_r, abs=1e-6)        # Auswärtstorregel
    assert A.tie_outcome(r, False, False).by_stage != A.tie_outcome(r, True, False).by_stage                    # Regel ohne Verlängerung: andere Stufen


@pytest.mark.parametrize("i", range(12))
def test_without_extra_time_the_away_goals_rule_does_not_change_the_chance(i):
    """Ohne Verlängerung ist P(D = 0, W = w) = P(D = 0, W = −w) für jedes w (die Skellam-Faktoren (s_R/s_O)^(w/2) von W und H kürzen sich, 📐-Expander):
    die Regel ändert nur die Stufe der Entscheidung, nicht ihren Sieger, auch bei ungleich starken Teams und Heim-Mittel kleiner als Auswärts-Mittel."""
    rng = np.random.default_rng(500 + i)
    r = A.make_rates(float(rng.uniform(0.5, 2.5)), float(rng.uniform(0.3, 2.0)), int(rng.integers(-12, 13)) * 25)
    off, on = A.tie_outcome(r, False, False), A.tie_outcome(r, True, False)
    assert on.p_r == pytest.approx(off.p_r, abs=1e-11)
    assert on.share("away") > 0.0 and off.share("away") == 0.0      # aber die Entscheidung fällt in anderen Stufen
    assert on.by_stage["away"][0] == pytest.approx(on.by_stage["away"][1], abs=1e-11)     # und für beide Teams gleich oft durch Auswärtstore
