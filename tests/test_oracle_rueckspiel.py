"""Orakel-Test rueckspiel-demo (DEMO-PLAYBOOK §12, ORACLE-PLAYBOOK §2): das Weiterkommen im Duell gegen andere Rechenwege.

Die Demo faltet abgeschnittene Poisson-Verteilungen (numpy) und wertet ein Gitter aus (W, H) mit Masken aus. Orakel:
1. **scipy.stats.skellam:** W und H sind Skellam-verteilt; Summation Zelle für Zelle in einer Python-Schleife, Verlängerung über Skellam-Funktionen und die
   geschlossene Form exp(−f (μ1 + μ2)) für „beide treffen nie“: andere Verteilungsfunktionen, andere Summation, kein Abschneiden mit Masken.
2. **Vierfachschleife mit scipy.stats.poisson** über alle vier Torzahlen (wie die Definition des Duells), für kleine Raten.
3. **Zufallsduelle** mit dem Zufallsgenerator der Demo, Abstand in Standardfehlern.
4. **Symmetriefälle** (gleiche Teams, vertauschte Heimrechte) und der Beweis-Satz: ohne Verlängerung ist das Rückspiel-Heimrecht null wert.
Das Orakel wurde vorher an einem Handbeispiel geprüft (siehe test_algorithm.py: nur O trifft, nur R trifft)."""

import math

import numpy as np
import pytest

import rue_algorithm as A
import rue_constants as C
import rue_evaluation as ev
import rue_scenario as S

stats = pytest.importorskip("scipy.stats")


def skellam_oracle(lam_home, lam_away, elo, rule, et, n=45):
    """Alle Stufenmassen {Stufe: (R, O)} über Skellam-Verteilungen und eine Doppelschleife."""
    s_r, s_o = 10.0 ** (elo / 800.0), 10.0 ** (-elo / 800.0)
    mu_r_away, mu_o_home, mu_r_home, mu_o_away = lam_away * s_r, lam_home * s_o, lam_home * s_r, lam_away * s_o
    ks = list(range(-n, n + 1))
    pw = {k: float(stats.skellam.pmf(k, mu_r_away, mu_o_away)) for k in ks}     # W = y21 - x12
    ph = {k: float(stats.skellam.pmf(k, mu_r_home, mu_o_home)) for k in ks}     # H = y22 - x11
    st = {s: [0.0, 0.0] for s in C.STAGES}
    level = 0.0
    for w in ks:
        for h in ks:
            m = pw[w] * ph[h]
            total = w + h                     # D = W + H
            if total > 0:
                st["90"][0] += m
            elif total < 0:
                st["90"][1] += m
            elif rule and w > 0:
                st["away"][0] += m
            elif rule and w < 0:
                st["away"][1] += m
            else:
                level += m
    pen = level
    if et:
        f = C.ET_FRACTION
        a, b = f * mu_r_home, f * mu_o_away
        p_r_ahead = float(stats.skellam.sf(0, a, b))
        p_o_ahead = float(stats.skellam.cdf(-1, a, b))
        p_eq = float(stats.skellam.pmf(0, a, b))
        both_zero = math.exp(-(a + b))
        st["et"][0] += level * p_r_ahead
        st["et"][1] += level * p_o_ahead
        if rule:
            st["et_away"][1] += level * (p_eq - both_zero)
            pen = level * both_zero
        else:
            pen = level * p_eq
    st["pen"] = [pen * C.PEN_P_HOME, pen * (1 - C.PEN_P_HOME)]
    return {s: tuple(v) for s, v in st.items()}


def _random_settings(i):
    rng = np.random.default_rng(1000 + i)
    return (float(rng.uniform(0.6, 2.4)), float(rng.uniform(0.4, 1.9)), int(rng.integers(-12, 13)) * 25, bool(rng.integers(2)), bool(rng.integers(2)))


@pytest.mark.parametrize("i", range(24))
def test_stage_masses_equal_the_skellam_oracle(i):
    lh, lg, d, rule, et = _random_settings(i)
    mine = A.tie_outcome(A.make_rates(lh, lg, d), rule, et).by_stage
    ref = skellam_oracle(lh, lg, d, rule, et)
    for s in C.STAGES:
        assert mine[s] == pytest.approx(ref[s], abs=1e-9), (s, lh, lg, d, rule, et)


