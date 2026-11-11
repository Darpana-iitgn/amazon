"""Small-board solver benchmark: effect of table, symmetry and region splitting.

Writes cache/benchmark_<board>.json; skipped if present unless --overwrite.
"""

from __future__ import annotations

import argparse
import json
import logging
import time

from amazons.board import initial_position
from amazons.config import CACHE_DIR, ensure_dirs, set_seed
from amazons.log import setup_logging
from amazons.solver import NodeLimit, Solver

log = logging.getLogger("amazons.benchmark")

# (name, use_table, use_symmetry, use_splitting)
VARIANTS: list[tuple[str, bool, bool, bool]] = [
    ("baseline", False, False, False),
    ("+table", True, False, False),
    ("+symmetry", True, True, False),
    ("+splitting", True, True, True),
]


def run(
    width: int, height: int, node_limit: int, split_cells: int, overwrite: bool
) -> None:
    ensure_dirs()
    path = CACHE_DIR / f"benchmark_{width}x{height}.json"
    if path.exists() and not overwrite:
        log.info("exists, skipping: %s", path)
        return
    rows = []
    for name, table, sym, split in VARIANTS:
        solver = Solver(
            use_table=table,
            use_symmetry=sym,
            use_splitting=split,
            node_limit=node_limit,
            split_max_cells=split_cells,
        )
        t0 = time.time()
        try:
            result: bool | None = solver.wins(initial_position(width, height))
        except NodeLimit:
            result = None
        row = {
            "variant": name,
            "first_player_wins": result,
            "nodes": solver.nodes,
            "split_hits": solver.split_hits,
            "seconds": round(time.time() - t0, 1),
            "node_limit_hit": result is None,
        }
        log.info("%s", json.dumps(row))
        rows.append(row)
    path.write_text(json.dumps({"board": f"{width}x{height}", "rows": rows}, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--width", type=int, default=4)
    ap.add_argument("--height", type=int, default=4)
    ap.add_argument("--node-limit", type=int, default=3_000_000)
    ap.add_argument("--split-cells", type=int, default=12)
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--seed", type=int, default=12345)
    a = ap.parse_args()
    setup_logging()
    set_seed(a.seed)
    run(a.width, a.height, a.node_limit, a.split_cells, a.overwrite)


if __name__ == "__main__":
    main()
