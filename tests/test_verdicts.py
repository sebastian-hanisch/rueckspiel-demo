"""Verdikte und Textbausteine an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Zahl im Text und jede Schwelle der Art steht hier."""

import pytest

import rue_algorithm as A
import rue_evaluation as ev
import rue_scenario as S


def _analysis(p_r, delta, level_share=0.18, extra_time=True, away_rule=False, rows=(), lam_home=1.5, lam_away=1.1):
    out = A.Outcome({"90": (p_r, 1.0 - p_r)})
    return ev.Analysis(ev.Settings(lam_home=lam_home, lam_away=lam_away, extra_time=extra_time, away_rule=away_rule), A.make_rates(lam_home, lam_away, 0), out, delta, level_share, tuple(rows))


def _row(rule, et, p_r, delta):
    return {"away_rule": rule, "extra_time": et, "p_r": p_r, "p_o": 1 - p_r, "delta": delta, "stages": {}}


def test_formatting_uses_decimal_commas_and_signs():
    assert ev.de(3.14159, 2) == "3,14" and ev.pct(0.50841) == "50,84 %" and ev.pct(0.18, 1) == "18,0 %"
    assert ev.pp(0.0168) == "+1,68 Prozentpunkte" and ev.pp(-0.0058) == "−0,58 Prozentpunkte"
    assert ev.pp(-1e-15) == "0,00 Prozentpunkte" and ev.pp(5.5e-15) == "0,00 Prozentpunkte"      # Rundungsrest ohne Vorzeichen


def test_advantage_without_extra_time_says_the_venue_is_worth_nothing():
    kind, text = ev.verdict_advantage(_analysis(0.5, 1e-14, extra_time=False))
    assert kind == "info"
    assert "null Prozentpunkte wert" in text and "50,00 %" in text and "Verlängerung" in text


def test_advantage_positive_names_value_probability_and_extra_time_share():
    kind, text = ev.verdict_advantage(_analysis(0.5084, 0.0168, level_share=0.18))
    assert kind == "success"
    assert "50,84 %" in text and "+1,68 Prozentpunkte" in text and "18,0 %" in text and "allein in der Verlängerung" in text


def test_advantage_threshold_is_half_a_percentage_point_and_inclusive_above():
    kind, text = ev.verdict_advantage(_analysis(0.502, 0.004))
    assert kind == "info" and "+0,40 Prozentpunkte" in text and "weniger als 0,5 Prozentpunkte" in text
    assert ev.verdict_advantage(_analysis(0.5025, 0.005))[0] == "success"        # genau 0,5 Prozentpunkte
    assert ev.verdict_advantage(_analysis(0.4975, -0.004))[0] == "info"


def test_advantage_negative_is_a_warning_with_the_reason():
    kind, text = ev.verdict_advantage(_analysis(0.4971, -0.0058, away_rule=True))
    assert kind == "warning" and "Nachteil von 0,58 Prozentpunkten" in text and "Auswärtstore" in text and "49,71 %" in text
    assert "−" not in text and "Heim-Mittel liegt unter" not in text        # keine Doppelnegation; Heim-Mittel 1,5 > Auswärts-Mittel 1,1


def test_advantage_negative_without_the_rule_names_the_home_mean_not_the_rule():
    kind, text = ev.verdict_advantage(_analysis(0.4838, -0.0324, away_rule=False, lam_home=0.8, lam_away=1.5))
    assert kind == "warning" and "Nachteil von 3,24 Prozentpunkten" in text and "−" not in text
    assert "Auswärtstorregel" not in text and "Heim-Mittel liegt unter dem Auswärts-Mittel" in text and "eher O hilft" in text
    both = ev.verdict_advantage(_analysis(0.47, -0.02, away_rule=True, lam_home=0.8, lam_away=1.5))[1]
    assert "Auswärtstorregel" in both and "Heim-Mittel liegt unter dem Auswärts-Mittel" in both


def test_rule_verdict_names_direction_and_both_values():
    rows = [_row(False, True, 0.5084, 0.0168), _row(True, True, 0.5005, 0.0009)]
    kind, text = ev.verdict_rule(_analysis(0.5084, 0.0168, rows=rows))
    assert kind == "info"
    assert "senkt die Chance von R um 0,79 Prozentpunkte" in text and "ohne Regel 50,84 %" in text and "mit Regel 50,05 %" in text
    assert "von +1,68 Prozentpunkte auf +0,09 Prozentpunkte" in text


def test_rule_verdict_raises_and_unchanged_cases():
    up = ev.verdict_rule(_analysis(0.5, 0.0, rows=[_row(False, True, 0.5, 0.0), _row(True, True, 0.51, 0.0)]))[1]
    assert "hebt die Chance von R um 1,00 Prozentpunkte" in up
    same = ev.verdict_rule(_analysis(0.5, 0.0, rows=[_row(False, True, 0.5, 0.0), _row(True, True, 0.5 + 1e-5, 0.0)]))[1]
    assert "ändert nicht die Chance von R (" in same and "um " not in same.split("(")[0]


def test_rule_verdict_reads_the_row_of_the_chosen_extra_time_setting():
    rows = [_row(False, False, 0.5, 0.0), _row(True, False, 0.5, 0.0), _row(False, True, 0.5084, 0.0168), _row(True, True, 0.5005, 0.0009)]
    text_off = ev.verdict_rule(_analysis(0.5, 0.0, extra_time=False, rows=rows))[1]
    assert "ändert nicht" in text_off and "50,00 %" in text_off


