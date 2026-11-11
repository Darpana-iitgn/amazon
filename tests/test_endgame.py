import random
from fractions import Fraction

from amazons.board import WHITE, Position, initial_position
from amazons.cgt import integer, make
from amazons.endgame.values import (
    classify,
    mover_wins,
    number_value,
    simplest_between,
    stops,
)
from amazons.fastsolve import FastSolver
from amazons.lsg import lsg_key
from amazons.regions import region_position, split_regions


def test_regions_split_and_kinds() -> None:
    # 1x7: W . # . . B .  -> regions {W .}, {. . B .}
    pos = Position(1, 1 << 5, 1 << 2, WHITE, 7, 1)
    kinds = sorted(r.kind for r in split_regions(pos))
    assert kinds == ["black", "white"]
    assert sum(r.empties for r in split_regions(pos)) == 4


def test_lsg_merges_equivalent_shapes() -> None:
    # same 1x3 corridor with a white queen, placed at different spots in different boards
    a = Position(1, 0, 0, WHITE, 3, 1)
    ra = region_position(a, split_regions(a)[0])
    # a 3x1 vertical column is the same line graph as a 1x3 row
    c = Position(1, 0, 0, WHITE, 1, 3)
    rc = region_position(c, split_regions(c)[0])
    assert lsg_key(ra) == lsg_key(rc)


def test_simplest_number_rule() -> None:
    assert simplest_between(Fraction(-1), Fraction(1)) == 0
    assert simplest_between(Fraction(0), Fraction(5)) == 1
    assert simplest_between(Fraction(1), Fraction(2)) == Fraction(3, 2)
    assert simplest_between(Fraction(-3), Fraction(-1)) == -2
    assert simplest_between(None, Fraction(-2)) == -3
    assert simplest_between(Fraction(4), None) == 5


def test_number_and_zugzwang_classification() -> None:
    assert number_value(integer(3)) == 3
    half = make([integer(0)], [integer(1)])
    assert number_value(half) == Fraction(1, 2)
    switch = make([integer(2)], [integer(-2)])
    assert number_value(switch) is None
    assert classify(switch) == "hot"
    assert stops(switch) == (2, -2)
    zug = make([integer(-1)], [integer(1)])  # equals 0, both moves worsen
    assert classify(zug) == "number"  # canonical form of 0 has no options


def test_region_sums_match_exact_solver() -> None:
    """Late-game positions on 5x4: sum of region values must give the true winner."""
    rng = random.Random(5)
    solver = FastSolver(5, 4, tt_bits=20)
    checked = 0
    for _ in range(400):
        pos = initial_position(5, 4)
        for _ in range(rng.randint(8, 14)):
            ms = list(pos.moves())
            if not ms:
                break
            pos = pos.apply(rng.choice(ms))
        verdict = mover_wins(pos, max_cells=12)
        if verdict is None:
            continue
        exact, _ = solver.solve(pos)
        assert verdict == bool(exact), pos.render()
        checked += 1
    assert checked >= 40
