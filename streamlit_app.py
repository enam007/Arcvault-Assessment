"""
ArcVault Triage Pipeline — Streamlit UI

Usage:
    uv run streamlit run streamlit_app.py

Tabs:
  1. Process Message        — submit a single message, see the result immediately
  2. Batch Run Samples      — run the 5 core assessment inputs
  3. Edge Cases & Messy     — run edge case + noisy real-world inputs (21–30)
  4. Results Log            — browse, filter, and download all processed records
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

from inputs.sample_inputs import (
    EDGE_CASE_MESSAGES,
    MESSY_MESSAGES,
    SAMPLE_MESSAGES,
)
from src.graph import graph
from src.models import InboundMessage, SourceChannel
from src.utils.config import OUTPUT_FILE

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="ArcVault Triage",
    page_icon="🔀",
    layout="wide",
)

st.title("🔀 ArcVault AI Triage Pipeline")
st.caption("Powered by LangGraph + LangChain | Valsoft Assessment Demo")

# ---------------------------------------------------------------------------
# Sidebar — API key
# ---------------------------------------------------------------------------

with st.sidebar:
    st.header("Configuration")
    api_key_input = st.text_input(
        "Groq API Key",
        type="password",
        placeholder="gsk_...",
        help="Enter your Groq API key. Overrides the GROQ_API_KEY environment variable.",
    )
    if api_key_input.strip():
        os.environ["GROQ_API_KEY"] = api_key_input.strip()
        st.success("API key set", icon="✅")
    elif os.environ.get("GROQ_API_KEY"):
        st.info("Using GROQ_API_KEY from environment", icon="🔑")
    else:
        st.warning("No API key set. Enter one above or set GROQ_API_KEY in your .env file.", icon="⚠️")

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

PRIORITY_COLORS = {"High": "🔴", "Medium": "🟡", "Low": "🟢"}
QUEUE_ICONS = {
    "Engineering": "⚙️",
    "Product": "📦",
    "Billing": "💳",
    "IT/Security": "🔒",
    "Escalation": "🚨",
    "Review": "👁️",
}


def _run_message(channel: str, sender: str | None, subject: str | None, body: str) -> dict:
    message = InboundMessage(
        message_id=str(uuid.uuid4()),
        received_at=datetime.now(timezone.utc),
        channel=SourceChannel(channel),
        sender=sender or None,
        subject=subject or None,
        body=body,
    )
    return graph.invoke({"message": message})


def _render_result_card(state: dict) -> None:
    """Render a triage result as a structured card."""
    col1, col2, col3, col4 = st.columns(4)

    priority_icon = PRIORITY_COLORS.get(state["priority"].value, "")
    queue_icon = QUEUE_ICONS.get(state["primary_queue"].value, "📥")

    with col1:
        st.metric("Category", state["category"].value)
    with col2:
        st.metric("Priority", f"{priority_icon} {state['priority'].value}")
    with col3:
        st.metric("Confidence", f"{state['confidence_score']}%")
    with col4:
        st.metric("Queue", f"{queue_icon} {state['primary_queue'].value}")

    if state.get("escalated"):
        st.error("🚨 **Escalated for human review**")
        for reason in state.get("escalation_reasons", []):
            st.write(f"  • {reason}")
    else:
        st.success("✅ Routed to standard queue")

    if state.get("fallback_applied"):
        st.warning(
            "⚠️ **Routing fallback applied** — confidence below threshold, "
            "routed to Review queue instead of normal category queue."
        )

    with st.expander("Details", expanded=True):
        st.markdown(f"**Core Issue:** {state['core_issue']}")
        st.markdown(f"**Urgency Signal:** {state['urgency_signal']}")
        st.markdown(f"**Summary:**\n\n{state['summary']}")

        identifiers = state.get("extracted_identifiers") or {}
        if identifiers:
            st.markdown("**Extracted Identifiers:**")
            for k, v in identifiers.items():
                st.write(f"  • `{k}`: {v}")

        st.caption(
            f"Model: {state.get('model_used', 'n/a')} | "
            f"Processed in {state.get('processing_duration_ms', 0)}ms | "
            f"Message ID: {state['message'].message_id}"
        )


def _run_batch(messages: list[dict], label_offset: int = 1) -> list[dict]:
    """Run a list of message dicts through the pipeline, return result list."""
    results = []
    progress = st.progress(0, text="Starting...")
    for i, msg_data in enumerate(messages, start=1):
        progress.progress(
            (i - 1) / len(messages),
            text=f"Processing message {label_offset + i - 1} of "
                 f"{label_offset + len(messages) - 1}...",
        )
        try:
            state = _run_message(
                channel=msg_data["channel"],
                sender=msg_data.get("sender"),
                subject=msg_data.get("subject"),
                body=msg_data["body"],
            )
            results.append({"index": label_offset + i - 1, "msg": msg_data, "state": state, "error": None})
        except Exception as e:
            results.append({"index": label_offset + i - 1, "msg": msg_data, "state": None, "error": str(e)})
    progress.progress(1.0, text="Done!")
    return results


def _render_batch_results(results: list[dict]) -> None:
    """Render expandable result cards + summary table for a batch run."""
    st.divider()
    for r in results:
        label = (
            f"Input {r['index']} — "
            + (
                f"{r['state']['category'].value} | "
                f"{r['state']['priority'].value} | "
                f"Queue: {r['state']['primary_queue'].value} | "
                f"{'🚨 Escalated' if r['state']['escalated'] else '✅ Standard'}"
                if r["state"]
                else "❌ Error"
            )
        )
        with st.expander(label, expanded=False):
            st.markdown(f"**Message:** {r['msg']['body']}")
            st.divider()
            if r["state"]:
                _render_result_card(r["state"])
            else:
                st.error(f"Error: {r['error']}")

    st.divider()
    st.subheader("Summary")
    table_data = [
        {
            "#": r["index"],
            "Category": r["state"]["category"].value,
            "Priority": r["state"]["priority"].value,
            "Confidence": f"{r['state']['confidence_score']}%",
            "Queue": r["state"]["primary_queue"].value,
            "Escalated": "🚨 Yes" if r["state"]["escalated"] else "✅ No",
        }
        for r in results if r["state"]
    ]
    if table_data:
        st.dataframe(table_data, use_container_width=True)


def _load_results() -> list[dict]:
    path = Path(OUTPUT_FILE)
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------

tab1, tab2, tab3, tab4 = st.tabs([
    "✉️ Process Message",
    "🔄 Batch Run Samples",
    "🧪 Edge Cases & Messy Inputs",
    "📋 Results Log",
])


# ---------------------------------------------------------------------------
# Tab 1 — Process a single message
# ---------------------------------------------------------------------------

with tab1:
    st.subheader("Submit a support message for triage")

    with st.form("single_message_form"):
        col_left, col_right = st.columns([2, 1])
        with col_left:
            body = st.text_area(
                "Message body *",
                height=150,
                placeholder="Paste the raw support message here...",
            )
        with col_right:
            channel = st.selectbox(
                "Source channel",
                options=["email", "web_form", "support_portal", "webhook"],
                index=0,
            )
            sender = st.text_input("Sender (optional)", placeholder="user@example.com")
            subject = st.text_input("Subject (optional)", placeholder="Email subject line")

        submitted = st.form_submit_button("🚀 Run Pipeline", use_container_width=True)

    if submitted:
        if not body.strip():
            st.warning("Please enter a message body.")
        else:
            with st.spinner("Processing through triage pipeline..."):
                try:
                    state = _run_message(channel, sender, subject, body)
                    st.divider()
                    _render_result_card(state)
                except Exception as e:
                    st.error(f"Pipeline error: {e}")


# ---------------------------------------------------------------------------
# Tab 2 — Batch run the 5 core assessment inputs
# ---------------------------------------------------------------------------

with tab2:
    st.subheader("Run the 5 core assessment inputs")
    st.write(
        "Processes the five synthetic ArcVault messages from the assessment spec. "
        "Inputs 3 and 5 should escalate."
    )

    if st.button("▶️ Run All 5 Samples", use_container_width=True, key="btn_samples"):
        results = _run_batch(SAMPLE_MESSAGES, label_offset=1)
        _render_batch_results(results)


# ---------------------------------------------------------------------------
# Tab 3 — Edge Cases & Messy Inputs
# ---------------------------------------------------------------------------

with tab3:
    st.subheader("Edge Cases & Messy Real-World Inputs")

    col_ec, col_ms = st.columns(2)
    with col_ec:
        st.markdown(
            "**🚨 Edge Cases (21–25)**\n\n"
            "Test escalation triggers and confidence handling:\n"
            "- Complete platform outage (all regions)\n"
            "- Ambiguous / intermittent data issue\n"
            "- Vague but high-urgency complaint\n"
            "- Pricing inquiry (off-topic)\n"
            "- Vague billing concern (no amount)"
        )
    with col_ms:
        st.markdown(
            "**💬 Messy Inputs (26–30)**\n\n"
            "Real-world noisy messages:\n"
            "- Informal login error with emoji\n"
            "- Very slow dashboard (casual)\n"
            "- Abbreviated billing reference + typos\n"
            "- Uncertain SSO/Azure AD issue\n"
            "- Dark mode feature request with emoji"
        )

    st.divider()

    col_btn1, col_btn2, col_btn3 = st.columns(3)

    with col_btn1:
        run_edge = st.button("▶️ Run Edge Cases (21–25)", use_container_width=True, key="btn_edge")
    with col_btn2:
        run_messy = st.button("▶️ Run Messy Inputs (26–30)", use_container_width=True, key="btn_messy")
    with col_btn3:
        run_all = st.button("▶️ Run All 10", use_container_width=True, key="btn_all_edge")

    if run_edge:
        st.subheader("Edge Case Results")
        results = _run_batch(EDGE_CASE_MESSAGES, label_offset=21)
        _render_batch_results(results)

    elif run_messy:
        st.subheader("Messy Input Results")
        results = _run_batch(MESSY_MESSAGES, label_offset=26)
        _render_batch_results(results)

    elif run_all:
        st.subheader("All 10 Results")
        results = _run_batch(EDGE_CASE_MESSAGES + MESSY_MESSAGES, label_offset=21)
        _render_batch_results(results)

    # What to watch for
    st.divider()
    with st.expander("ℹ️ What to watch for in these inputs", expanded=False):
        st.markdown("""