def test_sweep_home_verdict_names_ends_break_even_and_the_zero_count():
    rows = [
        {"lam_home": 1.3, "lam_away": 1.3, "delta_et": 0.0, "delta_rule_et": -0.0058, "delta_no_et": 0.0, "delta_rule_no_et": 0.0},
        {"lam_home": 1.7, "lam_away": 0.9, "delta_et": 0.0335, "delta_rule_et": 0.0083, "delta_no_et": 0.0, "delta_rule_no_et": 0.0},
        {"lam_home": 2.0, "lam_away": 0.6, "delta_et": 0.0581, "delta_rule_et": 0.0231, "delta_no_et": 1e-14, "delta_rule_no_et": 0.001},
    ]
    kind, text = ev.verdict_sweep_home(rows, 1.4712)
    assert kind == "info"
    assert "Heim-Mittel 1,3 gegen 2,0 (Auswärts 1,3 gegen 0,6)" in text
    assert "von 0,00 Prozentpunkte auf +5,81 Prozentpunkte" in text and "von −0,58 Prozentpunkte auf +2,31 Prozentpunkte" in text
    assert "bei einem Heim-Mittel von etwa 1,47 das Vorzeichen" in text and "in 2 von 3 Zeilen null" in text      # die dritte Zeile hat mit Regel 0,1 Prozentpunkte
    assert "Vorzeichen" not in ev.verdict_sweep_home(rows, None)[1]


def test_sweep_elo_verdict_counts_rows_where_the_rule_lowers_the_chance():
    rows = [
        {"elo": 0, "p_et": 0.5084, "p_rule_et": 0.5005, "delta_et": 0.0168, "delta_rule_et": 0.0009},
        {"elo": 100, "p_et": 0.7589, "p_rule_et": 0.7451, "delta_et": 0.0135, "delta_rule_et": 0.0009},
        {"elo": 300, "p_et": 0.9832, "p_rule_et": 0.9900, "delta_et": 0.0020, "delta_rule_et": 0.0003},
    ]
    kind, text = ev.verdict_sweep_elo(rows)
    assert kind == "info"
    assert "Von Elo-Abstand 0 auf 300" in text and "von +1,68 Prozentpunkte auf +0,20 Prozentpunkte" in text and "von +0,09 Prozentpunkte auf +0,03 Prozentpunkte" in text
    assert "in 2 von 3 Zeilen" in text


def test_probe_verdict_threshold_is_three_standard_errors_inclusive():
    base = {"n": 20000, "est": 0.51, "se": 0.0035, "exact": 0.5084}
    kind, text = ev.verdict_probe({**base, "z": 3.0})
    assert kind == "success" and "20000 gewürfelte Duelle" in text and "51,00 %" in text and "50,84 %" in text and "innerhalb von drei Standardfehlern" in text
    kind, text = ev.verdict_probe({**base, "z": -3.01})
    assert kind == "warning" and "außerhalb von drei Standardfehlern" in text and "3,0 Standardfehler" in text


def test_decision_text_names_winner_and_stage():
    t = S.Tie(1, 1, 1, 1, 0, 0, True, "pen", "R")
    assert "R (Gastgeber des Rückspiels) kommt weiter" in ev.decision_text(t) and "im Elfmeterschießen" in ev.decision_text(t)
    t = S.Tie(2, 0, 0, 0, None, None, None, "90", "O")
    assert "O (Gastgeber des Hinspiels)" in ev.decision_text(t) and "durch die Gesamttore" in ev.decision_text(t)
    t = S.Tie(1, 1, 1, 1, 1, 1, False, "et_away", "O")
    assert "durch ein Auswärtstor von O" in ev.decision_text(t)


def test_stage_path_for_a_tie_decided_after_90_minutes():
    s = ev.Settings()
    tie = S.Tie(leg1_o=1, leg1_r=1, leg2_r=2, leg2_o=1, et_r=None, et_o=None, penalties_r=None, stage="90", winner="R")
    path = ev.stage_path(s, tie)
    assert [p["stage"] for p in path] == ["Vor dem Hinspiel", "Nach dem Hinspiel (bei O)", "Nach dem Rückspiel (bei R)"]
    assert path[1]["result"] == "O 1 : 1 R" and path[2]["result"] == "R 2 : 1 O, insgesamt R 3 : 2 O"
    assert path[2]["p"] == 1.0 and path[0]["p"] == pytest.approx(A.tie_outcome(ev.rates_of(s), False, True).p_r)


def test_stage_path_through_extra_time_and_penalties():
    s = ev.Settings(away_rule=False)
    tie = S.Tie(leg1_o=1, leg1_r=1, leg2_r=1, leg2_o=1, et_r=0, et_o=0, penalties_r=False, stage="pen", winner="O")
    path = ev.stage_path(s, tie)
    assert [p["stage"] for p in path][-2:] == ["Nach der Verlängerung (bei R)", "Nach dem Elfmeterschießen"]
    assert path[2]["p"] == pytest.approx(A.value_at_level(ev.rates_of(s), False, True))     # nach 2 × 90 Minuten noch alles offen
    assert path[3]["p"] == 0.5 and path[3]["result"] == "R 0 : 0 O" and path[4]["p"] == 0.0 and path[4]["result"] == "O gewinnt"


def test_stage_path_extra_time_decides():
    tie = S.Tie(leg1_o=0, leg1_r=0, leg2_r=0, leg2_o=0, et_r=1, et_o=0, penalties_r=None, stage="et", winner="R")
    path = ev.stage_path(ev.Settings(away_rule=False), tie)
    assert path[-1]["stage"] == "Nach der Verlängerung (bei R)" and path[-1]["p"] == 1.0
    tie_o = S.Tie(leg1_o=0, leg1_r=0, leg2_r=0, leg2_o=0, et_r=0, et_o=1, penalties_r=None, stage="et", winner="O")
    assert ev.stage_path(ev.Settings(away_rule=False), tie_o)[-1]["p"] == 0.0
