"""Reproduce the region tables of Mueller and Tegos [1] and compare with the paper.

Table 1: number of regions and of distinct line segment graphs by size.
Table 2: single-amazon defective regions by size and defect.
Writes cache/paper_tables.json; skipped if present unless --overwrite.
"""

from __future__ import annotations

import argparse
import json
import logging

from amazons.config import CACHE_DIR, ensure_dirs
from amazons.endgame.territory import build_defect_table
from amazons.log import setup_logging
from amazons.lsg import canonical_key, lsg_from_cells
from amazons.polykings import polykings

log = logging.getLogger("amazons.tables")

PAPER_T1 = {
    1: (1, 1),
    2: (2, 1),
    3: (5, 3),
    4: (22, 11),
    5: (94, 42),
    6: (524, 199),
    7: (3031, 960),
    8: (18769, 4945),
}
PAPER_T2 = {
    (3, 1): (2, 1),
    (4, 1): (2, 1),
    (4, 2): (1, 1),
    (5, 1): (37, 6),
    (6, 1): (236, 12),
    (6, 2): (23, 3),
    (7, 1): (2238, 125),
    (7, 2): (101, 8),
    (7, 3): (5, 1),
    (8, 1): (16442, 666),
    (8, 2): (1111, 71),
    (8, 3): (12, 1),
}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--max-size", type=int, default=7, help="sizes above 7 are slow in Python"
    )
    ap.add_argument("--overwrite", action="store_true")
    a = ap.parse_args()
    setup_logging()
    ensure_dirs()
    path = CACHE_DIR / "paper_tables.json"
    if path.exists() and not a.overwrite:
        log.info("exists, skipping: %s", path)
        return
    shapes = polykings(a.max_size)
    t1 = {}
    for n in range(1, a.max_size + 1):
        keys = {canonical_key(lsg_from_cells({c: "." for c in s})) for s in shapes[n]}
        t1[n] = {"regions": len(shapes[n]), "lsgs": len(keys), "paper": PAPER_T1.get(n)}
        log.info(
            "table 1 size %d: regions %d, LSGs %d, paper %s",
            n,
            len(shapes[n]),
            len(keys),
            PAPER_T1.get(n),
        )
    table = build_defect_table(a.max_size)
    t2 = {}
    for key, (pos, lsg) in table.counts().items():
        t2[f"{key[0]},{key[1]}"] = {
            "positions": pos,
            "lsgs": lsg,
            "paper": PAPER_T2.get(key),
        }
        log.info(
            "table 2 size %d defect %d: %d/%d, paper %s",
            key[0],
            key[1],
            pos,
            lsg,
            PAPER_T2.get(key),
        )
    path.write_text(json.dumps({"table1": t1, "table2": t2}, indent=1))


if __name__ == "__main__":
    main()
