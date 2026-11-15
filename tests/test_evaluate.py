"""The evaluation against the formulas and stated properties in Lieberum [2]."""

import math

from amazons.board import initial_position, parse_board
from amazons.bot.evaluate import (
    DEFAULT_EVAL,
    INF,
    EvalConfig,
    EvalParams,
    amazon_mobility,
    delta,
    evaluate,
    evaluate_components,
    local_c1,
    local_c2,
    malus,
    queen_distances,
    weights,
)


def test_delta_definition() -> None:
    assert delta(INF, INF, 0.1) == 0
    assert delta(3, 3, 0.1) == 0.1
    assert delta(2, 3, 0.1) == 1
    assert delta(3, 2, 0.1) == -1


def test_c1_examples_from_the_paper() -> None:
    # "(1,2) is rewarded by 0.5 points, (2,3) by 0.25, (1,3) by 0.75, (n,n) by 0"
    assert local_c1(1, 2) == 0.5
    assert local_c1(2, 3) == 0.25
    assert local_c1(1, 3) == 0.75
    assert local_c1(4, 4) == 0


def test_c2_is_clipped_difference_over_six() -> None:
    assert local_c2(2, 5) == 0.5
    assert local_c2(1, 20) == 1
    assert local_c2(20, 1) == -1
    assert local_c2(3, 3) == 0


def test_weights_are_a_partition_of_one_with_f1_decreasing() -> None:
    p = EvalParams()
    prev = 2.0
    for w in [0.0, 0.5, 1, 3, 10, 40, 200]:
        f = weights(w, p, 100)
        assert all(x >= 0 for x in f) and abs(sum(f) - 1) < 1e-12
        assert f[0] < prev  # monotonically decreasing
        prev = f[0]
    assert weights(0.0, p, 100)[0] == 1.0  # f1(0) = 1


def test_malus_properties_from_section_4() -> None:
    p = EvalParams()
    for y in [0, 1, 5, 20]:
        assert malus(0.0, y, p, 100) == 0  # f(0, y) = 0
    for y in [0, 2, 7]:
        assert (
            malus(10, y, p, 100) <= malus(20, y, p, 100) <= malus(50, y, p, 100)
        )  # non-decreasing in w
    for w in [1, 5, 20, 60]:
        ys = [malus(w, y, p, 100) for y in [0, 1, 2, 5, 10, 30]]
        assert ys == sorted(ys, reverse=True)  # non-increasing in alpha
        assert 2 * malus(w, 5, p, 100) < malus(w, 0, p, 100)  # 2 f(w, 5) < f(w, 0)
    assert (
        malus(60, 0, p, 100) >= 10
    )  # "a malus of at least 10 points" at the start of a 10x10 game


def test_filling_phase_has_w_zero_and_t_equals_t1() -> None:
    # two separate regions: no square is reachable by both players
    pos = parse_board(
        """
        W . # . B
        . . # . .
        # # # # #
        """
    )
    c = evaluate_components(pos)
    assert c["w"] == 0
    assert c["t"] == c["t1"]  # f1(0) = 1
    assert (
        c["t1"] == 3 - 3
    )  # 3 empty squares each side, white to move: kappa only on ties
    assert evaluate(pos) == c["value"]


def test_enclosed_amazon_has_alpha_zero_and_is_punished() -> None:
    open_pos = initial_position(10, 10)
    q2 = queen_distances(open_pos, 1)
    assert all(
        amazon_mobility(open_pos, sq, q2) > 0
        for sq in range(100)
        if open_pos.white >> sq & 1
    )
    # one white amazon sealed in a small pocket; the rest of the board is still contested
    board = parse_board(
        """
        . . . . . . . .
        . . . . W . . .
        . B . . . . . B
        . . . . . . . .
        . . . . . . . .
        # # # . . . . .
        W . # . . . . .
        . . # . . . . .
        """
    )
    q2 = queen_distances(board, 1)
    pocket = next(i for i in range(64) if board.white >> i & 1 and i // 8 <= 1)
    assert amazon_mobility(board, pocket, q2) == 0
    c = evaluate_components(board)
    assert c["w"] > 0 and c["m"] < -1  # the enclosed White amazon costs White


def _mirror(pos):  # flip rows, swap colours and the side to move
    from amazons.board import Position

    w, h = pos.width, pos.height
    cells = [(sq // w, sq % w) for sq in range(w * h)]

    def flip(mask: int) -> int:
        out = 0
        for r, c in cells:
            if mask >> (r * w + c) & 1:
                out |= 1 << ((h - 1 - r) * w + c)
        return out

    return Position(
        flip(pos.black), flip(pos.white), flip(pos.arrows), 1 - pos.turn, w, h
    )


def test_evaluation_is_antisymmetric_under_colour_swap() -> None:
    import random

    rng = random.Random(8)
    for size in (6, 10):
        pos = initial_position(size, size)
        for _ in range(14):
            pos = pos.apply(rng.choice(list(pos.moves())))
            assert math.isclose(evaluate(pos), -evaluate(_mirror(pos)), abs_tol=1e-9)
    # the start position of 10x10 is mirror symmetric, so without the tie bonus it is exactly 0
    zero_kappa = EvalConfig(params=EvalParams(kappa=0.0))
    assert abs(evaluate(initial_position(10, 10), zero_kappa)) < 1e-9
    assert DEFAULT_EVAL.use_mobility
