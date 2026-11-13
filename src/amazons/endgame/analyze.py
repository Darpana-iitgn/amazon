"""Endgame analyser: values of each region, their sum, and the winner.

Usage: uv run python -m amazons.endgame.analyze board.txt --turn white
Board text uses the render format: W white queen, B black queen, # arrow, . empty.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from amazons.board import BLACK, WHITE, Position, parse_board
from amazons.cgt import ZERO, add, outcome
from amazons.cgt.game import fmt
from amazons.endgame.values import classify, region_value, stops
from amazons.log import setup_logging
from amazons.regions import split_regions

log = logging.getLogger("amazons.analyze")


def analyze(pos: Position, max_cells: int = 14) -> dict:
    """Region-by-region analysis; regions above max_cells live squares are reported unsolved."""
    total = ZERO
    solved = True
    rows = []
    for region in split_regions(pos):
        row: dict = {
            "squares": region.mask.bit_count(),
            "kind": region.kind,
            "empties": region.empties,
        }
        if region.kind != "dead":
            if region.mask.bit_count() > max_cells:
                row["value"] = None
                solved = False
            else:
                g = region_value(pos, region)
                total = add(total, g)
                left, right = stops(g)
                row.update(
                    value=fmt(g),
                    type=classify(g),
                    left_stop=str(left),
                    right_stop=str(right),
                )
        rows.append(row)
    result: dict = {"regions": rows, "solved": solved}
    if solved:
        oc = outcome(total)
        mover_is_left = pos.turn == WHITE
        result.update(
            total=fmt(total),
            outcome=oc,
            mover_wins=oc in (("L", "N") if mover_is_left else ("R", "N")),
            mover="white" if mover_is_left else "black",
        )
    return result


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("board", help="text file with the board, or - for stdin")
    ap.add_argument("--turn", choices=["white", "black"], default="white")
    ap.add_argument("--max-cells", type=int, default=14)
    a = ap.parse_args()
    setup_logging()
    text = sys.stdin.read() if a.board == "-" else Path(a.board).read_text()
    pos = parse_board(text, WHITE if a.turn == "white" else BLACK)
    log.info("%s", json.dumps(analyze(pos, a.max_cells), indent=1))


if __name__ == "__main__":
    main()
