"""Endgame analyser: values of each region, their sum, and the winner.

Usage: uv run python -m amazons.endgame.analyze board.txt --turn white
Board text uses the render format: W white queen, B black queen, # arrow, . empty.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from fractions import Fraction
from pathlib import Path

from amazons.board import BLACK, WHITE, Position, parse_board
from amazons.cgt import ZERO, add, outcome
from amazons.cgt.game import fmt
from amazons.endgame.territory import territory_bounds
from amazons.endgame.values import classify, region_value, stops
from amazons.log import setup_logging
from amazons.regions import Region, region_position, split_regions

log = logging.getLogger("amazons.analyze")


def region_bounds(pos: Position, region: Region) -> tuple[int, int]:
    """Bounds (White = Left) on a region too large to solve exactly, as in [1] section 4.

    A territory of one colour is worth between the filling lower bound and its empty
    squares; a contested region is bounded by plus or minus its empty squares.
    """
    if region.kind == "white":
        return territory_bounds(region_board_single(pos, region))
    if region.kind == "black":
        lo, hi = territory_bounds(mirror_to_white(pos, region))
        return -hi, -lo
    return -region.empties, region.empties


def region_board_single(pos: Position, region: Region) -> Position:
    return region_position(pos, region)


def mirror_to_white(pos: Position, region: Region) -> Position:
    """The region with colours swapped so a Black territory can reuse the White routine."""
    sub = region_position(pos, region)
    return Position(sub.black, sub.white, sub.arrows, 0, sub.width, sub.height)


def analyze(pos: Position, max_cells: int = 14) -> dict:
    """Region-by-region analysis.

    Regions up to max_cells live squares get exact game values and the sum decides the
    game for the side to move. Larger regions get the territory bounds of [1]; if every
    region is solved or bounded, a verdict that holds whoever moves is given when the
    bounds decide it (relaxed bounds: lower = right stop - epsilon, upper = left stop + epsilon).
    """
    total = ZERO
    solved = True
    rows = []
    lo = hi = Fraction(0)  # White (Left) perspective bounds on the whole sum
    for region in split_regions(pos):
        row: dict = {
            "squares": region.mask.bit_count(),
            "kind": region.kind,
            "empties": region.empties,
        }
        rows.append(row)
        if region.kind == "dead":
            continue
        if region.mask.bit_count() > max_cells:
            solved = False
            rlo, rhi = region_bounds(pos, region)
            row.update(value=None, bounds=[rlo, rhi])
            lo += rlo
            hi += rhi
            continue
        g = region_value(pos, region)
        total = add(total, g)
        left, right = stops(g)
        row.update(
            value=fmt(g), type=classify(g), left_stop=str(left), right_stop=str(right)
        )
        lo += right
        hi += left
    result: dict = {"regions": rows, "solved": solved, "bounds": [str(lo), str(hi)]}
    if solved:
        oc = outcome(total)
        mover_is_left = pos.turn == WHITE
        result.update(
            total=fmt(total),
            outcome=oc,
            mover_wins=oc in (("L", "N") if mover_is_left else ("R", "N")),
            mover="white" if mover_is_left else "black",
        )
    else:
        result["verdict"] = (
            "white wins" if lo > 0 else "black wins" if hi < 0 else "undecided"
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
