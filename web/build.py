"""Inline web/engine.js into the page template and write docs/index.html.

docs/ is the GitHub Pages source folder. Run: uv run python web/build.py
"""

from __future__ import annotations

import logging
from pathlib import Path

from amazons.log import setup_logging

ROOT = Path(__file__).resolve().parents[1]
log = logging.getLogger("amazons.web")


def build() -> Path:
    template = (ROOT / "web" / "index.template.html").read_text()
    engine = (ROOT / "web" / "engine.js").read_text()
    out = ROOT / "docs" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(template.replace("/*ENGINE*/", engine))
    return out


if __name__ == "__main__":
    setup_logging()
    log.info("wrote %s", build())
