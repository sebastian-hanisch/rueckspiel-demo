"""Hin- und Rückspiel: wie viel Vorteil hat der Gastgeber des Rückspiels? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Zwei Mannschaften spielen Hin- und Rückspiel. Die Demo rechnet exakt (Faltung der Poisson-Verteilungen), mit welcher Wahrscheinlichkeit der Gastgeber des Rückspiels
weiterkommt, wie sich eine Auswärtstorregel und die Verlängerung auswirken, und würfelt ein Duell Schritt für Schritt aus. Alles ist ein Modell mit Annahmen.

Lauffähig mit: streamlit run app.py
"""

import pandas as pd
import streamlit as st

import rue_algorithm as A
import rue_constants as C
import rue_evaluation as ev
from rue_layout import dunkles_design, kopf_css
from rue_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from rue_visualization import build_sweep_elo, build_sweep_home, build_stage_path, build_stages

st.set_page_config(page_title="Hin- und Rückspiel – Sebastian Hanisch", layout="wide")

de = ev.de
pct = ev.pct


@st.cache_data(show_spinner=False)
def _analysis(settings):
    return ev.analyse(settings)


@st.cache_data(show_spinner=False)
def _sweep_home():
    return ev.sweep_home(), ev.break_even_home()


@st.cache_data(show_spinner=False)
def _sweep_elo(lam_home, lam_away):
    return ev.sweep_elo(lam_home, lam_away)


@st.cache_data(show_spinner=False)
def _probe(settings):
    return ev.probe(settings)


def _show(verdict):
    kind, text = verdict
    getattr(st, kind)(text)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in rue_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("⚽ Hin- und Rückspiel: wie viel Vorteil hat der Gastgeber des Rückspiels?")
