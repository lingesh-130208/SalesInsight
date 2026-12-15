from streamlit.testing.v1 import AppTest


def test_app_starts_without_uploaded_file():
    app = AppTest.from_file("app.py").run()
    assert not app.exception
    assert any("Upload a sales dataset" in str(item.value) for item in app.info)
