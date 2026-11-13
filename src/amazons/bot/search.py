"""Alpha-beta search (full width or top-k) with an endgame-engine handoff."""

from __future__ import annotations

import random
import time
from dataclasses import dataclass, field

from amazons.board import Move, Position
from amazons.bot.evaluate import EvalConfig, evaluate
from amazons.endgame.values import mover_wins

WIN = 1_000_000.0


@dataclass
class SearchConfig:
    depth: int = 2
    top_k: int | None = 12  # None = full width
    use_endgame: bool = True
    endgame_cells: int = 10  # max live squares per region for the handoff
    eval: EvalConfig = field(default_factory=EvalConfig)
    time_limit: float | None = None


class Searcher:
    def __init__(self, cfg: SearchConfig, rng: random.Random) -> None:
        self.cfg = cfg
        self.rng = rng
        self.nodes = 0
        self.handoffs = 0
        self._eval_cache: dict[tuple[int, int, int, int], float] = {}
        self._deadline = float("inf")

    def _static(self, pos: Position) -> float:
        """Static value from the side to move's point of view."""
        key = (pos.white, pos.black, pos.arrows, pos.turn)
        v = self._eval_cache.get(key)
        if v is None:
            v = evaluate(pos, self.cfg.eval)
            self._eval_cache[key] = v
        return v if pos.turn == 0 else -v

    def _handoff(self, pos: Position) -> float | None:
        """Exact value from the endgame engine when every region is small."""
        if (
            not self.cfg.use_endgame
            or pos.arrows.bit_count() < pos.width * pos.height // 3
        ):
            return None
        res = mover_wins(pos, self.cfg.endgame_cells)
        if res is None:
            return None
        self.handoffs += 1
        return WIN if res else -WIN

    def _ordered(self, pos: Position, k: int | None) -> list[Move]:
        moves = list(pos.moves())
        if k is None or len(moves) <= k:
            return moves
        scored = [
            (-self._static(pos.apply(m)) + self.rng.random() * 1e-6, m) for m in moves
        ]
        scored.sort(key=lambda x: -x[0])
        return [m for _, m in scored[:k]]

    def negamax(
        self, pos: Position, depth: int, alpha: float, beta: float, ply: int
    ) -> float:
        self.nodes += 1
        if not pos.has_move():
            return -WIN + ply
        h = self._handoff(pos)
        if h is not None:
            return h - ply if h > 0 else h + ply
        if depth == 0 or time.time() > self._deadline:
            return self._static(pos)
        best = -float("inf")
        for m in self._ordered(pos, self.cfg.top_k):
            v = -self.negamax(pos.apply(m), depth - 1, -beta, -alpha, ply + 1)
            best = max(best, v)
            alpha = max(alpha, v)
            if alpha >= beta:
                break
        return best

    def best_move(self, pos: Position) -> Move:
        if self.cfg.time_limit:
            self._deadline = time.time() + self.cfg.time_limit
        moves = self._ordered(pos, self.cfg.top_k)
        best, best_v = moves[0], -float("inf")
        alpha = -float("inf")
        for m in moves:
            v = -self.negamax(
                pos.apply(m), self.cfg.depth - 1, -float("inf"), -alpha, 1
            )
            if v > best_v:
                best, best_v = m, v
            alpha = max(alpha, v)
        return best
