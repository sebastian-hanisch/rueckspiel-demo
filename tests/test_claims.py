"""Jede Zahl der README wird hier nachgerechnet (DEMO-PLAYBOOK §4): über dieselben Auswertungsfunktionen wie in der App, mit festen Rastern.

Die Rechnung ist exakt (keine Zufallsläufe); nur die Probe benutzt den Zufallsgenerator der Demo. Bänder: halbe Einheit der letzten genannten Stelle."""

from pathlib import Path

import pytest

import rue_algorithm as A
import rue_constants as C
import rue_evaluation as ev

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")


def _pct(x):
    return round(100 * x, 2)


def test_three_presets_chance_of_r():
    expected = {(1.3, 1.3): (50.00, 49.71), (1.5, 1.1): (50.84, 50.05), (1.7, 0.9): (51.68, 50.42)}
    for (lh, lg), (no_rule, rule) in expected.items():
        r = A.make_rates(lh, lg, 0)
        assert _pct(A.tie_outcome(r, False, True).p_r) == pytest.approx(no_rule, abs=0.0051)
        assert _pct(A.tie_outcome(r, True, True).p_r) == pytest.approx(rule, abs=0.0051)
        assert A.tie_outcome(r, False, True).restmass < 1e-12
    for text in ("50,00 %, 50,84 %, 51,68 %", "49,71 %, 50,05 %, 50,42 %"):
        assert text in README


def test_three_presets_value_of_the_second_leg():
    expected = {(1.3, 1.3): (0.00, -0.58), (1.5, 1.1): (1.68, 0.09), (1.7, 0.9): (3.35, 0.83)}
    for (lh, lg), (no_rule, rule) in expected.items():
        r = A.make_rates(lh, lg, 0)
        assert 100 * ev.second_leg_value(r, False, True) == pytest.approx(no_rule, abs=0.0051)
        assert 100 * ev.second_leg_value(r, True, True) == pytest.approx(rule, abs=0.0051)
    assert "**0,00, 1,68 und 3,35 Prozentpunkte**" in README and "**−0,58, 0,09 und 0,83 Prozentpunkte**" in README
    # bei gleich starken Teams das Doppelte des Abstands von 50 %
    r = A.make_rates(1.5, 1.1, 0)
    assert ev.second_leg_value(r, False, True) == pytest.approx(2 * (A.tie_outcome(r, False, True).p_r - 0.5), abs=1e-11)


def test_the_default_value_is_below_two_percentage_points_and_the_large_ones_are_not():
    assert 100 * ev.second_leg_value(A.make_rates(1.5, 1.1, 0), False, True) < 2.0
    assert 100 * ev.second_leg_value(A.make_rates(1.7, 0.9, 0), False, True) > 3.0


def test_the_rule_lowers_the_chance_of_r_in_every_elo_row():
    rows = ev.sweep_elo(1.5, 1.1)
    drops = [100 * (r["p_et"] - r["p_rule_et"]) for r in rows]
    assert len(rows) == 7 and all(d > 0 for d in drops)
    assert drops[0] == pytest.approx(0.80, abs=0.0051) and min(drops) == pytest.approx(0.43, abs=0.0051) and max(drops) == pytest.approx(1.38, abs=0.0051)
    assert _pct(rows[0]["p_et"]) == 50.84 and _pct(rows[0]["p_rule_et"]) == 50.05
    assert "**7 von 7 Zeilen**, um 0,43 bis 1,38 Prozentpunkte" in README


def test_stage_shares_at_the_defaults():
    a = ev.analyse(ev.Settings())
    no_rule = A.tie_outcome(a.rates, False, True)
    rule = A.tie_outcome(a.rates, True, True)
    assert _pct(a.level_share) == 17.97
    assert _pct(no_rule.share("et")) == 8.97 and _pct(no_rule.share("pen")) == 9.01
    assert _pct(rule.share("away")) == 10.90 and _pct(ev.extra_time_share(rule, True)) == 7.08
    assert _pct(rule.share("et")) == 3.53 and _pct(rule.share("et_away")) == 0.57 and _pct(rule.share("pen")) == 2.98
    for text in ("**17,97 %**", "8,97", "9,01", "10,90 %", "7,08 %", "3,53 durch Tore", "0,57 durch ein Auswärtstor", "2,98 gehen"):
        assert text in README


def test_experiment_1_home_advantage():
    rows = ev.sweep_home()
    d = [(100 * r["delta_et"], 100 * r["delta_rule_et"]) for r in rows]
    assert d[0] == pytest.approx((0.0, -0.58), abs=0.0051) and d[-1] == pytest.approx((5.81, 2.31), abs=0.0051)
    be = ev.break_even_home()
    assert round(be, 2) == 1.47
    assert all(abs(r["delta_no_et"]) < 1e-11 and abs(r["delta_rule_no_et"]) < 1e-11 for r in rows)
    # unterhalb von 1,47 ist der Wert mit Regel negativ, darüber positiv (auf dem Raster der Zeilen)
    assert [r["delta_rule_et"] < 0 for r in rows] == [r["lam_home"] < be for r in rows]
    for text in ("0,00 auf **5,81 Prozentpunkte**", "−0,58 auf **2,31 Prozentpunkte**", "etwa **1,47**"):
        assert text in README


def test_experiment_2_strength_gap():
    rows = ev.sweep_elo(1.5, 1.1)
    first, last = rows[0], rows[-1]
    assert (first["elo"], last["elo"]) == (0, 300)
    assert 100 * first["delta_et"] == pytest.approx(1.68, abs=0.0051) and 100 * last["delta_et"] == pytest.approx(0.20, abs=0.0051)
    assert 100 * first["delta_rule_et"] == pytest.approx(0.09, abs=0.0051) and 100 * last["delta_rule_et"] == pytest.approx(0.03, abs=0.0051)
    for text in ("**1,68** (Elo-Abstand 0) auf **0,20 Prozentpunkte** (Elo-Abstand 300)", "von 0,09 auf 0,03"):
        assert text in README


