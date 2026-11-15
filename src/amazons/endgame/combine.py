"""Sums of numbers and simple zugzwangs: winner and optimal final margin.

Components follow the paper's convention (Black = Left, positive = Black's free
moves): ("i", n) is the integer n, ("z", a, b) is the simple zugzwang {a | b}.
The margin is the winner's number of spare moves when the loser can no longer
move, which is the tie-break score used in tournaments [1].
"""

from __future__ import annotations

import functools
from fractions import Fraction

from amazons.endgame.values import simplest_between
from amazons.endgame.zugzwang import simple_zugzwang_from_options, zugzwangs_to_save

Component = tuple  # ("i", n) or ("z", a, b)
BIG = 10_000


def component_value(c: Component) -> Fraction:
    if c[0] == "i":
        return Fraction(c[1])
    return simplest_between(Fraction(c[1]), Fraction(c[2]))


def total_value(components: list[Component]) -> Fraction:
    return sum((component_value(c) for c in components), Fraction(0))


def formula_margin(
    components: list[Component], left_to_move: bool
) -> tuple[str, int] | None:
    """Winner and margin by the knapsack theory of [1], when it applies.

    Applies to integer total value T != 0 with every zugzwang having a >= 0
    (Left is the winner) or b <= 0 (Right is the winner, by symmetry).
    """
    total = total_value(components)
    if total.denominator != 1 or total == 0:
        return None
    t = int(total)
    if t < 0:  # mirror the sum so the winner is Left
        mirrored = [
            ("i", -c[1]) if c[0] == "i" else ("z", -c[2], -c[1]) for c in components
        ]
        res = formula_margin(mirrored, not left_to_move)
        return None if res is None else ("right", res[1])
    zs = []
    for c in components:
        if c[0] == "z":
            z = simple_zugzwang_from_options(c[1], c[2])
            if z is None or c[1] < 0:
                return None
            zs.append(z)
    winner_to_move = left_to_move
    gain, _ = zugzwangs_to_save(t, zs, winner_to_move)
    margin = (t - 1 if winner_to_move else t) + gain
    return "left", margin


def exact_margin(components: list[Component], left_to_move: bool) -> tuple[str, int]:
    """Winner and margin under optimal play, by exhaustive search (small sums only).

    Players prefer winning, then a larger margin (or a smaller one when losing).
    """

    @functools.cache
    def score(comps: tuple, left: bool) -> int:
        moves = []
        for i, c in enumerate(comps):
            rest = comps[:i] + comps[i + 1 :]
            if left:
                if c[0] == "i" and c[1] > 0:
                    moves.append(rest + (("i", c[1] - 1),))
                if c[0] == "z":
                    moves.append(rest + (("i", c[1]),))
            else:
                if c[0] == "i" and c[1] < 0:
                    moves.append(rest + (("i", c[1] + 1),))
                if c[0] == "z":
                    moves.append(rest + (("i", c[2]),))
        moves = [tuple(sorted(x for x in m if x != ("i", 0))) for m in moves]
        if not moves:
            total = sum(c[1] for c in comps if c[0] == "i")
            return (-BIG - abs(total)) if left else (BIG + abs(total))
        vals = [score(m, not left) for m in moves]
        return max(vals) if left else min(vals)

    start = tuple(sorted(c for c in components if c != ("i", 0)))
    s = score(start, left_to_move)
    return ("left", s - BIG) if s > 0 else ("right", -s - BIG)
