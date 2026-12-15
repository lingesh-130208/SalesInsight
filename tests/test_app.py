from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_app_starts_without_uploaded_file():
    entrypoint = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(entrypoint)).run()
    assert not app.exception
    assert any("DEMO MODE" in str(item.value) for item in app.info)
    assert not app.get("metric")
