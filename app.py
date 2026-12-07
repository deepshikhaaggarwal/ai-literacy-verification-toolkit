"""AI Literacy & Fact-Checking Toolkit — Streamlit Application."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import plotly.graph_objects as go
import streamlit as st

from modules.claim_extractor import (
    count_words,
    extract_claims,
    has_verification_cue,
    next_claim_id,
    validate_input,
)
from modules.report_generator import generate_csv_report, generate_txt_report
from modules.source_credibility import (
    CREDIBILITY_DISCLAIMER,
    CRITERIA,
    checklist_completion,
    validate_url,
)
from modules.verification import (
    STATUS_COLORS,
    STATUS_DESCRIPTIONS,
    STATUS_MISLEADING,
    STATUS_UNVERIFIED,
    STATUS_VERIFIED,
    VALID_STATUSES,
    build_verification_records,
    claims_to_dataframe,
    compute_summary_metrics,
    create_claim_record,
)

BASE_DIR = Path(__file__).resolve().parent
LOGO_PATH = BASE_DIR / "assets" / "logo.png"
SAMPLE_PATH = BASE_DIR / "sample_data" / "sample_response.txt"

PAGES: tuple[str, ...] = (
    "Home",
    "Response Analysis",
    "Claim Verification",
    "Results Dashboard",
)


def init_session_state() -> None:
    """Initialize required session state keys without persisting user data externally."""
    defaults: dict[str, Any] = {
        "current_page": "Home",
        "original_response": "",
        "response_draft": "",
        "claims": [],
        "extraction_mode": "Rule-based sentence parser",
        "confirm_restart": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def navigate_to(page: str) -> None:
    """Switch the active page."""
    if page in PAGES:
        st.session_state["current_page"] = page


def load_sample_text(and_navigate: bool = False) -> None:
    """Load the bundled educational sample response into session state."""
    if SAMPLE_PATH.exists():
        sample_text = SAMPLE_PATH.read_text(encoding="utf-8")
        st.session_state["response_draft"] = sample_text
        st.session_state["original_response"] = sample_text
    if and_navigate:
        navigate_to("Response Analysis")


def clear_input_state() -> None:
    """Clear the text input and extracted claims."""
    st.session_state["response_draft"] = ""
    st.session_state["original_response"] = ""
    st.session_state["claims"] = []


def reset_evaluation() -> None:
    """Clear all current session inputs and claim evaluations."""
    clear_input_state()
    st.session_state["confirm_restart"] = False
    st.session_state["current_page"] = "Response Analysis"


def _find_claim(claim_id: str) -> dict[str, Any] | None:
    """Return the mutable claim dictionary matching claim_id, if present."""
    for claim in st.session_state.get("claims", []):
        if claim.get("id") == claim_id:
            return claim
    return None


def _on_status_change(claim_id: str) -> None:
    claim = _find_claim(claim_id)
    if claim is None:
        return
    new_status = st.session_state[f"status_radio_{claim_id}"]
    claim["status"] = new_status
    if new_status in (STATUS_VERIFIED, STATUS_MISLEADING):
        claim["reviewed"] = True
        st.session_state[f"reviewed_chk_{claim_id}"] = True


def _on_reviewed_change(claim_id: str) -> None:
    claim = _find_claim(claim_id)
    if claim is not None:
        claim["reviewed"] = bool(st.session_state[f"reviewed_chk_{claim_id}"])


def _on_url_change(claim_id: str) -> None:
    claim = _find_claim(claim_id)
    if claim is not None:
        claim["source_url"] = str(st.session_state[f"url_input_{claim_id}"]).strip()


def _on_notes_change(claim_id: str) -> None:
    claim = _find_claim(claim_id)
    if claim is not None:
        claim["notes"] = str(st.session_state[f"notes_input_{claim_id}"])


def _on_checklist_change(claim_id: str, criterion_key: str) -> None:
    claim = _find_claim(claim_id)
    if claim is not None:
        claim["checklist"][criterion_key] = bool(
            st.session_state[f"chk_{claim_id}_{criterion_key}"]
        )


def inject_custom_css() -> None:
    """Apply minimal, readable academic styling and status badge classes."""
    st.markdown(
        """
        <style>
        .block-container {
            max-width: 1080px;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }
        .status-badge {
            display: inline-block;
            padding: 0.22rem 0.65rem;
            border-radius: 999px;
            font-size: 0.82rem;
            font-weight: 600;
            border: 1px solid transparent;
        }
        .cue-pill {
            display: inline-block;
            padding: 0.18rem 0.55rem;
            border-radius: 6px;
            font-size: 0.78rem;
            font-weight: 500;
            background-color: #e0f2fe;
            color: #0369a1;
            border: 1px solid #bae6fd;
            margin-left: 0.4rem;
        }
        .workflow-card {
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 10px;
            padding: 1rem 1.1rem;
            height: 100%;
        }
        .step-num {
            font-size: 0.78rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #1f7a8c;
            margin-bottom: 0.25rem;
        }
        .disclaimer-box {
            background-color: #f1f5f9;
            border-left: 4px solid #1f7a8c;
            padding: 0.85rem 1rem;
            border-radius: 0 8px 8px 0;
            font-size: 0.92rem;
            color: #334155;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def status_badge_html(status: str) -> str:
    """Return an HTML badge styled with the PRD status color palette."""
    palette = STATUS_COLORS.get(status, STATUS_COLORS[STATUS_UNVERIFIED])
    return (
        f"<span class='status-badge' "
        f"style='background:{palette['bg']}; color:{palette['text']}; "
        f"border-color:{palette['border']};'>{status}</span>"
    )


def render_sidebar() -> None:
    """Render sidebar navigation, session progress, and privacy note."""
    with st.sidebar:
        if LOGO_PATH.exists():
            col_logo, col_title = st.columns([1, 3])
            with col_logo:
                st.image(str(LOGO_PATH), width=52)
            with col_title:
                st.markdown("### AI Literacy Toolkit")
                st.caption("Fact-Checking & Source Evaluation")
        else:
            st.markdown("### AI Literacy Toolkit")
            st.caption("Fact-Checking & Source Evaluation")

        st.divider()
        st.markdown("**Workflow Navigation**")

        current = st.session_state["current_page"]
        for idx, page_name in enumerate(PAGES, start=1):
            label = f"{idx}. {page_name}"
            button_type = "primary" if current == page_name else "secondary"
            st.button(
                label,
                key=f"nav_{page_name}",
                use_container_width=True,
                type=button_type,
                on_click=navigate_to,
                args=(page_name,),
            )

        claims = st.session_state["claims"]
        if claims:
            summary = compute_summary_metrics(claims)
            st.divider()
            st.markdown("**Session Progress**")
            st.progress(summary["reviewed_percentage"] / 100.0)
            st.caption(
                f"{summary['reviewed_count']} of {summary['total_claims']} claims reviewed "
                f"({summary['reviewed_percentage']}%)"
            )

        st.divider()
        st.caption(
            "Privacy notice: Submitted text stays only in your active browser session "
            "and is not saved on any server."
        )


def render_home_page() -> None:
    """Page 1: Introduction, AI literacy overview, workflow, and disclaimer."""
    header_col1, header_col2 = st.columns([1, 6], vertical_alignment="center")
    with header_col1:
        if LOGO_PATH.exists():
            st.image(str(LOGO_PATH), width=88)
    with header_col2:
        st.title("AI Literacy & Fact-Checking Toolkit")
        st.markdown(
            "A structured educational workspace to help students, educators, and researchers "
            "critically evaluate AI-generated responses."
        )

    st.markdown(
        "> *\"AI should support human thinking, not replace it. The objective of this toolkit "
        "is not to tell students what to believe, but to teach them how to question, "
        "investigate, and verify what AI tells them.\"*"
    )

    st.subheader("Why Verify AI-Generated Content?")
    st.write(
        "Generative AI systems produce fluent, confident prose, but they can invent statistics, "
        "misstate dates, misattribute studies, or fabricate academic citations. Before relying on "
        "AI output in coursework or research, every factual assertion should be isolated and checked "
        "against independent, credible evidence."
    )

    st.subheader("Five-Step Verification Workflow")
    cols = st.columns(5)
    steps = [
        ("Step 1", "Input", "Paste an AI response from ChatGPT, Gemini, Claude, or similar tools."),
        ("Step 2", "Extract", "Break the text into individual claims and edit or refine the list."),
        ("Step 3", "Review", "Investigate each claim using primary and authoritative sources."),
        ("Step 4", "Verify", "Record status, URLs, notes, and run the 5-point source checklist."),
        ("Step 5", "Report", "Review your summary dashboard and download a CSV or TXT report."),
    ]
    for col, (num, title, desc) in zip(cols, steps):
        with col:
            st.markdown(
                f"<div class='workflow-card'>"
                f"<div class='step-num'>{num}</div>"
                f"<strong>{title}</strong>"
                f"<p style='font-size:0.86rem; color:#475569; margin-top:0.35rem;'>{desc}</p>"
                f"</div>",
                unsafe_allow_html=True,
            )

    st.write("")
    st.markdown(
        "<div class='disclaimer-box'>"
        "<strong>Responsible AI Usage Disclaimer:</strong> This toolkit does <em>not</em> "
        "automatically determine whether an AI response is true or false. Claim extraction "
        "only helps separate sentences for inspection. All verification statuses, source "
        "credibility judgments, and summary scores reflect <strong>your own human evaluation</strong>."
        "</div>",
        unsafe_allow_html=True,
    )

    st.write("")
    cta_col, sample_col, _ = st.columns([2, 2, 3])
    with cta_col:
        st.button(
            "Start Verification →",
            type="primary",
            use_container_width=True,
            on_click=navigate_to,
            args=("Response Analysis",),
        )
    with sample_col:
        if SAMPLE_PATH.exists():
            st.button(
                "Load Sample & Start",
                use_container_width=True,
                on_click=load_sample_text,
                kwargs={"and_navigate": True},
            )


def render_response_analysis_page() -> None:
    """Page 2: AI response input, word count, claim extraction, and claim editing."""
    st.title("Response Analysis")
    st.write(
        "Paste an AI-generated response below, extract individual factual claims, "
        "and refine the list before beginning verification."
    )

    # Restore draft if widget key was garbage-collected after switching pages
    if "response_draft" not in st.session_state:
        st.session_state["response_draft"] = st.session_state.get("original_response", "")

    action_col1, action_col2, _ = st.columns([1.6, 1.2, 4])
    with action_col1:
        if SAMPLE_PATH.exists():
            st.button(
                "Load Sample Response",
                use_container_width=True,
                on_click=load_sample_text,
            )
    with action_col2:
        st.button(
            "Clear Input",
            use_container_width=True,
            on_click=clear_input_state,
        )

    response_text = st.text_area(
        "AI-Generated Response",
        key="response_draft",
        height=220,
        placeholder=(
            "Paste multi-paragraph text generated by ChatGPT, Gemini, Claude, or another AI tool..."
        ),
    )

    words = count_words(response_text)
    st.caption(f"Total word count: **{words}** words")

    with st.expander("Extraction Method Settings (Optional LLM Integration)", expanded=False):
        st.info(
            "By default, claim extraction runs locally using sentence-based parsing with zero "
            "external API calls. If you enable optional LLM-assisted extraction, your text is "
            "sent to the API you specify using your own transient key (never saved)."
        )
        use_llm = st.checkbox(
            "Use optional OpenAI-compatible LLM API for claim extraction",
            value=False,
            key="use_llm_checkbox",
        )
        api_key = ""
        llm_model = "gpt-4o-mini"
        if use_llm:
            api_key = st.text_input(
                "API Key (kept only for this extraction call)",
                type="password",
                placeholder="sk-...",
            )
            llm_model = st.text_input("Model name", value="gpt-4o-mini")

    if st.button("Extract Claims", type="primary"):
        is_valid, err_msg = validate_input(response_text)
        if not is_valid:
            st.warning(err_msg)
        else:
            try:
                extracted = extract_claims(
                    response_text,
                    use_llm=use_llm,
                    api_key=api_key or None,
                    model=llm_model,
                )
            except (ValueError, RuntimeError) as exc:
                st.error(f"LLM extraction failed ({exc}). Falling back to sentence parser.")
                extracted = extract_claims(response_text, use_llm=False)

            if not extracted:
                st.warning("No factual claims could be extracted. Try adding complete sentences.")
            else:
                st.session_state["original_response"] = response_text
                st.session_state["claims"] = build_verification_records(extracted)
                st.session_state["extraction_mode"] = (
                    "LLM-assisted" if (use_llm and api_key) else "Rule-based sentence parser"
                )
                st.success(f"Extracted {len(st.session_state['claims'])} claims for review.")

    claims: list[dict[str, Any]] = st.session_state["claims"]
    if claims:
        st.divider()
        st.subheader(f"Extracted Claims ({len(claims)})")
        st.caption(
            "Review the extracted items below. You can edit wording, remove non-factual "
            "sentences, or add a missed claim before verifying."
        )

        indices_to_remove: list[int] = []
        for idx, claim in enumerate(claims):
            with st.container(border=True):
                top_left, top_right = st.columns([5, 1])
                with top_left:
                    cue_html = (
                        "<span class='cue-pill'>Contains quantitative / citation cue</span>"
                        if claim.get("has_verification_cue")
                        else ""
                    )
                    st.markdown(
                        f"**{claim['id']}** {cue_html}",
                        unsafe_allow_html=True,
                    )
                with top_right:
                    if st.button("Remove", key=f"remove_{claim['id']}", use_container_width=True):
                        indices_to_remove.append(idx)

                updated_text = st.text_area(
                    f"Claim text for {claim['id']}",
                    value=claim["text"],
                    key=f"edit_claim_{claim['id']}",
                    height=68,
                    label_visibility="collapsed",
                )
                if updated_text.strip() != claim["text"]:
                    claim["text"] = updated_text.strip()
                    claim["has_verification_cue"] = has_verification_cue(claim["text"])

        if indices_to_remove:
            for idx in sorted(indices_to_remove, reverse=True):
                claims.pop(idx)
            st.rerun()

        with st.expander("Add a missed claim manually"):
            new_claim_text = st.text_input(
                "New claim statement",
                key="new_manual_claim",
                placeholder="Enter a specific factual claim to verify...",
            )
            if st.button("Add Claim"):
                if new_claim_text.strip():
                    new_id = next_claim_id(claims)
                    claims.append(
                        create_claim_record(
                            claim_id=new_id,
                            text=new_claim_text.strip(),
                            has_verification_cue=has_verification_cue(new_claim_text),
                            extraction_method="manual",
                        )
                    )
                    st.rerun()
                else:
                    st.warning("Please enter text for the new claim.")

        st.write("")
        st.button(
            "Proceed to Claim Verification →",
            type="primary",
            on_click=navigate_to,
            args=("Claim Verification",),
        )


def render_claim_verification_page() -> None:
    """Page 3: Individual claim cards, status selection, URLs, notes, and credibility checklist."""
    st.title("Claim Verification")

    claims: list[dict[str, Any]] = st.session_state["claims"]
    if not claims:
        st.info("No claims extracted yet. Start on the Response Analysis page.")
        st.button(
            "Go to Response Analysis",
            on_click=navigate_to,
            args=("Response Analysis",),
        )
        return

    summary = compute_summary_metrics(claims)
    st.markdown(
        f"**Progress:** {summary['reviewed_count']} / {summary['total_claims']} claims reviewed "
        f"({summary['reviewed_percentage']}%)"
    )
    st.progress(summary["reviewed_percentage"] / 100.0)

    filter_col, legend_col = st.columns([2, 3], vertical_alignment="center")
    with filter_col:
        status_filter = st.selectbox(
            "Filter claims",
            options=["All Claims", "Pending Review", *VALID_STATUSES],
            index=0,
        )
    with legend_col:
        badges = " ".join(status_badge_html(s) for s in VALID_STATUSES)
        st.markdown(f"**Status Key:** {badges}", unsafe_allow_html=True)

    filtered_claims = [
        c
        for c in claims
        if status_filter == "All Claims"
        or (status_filter == "Pending Review" and not c.get("reviewed", False))
        or c.get("status") == status_filter
    ]

    if not filtered_claims:
        st.info("No claims match the selected filter.")

    for claim in filtered_claims:
        cid = claim["id"]
        with st.container(border=True):
            head_left, head_right = st.columns([4, 2], vertical_alignment="center")
            with head_left:
                cue_html = (
                    "<span class='cue-pill'>Statistical / Citation Cue</span>"
                    if claim.get("has_verification_cue")
                    else ""
                )
                st.markdown(
                    f"#### {cid} {status_badge_html(claim['status'])} {cue_html}",
                    unsafe_allow_html=True,
                )
            with head_right:
                reviewed_label = "Reviewed" if claim.get("reviewed", False) else "Not yet reviewed"
                st.caption(f"Review state: **{reviewed_label}**")

            st.markdown(f"> {claim['text']}")

            col_status, col_url = st.columns([1.1, 1.4])
            with col_status:
                current_status = claim.get("status", STATUS_UNVERIFIED)
                st.radio(
                    "Verification Status",
                    options=list(VALID_STATUSES),
                    index=list(VALID_STATUSES).index(current_status),
                    key=f"status_radio_{cid}",
                    on_change=_on_status_change,
                    args=(cid,),
                    help="Select your independent assessment after consulting credible sources.",
                )
                st.caption(STATUS_DESCRIPTIONS[current_status])

                st.checkbox(
                    "Mark claim review as complete",
                    value=bool(claim.get("reviewed", False)),
                    key=f"reviewed_chk_{cid}",
                    on_change=_on_reviewed_change,
                    args=(cid,),
                    help="Check this when you have finished investigating this claim (including if it remains Unverified).",
                )

            with col_url:
                st.text_input(
                    "Supporting Source URL",
                    value=claim.get("source_url", ""),
                    key=f"url_input_{cid}",
                    on_change=_on_url_change,
                    args=(cid,),
                    placeholder="https://...",
                )

                url_ok, url_err = validate_url(claim["source_url"])
                if not url_ok:
                    st.warning(url_err)
                elif claim["source_url"]:
                    st.caption(f"Source link: [{claim['source_url']}]({claim['source_url']})")

                st.text_area(
                    "Verification Notes",
                    value=claim.get("notes", ""),
                    key=f"notes_input_{cid}",
                    on_change=_on_notes_change,
                    args=(cid,),
                    height=95,
                    placeholder="Summarize what the primary source says, discrepancies found, or context needed...",
                )

            completed, total = checklist_completion(claim.get("checklist"))
            with st.expander(
                f"Source Credibility Checklist ({completed}/{total} criteria reviewed)",
                expanded=False,
            ):
                st.caption(CREDIBILITY_DISCLAIMER)
                checklist = claim["checklist"]
                for criterion in CRITERIA:
                    ckey = criterion["key"]
                    st.checkbox(
                        f"**{criterion['label']}** — {criterion['question']}",
                        value=bool(checklist.get(ckey, False)),
                        key=f"chk_{cid}_{ckey}",
                        on_change=_on_checklist_change,
                        args=(cid, ckey),
                        help=criterion["guidance"],
                    )
                    st.caption(criterion["guidance"])

    st.write("")
    nav_col1, nav_col2, _ = st.columns([2, 2, 3])
    with nav_col1:
        st.button(
            "← Back to Response Analysis",
            use_container_width=True,
            on_click=navigate_to,
            args=("Response Analysis",),
        )
    with nav_col2:
        st.button(
            "View Results Dashboard →",
            type="primary",
            use_container_width=True,
            on_click=navigate_to,
            args=("Results Dashboard",),
        )


def render_results_dashboard_page() -> None:
    """Page 4: Verification statistics, charts, pending list, and report export."""
    st.title("Results Dashboard")

    claims: list[dict[str, Any]] = st.session_state["claims"]
    if not claims:
        st.info("No claims available yet. Extract and verify claims first.")
        st.button(
            "Go to Response Analysis",
            on_click=navigate_to,
            args=("Response Analysis",),
        )
        return

    st.markdown(
        "<div class='disclaimer-box'>"
        "<strong>Evaluation Notice:</strong> These figures reflect <strong>your independent "
        "evaluation</strong>, not an automated assessment of factual accuracy."
        "</div>",
        unsafe_allow_html=True,
    )
    st.write("")

    summary = compute_summary_metrics(claims)

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Total Claims", summary["total_claims"])
    m2.metric("Verified", summary["verified_count"])
    m3.metric("Unverified", summary["unverified_count"])
    m4.metric("Misleading / Incorrect", summary["misleading_count"])
    m5.metric("Reviewed", f"{summary['reviewed_percentage']}%")

    st.divider()
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.subheader("Claim Status Breakdown")
        statuses = list(VALID_STATUSES)
        counts = [
            summary["verified_count"],
            summary["unverified_count"],
            summary["misleading_count"],
        ]
        colors = [STATUS_COLORS[s]["hex"] for s in statuses]

        fig_status = go.Figure(
            data=[
                go.Bar(
                    x=statuses,
                    y=counts,
                    marker_color=colors,
                    text=counts,
                    textposition="auto",
                )
            ]
        )
        fig_status.update_layout(
            margin=dict(t=20, b=20, l=20, r=20),
            height=300,
            yaxis=dict(title="Number of Claims", dtick=1, rangemode="tozero"),
            xaxis=dict(title=""),
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_status, use_container_width=True)

    with chart_col2:
        st.subheader("Source Credibility Criteria Reviewed")
        labels = [c["label"] for c in CRITERIA]
        criteria_counts = [
            sum(1 for claim in claims if (claim.get("checklist") or {}).get(c["key"], False))
            for c in CRITERIA
        ]
        fig_checklist = go.Figure(
            data=[
                go.Bar(
                    x=criteria_counts,
                    y=labels,
                    orientation="h",
                    marker_color="#1f7a8c",
                    text=criteria_counts,
                    textposition="auto",
                )
            ]
        )
        fig_checklist.update_layout(
            margin=dict(t=20, b=20, l=20, r=20),
            height=300,
            xaxis=dict(title="Claims Checked", dtick=1, rangemode="tozero"),
            yaxis=dict(autorange="reversed"),
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_checklist, use_container_width=True)

    pending = summary["needs_investigation"]
    st.subheader(f"Claims Requiring Further Investigation ({len(pending)})")
    if not pending:
        st.success("All claims have been reviewed and resolved as Verified or Misleading / Incorrect.")
    else:
        for claim in pending:
            reason = "Not yet marked reviewed" if not claim.get("reviewed") else "Status is Unverified"
            st.markdown(
                f"- **{claim['id']}** ({claim['status']} — *{reason}*): {claim['text']}"
            )
        st.button(
            "Return to Claim Verification",
            on_click=navigate_to,
            args=("Claim Verification",),
        )

    st.divider()
    st.subheader("Complete Evaluation Table")
    df = claims_to_dataframe(claims)
    st.dataframe(
        df[["Claim ID", "Claim", "Status", "Reviewed", "Source URL", "Checklist Score", "Verification Notes"]],
        use_container_width=True,
        hide_index=True,
    )

    st.divider()
    st.subheader("Download Verification Report")
    original_response = st.session_state.get("original_response", "")
    csv_data = generate_csv_report(original_response, claims, summary)
    txt_data = generate_txt_report(original_response, claims, summary)

    dl_col1, dl_col2, reset_col = st.columns([1.5, 1.5, 2])
    with dl_col1:
        st.download_button(
            label="Download CSV Report",
            data=csv_data.encode("utf-8"),
            file_name="ai_verification_report.csv",
            mime="text/csv",
            type="primary",
            use_container_width=True,
        )
    with dl_col2:
        st.download_button(
            label="Download TXT Report",
            data=txt_data.encode("utf-8"),
            file_name="ai_verification_report.txt",
            mime="text/plain",
            use_container_width=True,
        )
    with reset_col:
        if not st.session_state.get("confirm_restart"):
            if st.button("Start New Evaluation", use_container_width=True):
                st.session_state["confirm_restart"] = True
                st.rerun()
        else:
            c1, c2 = st.columns(2)
            with c1:
                st.button(
                    "Confirm Reset",
                    type="primary",
                    use_container_width=True,
                    on_click=reset_evaluation,
                )
            with c2:
                if st.button("Cancel", use_container_width=True):
                    st.session_state["confirm_restart"] = False
                    st.rerun()


def main() -> None:
    """Configure page settings, initialize state, and dispatch active page."""
    st.set_page_config(
        page_title="AI Literacy & Fact-Checking Toolkit",
        page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else None,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    init_session_state()
    inject_custom_css()
    render_sidebar()

    page = st.session_state["current_page"]
    if page == "Home":
        render_home_page()
    elif page == "Response Analysis":
        render_response_analysis_page()
    elif page == "Claim Verification":
        render_claim_verification_page()
    elif page == "Results Dashboard":
        render_results_dashboard_page()


if __name__ == "__main__":
    main()
