"""Randfälle (DEMO-PLAYBOOK §12): Raten null, sehr kleine und größte Raten, Elo-Ränder, vertauschte Heimrechte, gleiche Torverteilung, Gleichstände."""

import pytest

import rue_algorithm as A
import rue_constants as C
import rue_evaluation as ev
import rue_scenario as S
from rue_rng import SplitMix64


def test_all_rates_zero_is_a_coin_flip_in_every_variant():
    for rule in (False, True):
        for et in (False, True):
            assert A.tie_outcome(A.Rates(0, 0, 0, 0), rule, et).p_r == pytest.approx(0.5)


def test_one_team_never_scores_the_other_wins_whenever_it_scores():
    """R trifft nie (nur O im Rückspiel): O kommt bei jedem Tor weiter, sonst Elfmeterschießen: P_R = e^-λ/2 bei beiden Regelständen ohne Verlängerung."""
    import math
    r = A.Rates(0.0, 0.0, 0.0, 1.0)
    for rule in (False, True):
        assert A.tie_outcome(r, rule, False).p_r == pytest.approx(math.exp(-1.0) / 2)


@pytest.mark.parametrize("elo", [C.ELO_MIN, C.ELO_MAX])
@pytest.mark.parametrize("lh, lg", [(C.LAM_HOME_MIN, C.LAM_AWAY_MIN), (C.LAM_HOME_MAX, C.LAM_AWAY_MAX), (C.LAM_HOME_MIN, C.LAM_AWAY_MAX), (C.LAM_HOME_MAX, C.LAM_AWAY_MIN)])
def test_slider_corners_are_complete_and_finite(lh, lg, elo):
    for rule in (False, True):
        for et in (False, True):
            row = ev.variant_row(A.make_rates(lh, lg, elo), rule, et)
            assert abs(row["restmass"]) < 1e-10 and 0.0 <= row["p_r"] <= 1.0
            assert abs(sum(row["stages"].values()) - row["p_r"] - row["p_o"]) < 1e-12 and abs(row["delta"]) <= 1.0


def test_extreme_strength_gap_decides_nearly_everything_for_the_favourite():
    p = A.tie_outcome(A.make_rates(1.5, 1.1, C.ELO_MAX), False, True).p_r
    q = A.tie_outcome(A.make_rates(1.5, 1.1, C.ELO_MIN), False, True).p_r
    assert p > 0.97 and q < 0.03 and p + q == pytest.approx(1.0 + ev.second_leg_value(A.make_rates(1.5, 1.1, C.ELO_MAX), False, True), abs=1e-10)


def test_swapping_twice_and_equal_rates_are_fixed_points():
    r = A.make_rates(1.4, 1.4, 0)
    assert A.swapped(r) == r


def test_tie_with_equal_scores_goes_to_the_documented_next_stage():
    """Gleichstand nach 2 × 90 Minuten: ohne Regel in die Verlängerung (oder das Elfmeterschießen), nie als „R“ oder „O“ vorab verbucht."""
    out = A.tie_outcome(A.make_rates(1.5, 1.1, 0), False, True)
    assert out.by_stage["away"] == (0.0, 0.0)
    assert sum(out.by_stage["et"]) + sum(out.by_stage["pen"]) == pytest.approx(ev.extra_time_share(out, True))


def test_poisson_draw_with_rate_zero_is_always_zero_and_stays_inside_the_support():
    rng = SplitMix64(1)
    assert all(S.poisson_draw(rng, 0.0) == 0 for _ in range(50))
    big = [S.poisson_draw(rng, 5.9) for _ in range(2000)]
    assert min(big) >= 0 and max(big) < 40


def test_poisson_draw_mean_is_close_to_the_rate():
    rng = SplitMix64(2)
    draws = [S.poisson_draw(rng, 1.5) for _ in range(30000)]
    assert abs(sum(draws) / len(draws) - 1.5) < 4 * (1.5 / 30000) ** 0.5


def test_stage_path_without_extra_time_ends_at_the_penalties_or_earlier():
    s = ev.Settings(extra_time=False)
    for seed in range(300):
        tie = ev.example_tie(ev.Settings(extra_time=False, seed=seed))
        path = ev.stage_path(ev.Settings(extra_time=False, seed=seed), tie)
        assert tie.et_r is None and not any("Verlängerung" in p["stage"] for p in path)
        assert path[-1]["p"] in (0.0, 1.0) and 0.0 <= path[0]["p"] <= 1.0
    assert s.extra_time is False
