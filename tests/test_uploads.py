from io import BytesIO

import pandas as pd

from app import read_upload
from src.cleaning import clean_sales_data, normalize_columns
from src.metrics import calculate_kpis


def named_buffer(payload: bytes, name: str) -> BytesIO:
    buffer = BytesIO(payload)
    buffer.name = name
    return buffer


def test_real_sample_csv_upload_parser_and_cleaning_pipeline():
    csv_text = (
        "Purchase Date,Total Sales Amount,Item Name,Town,Buyer ID,Quantity,Order Number\n"
        '2026-01-05,"₹1,200.50",Notebook,Chennai,C001,2,ORD-001\n'
        '2026-01-12,"₹850.00",Pen,Trichy,C002,5,ORD-002\n'
        '2026-02-03,"₹2,450.75",Backpack,Chennai,C001,1,ORD-003\n'
        '2026-02-18,"₹675.25",Notebook,Madurai,C003,3,ORD-004\n'
        '2026-03-02,"₹3,100.00",Calculator,Coimbatore,C004,2,ORD-005\n'
        '2026-03-19,"₹990.00",Pen,Trichy,C002,6,ORD-006\n'
    )
    uploaded = named_buffer(csv_text.encode("utf-8-sig"), "sample_sales_upload.csv")

    raw = read_upload(uploaded)
    cleaned, audit = clean_sales_data(raw)
    kpis = calculate_kpis(cleaned)

    assert set(["order_date", "sales", "product", "city", "customer_id", "quantity", "order_id"]).issubset(raw.columns)
    assert len(cleaned) == 6
    assert audit["output_rows"] == 6
    assert kpis["revenue"] == 9266.50
    assert kpis["orders"] == 6
    assert kpis["units"] == 19


def test_semicolon_delimited_csv_upload_is_detected():
    csv_text = (
        "Transaction Date;Net Sales;Product Name;City\n"
        "2026-01-01;100.50;Notebook;Chennai\n"
        "2026-01-02;200.00;Pen;Trichy\n"
    )
    uploaded = named_buffer(csv_text.encode("utf-8"), "semicolon_sales.csv")

    raw = read_upload(uploaded)
    cleaned, _ = clean_sales_data(raw)

    assert len(cleaned) == 2
    assert cleaned["sales"].tolist() == [100.50, 200.00]
    assert cleaned["city"].tolist() == ["Chennai", "Trichy"]


def test_excel_upload_parser_and_cleaning_pipeline():
    source = pd.DataFrame({
        "Invoice Date": ["2026-04-01", "2026-04-02"],
        "Grand Total": [1250.0, 750.0],
        "Item Name": ["Chair", "Desk"],
        "Buyer ID": ["B1", "B2"],
    })
    workbook = BytesIO()
    source.to_excel(workbook, index=False, engine="openpyxl")
    uploaded = named_buffer(workbook.getvalue(), "sales_upload.xlsx")

    raw = read_upload(uploaded)
    cleaned, _ = clean_sales_data(raw)
    kpis = calculate_kpis(cleaned)

    assert len(cleaned) == 2
    assert kpis["revenue"] == 2000.0
    assert set(["order_date", "sales", "product", "customer_id"]).issubset(cleaned.columns)


def test_uploaded_multimonth_transactions_support_forecasting():
    from src.forecast import forecast_monthly_sales

    rows = []
    for month in range(1, 13):
        rows.append({
            "Order Date": f"2025-{month:02d}-10",
            "Sales": 1000 + month * 100,
            "Product": "Retail item",
            "City": "Chennai",
            "Customer ID": f"C{month % 3}",
            "Order ID": f"INV-{month}",
            "Quantity": month,
        })
    uploaded = named_buffer(pd.DataFrame(rows).to_csv(index=False).encode("utf-8"), "actual_upload_fixture.csv")
    raw = read_upload(uploaded)
    cleaned, audit = clean_sales_data(raw)
    forecast = forecast_monthly_sales(cleaned, horizon=3)
    assert len(cleaned) == 12
    assert audit["output_rows"] == 12
    assert cleaned["customer_id"].nunique() == 3
    assert len(forecast["history"]) == 12
    assert len(forecast["forecast"]) == 3



