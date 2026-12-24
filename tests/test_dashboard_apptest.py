"""Streamlit AppTest automated tests for dashboard startup, navigation, and state."""

from pathlib import Path
from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def test_dashboard_startup_and_navigation() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    assert not at.exception
    assert "Hotel Overview" in at.radio[0].options
    assert "AI Forecasting and Recommendations" in at.radio[0].options
    assert len(at.radio[0].options) == 9

    # Navigate across all 9 sections without exceptions
    for section in at.radio[0].options:
        at.radio[0].set_value(section)
        at.run()
        assert not at.exception, f"Exception on section {section}: {at.exception}"


def test_dashboard_step_and_state_persistence_across_reruns() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    assert not at.exception

    # Click "Advance 1 Step" in sidebar
    step_btn = next(b for b in at.sidebar.button if b.label == "Advance 1 Step")
    step_btn.click()
    at.run()
    assert not at.exception
    assert at.session_state["runtime"].step_count == 1
    assert len(at.session_state["runtime"].history) == 15

    # Navigate to AI Forecasting and Recommendations and verify no crash
    at.radio[0].set_value("AI Forecasting and Recommendations")
    at.run()
    assert not at.exception
    assert at.session_state["runtime"].step_count == 1
