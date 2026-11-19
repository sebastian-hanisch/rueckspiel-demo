"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen; Permalink (Begrenzen, Einrasten, Schalter); Sweeps über die festen Raster."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import rue_algorithm as A
import rue_constants as C
import rue_evaluation as ev
import rue_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_slider_bounds_and_on_the_grid():
    for name, p in C.PRESETS.items():
        assert C.LAM_HOME_MIN <= p["lam_home"] <= C.LAM_HOME_MAX and C.LAM_AWAY_MIN <= p["lam_away"] <= C.LAM_AWAY_MAX, name
        assert C.ELO_MIN <= p["elo"] <= C.ELO_MAX and p["elo"] % C.ELO_STEP == 0 and 0 <= p["seed"] <= C.SEED_MAX, name
        assert abs(p["lam_home"] * 20 - round(p["lam_home"] * 20)) < 1e-9 and abs(p["lam_away"] * 20 - round(p["lam_away"] * 20)) < 1e-9     # Schrittweite 0,05
        assert isinstance(p["away_rule"], bool) and isinstance(p["extra_time"], bool)


def test_default_preset_equals_the_default_settings():
    assert ev.Settings(**C.PRESETS[next(iter(C.PRESETS))]) == ev.Settings()


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_the_presets_give_the_documented_probabilities():
    """Die drei Heim-/Auswärts-Beispiele der Kernfrage, ohne Regel 0,5000 / 0,5084 / 0,5168 (Band 5e-5) und der Fall mit Regel 0,5005."""
    def p(name):
        return ev.analyse(ev.Settings(**C.PRESETS[name])).outcome.p_r
    assert p("Gleich stark, kein Heimvorteil (1,3 / 1,3)") == pytest.approx(0.5000, abs=5e-5)
    assert p("Gleich stark, mäßiger Heimvorteil (1,5 / 1,1)") == pytest.approx(0.5084, abs=5e-5)
    assert p("Gleich stark, starker Heimvorteil (1,7 / 0,9)") == pytest.approx(0.5168, abs=5e-5)
    assert p("Mit Auswärtstorregel (1,5 / 1,1)") == pytest.approx(0.5005, abs=5e-5)
    assert p("Ohne Verlängerung (1,5 / 1,1)") == pytest.approx(0.5, abs=1e-9)
    assert p("Außenseiter hat das Rückspiel zu Hause") < 0.1


def test_snap_and_to_bool():
    spec = P.SETTING_SPECS["lam_home_slider"]
    assert P.snap(1.73, spec) == 1.75 and P.snap(9.0, spec) == C.LAM_HOME_MAX and P.snap(-1.0, spec) == C.LAM_HOME_MIN
    elo = P.SETTING_SPECS["elo_slider"]
    assert P.snap(33, elo) == 25 and P.snap(-400, elo) == C.ELO_MIN and isinstance(P.snap(33, elo), int)
    assert P.to_bool("True") is True and P.to_bool("false") is False and P.to_bool("1") is True and P.to_bool(0) is False
    with pytest.raises(ValueError):
        P.to_bool("vielleicht")


def test_permalink_sets_clamped_snapped_values_and_switches():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.query_params["lh"] = "1.73"
    at.query_params["la"] = "99"
    at.query_params["elo"] = "33"
    at.query_params["rule"] = "True"
    at.query_params["et"] = "False"
    at.query_params["seed"] = "-5"
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    s = at.session_state
    assert s["lam_home_slider"] == 1.75 and s["lam_away_slider"] == C.LAM_AWAY_MAX and s["elo_slider"] == 25
    assert s["away_rule_toggle"] is True and s["extra_time_toggle"] is False and s["seed_input"] == 0


def test_permalink_ignores_garbage_values():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.query_params["lh"] = "abc"
    at.query_params["rule"] = "maybe"
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.session_state["lam_home_slider"] == C.DEFAULT_LAM_HOME and at.session_state["away_rule_toggle"] is C.DEFAULT_AWAY_RULE


def test_sweeps_use_the_fixed_grids():
    home = ev.sweep_home()
    assert [r["lam_home"] for r in home] == list(C.SWEEP_LAM_HOME)
    assert all(r["lam_home"] + r["lam_away"] == pytest.approx(C.SWEEP_TOTAL) for r in home)
    elo = ev.sweep_elo(C.DEFAULT_LAM_HOME, C.DEFAULT_LAM_AWAY)
    assert [r["elo"] for r in elo] == list(C.SWEEP_ELO)
    for r in elo:
        assert 0.0 < r["p_rule_et"] < 1.0 and 0.0 < r["p_et"] < 1.0


def test_break_even_is_a_zero_of_the_rule_value_and_none_without_a_sign_change():
    b = ev.break_even_home()
    assert b is not None and 1.3 < b < 2.0
    assert ev.second_leg_value(A.make_rates(b, C.SWEEP_TOTAL - b, 0), True, True) == pytest.approx(0.0, abs=1e-9)
    assert ev.break_even_home(lo=1.6, hi=2.0) is None
