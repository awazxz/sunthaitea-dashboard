"""
cache.py
--------
Very small file-based cache for the forecast report, so the (slow)
grid search only runs when explicitly refreshed instead of on every
request.

On Vercel, the project folder is read-only at runtime, so writes go
to /tmp instead. Reads check /tmp first (latest refresh), falling
back to the bundled data/forecast_cache.json if /tmp is empty
(e.g. right after a cold start).
"""
import json
import os
from pathlib import Path
from typing import Optional

# Original bundled cache (read-only on Vercel, read/write locally)
BUNDLED_CACHE_PATH = Path(__file__).resolve().parent.parent / "data" / "forecast_cache.json"

# Where we actually write new results
if os.environ.get("VERCEL"):
    WRITABLE_CACHE_PATH = Path("/tmp/forecast_cache.json")
else:
    WRITABLE_CACHE_PATH = BUNDLED_CACHE_PATH


def load_cache() -> Optional[dict]:
    if WRITABLE_CACHE_PATH.exists():
        with open(WRITABLE_CACHE_PATH, "r") as f:
            return json.load(f)
    if BUNDLED_CACHE_PATH.exists():
        with open(BUNDLED_CACHE_PATH, "r") as f:
            return json.load(f)
    return None


def save_cache(result: dict) -> None:
    WRITABLE_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(WRITABLE_CACHE_PATH, "w") as f:
        json.dump(result, f, default=str)


def cache_exists() -> bool:
    return WRITABLE_CACHE_PATH.exists() or BUNDLED_CACHE_PATH.exists()