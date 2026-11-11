"""Board symmetries and canonical position keys.

Square boards have 8 symmetries, rectangular boards 4 (identity, two flips,
180 degree rotation). Bitboards are permuted with per-byte lookup tables.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import cache

from amazons.board import Position

Key = tuple[int, int, int, int]  # (white, black, arrows, turn) after canonicalisation


def _transforms(width: int, height: int) -> list[list[int]]:
    """Square maps old->new for each symmetry."""
    maps: list[list[int]] = []

    def build(f: Callable[[int, int], int]) -> list[int]:
        return [f(*divmod(sq, width)) for sq in range(width * height)]

    w, h = width, height
    maps.append(build(lambda r, c: r * w + c))
    maps.append(build(lambda r, c: r * w + (w - 1 - c)))
    maps.append(build(lambda r, c: (h - 1 - r) * w + c))
    maps.append(build(lambda r, c: (h - 1 - r) * w + (w - 1 - c)))
    if w == h:
        maps.append(build(lambda r, c: c * w + r))
        maps.append(build(lambda r, c: c * w + (h - 1 - r)))
        maps.append(build(lambda r, c: (w - 1 - c) * w + r))
        maps.append(build(lambda r, c: (w - 1 - c) * w + (h - 1 - r)))
    return maps


@cache
def _tables(width: int, height: int) -> tuple[tuple[tuple[int, ...], ...], ...]:
    """tables[t][chunk][byte] -> permuted mask."""
    cells = width * height
    nchunks = (cells + 7) // 8
    out = []
    for m in _transforms(width, height):
        per_chunk = []
        for ch in range(nchunks):
            tab = [0] * 256
            for byte in range(256):
                mask = 0
                for i in range(8):
                    if byte >> i & 1:
                        sq = ch * 8 + i
                        if sq < cells:
                            mask |= 1 << m[sq]
                tab[byte] = mask
            per_chunk.append(tuple(tab))
        out.append(tuple(per_chunk))
    return tuple(out)


def permute(mask: int, table: tuple[tuple[int, ...], ...]) -> int:
    out = 0
    ch = 0
    while mask:
        out |= table[ch][mask & 0xFF]
        mask >>= 8
        ch += 1
    return out


def canonical_key(pos: Position) -> Key:
    """Lexicographically smallest image of the position under board symmetry."""
    best: Key | None = None
    for table in _tables(pos.width, pos.height):
        k = (
            permute(pos.white, table),
            permute(pos.black, table),
            permute(pos.arrows, table),
            pos.turn,
        )
        if best is None or k < best:
            best = k
    assert best is not None
    return best


def symmetric_images(pos: Position) -> list[Position]:
    """All symmetric images of pos (used in tests)."""
    return [
        Position(
            permute(pos.white, t),
            permute(pos.black, t),
            permute(pos.arrows, t),
            pos.turn,
            pos.width,
            pos.height,
        )
        for t in _tables(pos.width, pos.height)
    ]
