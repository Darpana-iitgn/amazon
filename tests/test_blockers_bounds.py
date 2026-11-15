from amazons.board import parse_board
from amazons.endgame.analyze import analyze
from amazons.endgame.blockers import find_blockers, partition_with_blockers


def test_blocker_in_a_corridor_splits_the_region() -> None:
    board = parse_board(
        """
        . . . W . . .
        # # # # # # #
        """
    )
    # a single white amazon in the middle of a 1x7 corridor walls off both halves
    part = partition_with_blockers(board)
    assert part.blockers == [10]  # top row of the 2x7 board: square 7 + 3
    assert len(part.regions) == 2
    assert sorted(part.owner.values()) == ["white", "white"]


def test_no_blocker_when_removal_does_not_split() -> None:
    board = parse_board(
        """
        . . .
        . W .
        . . B
        """
    )
    assert find_blockers(board) == []


def test_large_regions_get_bounds_and_a_sound_verdict() -> None:
    # white owns a big open territory, black a tiny one: bounds alone decide it
    board = parse_board(
        """
        W . . . . . . . .
        . . . . . . . . .
        . . . . . . . . .
        # # # # # # # # #
        B . # # # # # # #
        """
    )
    res = analyze(board, max_cells=6)
    assert not res["solved"] and res["verdict"] == "white wins"
    lo, hi = (float(x) for x in res["bounds"])
    assert lo > 0 and hi >= lo
