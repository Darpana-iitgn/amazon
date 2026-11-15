"""Evaluation function of AMAZONG, after Lieberum [2].

Notation of the paper (player 1 = White, positive values favour White):

  d1, d2        queen-move and king-move distance between squares
  D_j^i(a)      min over amazons b of player j of d_i(a, b)
  Delta(n, m)   0 if n = m = inf; kappa if n = m < inf; 1 if n < m; -1 if n > m
  t_i           sum over empty squares of Delta(D_1^i(a), D_2^i(a))
  c1            2 * sum (2^-D_1^1(a) - 2^-D_2^1(a))
  c2            sum clip((D_2^2(a) - D_1^2(a)) / 6, -1, 1)
  w             sum over squares reached by both players of 2^-|D_1^1(a) - D_2^1(a)|
  t             f1(w) t1 + f2(w) c1 + f3(w) c2 + f4(w) t2     (partition of 1)
  alpha_A       sum over b with d1(a, b) <= 1 and D^1_{other}(b) < inf of 2^-d2(a, b) N(b)
  m             sum_{B of player 2} f(w, alpha_B) - sum_{A of player 1} f(w, alpha_A)
  value         t + m

kappa has the sign of the player to move (positive when White moves) and
|kappa| <= 1/5 (the paper used 0.1).

What the paper does NOT give, and what is therefore a choice made here (see
EvalParams): the functions f1..f4 and the malus function f. Only their
properties are specified, and tests/test_evaluate.py checks that the choices
below satisfy every stated property. Distances treat arrows and amazons as
obstacles, as in the move rules (the paper does not say).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from amazons.board import Position, bits, reach

INF = math.inf


@dataclass(frozen=True, slots=True)
class EvalParams:
    """Free choices left open by the paper."""

    kappa: float = 0.1  # |kappa|, paper: <= 1/5, tested with 0.1
    # Scales are per board cell so one setting suits every board size. Calibrated by
    # self-play on 6x6 (the paper's "malus of at least 10" refers to the 10x10 opening:
    # 0.12 * 100 cells = 12). A flat 12 on 6x6 lost to plain t1 by 2-14.
    f1_per_cell: float = 0.085  # f1(w) = 1 / (1 + w / (f1_per_cell * cells)), f1(0) = 1
    split_t2: float = 0.4  # remaining weight 1 - f1 is shared between t2, c1, c2
    split_c1: float = 0.3
    split_c2: float = 0.3
    malus_per_cell: float = 0.12  # f(w, 0) tends to malus_per_cell * cells as w grows
    malus_w: float = 5.0  # f(w, y) grows like w / (w + malus_w)
    malus_decay: float = 3.0  # f(w, y>0) = 0.9 exp(-y / decay) * f(w, 0)


@dataclass(frozen=True, slots=True)
class EvalConfig:
    use_queen: bool = True  # t1 and c1 (queen-move distance)
    use_king: bool = True  # t2 and c2 (king-move distance)
    use_phase: bool = True  # weights depend on w; off = fixed 1/4 each
    use_mobility: bool = True  # the correction term m
    params: EvalParams = field(default_factory=EvalParams)


DEFAULT_EVAL = EvalConfig()
T1_ONLY = EvalConfig(
    use_king=False, use_phase=False, use_mobility=False
)  # ARROW-style min distance


# ---- the building blocks, written as in the paper ---------------------------


def delta(n: float, m: float, kappa: float) -> float:
    """Local territorial evaluation Delta(n, m)."""
    if n == INF and m == INF:
        return 0.0
    if n == m:
        return kappa
    return 1.0 if n < m else -1.0


def local_c1(n: float, m: float) -> float:
    """Contribution of one square to c1."""
    return 2.0 * (2.0**-n - 2.0**-m)


def local_c2(n: float, m: float) -> float:
    """Contribution of one square to c2 (arguments are the king distances D_1^2, D_2^2)."""
    if n == INF and m == INF:
        return 0.0
    if n == INF:
        return -1.0
    if m == INF:
        return 1.0
    return max(-1.0, min(1.0, (m - n) / 6.0))


def f1(w: float, p: EvalParams, cells: int) -> float:
    return 1.0 / (1.0 + w / (p.f1_per_cell * cells))


def weights(w: float, p: EvalParams, cells: int) -> tuple[float, float, float, float]:
    """(f1, f2, f3, f4): partition of 1 with f1 decreasing and f1(0) = 1."""
    a = f1(w, p, cells)
    r = 1.0 - a
    return a, r * p.split_c1, r * p.split_c2, r * p.split_t2


def malus(w: float, alpha: float, p: EvalParams, cells: int) -> float:
    """f(w, alpha) >= 0: f(0, y) = 0, increasing in w, decreasing in alpha, 2 f(w,5) < f(w,0)."""
    base = p.malus_per_cell * cells * w / (w + p.malus_w)
    if alpha <= 0:
        return base
    return 0.9 * math.exp(-alpha / p.malus_decay) * base


# ---- distances --------------------------------------------------------------


def queen_distances(pos: Position, side: int) -> list[float]:
    """D_j^1: fewest queen moves from any amazon of `side`; arrows and amazons block."""
    geo = pos.geometry
    occ = pos.occupied
    dist: list[float] = [INF] * geo.cells
    frontier = list(bits(pos.queens(side)))
    d = 0
    while frontier:
        d += 1
        nxt: list[int] = []
        for sq in frontier:
            for t in bits(reach(geo, sq, occ)):
                if dist[t] == INF:
                    dist[t] = d
                    nxt.append(t)
        frontier = nxt
    return dist


def _king_from(pos: Position, sources: list[int]) -> list[float]:
    w, h = pos.width, pos.height
    occ = pos.occupied
    dist: list[float] = [INF] * (w * h)
    frontier = sources
    d = 0
    while frontier:
        d += 1
        nxt: list[int] = []
        for sq in frontier:
            r, c = divmod(sq, w)
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    rr, cc = r + dr, c + dc
                    if (dr or dc) and 0 <= rr < h and 0 <= cc < w:
                        t = rr * w + cc
                        if dist[t] == INF and not occ >> t & 1:
                            dist[t] = d
                            nxt.append(t)
        frontier = nxt
    return dist


def king_distances(pos: Position, side: int) -> list[float]:
    """D_j^2: fewest king moves from any amazon of `side`."""
    return _king_from(pos, list(bits(pos.queens(side))))


# ---- mobility ---------------------------------------------------------------


def empty_neighbours(pos: Position, sq: int) -> int:
    """N(sq): empty squares a chess king reaches from sq in one move."""
    w, h = pos.width, pos.height
    r, c = divmod(sq, w)
    n = 0
    empty = pos.empty
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            rr, cc = r + dr, c + dc
            if (
                (dr or dc)
                and 0 <= rr < h
                and 0 <= cc < w
                and empty >> (rr * w + cc) & 1
            ):
                n += 1
    return n


def amazon_mobility(pos: Position, sq: int, other_queen_dist: list[float]) -> float:
    """alpha_A for the amazon on sq; 0 means the amazon is enclosed.

    Sum over squares b with d1(sq, b) <= 1 and D^1_other(b) < inf of 2^-d2(sq, b) N(b).
    The amazon's own square is occupied, so the other player's distance to it is
    infinite and it does not contribute; every other candidate is an empty square
    one queen move away. An amazon alone in a region the opponent cannot reach
    therefore has alpha = 0, as the paper requires.
    """
    geo = pos.geometry
    kd = _king_from(pos, [sq])  # d2(sq, b), through empty squares
    total = 0.0
    for b in bits(reach(geo, sq, pos.occupied)):
        if other_queen_dist[b] == INF or kd[b] == INF:
            continue
        total += 2.0 ** -kd[b] * empty_neighbours(pos, b)
    return total


# ---- the evaluation ---------------------------------------------------------


def evaluate_components(
    pos: Position, cfg: EvalConfig = DEFAULT_EVAL
) -> dict[str, float]:
    """All terms of the evaluation, from White's point of view."""
    p = cfg.params
    kappa = p.kappa if pos.turn == 0 else -p.kappa
    empties = list(bits(pos.empty))
    q1, q2 = queen_distances(pos, 0), queen_distances(pos, 1)
    k1, k2 = king_distances(pos, 0), king_distances(pos, 1)

    t1 = t2 = c1 = c2 = w = 0.0
    for a in empties:
        t1 += delta(q1[a], q2[a], kappa)
        t2 += delta(k1[a], k2[a], kappa)
        c1 += local_c1(q1[a], q2[a])
        c2 += local_c2(k1[a], k2[a])
        if q1[a] != INF and q2[a] != INF:
            w += 2.0 ** -abs(q1[a] - q2[a])
    cells = pos.width * pos.height
    f = weights(w, p, cells) if cfg.use_phase else (0.25, 0.25, 0.25, 0.25)
    t = 0.0
    if cfg.use_queen and cfg.use_king:
        t = f[0] * t1 + f[1] * c1 + f[2] * c2 + f[3] * t2
    elif cfg.use_queen:
        t = t1 if not cfg.use_phase else f[0] * t1 + (1 - f[0]) * c1
    elif cfg.use_king:
        t = t2 if not cfg.use_phase else f[0] * t2 + (1 - f[0]) * c2
    m = 0.0
    if cfg.use_mobility:
        for sq in bits(pos.black):
            m += malus(w, amazon_mobility(pos, sq, q1), p, cells)
        for sq in bits(pos.white):
            m -= malus(w, amazon_mobility(pos, sq, q2), p, cells)
    return {
        "t1": t1,
        "t2": t2,
        "c1": c1,
        "c2": c2,
        "w": w,
        "t": t,
        "m": m,
        "value": t + m,
    }


def evaluate(pos: Position, cfg: EvalConfig = DEFAULT_EVAL) -> float:
    """Heuristic value from White's point of view."""
    return evaluate_components(pos, cfg)["value"]