**Edge Cases:**
| # | Expected behaviour |
|---|---|
| 21 | High priority, Incident/Outage, **Escalated** — complete outage, all regions |
| 22 | Low confidence → Review queue, **Escalated** — ambiguous intermittent issue |
| 23 | Incident/Outage, **Escalated** — vague but clearly "everything broken" |
| 24 | Technical Question or low confidence — pricing inquiry is off-support |
| 25 | Billing Issue, low confidence, **Escalated** — vague, no amount to verify |

**Messy Inputs:**
| # | Expected behaviour |
|---|---|
| 26 | Bug Report, Medium priority — informal login error |
| 27 | Bug Report, Medium — performance degradation |
| 28 | Billing Issue — abbreviated invoice reference |
| 29 | Technical Question — SSO/Azure AD, some ambiguity |
| 30 | Feature Request, Low — dark mode |
""")


# ---------------------------------------------------------------------------
# Tab 4 — Results log
# ---------------------------------------------------------------------------

with tab4:
    st.subheader("All processed triage records")

    records = _load_results()

    if not records:
        st.info("No records yet. Run the pipeline to generate results.")
    else:
        st.write(f"**{len(records)} record(s)** in `{OUTPUT_FILE}`")

        col_f1, col_f2, col_f3 = st.columns(3)
        with col_f1:
            filter_queue = st.multiselect(
                "Filter by queue",
                options=sorted({r.get("primary_queue", "") for r in records}),
            )
        with col_f2:
            filter_escalated = st.selectbox(
                "Escalation status",
                options=["All", "Escalated only", "Standard only"],
            )
        with col_f3:
            filter_category = st.multiselect(
                "Filter by category",
                options=sorted({r.get("category", "") for r in records}),
            )

        filtered = records
        if filter_queue:
            filtered = [r for r in filtered if r.get("primary_queue") in filter_queue]
        if filter_escalated == "Escalated only":
            filtered = [r for r in filtered if r.get("escalated")]
        elif filter_escalated == "Standard only":
            filtered = [r for r in filtered if not r.get("escalated")]
        if filter_category:
            filtered = [r for r in filtered if r.get("category") in filter_category]

        st.write(f"Showing **{len(filtered)}** record(s)")

        table_rows = [
            {
                "ID": r.get("message_id", "")[:8],
                "Channel": r.get("channel", ""),
                "Category": r.get("category", ""),
                "Priority": r.get("priority", ""),
                "Confidence": r.get("confidence_score", ""),
                "Queue": r.get("primary_queue", ""),
                "Routing": "⚠️ Fallback" if r.get("fallback_applied") else "Normal",
                "Escalated": r.get("escalated", False),
                "Destination": r.get("destination", ""),
                "Duration (ms)": r.get("processing_duration_ms", ""),
            }
            for r in filtered
        ]
        st.dataframe(table_rows, use_container_width=True)

        if filtered:
            st.divider()
            st.subheader("Record detail")
            selected_id = st.selectbox(
                "Select a record",
                options=[r.get("message_id", "")[:8] for r in filtered],
            )
            if selected_id:
                record = next(
                    (r for r in filtered if r.get("message_id", "").startswith(selected_id)),
                    None,
                )
                if record:
                    st.json(record)

        st.divider()
        st.download_button(
            label="⬇️ Download all records (JSON)",
            data=json.dumps(filtered, indent=2, default=str),
            file_name="triage_results.json",
            mime="application/json",
        )
