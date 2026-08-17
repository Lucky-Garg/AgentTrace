"""
dashboard/app.py — Streamlit real-time dashboard for AgentTrace.

Features:
  - Submit a new research query
  - Monitor pipeline status in real time
  - Browse agent results with confidence visualizations
  - Inspect conflict resolution decisions
  - Browse full audit trail
  - Replay any event by event_id
"""

from __future__ import annotations

import os
import time
from datetime import datetime
from typing import Any, Dict, List

import streamlit as st
import firebase_admin
from firebase_admin import credentials, firestore
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="AgentTrace Dashboard",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS
# ---------------------------------------------------------------------------

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .main { background: #0d1117; }

    .metric-card {
        background: linear-gradient(135deg, #1a1f2e 0%, #16213e 100%);
        border: 1px solid #30363d;
        border-radius: 12px;
        padding: 20px;
        text-align: center;
        margin-bottom: 12px;
    }
    .metric-card h2 { color: #58a6ff; font-size: 2rem; margin: 0; }
    .metric-card p  { color: #8b949e; font-size: 0.85rem; margin: 4px 0 0; }

    .agent-pill {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
    }
    .pill-discovery  { background: #1c4a6e; color: #58a6ff; }
    .pill-extraction { background: #1c3a1e; color: #3fb950; }
    .pill-synthesis  { background: #3d2b00; color: #e3b341; }
    .pill-validation { background: #3d1c1c; color: #f85149; }

    .status-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
    }
    .status-processing { background: #1c3d5a; color: #79c0ff; }
    .status-completed  { background: #1a3c20; color: #56d364; }
    .status-failed     { background: #3d1a1a; color: #f85149; }
    .status-pending    { background: #2d2a1a; color: #e3b341; }

    .conflict-card {
        background: #1c1a2e;
        border-left: 3px solid #d29922;
        border-radius: 0 8px 8px 0;
        padding: 14px 18px;
        margin-bottom: 10px;
    }
    .winner-badge {
        background: #1a3c20;
        color: #56d364;
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 0.75rem;
        font-weight: 700;
    }
    .audit-row { border-bottom: 1px solid #21262d; padding: 8px 0; }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Firebase connection
# ---------------------------------------------------------------------------

@st.cache_resource
def get_firestore():
    cred_path = os.getenv("FIREBASE_CREDENTIALS", "serviceAccountKey.json")
    if not firebase_admin._apps:
        if os.path.exists(cred_path):
            cred = credentials.Certificate(cred_path)
            firebase_admin.initialize_app(cred)
        else:
            firebase_admin.initialize_app()
    return firestore.client()


# ---------------------------------------------------------------------------
# Data loaders
# ---------------------------------------------------------------------------

def load_pipeline_state(db, request_id: str) -> Dict[str, Any]:
    doc = db.collection("research_requests").document(request_id).get()
    return doc.to_dict() or {}


def load_events(db, request_id: str) -> List[Dict[str, Any]]:
    docs = (
        db.collection("agent_events")
        .where("request_id", "==", request_id)
        .stream()
    )
    return sorted([d.to_dict() for d in docs], key=lambda e: e.get("timestamp", ""))


def load_conflicts(db, request_id: str) -> List[Dict[str, Any]]:
    docs = db.collection("conflict_decisions").where("request_id", "==", request_id).stream()
    return [d.to_dict() for d in docs]


def load_audit(db, request_id: str) -> List[Dict[str, Any]]:
    docs = (
        db.collection("audit_log")
        .where("request_id", "==", request_id)
        .stream()
    )
    audit = [d.to_dict() for d in docs]
    return sorted(audit, key=lambda e: str(e.get("timestamp", "")))


def load_all_requests(db) -> List[Dict[str, Any]]:
    docs = db.collection("research_requests").order_by("created_at", direction=firestore.Query.DESCENDING).limit(20).stream()
    return [d.to_dict() for d in docs]


def load_event_by_id(db, event_id: str) -> Dict[str, Any]:
    doc = db.collection("agent_events").document(event_id).get()
    return doc.to_dict() or {}


# ---------------------------------------------------------------------------
# UI Helpers
# ---------------------------------------------------------------------------

def format_ts(ts_str: str) -> str:
    try:
        dt = datetime.fromisoformat(str(ts_str).replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d %H:%M:%S UTC")
    except Exception:
        return str(ts_str)


def confidence_bar(confidence: float) -> str:
    filled = round(float(confidence) * 20)
    return f"{'█' * filled}{'░' * (20 - filled)} {float(confidence):.0%}"


def agent_pill(agent_type: str) -> str:
    return f'<span class="agent-pill pill-{agent_type}">{agent_type}</span>'


def status_badge(status: str) -> str:
    return f'<span class="status-badge status-{status}">{status.upper()}</span>'


# ---------------------------------------------------------------------------
# Sidebar — Navigation & Query Submission
# ---------------------------------------------------------------------------

def sidebar(db):
    st.sidebar.image(
        "https://raw.githubusercontent.com/Lucky-Garg/AgentTrace/main/assets/logo.png",
        use_column_width=True,
    ) if False else None  # placeholder — no external image needed

    st.sidebar.markdown("## 🔍 AgentTrace")
    st.sidebar.markdown("_Real-Time Agentic Research Pipeline_")
    st.sidebar.divider()

    # Submit new query
    st.sidebar.markdown("### 📤 New Research Query")
    with st.sidebar.form("research_form"):
        topic   = st.text_input("Topic", placeholder="e.g. quantum computing breakthroughs 2024")
        sources = st.text_input("Trusted Sources (comma-separated, optional)", placeholder="arxiv.org, nature.com")
        submit  = st.form_submit_button("🚀 Submit Research", use_container_width=True)

    if submit and topic:
        import httpx
        api_url = os.getenv("API_URL", "http://localhost:8001")
        payload = {"topic": topic, "sources": [s.strip() for s in sources.split(",") if s.strip()]}
        try:
            resp = httpx.post(f"{api_url}/research", json=payload, timeout=10)
            if resp.status_code == 202:
                data = resp.json()
                st.sidebar.success(f"✅ Submitted! Request ID:\n`{data['request_id']}`")
                st.session_state["selected_request_id"] = data["request_id"]
            else:
                st.sidebar.error(f"API error: {resp.status_code}")
        except Exception as e:
            st.sidebar.error(f"Connection error: {e}")

    st.sidebar.divider()

    # Recent requests
    st.sidebar.markdown("### 📋 Recent Requests")
    try:
        requests = load_all_requests(db)
        for req in requests:
            rid    = req.get("request_id", "")[:8]
            topic_ = req.get("topic", "—")[:30]
            status = req.get("status", "unknown")
            label  = f"{topic_}... | {status}"
            if st.sidebar.button(label, key=f"req_{rid}"):
                st.session_state["selected_request_id"] = req.get("request_id")
    except Exception:
        st.sidebar.warning("Connect Firebase to see recent requests.")


# ---------------------------------------------------------------------------
# Main content tabs
# ---------------------------------------------------------------------------

def render_overview(state: Dict, events: List, conflicts: List):
    st.markdown("## 📊 Pipeline Overview")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f"""<div class="metric-card"><h2>{len(events)}</h2><p>Agent Results</p></div>""", unsafe_allow_html=True)
    with c2:
        st.markdown(f"""<div class="metric-card"><h2>{len(conflicts)}</h2><p>Conflicts Resolved</p></div>""", unsafe_allow_html=True)
    with c3:
        avg_conf = (sum(float(e.get("confidence", 0)) for e in events) / len(events)) if events else 0
        st.markdown(f"""<div class="metric-card"><h2>{avg_conf:.0%}</h2><p>Avg Confidence</p></div>""", unsafe_allow_html=True)
    with c4:
        status = state.get("status", "unknown")
        st.markdown(f"""<div class="metric-card">{status_badge(status)}<p style="margin-top:8px">Pipeline Status</p></div>""", unsafe_allow_html=True)

    st.divider()
    st.markdown("### 🔎 Research Topic")
    st.info(state.get("topic", "—"))

    final = state.get("final_content")
    if final:
        st.markdown("### ✅ Final Answer")
        st.success(final)


def render_agents(events: List):
    st.markdown("## 🤖 Agent Results")
    if not events:
        st.info("No agent results yet. Submit a query to start.")
        return

    for ev in events:
        agent_type = ev.get("agent_type", "unknown")
        confidence = float(ev.get("confidence", 0))
        with st.expander(f"{agent_type.upper()} — {ev.get('source', '—')} | {format_ts(ev.get('timestamp', ''))}"):
            col1, col2 = st.columns([2, 1])
            with col1:
                st.markdown(f"**Event ID:** `{ev.get('event_id', '—')}`")
                st.markdown(f"**Status:** `{ev.get('status', '—')}`")
                st.markdown(f"**Content:**")
                st.markdown(f"> {ev.get('content', '—')}")
            with col2:
                st.metric("Confidence", f"{confidence:.0%}")
                st.progress(confidence)
                st.markdown(agent_pill(agent_type), unsafe_allow_html=True)


def render_conflicts(conflicts: List, events: List):
    st.markdown("## ⚔️ Conflict Resolution")
    if not conflicts:
        st.success("✅ No conflicts — all agents returned consistent results.")
        return

    event_map = {e.get("event_id"): e for e in events}

    for conflict in conflicts:
        winning_id = conflict.get("winning_event_id", "")
        losing_ids = conflict.get("losing_event_ids", [])
        scores     = conflict.get("scores", {})
        reason     = conflict.get("resolution_reason", "—")

        st.markdown(f"""
        <div class="conflict-card">
            <b>Decision ID:</b> <code>{conflict.get('decision_id', '—')}</code> &nbsp;|&nbsp;
            <b>Resolved at:</b> {format_ts(conflict.get('timestamp', ''))}
        </div>
        """, unsafe_allow_html=True)

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**🏆 Winner**")
            winner_ev = event_map.get(winning_id, {})
            st.markdown(f"- ID: `{winning_id}`")
            st.markdown(f"- Agent: {winner_ev.get('agent_type', '—')}")
            st.markdown(f"- Score: **{scores.get(winning_id, 0):.4f}**")
            st.progress(min(scores.get(winning_id, 0) / 3.0, 1.0))

        with col2:
            st.markdown("**❌ Losers**")
            for lid in losing_ids:
                loser_ev = event_map.get(lid, {})
                st.markdown(f"- `{lid}` ({loser_ev.get('agent_type', '—')}) — score: `{scores.get(lid, 0):.4f}`")

        st.markdown(f"**Resolution Reason:** {reason}")
        st.divider()


def render_audit(audit: List):
    st.markdown("## 📜 Audit Trail")
    if not audit:
        st.info("No audit entries yet.")
        return

    st.markdown(f"**{len(audit)} total entries**")
    for i, entry in enumerate(audit, 1):
        action = entry.get("action", "—")
        ts     = format_ts(entry.get("timestamp", ""))
        detail = entry.get("detail", {})
        eid    = entry.get("event_id", "")

        with st.expander(f"#{i} `{action}` — {ts}"):
            if eid:
                st.markdown(f"**Event ID:** `{eid}`")
            st.json(detail)


def render_replay(db):
    st.markdown("## 🔄 Event Replay")
    event_id = st.text_input("Enter Event ID to replay:", placeholder="uuid...")
    if st.button("🔁 Replay Event") and event_id:
        ev = load_event_by_id(db, event_id)
        if ev:
            st.success(f"Event found: **{ev.get('agent_type', '—').upper()}** agent")
            st.json(ev)
        else:
            st.error(f"Event ID `{event_id}` not found in Firestore.")


def render_report(state: Dict, request_id: str):
    st.markdown("## 📄 Markdown Report")
    if state.get("status") != "completed":
        st.warning("Report will be available once the pipeline completes.")
        return

    import httpx
    api_url = os.getenv("API_URL", "http://localhost:8001")
    try:
        resp = httpx.get(f"{api_url}/reports/{request_id}", timeout=10)
        if resp.status_code == 200:
            st.download_button(
                label="⬇️ Download Report",
                data=resp.text,
                file_name=f"report_{request_id[:8]}.md",
                mime="text/markdown",
            )
            st.markdown(resp.text)
        else:
            st.error(f"Could not fetch report: {resp.status_code}")
    except Exception as e:
        st.error(f"API connection error: {e}")


# ---------------------------------------------------------------------------
# Main app
# ---------------------------------------------------------------------------

def main():
    try:
        db_client = get_firestore()
    except Exception:
        db_client = None
        st.error("⚠️ Firebase not configured. Set FIREBASE_CREDENTIALS in your .env file.")

    sidebar(db_client) if db_client else None

    request_id = st.session_state.get("selected_request_id", "")

    if not request_id:
        st.markdown("# 🔍 AgentTrace")
        st.markdown("### Real-Time Agentic Research Pipeline")
        st.markdown("""
        **Submit a research query** from the sidebar to get started.

        This dashboard lets you:
        - 📤 Submit research queries
        - 📊 Monitor multi-agent pipeline progress
        - ⚔️ Inspect conflict resolution decisions
        - 📜 Browse the full audit trail
        - 🔄 Replay any event to reconstruct decisions
        - 📄 Download the final Markdown report
        """)
        return

    # Load data
    if db_client:
        state     = load_pipeline_state(db_client, request_id)
        events    = load_events(db_client, request_id)
        conflicts = load_conflicts(db_client, request_id)
        audit     = load_audit(db_client, request_id)
    else:
        state, events, conflicts, audit = {}, [], [], []

    st.markdown(f"### Request: `{request_id}`")

    # Auto-refresh while processing
    if state.get("status") in ("pending", "processing"):
        st.info("⏳ Pipeline is running... Auto-refreshing every 5 seconds.")
        time.sleep(5)
        st.rerun()

    # Tabs
    tabs = st.tabs(["📊 Overview", "🤖 Agents", "⚔️ Conflicts", "📜 Audit", "🔄 Replay", "📄 Report"])
    with tabs[0]: render_overview(state, events, conflicts)
    with tabs[1]: render_agents(events)
    with tabs[2]: render_conflicts(conflicts, events)
    with tabs[3]: render_audit(audit)
    with tabs[4]: render_replay(db_client) if db_client else st.error("Firebase not connected.")
    with tabs[5]: render_report(state, request_id)


if __name__ == "__main__":
    main()
