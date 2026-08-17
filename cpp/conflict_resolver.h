/**
 * conflict_resolver.h
 *
 * Public interface for the AgentTrace deterministic conflict resolution engine.
 * This shared library is called from Python via ctypes.
 *
 * Scoring formula (higher = winner):
 *   score = source_reliability_bonus          (1.0 if trusted, else 0.0)
 *         + confidence * agent_weight          (0.0 – 1.0 × weight)
 *         + temporal_recency_bonus             (small bonus for newer events)
 *         + agent_priority / 10.0             (normalised 0.1 – 0.4)
 */

#pragma once

#ifdef _WIN32
  #define EXPORT __declspec(dllexport)
#else
  #define EXPORT __attribute__((visibility("default")))
#endif

#ifdef __cplusplus
extern "C" {
#endif

/**
 * AgentEvent — flattened representation of an AgentResult for scoring.
 *
 * All strings are null-terminated C strings.
 * timestamp_unix is seconds since Unix epoch (UTC).
 */
typedef struct {
    const char* event_id;
    const char* agent_type;    // "discovery" | "extraction" | "synthesis" | "validation"
    const char* source;
    double      confidence;    // 0.0 – 1.0
    long long   timestamp_unix;
    int         is_trusted_source; // 1 if source in trusted list, 0 otherwise
    double      agent_weight;  // from agents.yaml
    int         agent_priority; // 1–4 (4 = highest)
} AgentEvent;

/**
 * ConflictResult — output of resolve_conflict().
 *
 * winning_index: index into the input events array of the winning event.
 * scores:        output array (caller must pre-allocate, length = num_events).
 * reason:        human-readable explanation (caller-allocated, at least 512 bytes).
 */
typedef struct {
    int    winning_index;
    double scores[64];   // supports up to 64 competing events
    char   reason[512];
} ConflictResult;

/**
 * resolve_conflict — deterministically pick one winner from competing events.
 *
 * @param events      array of AgentEvent structs
 * @param num_events  number of events in the array (max 64)
 * @param result      output struct (caller allocates)
 * @return            0 on success, non-zero on error
 */
EXPORT int resolve_conflict(
    const AgentEvent* events,
    int               num_events,
    ConflictResult*   result
);

/**
 * score_event — score a single event (useful for unit testing).
 */
EXPORT double score_event(const AgentEvent* event);

#ifdef __cplusplus
}
#endif
