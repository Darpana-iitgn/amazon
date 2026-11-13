"""Short partizan games in canonical form with hash-consing.

Every Game object is interned, so two games in canonical form with the same
options are the same object. Comparison, sums and negation are memoised by id.
Left moves first for the 'L' options; in Amazons Left = White.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import cache


class Game:
    """An interned game. Do not construct directly; use make()."""

    __slots__ = ("id", "left", "right")

    def __init__(
        self, gid: int, left: tuple[Game, ...], right: tuple[Game, ...]
    ) -> None:
        self.id = gid
        self.left = left
        self.right = right

    def __repr__(self) -> str:
        return fmt(self)


_INTERN: dict[tuple[tuple[int, ...], tuple[int, ...]], Game] = {}


def _intern(left: list[Game], right: list[Game]) -> Game:
    """Intern a game from option lists (no simplification)."""
    lo = tuple(sorted({g.id: g for g in left}.values(), key=lambda g: g.id))
    ro = tuple(sorted({g.id: g for g in right}.values(), key=lambda g: g.id))
    key = (tuple(g.id for g in lo), tuple(g.id for g in ro))
    g = _INTERN.get(key)
    if g is None:
        g = Game(len(_INTERN), lo, ro)
        _INTERN[key] = g
    return g


_LE: dict[tuple[int, int], bool] = {}


def le(g: Game, h: Game) -> bool:
    """g <= h in the partial order of games."""
    key = (g.id, h.id)
    r = _LE.get(key)
    if r is None:
        # g <= h iff no g^L >= h and no h^R <= g
        r = not any(le(h, gl) for gl in g.left) and not any(le(hr, g) for hr in h.right)
        _LE[key] = r
    return r


def ge(g: Game, h: Game) -> bool:
    return le(h, g)


def equal(g: Game, h: Game) -> bool:
    return le(g, h) and le(h, g)


def _simplify(left: list[Game], right: list[Game]) -> Game:
    """Canonical form of {left | right} given canonical options."""
    changed = True
    while changed:
        changed = False
        g = _intern(left, right)
        # remove dominated options
        nl = _undominated(g.left, lambda a, b: le(a, b))
        nr = _undominated(g.right, lambda a, b: le(b, a))
        if len(nl) != len(g.left) or len(nr) != len(g.right):
            left, right, changed = list(nl), list(nr), True
            continue
        # bypass reversible options
        for gl in g.left:
            for glr in gl.right:
                if le(glr, g):
                    left = [x for x in g.left if x is not gl] + list(glr.left)
                    right = list(g.right)
                    changed = True
                    break
            if changed:
                break
        if changed:
            continue
        for gr in g.right:
            for grl in gr.left:
                if le(g, grl):
                    right = [x for x in g.right if x is not gr] + list(grl.right)
                    left = list(g.left)
                    changed = True
                    break
            if changed:
                break
    return _intern(left, right)


def _undominated(
    opts: tuple[Game, ...], dominated_by: Callable[[Game, Game], bool]
) -> tuple[Game, ...]:
    """Keep options not dominated by another (one representative of equals).

    dominated_by(a, b) is True when a is no better than b for the mover.
    """
    keep: list[Game] = []
    for i, a in enumerate(opts):
        dead = False
        for j, b in enumerate(opts):
            if i == j or not dominated_by(a, b):
                continue
            if not dominated_by(b, a) or j < i:
                dead = True
                break
        if not dead:
            keep.append(a)
    return tuple(keep)


def make(left: list[Game], right: list[Game]) -> Game:
    """Canonical form of the game with the given canonical options."""
    return _simplify(list(left), list(right))


def canonical(g: Game) -> Game:
    return g  # every Game built through make() is already canonical


ZERO = make([], [])
STAR = make([ZERO], [ZERO])
UP = make([ZERO], [STAR])
DOWN = make([STAR], [ZERO])


@cache
def integer(n: int) -> Game:
    if n == 0:
        return ZERO
    if n > 0:
        return make([integer(n - 1)], [])
    return make([], [integer(n + 1)])


@cache
def neg(g: Game) -> Game:
    return make([neg(x) for x in g.right], [neg(x) for x in g.left])


_ADD: dict[tuple[int, int], Game] = {}


def add(g: Game, h: Game) -> Game:
    key = (g.id, h.id) if g.id <= h.id else (h.id, g.id)
    r = _ADD.get(key)
    if r is None:
        left = [add(x, h) for x in g.left] + [add(g, x) for x in h.left]
        right = [add(x, h) for x in g.right] + [add(g, x) for x in h.right]
        r = make(left, right)
        _ADD[key] = r
    return r


def outcome(g: Game) -> str:
    """Outcome class: L (Left wins), R (Right wins), P (second player), N (first player)."""
    pos = ge(g, ZERO)  # Left wins moving second
    nonpos = le(g, ZERO)  # Right wins moving second
    if pos and nonpos:
        return "P"
    if pos:
        return "L"
    if nonpos:
        return "R"
    return "N"


def is_integer(g: Game) -> int | None:
    """Return n if g equals the integer n, else None."""
    for n in range(-12, 13):
        if equal(g, integer(n)):
            return n
    return None


def fmt(g: Game) -> str:
    n = is_integer(g)
    if n is not None:
        return str(n)
    if g is STAR:
        return "*"
    if g is UP:
        return "up"
    if g is DOWN:
        return "down"
    return (
        "{"
        + ",".join(fmt(x) for x in g.left)
        + "|"
        + ",".join(fmt(x) for x in g.right)
        + "}"
    )
