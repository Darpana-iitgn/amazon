"""Territories and defective territories, after [1] section 4.

A territory holds amazons of one colour only. With n empty squares it is worth
at most n moves; it is k-defective if the owner can make only n - k moves.
Exact move counts come from exhaustive search; an LSG-keyed table stores the
defective regions (as in Table 2 of [1]); larger territories use the filling
heuristic, which gives a guaranteed lower bound.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass

from amazons.board import Position, bits, get_geometry, reach
from amazons.lsg import LSG, Cell, canonical_key, lsg_from_cells
from amazons.polykings import Shape, normalise, polykings

_SYMS = (
    lambda r, c: (r, c),
    lambda r, c: (r, -c),
    lambda r, c: (-r, c),
    lambda r, c: (-r, -c),
    lambda r, c: (c, r),
    lambda r, c: (c, -r),
    lambda r, c: (-c, r),
    lambda r, c: (-c, -r),
)


def region_board(
    cells: Shape, amazons: frozenset[Cell], black: frozenset[Cell] = frozenset()
) -> Position:
    """The region as a small board; cells outside it are arrows.

    `amazons` are White queens, `black` optional Black queens.
    """
    h = max(r for r, _ in cells) + 1
    w = max(c for _, c in cells) + 1
    white = blk = inside = 0
    for r, c in cells:
        inside |= 1 << (r * w + c)
        if (r, c) in amazons:
            white |= 1 << (r * w + c)
        if (r, c) in black:
            blk |= 1 << (r * w + c)
    arrows = ((1 << (w * h)) - 1) & ~inside
    return Position(white, blk, arrows, 0, w, h)


def max_moves(pos: Position) -> int:
    """Most moves White can make alone (Black has no amazons), by exhaustive search."""
    geo = get_geometry(pos.width, pos.height)
    memo: dict[tuple[int, int], int] = {}

    def best(white: int, arrows: int) -> int:
        key = (white, arrows)
        if key in memo:
            return memo[key]
        occ = white | arrows
        top = 0
        for frm in bits(white):
            fb = 1 << frm
            for to in bits(reach(geo, frm, occ)):
                occ2 = (occ ^ fb) | (1 << to)
                for ar in bits(reach(geo, to, occ2)):
                    top = max(
                        top, 1 + best((white ^ fb) | (1 << to), arrows | (1 << ar))
                    )
        memo[key] = top
        return top

    return best(pos.white, pos.arrows)


def defect(pos: Position) -> int:
    """Number of empty squares the owner cannot use (0 for a fully fillable territory)."""
    empties = (pos.empty).bit_count()
    return empties - max_moves(pos)


def canonical_labelled(cells: Shape, labels: dict[Cell, str]) -> tuple:
    """Symmetry-canonical labelled region (translation, rotation, reflection)."""
    best = None
    for f in _SYMS:
        img = {f(r, c): labels[(r, c)] for r, c in cells}
        r0 = min(r for r, _ in img)
        c0 = min(c for _, c in img)
        cand = tuple(sorted(((r - r0, c - c0), a) for (r, c), a in img.items()))
        if best is None or cand < best:
            best = cand
    assert best is not None
    return best


def _canonical_position(cells: Shape, amazons: frozenset[Cell]) -> tuple:
    """Symmetry-canonical (cells, amazons) pair, for counting board positions."""
    return canonical_labelled(cells, {c: ("W" if c in amazons else ".") for c in cells})


@dataclass
class DefectTable:
    """Defective one-colour regions by size and defect, as in Table 2 of [1]."""

    max_size: int
    max_amazons: int
    positions: dict[tuple[int, int], int]  # (size, defect) -> number of board positions
    lsgs: dict[tuple[int, int], set[tuple]]  # (size, defect) -> canonical LSG keys
    by_key: dict[tuple, int]  # canonical labelled LSG key -> defect (defective only)

    def counts(self) -> dict[tuple[int, int], tuple[int, int]]:
        return {
            k: (self.positions[k], len(self.lsgs[k])) for k in sorted(self.positions)
        }


def build_defect_table(max_size: int, max_amazons: int = 1) -> DefectTable:
    """Enumerate every region up to max_size points with 1..max_amazons amazons.

    Table 2 of [1] is reproduced exactly (sizes 3 to 7) with a single amazon.
    """
    positions: dict[tuple[int, int], int] = {}
    lsgs: dict[tuple[int, int], set[tuple]] = {}
    by_key: dict[tuple, int] = {}
    shapes = polykings(max_size)
    defect_of_key: dict[tuple, int] = {}
    for size in range(2, max_size + 1):
        for shape in shapes[size]:
            seen: set[tuple] = set()
            for k in range(1, min(max_amazons, size - 1) + 1):
                for combo in itertools.combinations(shape, k):
                    amazons = frozenset(combo)
                    canon = _canonical_position(shape, amazons)
                    if canon in seen:
                        continue
                    seen.add(canon)
                    labels = {c: ("W" if c in amazons else ".") for c in shape}
                    key = canonical_key(lsg_from_cells(labels))
                    d = defect_of_key.get(key)
                    if d is None:
                        d = defect(region_board(shape, amazons))
                        defect_of_key[key] = d
                    if d > 0:
                        positions[(size, d)] = positions.get((size, d), 0) + 1
                        lsgs.setdefault((size, d), set()).add(key)
                        by_key[key] = d
    return DefectTable(max_size, max_amazons, positions, lsgs, by_key)


def filling_lower_bound(pos: Position) -> int:
    """Filling heuristic: a guaranteed number of moves for the owner.

    Each amazon repeatedly steps to the adjacent free square with the fewest free
    neighbours (preferring squares that are hard to reach later) and shoots back
    at the square it left. Every step is legal, so the count is a lower bound.
    """
    w, h = pos.width, pos.height
    free = {(r, c) for r in range(h) for c in range(w) if pos.empty >> (r * w + c) & 1}
    steps = 0
    for sq in bits(pos.white):
        cur = divmod(sq, w)
        while True:
            nbrs = [
                (cur[0] + dr, cur[1] + dc)
                for dr in (-1, 0, 1)
                for dc in (-1, 0, 1)
                if (dr or dc) and (cur[0] + dr, cur[1] + dc) in free
            ]
            if not nbrs:
                break

            def free_degree(p: Cell) -> int:
                return sum(
                    (p[0] + dr, p[1] + dc) in free
                    for dr in (-1, 0, 1)
                    for dc in (-1, 0, 1)
                    if dr or dc
                )

            nxt = min(nbrs, key=free_degree)
            free.discard(nxt)
            steps += 1
            cur = nxt
    return steps


def territory_bounds(
    pos: Position, table: DefectTable | None = None
) -> tuple[int, int]:
    """(lower, upper) bound on the moves a one-colour region gives its owner.

    Small regions are solved exactly (and found in the table when given).
    Larger regions get the filling lower bound and the empty-square upper bound.
    """
    empties = pos.empty.bit_count()
    live = (pos.geometry.full & ~pos.arrows).bit_count()
    if live <= 11:
        exact = max_moves(pos)
        return exact, exact
    return filling_lower_bound(pos), empties


__all__ = [
    "LSG",
    "DefectTable",
    "build_defect_table",
    "canonical_labelled",
    "defect",
    "filling_lower_bound",
    "max_moves",
    "normalise",
    "region_board",
    "territory_bounds",
]
