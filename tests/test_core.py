from pathlib import Path

import pandas as pd
import pytest

from src.cleaning import clean_sales_data, normalize_columns
from src.customer import customer_summary, repeat_customer_rate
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


def test_common_alternative_headers_are_detected_automatically():
    raw = pd.DataFrame({
        "Purchase Date": ["2026-01-01", "2026-01-02"],
        "Total Sales Amount": ["₹1,200.50", "$300.00"],
        "Item Name": ["Notebook", "Pen"],
        "Town": ["Chennai", "Trichy"],
        "Buyer ID": ["C1", "C2"],
    })
    cleaned, _ = clean_sales_data(raw)
    assert cleaned["sales"].tolist() == [1200.50, 300.00]
    assert cleaned["product"].tolist() == ["Notebook", "Pen"]
    assert cleaned["city"].tolist() == ["Chennai", "Trichy"]
    assert cleaned["customer_id"].tolist() == ["C1", "C2"]


def test_decimal_comma_amount_is_parsed():
    raw = pd.DataFrame({"Date": ["2026-01-01"], "Revenue": ["45,06"]})
    cleaned, _ = clean_sales_data(raw)
    assert cleaned["sales"].iloc[0] == 45.06


def test_uploaded_retail_transactions_produce_expected_business_metrics():
    raw = pd.DataFrame({
        "Purchase Date": ["2026-01-05", "2026-01-12", "2026-02-03", "2026-02-18", "2026-03-02", "2026-03-15"],
        "Total Sales Amount": [1200.50, 850.00, 2450.75, 675.25, 900.00, 3190.00],
        "Item Name": ["Notebook", "Pen", "Backpack", "Notebook", "Pen", "Backpack"],
        "Town": ["Chennai", "Trichy", "Chennai", "Madurai", "Trichy", "Chennai"],
        "Buyer ID": ["C001", "C002", "C001", "C003", "C002", "C004"],
        "Quantity": [2, 5, 1, 3, 4, 2],
        "Order Number": ["ORD-001", "ORD-002", "ORD-003", "ORD-004", "ORD-005", "ORD-006"],
    })
    cleaned, audit = clean_sales_data(raw)
    kpis = calculate_kpis(cleaned)
    customers = customer_summary(cleaned)
    assert len(cleaned) == 6
    assert audit["output_rows"] == 6
    assert audit["invalid_or_missing_date_or_sales"] == 0
    assert kpis["revenue"] == 9266.50
    assert kpis["orders"] == 6
    assert kpis["units"] == 17
    assert round(kpis["average_order_value"], 2) == 1544.42
    assert len(customers) == 4
    assert round(repeat_customer_rate(cleaned), 2) == 33.33
    assert sales_by_city(cleaned).iloc[0]["city"] == "Chennai"



def test_country_revenue_is_available_without_fabricating_city():
    from src.metrics import sales_by_country

    source = pd.DataFrame({
        "Order Date": ["2026-01-01", "2026-01-02", "2026-01-03"],
        "Sales": [100.0, 50.0, 250.0],
        "Country": ["United Kingdom", "France", "United Kingdom"],
    })
    cleaned, _ = clean_sales_data(source)
    result = sales_by_country(cleaned)
    assert result.iloc[0]["country"] == "United Kingdom"
    assert result.iloc[0]["revenue"] == 350.0
    assert sales_by_city(cleaned).empty
