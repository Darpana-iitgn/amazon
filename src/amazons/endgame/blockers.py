"""Board partitioning with blockers, after [1] section 3.

Besides arrows, an amazon can wall off an area: if burning its square would split a
region, the amazon is a blocker. When it leaves, it can shoot an arrow back at its
origin, so the partition survives. This is a heuristic partition used for static
evaluation and bounds; it is not an exact game decomposition.
"""

from __future__ import annotations

from dataclasses import dataclass

from amazons.board import Position
from amazons.regions import Region, split_regions


@dataclass(frozen=True, slots=True)
class BlockerPartition:
    regions: list[Region]  # sub-regions with blocker squares treated as burnt
    blockers: list[int]  # squares of blocking amazons
    owner: dict[
        int, str
    ]  # index of a queenless sub-region -> "white" or "black" if a single
    # colour of blocker borders it (it can be filled by that blocker)


def _neighbours(sq: int, width: int, height: int) -> list[int]:
    r, c = divmod(sq, width)
    return [
        (r + dr) * width + c + dc
        for dr in (-1, 0, 1)
        for dc in (-1, 0, 1)
        if (dr or dc) and 0 <= r + dr < height and 0 <= c + dc < width
    ]


def find_blockers(pos: Position) -> list[int]:
    """Amazons whose square separates their region into two or more parts."""
    out = []
    base = {r.mask: r for r in split_regions(pos)}
    for region in base.values():
        for sq in range(pos.width * pos.height):
            if not (region.mask >> sq & 1) or not ((pos.white | pos.black) >> sq & 1):
                continue
            burnt = Position(
                pos.white & ~(1 << sq),
                pos.black & ~(1 << sq),
                pos.arrows | (1 << sq),
                pos.turn,
                pos.width,
                pos.height,
            )
            parts = [r for r in split_regions(burnt) if r.mask & region.mask]
            if len(parts) >= 2:
                out.append(sq)
    return sorted(out)


def partition_with_blockers(pos: Position) -> BlockerPartition:
    blockers = find_blockers(pos)
    bmask = sum(1 << b for b in blockers)
    burnt = Position(
        pos.white & ~bmask,
        pos.black & ~bmask,
        pos.arrows | bmask,
        pos.turn,
        pos.width,
        pos.height,
    )
    regions = split_regions(burnt)
    owner: dict[int, str] = {}
    for i, region in enumerate(regions):
        if region.white or region.black:
            continue
        colours = set()
        for b in blockers:
            if any(region.mask >> n & 1 for n in _neighbours(b, pos.width, pos.height)):
                colours.add("white" if pos.white >> b & 1 else "black")
        if len(colours) == 1:
            owner[i] = colours.pop()
    return BlockerPartition(regions, blockers, owner)
