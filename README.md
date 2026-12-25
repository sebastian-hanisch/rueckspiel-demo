# Hin- und Rückspiel: wie viel Vorteil hat der Gastgeber des Rückspiels? – Streamlit-Demo

<!-- nach dem Deploy: direkt hierher den Live-Link setzen (Leerzeile davor und danach):
**[→ Demo live ausprobieren](https://sebastianhanisch-rueckspiel-demo.streamlit.app/)** -->

Stück der Linie **„Wettbewerbsverzerrung erklärt“** (Konzepte-Reihe, Bereich Wertung und Wahl): Wie verzerrt die **Anordnung** eines Wettbewerbs das Ergebnis bei gleicher wahrer Stärke? Dieses Stück fragt es für das **Hin- und Rückspiel**: Zwei Mannschaften
spielen zweimal gegeneinander, eine hat das Rückspiel zu Hause. Das Vehikel ist ein **synthetisches Duell** mit Poisson-Toren (keine realen Vereine, keine Felddaten). Die Rechnung ist **exakt** (Faltung der Torverteilungen, keine Simulation); gewürfelte Duelle
dienen als Beispiel und als Gegenprobe.

## Kernfrage

Hat der Gastgeber des Rückspiels (R) einen Vorteil, und was ändern eine **Auswärtstorregel** (eine frühere Regel in manchen Wettbewerben; hier nur als Modell, ohne Aussage über einen bestimmten Wettbewerb oder ein Jahr) und die **Verlängerung**? Das Ergebnis ist ein **kleiner,
ehrlicher Befund**: Der Vorteil liegt bei der Voreinstellung 1,5 / 1,1 unter zwei Prozentpunkten (1,68), beim Preset 1,7 / 0,9 bei 3,35; er entsteht in diesem Modell (Elfmeterschießen 50 : 50) **nur in der Verlängerung im Stadion von R**, nicht in Hin- und Rückspiel selbst.

## Ergebnis in Kürze

Alle Zahlen gelten für unabhängige Poisson-Tore, gleich starke Teams (Elo-Abstand 0), Verlängerung mit einem Drittel der Torrate im Stadion von R und Elfmeterschießen 50 : 50, soweit nicht anders genannt.

- **Chance von R weiterzukommen**, bei Heim-/Auswärts-Mittel 1,3 / 1,3, 1,5 / 1,1 und 1,7 / 0,9 Tore je 90 Minuten: **ohne Auswärtstorregel 50,00 %, 50,84 %, 51,68 %**, **mit Regel 49,71 %, 50,05 %, 50,42 %** (Heim-/Auswärts-Mittel sind eine Annahme).
- **Wert des Rückspiel-Heimrechts** (Chance von R mit dem Rückspiel zu Hause minus Chance von R mit dem Hinspiel zu Hause; bei gleich starken Teams das Doppelte des Abstands von 50 %): ohne Regel **0,00, 1,68 und 3,35 Prozentpunkte**, mit Regel **−0,58, 0,09 und 0,83 Prozentpunkte**.
- **Ohne Verlängerung ist der Wert bei 50 : 50 im Elfmeterschießen genau null** (Rundung ausgenommen): für jedes Heim-/Auswärts-Verhältnis, jeden Elo-Abstand, mit und ohne Regel. Das ist ein Satz des Modells (Beweis im 📐-Expander), kein Messzufall. Mit Verlängerung ist die Chance von R bei gleich starken Teams mit Heim-Mittel gleich Auswärts-Mittel und ohne Regel ebenfalls genau 50 %.
- **Die Auswärtstorregel ändert ohne Verlängerung bei 50 : 50 im Elfmeterschießen nichts an der Chance von R**, nur an der Stufe der Entscheidung (bei Gleichstand der Summe gewinnen die Auswärtstore für beide Teams gleich oft). Mit Verlängerung **senkt** sie bei den Voreinstellungen (Heim-Mittel 1,3 bis 1,7 bei Summe 2,6) die Chance von R: bei 1,5 / 1,1 und Elo-Abstand 0 von 50,84 % auf 50,05 %, also um 0,80 Prozentpunkte; auf dem Raster der sieben Elo-Abstände von 0 bis 300 in **7 von 7 Zeilen**, um 0,43 bis 1,38 Prozentpunkte. Bei Heim-Mittel unter Auswärts-Mittel kann sie die Chance von R heben, ebenso wenn R deutlich schwächer ist: bei 1,5 / 1,1 und Elo-Abstand −200 von 8,76 % auf 9,22 %.
- **Wo der Vorteil entsteht:** bei 1,5 / 1,1 geht ein Duell in **17,97 %** der Fälle nach 2 × 90 Minuten ohne Entscheidung weiter (ohne Regel); davon werden 8,97 Prozentpunkte in der Verlängerung durch Tore entschieden, 9,01 im Elfmeterschießen. Mit Regel entscheiden die Auswärtstore 10,90 % aller Duelle, die Verlängerung wird dann nur in 7,08 % gespielt (3,53 durch Tore, 0,57 durch ein Auswärtstor von O, 2,98 gehen ins Elfmeterschießen).
- **Heimvorteil (Experiment 1, Summe der Mittel 2,6):** Von Heim-Mittel 1,3 bis 2,0 steigt der Wert ohne Regel von 0,00 auf **5,81 Prozentpunkte**, mit Regel von −0,58 auf **2,31 Prozentpunkte**; mit Regel wechselt er bei einem Heim-Mittel von etwa **1,47** das Vorzeichen: darunter ist das Rückspiel zu Hause ein Nachteil.
- **Stärkeunterschied (Experiment 2, Mittel 1,5 / 1,1):** Der Wert sinkt ohne Regel von **1,68** (Elo-Abstand 0) auf **0,20 Prozentpunkte** (Elo-Abstand 300), mit Regel von 0,09 auf 0,03. Der Außenseiter (Elo-Abstand −200) kommt mit 8,76 % weiter, sein Rückspiel-Heimrecht ist 0,67 Prozentpunkte wert.
- **Probe:** 20 000 gewürfelte Duelle (Zufalls-Seed 35, Voreinstellung) ergeben 51,0 % bei einem Standardfehler von 0,35 Prozentpunkten gegen exakt 50,84 %, Abstand 0,5 Standardfehler; mit den Zufalls-Seeds 1 bis 5 liegen alle fünf Proben innerhalb von 1,4 Standardfehlern.

## Modell

- **Tore:** vier unabhängige Torzahlen in den 2 × 90 Minuten, Poisson-verteilt: R im Hinspiel (auswärts), O im Hinspiel (daheim), R im Rückspiel (daheim), O im Rückspiel (auswärts). **Heim-Mittel λ_H** und **Auswärts-Mittel λ_G** gelten für gleich starke Teams (Regler;
  Annahme, keine Schätzung aus Daten). R ist die Mannschaft mit dem Rückspiel zu Hause, O die mit dem Hinspiel zu Hause.
- **Stärke:** Der Elo-Abstand d (R minus O) wird zu den Faktoren 10^(d/800) für die Torraten von R und 10^(−d/800) für die von O: das Torverhältnis ist 10^(d/400). **Diese Umrechnung ist eine Annahme**, keine Messung; sie liefert keine Elo-Erwartung.
- **Regeln:** Es zählt die Summe der Tore. **Auswärtstorregel (Modell):** bei gleicher Summe gewinnt, wer mehr Auswärtstore hat (R im Hinspiel gegen O im Rückspiel); in der Verlängerung zählen die Tore von O im Stadion von R als Auswärtstore. Bleibt es auch danach gleich (ohne Regel: bei gleicher Summe):
  **Verlängerung** über 30 Minuten im Stadion von R mit einem Drittel der Torrate eines 90-Minuten-Spiels (Annahme: gleiche Torrate je Minute, Heimvorteil unverändert), danach das **Elfmeterschießen**, das R mit 50 % gewinnt (Annahme). Ohne Verlängerung folgt auf den
  Gleichstand sofort das Elfmeterschießen.
- **Zerlegung:** Mit D = Gesamt-Differenz und W = Auswärts-Differenz (Auswärtstore von R minus die von O) ist H = D − W = y₂₂ − x₁₁ die Heim-Differenz. W und H sind unabhängig und je Skellam-verteilt; die Rechnung faltet sie zu einem Gitter.
- Alle Formeln stehen im 📐-Expander der App.

## Methodik

- **Exakte Rechnung:** abgeschnittene Poisson-Verteilungen (Rekursion, Rest höchstens 10⁻¹³ je Verteilung), Faltung zu den Differenz-Verteilungen von W und H, Gitter (W, H) mit Masken für die Entscheidung nach 2 × 90 Minuten, ein zweites Gitter für die Verlängerung. Die
  **Restmasse** (was das Abschneiden verliert) wird in der App angezeigt: 3 · 10⁻¹³ bei den Voreinstellungen, an den Reglerrändern höchstens 10⁻¹⁰.
- **Wert des Rückspiel-Heimrechts** Δ = P(R weiter | R hat das Rückspiel zu Hause) − P(R weiter | R hat das Hinspiel zu Hause); das zweite ist die Chance des anderen Teams im Duell mit vertauschten Heimrechten (`swapped`).
- **Beispielduell:** ein gewürfeltes Duell mit dem Zufalls-Seed der Seitenleiste; zu jeder Stufe (vor dem Hinspiel, nach Hinspiel, Rückspiel, Verlängerung, Elfmeterschießen) die exakte bedingte Chance von R.
- **Experimente** (feste Raster, unabhängig vom Zufall): Experiment 1 mit Heim-Mittel 1,3 bis 2,0 (Summe 2,6, gleich starke Teams), Experiment 2 mit Elo-Abstand 0 bis 300 bei den Heim-/Auswärts-Mitteln der Seitenleiste.
- **Probe:** 20 000 Duelle mit dem SplitMix64-Strom der Demo (`rue_rng.py`, wortgleich mit der geprüften Vorlage der Website, plattformfest); die Torzahlen kommen per Inversion der Verteilungsfunktion.

## Befunde (gemessen, keine Behauptungen)

Zahlen aus der exakten Rechnung, nicht aus Zufallsläufen (außer der Probe).

| Frage | Befund | Test |
|---|---|---|
| Chance von R bei 1,3 / 1,3, 1,5 / 1,1, 1,7 / 0,9 (gleich stark, mit Verlängerung) | ohne Regel 50,00 %, 50,84 %, 51,68 %; mit Regel 49,71 %, 50,05 %, 50,42 % | `test_claims.py::test_three_presets_chance_of_r`, `test_oracle_rueckspiel.py::test_skellam_oracle_on_the_note_values` |
| Wert des Rückspiel-Heimrechts (Prozentpunkte) ohne / mit Regel, mit Verlängerung | 0,00 / −0,58 (1,3 / 1,3); 1,68 / 0,09 (1,5 / 1,1); 3,35 / 0,83 (1,7 / 0,9) | `test_claims.py::test_three_presets_value_of_the_second_leg` |
| Ohne Verlängerung | Wert genau 0 in allen 40 Zellen (5 Elo-Abstände × 4 Heim-/Auswärts-Paare × 2 Regelstände), Chance von R bei gleich starken Teams exakt 50 % | `test_oracle_rueckspiel.py::test_without_extra_time_the_venue_order_is_worth_exactly_nothing`, `::test_equal_teams_without_extra_time_are_exactly_fifty_fifty` |
| Regel ohne Verlängerung (Elfmeterschießen 50 : 50) | ändert die Chance von R nicht (12 Zufallsinstanzen, Band 10⁻¹¹), nur die Stufe der Entscheidung | `test_eigenschaften_rueckspiel.py::test_without_extra_time_the_away_goals_rule_does_not_change_the_chance` |
| Regel mit Verlängerung (1,5 / 1,1, Elo-Abstand 0) | Chance von R 50,84 % → 50,05 % (−0,80 Prozentpunkte); in 7 von 7 Elo-Zeilen niedriger, um 0,43 bis 1,38 Prozentpunkte | `test_claims.py::test_the_rule_lowers_the_chance_of_r_in_every_elo_row` |
| Stufen der Entscheidung (1,5 / 1,1) | Weiterspielen nach 2 × 90 Minuten 17,97 %; ohne Regel 8,97 % Tore in der Verlängerung, 9,01 % Elfmeterschießen; mit Regel 10,90 % Auswärtstore, 3,53 % / 0,57 % / 2,98 % | `test_claims.py::test_stage_shares_at_the_defaults` |
| Heimvorteil (Experiment 1) | ohne Regel 0,00 → 5,81, mit Regel −0,58 → 2,31 Prozentpunkte; Vorzeichenwechsel mit Regel bei Heim-Mittel 1,47 | `test_claims.py::test_experiment_1_home_advantage` |
| Stärkeunterschied (Experiment 2) | ohne Regel 1,68 → 0,20, mit Regel 0,09 → 0,03 Prozentpunkte (Elo-Abstand 0 → 300); Außenseiter bei −200: 8,76 %, Wert 0,67 | `test_claims.py::test_experiment_2_strength_gap`, `::test_outsider_preset` |
| Probe mit gewürfelten Duellen | 20 000 Duelle, Zufalls-Seed 35: 51,0 % ± 0,35 gegen exakt 50,84 %; Zufalls-Seeds 1 bis 5 alle innerhalb von 1,4 Standardfehlern | `test_claims.py::test_probe_agrees_with_the_exact_value` |
| Restmasse | 3 · 10⁻¹³ bei den Voreinstellungen, höchstens 10⁻¹⁰ an allen Reglerrändern | `test_claims.py::test_restmass`, `test_oracle_rueckspiel.py::test_restmass_is_tiny_over_the_whole_slider_range_and_matches_the_scipy_tail` |
| Elfmeterschießen | Chance von R ändert sich linear mit dessen Gewinnchance; je 0,1 (zehn Prozentpunkte) Abweichung von 50 % um 0,1 mal den Anteil der Elfmeterschießen | `test_algorithm.py::test_pen_p_moves_p_r_by_the_penalty_share`, `test_eigenschaften_rueckspiel.py::test_penalty_chance_enters_linearly` |

Zusätzlich, **Messung dieser README, nicht im Test:** ein Scratch-Lauf mit 300 Zufallsinstanzen (Heim-Mittel 0,5 bis 2,5, Auswärts-Mittel 0,3 bis 2,0, Elo-Abstand −300 bis 300 im Raster 25, zufällige Regelstände) verglich alle zehn Stufenmassen mit dem Skellam-Orakel (`scipy.stats.skellam`, 121 mal 121 Zellen):
größter Abstand 1,8 · 10⁻¹³.

## Befunde und Korrekturen gegenüber dem Plan

- **Vormessung bestätigt (M4):** 0,5000 / 0,5084 / 0,5168 ohne Regel und 0,4971 / 0,5005 / 0,5042 mit Regel, auf vier Stellen gleich, jetzt mit einer unabhängigen zweiten Rechnung (Skellam, Vierfachschleife) und einer Probe mit dem Zufallsgenerator der Demo.
- **Symmetriefall präzisiert.** Der Plan hielt fest „gleiche Mittel: ohne Regel exakt 0,5 nur, wenn die Verlängerung kein Heimstadion-Vorteil hat“. Gemessen und bewiesen gilt mehr: **ohne Verlängerung exakt 0,5 bei gleich starken Teams für jedes Heim-/Auswärts-Verhältnis** (auch Heim-Mittel kleiner als Auswärts-Mittel), mit und ohne Regel;
  **mit Verlängerung nur bei Heim-Mittel gleich Auswärts-Mittel und ohne Regel**. Mit Regel und Verlängerung liegt R bei gleichen Mitteln unter 50 % (49,71 %), weil die Verlängerungstore von O dann Auswärtstore sind.
- **Neu gegenüber dem Plan:** (a) Ohne Verlängerung ist der Ort der beiden Spiele gleichgültig (Wert genau 0, auch bei ungleich starken Teams); der ganze Vorteil entsteht in der Verlängerung. (b) Die Regel ändert ohne Verlängerung (bei 50 : 50 im Elfmeterschießen) nichts an der Chance, nur an der Stufe. (c) Mit Regel und Verlängerung kippt das Vorzeichen bei Heim-Mittel 1,47 (Summe 2,6).
- **Der „kleine Befund unter zwei Prozentpunkten“ des Plans meint den Abstand von 50 %.** Der Wert des Rückspiel-Heimrechts ist bei gleich starken Teams das Doppelte davon und erreicht bei 1,7 / 0,9 ohne Regel 3,35 Prozentpunkte, bei 2,0 / 0,6 5,81; „unter zwei Prozentpunkten“ gilt für die Voreinstellung 1,5 / 1,1 (1,68) und mit Regel bei Summe 2,6 bis Heim-Mittel 1,9.
- **Fehler im Bau gefunden und behoben:** In der ersten Fassung vertauschte `swapped` (Rollentausch von R und O für den Vergleichsfall) die Auswärts- und Heimraten falsch; die Anzeige meldete bei eingeschalteter Verlängerung einen Wert von 0,00 Prozentpunkten. Aufgefallen beim Lesen der App-Ausgabe, noch vor der Testsuite; `test_swapped_equals_the_duel_with_negated_elo` hält die richtige Abbildung fest.

## Abgrenzung

- [`tore-remis-demo`](https://sebastianhanisch-tore-remis-demo.streamlit.app/) (Ranking-Linie) **schätzt** einen Heimvorteil aus Ergebnissen (Poisson-Modell, Davidson) und kennt weder zwei Spiele zwischen denselben Mannschaften noch eine Auswärtstorregel noch die Verlängerung. Hier ist der Heimvorteil
  ein vorgegebener Regler, und gefragt ist, was er in einem Zweispiel-Duell bewirkt.
- [`bracket-seeding-demo`](https://sebastianhanisch-bracket-seeding-demo.streamlit.app/) (Turnierplanung) baut K.-o.-Bäume mit einer Partie je Runde und Elo-Erwartung; Zweispiel-Duelle kommen dort nicht vor.
- [`double-round-robin-demo`](https://sebastianhanisch-double-round-robin-demo.streamlit.app/) plant Hin- und Rückrunden einer Liga und minimiert Heim-/Auswärts-Wechsel („Breaks“), bewertet aber kein Ergebnis; hier geht es um ein einzelnes Duell mit Ergebnis.

## Ehrliche Grenzen

- **Ein Torzahlmodell:** unabhängige Poisson-Tore mit festem Heim- und Auswärtsmittel. Echte Spiele haben Reaktionen auf den Spielstand, Korrelation niedriger Ergebnisse und wechselnde Stärke; nichts davon ist modelliert. Ein Wissensvorteil
  des Rückspiels (Kenntnis des Hinspielergebnisses) ist nicht modelliert. Die Zahlen sagen nichts über echte Wettbewerbe.
- **Elo-Umrechnung, Verlängerung, Elfmeterschießen sind Annahmen:** Torverhältnis 10^(d/400); ein Drittel der Torrate in der Verlängerung mit unverändertem Heimvorteil; Elfmeterschießen 50 : 50. **Nur Heim-/Auswärts-Mittel und Elo-Abstand sind in ihrer Wirkung gemessen**, die Torrate der
  Verlängerung und das Elfmeterschießen nicht (für das Elfmeterschießen steht der lineare Zusammenhang in den Tests, nicht seine Größe in einem echten Wettbewerb).
- **Die Auswärtstorregel ist ein Modell:** ihre Fassung in einem echten Wettbewerb (insbesondere die Behandlung der Verlängerung) ist nicht geprüft; es werden hier keine Wettbewerbsnamen oder Jahre genannt.
- **Alles ein Duell:** Setzlisten, Auslosung, Folgerunden, Reisen und Erholung fehlen. Der Vorteil wird nicht gegen die Streuung einzelner Duelle gehalten.
- **Nicht im Browser mit echten Klicks geprüft**, nur mit Streamlits AppTest; kein Linux-Lauf (Docker) durchgeführt.

## Bewusst nicht umgesetzt

- **Wählbarer Vorteil im Elfmeterschießen** und Elfmeter-Reihenfolge (ABAB gegen ABBA): eigenes Thema der Wurzel der Linie („Wann zählt die Reihenfolge?“).
- **Abhängige Tore und Spielstand-Effekte** (z. B. Korrektur für niedrige Ergebnisse, Taktik bei Führung).
- **Andere Fassungen der Auswärtstorregel** (Regel nur in 90 Minuten, doppelte Zählung); nur die oben beschriebene.
- **Wählbare Verlängerungs-Torrate:** als Regler denkbar, nicht gemessen.
- **PDF-Export** und Turnierbäume.

## Literatur: was Messungen an echten Duellen sagen

Diese Demo ist ein Modell. Zwei Untersuchungen an echten Europapokal-Duellen kommen zu verschiedenen Ergebnissen:

- Eugster, M. J. A., Gertheiss, J., Kaiser, S. (2010): Having the Second Leg At Home – Advantage in the UEFA Champions League Knockout Phase? [LMU, Technical Report 80](https://epub.ub.uni-muenchen.de/11483/1/tr080.pdf). 152 K.-o.-Duelle der Champions League 1994/95 bis 2009/10: nach Kontrolle der Stärke kein Beleg für einen Vorteil des Rückspiel-Gastgebers.
- Geenens, G., Cuddihy, T. (2017): Robust analysis of second-leg home advantage in UEFA football through better nonparametric confidence intervals for binary regression functions. [arXiv:1701.07555](https://arxiv.org/abs/1701.07555). Champions und Europa League 2009/10 bis 2014/15: bei gleicher Stärke 0,539 für den Rückspiel-Gastgeber (95 %-Intervall 0,504 bis 0,574), ohne die Duelle mit Verlängerung 0,540. Letzteres sagt dieses Modell nicht voraus: Dort gehen bei gleich starken Teams auch die ohne Verlängerung entschiedenen Duelle 50 : 50 aus.

## Verifikation

- **Kern:** Torverteilung, Faltung, Entscheidung nach 2 × 90 Minuten, Verlängerung und Duell gegen Handrechnung auf Mini-Duellen (nur R trifft, nur O trifft, keine Tore, schon gespieltes Hinspiel); Randfälle (Raten null, Reglerecken, vertauschte Heimrechte).
- **Orakel** (`tests/test_oracle_rueckspiel.py`): ein unabhängiger zweiter Rechenweg mit `scipy.stats.skellam` (Zelle-für-Zelle-Summation, Verlängerung über Skellam-Funktionen und die geschlossene Form für „beide treffen nie“) auf 24 Zufallsinstanzen, dazu eine **Vierfachschleife** über alle vier Torzahlen mit
  `scipy.stats.poisson` (12 Fälle), eine **Probe mit dem Zufallsgenerator der Demo** (Stufen und Sieger, drei Einstellungen, 4 Standardfehler) und die **Symmetriefälle**. Beim Bau: 300 Zufallsinstanzen im Scratch-Lauf.
- **Eigenschaften** (`tests/test_eigenschaften_rueckspiel.py`): Wahrscheinlichkeiten gültig, mehr Stärke senkt die Chance auf dem Elo-Raster in keiner der vier Regelvarianten, Wert gerade im Elo-Abstand, Gesetz der totalen Wahrscheinlichkeit über das Hinspiel, linearer Zusammenhang mit dem Elfmeterschießen, gleicher Seed gleiches Duell, jede Stufe kommt vor (Zweigtest).
- **Zahlen und Verdikte:** `tests/test_claims.py` (alle Zahlen dieser README), `tests/test_verdicts.py` (Schwellen und Zahlen der Verdikte), `tests/test_presets.py`, `tests/test_layout.py`, `tests/test_app.py` (jedes Preset, jeder Regler an beiden Grenzen, jeder Schalter, Probe-Knopf), Footer und Laufzeit-Importe.

## Tests

245 Tests, rund 26 Sekunden mit `-n 8` (ohne `-n` rund 31 Sekunden; gemessen am 18. November 2026, Zeiten hängen von der Last ab).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App: Beispielduell, exaktes Ergebnis, Vergleichstabelle, zwei Experimente, Probe |
| `rue_algorithm.py` | Kern: Torverteilung, Faltung, Entscheidung nach 2 × 90 Minuten, Verlängerung, Duell |
| `rue_scenario.py` | gewürfelte Duelle (Inversion der Verteilungsfunktion, SplitMix64) |
| `rue_rng.py` | SplitMix64, wörtliche Kopie der Vorlage der Website |
| `rue_evaluation.py` | Einstellungen, Wert des Heimrechts, Experimente, Beispielpfad, Probe, Verdikte |
| `rue_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `rue_presets.py`, `rue_constants.py` | Permalink, Presets, Reglergrenzen und Annahmen |
| `rue_layout.py` | fester Kopf |
| `tests/` | Einheiten-, Orakel-, Eigenschafts-, Claims-, Verdikt-, Layout- und App-Tests |

## Lokal ausführen

```bash
pip install -r requirements.txt
streamlit run app.py
```

Tests: `pip install -r requirements-dev.txt` und `python -m pytest tests -q` (CI: Python 3.12).

Gebaut mit Streamlit, Plotly, NumPy und pandas; Gegenproben mit SciPy.

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Wettbewerbsverzerrung: Reihenfolge und Anreize](https://sebastianhanisch.net/konzepte-wettbewerbsverzerrung.html).
