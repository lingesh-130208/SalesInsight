import pandas as pd
import pytest

from src.cleaning import clean_sales_data, normalize_columns
from src.metrics import calculate_kpis, monthly_sales, sales_by_city

def sample_data():
    return pd.DataFrame({
        "Order Date": ["2026-01-05", "2026-01-12", "2026-02-03"],
        "Sales": [100, 250, 150],
        "Quantity": [2, 5, 3],
        "Product Name": ["A", "B", "A"],
        "City": ["Chennai", "Trichy", "Chennai"],
        "Order ID": ["O1", "O2", "O3"],
    })

def test_normalize_columns():
    result = normalize_columns(pd.DataFrame(columns=["Order Date", "Total Amount", "City"]))
    assert list(result.columns) == ["order_date", "sales", "city"]

def test_cleaning_audit():
    raw = sample_data()
    raw.loc[len(raw)] = ["not-a-date", 10, 1, "Bad", "Trichy", "O4"]
    cleaned, audit = clean_sales_data(raw)
    assert len(cleaned) == 3
    assert audit["invalid_or_missing_date_or_sales"] == 1

def test_kpis():
    cleaned, _ = clean_sales_data(sample_data())
    kpis = calculate_kpis(cleaned)
    assert kpis["revenue"] == 500
    assert kpis["orders"] == 3
    assert kpis["units"] == 10
    assert round(kpis["average_order_value"], 2) == 166.67

def test_monthly_sales():
    cleaned, _ = clean_sales_data(sample_data())
    assert monthly_sales(cleaned)["revenue"].tolist() == [350, 150]

def test_city_is_not_fabricated():
    cleaned, _ = clean_sales_data(sample_data())
    assert sales_by_city(cleaned).iloc[0]["city"] == "Chennai"
    assert sales_by_city(cleaned.drop(columns=["city"])).empty

def test_missing_required_fields():
    with pytest.raises(ValueError, match="Required field"):
        clean_sales_data(pd.DataFrame({"Product": ["A"], "Sales": [10]}))
