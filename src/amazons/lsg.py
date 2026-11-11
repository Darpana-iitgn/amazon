"""Line segment graph (LSG) canonical keys for regions.

An LSG keeps only which squares share straight lines: vertices are the region's
squares (labelled empty, white queen or black queen) and edges are the maximal
runs of squares along rows, columns and diagonals, as ordered sequences. Two
regions with equal LSG are the same game, whatever their shape on the board.
"""

from __future__ import annotations

from itertools import permutations, product

from amazons.board import Position

Segments = tuple[tuple[int, ...], ...]


def build_lsg(pos: Position) -> tuple[list[str], list[tuple[int, ...]]]:
    """Labels per live square and the ordered maximal line segments (length >= 2)."""
    w, h = pos.width, pos.height
    live = [sq for sq in range(w * h) if not pos.arrows >> sq & 1]
    index = {sq: i for i, sq in enumerate(live)}
    labels = [
        "W" if pos.white >> sq & 1 else "B" if pos.black >> sq & 1 else "."
        for sq in live
    ]
    segs: list[tuple[int, ...]] = []
    for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
        for sq in live:
            r, c = divmod(sq, w)
            pr, pc = r - dr, c - dc
            if 0 <= pr < h and 0 <= pc < w and (pr * w + pc) in index:
                continue  # not the start of a maximal run
            run = []
            while 0 <= r < h and 0 <= c < w and (r * w + c) in index:
                run.append(index[r * w + c])
                r += dr
                c += dc
            if len(run) >= 2:
                segs.append(tuple(run))
    return labels, segs


def _encode(labels: list[str], segs: list[tuple[int, ...]], order: list[int]) -> tuple:
    """Key for a vertex relabelling: order[i] = original vertex placed at position i."""
    pos_of = {v: i for i, v in enumerate(order)}
    norm = []
    for s in segs:
        t = tuple(pos_of[v] for v in s)
        norm.append(min(t, t[::-1]))
    return (tuple(labels[v] for v in order), tuple(sorted(norm)))


def lsg_key(pos: Position, max_perms: int = 20000) -> tuple:
    """Canonical key of the position's LSG.

    Vertices are partitioned by colour refinement; remaining ties are resolved
    by trying all orders within tied classes (capped). If the cap is exceeded
    the key is still valid (equal keys imply equal games) but may not merge all
    isomorphic regions.
    """
    labels, segs = build_lsg(pos)
    n = len(labels)
    colour = [labels[v] for v in range(n)]
    for _ in range(n):
        sig = []
        for v in range(n):
            feats = []
            for s in segs:
                if v in s:
                    i = s.index(v)
                    a = tuple(colour[x] for x in s[:i][::-1])
                    b = tuple(colour[x] for x in s[i + 1 :])
                    feats.append(tuple(sorted((a, b))))
            sig.append((colour[v], tuple(sorted(feats))))
        uniq = sorted(set(sig))
        new = [str(uniq.index(s)) for s in sig]
        if len(set(new)) == len(set(colour)):
            colour = new
            break
        colour = new
    classes: dict[str, list[int]] = {}
    for v in range(n):
        classes.setdefault(colour[v], []).append(v)
    ordered = [
        classes[c]
        for c in sorted(classes, key=lambda c: (int(c) if c.isdigit() else 0, c))
    ]
    total = 1
    for cl in ordered:
        for k in range(2, len(cl) + 1):
            total *= k
    if total > max_perms:
        order = [v for cl in ordered for v in cl]
        return _encode(labels, segs, order)
    best = None
    for combo in product(*[permutations(cl) for cl in ordered]):
        order = [v for part in combo for v in part]
        k = _encode(labels, segs, order)
        if best is None or k < best:
            best = k
    assert best is not None
    return best
