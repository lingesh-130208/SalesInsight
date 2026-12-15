import pandas as pd

from src.cleaning import clean_sales_data
from src.demo import make_demo_sales_data


def test_demo_data_is_reproducible_and_complete():
    first = make_demo_sales_data(rows=250, seed=7)
    second = make_demo_sales_data(rows=250, seed=7)
    pd.testing.assert_frame_equal(first, second)
    cleaned, audit = clean_sales_data(first)
    assert len(cleaned) > 200
    assert {"order_date", "sales", "city", "product", "category", "customer_id"} <= set(cleaned.columns)
    assert audit["input_rows"] == 250


def test_amount_alias_and_city_alias_are_recognized():
    raw = pd.DataFrame({
        "Transaction Date": ["2026-01-01"],
        "Amount Paid": ["₹1,250.00"],
        "Customer City": ["Chennai"],
    })
    cleaned, _ = clean_sales_data(raw)
    assert cleaned.iloc[0]["sales"] == 1250
    assert cleaned.iloc[0]["city"] == "Chennai"
