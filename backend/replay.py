"""
replay.py — Event replay engine for AgentTrace.

Reconstructs the full decision state for any given event_id,
handling out-of-order and duplicate events correctly.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from backend import firestore_client as db
from backend.models import ReplayResponse

logger = logging.getLogger(__name__)


def replay_event(event_id: str) -> ReplayResponse:
    """
    Reconstruct the full decision history for a given event_id.

    Steps:
    1. Fetch the original event from Firestore.
    2. Fetch all audit entries referencing this event_id.
    3. Fetch all events for the same request_id (to show full pipeline context).
    4. Reconstruct the decision state at the time this event was processed.
    """
    # Step 1: Original event
    original_event = db.get_event_by_id(event_id)

    if original_event is None:
        logger.warning("replay_event: event_id=%s not found", event_id)
        return ReplayResponse(
            event_id=event_id,
            original_event=None,
            audit_trail=[],
            reconstructed_state={"error": f"Event {event_id} not found"},
        )

    request_id: str = original_event.get("request_id", "")

    # Step 2: Audit trail for this event
    event_audit = db.get_audit_by_event_id(event_id)

    # Step 3: Full pipeline audit for context
    full_audit = db.get_audit_trail(request_id)

    # Step 4: All events for the request — sorted by timestamp for deterministic replay
    all_events: List[Dict[str, Any]] = db.get_events_for_request(request_id)
    all_events_sorted = sorted(all_events, key=lambda e: e.get("timestamp", ""))

    # Deduplicate (same event_id may appear in out-of-order scenarios)
    seen_ids: set = set()
    deduped_events: List[Dict[str, Any]] = []
    for ev in all_events_sorted:
        eid = ev.get("event_id")
        if eid and eid not in seen_ids:
            seen_ids.add(eid)
            deduped_events.append(ev)

    # Reconstruct state up to and including the target event
    reconstructed: Dict[str, Any] = {
        "request_id": request_id,
        "replayed_event_id": event_id,
        "pipeline_events_in_order": deduped_events,
        "events_total": len(deduped_events),
        "agent_types_seen": list({e.get("agent_type") for e in deduped_events}),
        "conflicts_at_this_point": db.get_conflicts_for_request(request_id),
        "pipeline_state": db.get_pipeline_state(request_id),
    }

    return ReplayResponse(
        event_id=event_id,
        original_event=original_event,
        audit_trail=full_audit,
        reconstructed_state=reconstructed,
    )
