import pandas as pd

from src.cleaning import clean_sales_data
from src.customer import customer_summary, repeat_customer_rate
from src.insights import generate_insights


def test_currency_symbols_and_commas_are_parsed():
    raw = pd.DataFrame({"Date": ["2026-01-01", "2026-01-02"], "Revenue": ["₹1,200.50", "$300.00"]})
    cleaned, _ = clean_sales_data(raw)
    assert cleaned["sales"].tolist() == [1200.50, 300.00]


def test_returns_are_preserved_as_negative_sales():
    raw = pd.DataFrame({"Date": ["2026-01-01", "2026-01-02"], "Revenue": ["100", "(₹25.00)"]})
    cleaned, audit = clean_sales_data(raw)
    assert cleaned["sales"].tolist() == [100.0, -25.0]
    assert audit["return_transactions"] == 1


def test_customer_summary_and_repeat_rate():
    raw = pd.DataFrame({
        "Order Date": ["2026-01-01", "2026-01-05", "2026-01-06"],
        "Sales": [100, 200, 50],
        "Order ID": ["A", "B", "C"],
        "Customer ID": ["C1", "C1", "C2"],
        "Quantity": [1, 2, 1],
    })
    cleaned, _ = clean_sales_data(raw)
    summary = customer_summary(cleaned)
    assert summary.iloc[0]["customer_id"] == "C1"
    assert summary.iloc[0]["orders"] == 2
    assert round(repeat_customer_rate(cleaned), 2) == 50.00


def test_insights_are_based_on_selected_data():
    raw = pd.DataFrame({
        "Order Date": ["2026-01-01", "2026-02-01"],
        "Sales": [100, 200],
        "Product": ["Pen", "Book"],
        "Category": ["Stationery", "Books"],
        "City": ["Chennai", "Trichy"],
    })
    cleaned, _ = clean_sales_data(raw)
    result = generate_insights(cleaned)
    assert any(item["title"] == "Leading product" and "Book" in item["detail"] for item in result)
    assert any(item["title"] == "Monthly revenue movement" for item in result)
