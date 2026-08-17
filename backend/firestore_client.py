"""
firestore_client.py — Firebase Firestore CRUD layer for AgentTrace.

All reads/writes go through this module.  Idempotency is enforced here:
duplicate event_ids are detected before any write occurs.
"""

from __future__ import annotations

import os
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

import firebase_admin
from firebase_admin import credentials, firestore
from google.cloud.firestore_v1 import Client
from google.cloud.firestore_v1.base_query import FieldFilter

from backend.models import (
    AgentResult,
    AuditEntry,
    ConflictDecision,
    EventStatus,
    PipelineState,
    PipelineStatus,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Collection names
# ---------------------------------------------------------------------------
COL_REQUESTS   = "research_requests"
COL_EVENTS     = "agent_events"
COL_CONFLICTS  = "conflict_decisions"
COL_AUDIT      = "audit_log"


# ---------------------------------------------------------------------------
# Singleton Firestore client
# ---------------------------------------------------------------------------

_db: Optional[Client] = None


def _get_db() -> Client:
    global _db
    if _db is not None:
        return _db

    cred_path = os.getenv("FIREBASE_CREDENTIALS", "serviceAccountKey.json")

    if not firebase_admin._apps:
        if os.path.exists(cred_path):
            cred = credentials.Certificate(cred_path)
            firebase_admin.initialize_app(cred)
            logger.info("Firebase initialised from credentials file: %s", cred_path)
        else:
            # Fall back to Application Default Credentials (for CI / Cloud Run)
            firebase_admin.initialize_app()
            logger.info("Firebase initialised with Application Default Credentials")

    _db = firestore.client()
    return _db


# ---------------------------------------------------------------------------
# Pipeline state helpers
# ---------------------------------------------------------------------------

def create_pipeline_state(state: PipelineState) -> None:
    db = _get_db()
    db.collection(COL_REQUESTS).document(state.request_id).set(state.model_dump(mode="json"))
    _write_audit(state.request_id, None, "pipeline_created", {"topic": state.topic})


def get_pipeline_state(request_id: str) -> Optional[Dict[str, Any]]:
    db = _get_db()
    doc = db.collection(COL_REQUESTS).document(request_id).get()
    return doc.to_dict() if doc.exists else None


def update_pipeline_status(request_id: str, status: PipelineStatus) -> None:
    db = _get_db()
    db.collection(COL_REQUESTS).document(request_id).update(
        {"status": status.value, "updated_at": datetime.utcnow().isoformat()}
    )
    _write_audit(request_id, None, "pipeline_status_updated", {"status": status.value})


def set_pipeline_final_content(request_id: str, content: str) -> None:
    db = _get_db()
    db.collection(COL_REQUESTS).document(request_id).update(
        {
            "final_content": content,
            "status": PipelineStatus.COMPLETED.value,
            "updated_at": datetime.utcnow().isoformat(),
        }
    )


# ---------------------------------------------------------------------------
# Agent event helpers (with idempotency)
# ---------------------------------------------------------------------------

def store_agent_result(result: AgentResult) -> bool:
    """
    Persist an AgentResult to Firestore.

    Returns True if stored, False if the event_id already exists (duplicate).
    """
    db = _get_db()
    ref = db.collection(COL_EVENTS).document(result.event_id)
    existing = ref.get()

    if existing.exists:
        logger.warning("Duplicate event_id=%s — skipping write.", result.event_id)
        _write_audit(
            result.request_id,
            result.event_id,
            "duplicate_event_skipped",
            {"agent_type": result.agent_type, "source": result.source},
        )
        return False

    data = result.model_dump(mode="json")
    ref.set(data)
    _write_audit(
        result.request_id,
        result.event_id,
        "agent_result_stored",
        {"agent_type": result.agent_type, "source": result.source, "confidence": result.confidence},
    )
    return True


def get_events_for_request(request_id: str) -> List[Dict[str, Any]]:
    db = _get_db()
    docs = (
        db.collection(COL_EVENTS)
        .where(filter=FieldFilter("request_id", "==", request_id))
        .stream()
    )
    events = [d.to_dict() for d in docs]
    return sorted(events, key=lambda e: str(e.get("timestamp", "")))


def get_event_by_id(event_id: str) -> Optional[Dict[str, Any]]:
    db = _get_db()
    doc = db.collection(COL_EVENTS).document(event_id).get()
    return doc.to_dict() if doc.exists else None


# ---------------------------------------------------------------------------
# Conflict decision helpers
# ---------------------------------------------------------------------------

def store_conflict_decision(decision: ConflictDecision) -> None:
    db = _get_db()
    db.collection(COL_CONFLICTS).document(decision.decision_id).set(
        decision.model_dump(mode="json")
    )
    _write_audit(
        decision.request_id,
        decision.winning_event_id,
        "conflict_resolved",
        {
            "winning_event_id": decision.winning_event_id,
            "losing_event_ids": decision.losing_event_ids,
            "reason": decision.resolution_reason,
        },
    )


def get_conflicts_for_request(request_id: str) -> List[Dict[str, Any]]:
    db = _get_db()
    docs = (
        db.collection(COL_CONFLICTS)
        .where(filter=FieldFilter("request_id", "==", request_id))
        .stream()
    )
    return [d.to_dict() for d in docs]


# ---------------------------------------------------------------------------
# Audit trail helpers
# ---------------------------------------------------------------------------

def _write_audit(
    request_id: str,
    event_id: Optional[str],
    action: str,
    detail: Dict[str, Any],
) -> None:
    db = _get_db()
    entry = AuditEntry(
        request_id=request_id,
        event_id=event_id,
        action=action,
        detail=detail,
    )
    db.collection(COL_AUDIT).document(entry.audit_id).set(entry.model_dump(mode="json"))


def get_audit_trail(request_id: str) -> List[Dict[str, Any]]:
    db = _get_db()
    docs = (
        db.collection(COL_AUDIT)
        .where(filter=FieldFilter("request_id", "==", request_id))
        .stream()
    )
    audit = [d.to_dict() for d in docs]
    return sorted(audit, key=lambda e: str(e.get("timestamp", "")))


def get_audit_by_event_id(event_id: str) -> List[Dict[str, Any]]:
    db = _get_db()
    docs = (
        db.collection(COL_AUDIT)
        .where(filter=FieldFilter("event_id", "==", event_id))
        .stream()
    )
    audit = [d.to_dict() for d in docs]
    return sorted(audit, key=lambda e: str(e.get("timestamp", "")))
