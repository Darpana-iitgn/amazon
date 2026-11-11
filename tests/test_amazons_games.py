from amazons.board import WHITE, Position
from amazons.cgt import ZERO, add, equal, outcome
from amazons.cgt.amazons_games import position_game
from amazons.cgt.game import is_integer


def line(cells: str) -> Position:
    """1xN board: W, B queens, # arrows, . empty."""
    w = b = a = 0
    for i, c in enumerate(cells):
        if c == "W":
            w |= 1 << i
        elif c == "B":
            b |= 1 << i
        elif c == "#":
            a |= 1 << i
    return Position(w, b, a, WHITE, len(cells), 1)


def test_corridor_territories() -> None:
    assert is_integer(position_game(line("W..."))) == 3
    assert is_integer(position_game(line("B..."))) == -3
    assert position_game(line("W")) is ZERO


def test_value_is_sum_of_separated_regions() -> None:
    whole = position_game(line("W.#..B"))
    parts = add(position_game(line("W.")), position_game(line("..B")))
    assert equal(whole, parts)
    assert is_integer(whole) == 1 - 2


def test_shared_corridor_is_hot() -> None:
    g = position_game(line("W..B"))
    assert outcome(g) in {"N", "P"}


def test_defective_territory_exists() -> None:
    """Some one-queen territory has fewer moves than empty squares."""
    found = False
    for w, h in [(2, 2), (3, 2), (3, 3)]:
        cells = w * h
        for q in range(cells):
            for arrows in range(1 << cells):
                if arrows >> q & 1:
                    continue
                pos = Position(1 << q, 0, arrows, WHITE, w, h)
                empties = cells - 1 - arrows.bit_count()
                v = is_integer(position_game(pos))
                assert v is not None and v <= empties
                found |= v < empties
    assert found