st.markdown(
    """
**Zwei Mannschaften spielen Hin- und Rückspiel, und eine hat das Rückspiel zu Hause.** Hat sie dadurch einen Vorteil, und was ändern eine **Auswärtstorregel** (in manchen Wettbewerben früher üblich) und die **Verlängerung**?
Die Demo rechnet das **exakt**: unabhängige Poisson-Tore, die Torverteilungen werden gefaltet, nichts wird ausgewürfelt (die gewürfelten Duelle sind nur Beispiel und Gegenprobe). Das Ergebnis ist ein **kleiner, ehrlicher Befund**:
die Unterschiede sind bei der Voreinstellung klein, und sie entstehen in diesem Modell (Elfmeterschießen 50 : 50) nur in der Verlängerung, nicht in Hin- und Rückspiel selbst. **Alle Zahlen gelten für dieses Modell mit seinen Annahmen (Heim- und Auswärtsmittel, Elo-Umrechnung, Elfmeterschießen 50 : 50), nicht für echte Wettbewerbe.**
Abgrenzung: [`tore-remis-demo`](https://sebastianhanisch-tore-remis-demo.streamlit.app/) schätzt einen Heimvorteil aus Ergebnissen (kein Zweispiel-Duell), [`bracket-seeding-demo`](https://sebastianhanisch-bracket-seeding-demo.streamlit.app/) setzt K.-o.-Bäume mit einer Partie je Runde.

Weiter unten: das Beispielduell **🧭 Schritt für Schritt**, das **🎯 Ergebnis**, die **❓ Kernfrage** mit der Vergleichstabelle der Regeln, zwei Experimente (**🔬 Heimvorteil**, **🔬 Stärkeunterschied**), die **🎲 Probe mit gewürfelten Duellen**, **🚧 Wo die Annahmen enden**,
der Expander **⚠️ Annahmen, Grenzen und bekannte Probleme** und der Expander **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/rueckspiel-zuhause-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Bei Hin- und Rückspiel treffen zwei Mannschaften zweimal aufeinander, und die Tore werden zusammengezählt. Die Frage ist, ob die Mannschaft, die das zweite Spiel zu Hause hat, dadurch öfter weiterkommt. Die Demo rechnet das mit einem einfachen Modell aus: Tore fallen zufällig, zu Hause etwas häufiger. Die beiden Spiele selbst machen darin keinen Unterschied, weil jede Mannschaft eines davon zu Hause hat und die Reihenfolge die Tore nicht beeinflusst. Der Unterschied entsteht erst in der Verlängerung, die im Stadion der Mannschaft mit dem Rückspiel stattfindet. Eine Regel, nach der bei Gleichstand die Tore im fremden Stadion zählen, kann den Vorteil verkleinern und sogar umkehren. Alles ist ein Modell mit Annahmen, keine Messung an echten Spielen.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/rueckspiel-zuhause-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert ein Duell mit Hin- und Rückspiel", expanded=True):
    st.markdown(
        r"""
Die Mannschaft **R** hat das **Rückspiel** zu Hause, die Mannschaft **O** das **Hinspiel**. Die Tore jedes der beiden Spiele sind unabhängig Poisson-verteilt; wer zu Hause spielt, hat ein höheres Mittel.

1. **Hinspiel** bei O und **Rückspiel** bei R, je 90 Minuten. Es zählt die **Summe der Tore** beider Spiele.
2. Ist die Summe gleich, entscheidet mit eingeschalteter **Auswärtstorregel** zuerst, wer mehr Tore **auswärts** geschossen hat (R im Hinspiel gegen O im Rückspiel).
3. Ist dann noch alles gleich, folgt mit eingeschalteter **Verlängerung** eine halbe Stunde im Stadion von R, sonst sofort das **Elfmeterschießen**, das hier 50 : 50 ausgeht.
4. **Wert des Rückspiel-Heimrechts:** wie viel größer die Chance von R weiterzukommen ist, wenn R das Rückspiel zu Hause hat, als wenn R das Hinspiel zu Hause hätte (in Prozentpunkten).

| Begriff | Was er hier bedeutet |
|---|---|
| **Heim-Mittel, Auswärts-Mittel** | Mittlere Tore je 90 Minuten, die ein Team als Gastgeber bzw. als Gast erzielt, wenn beide Teams gleich stark sind. Das Verhältnis der beiden ist die Annahme „Heimvorteil“. |
| **Poisson-Tore** | Die Torzahl eines Teams in einem Spiel ist Poisson-verteilt, unabhängig von den anderen Torzahlen und nicht vom Spielstand abhängig: das einfachste gängige Torzahlmodell. |
| **Elo-Abstand d** | Rückspiel-Gastgeber minus anderer. **Annahme, keine Messung:** das Torverhältnis ist 10^(d/400); die Torrate von R wird mit 10^(d/800), die von O mit 10^(−d/800) multipliziert. |
| **Auswärtstorregel (Modell)** | Bei gleicher Gesamtsumme kommt weiter, wer mehr Auswärtstore hat; in der Verlängerung gelten die Tore von O im Stadion von R als Auswärtstore. Wie eine solche Regel in einem echten Wettbewerb gefasst war, ist hier nicht geprüft. |
| **Verlängerung** | 30 Minuten im Stadion von R mit einem Drittel der Torrate eines 90-Minuten-Spiels (Annahme: gleiche Torrate je Minute, Heimvorteil unverändert). |
| **Elfmeterschießen** | Beide Teams gewinnen es mit 50 % (Annahme). |
| **Faltung** | Die Verteilung einer Summe oder Differenz unabhängiger Torzahlen: man multipliziert und addiert die Einzelwahrscheinlichkeiten, statt zu würfeln. |
        """
    )
    d_rows = []
    for d in (0, 100, 200, 300):
        s_r, s_o = A.strength_split(d)
        d_rows.append({"Elo-Abstand d": d, "Torverhältnis 10^(d/400)": round(10 ** (d / 400), 2), "Faktor der Torrate von R": round(s_r, 3), "Faktor der Torrate von O": round(s_o, 3)})
    st.caption("Die Umrechnung Elo-Abstand → Torraten, gerechnet:")
    st.dataframe(pd.DataFrame(d_rows), hide_index=True, width="content")

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Tore (Annahme)**")
    lam_home = st.slider("Heim-Mittel (Tore je 90 Minuten, gleich starke Teams)", *bounds("lam_home_slider"), step=0.05, key="lam_home_slider",
                         help="Mittlere Tore des Gastgebers in 90 Minuten, wenn beide Teams gleich stark sind.")
    lam_away = st.slider("Auswärts-Mittel (Tore je 90 Minuten, gleich starke Teams)", *bounds("lam_away_slider"), step=0.05, key="lam_away_slider",
                         help="Mittlere Tore des Gastes in 90 Minuten, wenn beide Teams gleich stark sind. Heim größer als Auswärts heißt Heimvorteil.")
    elo = st.slider("Elo-Abstand d (Rückspiel-Gastgeber minus anderer)", *bounds("elo_slider"), step=C.ELO_STEP, key="elo_slider",
                    help="Annahme: Torverhältnis 10^(d/400). Positiv: der Gastgeber des Rückspiels ist der Stärkere.")
    st.markdown("**Regeln**")
    away_rule = st.toggle("Auswärtstorregel", key="away_rule_toggle", help="Bei gleicher Gesamtsumme zählen die Auswärtstore (Modell, siehe „So funktioniert ein Duell“).")
    extra_time = st.toggle("Verlängerung", key="extra_time_toggle", help="Bei gleichem Stand folgen 30 Minuten im Stadion des Rückspiel-Gastgebers; aus: sofort Elfmeterschießen.")
    st.markdown("**Beispielduell**")
    seed = st.number_input("Zufalls-Seed des Beispielduells", *bounds("seed_input"), key="seed_input", step=1, help="Wirkt nur auf das Beispielduell und die Probe, nicht auf die exakte Rechnung.")
    st.button("🎲 Neues Beispielduell", width="stretch", on_click=randomize_seed)

sync_query_params({"lam_home_slider": float(lam_home), "lam_away_slider": float(lam_away), "elo_slider": int(elo), "away_rule_toggle": bool(away_rule),
                   "extra_time_toggle": bool(extra_time), "seed_input": int(seed)})

settings = ev.Settings(lam_home=float(lam_home), lam_away=float(lam_away), elo=int(elo), away_rule=bool(away_rule), extra_time=bool(extra_time), seed=int(seed))
a = _analysis(settings)

# --- Beispielduell (wachsendes Beispiel) ---------------------------------------------------------------------------------------------------------

st.markdown("## 🧭 Ein Duell Schritt für Schritt")
st.caption("Ein gewürfeltes Duell mit den Einstellungen der Seitenleiste. Zu jeder Stufe steht die **exakte** Wahrscheinlichkeit, dass R weiterkommt, gegeben alles bis dahin: sie wächst oder fällt mit jedem Ergebnis.")
tie = ev.example_tie(settings)
path = ev.stage_path(settings, tie)
st.dataframe(
    pd.DataFrame({"Stufe": [p["stage"] for p in path], "Ergebnis": [p["result"] for p in path], "R kommt weiter": [100.0 * p["p"] for p in path]}),
    hide_index=True, width="stretch", column_config={"R kommt weiter": st.column_config.NumberColumn(format="%.2f %%")},
)
st.plotly_chart(build_stage_path(path), width="stretch", key="path_chart")
st.info(ev.decision_text(tie))

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis (exakt)")
m1, m2, m3, m4 = st.columns(4)
m1.metric("R kommt weiter (Gastgeber des Rückspiels)", pct(a.outcome.p_r))
m2.metric("O kommt weiter (Gastgeber des Hinspiels)", pct(a.outcome.p_o))
m3.metric("Wert des Rückspiel-Heimrechts", ev.pp(a.delta), help="P(R kommt weiter), wenn R das Rückspiel zu Hause hat, minus dasselbe mit R als Gastgeber des Hinspiels.")
m4.metric("Verlängerung bzw. Elfmeterschießen nötig", pct(a.level_share, 1), help="Anteil der Duelle, die nach 2 × 90 Minuten (und gegebenenfalls Auswärtstoren) alles gleich haben.")
st.plotly_chart(build_stages(a.outcome), width="stretch", key="stages_chart")
st.caption(f"Anteile aller Duelle je Stufe. Abgeschnittene Restmasse der Torverteilungen: {a.outcome.restmass:.1e} (die beiden Wahrscheinlichkeiten ergeben 1 minus diesen Rest).")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Wie viel Vorteil hat der Gastgeber des Rückspiels, und was ändern die Regeln?")
_show(ev.verdict_advantage(a))
_show(ev.verdict_rule(a))
table = []
for r in a.rows:
    table.append({
        "Auswärtstorregel": "an" if r["away_rule"] else "aus", "Verlängerung": "an" if r["extra_time"] else "aus",
        "R kommt weiter": 100.0 * r["p_r"], "O kommt weiter": 100.0 * r["p_o"], "Wert des Rückspiel-Heimrechts (Prozentpunkte)": 100.0 * r["delta"],
        **{C.STAGE_LABEL[s]: 100.0 * r["stages"][s] for s in C.STAGES},
        "Gewählt": "◀" if (r["away_rule"], r["extra_time"]) == (settings.away_rule, settings.extra_time) else "",
    })
cfg = {c: st.column_config.NumberColumn(format="%.2f %%") for c in ("R kommt weiter", "O kommt weiter", *[C.STAGE_LABEL[s] for s in C.STAGES])}
cfg["Wert des Rückspiel-Heimrechts (Prozentpunkte)"] = st.column_config.NumberColumn(format="%.2f")
st.caption("Vergleichstabelle der Regeln bei den Tor- und Stärke-Einstellungen der Seitenleiste (Elo-Abstand und Heim-/Auswärts-Mittel); die Zeile mit ◀ entspricht den Schaltern.")
st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch", column_config=cfg)

st.markdown("---")

# --- Experimente ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Wie hängt der Vorteil vom Heimvorteil ab?")
st.caption(f"Gleich starke Teams (Elo-Abstand 0), Heim-Mittel von {de(C.SWEEP_LAM_HOME[0], 1)} bis {de(C.SWEEP_LAM_HOME[-1], 1)}, Auswärts-Mittel = {de(C.SWEEP_TOTAL, 1)} minus Heim-Mittel; unabhängig von der Seitenleiste.")
rows_home, break_even = _sweep_home()
st.plotly_chart(build_sweep_home(rows_home), width="stretch", key="sweep_home_chart")
_show(ev.verdict_sweep_home(rows_home, break_even))

st.subheader("🔬 Experiment 2: Wie hängt der Vorteil vom Stärkeunterschied ab?")
st.caption(f"Heim-Mittel {de(settings.lam_home)} und Auswärts-Mittel {de(settings.lam_away)} aus der Seitenleiste, Elo-Abstand von 0 bis 300 (der Wert ist spiegelbildlich in d, negative Abstände geben dieselben Werte).")
rows_elo = _sweep_elo(settings.lam_home, settings.lam_away)
st.plotly_chart(build_sweep_elo(rows_elo), width="stretch", key="sweep_elo_chart")
_show(ev.verdict_sweep_elo(rows_elo))
st.dataframe(
    pd.DataFrame({
        "Elo-Abstand d": [r["elo"] for r in rows_elo],
        "R kommt weiter, ohne Regel": [100.0 * r["p_et"] for r in rows_elo],
        "R kommt weiter, mit Regel": [100.0 * r["p_rule_et"] for r in rows_elo],
    }),
    hide_index=True, width="stretch",
    column_config={c: st.column_config.NumberColumn(format="%.2f %%") for c in ("R kommt weiter, ohne Regel", "R kommt weiter, mit Regel")},
)
st.caption("Beide Spalten mit Verlängerung. Der Rückspiel-Gastgeber R ist bei positivem d der Stärkere.")

st.subheader("🎲 Probe: gewürfelte Duelle gegen die exakte Rechnung")
st.caption(f"{C.MC_N} Duelle mit dem Zufallsgenerator der Demo (SplitMix64), den Einstellungen der Seitenleiste und dem Zufalls-Seed; das Würfeln dauert rund eine Sekunde.")
if st.button("Duelle würfeln", key="probe_button"):
    with st.spinner(f"Würfle {C.MC_N} Duelle (rund 1 Sekunde) …"):
        st.session_state["probe"] = (settings, _probe(settings))
if "probe" in st.session_state and st.session_state["probe"][0] == settings:
    _show(ev.verdict_probe(st.session_state["probe"][1]))

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Tore unabhängig und Poisson, ohne Reaktion auf den Spielstand** | Der Satz, dass ohne Verlängerung (bei 50 : 50 im Elfmeterschießen) das Heimrecht im Rückspiel genau null wert ist, ist dann nicht mehr gesichert. Ein Wissensvorteil des Rückspiels (Kenntnis des Hinspielergebnisses) ist nicht modelliert. | Spielplanreihenfolge (ein Zustand, der vom letzten Ergebnis abhängt) |
| **Heim- und Auswärts-Mittel sind vorgegeben** | Sie sind Reglerwerte (Voreinstellung 1,5 und 1,1), keine Schätzung aus Ergebnissen. | [`tore-remis-demo`](https://sebastianhanisch-tore-remis-demo.streamlit.app/) schätzt den Heimvorteil aus Ergebnissen |
| **Elo-Abstand → Torverhältnis 10^(d/400)** | Eine gewählte Umrechnung, keine Messung; ein anderes Verhältnis verschiebt die Zahlen in Experiment 2. | – |
| **Verlängerung: ein Drittel der Torrate, Heimvorteil wie in 90 Minuten** | Hier nicht auf Empfindlichkeit geprüft; der ganze Vorteil entsteht in diesem Schritt. | – |
| **Elfmeterschießen 50 : 50** | Gewinnt R es mit der Chance π statt 50 %, ändert sich P(R) um (π − 0,5) mal dem Anteil der Duelle im Elfmeterschießen (Spalte der Tabelle oben). | – |
| **Auswärtstorregel als Modell** | Ihre Fassung in einem echten Wettbewerb ist nicht geprüft; modelliert ist nur die oben beschriebene. | – |
| **Ein Duell: der Vorteil wird nicht gegen den Zufall gehalten** | Der Vorteil ist eine Differenz von Wahrscheinlichkeiten; wie deutlich sie sich gegen die Streuung einzelner Duelle abhebt, wird hier nicht gemessen. | Rauschen oder Verzerrung? |
| **Ein Duell, kein Turnier** | Setzlisten, Auslosung und Folgerunden fehlen. | [`bracket-seeding-demo`](https://sebastianhanisch-bracket-seeding-demo.streamlit.app/) |
"""
)

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(
        """
**Annahmen:** unabhängige Poisson-Tore mit festem Heim- und Auswärtsmittel; Elo-Abstand wirkt als Faktor 10^(±d/800) auf die Torraten; Verlängerung mit einem Drittel der Torrate im Stadion von R; Elfmeterschießen 50 : 50; Auswärtstorregel in der oben beschriebenen Fassung.

**Grenzen:** nur ein Duell, kein Turnier; keine echten Mannschaften oder Daten; kein Spielstand-Effekt, keine Ermüdung, keine Platzverweise; Torverteilungen werden bei einem Rest von höchstens 10⁻¹³ je Verteilung abgeschnitten (Restmasse wird angezeigt).

**Bekannte Probleme und Unsicherheiten:** die Wirkung der Annahmen auf die Zahlen ist nur für Heim-/Auswärts-Mittel und Elo-Abstand gemessen (Experimente 1 und 2), nicht für die Verlängerungs-Torrate oder das Elfmeterschießen. Das Würfeln im Beispielduell und in der Probe läuft auf dem Zufallsgenerator der Demo;
die Probe ist eine Stichprobe (Standardfehler wird angegeben). Im Browser mit echten Klicks ist die Demo nicht getestet, nur mit Streamlits AppTest.
        """
    )

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/rueckspiel-zuhause-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind das Heim-Mittel $\lambda_H$ und das Auswärts-Mittel $\lambda_G$ der Tore, der Elo-Abstand $d$ und zwei Schalter für Auswärtstorregel und Verlängerung. Gesucht sind die Wahrscheinlichkeit $P_R$, dass der Gastgeber R des Rückspiels weiterkommt, und der Wert $\Delta$ seines Heimrechts im Rückspiel.

