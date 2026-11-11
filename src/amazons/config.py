"""Project paths, seeding and worker detection."""

from __future__ import annotations

import os
import random
from pathlib import Path

import numpy as np

ROOT: Path = Path(__file__).resolve().parents[2]
CACHE_DIR: Path = ROOT / "cache"
LOG_DIR: Path = ROOT / "logs"
TEMP_DIR: Path = ROOT / "temp"

DEFAULT_SEED: int = 12345


def ensure_dirs() -> None:
    """Create project-local working directories."""
    for d in (CACHE_DIR, LOG_DIR):
        d.mkdir(parents=True, exist_ok=True)


def set_seed(seed: int = DEFAULT_SEED) -> None:
    """Seed all stochastic libraries in use (random, numpy)."""
    random.seed(seed)
    np.random.seed(seed)


def worker_count() -> int:
    """Number of usable CPU workers (respects affinity where available)."""
    if hasattr(os, "sched_getaffinity"):
        return max(1, len(os.sched_getaffinity(0)))
    return max(1, os.cpu_count() or 1)
