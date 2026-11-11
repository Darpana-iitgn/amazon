import random

from amazons.board import initial_position, make_position
from amazons.fastsolve import FastSolver
from amazons.symmetry import canonical_key


def reference_wins(pos, tt):
    key = canonical_key(pos)
    if key not in tt:
        tt[key] = any(not reference_wins(pos.apply(m), tt) for m in pos.moves())
    return tt[key]


def test_4x4_second_player_win() -> None:
    solver = FastSolver(4, 4, tt_bits=20)
    res, move = solver.solve(initial_position(4, 4))
    assert res == 0 and move is None


def test_matches_reference_on_random_positions() -> None:
    rng = random.Random(7)
    solver = FastSolver(4, 4, tt_bits=18)
    ref: dict = {}
    for _ in range(25):
        pos = initial_position(4, 4)
        for _ in range(rng.randint(2, 9)):
            ms = list(pos.moves())
            if not ms:
                break
            pos = pos.apply(rng.choice(ms))
        res, move = solver.solve(pos)
        assert res == int(reference_wins(pos, ref))
        if res == 1:
            assert move is not None
            frm, to, ar = move & 0xFF, (move >> 8) & 0xFF, (move >> 16) & 0xFF
            assert not reference_wins(pos.apply((frm, to, ar)), ref)


def test_symmetric_start_positions_agree() -> None:
    # a 4x5 board start must produce the same result regardless of tt size
    a = FastSolver(4, 5, tt_bits=18).solve(
        initial_position(4, 5), node_limit=3_000_000
    )[0]
    b = FastSolver(4, 5, tt_bits=20).solve(
        initial_position(4, 5), node_limit=3_000_000
    )[0]
    assert a == b
    assert make_position(4, 5, [(0, 1)], [(4, 2)]).width == 4
