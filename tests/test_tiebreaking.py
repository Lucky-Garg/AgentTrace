"""
test_tiebreaking.py — EC-005: Multi-way tie requiring all tiebreaker criteria.

Verifies that when source reliability, confidence, and timestamp are all equal,
the resolver falls back to agent type priority (Discovery > Validation > Extraction > Synthesis).
"""

from tests.conftest import build_result
from backend.conflict_resolver import resolve_conflicts, AGENT_PRIORITY
from backend.models import AgentType


def test_discovery_wins_on_agent_priority(ec005):
    """Discovery agent must win when all other criteria are tied."""
    results = [build_result(ev) for ev in ec005["events"]]
    decision = resolve_conflicts(ec005["request_id"], results)

    expected_winner = ec005["expected"]["winner_event_id"]
    assert decision.winning_event_id == expected_winner, (
        f"Expected discovery agent {expected_winner!r} to win on priority, "
        f"got {decision.winning_event_id!r}"
    )


def test_all_events_have_scores(ec005):
    """All 3 competing events must have scores in the decision."""
    results = [build_result(ev) for ev in ec005["events"]]
    decision = resolve_conflicts(ec005["request_id"], results)

    assert len(decision.scores) == len(results), (
        f"Expected {len(results)} scores, got {len(decision.scores)}"
    )


def test_loser_count(ec005):
    """There should be exactly N-1 losers for N competing events."""
    results = [build_result(ev) for ev in ec005["events"]]
    decision = resolve_conflicts(ec005["request_id"], results)

    expected_loser_count = len(results) - 1
    assert len(decision.losing_event_ids) == expected_loser_count, (
        f"Expected {expected_loser_count} losers, got {len(decision.losing_event_ids)}"
    )


def test_agent_priority_ordering():
    """Unit test: agent priority values must be ordered correctly."""
    assert AGENT_PRIORITY[AgentType.DISCOVERY]  > AGENT_PRIORITY[AgentType.VALIDATION]
    assert AGENT_PRIORITY[AgentType.VALIDATION] > AGENT_PRIORITY[AgentType.EXTRACTION]
    assert AGENT_PRIORITY[AgentType.EXTRACTION] > AGENT_PRIORITY[AgentType.SYNTHESIS]


def test_single_event_no_conflict():
    """A single-event resolve must return that event as winner with no losers."""
    from datetime import datetime
    from backend.models import AgentResult, AgentType, EventStatus

    single = AgentResult(
        event_id="only-one",
        request_id="req-single",
        agent_type=AgentType.SYNTHESIS,
        source="wikipedia.org",
        timestamp=datetime.utcnow(),
        confidence=0.5,
        content="Only result.",
        status=EventStatus.SUCCESS,
    )
    decision = resolve_conflicts("req-single", [single])
    assert decision.winning_event_id == "only-one"
    assert decision.losing_event_ids == []
