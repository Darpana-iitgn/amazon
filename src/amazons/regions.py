"""Split a position into independent regions.

A region is an 8-connected component of non-arrow squares (queens and empty
squares). Queens and arrows cannot cross between components, so the game is
the sum of the games on the components.
"""

from __future__ import annotations

from dataclasses import dataclass

from amazons.board import WHITE, Position, bits


@dataclass(frozen=True, slots=True)
class Region:
    mask: int  # squares of the region in the parent board
    white: int
    black: int
    empties: int  # number of empty squares

    @property
    def kind(self) -> str:
        """dead, white (territory), black (territory) or active."""
        if self.empties == 0 or (not self.white and not self.black):
            return "dead"
        if self.white and not self.black:
            return "white"
        if self.black and not self.white:
            return "black"
        return "active"


def _neighbour_masks(width: int, height: int) -> list[int]:
    out = []
    for sq in range(width * height):
        r, c = divmod(sq, width)
        m = 0
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if (dr or dc) and 0 <= r + dr < height and 0 <= c + dc < width:
                    m |= 1 << ((r + dr) * width + c + dc)
        out.append(m)
    return out


_NBR_CACHE: dict[tuple[int, int], list[int]] = {}


def split_regions(pos: Position) -> list[Region]:
    """Connected components of non-arrow squares."""
    key = (pos.width, pos.height)
    nbr = _NBR_CACHE.get(key) or _NBR_CACHE.setdefault(key, _neighbour_masks(*key))
    alive = pos.geometry.full & ~pos.arrows
    remaining = alive
    out: list[Region] = []
    while remaining:
        comp = remaining & -remaining
        frontier = comp
        while frontier:
            sq = (frontier & -frontier).bit_length() - 1
            frontier &= frontier - 1
            new = nbr[sq] & alive & ~comp
            comp |= new
            frontier |= new
        remaining &= ~comp
        occ = pos.white | pos.black
        out.append(
            Region(comp, comp & pos.white, comp & pos.black, (comp & ~occ).bit_count())
        )
    return out


def region_position(pos: Position, region: Region) -> Position:
    """The region alone, cropped to its bounding box (other squares are arrows)."""
    w = pos.width
    rows = [sq // w for sq in bits(region.mask)]
    cols = [sq % w for sq in bits(region.mask)]
    r0, r1, c0, c1 = min(rows), max(rows), min(cols), max(cols)
    bw, bh = c1 - c0 + 1, r1 - r0 + 1

    def crop(mask: int) -> int:
        out = 0
        for sq in bits(mask):
            out |= 1 << ((sq // w - r0) * bw + (sq % w - c0))
        return out

    inside = crop(region.mask)
    full = (1 << (bw * bh)) - 1
    return Position(
        crop(region.white), crop(region.black), full & ~inside, WHITE, bw, bh
    )
