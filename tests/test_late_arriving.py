"""
test_late_arriving.py — EC-004: Late-arriving high-confidence evidence.

Verifies that a high-confidence event arriving after an initial lower-confidence
winner is correctly selected as the new winner when all events are resolved together.
"""

from tests.conftest import build_result
from backend.conflict_resolver import resolve_conflicts


def test_late_high_confidence_wins(ec004):
    """High-confidence late event must beat the earlier lower-confidence event."""
    results = [build_result(ev) for ev in ec004["events"]]
    decision = resolve_conflicts(ec004["request_id"], results)

    expected_winner = ec004["expected"]["winner_event_id"]
    assert decision.winning_event_id == expected_winner, (
        f"Expected winner {expected_winner!r} (high-confidence late), "
        f"got {decision.winning_event_id!r}"
    )


def test_late_event_reason_mentions_confidence(ec004):
    """Resolution reason must reference confidence as a factor."""
    results = [build_result(ev) for ev in ec004["events"]]
    decision = resolve_conflicts(ec004["request_id"], results)

    keyword = ec004["expected"]["reason_contains"]
    assert keyword.lower() in decision.resolution_reason.lower(), (
        f"Reason should reference '{keyword}'. Got: {decision.resolution_reason}"
    )


def test_late_event_has_highest_score(ec004):
    """The winning (late) event must have the highest score in the scores dict."""
    results = [build_result(ev) for ev in ec004["events"]]
    decision = resolve_conflicts(ec004["request_id"], results)

    winner_score = decision.scores[decision.winning_event_id]
    max_score    = max(decision.scores.values())
    assert winner_score == max_score, (
        f"Winner score {winner_score:.4f} must equal max score {max_score:.4f}"
    )


def test_losing_event_in_losing_list(ec004):
    """All non-winner events must appear in losing_event_ids."""
    results = [build_result(ev) for ev in ec004["events"]]
    decision = resolve_conflicts(ec004["request_id"], results)

    for r in results:
        if r.event_id != decision.winning_event_id:
            assert r.event_id in decision.losing_event_ids, (
                f"Event {r.event_id} should be in losing_event_ids"
            )
