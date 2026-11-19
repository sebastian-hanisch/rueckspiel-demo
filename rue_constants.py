"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets.

Rechenaufwand am Regler-Maximum (DEMO-PLAYBOOK §1c): Torrate bis 2,5 · 10^(300/800) = 5,9 je 90 Minuten; die Torverteilung wird bei einem
Restmassen-Rest von höchstens TAIL_EPS abgeschnitten (rund 30 Werte), das Gitter der Auswärts- und Heim-Differenz hat dann rund 60 mal 60 Zellen:
eine Auswertung kostet Millisekunden, die Sweeps (einige Dutzend Auswertungen) bleiben unter einer Sekunde."""

LAM_HOME_MIN, LAM_HOME_MAX, DEFAULT_LAM_HOME = 0.5, 2.5, 1.5     # mittlere Tore des Gastgebers je 90 Minuten bei gleich starken Teams
LAM_AWAY_MIN, LAM_AWAY_MAX, DEFAULT_LAM_AWAY = 0.3, 2.0, 1.1     # mittlere Tore des Gastes je 90 Minuten bei gleich starken Teams
ELO_MIN, ELO_MAX, ELO_STEP, DEFAULT_ELO = -300, 300, 25, 0       # Elo-Abstand: Rückspiel-Gastgeber minus Hinspiel-Gastgeber
DEFAULT_AWAY_RULE, DEFAULT_EXTRA_TIME = False, True
SEED_MAX, DEFAULT_SEED = 999999, 35

ET_FRACTION = 1.0 / 3.0       # Verlängerung: 30 von 90 Minuten, also ein Drittel der Torrate (Annahme: gleiche Torrate je Minute)
PEN_P_HOME = 0.5              # Elfmeterschießen: Chance des Rückspiel-Gastgebers (Annahme)
ELO_DIVISOR = 800.0           # Torrate des Rückspiel-Gastgebers mal 10^(d/800), die des anderen mal 10^(-d/800): Torverhältnis 10^(d/400) (Annahme)
TAIL_EPS = 1e-13              # Rest der Poisson-Verteilung, ab dem abgeschnitten wird
MAX_K = 400                   # harte Obergrenze der Länge einer Torverteilung

# Experimente (feste Werte, unabhängig von der Seitenleiste, wo nicht anders genannt)
SWEEP_TOTAL = 2.6                                          # Experiment 1: Heim plus Auswärts, wie in den Schnellstart-Beispielen
SWEEP_LAM_HOME = (1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 2.0)  # Experiment 1: Heim-Mittel, Auswärts-Mittel = SWEEP_TOTAL minus Heim-Mittel
SWEEP_ELO = (0, 50, 100, 150, 200, 250, 300)               # Experiment 2: Elo-Abstand (Vorteil ist symmetrisch in d)
MC_N = 20000                                               # Zufallsduelle der Probe
MC_N_TEST = 40000

COLOR_R = "#2F6B65"       # Rückspiel-Gastgeber
COLOR_O = "#c9743b"       # Hinspiel-Gastgeber
COLOR_LINE = "#4c78a8"
COLOR_GREY = "rgba(150,150,150,0.8)"

STAGES = ("90", "away", "et", "et_away", "pen")
STAGE_LABEL = {
    "90": "nach 2 × 90 Minuten (Gesamttore)",
    "away": "durch Auswärtstore (nach 2 × 90 Minuten)",
    "et": "in der Verlängerung (Tore)",
    "et_away": "in der Verlängerung (Auswärtstor)",
    "pen": "im Elfmeterschießen",
}

PRESETS = {
    "Gleich stark, mäßiger Heimvorteil (1,5 / 1,1)": {"lam_home": 1.5, "lam_away": 1.1, "elo": 0, "away_rule": False, "extra_time": True, "seed": DEFAULT_SEED},
    "Gleich stark, kein Heimvorteil (1,3 / 1,3)": {"lam_home": 1.3, "lam_away": 1.3, "elo": 0, "away_rule": False, "extra_time": True, "seed": DEFAULT_SEED},
    "Gleich stark, starker Heimvorteil (1,7 / 0,9)": {"lam_home": 1.7, "lam_away": 0.9, "elo": 0, "away_rule": False, "extra_time": True, "seed": DEFAULT_SEED},
    "Mit Auswärtstorregel (1,5 / 1,1)": {"lam_home": 1.5, "lam_away": 1.1, "elo": 0, "away_rule": True, "extra_time": True, "seed": DEFAULT_SEED},
    "Ohne Verlängerung (1,5 / 1,1)": {"lam_home": 1.5, "lam_away": 1.1, "elo": 0, "away_rule": False, "extra_time": False, "seed": DEFAULT_SEED},
    "Außenseiter hat das Rückspiel zu Hause": {"lam_home": 1.5, "lam_away": 1.1, "elo": -200, "away_rule": False, "extra_time": True, "seed": DEFAULT_SEED},
}
PRESET_HELP = {
    "Gleich stark, kein Heimvorteil (1,3 / 1,3)": "Heim- und Auswärtsmittel gleich (je 1,3 Tore je 90 Minuten), Teams gleich stark, ohne Auswärtstorregel, mit Verlängerung: der Ausgangsfall ohne jeden Ortseffekt.",
    "Gleich stark, mäßiger Heimvorteil (1,5 / 1,1)": "Gleich starke Teams, Heim 1,5 und Auswärts 1,1 Tore je 90 Minuten (Annahme), ohne Auswärtstorregel, mit Verlängerung. Die Voreinstellung.",
    "Gleich stark, starker Heimvorteil (1,7 / 0,9)": "Gleich starke Teams, Heim 1,7 und Auswärts 0,9 Tore je 90 Minuten (Annahme), ohne Auswärtstorregel, mit Verlängerung.",
    "Mit Auswärtstorregel (1,5 / 1,1)": "Wie die Voreinstellung, aber bei gleichem Gesamtergebnis entscheiden die Auswärtstore (frühere Regel, hier nur als Modell).",
    "Ohne Verlängerung (1,5 / 1,1)": "Wie die Voreinstellung, aber bei gleichem Gesamtergebnis folgt sofort das Elfmeterschießen.",
    "Außenseiter hat das Rückspiel zu Hause": "Der Rückspiel-Gastgeber ist um 200 Elo-Punkte schwächer als der Hinspiel-Gastgeber; Heim 1,5, Auswärts 1,1, ohne Regel, mit Verlängerung.",
}
