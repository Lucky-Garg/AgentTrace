"""
conflict_resolver.py — Python wrapper around the C++ conflict resolution shared library.

Falls back to a pure-Python implementation if the shared library is not built yet,
so the rest of the system can run in development/test without a C++ toolchain.
"""

from __future__ import annotations

import ctypes
import logging
import os
import platform
from datetime import datetime
from typing import List, Optional, Tuple

import yaml

from backend.models import AgentResult, AgentType, ConflictDecision

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Load agent config
# ---------------------------------------------------------------------------

def _load_config() -> dict:
    cfg_path = os.path.join(os.path.dirname(__file__), "..", "config", "agents.yaml")
    with open(cfg_path, "r") as f:
        return yaml.safe_load(f)


CFG = _load_config()
AGENT_CFG: dict = CFG.get("agents", {})
TRUSTED_SOURCES: List[str] = CFG.get("conflict_resolution", {}).get("trusted_sources", [])
AGENT_PRIORITY = {
    AgentType.DISCOVERY:  4,
    AgentType.VALIDATION: 3,
    AgentType.EXTRACTION: 2,
    AgentType.SYNTHESIS:  1,
}

# ---------------------------------------------------------------------------
# ctypes structs — must match conflict_resolver.h exactly
# ---------------------------------------------------------------------------

class _AgentEvent(ctypes.Structure):
    _fields_ = [
        ("event_id",          ctypes.c_char_p),
        ("agent_type",        ctypes.c_char_p),
        ("source",            ctypes.c_char_p),
        ("confidence",        ctypes.c_double),
        ("timestamp_unix",    ctypes.c_longlong),
        ("is_trusted_source", ctypes.c_int),
        ("agent_weight",      ctypes.c_double),
        ("agent_priority",    ctypes.c_int),
    ]


class _ConflictResult(ctypes.Structure):
    _fields_ = [
        ("winning_index", ctypes.c_int),
        ("scores",        ctypes.c_double * 64),
        ("reason",        ctypes.c_char * 512),
    ]


# ---------------------------------------------------------------------------
# Load the shared library (optional)
# ---------------------------------------------------------------------------

_lib: Optional[ctypes.CDLL] = None


def _try_load_library() -> Optional[ctypes.CDLL]:
    """Attempt to load the compiled C++ shared library."""
    backend_dir = os.path.dirname(__file__)
    system = platform.system()

    candidates = {
        "Windows": [
            os.path.join(backend_dir, "conflict_resolver.dll"),
            os.path.join(backend_dir, "Release", "conflict_resolver.dll"),
        ],
        "Linux":  [os.path.join(backend_dir, "libconflict_resolver.so")],
        "Darwin": [os.path.join(backend_dir, "libconflict_resolver.dylib")],
    }.get(system, [])

    for path in candidates:
        if os.path.exists(path):
            try:
                lib = ctypes.CDLL(path)
                # Set argument/return types
                lib.resolve_conflict.argtypes = [
                    ctypes.POINTER(_AgentEvent),
                    ctypes.c_int,
                    ctypes.POINTER(_ConflictResult),
                ]
                lib.resolve_conflict.restype = ctypes.c_int
                lib.score_event.argtypes = [ctypes.POINTER(_AgentEvent)]
                lib.score_event.restype = ctypes.c_double
                logger.info("Loaded C++ conflict resolver from: %s", path)
                return lib
            except OSError as e:
                logger.warning("Failed to load %s: %s", path, e)

    logger.warning(
        "C++ conflict resolver shared library not found. "
        "Falling back to pure-Python implementation."
    )
    return None


# ---------------------------------------------------------------------------
# Pure-Python fallback scoring (mirrors the C++ logic exactly)
# ---------------------------------------------------------------------------

def _python_score(result: AgentResult) -> float:
    """Python mirror of score_event() in C++."""
    trusted = any(src in result.source for src in TRUSTED_SOURCES)
    cfg = AGENT_CFG.get(result.agent_type.value, {})
    weight = cfg.get("weight", 0.5)
    priority = AGENT_PRIORITY.get(result.agent_type, 1)

    score = 0.0
    score += 1.0 if trusted else 0.0
    score += result.confidence * weight
    score += priority / 10.0
    return score


