"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: laedt app.py mit den
Standardeinstellungen, klickt jeden Preset-Button und faehrt jeden Slider an seine Grenzen und prueft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere
st.plotly_chart-Aufrufe ohne eindeutiges key= koennen zufaellig identischen Inhalt rendern und kollidieren)
und `StreamlitAPIException` bei Slidern mit berechneten Grenzen (min == max)."""

import os

from streamlit.testing.v1 import AppTest

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    _fresh_app()


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_every_slider_at_its_min_and_max_does_not_raise():
    labels = [s.label for s in _fresh_app().slider]
    assert labels, "keine Slider gefunden"
    for index, label in enumerate(labels):
        for edge in ("min", "max"):
            at = _fresh_app()
            slider = at.slider[index]
            value = slider.min if edge == "min" else slider.max
            if isinstance(slider.value, int):
                value = int(value)
            slider.set_value(value).run(timeout=TIMEOUT)
            assert not at.exception, (label, edge, [str(e) for e in at.exception])


# --- Erweiterung für diese Demo ---------------------------------------------------------------------------------------------------------------------

import pytest  # noqa: E402

import rue_constants as C  # noqa: E402
import rue_evaluation as ev  # noqa: E402

KEYS = ("lam_home_slider", "lam_away_slider", "elo_slider", "away_rule_toggle", "extra_time_toggle", "seed_input")


def _metrics(at):
    return {m.label: m.value for m in at.metric}


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_every_preset_runs_and_shows_the_exact_result_for_its_settings(name):
    at = _fresh_app()
    at.sidebar.button(key=f"preset_{name}").click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    a = ev.analyse(ev.Settings(**C.PRESETS[name]))
    m = _metrics(at)
    assert m["R kommt weiter (Gastgeber des Rückspiels)"] == ev.pct(a.outcome.p_r)
    assert m["Wert des Rückspiel-Heimrechts"] == ev.pp(a.delta)


def test_the_app_passes_every_slider_to_the_right_setting():
    """Schlüsselwörter statt Reihenfolge (feedback_settings_dataclass_keyword_args): jeder Regler wirkt auf seine Größe."""
    at = _fresh_app()
    at.sidebar.slider(key="lam_home_slider").set_value(2.0)
    at.sidebar.slider(key="lam_away_slider").set_value(0.6)
    at.sidebar.slider(key="elo_slider").set_value(-100)
    at.sidebar.toggle(key="away_rule_toggle").set_value(True)
    at.sidebar.toggle(key="extra_time_toggle").set_value(False)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    a = ev.analyse(ev.Settings(lam_home=2.0, lam_away=0.6, elo=-100, away_rule=True, extra_time=False))
    assert _metrics(at)["R kommt weiter (Gastgeber des Rückspiels)"] == ev.pct(a.outcome.p_r)
    assert _metrics(at)["Verlängerung bzw. Elfmeterschießen nötig"] == ev.pct(a.level_share, 1)


@pytest.mark.parametrize("key", ["away_rule_toggle", "extra_time_toggle"])
def test_each_switch_in_both_positions_does_not_raise(key):
    for value in (True, False):
        at = _fresh_app()
        at.sidebar.toggle(key=key).set_value(value).run(timeout=TIMEOUT)
        assert not at.exception, (key, value, [str(e) for e in at.exception])


def test_seed_at_both_bounds_and_all_minima_and_all_maxima():
    lo, hi = {}, {}
    for key in ("lam_home_slider", "lam_away_slider", "elo_slider"):
        lo[key], hi[key] = None, None
    for corner in ("min", "max"):
        at = _fresh_app()
        for key, (a, b) in {"lam_home_slider": (C.LAM_HOME_MIN, C.LAM_HOME_MAX), "lam_away_slider": (C.LAM_AWAY_MIN, C.LAM_AWAY_MAX), "elo_slider": (C.ELO_MIN, C.ELO_MAX)}.items():
            at.sidebar.slider(key=key).set_value(a if corner == "min" else b)
        at.sidebar.number_input(key="seed_input").set_value(0 if corner == "min" else C.SEED_MAX)
        at.sidebar.toggle(key="away_rule_toggle").set_value(corner == "max")
        at.run(timeout=TIMEOUT)
        assert not at.exception, (corner, [str(e) for e in at.exception])


def test_the_probe_button_shows_a_verdict_and_it_vanishes_after_a_change():
    at = _fresh_app()
    assert not [s for s in at.success if "gewürfelte Duelle" in s.value]
    next(b for b in at.button if b.key == "probe_button").click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    shown = [s for s in list(at.success) + list(at.warning) if "gewürfelte Duelle" in s.value]
    assert len(shown) == 1 and f"{C.MC_N} gewürfelte Duelle" in shown[0].value
    at.sidebar.slider(key="elo_slider").set_value(50).run(timeout=TIMEOUT)
    assert not [s for s in list(at.success) + list(at.warning) if "gewürfelte Duelle" in s.value]


def test_page_has_the_sections_and_the_comparison_table():
    at = _fresh_app()
    headers = " ".join(m.value for m in at.markdown)
    for text in ("🧭 Ein Duell Schritt für Schritt", "🎯 Ergebnis (exakt)", "❓ Kernfrage", "🚧 Wo die Annahmen enden"):
        assert text in headers, text
    labels = [e.label for e in at.expander]
    assert "📐 Mathematische Formulierung" in labels and "⚠️ Annahmen, Grenzen und bekannte Probleme" in labels
    assert any(sub.value.startswith("🔬 Experiment 1") for sub in at.subheader) and any(sub.value.startswith("🔬 Experiment 2") for sub in at.subheader)
    assert len(at.dataframe) >= 4      # Elo-Umrechnung, Beispielpfad, Vergleichstabelle, Experiment-2-Tabelle
