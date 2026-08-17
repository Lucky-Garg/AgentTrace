"""
conftest.py — Shared pytest fixtures for AgentTrace tests.

Uses the pure-Python conflict resolver (no Firebase, no LLM) so tests are fast and offline.
"""

import json
import os
from datetime import datetime
from typing import Any, Dict, List

import pytest

from backend.models import AgentResult, AgentType, EventStatus


# ---------------------------------------------------------------------------
# Load fixtures
# ---------------------------------------------------------------------------

FIXTURES_PATH = os.path.join(os.path.dirname(__file__), "..", "fixtures", "edge_cases.json")


@pytest.fixture(scope="session")
def edge_cases() -> List[Dict[str, Any]]:
    with open(FIXTURES_PATH, "r") as f:
        data = json.load(f)
    return data["edge_cases"]


def _build_result(ev: Dict[str, Any]) -> AgentResult:
    """Convert a fixture event dict to an AgentResult."""
    return AgentResult(
        event_id=ev["event_id"],
        request_id=ev["request_id"],
        agent_type=AgentType(ev["agent_type"]),
        source=ev["source"],
        timestamp=datetime.fromisoformat(ev["timestamp"]),
        confidence=ev["confidence"],
        content=ev["content"],
        status=EventStatus(ev.get("status", "success")),
    )


@pytest.fixture
def ec001(edge_cases) -> Dict[str, Any]:
    return next(ec for ec in edge_cases if ec["id"] == "EC-001")


@pytest.fixture
def ec002(edge_cases) -> Dict[str, Any]:
    return next(ec for ec in edge_cases if ec["id"] == "EC-002")


@pytest.fixture
def ec003(edge_cases) -> Dict[str, Any]:
    return next(ec for ec in edge_cases if ec["id"] == "EC-003")


@pytest.fixture
def ec004(edge_cases) -> Dict[str, Any]:
    return next(ec for ec in edge_cases if ec["id"] == "EC-004")


@pytest.fixture
def ec005(edge_cases) -> Dict[str, Any]:
    return next(ec for ec in edge_cases if ec["id"] == "EC-005")


# Helper exported for test modules
build_result = _build_result