def _python_resolve(results: List[AgentResult]) -> Tuple[AgentResult, dict, str]:
    """Pure-Python deterministic conflict resolution."""
    if not results:
        raise ValueError("No results to resolve")

    scored = [(r, _python_score(r)) for r in results]
    scores_map = {r.event_id: s for r, s in scored}

    # Sort: primary = score DESC, then tiebreakers
    def sort_key(pair):
        r, s = pair
        trusted = any(src in r.source for src in TRUSTED_SOURCES)
        priority = AGENT_PRIORITY.get(r.agent_type, 1)
        return (
            s,
            int(trusted),
            r.confidence,
            r.timestamp.timestamp(),
            priority,
        )

    scored.sort(key=sort_key, reverse=True)
    winner, win_score = scored[0]
    losers = [r for r, _ in scored[1:]]

    reason = (
        f"Winner: event_id={winner.event_id} (agent={winner.agent_type.value}, "
        f"source={winner.source}). Score={win_score:.4f} "
        f"(trusted={'yes' if any(src in winner.source for src in TRUSTED_SOURCES) else 'no'}, "
        f"confidence={winner.confidence:.2f}, "
        f"agent_priority={AGENT_PRIORITY.get(winner.agent_type, 1)}). "
        f"Total candidates={len(results)} [Python fallback]."
    )
    return winner, scores_map, reason


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def resolve_conflicts(
    request_id: str,
    results: List[AgentResult],
) -> ConflictDecision:
    """
    Given a list of AgentResult objects (for the same request_id),
    deterministically pick the winner and return a ConflictDecision.
    """
    if len(results) == 1:
        # Nothing to resolve
        return ConflictDecision(
            request_id=request_id,
            winning_event_id=results[0].event_id,
            losing_event_ids=[],
            resolution_reason="Only one result — no conflict.",
            scores={results[0].event_id: _python_score(results[0])},
        )

    global _lib
    if _lib is None:
        _lib = _try_load_library()

    if _lib is not None:
        # ------- C++ path -------
        n = len(results)
        EventArray = _AgentEvent * n
        events = EventArray()

        for i, r in enumerate(results):
            trusted = int(any(src in r.source for src in TRUSTED_SOURCES))
            cfg = AGENT_CFG.get(r.agent_type.value, {})
            weight = cfg.get("weight", 0.5)
            priority = AGENT_PRIORITY.get(r.agent_type, 1)
            events[i].event_id          = r.event_id.encode()
            events[i].agent_type        = r.agent_type.value.encode()
            events[i].source            = r.source.encode()
            events[i].confidence        = r.confidence
            events[i].timestamp_unix    = int(r.timestamp.timestamp())
            events[i].is_trusted_source = trusted
            events[i].agent_weight      = weight
            events[i].agent_priority    = priority

        cr = _ConflictResult()
        ret = _lib.resolve_conflict(events, n, ctypes.byref(cr))
        if ret == 0:
            winner = results[cr.winning_index]
            scores_map = {results[i].event_id: cr.scores[i] for i in range(n)}
            reason = cr.reason.decode("utf-8", errors="replace")
            losers = [r.event_id for r in results if r.event_id != winner.event_id]
            return ConflictDecision(
                request_id=request_id,
                winning_event_id=winner.event_id,
                losing_event_ids=losers,
                resolution_reason=reason,
                scores=scores_map,
            )
        else:
            logger.error("C++ resolver returned error code %d, falling back to Python.", ret)

    # ------- Python fallback -------
    winner, scores_map, reason = _python_resolve(results)
    return ConflictDecision(
        request_id=request_id,
        winning_event_id=winner.event_id,
        losing_event_ids=[r.event_id for r in results if r.event_id != winner.event_id],
        resolution_reason=reason,
        scores=scores_map,
    )
