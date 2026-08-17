/**
 * conflict_resolver.cpp
 *
 * Deterministic conflict resolution engine for AgentTrace.
 *
 * Scoring formula:
 *   score = source_reliability_bonus (1.0 if trusted)
 *         + confidence × agent_weight
 *         + temporal_recency_bonus   (newer = slightly higher)
 *         + agent_priority / 10.0
 *
 * Tiebreaking (in order, when scores differ by < EPSILON):
 *   1. source_reliability
 *   2. confidence
 *   3. temporal order (most recent wins)
 *   4. agent_priority
 */

#include "conflict_resolver.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>
#include <vector>

// Floating-point comparison epsilon
static constexpr double EPSILON = 1e-9;

// Weight for temporal recency component (keeps it small relative to confidence)
static constexpr double TEMPORAL_WEIGHT = 0.05;

// ---------------------------------------------------------------------------
// score_event implementation
// ---------------------------------------------------------------------------

extern "C" double score_event(const AgentEvent* ev) {
    if (!ev) return 0.0;

    double score = 0.0;

    // 1. Source reliability bonus
    score += ev->is_trusted_source ? 1.0 : 0.0;

    // 2. Confidence × agent weight
    score += ev->confidence * ev->agent_weight;

    // 3. Temporal recency bonus — normalised to [0, TEMPORAL_WEIGHT]
    //    We use a simple linear scale; absolute timestamps are handled
    //    as a relative tie-breaker in resolve_conflict.
    //    Here we add a small bonus proportional to recency rank (added in resolve_conflict).
    //    For standalone scoring, we skip this component.

    // 4. Agent priority bonus (normalised to 0.4 max)
    score += static_cast<double>(ev->agent_priority) / 10.0;

    return score;
}

// ---------------------------------------------------------------------------
// resolve_conflict implementation
// ---------------------------------------------------------------------------

extern "C" int resolve_conflict(
    const AgentEvent* events,
    int               num_events,
    ConflictResult*   result
) {
    if (!events || num_events <= 0 || !result) return -1;
    if (num_events > 64) return -2;  // exceed max

    // Zero out result
    std::memset(result, 0, sizeof(ConflictResult));

    // -----------------------------------------------------------------------
    // Step 1: Compute base scores for every event
    // -----------------------------------------------------------------------
    std::vector<double> base_scores(num_events);
    for (int i = 0; i < num_events; ++i) {
        base_scores[i] = score_event(&events[i]);
    }

    // -----------------------------------------------------------------------
    // Step 2: Add temporal recency bonus
    //   Find min/max timestamps, then normalise each into [0, TEMPORAL_WEIGHT]
    // -----------------------------------------------------------------------
    long long ts_min = std::numeric_limits<long long>::max();
    long long ts_max = std::numeric_limits<long long>::min();
    for (int i = 0; i < num_events; ++i) {
        ts_min = std::min(ts_min, events[i].timestamp_unix);
        ts_max = std::max(ts_max, events[i].timestamp_unix);
    }

    double ts_range = static_cast<double>(ts_max - ts_min);
    for (int i = 0; i < num_events; ++i) {
        double recency = (ts_range > 0.0)
            ? TEMPORAL_WEIGHT * static_cast<double>(events[i].timestamp_unix - ts_min) / ts_range
            : 0.0;
        base_scores[i] += recency;
        result->scores[i] = base_scores[i];
    }

    // -----------------------------------------------------------------------
    // Step 3: Find winner — highest score; break ties deterministically
    // -----------------------------------------------------------------------
    int winner = 0;
    for (int i = 1; i < num_events; ++i) {
        double diff = base_scores[i] - base_scores[winner];

        if (diff > EPSILON) {
            // Clear winner by score
            winner = i;
        } else if (std::fabs(diff) <= EPSILON) {
            // Tie — apply tiebreaker chain
            const AgentEvent& a = events[i];
            const AgentEvent& b = events[winner];

            // Tiebreaker 1: source reliability
            if (a.is_trusted_source > b.is_trusted_source) { winner = i; continue; }
            if (a.is_trusted_source < b.is_trusted_source) { continue; }

            // Tiebreaker 2: confidence
            if (a.confidence > b.confidence + EPSILON) { winner = i; continue; }
            if (a.confidence < b.confidence - EPSILON) { continue; }

            // Tiebreaker 3: temporal order (most recent wins)
            if (a.timestamp_unix > b.timestamp_unix) { winner = i; continue; }
            if (a.timestamp_unix < b.timestamp_unix) { continue; }

            // Tiebreaker 4: agent priority
            if (a.agent_priority > b.agent_priority) { winner = i; continue; }
        }
    }

    result->winning_index = winner;

    // -----------------------------------------------------------------------
    // Step 4: Build human-readable reason string
    // -----------------------------------------------------------------------
    const AgentEvent& w = events[winner];
    std::snprintf(
        result->reason, sizeof(result->reason),
        "Winner: event_id=%s (agent=%s, source=%s). "
        "Score=%.4f (trusted=%s, confidence=%.2f, agent_weight=%.2f, priority=%d). "
        "Total candidates=%d.",
        w.event_id,
        w.agent_type,
        w.source,
        result->scores[winner],
        w.is_trusted_source ? "yes" : "no",
        w.confidence,
        w.agent_weight,
        w.agent_priority,
        num_events
    );

    return 0;
}