def test_skellam_oracle_on_the_note_values():
    """Die drei Heim-/Auswärts-Paare der Vormessung (gleich starke Teams): ohne Regel 0,5000 / 0,5084 / 0,5168, mit Regel 0,4971 / 0,5005 / 0,5042."""
    for (lh, lg), no_rule, with_rule in (((1.3, 1.3), 0.5000, 0.4971), ((1.5, 1.1), 0.5084, 0.5005), ((1.7, 0.9), 0.5168, 0.5042)):
        for rule, expected in ((False, no_rule), (True, with_rule)):
            ref = skellam_oracle(lh, lg, 0, rule, True)
            assert sum(r for r, _ in ref.values()) == pytest.approx(expected, abs=5e-5)


def _quadruple_loop(lam_home, lam_away, elo, rule, et, k=11, ke=6):
    """P(R kommt weiter) direkt aus der Definition: Summe über alle vier Torzahlen (und die zwei der Verlängerung), mit scipy.stats.poisson."""
    s_r, s_o = 10.0 ** (elo / 800.0), 10.0 ** (-elo / 800.0)
    y21 = stats.poisson.pmf(np.arange(k), lam_away * s_r)
    x11 = stats.poisson.pmf(np.arange(k), lam_home * s_o)
    y22 = stats.poisson.pmf(np.arange(k), lam_home * s_r)
    x12 = stats.poisson.pmf(np.arange(k), lam_away * s_o)
    e_r = stats.poisson.pmf(np.arange(ke), lam_home * s_r / 3)
    e_o = stats.poisson.pmf(np.arange(ke), lam_away * s_o / 3)
    total = 0.0
    for a in range(k):
        for b in range(k):
            for c in range(k):
                for d in range(k):
                    pr = y21[a] * x11[b] * y22[c] * x12[d]
                    r_goals, o_goals = a + c, b + d
                    if r_goals != o_goals:
                        total += pr * (r_goals > o_goals)
                    elif rule and a != d:
                        total += pr * (a > d)                    # Auswärtstore: R im Hinspiel (a) gegen O im Rückspiel (d)
                    elif not et:
                        total += pr * 0.5
                    else:
                        for e1 in range(ke):
                            for e2 in range(ke):
                                q = pr * e_r[e1] * e_o[e2]
                                if e1 != e2:
                                    total += q * (e1 > e2)
                                elif rule and a != d + e2:
                                    total += q * (a > d + e2)    # nach der Verlängerung: Auswärtstore von O sind d + e2
                                else:
                                    total += q * 0.5
    return total


@pytest.mark.parametrize("lh, lg, d", [(1.3, 0.9, 0), (1.2, 1.0, 50), (1.1, 1.1, -50)])
@pytest.mark.parametrize("rule, et", [(False, False), (False, True), (True, False), (True, True)])
def test_probability_equals_the_quadruple_loop(lh, lg, d, rule, et):
    mine = A.tie_outcome(A.make_rates(lh, lg, d), rule, et).p_r
    assert mine == pytest.approx(_quadruple_loop(lh, lg, d, rule, et), abs=6e-5)    # Abschneiden bei 10 bzw. 5 Toren in der Schleife


def test_monte_carlo_with_the_demo_generator_agrees_with_the_exact_value():
    n = C.MC_N_TEST
    for lh, lg, d, rule, et, seed in ((1.5, 1.1, 0, False, True, 11), (1.5, 1.1, 100, True, True, 12), (1.7, 0.9, -100, True, False, 13)):
        rates = A.make_rates(lh, lg, d)
        exact = A.tie_outcome(rates, rule, et)
        mc = S.monte_carlo(rates, rule, et, n, seed)
        se = math.sqrt(exact.p_r * (1 - exact.p_r) / n)
        assert abs(mc["R"] / n - exact.p_r) < 4 * se, (lh, lg, d, rule, et)
        for s in C.STAGES:                                        # auch die Verteilung auf die Stufen
            for who in (0, 1):
                p = exact.by_stage[s][who]
                assert abs(mc["stages"][s][who] / n - p) < 4 * math.sqrt(max(p * (1 - p), 1e-6) / n) + 1e-12, (s, who)


