"""Szenario: ein Duell würfeln (Zufallsduelle mit dem SplitMix64-Strom der Demo) und das wachsende Beispiel daraus.

Die Torzahlen kommen per Inversion der Verteilungsfunktion aus einer Gleichverteilten (monoton in der Rate). Die Tabelle der Verteilungsfunktion
rechnet mit `decimal` für p0 = exp(−Rate) und danach mit IEEE-Rechenschritten (+, ·, /), die auf jeder Plattform dieselben Bits geben:
gleiche Reglerwerte und gleicher Zufalls-Seed ergeben dasselbe Duell."""

import bisect
import decimal
from dataclasses import dataclass
from functools import lru_cache

import rue_algorithm as A
import rue_constants as C
from rue_rng import SplitMix64

_CTX = decimal.Context(prec=45)


@lru_cache(maxsize=512)
def _cdf(lam: float) -> tuple[float, ...]:
    """Verteilungsfunktion der Poisson-Verteilung bis zu einem Rest von höchstens TAIL_EPS."""
    p = float(_CTX.exp(decimal.Decimal(-lam)))
    total = p
    cdf = [total]
    k = 0
    while total < 1.0 - C.TAIL_EPS and k < C.MAX_K:
        k += 1
        p = p * lam / k
        total += p
        cdf.append(total)
    return tuple(cdf)


def poisson_draw(rng: SplitMix64, lam: float) -> int:
    """Poisson-verteilte Zahl per Inversion: die kleinste Torzahl k mit u < F(k); ein u über der letzten Stufe (Rest unter TAIL_EPS) gibt die höchste Stufe."""
    cdf = _cdf(float(lam))
    return min(bisect.bisect_right(cdf, rng.random()), len(cdf) - 1)


@dataclass(frozen=True)
class Tie:
    """Ein gewürfeltes Duell. Tore je Spiel: (Tore von O, Tore von R) im Hinspiel, (Tore von R, Tore von O) im Rückspiel."""
    leg1_o: int
    leg1_r: int
    leg2_r: int
    leg2_o: int
    et_r: int | None        # None: keine Verlängerung gespielt
    et_o: int | None
    penalties_r: bool | None  # None: kein Elfmeterschießen; True: R gewinnt es
    stage: str              # Stufe der Entscheidung (rue_constants.STAGES)
    winner: str             # "R" oder "O"

    @property
    def diff(self) -> int:
        """Gesamt-Differenz nach 2 × 90 Minuten (R minus O)."""
        return (self.leg1_r + self.leg2_r) - (self.leg1_o + self.leg2_o)

    @property
    def away_diff(self) -> int:
        """Auswärtstore von R (Hinspiel) minus Auswärtstore von O (Rückspiel), nach 2 × 90 Minuten."""
        return self.leg1_r - self.leg2_o


def simulate_tie(rates: A.Rates, away_rule: bool, extra_time: bool, rng: SplitMix64) -> Tie:
    """Würfelt Hinspiel, Rückspiel, nötigenfalls Verlängerung und Elfmeterschießen, in dieser festen Reihenfolge der Ziehungen."""
    x11 = poisson_draw(rng, rates.o_home)
    y21 = poisson_draw(rng, rates.r_away)
    y22 = poisson_draw(rng, rates.r_home)
    x12 = poisson_draw(rng, rates.o_away)
    d, w = (y21 + y22) - (x11 + x12), y21 - x12
    base = dict(leg1_o=x11, leg1_r=y21, leg2_r=y22, leg2_o=x12)
    if d != 0:
        return Tie(**base, et_r=None, et_o=None, penalties_r=None, stage="90", winner="R" if d > 0 else "O")
    if away_rule and w != 0:
        return Tie(**base, et_r=None, et_o=None, penalties_r=None, stage="away", winner="R" if w > 0 else "O")
    e_r = e_o = None
    if extra_time:
        e_r = poisson_draw(rng, rates.r_home * C.ET_FRACTION)
        e_o = poisson_draw(rng, rates.o_away * C.ET_FRACTION)
        if e_r != e_o:
            return Tie(**base, et_r=e_r, et_o=e_o, penalties_r=None, stage="et", winner="R" if e_r > e_o else "O")
        if away_rule and e_o > 0:
            return Tie(**base, et_r=e_r, et_o=e_o, penalties_r=None, stage="et_away", winner="O")
    r_wins = rng.random() < C.PEN_P_HOME
    return Tie(**base, et_r=e_r, et_o=e_o, penalties_r=r_wins, stage="pen", winner="R" if r_wins else "O")


def monte_carlo(rates: A.Rates, away_rule: bool, extra_time: bool, n: int, seed: int) -> dict:
    """n gewürfelte Duelle: Zahl der Duelle je Stufe und Sieger. Ergebnis {"n": n, "R": Zahl, "O": Zahl, "stages": {Stufe: (R, O)}}."""
    rng = SplitMix64(seed)
    stages = {s: [0, 0] for s in C.STAGES}
    for _ in range(n):
        t = simulate_tie(rates, away_rule, extra_time, rng)
        stages[t.stage][0 if t.winner == "R" else 1] += 1
    r = sum(v[0] for v in stages.values())
    return {"n": n, "R": r, "O": n - r, "stages": {s: tuple(v) for s, v in stages.items()}}
