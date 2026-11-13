"""Bitboard Amazons: geometry, move generation and normal-play terminal test.

Square index = row * width + col, row 0 is the bottom rank. A position is three
bitboards (white queens, black queens, arrows) and the side to move.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from functools import cache

# (drow, dcol) for the 8 queen directions.
DIRECTIONS: tuple[tuple[int, int], ...] = (
    (1, 0),
    (-1, 0),
    (0, 1),
    (0, -1),
    (1, 1),
    (1, -1),
    (-1, 1),
    (-1, -1),
)

Move = tuple[int, int, int]  # (from, to, arrow)
WHITE, BLACK = 0, 1


@dataclass(frozen=True, slots=True)
class Geometry:
    """Precomputed ray masks for a board size."""

    width: int
    height: int
    cells: int
    full: int
    # per direction: (ray masks indexed by square, True if indices increase)
    dirs: tuple[tuple[tuple[int, ...], bool], ...]


@cache
def get_geometry(width: int, height: int) -> Geometry:
    cells = width * height
    dirs: list[tuple[tuple[int, ...], bool]] = []
    for dr, dc in DIRECTIONS:
        rays: list[int] = []
        for sq in range(cells):
            r, c = divmod(sq, width)
            mask = 0
            r += dr
            c += dc
            while 0 <= r < height and 0 <= c < width:
                mask |= 1 << (r * width + c)
                r += dr
                c += dc
            rays.append(mask)
        dirs.append((tuple(rays), dr * width + dc > 0))
    return Geometry(width, height, cells, (1 << cells) - 1, tuple(dirs))


def reach(geo: Geometry, sq: int, occ: int) -> int:
    """Squares a queen on sq can slide to, given occupied mask occ."""
    out = 0
    for rays, positive in geo.dirs:
        ray = rays[sq]
        if not ray:
            continue
        blockers = ray & occ
        if blockers:
            if positive:
                b = (blockers & -blockers).bit_length() - 1
            else:
                b = blockers.bit_length() - 1
            # squares up to and including the blocker, minus the blocker
            out |= (ray ^ rays[b]) & ~(1 << b)
        else:
            out |= ray
    return out


def bits(mask: int) -> Iterator[int]:
    """Yield indices of set bits, lowest first."""
    while mask:
        low = mask & -mask
        yield low.bit_length() - 1
        mask ^= low


@dataclass(frozen=True, slots=True)
class Position:
    white: int
    black: int
    arrows: int
    turn: int
    width: int
    height: int

    @property
    def geometry(self) -> Geometry:
        return get_geometry(self.width, self.height)

    @property
    def occupied(self) -> int:
        return self.white | self.black | self.arrows

    @property
    def empty(self) -> int:
        return self.geometry.full & ~self.occupied

    def queens(self, side: int) -> int:
        return self.white if side == WHITE else self.black

    def moves(self) -> Iterator[Move]:
        """All legal (from, to, arrow) moves for the side to move."""
        geo = self.geometry
        occ = self.occupied
        for frm in bits(self.queens(self.turn)):
            from_bit = 1 << frm
            for to in bits(reach(geo, frm, occ)):
                occ2 = (occ ^ from_bit) | (1 << to)
                for arrow in bits(reach(geo, to, occ2)):
                    yield frm, to, arrow

    def has_move(self) -> bool:
        """True if the side to move has at least one legal move."""
        geo = self.geometry
        occ = self.occupied
        for frm in bits(self.queens(self.turn)):
            if reach(geo, frm, occ):
                # any queen move leaves a square to shoot at (the origin)
                return True
        return False

    def count_moves(self) -> int:
        geo = self.geometry
        occ = self.occupied
        total = 0
        for frm in bits(self.queens(self.turn)):
            from_bit = 1 << frm
            for to in bits(reach(geo, frm, occ)):
                occ2 = (occ ^ from_bit) | (1 << to)
                total += reach(geo, to, occ2).bit_count()
        return total

    def apply(self, move: Move) -> Position:
        frm, to, arrow = move
        flip = (1 << frm) | (1 << to)
        arrows = self.arrows | (1 << arrow)
        if self.turn == WHITE:
            return Position(
                self.white ^ flip, self.black, arrows, BLACK, self.width, self.height
            )
        return Position(
            self.white, self.black ^ flip, arrows, WHITE, self.width, self.height
        )

    def is_terminal(self) -> bool:
        """Normal play: the side to move loses if it has no move."""
        return not self.has_move()

    def winner(self) -> int | None:
        """Winning side if terminal, else None."""
        if self.is_terminal():
            return BLACK if self.turn == WHITE else WHITE
        return None

    def render(self) -> str:
        rows = []
        for r in range(self.height - 1, -1, -1):
            row = []
            for c in range(self.width):
                b = 1 << (r * self.width + c)
                row.append(
                    "W"
                    if self.white & b
                    else "B"
                    if self.black & b
                    else "#"
                    if self.arrows & b
                    else "."
                )
            rows.append(" ".join(row))
        return "\n".join(rows)


def make_position(
    width: int,
    height: int,
    white: list[tuple[int, int]],
    black: list[tuple[int, int]],
    turn: int = WHITE,
) -> Position:
    """Build a position from (row, col) queen coordinates."""
    wm = sum(1 << (r * width + c) for r, c in white)
    bm = sum(1 << (r * width + c) for r, c in black)
    return Position(wm, bm, 0, turn, width, height)


def initial_position(width: int = 10, height: int = 10) -> Position:
    """Standard start position.

    10x10 uses the official layout. Smaller boards put queens on the two edge
    squares next to each corner (the (1,2) points of [1]): White on both
    bottom corners, Black on both top corners. This reproduces the 410 root
    moves and the B1/D1 and E5 queens in the 5x6 line of Song and Mueller.
    """
    if (width, height) == (10, 10):
        white = [(3, 0), (0, 3), (0, 6), (3, 9)]
        black = [(6, 0), (9, 3), (9, 6), (6, 9)]
        return make_position(10, 10, white, black)
    white, black = [], []
    for i, (row, col, drow, dcol) in enumerate(
        [
            (0, 0, 1, 1),
            (0, width - 1, 1, -1),
            (height - 1, 0, -1, 1),
            (height - 1, width - 1, -1, -1),
        ]
    ):
        squares = [(row, col + dcol), (row + drow, col)]
        (white if i < 2 else black).extend(squares)
    return make_position(width, height, white, black)


def square_name(sq: int, width: int) -> str:
    """Chess-style square name: file letter from the left, rank from the bottom."""
    return f"{chr(97 + sq % width)}{sq // width + 1}"


def move_to_str(move: Move, width: int) -> str:
    """Notation shared with the web client, e.g. 'd1-d4xd7'."""
    frm, to, arrow = move
    return f"{square_name(frm, width)}-{square_name(to, width)}x{square_name(arrow, width)}"


def parse_board(text: str, turn: int = WHITE) -> Position:
    """Inverse of Position.render(): rows top to bottom; W white, B black, # arrow, . empty."""
    rows = [line.split() for line in text.strip().splitlines() if line.strip()]
    height, width = len(rows), len(rows[0])
    if any(len(r) != width for r in rows):
        raise ValueError("rows have different lengths")
    white = black = arrows = 0
    for i, row in enumerate(rows):
        for col, ch in enumerate(row):
            bit = 1 << ((height - 1 - i) * width + col)
            if ch == "W":
                white |= bit
            elif ch == "B":
                black |= bit
            elif ch == "#":
                arrows |= bit
            elif ch != ".":
                raise ValueError(f"unknown cell {ch!r}")
    return Position(white, black, arrows, turn, width, height)