def test_excel_upload_combines_all_non_empty_worksheets():
    workbook = BytesIO()
    with pd.ExcelWriter(workbook, engine="openpyxl") as writer:
        pd.DataFrame({
            "Order Date": ["2026-01-01"],
            "Sales": [100.0],
            "Product": ["Notebook"],
        }).to_excel(writer, sheet_name="January", index=False)
        pd.DataFrame({
            "Invoice Date": ["2026-02-01"],
            "Grand Total": [250.0],
            "Item Name": ["Pen"],
            "City": ["Chennai"],
        }).to_excel(writer, sheet_name="February", index=False)
        pd.DataFrame().to_excel(writer, sheet_name="Empty", index=False)
    uploaded = named_buffer(workbook.getvalue(), "multi_sheet_sales.xlsx")

    raw = read_upload(uploaded)
    cleaned, _ = clean_sales_data(raw)
    kpis = calculate_kpis(cleaned)

    assert len(cleaned) == 2
    assert kpis["revenue"] == 350.0
    assert set(cleaned["product"].dropna()) == {"Notebook", "Pen"}


def test_missing_order_ids_are_counted_without_undercounting_customer_orders():
    from src.customer import customer_summary, repeat_customer_rate

    data = pd.DataFrame({
        "customer_id": ["C1", "C1", "C2"],
        "order_id": ["O1", None, "O2"],
        "order_date": pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-03"]),
        "sales": [100.0, 50.0, 75.0],
        "quantity": [1, 1, 1],
    })

    summary = customer_summary(data).set_index("customer_id")
    assert summary.loc["C1", "orders"] == 2
    assert summary.loc["C1", "revenue"] == 150.0
    assert calculate_kpis(data)["orders"] == 3
    assert repeat_customer_rate(data) == 50.0


def test_cleaning_accepts_mixed_iso_and_localized_date_formats():
    from src.cleaning import clean_sales_data

    source = pd.DataFrame({
        "Order Date": ["31/12/2026", "12/31/2026", "2026-11-30", "01/02/2026"],
        "Sales": [100.0, 200.0, 300.0, 400.0],
    })

    cleaned, audit = clean_sales_data(source)

    assert len(cleaned) == 4
    assert cleaned["order_date"].dt.strftime("%Y-%m-%d").tolist() == [
        "2026-12-31", "2026-12-31", "2026-11-30", "2026-02-01"
    ]
    assert audit["invalid_or_missing_date_or_sales"] == 0


def test_uci_online_retail_compact_headers_are_detected_and_sales_are_derived():
    # Mirrors the original UCI Online Retail.xlsx header names and value formats.
    source = pd.DataFrame({
        "InvoiceNo": ["536365", "536366", "C536367"],
        "StockCode": ["85123A", "71053", "22752"],
        "Description": ["WHITE HANGING HEART T-LIGHT HOLDER", "WHITE METAL LANTERN", "SET 7 BABUSHKA NESTING BOXES"],
        "Quantity": [6, 6, -2],
        "InvoiceDate": ["2010-12-01 08:26:00", "2010-12-01 08:28:00", "2010-12-01 08:34:00"],
        "UnitPrice": [2.55, 3.39, 7.65],
        "CustomerID": [17850, 17850, 17850],
        "Country": ["United Kingdom", "United Kingdom", "United Kingdom"],
    })
    raw = normalize_columns(source)
    assert {"order_date", "quantity", "unit_price", "product", "order_id", "customer_id"}.issubset(raw.columns)
    assert "sales" not in raw.columns

    cleaned, audit = clean_sales_data(source)

    assert cleaned["sales"].tolist() == [15.30, 20.34, -15.30]
    assert cleaned["order_id"].tolist() == ["536365", "536366", "C536367"]
    assert cleaned["customer_id"].astype(str).tolist() == ["17850", "17850", "17850"]
    assert audit["return_transactions"] == 1
    assert audit["output_rows"] == 3
