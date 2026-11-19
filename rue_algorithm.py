"""Kern der Demo (nur numpy): exakte Weiterkommens-Wahrscheinlichkeit eines Hin- und Rückspiel-Duells mit Poisson-Toren.

Namen: R = Gastgeber des **R**ückspiels, O = der **a**ndere (Gastgeber des Hinspiels). Vier unabhängige Torzahlen in den 2 × 90 Minuten:
  y21 (R im Hinspiel, auswärts), x11 (O im Hinspiel, daheim), y22 (R im Rückspiel, daheim), x12 (O im Rückspiel, auswärts).
Gesamt-Differenz D = (y21 + y22) − (x11 + x12), Auswärts-Differenz W = y21 − x12 (Auswärtstore von R minus die von O).
Dann ist H = D − W = y22 − x11 (Heim-Differenz), und W und H sind unabhängig, weil sie aus disjunkten Torzahlen bestehen: das Gitter (W, H) ist ein
äußeres Produkt zweier Differenz-Verteilungen (Faltung, ohne Schleife über vier Torzahlen).

Jede Regel ist eine eigene Funktion (DEMO-PLAYBOOK §1b): Torverteilung, Differenz-Faltung, die Entscheidung nach 2 × 90 Minuten, die Verlängerung, das Duell."""

from dataclasses import dataclass

import numpy as np

import rue_constants as C


@dataclass(frozen=True)
class Rates:
    """Mittlere Tore je Spiel (90 Minuten) der vier Torzahlen."""
    r_away: float   # R im Hinspiel (auswärts)
    o_home: float   # O im Hinspiel (daheim)
    r_home: float   # R im Rückspiel (daheim)
    o_away: float   # O im Rückspiel (auswärts)


def strength_split(elo: float) -> tuple[float, float]:
    """Torraten-Faktoren (R, O) aus dem Elo-Abstand d = Elo(R) − Elo(O): 10^(d/800) und 10^(−d/800). Annahme, keine Messung:
    das Torverhältnis ist 10^(d/400), das Produkt der Faktoren bleibt 1."""
    return 10.0 ** (elo / C.ELO_DIVISOR), 10.0 ** (-elo / C.ELO_DIVISOR)


def make_rates(lam_home: float, lam_away: float, elo: float) -> Rates:
    """Heim- und Auswärtsmittel gleich starker Teams mal Stärkefaktor des jeweiligen Teams."""
    s_r, s_o = strength_split(elo)
    return Rates(r_away=lam_away * s_r, o_home=lam_home * s_o, r_home=lam_home * s_r, o_away=lam_away * s_o)


def swapped(rates: Rates) -> Rates:
    """Dasselbe Duell, aber das andere Team hat das Rückspiel zu Hause (R und O tauschen die Rollen)."""
    return Rates(r_away=rates.o_away, o_home=rates.r_home, r_home=rates.o_home, o_away=rates.r_away)


def poisson_pmf(lam: float, eps: float = C.TAIL_EPS) -> np.ndarray:
    """Poisson-Wahrscheinlichkeiten 0, 1, 2, ... durch die Rekursion p_k = p_(k-1) · lam / k, abgeschnitten, sobald der Rest unter eps liegt.
    Der abgeschnittene Rest (1 − Summe) ist die Restmasse und wird nirgends verteilt."""
    if lam < 0:
        raise ValueError("Die Torrate darf nicht negativ sein")
    p = [float(np.exp(-lam))]
    total = p[0]
    k = 0
    while total < 1.0 - eps and k < C.MAX_K:
        k += 1
        p.append(p[-1] * lam / k)
        total += p[-1]
    return np.array(p)


def delta_pmf(k: int) -> np.ndarray:
    """Eine schon feststehende Torzahl k als Verteilung (alle Masse bei k)."""
    p = np.zeros(k + 1)
    p[k] = 1.0
    return p


