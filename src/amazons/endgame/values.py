"""Region values (canonical CGT games) with an LSG-keyed cache, and sums."""

from __future__ import annotations

from fractions import Fraction

from amazons.board import BLACK, WHITE, Position
from amazons.cgt import ZERO, Game, add, outcome
from amazons.cgt.amazons_games import position_game
from amazons.lsg import lsg_key
from amazons.regions import Region, region_position, split_regions

_CACHE: dict[tuple, Game] = {}


def region_value(pos: Position, region: Region) -> Game:
    """Game value of one region; isomorphic regions share a cache entry."""
    if region.kind == "dead":
        return ZERO
    sub = region_position(pos, region)
    key = lsg_key(sub)
    g = _CACHE.get(key)
    if g is None:
        g = position_game(sub)
        _CACHE[key] = g
    return g


def position_value(pos: Position, max_cells: int = 14) -> Game | None:
    """Sum of region values, or None if a region has more than max_cells live squares."""
    total = ZERO
    for region in split_regions(pos):
        if region.kind == "dead":
            continue
        if region.mask.bit_count() > max_cells:
            return None
        total = add(total, region_value(pos, region))
    return total


def mover_wins(pos: Position, max_cells: int = 14) -> bool | None:
    """Exact winner by region sums, or None if some region is too large."""
    g = position_value(pos, max_cells)
    if g is None:
        return None
    oc = outcome(g)
    if pos.turn == WHITE:  # White = Left
        return oc in ("L", "N")
    return oc in ("R", "N")


# ---- numbers, stops and classification -------------------------------------

_NUM: dict[int, Fraction | None] = {}


def number_value(g: Game) -> Fraction | None:
    """Value of g if it is a number, else None (g canonical)."""
    if g.id in _NUM:
        return _NUM[g.id]
    ls = [number_value(x) for x in g.left]
    rs = [number_value(x) for x in g.right]
    res: Fraction | None
    if any(x is None for x in ls) or any(x is None for x in rs):
        res = None
    else:
        lo = max((x for x in ls if x is not None), default=None)
        hi = min((x for x in rs if x is not None), default=None)
        if lo is not None and hi is not None and lo >= hi:
            res = None
        else:
            res = simplest_between(lo, hi)
    _NUM[g.id] = res
    return res


def simplest_between(lo: Fraction | None, hi: Fraction | None) -> Fraction:
    """Simplicity rule: simplest number x with lo < x < hi (either bound optional)."""
    if lo is None and hi is None:
        return Fraction(0)
    if lo is None:
        assert hi is not None
        return Fraction(0) if hi > 0 else Fraction(-(int((-hi) // 1) + 1))
    if hi is None:
        return Fraction(0) if lo < 0 else Fraction(int(lo // 1) + 1)
    if lo < 0 < hi:
        return Fraction(0)
    if lo >= 0:
        n = Fraction(int(lo // 1) + 1)
    else:
        n = Fraction(-(int((-hi) // 1) + 1))
    if lo < n < hi:
        return n
    den = 2
    while True:
        k = int(lo * den // 1) + 1
        if Fraction(k, den) < hi:
            return Fraction(k, den)
        den *= 2


def stops(g: Game) -> tuple[Fraction, Fraction]:
    """(left stop, right stop) of g."""
    return _left_stop(g), _right_stop(g)


def _left_stop(g: Game) -> Fraction:
    n = number_value(g)
    if n is not None:
        return n
    return max(_right_stop(x) for x in g.left)


def _right_stop(g: Game) -> Fraction:
    n = number_value(g)
    if n is not None:
        return n
    return min(_left_stop(x) for x in g.right)


def classify(g: Game) -> str:
    """number, zugzwang (a number where moving first hurts), hot, or infinitesimal-like."""
    n = number_value(g)
    if n is not None:
        if g.left or g.right:
            lo, hi = stops(g)
            return (
                "zugzwang"
                if lo == hi == n and (g.left or g.right) and _is_cold(g, n)
                else "number"
            )
        return "number"
    ls, rs = stops(g)
    return "hot" if ls > rs else "infinitesimal"


def _is_cold(g: Game, n: Fraction) -> bool:
    """True if every move for both players strictly worsens the mover's result."""
    for x in g.left:
        v = number_value(x)
        if v is None or v >= n:
            return False
    for x in g.right:
        v = number_value(x)
        if v is None or v <= n:
            return False
    return bool(g.left or g.right)


__all__ = [
    "BLACK",
    "classify",
    "mover_wins",
    "number_value",
    "position_value",
    "region_value",
    "stops",
]
