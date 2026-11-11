"""Reference exhaustive solver with switchable speedups (for benchmarking).

Options: transposition table, symmetry canonicalisation, and region splitting
(exact win/loss from the sum of region values once every region is small).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from amazons.board import Position
from amazons.endgame.values import mover_wins
from amazons.symmetry import canonical_key


class NodeLimit(Exception):
    """Raised when the node budget is exhausted."""


@dataclass
class Solver:
    use_table: bool = True
    use_symmetry: bool = True
    use_splitting: bool = False
    split_max_cells: int = 12
    node_limit: int = 5_000_000
    nodes: int = 0
    split_hits: int = 0
    table: dict = field(default_factory=dict)

    def _key(self, pos: Position) -> tuple:
        if self.use_symmetry:
            return canonical_key(pos)
        return (pos.white, pos.black, pos.arrows, pos.turn)

    def wins(self, pos: Position) -> bool:
        """True if the side to move wins under normal play."""
        key = None
        if self.use_table:
            key = self._key(pos)
            hit = self.table.get(key)
            if hit is not None:
                return hit
        self.nodes += 1
        if self.nodes > self.node_limit:
            raise NodeLimit
        res: bool | None = None
        if self.use_splitting and pos.arrows.bit_count() >= 4:
            res = mover_wins(pos, self.split_max_cells)
            if res is not None:
                self.split_hits += 1
        if res is None:
            res = any(not self.wins(pos.apply(m)) for m in pos.moves())
        if key is not None:
            self.table[key] = res
        return res
