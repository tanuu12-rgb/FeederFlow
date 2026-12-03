"""Shared JSON data loaders for FeederFlow Pune (no external runtime APIs)."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSUMPTIONS_PATH = ROOT_DIR / "assumptions.json"
STATIONS_PATH = ROOT_DIR / "stations.json"
CATCHMENTS_PATH = ROOT_DIR / "data" / "catchments.json"


@lru_cache(maxsize=1)
def load_assumptions() -> dict[str, Any]:
    with ASSUMPTIONS_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def load_stations() -> dict[str, Any]:
    with STATIONS_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def load_catchments() -> dict[str, Any]:
    with CATCHMENTS_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)

