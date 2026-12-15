from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_app_starts_with_original_welcome_journey_and_no_demo_mode():
    entrypoint = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(entrypoint)).run()
    assert not app.exception
    assert any("Your data. Your next move." in item.value for item in app.header)
    assert any(button.label == "Build my analytics  →" for button in app.button)
    source = entrypoint.read_text(encoding="utf-8")
    assert "make_demo_sales_data" not in source
    assert "Launch sample analytics" not in source
    assert "guided sample" not in source.lower()
    assert "synthetic demo" not in source.lower()
    assert not app.metric


def test_guided_tour_describes_all_six_workspaces_without_fake_data():
    entrypoint = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(entrypoint)).run()
    app.button(key="start_tour").click().run()
    assert not app.exception
    source = entrypoint.read_text(encoding="utf-8")
    for workspace in (
        "Executive overview",
        "Products & geography",
        "Customer intelligence",
        "Sales forecasting",
        "Data laboratory",
        "Business insights & transaction explorer",
    ):
        assert workspace in source
    assert len(app.get("expander")) >= 7
    assert any(button.label == "Upload my data  →" for button in app.button)
