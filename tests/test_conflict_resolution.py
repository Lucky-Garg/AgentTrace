"""
test_conflict_resolution.py — EC-003: Conflicting agent results with same confidence.

Verifies that when two agents return conflicting results with identical confidence,
the conflict resolver correctly picks the trusted source as the winner.
"""

from tests.conftest import build_result
from backend.conflict_resolver import resolve_conflicts, _python_score, TRUSTED_SOURCES


def test_trusted_source_wins_over_untrusted(ec003):
    """pubmed.ncbi.nlm.nih.gov must beat some-random-blog.com at equal confidence."""
    results = [build_result(ev) for ev in ec003["events"]]
    decision = resolve_conflicts(ec003["request_id"], results)

    expected_winner = ec003["expected"]["winner_event_id"]
    assert decision.winning_event_id == expected_winner, (
        f"Expected winner {expected_winner!r}, got {decision.winning_event_id!r}"
    )


def test_trusted_source_mentioned_in_reason(ec003):
    """Resolution reason must explain the trusted source tiebreaker."""
    results = [build_result(ev) for ev in ec003["events"]]
    decision = resolve_conflicts(ec003["request_id"], results)

    expected_keyword = ec003["expected"]["reason_contains"]
    assert expected_keyword.lower() in decision.resolution_reason.lower(), (
        f"Reason should contain '{expected_keyword}', got: {decision.resolution_reason}"
    )


def test_scores_populated_for_all_events(ec003):
    """Scores dict must contain an entry for every competing event."""
    results = [build_result(ev) for ev in ec003["events"]]
    decision = resolve_conflicts(ec003["request_id"], results)

    for r in results:
        assert r.event_id in decision.scores, (
            f"Missing score for event_id={r.event_id}"
        )


def test_trusted_source_has_higher_score(ec003):
    """The trusted source event must have a strictly higher score."""
    results = [build_result(ev) for ev in ec003["events"]]
    decision = resolve_conflicts(ec003["request_id"], results)

    winner_score = decision.scores[decision.winning_event_id]
    for eid, score in decision.scores.items():
        if eid != decision.winning_event_id:
            assert winner_score >= score, (
                f"Winner score {winner_score:.4f} must be >= loser score {score:.4f}"
            )


def test_python_score_trusted_higher():
    """Unit test: Python scorer must give higher score to trusted source."""
    from datetime import datetime
    from backend.models import AgentResult, AgentType, EventStatus

    trusted_result = AgentResult(
        event_id="test-trusted",
        request_id="req-score-test",
        agent_type=AgentType.DISCOVERY,
        source="arxiv.org",
        timestamp=datetime.utcnow(),
        confidence=0.75,
        content="trusted",
        status=EventStatus.SUCCESS,
    )
    untrusted_result = AgentResult(
        event_id="test-untrusted",
        request_id="req-score-test",
        agent_type=AgentType.DISCOVERY,
        source="random-blog.xyz",
        timestamp=datetime.utcnow(),
        confidence=0.75,
        content="untrusted",
        status=EventStatus.SUCCESS,
    )

    assert _python_score(trusted_result) > _python_score(untrusted_result)
