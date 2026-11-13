"""Evaluation function in the style of Lieberum [2].

Positive scores favour White. Features:
  t1, t2  territory counts by queen-move and king-move distance (who is closer)
  c1, c2  smooth versions: sum of 2^-d differences, and clipped king-distance gaps
  trap    penalty for queens stuck in small regions with no free neighbours
  guard   squares only one side can reach in a single queen move
Weights move from early-game (c1, c2 dominate) to late-game (t1, t2 dominate)
with the fraction of burnt squares.
"""

from __future__ import annotations

from dataclasses import dataclass

from amazons.board import Position, bits, reach
from amazons.regions import split_regions

INF_DIST = 99


@dataclass(frozen=True, slots=True)
class EvalConfig:
    use_queen: bool = True  # t1 / c1 from queen distance
    use_king: bool = True  # t2 / c2 from king distance
    use_phase: bool = True  # time-dependent weights
    use_trap: bool = True
    use_guard: bool = True


def queen_distances(pos: Position, queens: int) -> list[int]:
    """Minimum number of queen moves to reach each square (arrows block, queens do not)."""
    geo = pos.geometry
    dist = [INF_DIST] * geo.cells
    seen = queens
    frontier = queens
    for sq in bits(queens):
        dist[sq] = 0
    d = 0
    while frontier:
        d += 1
        nxt = 0
        for sq in bits(frontier):
            nxt |= reach(geo, sq, pos.arrows)
        nxt &= ~seen & ~pos.arrows
        for sq in bits(nxt):
            dist[sq] = d
        seen |= nxt
        frontier = nxt
    return dist


def king_distances(pos: Position, queens: int) -> list[int]:
    """Minimum number of king steps to reach each square."""
    w, h = pos.width, pos.height
    dist = [INF_DIST] * (w * h)
    frontier = list(bits(queens))
    for sq in frontier:
        dist[sq] = 0
    d = 0
    while frontier:
        d += 1
        nxt = []
        for sq in frontier:
            r, c = divmod(sq, w)
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    rr, cc = r + dr, c + dc
                    if (dr or dc) and 0 <= rr < h and 0 <= cc < w:
                        n = rr * w + cc
                        if dist[n] == INF_DIST and not pos.arrows >> n & 1:
                            dist[n] = d
                            nxt.append(n)
        frontier = nxt
    return dist


DEFAULT_EVAL = EvalConfig()


def evaluate(pos: Position, cfg: EvalConfig = DEFAULT_EVAL) -> float:
    """Heuristic value from White's point of view."""
    cells = pos.width * pos.height
    free = [
        sq
        for sq in range(cells)
        if not pos.arrows >> sq & 1 and not (pos.white | pos.black) >> sq & 1
    ]
    phase = pos.arrows.bit_count() / cells if cfg.use_phase else 0.5
    tempo = 0.25 if pos.turn == 0 else -0.25
    score = 0.0
    if cfg.use_queen:
        dw, db = queen_distances(pos, pos.white), queen_distances(pos, pos.black)
        t1 = c1 = 0.0
        for sq in free:
            a, b = dw[sq], db[sq]
            t1 += 1 if a < b else -1 if b < a else tempo
            c1 += 2.0**-a - 2.0**-b
        score += (0.1 + 0.9 * phase) * t1 + (1.0 - 0.7 * phase) * 2 * c1
    if cfg.use_king:
        kw, kb = king_distances(pos, pos.white), king_distances(pos, pos.black)
        t2 = c2 = 0.0
        for sq in free:
            a, b = kw[sq], kb[sq]
            t2 += 1 if a < b else -1 if b < a else tempo
            c2 += max(-1.0, min(1.0, (b - a) / 6.0))
        score += (0.1 + 0.9 * phase) * t2 + (1.0 - 0.7 * phase) * c2
    if cfg.use_guard and cfg.use_queen:
        guard = sum(
            (dw[sq] == 1 and db[sq] > 1) - (db[sq] == 1 and dw[sq] > 1) for sq in free
        )
        score += 0.15 * guard
    if cfg.use_trap:
        for region in split_regions(pos):
            if region.kind == "active" or region.kind == "dead":
                continue
            if region.empties <= 2:
                n = (region.white | region.black).bit_count()
                score += -0.8 * n if region.white else 0.8 * n
    return score
