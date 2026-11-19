"""Kennzahlen, Verdikte, Experimente und das wachsende Beispiel.

Verdikte sind reine Funktionen `verdict_*(...) -> (Art, Text)`; die App ruft `getattr(st, Art)(Text)`, `tests/test_verdicts.py` prüft Schwellen und jede Zahl im Text."""

import math
from dataclasses import dataclass

import rue_algorithm as A
import rue_constants as C
import rue_scenario as S
from rue_rng import SplitMix64


def de(x: float, digits: int = 2) -> str:
    """Zahl mit Dezimalkomma."""
    return f"{x:.{digits}f}".replace(".", ",")


def pct(p: float, digits: int = 2) -> str:
    """Wahrscheinlichkeit als Prozentzahl mit Dezimalkomma."""
    return de(100.0 * p, digits) + " %"


def pp(delta: float, digits: int = 2) -> str:
    """Differenz zweier Wahrscheinlichkeiten in Prozentpunkten (mit Vorzeichen)."""
    text = de(abs(100.0 * delta), digits)
    if float(text.replace(",", ".")) == 0.0:
        return text + " Prozentpunkte"       # null (auch −1e-15 aus der Rundung) ohne Vorzeichen
    return ("+" if delta > 0 else "−") + text + " Prozentpunkte"


@dataclass(frozen=True)
class Settings:
    lam_home: float = C.DEFAULT_LAM_HOME
    lam_away: float = C.DEFAULT_LAM_AWAY
    elo: int = C.DEFAULT_ELO
    away_rule: bool = C.DEFAULT_AWAY_RULE
    extra_time: bool = C.DEFAULT_EXTRA_TIME
    seed: int = C.DEFAULT_SEED


def rates_of(s: Settings) -> A.Rates:
    return A.make_rates(s.lam_home, s.lam_away, s.elo)


def second_leg_value(rates: A.Rates, away_rule: bool, extra_time: bool) -> float:
    """Wert des Heimrechts im Rückspiel für das Team R: P(R kommt weiter | R hat das Rückspiel zu Hause) − P(R kommt weiter | R hat das Hinspiel zu Hause).
    Das zweite ist P(O kommt weiter) im Duell mit vertauschten Rollen (`A.swapped`)."""
    return A.tie_outcome(rates, away_rule, extra_time).p_r - A.tie_outcome(A.swapped(rates), away_rule, extra_time).p_o


def extra_time_share(out: A.Outcome, extra_time: bool) -> float:
    """Anteil der Duelle, die nach 2 × 90 Minuten alles gleich haben (und damit in Verlängerung bzw. Elfmeterschießen gehen)."""
    return out.share("et") + out.share("et_away") + out.share("pen") if extra_time else out.share("pen")


@dataclass(frozen=True)
class Analysis:
    settings: Settings
    rates: A.Rates
    outcome: A.Outcome        # mit den Regeln der Seitenleiste
    delta: float              # Wert des Heimrechts im Rückspiel mit den Regeln der Seitenleiste
    level_share: float        # Anteil der Duelle, die nach 2 × 90 Minuten alles gleich haben
    rows: tuple               # Vergleichstabelle: (Auswärtstorregel, Verlängerung) -> Zeile


def variant_row(rates: A.Rates, away_rule: bool, extra_time: bool) -> dict:
    out = A.tie_outcome(rates, away_rule, extra_time)
    return {
        "away_rule": away_rule, "extra_time": extra_time, "p_r": out.p_r, "p_o": out.p_o, "restmass": out.restmass,
        "delta": second_leg_value(rates, away_rule, extra_time),
        "stages": {s: out.share(s) for s in C.STAGES},
    }


def analyse(s: Settings) -> Analysis:
    rates = rates_of(s)
    out = A.tie_outcome(rates, s.away_rule, s.extra_time)
    rows = tuple(variant_row(rates, rule, et) for rule in (False, True) for et in (False, True))
    delta = next(r["delta"] for r in rows if r["away_rule"] == s.away_rule and r["extra_time"] == s.extra_time)
    return Analysis(s, rates, out, delta, extra_time_share(out, s.extra_time), rows)


