"""
main.py — FastAPI application entry point for AgentTrace.

Endpoints:
    POST /research              — submit a research query
    GET  /status/{request_id}  — check pipeline status
    GET  /reports/{request_id} — fetch the Markdown report
    GET  /replay/{event_id}    — replay an event and reconstruct state
    GET  /health               — health check
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from contextlib import asynccontextmanager
from typing import Any, Dict

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse

from backend import firestore_client as db
from backend.conflict_resolver import resolve_conflicts
from backend.models import (
    PipelineState,
    PipelineStatus,
    ReplayResponse,
    ResearchRequest,
    ResearchResponse,
    StatusResponse,
)
from backend.orchestrator import run_pipeline
from backend.replay import replay_event
from backend.report_generator import generate_report

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# App lifecycle
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("AgentTrace API starting up...")
    yield
    logger.info("AgentTrace API shutting down.")


app = FastAPI(
    title="AgentTrace — Agentic Research Pipeline",
    description=(
        "Real-Time Agentic Research Pipeline with Stateful Conflict Resolution "
        "and Audit Replay."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


# ---------------------------------------------------------------------------
# Background pipeline runner
# ---------------------------------------------------------------------------

async def _run_pipeline_background(state: PipelineState) -> None:
    """
    Run the full pipeline in the background:
    1. Execute 4-stage LangChain agent pipeline
    2. Resolve conflicts deterministically
    3. Store decisions in Firestore
    4. Generate Markdown report
    """
    try:
        # Stage: run agents
        results = await run_pipeline(state)

        if not results:
            db.update_pipeline_status(state.request_id, PipelineStatus.FAILED)
            return

        # Stage: resolve conflicts
        decision = resolve_conflicts(state.request_id, results)
        db.store_conflict_decision(decision)

        # Stage: set final content (from the winning agent result)
        winning_result = next(
            (r for r in results if r.event_id == decision.winning_event_id), results[-1]
        )
        db.set_pipeline_final_content(state.request_id, winning_result.content)

        # Stage: generate report
        generate_report(state.request_id)

        logger.info(
            "Pipeline complete for request_id=%s. Winner event_id=%s",
            state.request_id,
            decision.winning_event_id,
        )

    except Exception as exc:
        logger.exception("Background pipeline error for request_id=%s: %s", state.request_id, exc)
        try:
            db.update_pipeline_status(state.request_id, PipelineStatus.FAILED)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/health", tags=["System"])
async def health_check() -> Dict[str, str]:
    """Simple health check endpoint."""
    return {"status": "ok", "service": "AgentTrace"}


@app.post("/research", response_model=ResearchResponse, status_code=202, tags=["Research"])
async def submit_research(request: ResearchRequest) -> ResearchResponse:
    """
    Submit a new research query. Returns 202 Accepted immediately.
    The pipeline runs asynchronously in the background.

    Poll `GET /status/{request_id}` for updates.
    """
    request_id = str(uuid.uuid4())

    # Build and persist initial pipeline state
    state = PipelineState(
        request_id=request_id,
        topic=request.topic,
        trusted_sources=request.sources or [],
        status=PipelineStatus.PENDING,
    )
    db.create_pipeline_state(state)

    # Fire-and-forget background task
    asyncio.create_task(_run_pipeline_background(state))

    logger.info("Accepted research request_id=%s topic=%r", request_id, request.topic)
    return ResearchResponse(request_id=request_id)


@app.get("/status/{request_id}", response_model=StatusResponse, tags=["Research"])
async def get_status(request_id: str) -> StatusResponse:
    """Check the status of a research pipeline."""
    state = db.get_pipeline_state(request_id)
    if state is None:
        raise HTTPException(status_code=404, detail=f"request_id {request_id!r} not found")

    events    = db.get_events_for_request(request_id)
    conflicts = db.get_conflicts_for_request(request_id)

    return StatusResponse(
        request_id=request_id,
        status=PipelineStatus(state.get("status", "pending")),
        agent_results_count=len(events),
        conflicts_resolved=len(conflicts),
        report_ready=state.get("status") == PipelineStatus.COMPLETED.value,
    )


@app.get("/reports/{request_id}", response_class=PlainTextResponse, tags=["Reports"])
async def get_report(request_id: str) -> str:
    """
    Fetch the generated Markdown report for a completed research request.

    Returns the Markdown text directly.
    """
    state = db.get_pipeline_state(request_id)
    if state is None:
        raise HTTPException(status_code=404, detail=f"request_id {request_id!r} not found")

    if state.get("status") != PipelineStatus.COMPLETED.value:
        raise HTTPException(
            status_code=202,
            detail=f"Pipeline status is '{state.get('status')}'. Report not ready yet.",
        )

    # Re-generate (always fresh from Firestore) or return cached file
    report = generate_report(request_id)
    return report


@app.get("/replay/{event_id}", response_model=ReplayResponse, tags=["Audit"])
async def get_replay(event_id: str) -> ReplayResponse:
    """
    Replay a specific event and reconstruct the full decision history.

    Handles out-of-order and duplicate events correctly.
    """
    result = replay_event(event_id)
    if result.original_event is None:
        raise HTTPException(status_code=404, detail=f"event_id {event_id!r} not found")
    return result
