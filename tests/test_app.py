from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_app_starts_on_the_choice_screen():
    entrypoint = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(entrypoint)).run()
    assert not app.exception
    assert any(button.label == "Launch sample analytics  →" for button in app.button)
    assert any(button.label == "Build my analytics  →" for button in app.button)
    assert not app.metric
