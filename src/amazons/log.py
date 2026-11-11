"""Logging setup: console plus a file under the project-local logs/ directory."""

from __future__ import annotations

import logging

from amazons.config import LOG_DIR, ensure_dirs

_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"
_configured = False


def setup_logging(name: str = "amazons", level: int = logging.INFO) -> logging.Logger:
    """Configure the root 'amazons' logger once and return a named child logger."""
    global _configured
    root = logging.getLogger("amazons")
    if not _configured:
        ensure_dirs()
        root.setLevel(level)
        fmt = logging.Formatter(_FORMAT)
        console = logging.StreamHandler()
        console.setFormatter(fmt)
        root.addHandler(console)
        fh = logging.FileHandler(LOG_DIR / "amazons.log")
        fh.setFormatter(fmt)
        root.addHandler(fh)
        _configured = True
    return logging.getLogger(f"amazons.{name}") if name != "amazons" else root