def row_of(a: Analysis, away_rule: bool, extra_time: bool) -> dict:
    return next(r for r in a.rows if r["away_rule"] == away_rule and r["extra_time"] == extra_time)


# --- Experimente --------------------------------------------------------------------------------------------------------------------------------

def sweep_home(lams=C.SWEEP_LAM_HOME, total: float = C.SWEEP_TOTAL) -> list[dict]:
    """Experiment 1: gleich starke Teams, Heim-Mittel von 1,3 bis 2,0, Auswärts-Mittel = total − Heim-Mittel. Wert des Rückspiel-Heimrechts für drei Regelvarianten."""
    rows = []
    for lh in lams:
        rates = A.make_rates(lh, total - lh, 0)
        rows.append({
            "lam_home": lh, "lam_away": total - lh,
            "delta_et": second_leg_value(rates, False, True),
            "delta_rule_et": second_leg_value(rates, True, True),
            "delta_no_et": second_leg_value(rates, False, False),
            "delta_rule_no_et": second_leg_value(rates, True, False),
            "p_et": A.tie_outcome(rates, False, True).p_r,
            "p_rule_et": A.tie_outcome(rates, True, True).p_r,
        })
    return rows


def break_even_home(total: float = C.SWEEP_TOTAL, lo: float = 1.3, hi: float = 2.0) -> float | None:
    """Heim-Mittel (bei festem total und gleich starken Teams), bei dem der Wert des Rückspiel-Heimrechts MIT Auswärtstorregel und MIT Verlängerung null ist
    (Bisektion; None, wenn die Werte an den Rändern gleiches Vorzeichen haben)."""
    def f(lh):
        return second_leg_value(A.make_rates(lh, total - lh, 0), True, True)
    f_lo, f_hi = f(lo), f(hi)
    if f_lo * f_hi > 0:
        return None
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if f(mid) * f_lo > 0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def sweep_elo(lam_home: float, lam_away: float, elos=C.SWEEP_ELO) -> list[dict]:
    """Experiment 2: Elo-Abstand d (Rückspiel-Gastgeber minus anderer) bei den Heim- und Auswärts-Mitteln der Seitenleiste; ohne und mit Auswärtstorregel (mit Verlängerung)."""
    rows = []
    for d in elos:
        rates = A.make_rates(lam_home, lam_away, d)
        rows.append({
            "elo": d,
            "p_et": A.tie_outcome(rates, False, True).p_r,
            "p_rule_et": A.tie_outcome(rates, True, True).p_r,
            "delta_et": second_leg_value(rates, False, True),
            "delta_rule_et": second_leg_value(rates, True, True),
            "delta_no_et": second_leg_value(rates, False, False),
            "delta_rule_no_et": second_leg_value(rates, True, False),
        })
    return rows


# --- wachsendes Beispiel ------------------------------------------------------------------------------------------------------------------------

def example_tie(s: Settings) -> S.Tie:
    """Das Beispielduell der Seitenleiste: gleiche Reglerwerte und gleicher Zufalls-Seed ergeben dasselbe Duell."""
    return S.simulate_tie(rates_of(s), s.away_rule, s.extra_time, SplitMix64(s.seed))