| Symbol | Bedeutung |
|---|---|
| $\lambda_H$, $\lambda_G$ | mittlere Tore je 90 Minuten als Gastgeber und als Gast, bei gleich starken Teams |
| $d$ | Elo-Abstand, Stärke von R minus Stärke von O |
| $s_R$, $s_O$ | Faktoren, mit denen die Stärke die Torraten von R und O verändert |
| $y_{21}$, $y_{22}$ | Tore von R im Hinspiel und im Rückspiel |
| $x_{11}$, $x_{12}$ | Tore von O im Hinspiel und im Rückspiel |
| $D$, $W$, $H$ | Differenz R minus O bei allen Toren, bei den Auswärtstoren und bei den Heimtoren |
| $L$ | Wahrscheinlichkeit, dass nach beiden Spielen noch alles gleich ist |
| $e_R$, $e_O$ | Tore von R und O in der Verlängerung |
| $\pi$ | Chance von R im Elfmeterschießen |
| $f$ | Anteil der Torrate eines Spiels, der auf die Verlängerung entfällt |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/rueckspiel-zuhause-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Gegeben:** Heim-Mittel $\lambda_H$, Auswärts-Mittel $\lambda_G$, Elo-Abstand $d$, die Schalter für Auswärtstorregel und Verlängerung. **Gesucht:** $P_R$, die Wahrscheinlichkeit, dass der Gastgeber R des Rückspiels weiterkommt, und der Wert des Rückspiel-Heimrechts $\Delta$.

