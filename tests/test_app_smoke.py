"""End-to-end Streamlit AppTest smoke test across all four workflow pages."""

from __future__ import annotations

from streamlit.testing.v1 import AppTest


def test_full_streamlit_workflow() -> None:
    at = AppTest.from_file("app.py", default_timeout=15)
    at.run()
    assert not at.exception
    assert at.session_state["current_page"] == "Home"

    # Load sample and navigate to Response Analysis
    load_btn = next(b for b in at.button if b.label == "Load Sample & Start")
    load_btn.click().run()
    assert not at.exception
    assert at.session_state["current_page"] == "Response Analysis"

    # Extract claims from sample response
    extract_btn = next(b for b in at.button if b.label == "Extract Claims")
    extract_btn.click().run()
    assert not at.exception
    assert len(at.session_state["claims"]) >= 4

    # Navigate to Claim Verification
    proceed_btn = next(b for b in at.button if b.label == "Proceed to Claim Verification →")
    proceed_btn.click().run()
    assert not at.exception
    assert at.session_state["current_page"] == "Claim Verification"

    # Update first claim status, URL, notes, and review state
    first_id = at.session_state["claims"][0]["id"]
    at.radio(key=f"status_radio_{first_id}").set_value("Verified").run()
    assert not at.exception
    assert at.session_state["claims"][0]["status"] == "Verified"
    assert at.session_state["claims"][0]["reviewed"] is True

    at.text_input(key=f"url_input_{first_id}").set_value("https://example.edu/source").run()
    at.text_area(key=f"notes_input_{first_id}").set_value("Verified against source.").run()
    at.checkbox(key=f"chk_{first_id}_authority").set_value(True).run()
    assert not at.exception

    # Navigate to Results Dashboard
    dash_btn = next(b for b in at.button if b.label == "View Results Dashboard →")
    dash_btn.click().run()
    assert not at.exception
    assert at.session_state["current_page"] == "Results Dashboard"
    assert any(m.label == "Verified" and m.value == "1" for m in at.metric)
