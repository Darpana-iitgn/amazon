"""Check defective-region counts against Table 2 of Mueller and Tegos [1]."""

from amazons.endgame.territory import build_defect_table

# (size, defect) -> (board positions, LSGs), from Table 2
PAPER = {
    (3, 1): (2, 1),
    (4, 1): (2, 1),
    (4, 2): (1, 1),
    (5, 1): (37, 6),
    (6, 1): (236, 12),
    (6, 2): (23, 3),
    (7, 1): (2238, 125),
    (7, 2): (101, 8),
    (7, 3): (5, 1),
}


def test_table_2_small_sizes() -> None:
    table = build_defect_table(7)
    got = table.counts()
    for key, expected in PAPER.items():
        assert got.get(key) == expected, (key, got.get(key), expected)
    assert set(got) == set(PAPER)