def stage_path(s: Settings, tie: S.Tie) -> list[dict]:
    """Wie die Weiterkommens-Wahrscheinlichkeit von R im Duell wächst: je Stufe Beschriftung, Ergebnis und exaktes P(R kommt weiter), bedingt auf alles bis dahin."""
    rates = rates_of(s)
    path = [{"stage": "Vor dem Hinspiel", "result": "–", "p": A.tie_outcome(rates, s.away_rule, s.extra_time).p_r}]
    after1 = A.tie_outcome(rates, s.away_rule, s.extra_time, leg1=(tie.leg1_o, tie.leg1_r))
    path.append({"stage": "Nach dem Hinspiel (bei O)", "result": f"O {tie.leg1_o} : {tie.leg1_r} R",
                 "p": after1.p_r / (after1.p_r + after1.p_o)})
    total_r, total_o = tie.leg1_r + tie.leg2_r, tie.leg1_o + tie.leg2_o
    p90 = A.value_after_90(rates, s.away_rule, s.extra_time, tie.diff, tie.away_diff)
    path.append({"stage": "Nach dem Rückspiel (bei R)", "result": f"R {tie.leg2_r} : {tie.leg2_o} O, insgesamt R {total_r} : {total_o} O", "p": p90})
    if tie.et_r is not None:
        p_et = 1.0 if tie.stage == "et" and tie.winner == "R" else 0.0 if tie.stage in ("et", "et_away") else C.PEN_P_HOME
        path.append({"stage": "Nach der Verlängerung (bei R)", "result": f"R {tie.et_r} : {tie.et_o} O", "p": p_et})
    if tie.penalties_r is not None:
        path.append({"stage": "Nach dem Elfmeterschießen", "result": "R gewinnt" if tie.penalties_r else "O gewinnt", "p": 1.0 if tie.penalties_r else 0.0})
    return path


def decision_text(tie: S.Tie) -> str:
    who = "R (Gastgeber des Rückspiels)" if tie.winner == "R" else "O (Gastgeber des Hinspiels)"
    where = {
        "90": "nach 2 × 90 Minuten durch die Gesamttore", "away": "nach 2 × 90 Minuten durch die Auswärtstore",
        "et": "in der Verlängerung durch die Tore", "et_away": "in der Verlängerung durch ein Auswärtstor von O",
        "pen": "im Elfmeterschießen",
    }[tie.stage]
    return f"{who} kommt weiter, entschieden {where}."


# --- Probe mit Zufallsduellen -------------------------------------------------------------------------------------------------------------------

def probe(s: Settings, n: int = C.MC_N) -> dict:
    """n gewürfelte Duelle gegen die exakte Rechnung: Anteil, Standardfehler, exakter Wert, Abstand in Standardfehlern."""
    exact = analyse(s).outcome.p_r
    mc = S.monte_carlo(rates_of(s), s.away_rule, s.extra_time, n, s.seed)
    est = mc["R"] / n
    se = math.sqrt(exact * (1.0 - exact) / n)
    return {"n": n, "est": est, "se": se, "exact": exact, "z": (est - exact) / se if se > 0 else 0.0, "stages": mc["stages"]}


# --- Verdikte -----------------------------------------------------------------------------------------------------------------------------------

def verdict_advantage(a: Analysis) -> tuple[str, str]:
    """Kernfrage: Wie viel Vorteil hat der Gastgeber des Rückspiels, mit den Reglern der Seitenleiste?"""
    p, d = a.outcome.p_r, a.delta
    if not a.settings.extra_time:
        return "info", (f"Ohne Verlängerung entscheidet nach 2 × 90 Minuten nur die Summe der Tore (mit Regel zusätzlich die Auswärtstore), und der Ort der beiden Spiele ändert in diesem Modell nichts: "
                        f"das Heimrecht im Rückspiel ist null Prozentpunkte wert (Rundung ausgenommen). R kommt mit {pct(p)} weiter.")
    share = a.level_share
    if abs(d) < 0.005:
        return "info", (f"R kommt mit {pct(p)} weiter. Das Heimrecht im Rückspiel ist {pp(d)} wert, also weniger als 0,5 Prozentpunkte; "
                        f"die Verlängerung wird in {pct(share, 1)} der Duelle gespielt.")
    if d > 0:
        return "success", (f"R kommt mit {pct(p)} weiter; das Heimrecht im Rückspiel ist {pp(d)} wert. In diesem Modell entsteht der Vorteil allein in der Verlängerung im Stadion von R, "
                           f"die in {pct(share, 1)} der Duelle gespielt wird.")
    causes = []
    if a.settings.away_rule:
        causes.append("mit der Auswärtstorregel zählen die Verlängerungstore von O als Auswärtstore")
    if a.settings.lam_home < a.settings.lam_away:
        causes.append("das Heim-Mittel liegt unter dem Auswärts-Mittel, sodass die Verlängerung im Stadion von R eher O hilft")
    cause = (" Ursache: " + ", und ".join(causes) + ".") if causes else ""
    return "warning", (f"R kommt mit {pct(p)} weiter; das Heimrecht im Rückspiel ist hier ein Nachteil von {de(abs(100.0 * d))} Prozentpunkten.{cause} "
                       f"Die Verlängerung wird in {pct(share, 1)} der Duelle gespielt.")


