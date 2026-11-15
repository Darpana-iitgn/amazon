"""Enumeration of small regions: free 8-connected cell sets ("polykings").

Free means distinct up to translation, rotation and reflection, which is how
[1] counts regions that "fit on the board" in Table 1.
"""

from __future__ import annotations

from collections.abc import Iterable

Cell = tuple[int, int]
Shape = tuple[Cell, ...]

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


def normalise(cells: Iterable[Cell]) -> Shape:
    """Smallest translated image of the cell set over the 8 symmetries."""
    best: Shape | None = None
    cells = list(cells)
    for f in _SYMS:
        img = [f(r, c) for r, c in cells]
        r0 = min(r for r, _ in img)
        c0 = min(c for _, c in img)
        cand = tuple(sorted((r - r0, c - c0) for r, c in img))
        if best is None or cand < best:
            best = cand
    assert best is not None
    return best


def polykings(max_size: int) -> dict[int, list[Shape]]:
    """All free polykings of each size 1..max_size."""
    out: dict[int, list[Shape]] = {1: [((0, 0),)]}
    for n in range(2, max_size + 1):
        seen: set[Shape] = set()
        for shape in out[n - 1]:
            cells = set(shape)
            for r, c in shape:
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        cand = (r + dr, c + dc)
                        if (dr or dc) and cand not in cells:
                            seen.add(normalise(cells | {cand}))
        out[n] = sorted(seen)
    return out
