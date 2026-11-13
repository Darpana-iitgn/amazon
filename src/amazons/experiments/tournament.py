"""Seeded, colour-swapped tournaments and one-feature-removed ablations.

Results go to cache/tournament_<name>.json and are skipped if present unless
--overwrite is given. Games run in a process pool.
"""

from __future__ import annotations

import argparse
import json
import logging
import random
from concurrent.futures import ProcessPoolExecutor

from amazons.board import BLACK, WHITE, initial_position
from amazons.bot.players import (
    ABLATIONS,
    Player,
    ablation_player,
    random_player,
    simple_player,
)
from amazons.bot.search import SearchConfig
from amazons.config import CACHE_DIR, ensure_dirs, set_seed, worker_count
from amazons.log import setup_logging

log = logging.getLogger("amazons.tournament")


def make_player(name: str, rng: random.Random, depth: int, top_k: int) -> Player:
    if name == "random":
        return random_player(rng)
    if name == "simple":
        return simple_player(rng)
    return ablation_player(name, rng, SearchConfig(depth=depth, top_k=top_k))


def play_game(args: tuple[str, str, int, int, int, int, int, int]) -> dict:
    """Play one game; returns the winner colour (0 white, 1 black) and ply count."""
    white_name, black_name, size, depth, top_k, seed, max_plies, random_plies = args
    rng = random.Random(seed)
    players = {
        WHITE: make_player(white_name, rng, depth, top_k),
        BLACK: make_player(black_name, rng, depth, top_k),
    }
    pos = initial_position(size, size)
    plies = 0
    while pos.has_move() and plies < max_plies:
        if plies < random_plies:
            pos = pos.apply(rng.choice(list(pos.moves())))
        else:
            pos = pos.apply(players[pos.turn](pos))
        plies += 1
    winner = pos.winner()
    return {
        "white": white_name,
        "black": black_name,
        "winner": winner,
        "plies": plies,
        "seed": seed,
    }


def match(
    a: str,
    b: str,
    games: int,
    size: int,
    depth: int,
    top_k: int,
    seed: int,
    workers: int,
    random_plies: int,
) -> dict:
    """Play `games` games with colours swapped every game; return a's score."""
    jobs = []
    for g in range(games):
        if g % 2 == 0:
            jobs.append(
                (a, b, size, depth, top_k, seed + g // 2, 4 * size * size, random_plies)
            )
        else:
            jobs.append(
                (b, a, size, depth, top_k, seed + g // 2, 4 * size * size, random_plies)
            )
    with ProcessPoolExecutor(workers) as pool:
        results = list(pool.map(play_game, jobs))
    wins = 0
    for r in results:
        a_colour = WHITE if r["white"] == a else BLACK
        wins += r["winner"] == a_colour
    out = {
        "a": a,
        "b": b,
        "games": games,
        "a_wins": wins,
        "b_wins": games - wins,
        "size": size,
    }
    log.info("%s", json.dumps(out))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--name", default="main")
    ap.add_argument("--games", type=int, default=10)
    ap.add_argument("--size", type=int, default=5)
    ap.add_argument("--depth", type=int, default=2)
    ap.add_argument("--top-k", type=int, default=10)
    ap.add_argument("--seed", type=int, default=12345)
    ap.add_argument(
        "--random-plies", type=int, default=4, help="random opening plies for variety"
    )
    ap.add_argument(
        "--ablation", action="store_true", help="full bot vs each feature removed"
    )
    ap.add_argument("--overwrite", action="store_true")
    a = ap.parse_args()
    setup_logging()
    set_seed(a.seed)
    ensure_dirs()
    path = CACHE_DIR / f"tournament_{a.name}.json"
    if path.exists() and not a.overwrite:
        log.info("exists, skipping: %s", path)
        return
    workers = worker_count()
    if a.ablation:
        pairs = [("full", n) for n in ABLATIONS if n != "full"]
    else:
        pairs = [("full", "random"), ("full", "simple"), ("full", "no_endgame")]
    rows = [
        match(x, y, a.games, a.size, a.depth, a.top_k, a.seed, workers, a.random_plies)
        for x, y in pairs
    ]
    path.write_text(json.dumps({"args": vars(a), "rows": rows}, indent=1))


if __name__ == "__main__":
    main()
