"""
report_generator.py — Generates Markdown research reports for AgentTrace.

Given a completed pipeline's request_id, fetches all events, conflict decisions,
and audit entries from Firestore and assembles a formatted Markdown document.
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Any, Dict, List

from backend import firestore_client as db


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _format_ts(ts_str: str) -> str:
    """Format ISO timestamp to a readable string."""
    try:
        dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d %H:%M:%S UTC")
    except Exception:
        return ts_str


def _confidence_bar(confidence: float, width: int = 10) -> str:
    """Return a text progress bar for a confidence score."""
    filled = round(confidence * width)
    return f"[{'█' * filled}{'░' * (width - filled)}] {confidence:.0%}"


# ---------------------------------------------------------------------------
# Main report generator
# ---------------------------------------------------------------------------

def generate_report(request_id: str) -> str:
    """
    Generate a complete Markdown report for a research request.

    Returns the Markdown string. Also saves the report to reports/{request_id}.md.
    """
    # Fetch data from Firestore
    state      = db.get_pipeline_state(request_id) or {}
    events     = db.get_events_for_request(request_id)
    conflicts  = db.get_conflicts_for_request(request_id)
    audit      = db.get_audit_trail(request_id)

    topic        = state.get("topic", "Unknown Topic")
    status       = state.get("status", "unknown")
    created_at   = _format_ts(state.get("created_at", ""))
    final_content = state.get("final_content", "_No final content available yet._")

    # Sort events by timestamp for display
    events_sorted = sorted(events, key=lambda e: e.get("timestamp", ""))

    # ---------------------------------------------------------------------------
    # Build Markdown
    # ---------------------------------------------------------------------------
    lines: List[str] = []

    # --- Header ---
    lines += [
        f"# Research Report: {topic}",
        "",
        f"> **Request ID:** `{request_id}`  ",
        f"> **Status:** `{status}`  ",
        f"> **Generated:** {_format_ts(datetime.utcnow().isoformat())}  ",
        f"> **Pipeline started:** {created_at}  ",
        "",
        "---",
        "",
    ]

    # --- Executive Summary ---
    lines += [
        "## Executive Summary",
        "",
        final_content,
        "",
        "---",
        "",
    ]

    # --- Agent Results ---
    lines += [
        "## Agent Results",
        "",
        f"Total agent results collected: **{len(events_sorted)}**",
        "",
    ]

    for i, ev in enumerate(events_sorted, 1):
        agent_type  = ev.get("agent_type", "unknown")
        source      = ev.get("source", "—")
        confidence  = float(ev.get("confidence", 0))
        content     = ev.get("content", "—")
        ts          = _format_ts(ev.get("timestamp", ""))
        event_status = ev.get("status", "unknown")
        event_id    = ev.get("event_id", "—")

        lines += [
            f"### {i}. {agent_type.title()} Agent",
            "",
            f"| Field | Value |",
            f"|---|---|",
            f"| Event ID | `{event_id}` |",
            f"| Source | {source} |",
            f"| Timestamp | {ts} |",
            f"| Status | `{event_status}` |",
            f"| Confidence | {_confidence_bar(confidence)} |",
            "",
            f"**Content:**",
            "",
            f"> {content}",
            "",
        ]

    lines.append("---")
    lines.append("")

    # --- Conflict Resolution ---
    lines += [
        "## Conflict Resolution",
        "",
    ]

    if not conflicts:
        lines.append("_No conflicts detected — all agents returned consistent results._")
        lines.append("")
    else:
        lines.append(f"**{len(conflicts)} conflict(s) resolved:**")
        lines.append("")

        for i, conflict in enumerate(conflicts, 1):
            decision_id      = conflict.get("decision_id", "—")
            winning_event_id = conflict.get("winning_event_id", "—")
            losing_ids       = conflict.get("losing_event_ids", [])
            reason           = conflict.get("resolution_reason", "—")
            scores           = conflict.get("scores", {})
            ts               = _format_ts(conflict.get("timestamp", ""))

            lines += [
                f"### Conflict #{i}",
                "",
                f"**Decision ID:** `{decision_id}`  ",
                f"**Resolved at:** {ts}",
                "",
                f"**Winner:** `{winning_event_id}`  ",
                f"**Losers:** {', '.join(f'`{lid}`' for lid in losing_ids) or '_none_'}",
                "",
                "**Scores:**",
                "",
            ]

            for eid, score in scores.items():
                marker = " ← **WINNER**" if eid == winning_event_id else ""
                lines.append(f"- `{eid}`: `{score:.4f}`{marker}")

            lines += [
                "",
                "**Resolution Reason:**",
                "",
                f"> {reason}",
                "",
            ]

    lines.append("---")
    lines.append("")

    # --- Audit Trail ---
    lines += [
        "## Audit Trail",
        "",
        f"Complete chronological log of all decisions for request `{request_id}`:",
        "",
        "| # | Timestamp | Action | Detail |",
        "|---|---|---|---|",
    ]

    for i, entry in enumerate(audit, 1):
        ts     = _format_ts(entry.get("timestamp", ""))
        action = entry.get("action", "—")
        detail = str(entry.get("detail", {}))
        # Truncate detail for table readability
        if len(detail) > 80:
            detail = detail[:77] + "..."
        lines.append(f"| {i} | {ts} | `{action}` | {detail} |")

    lines += ["", "---", ""]

    # --- Footer ---
    lines += [
        "## About This Report",
        "",
        "Generated by **AgentTrace** — Real-Time Agentic Research Pipeline.  ",
        "Conflict resolution performed by a deterministic C++ engine (Python fallback available).  ",
        "All decisions are fully reproducible via `GET /replay/{event_id}`.",
        "",
    ]

    markdown = "\n".join(lines)

    # Save to disk
    _save_report(request_id, markdown)

    return markdown


def _save_report(request_id: str, markdown: str) -> None:
    """Save the Markdown report to the reports/ directory."""
    reports_dir = os.path.join(os.path.dirname(__file__), "..", "reports")
    os.makedirs(reports_dir, exist_ok=True)
    path = os.path.join(reports_dir, f"{request_id}.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(markdown)
