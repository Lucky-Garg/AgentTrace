"""
models.py — Pydantic data models for AgentTrace.

All request/response shapes and Firestore document schemas are defined here.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field
import uuid


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class AgentType(str, Enum):
    DISCOVERY = "discovery"
    EXTRACTION = "extraction"
    SYNTHESIS = "synthesis"
    VALIDATION = "validation"


class EventStatus(str, Enum):
    SUCCESS = "success"
    ERROR = "error"
    SKIPPED = "skipped"      # duplicate event — already processed


class PipelineStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


# ---------------------------------------------------------------------------
# Core domain models
# ---------------------------------------------------------------------------

class AgentResult(BaseModel):
    """Result produced by a single agent run."""
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    request_id: str
    agent_type: AgentType
    source: str                          # URL or source name
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    confidence: float = Field(ge=0.0, le=1.0)
    content: str
    status: EventStatus = EventStatus.SUCCESS
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ConflictDecision(BaseModel):
    """Record of how a conflict between agent results was resolved."""
    decision_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    request_id: str
    winning_event_id: str
    losing_event_ids: List[str]
    resolution_reason: str               # human-readable explanation
    scores: Dict[str, float]             # event_id → final score
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class AuditEntry(BaseModel):
    """A single immutable audit log entry."""
    audit_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    request_id: str
    event_id: Optional[str] = None
    action: str                          # e.g. "agent_result_stored", "conflict_resolved"
    detail: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ResearchRequest(BaseModel):
    """Incoming research query from the user."""
    topic: str = Field(min_length=3, max_length=500)
    sources: Optional[List[str]] = Field(default=None)   # user-specified trusted sources


class ResearchResponse(BaseModel):
    """202 response returned immediately after accepting a research request."""
    request_id: str
    status: PipelineStatus = PipelineStatus.PROCESSING
    message: str = "Research pipeline started. Poll /status/{request_id} for updates."


class StatusResponse(BaseModel):
    """Pipeline status check response."""
    request_id: str
    status: PipelineStatus
    agent_results_count: int = 0
    conflicts_resolved: int = 0
    report_ready: bool = False


class ReplayResponse(BaseModel):
    """Full event history and reconstructed decision for a given event_id."""
    event_id: str
    original_event: Optional[Dict[str, Any]]
    audit_trail: List[Dict[str, Any]]
    reconstructed_state: Dict[str, Any]


class PipelineState(BaseModel):
    """Internal state tracked for a single research pipeline run."""
    request_id: str
    topic: str
    trusted_sources: List[str] = Field(default_factory=list)
    status: PipelineStatus = PipelineStatus.PENDING
    agent_results: List[AgentResult] = Field(default_factory=list)
    conflict_decisions: List[ConflictDecision] = Field(default_factory=list)
    final_content: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
