"""The JavaScript rules engine must agree with the Python engine ply by ply."""

import json
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from amazons.board import Position, initial_position, move_to_str
from amazons.bot.evaluate import evaluate

ROOT = Path(__file__).resolve().parents[1]


def signature(pos: Position) -> str:
    out = []
    for sq in range(pos.width * pos.height):
        b = 1 << sq
        out.append(
            "1"
            if pos.white & b
            else "2"
            if pos.black & b
            else "3"
            if pos.arrows & b
            else "0"
        )
    return "".join(out)


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_js_engine_matches_python(tmp_path: Path) -> None:
    rng = random.Random(99)
    games = []
    for w, h in [(4, 4), (5, 5), (6, 6), (5, 4), (10, 10)]:
        for _ in range(3 if (w, h) == (10, 10) else 6):
            pos = initial_position(w, h)
            sigs, counts, moves, names = [signature(pos)], [], [], []
            evals = [evaluate(pos)]
            for _ in range(rng.randint(6, 40) if (w, h) != (10, 10) else 12):
                ms = list(pos.moves())
                if not ms:
                    break
                m = rng.choice(ms)
                counts.append(len(ms))
                names.append(move_to_str(m, w))
                moves.append(m[0] | (m[1] << 8) | (m[2] << 16))
                pos = pos.apply(m)
                sigs.append(signature(pos))
                evals.append(evaluate(pos))
            games.append(
                {
                    "w": w,
                    "h": h,
                    "sig": sigs,
                    "counts": counts,
                    "moves": moves,
                    "names": names,
                    "evals": evals,
                    "has_move_end": pos.has_move(),
                }
            )
    fixture = tmp_path / "fixture.json"
    fixture.write_text(json.dumps(games))
    res = subprocess.run(
        ["node", str(ROOT / "web" / "check_engine.js"), str(fixture)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr
    assert "ok:" in res.stdout


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_ui_plays_full_games_through_click_handlers() -> None:
    build = subprocess.run(
        ["uv", "run", "python", str(ROOT / "web" / "build.py")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert build.returncode == 0, build.stderr
    res = subprocess.run(
        ["node", str(ROOT / "web" / "check_ui.js")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr + res.stdout
    assert "ui ok" in res.stdout
