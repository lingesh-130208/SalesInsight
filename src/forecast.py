from __future__ import annotations

import numpy as np
import pandas as pd


def _monthly_series(data: pd.DataFrame) -> pd.Series:
    if not {"order_date", "sales"}.issubset(data.columns):
        raise ValueError("Forecasting requires order_date and sales columns.")
    if data.empty:
        raise ValueError("No transactions are available for forecasting.")
    monthly = (
        data.assign(month=pd.to_datetime(data["order_date"]).dt.to_period("M").dt.to_timestamp())
        .groupby("month")["sales"]
        .sum()
        .sort_index()
    )
    if len(monthly) < 5:
        raise ValueError("At least five months of sales history are required for a holdout evaluation.")
    # Fill missing calendar months with zero so the time axis remains regular.
    full_index = pd.date_range(monthly.index.min(), monthly.index.max(), freq="MS")
    return monthly.reindex(full_index, fill_value=0.0).astype(float)


def _fit_linear_trend(values: np.ndarray, steps: np.ndarray) -> tuple[float, float]:
    slope, intercept = np.polyfit(steps.astype(float), values.astype(float), 1)
    return float(slope), float(intercept)


def forecast_monthly_sales(data: pd.DataFrame, horizon: int = 3) -> dict:
    """Fit a transparent linear-trend baseline and evaluate it on a chronological holdout."""
    if not 1 <= horizon <= 12:
        raise ValueError("Forecast horizon must be between 1 and 12 months.")
    series = _monthly_series(data)
    values = series.to_numpy(dtype=float)
    split = max(3, int(np.floor(len(values) * 0.8)))
    split = min(split, len(values) - 2)
    train = values[:split]
    actual = values[split:]
    train_steps = np.arange(len(train))
    holdout_steps = np.arange(len(train), len(values))
    slope, intercept = _fit_linear_trend(train, train_steps)
    predicted = slope * holdout_steps + intercept

    errors = actual - predicted
    mae = float(np.mean(np.abs(errors)))
    rmse = float(np.sqrt(np.mean(errors ** 2)))
    nonzero = actual != 0
    mape = float(np.mean(np.abs(errors[nonzero] / actual[nonzero])) * 100) if nonzero.any() else None

    all_steps = np.arange(len(values))
    final_slope, final_intercept = _fit_linear_trend(values, all_steps)
    future_steps = np.arange(len(values), len(values) + horizon)
    future_values = final_slope * future_steps + final_intercept
    future_values = np.maximum(future_values, 0.0)
    future_dates = pd.date_range(series.index[-1] + pd.offsets.MonthBegin(1), periods=horizon, freq="MS")

    evaluation = pd.DataFrame({
        "month": series.index[split:],
        "actual_sales": actual,
        "predicted_sales": predicted,
        "absolute_error": np.abs(errors),
    })
    forecast = pd.DataFrame({"month": future_dates, "forecast_sales": future_values})
    return {
        "history": series.rename("sales").rename_axis("month").reset_index(),
        "evaluation": evaluation,
        "forecast": forecast,
        "metrics": {"mae": mae, "rmse": rmse, "mape": mape},
        "model": "Linear trend baseline",
        "train_months": int(len(train)),
        "test_months": int(len(actual)),
        "slope": final_slope,
    }
