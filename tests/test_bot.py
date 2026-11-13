import random

from amazons.board import initial_position
from amazons.bot.evaluate import evaluate
from amazons.bot.players import full_player, random_player
from amazons.bot.search import SearchConfig


def test_eval_is_antisymmetric_at_start() -> None:
    # layout is colour-symmetric by reflection, so a start eval should be near zero
    assert abs(evaluate(initial_position(6, 6))) < 3.0


def test_bot_returns_legal_moves_and_finishes_game() -> None:
    rng = random.Random(1)
    bot = full_player(rng, SearchConfig(depth=1, top_k=6))
    rnd = random_player(rng)
    pos = initial_position(5, 5)
    for _ in range(80):
        if not pos.has_move():
            break
        m = (bot if pos.turn == 0 else rnd)(pos)
        assert m in set(pos.moves())
        pos = pos.apply(m)