def test_outsider_preset():
    a = ev.analyse(ev.Settings(elo=-200))
    assert _pct(a.outcome.p_r) == 8.76 and 100 * a.delta == pytest.approx(0.67, abs=0.0051)
    assert "8,76 %" in README and "0,67 Prozentpunkte" in README


def test_probe_agrees_with_the_exact_value():
    p = ev.probe(ev.Settings())
    assert p["n"] == 20000 and round(100 * p["est"], 1) == 51.0 and _pct(p["exact"]) == 50.84 and round(100 * p["se"], 2) == 0.35 and round(abs(p["z"]), 1) == 0.5
    zs = [abs(ev.probe(ev.Settings(seed=s))["z"]) for s in range(1, 6)]
    assert max(zs) < 1.4
    for text in ("20 000 gewürfelte Duelle (Zufalls-Seed 35, Voreinstellung) ergeben 51,0 %", "Standardfehler von 0,35 Prozentpunkten gegen exakt 50,84 %", "Abstand 0,5 Standardfehler", "innerhalb von 1,4 Standardfehlern"):
        assert text in README


def test_restmass():
    assert 2e-13 < A.tie_outcome(A.make_rates(1.5, 1.1, 0), False, True).restmass < 4e-13
    for lh, lg, d in ((C.LAM_HOME_MAX, C.LAM_AWAY_MAX, C.ELO_MAX), (C.LAM_HOME_MAX, C.LAM_AWAY_MAX, C.ELO_MIN), (C.LAM_HOME_MIN, C.LAM_AWAY_MIN, 0)):
        assert abs(A.tie_outcome(A.make_rates(lh, lg, d), True, True).restmass) < 1e-10
    assert "3 · 10⁻¹³ bei den Voreinstellungen" in README


def test_the_rule_without_extra_time_does_not_change_the_chance_and_the_value_is_zero():
    r = A.make_rates(1.5, 1.1, 100)
    assert A.tie_outcome(r, True, False).p_r == pytest.approx(A.tie_outcome(r, False, False).p_r, abs=1e-11)
    assert abs(ev.second_leg_value(r, True, False)) < 1e-11
    assert "bei 1,5 / 1,1 und Elo-Abstand 0 von 50,84 % auf 50,05 %, also um 0,80 Prozentpunkte" in README


def test_the_rule_lowers_the_chance_only_for_the_presets_not_in_the_whole_slider_field():
    """README: senkt bei den Voreinstellungen (Heim 1,3 bis 1,7, Summe 2,6); bei Heim-Mittel unter Auswärts-Mittel kann sie die Chance von R heben."""
    for lh, lg in ((1.3, 1.3), (1.5, 1.1), (1.7, 0.9)):
        r = A.make_rates(lh, lg, 0)
        assert A.tie_outcome(r, True, True).p_r < A.tie_outcome(r, False, True).p_r
    r = A.make_rates(1.0, 1.5, 0)
    assert A.tie_outcome(r, True, True).p_r > A.tie_outcome(r, False, True).p_r
    for text in ("senkt** sie bei den Voreinstellungen (Heim-Mittel 1,3 bis 1,7 bei Summe 2,6) die Chance von R", "kann sie die Chance von R heben"):
        assert text in README


def test_value_below_two_percentage_points_with_rule_up_to_home_mean_1_9():
    """README: „unter zwei Prozentpunkten“ gilt mit Regel bei Summe 2,6 bis Heim-Mittel 1,9; beim Preset 1,7 / 0,9 ohne Regel sind es 3,35."""
    by_home = {round(r["lam_home"], 1): 100 * r["delta_rule_et"] for r in ev.sweep_home()}
    assert max(v for k, v in by_home.items() if k <= 1.9) < 2.0 and by_home[2.0] > 2.0
    assert "mit Regel bei Summe 2,6 bis Heim-Mittel 1,9" in README and "beim Preset 1,7 / 0,9 bei 3,35" in README


def test_the_penalty_line_names_ten_percentage_points():
    """README: je 0,1 (zehn Prozentpunkte) Abweichung von 50 % um 0,1 mal den Anteil der Elfmeterschießen."""
    r = A.make_rates(1.5, 1.1, 0)
    base = A.tie_outcome(r, False, True)
    assert "je 0,1 (zehn Prozentpunkte) Abweichung von 50 % um 0,1 mal den Anteil der Elfmeterschießen" in README
    assert A.tie_outcome(r, False, True, pen_p=0.6).p_r - base.p_r == pytest.approx(0.1 * base.share("pen"))      # 0,6 statt 0,5: zehn Prozentpunkte
    assert A.tie_outcome(r, False, True, pen_p=0.501).p_r - base.p_r == pytest.approx(0.001 * base.share("pen"))   # 0,1 Prozentpunkte: nur 0,001 mal den Anteil


def test_the_weaker_home_team_case_without_extra_time_is_exactly_fifty():
    """README: für jedes Heim-/Auswärts-Verhältnis, auch Heim-Mittel kleiner als Auswärts-Mittel (gleich starke Teams, ohne Verlängerung)."""
    for lh, lg in ((0.6, 2.0), (1.0, 1.0), (2.5, 0.3)):
        for rule in (False, True):
            assert A.tie_outcome(A.make_rates(lh, lg, 0), rule, False).p_r == pytest.approx(0.5, abs=1e-11)
