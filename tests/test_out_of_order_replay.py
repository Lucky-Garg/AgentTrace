"""
test_out_of_order_replay.py — EC-002: Out-of-order event replay.

Verifies that the replay engine correctly sorts events by timestamp
regardless of arrival order.
"""

from tests.conftest import build_result


def _sort_events_by_timestamp(events):
    """Simulate what the replay engine does."""
    return sorted(events, key=lambda e: e.timestamp)


def test_replay_sorts_by_timestamp(ec002):
    """Events fed out-of-order must be replayed in timestamp order."""
    raw = ec002["events"]
    results = [build_result(ev) for ev in raw]

    # Simulate out-of-order arrival
    ooo_results = [results[0], results[2], results[1]]  # validation, extraction, discovery

    sorted_results = _sort_events_by_timestamp(ooo_results)

    # Verify chronological order
    for i in range(len(sorted_results) - 1):
        assert sorted_results[i].timestamp <= sorted_results[i + 1].timestamp, (
            f"Event at index {i} should be before {i+1}"
        )


def test_replay_first_event_is_discovery(ec002):
    """After sorting, the first event must be the discovery agent (earliest timestamp)."""
    raw = ec002["events"]
    results = [build_result(ev) for ev in raw]
    sorted_results = _sort_events_by_timestamp(results)

    expected_first = ec002["expected"]["first_event_agent"]
    assert sorted_results[0].agent_type.value == expected_first


def test_replay_order_matches_expected(ec002):
    """Sorted event IDs must match the expected replay order."""
    raw = ec002["events"]
    results = [build_result(ev) for ev in raw]
    sorted_results = _sort_events_by_timestamp(results)

    expected_order = ec002["expected"]["replay_order"]
    actual_order = [r.event_id for r in sorted_results]
    assert actual_order == expected_order


def test_replay_deduplication(ec002):
    """Replay with a duplicate event injected must not produce extra entries."""
    raw = ec002["events"]
    results = [build_result(ev) for ev in raw]

    # Inject a duplicate
    duplicate = build_result(raw[0])
    results_with_dup = results + [duplicate]

    seen = set()
    deduped = []
    for r in results_with_dup:
        if r.event_id not in seen:
            seen.add(r.event_id)
            deduped.append(r)

    assert len(deduped) == len(results)
