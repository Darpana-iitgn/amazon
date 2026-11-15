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

## Fidelity to the two reference papers

Both papers were read in full: Mueller and Tegos [1] (MSRI 42) and the Advances in Computer
Games 10 version of Lieberum [2] (not the TCS 2005 version, which I could not access).
Reproduction commands: `uv run python -m amazons.experiments.paper_tables`, `uv run pytest`.

Mueller and Tegos [1]

| Item | Status |
| --- | --- |
| Regions (8-connected components) | done (`regions.py`) |
| Partition with blockers | done as a heuristic partition (`endgame/blockers.py`), not an exact decomposition |
| Line segment graph, canonical form | done (`lsg.py`); Table 1 reproduced exactly for sizes 1 to 7 (regions 1, 2, 5, 22, 94, 524, 3031; LSGs 1, 1, 3, 11, 42, 199, 960). Size 8: 18770 regions and 4949 LSGs against the paper's 18769 and 4945, cause unknown |
| Defective territories | done (`endgame/territory.py`); Table 2 reproduced exactly for sizes 3 to 7. The table counts single-amazon regions. Size 8 not run (too slow in Python) |
| Filling heuristic | done, gives a guaranteed lower bound |
| Dead-end rule | not implemented: the definition relies on figures I could not recover from the text. Regions of up to 11 points are solved exactly instead |
| Simple zugzwang, simplicity rule, gain | done (`endgame/zugzwang.py`), paper examples tested (-2\|1 = 0, -10\|-2 = -3, 3\|6 = 4) |
| Retreat or trade | done, the paper's numbers are reproduced (8, 9, 3 gives {-3,-6\|5,7} = 0) |
| Knapsack for zugzwangs to save | done and verified against exhaustive play on over 500 random sums. The capacity is T when the loser moves first and T-1 when the winner does, which is how I read "G - k is still a win" |
| Search for small zugzwang regions | done; with the inferred condition that the player forced to move still keeps a profit, no region below size 6 qualifies and exactly four graph classes at size 6 do, as the paper states. The condition is my inference |
| Evaluation of the ARROW program | min-distance territory is available as `T1_ONLY`; only that summary of ARROW was available, so details are unverified |
| Selective search of the best 10 to 15 moves | done (`top_k`) |
| Solving 4x4 and 5x5 | 4x4 second-player win reproduced. 5x5 not solved. 4x5 gives a different result from the paper's table, and my 5x5 start has 260 root moves against the 262 on Mueller's slides, so the start layout is not confirmed |

Lieberum [2]

| Item | Status |
| --- | --- |
| d1, d2, D_j^i, Delta with kappa, t1, t2, c1, c2, w | done as printed (`bot/evaluate.py`); the paper's c1 examples (0.5, 0.25, 0.75) are tested |
| Weights f1..f4 and the malus function f | the paper gives only their properties. My choices satisfy every stated property (tested) and were calibrated by self-play on 6x6, so they are not the paper's |
| Mobility term m with alpha_A and enclosed amazons | done as printed. The paper's worked example (alpha = 35.25) cannot be reproduced from the extracted text |
| Guard term, "generic zugzwang formula" | not in [2]. The proposal attributes them to it, but [2] says zugzwang and defective territory are not discussed |
| Opening book, selective search details | not described in the paper |

Playing strength with these parameters: on 5x5 and 6x6 at depth 2, differences between the full
evaluation and simpler variants are within noise (30 and 20 games), so I make no claim that the
extra terms help.

## About solving bigger boards

Solved so far in this repository: 4x4 (second player wins) and 5x4 (first player wins) for the
start layout used here. 5x5 was attempted and did not finish. Boards of 8x8 and 10x10 are far
beyond any known exhaustive solution; only 5x5 and 6x6 have been solved in the literature,
using large dedicated searches.

## Layout

    src/amazons/board.py, symmetry.py     engine, canonical positions
    src/amazons/regions.py, lsg.py        region split, line segment graph keys
    src/amazons/cgt/                      game sums, canonical form, outcome classes
    src/amazons/endgame/values.py         region values, simplicity rule, classification
    src/amazons/fastsolve.py              compiled (numba) exhaustive solver
    src/amazons/solver.py                 reference solver with switchable speedups
    src/amazons/bot/                      evaluation, alpha-beta, players
    web/, docs/                           browser game
