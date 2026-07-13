"""
main.py
-------
FastAPI application for the Sun Thai Tea sales forecasting dashboard.

Endpoints:
- GET  /api/health              -> simple liveness check
- GET  /api/data                -> cleaned historical sales data (JSON)
- GET  /api/forecast             -> cached SARIMA vs SARIMAX forecast report
- POST /api/forecast/refresh     -> recompute the forecast (slow) and update cache

Run locally:
    uvicorn app.main:app --reload --port 8000
"""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from . import cache
from .data_processing import load_and_clean, to_records
from .forecast import build_forecast_report

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "sunthai_dataset.xls"

app = FastAPI(title="Sun Thai Tea Forecasting API", version="1.0.0")

# Allow the frontend (served from a different origin, e.g. Vercel) to call this API.
# In production, replace "*" with your actual frontend URL.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_dataframe_cache = {"df": None}


def get_dataframe():
    if _dataframe_cache["df"] is None:
        _dataframe_cache["df"] = load_and_clean(DATA_PATH)
    return _dataframe_cache["df"]


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/data")
def get_data():
    """Return the cleaned historical dataset (replaces the old static CSV fetch)."""
    df = get_dataframe()
    return to_records(df)


@app.get("/api/forecast")
def get_forecast():
    """
    Return the cached forecast report. If no cache exists yet, this
    computes it once (first call will be slow), then serves the cache
    afterwards until /api/forecast/refresh is called.
    """
    cached = cache.load_cache()
    if cached is None:
        df = get_dataframe()
        try:
            result = build_forecast_report(df)
        except RuntimeError as e:
            raise HTTPException(status_code=500, detail=str(e))
        cache.save_cache(result)
        return result
    return cached


@app.post("/api/forecast/refresh")
def refresh_forecast():
    """Force a full recomputation of the forecast and update the cache."""
    df = get_dataframe()
    try:
        result = build_forecast_report(df)
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    cache.save_cache(result)
    return result
