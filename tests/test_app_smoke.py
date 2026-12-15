from pathlib import Path

from streamlit.testing.v1 import AppTest

from app import build_pdf
from src.cleaning import clean_sales_data
from src.demo import make_demo_sales_data
from src.insights import generate_insights
from src.metrics import calculate_kpis


def test_business_insights_are_generated_for_demo_data():
    data, _ = clean_sales_data(make_demo_sales_data(rows=120, seed=7))
    insights = generate_insights(data)

    assert len(insights) >= 3
    assert all(item.get("title") and item.get("detail") for item in insights)
    assert any(item["title"] == "Analysis scope" for item in insights)


def test_executive_pdf_report_is_created():
    data, _ = clean_sales_data(make_demo_sales_data(rows=120, seed=7))
    pdf = build_pdf(data, calculate_kpis(data), generate_insights(data), "Synthetic test data")

    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 1000


def test_all_dashboard_workspaces_render_without_streamlit_exceptions():
    app_path = Path(__file__).parents[1] / "app.py"
    app = AppTest.from_file(str(app_path), default_timeout=45).run()
    assert not app.exception
    source = app_path.read_text(encoding="utf-8")
    assert "SALESINSIGHT" in source and "si-tap" in source and "si-rise" in source
    assert any(button.label == "Launch sample analytics  →" for button in app.button)
    app.button[0].click().run()
    assert not app.exception

    workspaces = [
        "Executive overview",
        "Products & geography",
        "Customer intelligence",
        "Sales forecasting",
        "Data laboratory",
        "Business insights",
    ]
    for workspace in workspaces:
        app.sidebar.radio[0].set_value(workspace).run()
        assert not app.exception, f"Streamlit raised an exception on {workspace}"
