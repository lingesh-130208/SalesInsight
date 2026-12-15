from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_app_starts_with_real_data_upload_and_no_demo_mode():
    entrypoint = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(entrypoint)).run()
    assert not app.exception
    assert any("Connect your sales data" in item.value for item in app.header)
    assert len(app.get("file_uploader")) == 1
    source = entrypoint.read_text(encoding="utf-8")
    assert "make_demo_sales_data" not in source
    assert "Launch sample analytics" not in source
    assert "guided sample" not in source.lower()
    assert not app.metric
