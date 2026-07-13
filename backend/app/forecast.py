"""
forecast.py
-----------
Builds the full forecast report: fits the best SARIMA/SARIMAX models,
evaluates them on a held-out test set, then re-fits on the FULL dataset
to project `future_steps` days ahead.

Key improvement over the notebook:
The notebook projected future exogenous variables (weather, promotion)
by simply repeating the last known day's values for every future day.
Here, future exogenous values are estimated per calendar month from
historical seasonal averages instead:
  - Weather_Category_Num -> mean value for that month across all
    history (rounded to nearest valid category)
  - Promotion -> most frequent (mode) value for that month
This is still an assumption (we don't know the *actual* future
weather/promotion), but it reflects a seasonal pattern rather than
freezing a single day's snapshot.
"""

from __future__ import annotations

from datetime import datetime, timezone

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_percentage_error

from .data_processing import EXOG_COLUMNS, to_records
from .model import ModelResult, fit_final_model, run_grid_search


def train_test_split(df: pd.DataFrame, train_ratio: float = 0.8):
    split_idx = int(len(df) * train_ratio)
    return df.iloc[:split_idx].copy(), df.iloc[split_idx:].copy()


def _estimate_future_exog(df: pd.DataFrame, future_dates: pd.DatetimeIndex) -> pd.DataFrame:
    """Estimate future exogenous values using per-month seasonal patterns."""
    history = df.copy()
    history["_month"] = history["Day/Date"].dt.month

    monthly_weather = history.groupby("_month")["Weather_Category_Num"].mean()
    monthly_promo = history.groupby("_month")["Promotion"].agg(
        lambda s: s.mode().iloc[0] if not s.mode().empty else 0
    )

    overall_weather_mean = history["Weather_Category_Num"].mean()
    overall_promo_mode = history["Promotion"].mode().iloc[0] if not history["Promotion"].mode().empty else 0

    rows = []
    for date in future_dates:
        month = date.month
        weather_val = monthly_weather.get(month, overall_weather_mean)
        promo_val = monthly_promo.get(month, overall_promo_mode)
        rows.append({"Weather_Category_Num": round(weather_val), "Promotion": int(promo_val)})

    return pd.DataFrame(rows, index=future_dates)


def build_forecast_report(
    df: pd.DataFrame,
    future_steps: int = 30,
    train_ratio: float = 0.8,
    p_range=range(0, 3),
    q_range=range(0, 3),
    seasonal_period: int = 7,
) -> dict:
    """
    Run the complete pipeline: split -> grid search -> evaluate ->
    refit on full data -> forecast future_steps days ahead.
    Returns a JSON-serializable dict.
    """
    train, test = train_test_split(df, train_ratio)

    report = run_grid_search(
        train, test,
        exog_columns=EXOG_COLUMNS,
        seasonal_period=seasonal_period,
        p_range=p_range, q_range=q_range,
    )

    if report.best_sarima is None or report.best_sarimax is None:
        raise RuntimeError(
            "Grid search failed to find a valid SARIMA/SARIMAX model. "
            f"Tried {report.combinations_tried} combinations, "
            f"{report.combinations_failed} failed."
        )

    # --- Evaluate on the held-out test set (for reported MAPE) ---
    sarima_test_model = fit_final_model(train, report.best_sarima)
    sarimax_test_model = fit_final_model(train, report.best_sarimax, exog=train[EXOG_COLUMNS])

    sarima_test_pred = sarima_test_model.predict(start=len(train), end=len(train) + len(test) - 1)
    sarimax_test_pred = sarimax_test_model.predict(
        start=len(train), end=len(train) + len(test) - 1, exog=test[EXOG_COLUMNS]
    )

    sarima_mape = mean_absolute_percentage_error(test["Turnover"], sarima_test_pred) * 100
    sarimax_mape = mean_absolute_percentage_error(test["Turnover"], sarimax_test_pred) * 100

    # --- Refit on the FULL dataset for production forecasting ---
    sarima_full = fit_final_model(df, report.best_sarima)
    sarimax_full = fit_final_model(df, report.best_sarimax, exog=df[EXOG_COLUMNS])

    in_sample_sarima = sarima_full.predict(start=0, end=len(df) - 1).round().astype(int)
    in_sample_sarimax = sarimax_full.predict(start=0, end=len(df) - 1, exog=df[EXOG_COLUMNS]).round().astype(int)

    history = df.copy()
    history["SARIMA_Prediction"] = in_sample_sarima.values
    history["SARIMAX_Prediction"] = in_sample_sarimax.values
    history["SARIMA_MAPE"] = round(sarima_mape, 2)
    history["SARIMAX_MAPE"] = round(sarimax_mape, 2)

    # --- Future forecast ---
    last_date = df["Day/Date"].iloc[-1]
    future_dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=future_steps, freq="D")
    future_exog = _estimate_future_exog(df, future_dates)

    future_sarima = sarima_full.get_forecast(steps=future_steps).predicted_mean.round().astype(int)
    future_sarimax = sarimax_full.get_forecast(
        steps=future_steps, exog=future_exog[EXOG_COLUMNS]
    ).predicted_mean.round().astype(int)

    future_df = pd.DataFrame({
        "Day/Date": future_dates,
        "Turnover": None,
        "SARIMA_Prediction": future_sarima.values,
        "SARIMAX_Prediction": future_sarimax.values,
        "SARIMA_MAPE": None,
        "SARIMAX_MAPE": None,
        "Weather_Category_Num": future_exog["Weather_Category_Num"].values,
        "Promotion": future_exog["Promotion"].values,
    })

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "best_params": {
            "sarima": {"order": report.best_sarima.order, "seasonal_order": report.best_sarima.seasonal_order},
            "sarimax": {"order": report.best_sarimax.order, "seasonal_order": report.best_sarimax.seasonal_order},
        },
        "metrics": {
            "sarima_mape": round(sarima_mape, 2),
            "sarimax_mape": round(sarimax_mape, 2),
            "combinations_tried": report.combinations_tried,
            "combinations_failed": report.combinations_failed,
        },
        "history": to_records(history),
        "future": to_records(future_df),
    }
