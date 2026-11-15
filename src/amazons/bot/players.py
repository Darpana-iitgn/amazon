"""Players: random, simple greedy bot, and the configurable full bot."""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import replace

from amazons.board import Move, Position
from amazons.bot.evaluate import T1_ONLY, EvalConfig
from amazons.bot.search import SearchConfig, Searcher

Player = Callable[[Position], Move]


def random_player(rng: random.Random) -> Player:
    def play(pos: Position) -> Move:
        return rng.choice(list(pos.moves()))

    return play


def simple_player(rng: random.Random) -> Player:
    """One-ply greedy: minimise the opponent's reply count, then maximise our own mobility."""

    def play(pos: Position) -> Move:
        best, best_s = None, None
        moves = list(pos.moves())
        rng.shuffle(moves)
        for m in moves[:60]:
            child = pos.apply(m)
            s = (-child.count_moves(), rng.random())
            if best_s is None or s > best_s:
                best, best_s = m, s
        assert best is not None
        return best

    return play


def full_player(rng: random.Random, cfg: SearchConfig) -> Player:
    searcher = Searcher(cfg, rng)

    def play(pos: Position) -> Move:
        return searcher.best_move(pos)

    return play


ABLATIONS: dict[str, tuple[EvalConfig, bool]] = {
    "full": (EvalConfig(), True),
    "no_endgame": (EvalConfig(), False),
    "no_king": (EvalConfig(use_king=False), True),
    "no_queen": (EvalConfig(use_queen=False), True),
    "no_phase": (EvalConfig(use_phase=False), True),
    "no_mobility": (EvalConfig(use_mobility=False), True),
    "t1_only": (T1_ONLY, True),  # ARROW-style: territory by queen distance only
}


def ablation_player(name: str, rng: random.Random, base: SearchConfig) -> Player:
    ev, endgame = ABLATIONS[name]
    return full_player(rng, replace(base, eval=ev, use_endgame=endgame))
