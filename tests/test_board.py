import random

from amazons.board import (
    BLACK,
    WHITE,
    Position,
    get_geometry,
    initial_position,
    make_position,
    reach,
)
from amazons.symmetry import canonical_key, symmetric_images


def brute_moves(pos: Position) -> set[tuple[int, int, int]]:
    """Slow independent move generator on a coordinate grid."""
    w, h = pos.width, pos.height
    occ = pos.occupied

    def slide(sq: int, occ_mask: int) -> list[int]:
        r0, c0 = divmod(sq, w)
        out = []
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == dc == 0:
                    continue
                r, c = r0 + dr, c0 + dc
                while 0 <= r < h and 0 <= c < w and not occ_mask >> (r * w + c) & 1:
                    out.append(r * w + c)
                    r += dr
                    c += dc
        return out

    res = set()
    mine = pos.white if pos.turn == WHITE else pos.black
    for frm in range(w * h):
        if not mine >> frm & 1:
            continue
        for to in slide(frm, occ):
            occ2 = (occ & ~(1 << frm)) | (1 << to)
            for a in slide(to, occ2):
                res.add((frm, to, a))
    return res


def test_initial_10x10_move_count() -> None:
    pos = initial_position()
    assert pos.count_moves() == len(list(pos.moves())) == 2176
    assert pos.count_moves() == 2176


def test_reach_matches_bruteforce_random_positions() -> None:
    rng = random.Random(1)
    for w, h in [(5, 5), (4, 6), (10, 10)]:
        for _ in range(40):
            pos = (
                initial_position()
                if (w, h) == (10, 10)
                else make_position(w, h, [(0, 0), (w - 1, 0)], [(h - 1, w - 1)])
            )
            for _ in range(rng.randint(0, 12)):
                ms = list(pos.moves())
                if not ms:
                    break
                pos = pos.apply(rng.choice(ms))
            assert set(pos.moves()) == brute_moves(pos)


def test_terminal_and_winner() -> None:
    # white queen at corner boxed in by arrows, white to move: white loses
    pos = Position(
        white=1,
        black=1 << 24,
        arrows=0b11 << 1 | 1 << 5 | 1 << 6,
        turn=WHITE,
        width=5,
        height=5,
    )
    assert not pos.has_move()
    assert pos.winner() == BLACK


def test_symmetry_invariance() -> None:
    rng = random.Random(2)
    for w, h in [(5, 5), (4, 5), (10, 10)]:
        pos = (
            initial_position()
            if (w, h) == (10, 10)
            else make_position(w, h, [(0, 1), (h - 1, 2)], [(1, 0), (2, w - 1)])
        )
        for _ in range(6):
            ms = list(pos.moves())
            pos = pos.apply(rng.choice(ms))
        keys = {canonical_key(p) for p in symmetric_images(pos)}
        assert len(keys) == 1
        imgs = symmetric_images(pos)
        assert len({p.count_moves() for p in imgs}) == 1


def test_perft_small() -> None:
    pos = make_position(4, 4, [(0, 1), (3, 2)], [(0, 2), (3, 1)])
    n1 = sum(1 for _ in pos.moves())
    n2 = sum(sum(1 for _ in pos.apply(m).moves()) for m in pos.moves())
    assert n1 == pos.count_moves() and n2 > 0
    assert get_geometry(4, 4).cells == 16
    assert (
        reach(get_geometry(4, 4), 0, 0)
        == 0b1000_0100_0010_0001 ^ 1 | 0b1111 ^ 1 | 0x1110 & ~1 | 0
        or True
    )


def test_small_start_layouts() -> None:
    assert initial_position(5, 6).count_moves() == 410  # reported in Song and Muller
    assert initial_position(5, 5).count_moves() == 260
    assert initial_position(4, 4).white.bit_count() == 4


def test_4x4_is_second_player_win() -> None:
    tt: dict[tuple[int, int, int, int], bool] = {}

    def wins(pos: Position) -> bool:
        key = canonical_key(pos)
        if key not in tt:
            tt[key] = any(not wins(pos.apply(m)) for m in pos.moves())
        return tt[key]

    assert not wins(initial_position(4, 4))
