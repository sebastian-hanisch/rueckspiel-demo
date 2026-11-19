"""Permalink (Begrenzen), Presets und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio)."""

import random
from dataclasses import dataclass

import streamlit as st

import rue_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    step: float | None = None   # Rastermaß des Reglers: Werte aus der Adresszeile werden darauf eingerastet


def snap(value, spec: "SettingSpec"):
    """Rastet einen Wert aus der Adresszeile auf das Raster des Reglers ein (ab dem Minimum in Schritten von step)."""
    snapped = spec.lo + round((value - spec.lo) / spec.step) * spec.step
    snapped = min(spec.hi, max(spec.lo, snapped))
    return int(round(snapped)) if spec.caster is int else round(snapped, 2)


def to_bool(value) -> bool:
    """Adresszeile: „True“/„False“ (so schreibt sync_query_params den Wert) und „1“/„0“."""
    text = str(value).strip().lower()
    if text in ("true", "1"):
        return True
    if text in ("false", "0"):
        return False
    raise ValueError(value)


SETTING_SPECS = {
    "lam_home_slider": SettingSpec("lh", float, C.DEFAULT_LAM_HOME, C.LAM_HOME_MIN, C.LAM_HOME_MAX, 0.05),
    "lam_away_slider": SettingSpec("la", float, C.DEFAULT_LAM_AWAY, C.LAM_AWAY_MIN, C.LAM_AWAY_MAX, 0.05),
    "elo_slider": SettingSpec("elo", int, C.DEFAULT_ELO, C.ELO_MIN, C.ELO_MAX, C.ELO_STEP),
    "away_rule_toggle": SettingSpec("rule", to_bool, C.DEFAULT_AWAY_RULE),
    "extra_time_toggle": SettingSpec("et", to_bool, C.DEFAULT_EXTRA_TIME),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
}
PRESET_KEYS = {"lam_home": "lam_home_slider", "lam_away": "lam_away_slider", "elo": "elo_slider", "away_rule": "away_rule_toggle",
               "extra_time": "extra_time_toggle", "seed": "seed_input"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            if spec.lo is not None:
                value = max(spec.lo, value)
            if spec.hi is not None:
                value = min(spec.hi, value)
            if spec.step is not None:
                value = snap(value, spec)
            st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        if key in C.PRESETS[name]:
            st.session_state[state_key] = C.PRESETS[name][key]


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen
    Standardwert) mit dem Session State. Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS,
    dann hebt auch seine Änderung die Markierung auf (tests/test_layout.py prüft das für jeden Regler)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
