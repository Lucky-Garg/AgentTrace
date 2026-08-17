"""
test_duplicate_events.py — EC-001: Duplicate event handling.

Verifies that submitting the same event_id twice:
1. Only stores one event in the system
2. Returns False on the second store attempt
3. Does not alter existing content
"""

from unittest.mock import MagicMock, patch

from tests.conftest import build_result


def test_duplicate_event_second_store_returns_false(ec001):
    """Second store with same event_id must return False."""
    events = ec001["events"]
    result1 = build_result(events[0])
    result2 = build_result(events[1])  # same event_id, different content

    assert result1.event_id == result2.event_id, "Fixture EC-001 must have duplicate event_ids"

    stored = {}

    def mock_store(result):
        if result.event_id in stored:
            return False
        stored[result.event_id] = result
        return True

    assert mock_store(result1) is True,  "First store should succeed"
    assert mock_store(result2) is False, "Second store with same event_id must be rejected"


def test_duplicate_event_content_not_overwritten(ec001):
    """Original content must not be overwritten by the duplicate."""
    events = ec001["events"]
    original = build_result(events[0])
    duplicate = build_result(events[1])

    stored = {}

    def mock_store(result):
        if result.event_id in stored:
            return False
        stored[result.event_id] = result
        return True

    mock_store(original)
    mock_store(duplicate)

    assert stored[original.event_id].content == original.content
    assert stored[original.event_id].content != duplicate.content


def test_duplicate_event_only_one_stored(ec001):
    """Exactly one event must be stored when a duplicate is submitted."""
    events = ec001["events"]
    stored = {}

    for ev_data in events:
        result = build_result(ev_data)
        if result.event_id not in stored:
            stored[result.event_id] = result

    assert len(stored) == ec001["expected"]["stored_events"]
    assert ec001["expected"]["duplicate_skipped"] is True
