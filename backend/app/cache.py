"""
cache.py
--------
Very small file-based cache for the forecast report, so the (slow)
grid search only runs when explicitly refreshed instead of on every
request.
"""

import json
from pathlib import Path
from typing import Optional

CACHE_PATH = Path(__file__).resolve().parent.parent / "data" / "forecast_cache.json"


def load_cache() -> Optional[dict]:
    if not CACHE_PATH.exists():
        return None
    with open(CACHE_PATH, "r") as f:
        return json.load(f)


def save_cache(result: dict) -> None:
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CACHE_PATH, "w") as f:
        json.dump(result, f, default=str)


def cache_exists() -> bool:
    return CACHE_PATH.exists()
