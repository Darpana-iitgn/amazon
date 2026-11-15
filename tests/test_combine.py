import random

from amazons.endgame.combine import exact_margin, formula_margin


def test_knapsack_theory_matches_exhaustive_play() -> None:
    rng = random.Random(21)
    checked = 0
    for _ in range(600):
        comps = []
        for _ in range(rng.randint(1, 4)):
            if rng.random() < 0.4:
                comps.append(("i", rng.randint(-2, 3)))
            else:
                a = rng.randint(0, 4)
                comps.append(("z", a, a + 2 + rng.randint(0, 2)))
        for left_first in (True, False):
            f = formula_margin(comps, left_first)
            if f is None:
                continue
            assert f == exact_margin(comps, left_first), (comps, left_first)
            checked += 1
    assert checked > 500


def test_mirror_gives_right_wins() -> None:
    comps = [("i", -3), ("z", -6, -3)]
    f = formula_margin(comps, True)
    assert f is not None and f[0] == "right"
    assert f == exact_margin(comps, True)
