from fractions import Fraction

from amazons.endgame.zugzwang import (
    SimpleZugzwang,
    find_small_zugzwangs,
    knapsack_best_set,
    retreat_or_trade,
    simple_zugzwang_from_options,
    zugzwangs_to_save,
)


def test_simplicity_rule_examples_from_the_paper() -> None:
    # "-2|1 = 0, -10|-2 = -3 and 3|6 = 4"
    z0 = simple_zugzwang_from_options(-2, 1)
    z1 = simple_zugzwang_from_options(-10, -2)
    assert z0 is not None and z0.value == 0
    assert z1 is not None and z1.value == -3
    z = simple_zugzwang_from_options(3, 6)
    assert z is not None and z.value == 4 and z.gain == 1
    assert simple_zugzwang_from_options(3, 4) is None  # a < b - 1 fails
    assert simple_zugzwang_from_options(3, 5) is not None


def test_retreat_or_trade_figure_16() -> None:
    r = retreat_or_trade(w=8, b=9, c=3)
    assert (r.b1, r.b2, r.w1, r.w2) == (-3, -6, 5, 7)
    assert r.value == 0  # G = {-3,-6|5,7} = 0
    r2 = retreat_or_trade(w=8, b=5, c=3)
    assert r2.b2 == -6 and r2.b1 == -7 and r2.b2 > r2.b1  # trading dominates retreating


def test_knapsack_matches_brute_force() -> None:
    import itertools
    import random

    rng = random.Random(3)
    for _ in range(60):
        items = [
            (rng.randint(1, 6), rng.randint(0, 5)) for _ in range(rng.randint(0, 8))
        ]
        cap = rng.randint(0, 14)
        best = max(
            (
                sum(items[i][1] for i in sub)
                for r in range(len(items) + 1)
                for sub in itertools.combinations(range(len(items)), r)
                if sum(items[i][0] for i in sub) <= cap
            ),
            default=0,
        )
        got, chosen = knapsack_best_set(items, cap)
        assert got == best
        assert (
            sum(items[i][0] for i in chosen) <= cap
            and sum(items[i][1] for i in chosen) == got
        )


def test_zugzwangs_to_save_uses_k_equals_total_minus_one() -> None:
    zs = [
        SimpleZugzwang(2, 6, Fraction(3)),  # z=3 gain 2
        SimpleZugzwang(0, 5, Fraction(1)),  # z=1 gain 3
        SimpleZugzwang(1, 4, Fraction(2)),  # z=2 gain 1
    ]
    gain, idx = zugzwangs_to_save(total=5, zugzwangs=zs, winner_to_move=True)  # k = 4
    assert gain == 5 and idx == [0, 1]  # z=3 and z=1 fit in k=4: gain 2 + 3


def test_four_smallest_zugzwang_regions_have_size_6() -> None:
    from amazons.lsg import canonical_key, lsg_from_cells

    res = find_small_zugzwangs(6, profitable_only=True)
    assert all(not res[n] for n in range(2, 6))
    black = {canonical_key(lsg_from_cells(lab)) for _, lab, z in res[6] if z.a >= 1}
    white = {canonical_key(lsg_from_cells(lab)) for _, lab, z in res[6] if z.b <= -1}
    assert len(black) == 4 and len(white) == 4
