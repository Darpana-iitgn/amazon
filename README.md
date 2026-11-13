# Amazons: endgame solver and playing bot

Game of the Amazons: bitboard engine, small combinatorial game theory library, endgame engine
(region splitting, line segment graph, region values and sums), exhaustive small-board solvers,
and an alpha-beta bot. A playable web version is in `docs/` (GitHub Pages).

## Setup and checks

    uv sync
    uv run ruff check . && uv run ruff format --check .
    uv run ty check
    uv run pytest

## Experiments (all resumable; results land in cache/, logs in logs/)

    uv run python -m amazons.experiments.benchmark --width 4 --height 4
    uv run python -m amazons.experiments.solve --width 5 --height 4 --tt-bits 24
    uv run python -m amazons.experiments.tournament --name main --games 30 --size 6
    uv run python -m amazons.experiments.tournament --name ablation --games 30 --size 6 --ablation

Add `--overwrite` to redo a stage.

## Website

    uv run python web/build.py     # writes docs/index.html from web/engine.js and the template

Enable Pages: repository Settings, Pages, deploy from branch `main`, folder `/docs`.
The JavaScript rules engine is tested against the Python engine ply by ply
(`tests/test_web_parity.py`).

## Layout

    src/amazons/board.py, symmetry.py     engine, canonical positions
    src/amazons/regions.py, lsg.py        region split, line segment graph keys
    src/amazons/cgt/                      game sums, canonical form, outcome classes
    src/amazons/endgame/values.py         region values, simplicity rule, classification
    src/amazons/fastsolve.py              compiled (numba) exhaustive solver
    src/amazons/solver.py                 reference solver with switchable speedups
    src/amazons/bot/                      evaluation, alpha-beta, players
    web/, docs/                           browser game
