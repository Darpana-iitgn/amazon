"""Zugzwang, after [1] section 5.

Sign convention of this module follows the paper: Black is Left, so a positive
number is a number of free moves for Black. (The rest of the code base uses White
as Left; use `position_zugzwang` to analyse a Position, which converts.)
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from fractions import Fraction

from amazons.board import Position
from amazons.cgt import Game, make
from amazons.cgt.amazons_games import position_game
from amazons.cgt.game import integer
from amazons.endgame.territory import canonical_labelled, region_board
from amazons.endgame.values import number_value, simplest_between
from amazons.polykings import Shape, polykings


@dataclass(frozen=True, slots=True)
class SimpleZugzwang:
    """A simple zugzwang a|b (Definition 9): integers with a < b - 1."""

    a: int  # best option of the player who gains by moving up (Left)
    b: int  # best option of Right
    value: Fraction  # simplest number strictly between a and b

    @property
    def gain(self) -> int:
        """Extra moves the player not in zugzwang gets if the other must move first: b - a - 2."""
        return self.b - self.a - 2


def simple_zugzwang_from_options(a: int, b: int) -> SimpleZugzwang | None:
    """Apply Definition 9 to the game {a | b}."""
    if a >= b - 1:
        return None
    return SimpleZugzwang(a, b, simplest_between(Fraction(a), Fraction(b)))


def _all_integers(games: list[Game]) -> list[int] | None:
    out = []
    for g in games:
        v = number_value(g)
        if v is None or v.denominator != 1:
            return None
        out.append(int(v))
    return out


def position_zugzwang(pos: Position) -> SimpleZugzwang | None:
    """Simple zugzwang of a region, read from the values of its options.

    The paper's definition looks at the option values (a|b), not the canonical form
    of the whole position, because the canonical form of a zugzwang is just a number.
    Left is Black as in the paper, so White's options give b and Black's give a.
    """
    from amazons.board import BLACK, WHITE  # local: keep module import light

    wpos = Position(pos.white, pos.black, pos.arrows, WHITE, pos.width, pos.height)
    bpos = Position(pos.white, pos.black, pos.arrows, BLACK, pos.width, pos.height)
    white_opts = (
        [position_game(wpos.apply(m)) for m in wpos.moves()] if pos.white else []
    )
    black_opts = (
        [position_game(bpos.apply(m)) for m in bpos.moves()] if pos.black else []
    )
    if not white_opts or not black_opts:
        return None
    w_vals = _all_integers(
        white_opts
    )  # White is Left in position_game: these are Left options
    b_vals = _all_integers(black_opts)
    if w_vals is None or b_vals is None:
        return None
    # position_game has White = Left. Convert to the paper (Black = Left): negate and swap.
    a = max(-v for v in b_vals)  # Black's best option, from Black's point of view
    b = min(-v for v in w_vals)  # White's best option, from Black's point of view
    return simple_zugzwang_from_options(a, b)


# ---- retreat or trade (Example 6, Figure 16) --------------------------------


@dataclass(frozen=True, slots=True)
class RetreatOrTrade:
    b1: int  # Black retreats
    b2: int  # Black trades
    w1: int  # White retreats
    w2: int  # White trades
    game: Game

    @property
    def value(self) -> Fraction | None:
        return number_value(self.game)


def retreat_or_trade(w: int, b: int, c: int) -> RetreatOrTrade:
    """Value of the two-sided retreat-or-trade position of Figure 16.

    White defends an area of size w, Black one of size b, and C is a common region
    of size c. The formulas are those printed in the paper:
      B1 = b - 1 - w - c   B2 = c - 1 - w   (Black retreats / trades)
      W1 = b + c - (w - 1) W2 = b - (c - 1) (White retreats / trades)
    G = {B1, B2 | W1, W2} with Black as Left.
    """
    b1, b2 = b - 1 - w - c, c - 1 - w
    w1, w2 = b + c - (w - 1), b - (c - 1)
    game = make([integer(b1), integer(b2)], [integer(w1), integer(w2)])
    return RetreatOrTrade(b1, b2, w1, w2, game)


# ---- playing sums of zugzwangs: knapsack (5.3) ------------------------------


def knapsack_best_set(
    items: list[tuple[int, int]], capacity: int
) -> tuple[int, list[int]]:
    """0/1 knapsack by dynamic programming (pseudo-polynomial, as in [1]).

    items are (weight z_i, gain_i). Returns (best total gain, chosen indices).
    """
    best = [0] * (capacity + 1)
    take: list[list[bool]] = [[False] * (capacity + 1) for _ in items]
    for i, (wt, gain) in enumerate(items):
        for cap in range(capacity, wt - 1, -1):
            if best[cap - wt] + gain > best[cap]:
                best[cap] = best[cap - wt] + gain
                take[i][cap] = True
    chosen: list[int] = []
    cap = capacity
    for i in range(len(items) - 1, -1, -1):
        if take[i][cap]:
            chosen.append(i)
            cap -= items[i][0]
    return best[capacity], sorted(chosen)


def zugzwangs_to_save(
    total: int, zugzwangs: list[SimpleZugzwang], winner_to_move: bool = False
) -> tuple[int, list[int]]:
    """Which zugzwangs the winner should leave for the loser to be forced into.

    [1] takes k as the largest integer such that G - k is still a win for the winner.
    If the loser is to move the winner only needs G - k >= 0, so k = total; if the
    winner is to move he needs G - k > 0, so k = total - 1. Candidates are zugzwangs
    with integer value z in 1..k; the chosen subset has sum z <= k and maximal total
    gain. Verified against exhaustive play in tests/test_combine.py.
    """
    k = total - 1 if winner_to_move else total
    cand = [
        (i, z)
        for i, z in enumerate(zugzwangs)
        if z.value.denominator == 1 and 1 <= z.value <= k
    ]
    best, idx = knapsack_best_set([(int(z.value), z.gain) for _, z in cand], max(k, 0))
    return best, [cand[j][0] for j in idx]


# ---- finding small zugzwang regions (5.2) ----------------------------------


def find_small_zugzwangs(
    max_size: int, profitable_only: bool = False
) -> dict[int, list[tuple[Shape, dict, SimpleZugzwang]]]:
    """All simple-zugzwang regions with both colours present, by size.

    Positions are listed once up to board symmetry (colours are not swapped).
    With profitable_only the player forced to move first must still keep a profit
    (a >= 1 for Black, b <= -1 for White). That reading is inferred, not stated in
    [1]: it reproduces "the four smallest zugzwang positions have size 6".
    """
    out: dict[int, list[tuple[Shape, dict, SimpleZugzwang]]] = {}
    shapes = polykings(max_size)
    for size in range(2, max_size + 1):
        found = []
        seen: set[tuple] = set()
        for shape in shapes[size]:
            for assign in itertools.product(".WB", repeat=size):
                if "W" not in assign or "B" not in assign:
                    continue
                labels = dict(zip(shape, assign, strict=True))
                canon = canonical_labelled(shape, labels)
                if canon in seen:
                    continue
                seen.add(canon)
                pos = region_board(
                    shape,
                    frozenset(c for c, v in labels.items() if v == "W"),
                    frozenset(c for c, v in labels.items() if v == "B"),
                )
                z = position_zugzwang(pos)
                if z is not None and (not profitable_only or z.a >= 1 or z.b <= -1):
                    found.append((shape, labels, z))
        out[size] = found
    return out
