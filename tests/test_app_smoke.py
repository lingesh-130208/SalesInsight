import pandas as pd

from app import build_pdf
from src.cleaning import clean_sales_data
from src.insights import generate_insights
from src.metrics import calculate_kpis, monthly_sales, sales_by_country, top_products


def real_retail_fixture():
    return pd.DataFrame({
        "InvoiceNo": ["A100", "A100", "A101", "A102", "A103", "A104"],
        "InvoiceDate": ["2025-01-03", "2025-01-03", "2025-02-04", "2025-03-05", "2025-04-06", "2025-05-07"],
        "Description": ["Coffee", "Tea", "Coffee", "Bread", "Tea", "Bread"],
        "Quantity": [2, 1, 3, 4, 2, 1],
        "UnitPrice": [100, 80, 100, 40, 80, 40],
        "CustomerID": ["C1", "C1", "C2", "C3", "C1", "C2"],
        "Country": ["India", "India", "India", "UAE", "India", "UAE"],
    })


def test_business_insights_are_generated_from_uploaded_transaction_data():
    data, _ = clean_sales_data(real_retail_fixture())
    insights = generate_insights(data)
    assert len(insights) >= 3
    assert all(item.get("title") and item.get("detail") for item in insights)
    assert any(item["title"] == "Analysis scope" for item in insights)
    assert any(item["title"] == "Leading country" for item in insights)


def test_executive_pdf_report_is_created_from_uploaded_transaction_data():
    data, _ = clean_sales_data(real_retail_fixture())
    pdf = build_pdf(data, calculate_kpis(data), generate_insights(data), "Online Retail.xlsx")
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 1000


def test_all_core_analytics_are_derived_from_uploaded_transactions():
    data, _ = clean_sales_data(real_retail_fixture())
    kpis = calculate_kpis(data)
    assert kpis["revenue"] == 800
    assert kpis["orders"] == 5
    assert kpis["units"] == 13
    assert len(monthly_sales(data)) == 5
    assert top_products(data).iloc[0]["product"] == "Coffee"
    assert sales_by_country(data).iloc[0]["country"] == "India"