| Symbol | Bedeutung |
|---|---|
| $s_R,\ s_O$ | Torraten-Faktoren der Teams (Annahme) |
| $y_{21},\ x_{11}$ | Tore von R und O im Hinspiel (bei O) |
| $y_{22},\ x_{12}$ | Tore von R und O im Rückspiel (bei R) |
| $D$ | Gesamt-Differenz R minus O nach $2 \times 90$ Minuten |
| $W$ | Auswärts-Differenz: Auswärtstore von R minus die von O |
| $H$ | Heim-Differenz: Tore von R im Rückspiel minus Tore von O im Hinspiel |
| $f = 1/3$ | Anteil der Torrate in der Verlängerung |
| $\pi = 1/2$ | Chance von R im Elfmeterschießen (Annahme) |

**Torraten.**

$$s_R = 10^{d/800}, \qquad s_O = 10^{-d/800}$$

$$y_{21} \sim \mathrm{Poi}(\lambda_G s_R), \quad x_{11} \sim \mathrm{Poi}(\lambda_H s_O), \quad y_{22} \sim \mathrm{Poi}(\lambda_H s_R), \quad x_{12} \sim \mathrm{Poi}(\lambda_G s_O)$$

**Zerlegung.** Mit $D = (y_{21} + y_{22}) - (x_{11} + x_{12})$ und $W = y_{21} - x_{12}$ ist