def diff_pmf(p_plus: np.ndarray, p_minus: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Verteilung von X − Y für unabhängige X (p_plus) und Y (p_minus): Werte −(len(p_minus)−1) bis len(p_plus)−1 und ihre Wahrscheinlichkeiten."""
    probs = np.convolve(p_plus, p_minus[::-1])
    values = np.arange(len(probs)) - (len(p_minus) - 1)
    return values, probs


def decide_after_90(rates: Rates, away_rule: bool, leg1: tuple[int, int] | None = None) -> dict:
    """Entscheidung nach 2 × 90 Minuten: Massen {r90, o90, r_away, o_away, level}. level ist die Masse, die in die Verlängerung bzw. ins
    Elfmeterschießen geht. leg1 = (Tore von O, Tore von R) im Hinspiel, falls es schon gespielt ist."""
    if leg1 is None:
        p_o_home, p_r_away = poisson_pmf(rates.o_home), poisson_pmf(rates.r_away)
    else:
        p_o_home, p_r_away = delta_pmf(leg1[0]), delta_pmf(leg1[1])
    w_vals, p_w = diff_pmf(p_r_away, poisson_pmf(rates.o_away))
    h_vals, p_h = diff_pmf(poisson_pmf(rates.r_home), p_o_home)
    grid = p_w[:, None] * p_h[None, :]
    total = w_vals[:, None] + h_vals[None, :]
    wmat = np.broadcast_to(w_vals[:, None], grid.shape)
    tie = total == 0
    out = {"r90": float(grid[total > 0].sum()), "o90": float(grid[total < 0].sum())}
    if away_rule:
        out["r_away"] = float(grid[tie & (wmat > 0)].sum())
        out["o_away"] = float(grid[tie & (wmat < 0)].sum())
        out["level"] = float(grid[tie & (wmat == 0)].sum())
    else:
        out["r_away"] = out["o_away"] = 0.0
        out["level"] = float(grid[tie].sum())
    return out


def decide_extra_time(rates: Rates, away_rule: bool) -> dict:
    """Verlängerung im Stadion von R, gegeben dass nach 2 × 90 Minuten alles gleich ist: bedingte Anteile {r_goal, o_goal, o_away, pen}.
    Mit Auswärtstorregel zählen die Verlängerungstore von O als Auswärtstore (O ist dort Gast); R erzielt in der Verlängerung keine Auswärtstore.
    Bei gleichen Verlängerungstoren entscheidet dann ein Tor von O, ohne Tore folgt das Elfmeterschießen."""
    p_r = poisson_pmf(rates.r_home * C.ET_FRACTION)
    p_o = poisson_pmf(rates.o_away * C.ET_FRACTION)
    grid = p_r[:, None] * p_o[None, :]
    i_r = np.arange(len(p_r))[:, None]
    i_o = np.arange(len(p_o))[None, :]
    equal = i_r == i_o
    out = {"r_goal": float(grid[i_r > i_o].sum()), "o_goal": float(grid[i_r < i_o].sum())}
    if away_rule:
        out["o_away"] = float(grid[equal & (i_o > 0)].sum())
        out["pen"] = float(grid[equal & (i_o == 0)].sum())
    else:
        out["o_away"] = 0.0
        out["pen"] = float(grid[equal].sum())
    return out


@dataclass(frozen=True)
class Outcome:
    """Wahrscheinlichkeiten, mit denen R bzw. O auf welcher Stufe weiterkommt (Stufen: rue_constants.STAGES)."""
    by_stage: dict   # Stufe -> (Masse für R, Masse für O)

    @property
    def p_r(self) -> float:
        return sum(r for r, _ in self.by_stage.values())

    @property
    def p_o(self) -> float:
        return sum(o for _, o in self.by_stage.values())

    @property
    def restmass(self) -> float:
        """Was durch das Abschneiden der Torverteilungen fehlt: 1 − P(R) − P(O)."""
        return 1.0 - self.p_r - self.p_o

    def share(self, stage: str) -> float:
        r, o = self.by_stage[stage]
        return r + o


def tie_outcome(rates: Rates, away_rule: bool, extra_time: bool, leg1: tuple[int, int] | None = None, pen_p: float = C.PEN_P_HOME) -> Outcome:
    """Das ganze Duell: nach 2 × 90 Minuten, ggf. Auswärtstore, ggf. Verlängerung, dann Elfmeterschießen (R gewinnt mit pen_p)."""
    s = decide_after_90(rates, away_rule, leg1)
    level = s["level"]
    stages = {"90": (s["r90"], s["o90"]), "away": (s["r_away"], s["o_away"])}
    if extra_time:
        e = decide_extra_time(rates, away_rule)
        stages["et"] = (level * e["r_goal"], level * e["o_goal"])
        stages["et_away"] = (0.0, level * e["o_away"])
        pen = level * e["pen"]
    else:
        stages["et"] = (0.0, 0.0)
        stages["et_away"] = (0.0, 0.0)
        pen = level
    stages["pen"] = (pen * pen_p, pen * (1.0 - pen_p))
    return Outcome(stages)


def value_after_90(rates: Rates, away_rule: bool, extra_time: bool, d: int, w: int, pen_p: float = C.PEN_P_HOME) -> float:
    """P(R kommt weiter), wenn nach 2 × 90 Minuten Gesamt-Differenz d und Auswärts-Differenz w feststehen."""
    if d != 0:
        return 1.0 if d > 0 else 0.0
    if away_rule and w != 0:
        return 1.0 if w > 0 else 0.0
    return value_at_level(rates, away_rule, extra_time, pen_p)


def value_at_level(rates: Rates, away_rule: bool, extra_time: bool, pen_p: float = C.PEN_P_HOME) -> float:
    """P(R kommt weiter), wenn nach 2 × 90 Minuten alles gleich ist (Verlängerung, falls sie gespielt wird, dann Elfmeterschießen)."""
    if not extra_time:
        return pen_p
    e = decide_extra_time(rates, away_rule)
    return e["r_goal"] + pen_p * e["pen"]
