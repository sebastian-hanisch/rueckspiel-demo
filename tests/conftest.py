"""Gemeinsame Fixtures: Mini-Duelle, an denen jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rue_algorithm import Rates  # noqa: E402


@pytest.fixture
def only_home_goals():
    """Nur R trifft, nur im Rückspiel (Mittel 1,5): D = y22 >= 0, W = 0. Alles von Hand in Exponentialfunktionen auszudrücken."""
    return Rates(r_away=0.0, o_home=0.0, r_home=1.5, o_away=0.0)


@pytest.fixture
def only_o_away_goals():
    """Nur O trifft, nur im Rückspiel (Mittel 1,5): D = W = -x12 <= 0."""
    return Rates(r_away=0.0, o_home=0.0, r_home=0.0, o_away=1.5)


@pytest.fixture
def no_goals():
    """Es fallen nie Tore: nach 2 x 90 Minuten und in der Verlängerung steht es 0 : 0."""
    return Rates(0.0, 0.0, 0.0, 0.0)