$$H = D - W = y_{22} - x_{11}$$

$W$ und $H$ bestehen aus verschiedenen, unabhängigen Torzahlen, sind also unabhängig, und jede ist eine Differenz zweier unabhängiger Poisson-Zahlen (Skellam-Verteilung). Die Faltung

$$P(W = w) = \sum_{j \ge \max(0, w)} P(y_{21} = j)\, P(x_{12} = j - w)$$

(entsprechend $H$) liefert das gemeinsame Gitter $P(W = w, H = h) = P(W = w)\,P(H = h)$ mit $D = W + H$.

**Entscheidung ohne Verlängerung.** R kommt nach $2 \times 90$ Minuten weiter bei $D > 0$, mit Regel auch bei $D = 0,\ W > 0$. Alles Übrige ist gleich (Masse $L$): ohne Regel $D = 0$, mit Regel $D = 0,\ W = 0$.

**Verlängerung.** $e_R \sim \mathrm{Poi}(f \lambda_H s_R)$ und $e_O \sim \mathrm{Poi}(f \lambda_G s_O)$, unabhängig. Mit Regel gewinnt O bei $e_R = e_O > 0$ (Auswärtstor in der Verlängerung).

$$P_R = P(D > 0) + [\text{Regel}]\, P(D = 0,\ W > 0) + L \left( P(e_R > e_O) + \pi\, P_{\text{Elfmeter}} \right)$$

