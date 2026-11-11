"""Canonical game values of Amazons positions (brute force, small regions only).

Left = White, Right = Black. The value of a position ignores the side to move.
Results are memoised on the symmetry-canonical position.
"""

from __future__ import annotations

from amazons.board import BLACK, WHITE, Position
from amazons.cgt.game import ZERO, Game, make
from amazons.symmetry import canonical_key

_VALUES: dict[tuple[int, int, int, int, int], Game] = {}


def position_game(pos: Position) -> Game:
    """Canonical-form game value of pos, with White as Left."""
    sym = Position(pos.white, pos.black, pos.arrows, WHITE, pos.width, pos.height)
    key = (*canonical_key(sym), pos.width * 1000 + pos.height)
    cached = _VALUES.get(key)
    if cached is not None:
        return cached
    lefts: list[Game] = []
    rights: list[Game] = []
    if sym.white:
        for m in sym.moves():
            lefts.append(position_game(sym.apply(m)))
    black_to_move = Position(
        pos.white, pos.black, pos.arrows, BLACK, pos.width, pos.height
    )
    if black_to_move.black:
        for m in black_to_move.moves():
            rights.append(position_game(black_to_move.apply(m)))
    value = make(lefts, rights) if (lefts or rights) else ZERO
    _VALUES[key] = value
    return value
