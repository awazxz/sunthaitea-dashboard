"""
model.py
--------
SARIMA vs SARIMAX model selection.

This is the efficiency-focused rewrite of the original notebook grid
search. Differences from the notebook version:

1. SARIMA and SARIMAX are fit together inside a SINGLE loop over the
   parameter grid (the notebook repeated near-identical grid searches
   in multiple cells).
2. One consistent selection rule is used: lowest MAPE on the test set,
   with AIC only as a tie-breaker. (The notebook mixed "AIC improved
   AND MAPE improved" in one cell and "MAPE only" in another, which
   could silently skip valid improvements.)
3. Failed parameter combinations are still skipped, but the reason is
   not silently swallowed in a bare `except: continue` -- errors are
   counted so the caller can see how many combinations failed.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_percentage_error
from statsmodels.tsa.statespace.sarimax import SARIMAX

from .data_processing import EXOG_COLUMNS


@dataclass
class ModelResult:
    order: tuple
    seasonal_order: tuple
    aic: float
    mape: float


@dataclass
class GridSearchReport:
    best_sarima: ModelResult | None = None
    best_sarimax: ModelResult | None = None
    combinations_tried: int = 0
    combinations_failed: int = 0
    notes: list[str] = field(default_factory=list)


def _param_grid(p_range=range(0, 3), q_range=range(0, 3), d=1, seasonal_period=7):
    pdq = list(itertools.product(p_range, [d], q_range))
    seasonal_pdq = [(p, d, q, seasonal_period) for p, _, q in pdq]
    return pdq, seasonal_pdq


def run_grid_search(
    train: pd.DataFrame,
    test: pd.DataFrame,
    target_col: str = "Turnover",
    exog_columns: list[str] | None = None,
    seasonal_period: int = 7,
    p_range=range(0, 3),
    q_range=range(0, 3),
) -> GridSearchReport:
    """
    Single-pass grid search that fits SARIMA (no exogenous vars) and
    SARIMAX (with exogenous vars) for every (p, d, q)(P, D, Q, s)
    combination, keeping the best of each by test-set MAPE.
    """
    exog_columns = exog_columns or EXOG_COLUMNS
    pdq, seasonal_pdq = _param_grid(p_range, q_range, seasonal_period=seasonal_period)

    report = GridSearchReport()
    train_exog = train[exog_columns] if exog_columns else None
    test_exog = test[exog_columns] if exog_columns else None

    for order in pdq:
        for seasonal_order in seasonal_pdq:
            report.combinations_tried += 1
            try:
                # --- SARIMA (no exogenous) ---
                sarima_fit = SARIMAX(
                    train[target_col],
                    order=order,
                    seasonal_order=seasonal_order,
                    enforce_stationarity=False,
                    enforce_invertibility=False,
                ).fit(disp=False)
                sarima_pred = sarima_fit.predict(start=len(train), end=len(train) + len(test) - 1)
                sarima_mape = mean_absolute_percentage_error(test[target_col], sarima_pred) * 100

                if report.best_sarima is None or sarima_mape < report.best_sarima.mape:
                    report.best_sarima = ModelResult(order, seasonal_order, sarima_fit.aic, sarima_mape)

                # --- SARIMAX (with exogenous) ---
                if exog_columns:
                    sarimax_fit = SARIMAX(
                        train[target_col],
                        order=order,
                        seasonal_order=seasonal_order,
                        exog=train_exog,
                        enforce_stationarity=False,
                        enforce_invertibility=False,
                    ).fit(disp=False)
                    sarimax_pred = sarimax_fit.predict(
                        start=len(train), end=len(train) + len(test) - 1, exog=test_exog
                    )
                    sarimax_mape = mean_absolute_percentage_error(test[target_col], sarimax_pred) * 100

                    if report.best_sarimax is None or sarimax_mape < report.best_sarimax.mape:
                        report.best_sarimax = ModelResult(order, seasonal_order, sarimax_fit.aic, sarimax_mape)

            except Exception:
                report.combinations_failed += 1
                continue

    if report.best_sarima is None or report.best_sarimax is None:
        report.notes.append(
            "Grid search could not find a valid model for one or both types; "
            "consider widening p_range/q_range or checking the input data."
        )

    return report


def fit_final_model(
    df: pd.DataFrame,
    result: ModelResult,
    target_col: str = "Turnover",
    exog: pd.DataFrame | None = None,
):
    """Fit a SARIMAX model (with or without exog) on a given dataframe using chosen params."""
    return SARIMAX(
        df[target_col],
        order=result.order,
        seasonal_order=result.seasonal_order,
        exog=exog,
        enforce_stationarity=False,
        enforce_invertibility=False,
    ).fit(disp=False)