Dabei ist $P_{\text{Elfmeter}}$ die Wahrscheinlichkeit, dass auch nach der Verlängerung nichts entschieden ist (ohne Regel $e_R = e_O$, mit Regel $e_R = e_O = 0$); ohne Verlängerung steht statt der Klammer $\pi$.

**Wert des Rückspiel-Heimrechts.** Tauscht man die Heimrechte, spielt R das Hinspiel zu Hause; seine Chance ist dann $P_O^{\text{vertauscht}}$ (im vertauschten Duell hat R die Rolle des Hinspiel-Gastgebers):

$$\Delta = P_R - P_O^{\text{vertauscht}}$$

**Warum ohne Verlängerung $\Delta = 0$ gilt.** Im vertauschten Duell sind $W$ und $H$ in der Verteilung die Negative der ursprünglichen, also $(D, W) \sim (-D, -W)$. Damit ist im vertauschten Duell (Größen mit Strich)

$$P_O^{\text{vertauscht}} = P(D' < 0) + [\text{Regel}]\,P(D' = 0,\ W' < 0) + (1 - \pi)\,L' = P(D > 0) + [\text{Regel}]\,P(D = 0,\ W > 0) + (1 - \pi)\,L$$

und das ist ohne Verlängerung $P_R$ bei $\pi = 1/2$. Also gilt $\Delta = 0$; erst die Verlängerung im Stadion von R macht den Ort wichtig.

**Warum ohne Verlängerung (bei $\pi = 1/2$) die Regel nichts an $P_R$ ändert.** Für Skellam-verteilte Differenzen gilt $P(X - Y = k) = e^{-(\mu_1 + \mu_2)} (\mu_1/\mu_2)^{k/2} I_{|k|}\!\left(2\sqrt{\mu_1 \mu_2}\right)$ mit der modifizierten Bessel-Funktion $I$. Für $W = w$ und $H = -w$ (also $D = 0$) multiplizieren sich die Faktoren $(\mu_1/\mu_2)^{k/2}$ zu

$$\left(\frac{s_R}{s_O}\right)^{w/2} \left(\frac{s_O}{s_R}\right)^{w/2} = 1$$

und deshalb ist $P(D = 0,\ W = w) = P(D = 0,\ W = -w)$: bei Gleichstand der Summe gewinnen die Auswärtstore für R und für O gleich oft. Bei $\pi = 1/2$ verschiebt die Regel damit nur die Stufe der Entscheidung (sonst ändert sie $P_R$ um $(1 - 2\pi)\,P(D = 0,\ W > 0)$).

**Messungen an echten Duellen** (nicht Teil dieses Modells): Eugster, Gertheiss, Kaiser (2010), LMU Technical Report 80: in 152 Champions-League-Duellen (1994/95 bis 2009/10) nach Kontrolle der Stärke kein Beleg für einen Rückspiel-Vorteil. Geenens, Cuddihy (2017), arXiv:1701.07555: Champions und Europa League 2009/10 bis 2014/15, 0,539 für den Rückspiel-Gastgeber bei gleicher Stärke (95 %-Intervall 0,504 bis 0,574), ohne die Duelle mit Verlängerung 0,540; Letzteres sagt dieses Modell nicht voraus.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Wettbewerbsverzerrung: Reihenfolge und Anreize](https://sebastianhanisch.net/konzepte-wettbewerbsverzerrung.html)."
)