# --- Symmetriefälle und der Satz „ohne Verlängerung ist der Ort gleichgültig“ ---------------------------------------------------------------------

@pytest.mark.parametrize("lh, lg", [(1.3, 1.3), (1.5, 1.1), (1.7, 0.9), (0.6, 2.0), (2.5, 0.3)])
@pytest.mark.parametrize("rule", [False, True])
def test_equal_teams_without_extra_time_are_exactly_fifty_fifty(lh, lg, rule):
    """Gleich starke Teams, keine Verlängerung: (D, W) ist symmetrisch, also 0,5 für jedes Heim-/Auswärts-Verhältnis, mit und ohne Regel."""
    assert A.tie_outcome(A.make_rates(lh, lg, 0), rule, False).p_r == pytest.approx(0.5, abs=1e-11)


@pytest.mark.parametrize("lam", [0.5, 1.3, 2.5])
def test_equal_teams_without_home_advantage_and_without_rule_are_fifty_fifty_even_with_extra_time(lam):
    """Heim-Mittel = Auswärts-Mittel: die Verlängerung im Stadion von R gibt R keinen Vorteil."""
    assert A.tie_outcome(A.make_rates(lam, lam, 0), False, True).p_r == pytest.approx(0.5, abs=1e-11)


def test_with_the_rule_and_extra_time_and_no_home_advantage_r_is_worse_off():
    """Mit Regel und Verlängerung zählen Verlängerungstore von O als Auswärtstore; ohne Heimvorteil bleibt nur dieser Nachteil von R (Vormessung 0,4971)."""
    p = A.tie_outcome(A.make_rates(1.3, 1.3, 0), True, True).p_r
    assert 0.495 < p < 0.4975 and p < 0.5


@pytest.mark.parametrize("elo", [0, 50, -100, 200, -300])
@pytest.mark.parametrize("lh, lg", [(1.3, 1.3), (1.5, 1.1), (2.0, 0.6), (0.8, 1.6)])
@pytest.mark.parametrize("rule", [False, True])
def test_without_extra_time_the_venue_order_is_worth_exactly_nothing(elo, lh, lg, rule):
    """Beweis-Satz (📐-Expander): (D, W) ist im vertauschten Duell verteilt wie (−D, −W), also P_R = P_O vertauscht. Gilt auch für Außenseiter und Heim < Auswärts."""
    rates = A.make_rates(lh, lg, elo)
    assert ev.second_leg_value(rates, rule, False) == pytest.approx(0.0, abs=1e-11)


@pytest.mark.parametrize("elo", [0, 100, -200])
def test_swapped_duel_equals_the_duel_with_negated_elo_in_probability(elo):
    r = A.make_rates(1.5, 1.1, elo)
    for rule in (False, True):
        a = A.tie_outcome(A.swapped(r), rule, True)
        b = A.tie_outcome(A.make_rates(1.5, 1.1, -elo), rule, True)
        assert a.p_r == pytest.approx(b.p_r, abs=1e-12) and a.p_o == pytest.approx(b.p_o, abs=1e-12)


def test_restmass_is_tiny_over_the_whole_slider_range_and_matches_the_scipy_tail():
    """Restmassen-Test: das Abschneiden verliert höchstens 1e-10 der Masse (Regler-Ränder), und die Länge der Torverteilung deckt scipys Poisson-Ausläufer."""
    for lh, lg, d in ((C.LAM_HOME_MAX, C.LAM_AWAY_MAX, C.ELO_MAX), (C.LAM_HOME_MAX, C.LAM_AWAY_MAX, C.ELO_MIN), (C.LAM_HOME_MIN, C.LAM_AWAY_MIN, 0)):
        for rule in (False, True):
            assert abs(A.tie_outcome(A.make_rates(lh, lg, d), rule, True).restmass) < 1e-10
    for lam in (0.1, 1.0, 5.9, 7.1):
        pmf = A.poisson_pmf(lam)
        assert stats.poisson.sf(len(pmf) - 1, lam) < 2 * C.TAIL_EPS                  # Ausläufer jenseits der letzten Stufe
        assert pmf == pytest.approx(stats.poisson.pmf(np.arange(len(pmf)), lam), abs=1e-15)
