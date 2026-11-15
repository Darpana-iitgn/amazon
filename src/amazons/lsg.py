"""Line segment graphs (LSG), after Mueller and Tegos [1], section 3.

An Amazons region is reduced to its points and the contiguous horizontal,
vertical and diagonal lines of points (Definition 1: two or more points, only
the relative order matters, so a line equals its reverse). Points may carry a
label (an amazon colour). Two regions are the same game exactly when their
labelled LSGs are isomorphic.

Isomorphism is decided by a canonical form computed with colour refinement and
individualisation (the same idea as nauty, which [1] used through McKay's
coloured-graph mapping). Equal keys mean isomorphic labelled LSGs.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache

from amazons.board import Position

Cell = tuple[int, int]
Line = tuple[int, ...]


@dataclass(frozen=True, slots=True)
class LSG:
    """Labelled line segment graph over points 0..n-1."""

    labels: tuple[str, ...]
    lines: tuple[Line, ...]  # each line normalised so that line <= reversed(line)

    @property
    def size(self) -> int:
        return len(self.labels)

    def line_distance(self, p: int, q: int) -> float:
        """ld(p, q) of Definition 2: index distance on a shared line, else infinity."""
        for ln in self.lines:
            if p in ln and q in ln:
                return abs(ln.index(p) - ln.index(q))
        return float("inf")

    def is_well_formed(self) -> bool:
        """Every point on a line (size > 1) and any two lines share at most one point."""
        if self.size > 1 and any(
            not any(p in ln for ln in self.lines) for p in range(self.size)
        ):
            return False
        for i, a in enumerate(self.lines):
            for b in self.lines[i + 1 :]:
                if len(set(a) & set(b)) > 1:
                    return False
        return True

    def is_connected(self) -> bool:
        """Definition 5: a path of intersecting lines joins every pair of points."""
        if self.size <= 1:
            return True
        seen = {0}
        frontier = [0]
        while frontier:
            p = frontier.pop()
            for ln in self.lines:
                if p in ln:
                    for q in ln:
                        if q not in seen:
                            seen.add(q)
                            frontier.append(q)
        return len(seen) == self.size

    def max_lines_per_point(self) -> int:
        """The grid restriction says this is at most four."""
        return max(
            (sum(p in ln for ln in self.lines) for p in range(self.size)), default=0
        )


def _norm(line: Line) -> Line:
    rev = line[::-1]
    return min(line, rev)


def lsg_from_cells(labels: dict[Cell, str]) -> LSG:
    """Build the LSG of a set of grid cells; labels maps cell -> '.', 'W' or 'B'."""
    cells = sorted(labels)
    index = {c: i for i, c in enumerate(cells)}
    lines: list[Line] = []
    for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
        for r, c in cells:
            if (r - dr, c - dc) in index:
                continue  # not the start of a maximal run
            run = []
            rr, cc = r, c
            while (rr, cc) in index:
                run.append(index[(rr, cc)])
                rr += dr
                cc += dc
            if len(run) >= 2:
                lines.append(_norm(tuple(run)))
    return LSG(tuple(labels[c] for c in cells), tuple(sorted(lines)))


def lsg_from_position(pos: Position) -> LSG:
    """LSG of all non-arrow squares of pos (queens labelled W and B)."""
    w = pos.width
    labels: dict[Cell, str] = {}
    for sq in range(pos.width * pos.height):
        if pos.arrows >> sq & 1:
            continue
        ch = "W" if pos.white >> sq & 1 else "B" if pos.black >> sq & 1 else "."
        labels[divmod(sq, w)] = ch
    return lsg_from_cells(labels)


def _refine(lsg: LSG, colour: list[int]) -> list[int]:
    """Colour refinement to a stable partition; ranks are canonical (sort based)."""
    n = lsg.size
    memberships: list[list[Line]] = [[] for _ in range(n)]
    for ln in lsg.lines:
        for p in ln:
            memberships[p].append(ln)
    while True:
        sig = []
        for p in range(n):
            views = []
            for ln in memberships[p]:
                i = ln.index(p)
                before = tuple(colour[q] for q in reversed(ln[:i]))
                after = tuple(colour[q] for q in ln[i + 1 :])
                views.append(tuple(sorted((before, after))))
            sig.append((colour[p], tuple(sorted(views))))
        ranks = {s: i for i, s in enumerate(sorted(set(sig)))}
        new = [ranks[s] for s in sig]
        if len(set(new)) == len(set(colour)):
            return new
        colour = new


def _encode(lsg: LSG, colour: list[int]) -> tuple:
    """Encoding of a discrete colouring (a vertex order)."""
    order = sorted(range(lsg.size), key=lambda p: colour[p])
    pos = {p: i for i, p in enumerate(order)}
    lines = tuple(sorted(_norm(tuple(pos[q] for q in ln)) for ln in lsg.lines))
    return (tuple(lsg.labels[p] for p in order), lines)


def canonical_key(lsg: LSG) -> tuple:
    """Isomorphism-invariant key of a labelled LSG."""
    init = sorted(set(lsg.labels))
    colour = _refine(lsg, [init.index(x) for x in lsg.labels])
    best: tuple | None = None
    stack = [colour]
    while stack:
        col = stack.pop()
        classes: dict[int, list[int]] = {}
        for p, c in enumerate(col):
            classes.setdefault(c, []).append(p)
        target = [cl for _, cl in sorted(classes.items()) if len(cl) > 1]
        if not target:
            enc = _encode(lsg, col)
            if best is None or enc < best:
                best = enc
            continue
        cell = min(target, key=lambda cl: (len(cl), cl[0]))
        for p in cell:
            # individualise p: give it a colour just below its class
            bumped = [2 * c + 1 for c in col]
            bumped[p] -= 1
            stack.append(_refine(lsg, bumped))
    assert best is not None
    return best


@cache
def _key_cached(labels: tuple[str, ...], lines: tuple[Line, ...]) -> tuple:
    return canonical_key(LSG(labels, lines))


def lsg_key(pos: Position) -> tuple:
    """Canonical LSG key of a position's live squares (used as a cache key)."""
    g = lsg_from_position(pos)
    return _key_cached(g.labels, g.lines)
