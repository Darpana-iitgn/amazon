"""Resumable exhaustive solve of a small-board start position.

The transposition table is saved to cache/ between slices, so an interrupted
run resumes with all proven subtrees. A finished result is stored as JSON and
skipped on rerun unless --overwrite is given.
"""

from __future__ import annotations

import argparse
import json
import logging
import time

import numpy as np

from amazons.board import initial_position
from amazons.config import CACHE_DIR, ensure_dirs, set_seed
from amazons.fastsolve import FastSolver
from amazons.log import setup_logging

log = logging.getLogger("amazons.solve")


def run(
    width: int,
    height: int,
    tt_bits: int,
    order_ply: int,
    bound_arrows: int,
    slice_nodes: int,
    max_seconds: float,
    overwrite: bool,
) -> int:
    ensure_dirs()
    tag = f"{width}x{height}"
    result_path = CACHE_DIR / f"result_{tag}.json"
    tt_path = CACHE_DIR / f"tt_{tag}_{tt_bits}.npy"
    if result_path.exists() and not overwrite:
        log.info("result exists, skipping: %s", result_path.read_text())
        return 0
    solver = FastSolver(width, height, tt_bits)
    if tt_path.exists() and not overwrite:
        solver.tt = np.load(tt_path)
        log.info("resumed table with %d entries", int(np.count_nonzero(solver.tt)))
    pos = initial_position(width, height)
    start = time.time()
    last_save = start
    while True:
        limit = int(solver.stats[0]) + slice_nodes
        res, move = solver.solve(
            pos, node_limit=limit, order_ply=order_ply, bound_arrows=bound_arrows
        )
        elapsed = time.time() - start
        if res >= 0:
            data = {
                "board": tag,
                "first_player_wins": bool(res),
                "winning_move_from_to_arrow": None
                if move is None
                else [move & 255, (move >> 8) & 255, (move >> 16) & 255],
                "nodes": int(solver.stats[0]),
                "tt_hits": int(solver.stats[1]),
                "seconds_this_run": round(elapsed, 1),
                "tt_bits": tt_bits,
                "order_ply": order_ply,
                "bound_arrows": bound_arrows,
            }
            result_path.write_text(json.dumps(data))
            log.info("solved: %s", json.dumps(data))
            return 0
        if time.time() - last_save > 300:
            np.save(tt_path, solver.tt)
            last_save = time.time()
            log.info(
                "saved table, fill=%.1f%%",
                100 * np.count_nonzero(solver.tt) / solver.tt.size,
            )
        if elapsed > max_seconds:
            np.save(tt_path, solver.tt)
            log.info("time cap reached, table saved; rerun to resume")
            return 1


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--width", type=int, default=5)
    ap.add_argument("--height", type=int, default=5)
    ap.add_argument("--tt-bits", type=int, default=24)
    ap.add_argument("--order-ply", type=int, default=6)
    ap.add_argument(
        "--bound-arrows",
        type=int,
        default=0,
        help="min arrows before static bounds apply, -1 disables",
    )
    ap.add_argument("--slice-nodes", type=int, default=20_000_000)
    ap.add_argument("--max-seconds", type=float, default=600)
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--seed", type=int, default=12345)
    a = ap.parse_args()
    setup_logging()
    set_seed(a.seed)
    raise SystemExit(
        run(
            a.width,
            a.height,
            a.tt_bits,
            a.order_ply,
            a.bound_arrows,
            a.slice_nodes,
            a.max_seconds,
            a.overwrite,
        )
    )


if __name__ == "__main__":
    main()
