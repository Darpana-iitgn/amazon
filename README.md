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

## Website and deployment

The game is one static file, `docs/index.html` (HTML, CSS, JavaScript engine and bot inlined,
no external requests, no build step needed to serve it). Modes: you vs bot, two players, bot vs
bot. Features: hints, territory overlay, evaluation bar, replay bar, undo, resign, save/load
moves as text, light and dark themes, saved settings, and a background-thread bot with timed
iterative deepening.

Rebuild after editing `web/engine.js` or `web/index.template.html`:

    python web/build.py            # standard library only

Free hosting, pick one:

* GitHub Pages, simplest: Settings, Pages, Source "Deploy from a branch", branch `main`, folder `/docs`.
* GitHub Pages via Actions: Settings, Pages, Source "GitHub Actions". `.github/workflows/pages.yml`
  rebuilds and deploys on every push to `main`.
* Netlify: import the repository, it reads `netlify.toml` (publish `docs`). Or drag the `docs` folder in.
* Vercel: import the repository, it reads `vercel.json`.
* Cloudflare Pages: build command `python3 web/build.py`, output directory `docs`.

The JavaScript rules engine is tested against the Python engine move by move
(`tests/test_web_parity.py`), and the page is driven end to end through its own click handlers
by `web/check_ui.js`.

## About solving bigger boards

Solved so far in this repository: 4x4 (second player wins) and 5x4 (first player wins) for the
start layout used here. 5x5 was attempted and did not finish. Boards of 8x8 and 10x10 are
far beyond any known exhaustive solution; only 5x5 and 6x6 have been solved in the literature,
using large dedicated searches. The bot on those boards is heuristic, not perfect.

## Layout

    src/amazons/board.py, symmetry.py     engine, canonical positions
    src/amazons/regions.py, lsg.py        region split, line segment graph keys
    src/amazons/cgt/                      game sums, canonical form, outcome classes
    src/amazons/endgame/values.py         region values, simplicity rule, classification
    src/amazons/fastsolve.py              compiled (numba) exhaustive solver
    src/amazons/solver.py                 reference solver with switchable speedups
    src/amazons/bot/                      evaluation, alpha-beta, players
    web/, docs/                           browser game
