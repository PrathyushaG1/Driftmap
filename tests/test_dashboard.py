from streamlit.testing.v1 import AppTest


def test_dashboard_runs_golden_scenario_end_to_end():
    app = AppTest.from_file("src/dashboard/app.py", default_timeout=15).run()
    assert not app.exception
    assert app.text_area[0].value == "Deprecate Payments API v1"

    app.button[0].click().run(timeout=15)

    assert not app.exception
    assert len(app.metric) >= 5
    values = [metric.value for metric in app.metric]
    assert "9" in values
    assert "$15,000" in values
    assert any("Impact analysis complete" in info.value for info in app.info)
