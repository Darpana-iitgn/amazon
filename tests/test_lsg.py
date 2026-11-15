"""Reproduce Table 1 of Mueller and Tegos [1]: regions and LSGs of sizes 1..7."""

from amazons.lsg import LSG, canonical_key, lsg_from_cells
from amazons.polykings import polykings

PAPER_REGIONS = {1: 1, 2: 2, 3: 5, 4: 22, 5: 94, 6: 524, 7: 3031}
PAPER_LSGS = {1: 1, 2: 1, 3: 3, 4: 11, 5: 42, 6: 199, 7: 960}


def test_table_1_region_and_lsg_counts() -> None:
    shapes = polykings(7)
    for n in range(1, 8):
        assert len(shapes[n]) == PAPER_REGIONS[n], n
        keys = {canonical_key(lsg_from_cells({c: "." for c in s})) for s in shapes[n]}
        assert len(keys) == PAPER_LSGS[n], n


def test_definitions() -> None:
    # a 3-point row: one line of three points; line equals its reverse
    g = lsg_from_cells({(0, 0): ".", (0, 1): ".", (0, 2): "."})
    assert g.lines == ((0, 1, 2),)
    assert g.line_distance(0, 2) == 2
    assert g.is_well_formed() and g.is_connected() and g.max_lines_per_point() == 1
    # the row and a diagonal of three points have the same LSG
    d = lsg_from_cells({(0, 0): ".", (1, 1): ".", (2, 2): "."})
    assert canonical_key(g) == canonical_key(d)
    # amazon labels matter
    a = lsg_from_cells({(0, 0): "W", (0, 1): ".", (0, 2): "."})
    b = lsg_from_cells({(0, 0): ".", (0, 1): "W", (0, 2): "."})
    assert canonical_key(a) != canonical_key(b)
    assert isinstance(a, LSG)


def test_grid_restriction_holds_for_board_regions() -> None:
    for s in polykings(6)[6]:
        g = lsg_from_cells({c: "." for c in s})
        assert g.max_lines_per_point() <= 4
        assert g.is_connected()
