import random

from amazons.board import initial_position, parse_board
from amazons.endgame.analyze import analyze
from amazons.fastsolve import FastSolver


def test_render_parse_roundtrip() -> None:
    rng = random.Random(4)
    pos = initial_position(5, 5)
    for _ in range(9):
        pos = pos.apply(rng.choice(list(pos.moves())))
    assert parse_board(pos.render(), pos.turn) == pos


def test_analyze_simple_split_board() -> None:
    board = """
    W . # . . B
    . . # . . .
    # # # # # #
    . . . . . .
    """
    res = analyze(parse_board(board))
    kinds = sorted(r["kind"] for r in res["regions"])
    assert kinds == ["black", "dead", "white"]
    assert res["solved"] and res["outcome"] in {"L", "R", "P", "N"}


def test_analyze_agrees_with_exact_solver() -> None:
    rng = random.Random(21)
    solver = FastSolver(5, 4, tt_bits=18)
    seen = 0
    for _ in range(200):
        pos = initial_position(5, 4)
        for _ in range(rng.randint(9, 14)):
            ms = list(pos.moves())
            if not ms:
                break
            pos = pos.apply(rng.choice(ms))
        res = analyze(pos, max_cells=12)
        if not res["solved"]:
            continue
        assert res["mover_wins"] == bool(solver.solve(pos)[0])
        seen += 1
    assert seen >= 20
