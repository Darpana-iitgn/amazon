import random

from amazons.board import initial_position
from amazons.fastsolve import FastSolver


def test_bounds_agree_with_plain_search() -> None:
    """Static bounds must never change a result."""
    rng = random.Random(11)
    plain = FastSolver(4, 4, tt_bits=18)
    bounded = FastSolver(4, 4, tt_bits=18)
    cutoffs = 0
    for _ in range(40):
        pos = initial_position(4, 4)
        for _ in range(rng.randint(2, 10)):
            ms = list(pos.moves())
            if not ms:
                break
            pos = pos.apply(rng.choice(ms))
        a, _ = plain.solve(pos, bound_arrows=-1)
        b, _ = bounded.solve(pos, bound_arrows=0)
        assert a == b
        cutoffs = int(bounded.stats[4])
    assert cutoffs > 0


def test_bounds_agree_on_5x4_start() -> None:
    a, _ = FastSolver(5, 4, tt_bits=22).solve(initial_position(5, 4), bound_arrows=-1)
    s = FastSolver(5, 4, tt_bits=22)
    b, _ = s.solve(initial_position(5, 4), bound_arrows=0)
    assert a == b == 1
