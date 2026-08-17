# Real-Time Agentic Research Pipeline with Stateful Conflict Resolution and Audit Replay

Title:
Real-Time Agentic Research Pipeline with Stateful Conflict Resolution and Audit Replay

Background:
You are building a research automation platform that orchestrates multiple LangChain agents to perform real-time web research tasks across dynamic, conflicting, and evolving sources. The system must process incoming queries, dispatch agent chains, and manage outcomes that may conflict due to inconsistent data, conflicting agent decisions, or late-arriving evidence. Your solution must reconstruct agent states from historical events, resolve conflicts deterministically, and maintain a full audit trail of how decisions were made. This must be done in real time while supporting replay of past events to reproduce decisions, even with out-of-order or duplicate inputs.

Problem Statement:
Design and implement a real-time agentic research pipeline that orchestrates LangChain agents to perform web research tasks. The system must handle multiple agents per query, each potentially returning conflicting or incomplete results. Your solution must reconstruct agent states from event logs, resolve conflicts deterministically, and maintain a full audit trail of decisions. The pipeline must support replaying events to reproduce decisions, even when events arrive out of order or are duplicated. The final output must be a consolidated Markdown report with clear explanations of how conflicting evidence was resolved.

Scope:
The system must process incoming research queries via a FastAPI endpoint. Each query triggers a multi-agent pipeline that uses LangChain to orchestrate agents for web search, content extraction, and summarization. The agents may return conflicting results. The system must maintain a stateful log of agent actions and outcomes. It must support replaying events to reconstruct past decisions. The system must resolve conflicts between agents using a deterministic strategy based on evidence weight, source reliability, and temporal order. The final output must be a Markdown report summarizing the findings and explaining the conflict resolution process.

MVP Scope:
1. **Event Processing Engine**: Accept incoming research queries via a FastAPI endpoint (`POST /research`). Each query contains a `topic` string and optional `sources` list. The system must process the query and dispatch agents asynchronously.  
2. **Stateful Agent Orchestrator**: Use LangChain with LCEL to define a 4-stage agent pipeline (Discovery → Extraction → Synthesis → Validation). Each stage returns a structured result with `source`, `timestamp`, `confidence`, and `content`.  
3. **Conflict Resolution Engine**: When multiple agents return results for the same topic, implement a deterministic conflict resolution strategy based on:  
   - Source reliability (e.g., `trusted_sources` list)  
   - Temporal order (earliest vs. latest)  
   - Evidence weight (confidence score)  
   - Agent type (e.g., Discovery agents > Validation agents)  
4. **Audit & Replay System**: Store all agent results and decisions in Firebase Firestore with full timestamps and event IDs. Support replaying events via `GET /replay/{event_id}` to reconstruct the decision history.  
5. **Markdown Report Generator**: Generate a final Markdown report that includes:  
   - Summary of findings  
   - List of conflicting results  
   - Explanation of conflict resolution  
   - Audit trail of decisions  
6. **Idempotency & Replay**: Handle duplicate event IDs and out-of-order events without creating duplicate state.

Advanced/Bonus Scope:
- Support dynamic agent reconfiguration via a YAML config file that defines agent types and their weights.  
- Add a Streamlit dashboard to visualize agent states and audit trails in real time.  
- Allow users to manually override conflict resolution via a UI toggle.  
- Implement a versioned state system where each decision can be rolled back or compared across versions.

Functional Requirements:
- `POST /research` accepts a JSON body:

- ```json
- {
- "topic": "string",
- "sources": ["string", ...]  // optional list of trusted sources
- }
- ```
- Returns `202 Accepted` with a unique `request_id`.
- - Each agent result must be stored in Firestore with fields: `event_id`, `request_id`, `agent_type`, `source`, `timestamp`, `confidence`, `content`, `status` (success/error).
- - The system must detect and log duplicate events (same `event_id`) and skip processing without creating new state.
- - The conflict resolution engine must return exactly one final `content` per topic per request.
- - The `GET /replay/{event_id}` endpoint returns the full event history and reconstructed decision state.
- - The Markdown report must be generated and returned via `GET /reports/{request_id}`.

Non-Functional Requirements:
- All decisions must be deterministic: same input → same output.  
- The system must support replaying events to reproduce decisions.  
- All state changes must be idempotent: duplicate events must not alter final state.  
- Audit trail must include all inputs, decisions, and reasoning.  
- Performance: 95% of requests must respond within 10 seconds.

Constraints:
- Use only Python, C++, LangChain, FastAPI, Firebase Firestore, Streamlit, Git, and VS Code.  
- No external APIs beyond Tavily (for optional source validation).  
- Do not use ML/LLM for conflict resolution; use deterministic rules.  
- Do not use distributed systems, Kubernetes, or microservices.  
- Firebase Firestore must be used for storing event logs and state.  
- All conflict resolution logic must be implemented in Python.

Deliverables:
1. Submission — Public GitHub repository URL (required).  
2. Repository contents — Backend code using FastAPI and LangChain; C++ module for performance-critical conflict resolution; Streamlit dashboard for audit visualization; sample fixture datasets covering ≥5 interacting edge cases; generated Markdown reports and audit outputs.  
3. Test Suite — Automated tests covering:  
   - Duplicate event handling  
   - Out-of-order event replay  
   - Conflicting agent results  
   - Late-arriving evidence  
   - Conflict resolution with multiple tie-breaking criteria  
4. Documentation — README with clone → setup → run → test instructions; explanation of conflict resolution logic; location of fixture datasets and audit outputs.