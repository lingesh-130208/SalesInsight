import pandas as pd
import pytest

from src.forecast import forecast_monthly_sales


def monthly_transactions(months=12):
    dates = pd.date_range("2025-01-01", periods=months, freq="MS")
    return pd.DataFrame({
        "order_date": dates,
        "sales": [100 + 10 * index for index in range(months)],
    })


def test_forecast_returns_holdout_metrics_and_future_months():
    result = forecast_monthly_sales(monthly_transactions(), horizon=3)
    assert result["model"] == "Linear trend baseline"
    assert result["train_months"] == 9
    assert result["test_months"] == 3
    assert set(result["metrics"]) == {"mae", "rmse", "mape"}
    assert len(result["evaluation"]) == 3
    assert len(result["forecast"]) == 3
    assert result["forecast"]["month"].min() > result["history"]["month"].max()


def test_forecast_requires_enough_months():
    with pytest.raises(ValueError, match="five months"):
        forecast_monthly_sales(monthly_transactions(4))


def test_forecast_rejects_invalid_horizon():
    with pytest.raises(ValueError, match="between 1 and 12"):
        forecast_monthly_sales(monthly_transactions(), horizon=13)