def verdict_rule(a: Analysis) -> tuple[str, str]:
    """Was ändert die Auswärtstorregel (bei der gewählten Verlängerungs-Einstellung)?"""
    et = a.settings.extra_time
    off, on = row_of(a, False, et), row_of(a, True, et)
    dp = on["p_r"] - off["p_r"]
    word = "senkt" if dp < -0.00005 else "hebt" if dp > 0.00005 else "ändert nicht"
    change = f"Die Auswärtstorregel {word} die Chance von R" + ("" if word == "ändert nicht" else f" um {de(abs(100.0 * dp))} Prozentpunkte") + f" (ohne Regel {pct(off['p_r'])}, mit Regel {pct(on['p_r'])})."
    text = change + f" Der Wert des Rückspiel-Heimrechts geht von {pp(off['delta'])} auf {pp(on['delta'])}."
    if not et:
        text += " Ohne Verlängerung verschiebt die Regel nur, in welcher Stufe entschieden wird: Bei gleicher Summe gewinnen die Auswärtstore für beide Teams gleich oft."
    return "info", text


def verdict_sweep_home(rows: list[dict], break_even: float | None) -> tuple[str, str]:
    first, last = rows[0], rows[-1]
    text = (f"Heim-Mittel {de(first['lam_home'], 1)} gegen {de(last['lam_home'], 1)} (Auswärts {de(first['lam_away'], 1)} gegen {de(last['lam_away'], 1)}): "
            f"ohne Regel steigt der Wert des Rückspiel-Heimrechts von {pp(first['delta_et'])} auf {pp(last['delta_et'])}, mit Regel von {pp(first['delta_rule_et'])} auf {pp(last['delta_rule_et'])}.")
    if break_even is not None:
        text += f" Mit Regel wechselt er bei einem Heim-Mittel von etwa {de(break_even)} das Vorzeichen."
    n0 = sum(1 for r in rows if abs(r["delta_no_et"]) < 1e-9 and abs(r["delta_rule_no_et"]) < 1e-9)
    text += f" Ohne Verlängerung ist er in {n0} von {len(rows)} Zeilen null."
    return "info", text


def verdict_sweep_elo(rows: list[dict]) -> tuple[str, str]:
    first, last = rows[0], rows[-1]
    lower = sum(1 for r in rows if r["p_rule_et"] < r["p_et"])
    text = (f"Von Elo-Abstand {first['elo']} auf {last['elo']} sinkt der Wert des Rückspiel-Heimrechts ohne Regel von {pp(first['delta_et'])} auf {pp(last['delta_et'])} "
            f"(mit Regel von {pp(first['delta_rule_et'])} auf {pp(last['delta_rule_et'])}). Die Regel senkt die Chance des Rückspiel-Gastgebers in {lower} von {len(rows)} Zeilen.")
    return "info", text


def verdict_probe(p: dict) -> tuple[str, str]:
    ok = abs(p["z"]) <= 3.0
    text = (f"{p['n']} gewürfelte Duelle: R kommt in {pct(p['est'])} weiter (Standardfehler {pct(p['se'])}); die exakte Rechnung gibt {pct(p['exact'])}, "
            f"Abstand {de(abs(p['z']), 1)} Standardfehler.")
    return ("success", text + " Das liegt innerhalb von drei Standardfehlern.") if ok else ("warning", text + " Das liegt außerhalb von drei Standardfehlern.")
