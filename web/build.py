"""Inline web/engine.js into the page template and write docs/index.html.

Standard library only, so any CI or host can run it with a plain `python web/build.py`.
docs/ is the deployable site (GitHub Pages, Netlify, Vercel, Cloudflare Pages).
"""

from __future__ import annotations

import logging
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
log = logging.getLogger("amazons.web")


def build() -> Path:
    template = (ROOT / "web" / "index.template.html").read_text(encoding="utf-8")
    engine = (ROOT / "web" / "engine.js").read_text(encoding="utf-8")
    out = ROOT / "docs" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(template.replace("/*ENGINE*/", engine), encoding="utf-8")
    (out.parent / ".nojekyll").write_text(
        "", encoding="utf-8"
    )  # serve files as-is on GitHub Pages
    return out


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO, format="%(levelname)s %(name)s: %(message)s"
    )
    log.info("wrote %s", build())
