# AgentTrace

**Real-Time Agentic Research Pipeline with Stateful Conflict Resolution and Audit Replay**

A research automation platform that orchestrates multiple LangChain agents to perform real-time web research, resolves conflicting agent results deterministically, and maintains a full audit trail with replay support.

---

## Architecture

```
POST /research
     │
     ▼
FastAPI Backend ──► LangChain LCEL Pipeline
                         │
          ┌──────────────┼──────────────┐
          ▼              ▼              ▼
     Discovery      Extraction     Synthesis
     Agent          Agent          Agent
          └──────────────┬──────────────┘
                         ▼
                   Validation Agent
                         │
                         ▼
              C++ Conflict Resolver
                  (deterministic)
                         │
              ┌──────────┴──────────┐
              ▼                     ▼
         Firestore             Markdown Report
       (audit trail)         (findings + audit)
              │
              ▼
       Streamlit Dashboard
       (real-time viz)
```

---

## Features

- **Multi-Agent Pipeline**: 4-stage LangChain LCEL pipeline (Discovery → Extraction → Synthesis → Validation)
- **Conflict Resolution**: Deterministic C++ engine scoring by source reliability, confidence, temporal order, and agent priority
- **Audit & Replay**: Full Firestore event log; `GET /replay/{event_id}` reconstructs any past decision
- **Idempotency**: Duplicate `event_id`s are detected and skipped — no duplicate state
- **Markdown Reports**: Auto-generated reports explaining findings and conflict resolution
- **Streamlit Dashboard**: Real-time visualization of agent states and audit trail

---

## Setup

### Prerequisites

- Python 3.11+
- C++ compiler (GCC/MSVC/Clang) with CMake
- Firebase project with Firestore enabled
- OpenAI API key (or compatible LLM)
- (Optional) Tavily API key for web search

### 1. Clone & Install

```bash
git clone https://github.com/Lucky-Garg/AgentTrace.git
cd AgentTrace
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Environment Variables

Create a `.env` file in the project root:

```env
OPENAI_API_KEY=sk-...
TAVILY_API_KEY=tvly-...          # optional
FIREBASE_CREDENTIALS=serviceAccountKey.json
```

Place your Firebase service account JSON as `serviceAccountKey.json` in the project root.

### 3. Build the C++ Conflict Resolver

```bash
cd cpp
mkdir build && cd build

# Linux/Mac:
cmake .. && make
cp libconflict_resolver.so ../../backend/

# Windows (MSVC):
cmake .. -G "NMake Makefiles"
nmake
copy conflict_resolver.dll ..\..\backend\
```

### 4. Run the Backend

```bash
uvicorn backend.main:app --reload --port 8000
```

API docs available at `http://localhost:8000/docs`

### 5. Run the Streamlit Dashboard

```bash
streamlit run dashboard/app.py
```

---

## API Reference

### `POST /research`

Start a new research pipeline.

```json
{
  "topic": "quantum computing breakthroughs 2024",
  "sources": ["arxiv.org", "nature.com"]  // optional trusted sources
}
```

Response `202 Accepted`:
```json
{
  "request_id": "uuid-...",
  "status": "processing"
}
```

### `GET /status/{request_id}`

Check pipeline status.

### `GET /reports/{request_id}`

Fetch the generated Markdown report.

### `GET /replay/{event_id}`

Replay a specific event and reconstruct the decision state.

---

## Running Tests

```bash
pytest tests/ -v
```

Test coverage:
- `test_duplicate_events.py` — idempotency with repeated event IDs
- `test_out_of_order_replay.py` — replay with out-of-order events
- `test_conflict_resolution.py` — conflicting agent results resolution
- `test_late_arriving.py` — late-arriving evidence handling
- `test_tiebreaking.py` — multi-criteria conflict tiebreaking

---

## Conflict Resolution Logic

The C++ engine scores each agent result using a weighted sum:

```
score = (source_reliability × 1.0)
      + (confidence × agent_weight)
      + (temporal_recency × 0.1)
      + (agent_priority_bonus)
```

Tiebreakers (applied in order):
1. **Source Reliability** — is the source in `trusted_sources`? (+1.0 bonus)
2. **Confidence Score** — raw agent-reported confidence (0.0–1.0)
3. **Temporal Order** — most recent timestamp wins
4. **Agent Type Priority** — Discovery > Validation > Extraction > Synthesis

---

## Fixture Datasets

Located in `fixtures/edge_cases.json`. Contains 5 pre-built edge cases:
1. Exact duplicate events (same `event_id`)
2. Out-of-order events (later timestamp arrives first)
3. Conflicting results with identical confidence scores
4. Late-arriving high-confidence evidence
5. Multi-way tie requiring all tiebreaker criteria

---

## Repository Structure

```
AgentTrace/
├── backend/          # FastAPI + LangChain + conflict resolution
├── cpp/              # C++ conflict resolver source + CMakeLists
├── config/           # agents.yaml dynamic configuration
├── dashboard/        # Streamlit app
├── fixtures/         # Sample edge case datasets
├── reports/          # Generated Markdown reports
├── tests/            # pytest test suite
├── requirements.txt
└── README.md
```

---

## License

MIT
