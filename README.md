# AgentTrace 🚀

**Real-Time Agentic Research Pipeline with Stateful Conflict Resolution and Audit Replay**

[![Build Status](https://img.shields.io/badge/build-passing-brightgreen.svg)](https://github.com/Lucky-Garg/AgentTrace)
[![Python Version](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111.0-009688.svg)](https://fastapi.tiangolo.com/)
[![LangChain](https://img.shields.io/badge/LangChain-LCEL-0055FF.svg)](https://www.langchain.com/)
[![C++ Engine](https://img.shields.io/badge/C%2B%2B-17%20Shared%20Lib-00599C.svg)](https://isocpp.org/)
[![Database](https://img.shields.io/badge/Firestore-Stateful%20Log-FFCA28.svg)](https://firebase.google.com/docs/firestore)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

---

## 📌 Executive Summary

**AgentTrace** is an enterprise-grade research automation platform that orchestrates multiple LangChain agents across dynamic, conflicting, and evolving web data sources. 

When autonomous research agents collect disparate or contradictory findings (e.g. conflicting statistical claims, inconsistent timeline data, or out-of-order web evidence), standard LLM summarizers suffer from hallucination and non-deterministic behavior. **AgentTrace solves this by combining high-speed agent orchestration with a deterministic C++ Conflict Resolution Engine and a stateful Firebase Firestore Audit & Replay system.**

---

## 🏗️ System Architecture

```
                               ┌─────────────────────────────────────────┐
                               │           Client / Frontend             │
                               └────────────────────┬────────────────────┘
                                                    │ POST /research (topic, sources)
                                                    ▼
                               ┌─────────────────────────────────────────┐
                               │      FastAPI Async Backend (:8001)      │
                               └────────────────────┬────────────────────┘
                                                    │ Dispatch (Background Task)
                                                    ▼
                               ┌─────────────────────────────────────────┐
                               │      LangChain LCEL Agent Pipeline      │
                               │                                         │
                               │  [Discovery] ➔ [Extraction] ➔           │
                               │             [Synthesis] ➔ [Validation]  │
                               └────────────────────┬────────────────────┘
                                                    │ Agent Results
                                                    ▼
                               ┌─────────────────────────────────────────┐
                               │   C++ Deterministic Conflict Engine     │
                               │    (ctypes bridge / Python fallback)    │
                               └────────────────────┬────────────────────┘
                                                    │ Resolved Winner & Audit Entry
                                                    ▼
                       ┌────────────────────────────┴───────────────────────────┐
                       ▼                                                        ▼
        ┌─────────────────────────────┐                          ┌─────────────────────────────┐
        │  Firebase Firestore State   │                          │   Markdown Report Engine    │
        │ (Events, Conflicts, Audit)  │                          │  (Reports generated & saved)│
        └──────────────┬──────────────┘                          └──────────────┬──────────────┘
                       │                                                        │
                       └────────────────────────────┬───────────────────────────┘
                                                    ▼
                               ┌─────────────────────────────────────────┐
                               │       Streamlit Monitoring UI           │
                               │  (Real-Time Audit & Replay Dashboard)   │
                               └─────────────────────────────────────────┘
```

---

## ⚡ Core Features

- 🤖 **4-Stage Multi-Agent Orchestration**: Modular LangChain Expression Language (LCEL) chain executing **Discovery**, **Extraction**, **Synthesis**, and **Validation** agents sequentially.
- ⚡ **High-Performance C++ Conflict Resolution Engine**: Compiled shared library (`.so` / `.dll`) executing zero-allocation deterministic mathematical scoring across competing agent evidence.
- 🐍 **Automatic Python Fallback**: Pure Python mirror engine ensures 100% execution compatibility on environments without a C++ build toolchain.
- 🔁 **Audit & Deterministic Replay Engine**: `GET /replay/{event_id}` reconstructs full historical decision states, even when events arrive out of order.
- 🛡️ **Idempotency & Duplicate Guards**: Strict Firestore document uniqueness prevents duplicate `event_id`s from corrupting system state.
- 📄 **Production Markdown Generator**: Generates comprehensive research reports with inline confidence progress meters, scoring breakdown, and complete audit trail table.
- 📊 **Streamlit Real-Time Dashboard**: Interactive UI for query submission, real-time agent status polling, conflict decision visualization, and event replay.

---

## 🧮 Conflict Resolution Scoring Math

The C++ Engine scores each agent result deterministically using a weighted multi-variable scoring model:

$$\text{Score} = (\text{ReliabilityBonus}) + (\text{Confidence} \times \text{AgentWeight}) + (\text{TemporalRecency}) + \left(\frac{\text{AgentPriority}}{10}\right)$$

### Decision Matrix & Tiebreaker Chain

When competing evidence claims conflict, the engine applies a strict 4-level deterministic tiebreaker chain:

| Priority | Criteria | Scoring Metric / Condition |
|:---:|---|---|
| **1** | **Source Reliability** | `+1.0` score bonus if source matches user or dynamic `trusted_sources` list |
| **2** | **Confidence Score** | Raw agent confidence rating (0.0 – 1.0) multiplied by agent weight |
| **3** | **Temporal Recency** | Earliest vs. latest UTC timestamp (most recent evidence wins) |
| **4** | **Agent Priority** | Priority rank: Discovery (`4`) > Validation (`3`) > Extraction (`2`) > Synthesis (`1`) |

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **API Backend** | Python 3.11+, FastAPI, Uvicorn (ASGI) |
| **Agent Pipeline** | LangChain, LangChain-Core (LCEL), OpenAI GPT-4o-mini |
| **Conflict Resolution Engine** | C++17 (compiled shared library via `ctypes`) |
| **Stateful Event Log & Audit** | Firebase Firestore (Google Cloud Platform) |
| **User Interface** | Streamlit |
| **Testing Suite** | pytest, pytest-asyncio |

---

## 📂 Directory Structure

```
AgentTrace/
├── backend/
│   ├── __init__.py
│   ├── main.py                  # FastAPI application entry point
│   ├── models.py                # Pydantic domain models & request/response schemas
│   ├── orchestrator.py          # 4-stage LangChain LCEL agent pipeline
│   ├── conflict_resolver.py     # Python ctypes bridge + pure-Python fallback engine
│   ├── firestore_client.py      # Firestore CRUD & idempotency event log manager
│   ├── report_generator.py      # Automated Markdown report assembly engine
│   └── replay.py                # Historical event replay & state reconstruction engine
├── cpp/
│   ├── conflict_resolver.h      # C++ export header definition
│   ├── conflict_resolver.cpp    # C++ deterministic scoring implementation
│   └── CMakeLists.txt           # Cross-platform CMake build configuration
├── config/
│   └── agents.yaml              # Dynamic YAML agent weights, priorities, and trusted sources
├── dashboard/
│   └── app.py                   # Streamlit real-time monitoring dashboard
├── fixtures/
│   └── edge_cases.json          # 5 benchmark edge-case datasets (EC-001 to EC-005)
├── reports/                     # Output directory for generated Markdown reports
├── tests/
│   ├── conftest.py              # Shared pytest fixtures
│   ├── test_conflict_resolution.py
│   ├── test_duplicate_events.py
│   ├── test_late_arriving.py
│   ├── test_out_of_order_replay.py
│   └── test_tiebreaking.py
├── .env.example                 # Environment configuration template
├── requirements.txt             # Python dependencies
└── README.md
```

---

## ⚙️ Quickstart & Setup Guide

### 1. Prerequisites

- **Python 3.11+** installed
- **Git** installed
- **Firebase Project** with Firestore enabled ([Firebase Console](https://console.firebase.google.com/))
- **OpenAI API Key** ([OpenAI Platform](https://platform.openai.com/))

---

### 2. Installation

Clone the repository and initialize the Python virtual environment:

```bash
# Clone repository
git clone https://github.com/Lucky-Garg/AgentTrace.git
cd AgentTrace

# Create and activate virtual environment
python -m venv venv

# Windows (PowerShell):
.\venv\Scripts\activate

# Linux / MacOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

---

### 3. Environment Configuration

Create a `.env` file in the root directory:

```env
OPENAI_API_KEY=sk-your-openai-api-key-here
OPENAI_MODEL=gpt-4o-mini
FIREBASE_CREDENTIALS=serviceAccountKey.json
API_URL=http://localhost:8001
```

Place your downloaded Firebase service account JSON key file in the root folder as **`serviceAccountKey.json`**.

---

### 4. Build C++ Shared Library (Optional)

If CMake and a C++ compiler are installed, build the native shared library:

```powershell
# Windows (PowerShell with MSVC/NMake):
cd cpp
mkdir build
cd build
cmake .. -G "NMake Makefiles"
nmake
copy conflict_resolver.dll ..\..\backend\
cd ..\..

# Linux / MacOS:
cd cpp && mkdir build && cd build
cmake .. && make
cp libconflict_resolver.so ../../backend/
cd ../..
```

*(Note: If the C++ DLL/SO is absent, AgentTrace automatically runs using its high-speed pure-Python fallback resolver).*

---

## 🧪 Running Automated Tests

Run the complete test suite covering 21 edge-case scenarios:

```bash
python -m pytest tests/ -v
```

### Test Coverage Highlights

```
tests/test_conflict_resolution.py::test_trusted_source_wins_over_untrusted PASSED
tests/test_conflict_resolution.py::test_trusted_source_mentioned_in_reason PASSED
tests/test_duplicate_events.py::test_duplicate_event_second_store_returns_false PASSED
tests/test_duplicate_events.py::test_duplicate_event_content_not_overwritten PASSED
tests/test_late_arriving.py::test_late_high_confidence_wins PASSED
tests/test_out_of_order_replay.py::test_replay_sorts_by_timestamp PASSED
tests/test_tiebreaking.py::test_discovery_wins_on_agent_priority PASSED
...
====================== 21 passed in 0.82s ======================
```

---

## 🚀 Running the Platform

### Start the FastAPI Backend Server

```bash
python -m uvicorn backend.main:app --reload --port 8001
```

- **Interactive API Documentation**: [http://localhost:8001/docs](http://localhost:8001/docs)
- **System Health Check**: [http://localhost:8001/health](http://localhost:8001/health)

---

### Start the Streamlit Real-Time Dashboard

Open a separate terminal window:

```bash
streamlit run dashboard/app.py
```

- **Dashboard UI**: [http://localhost:8501](http://localhost:8501)

---

## 📡 REST API Reference

### `POST /research`
Submit a research query to initialize the 4-stage pipeline.

```bash
curl -X 'POST' \
  'http://localhost:8001/research' \
  -H 'Content-Type: application/json' \
  -d '{
  "topic": "quantum computing breakthroughs 2024",
  "sources": ["arxiv.org", "nature.com"]
}'
```

**Response (202 Accepted)**:
```json
{
  "request_id": "c7a8e9b1-4f32-4e89-a21b-8f3e9102c912",
  "status": "processing",
  "message": "Research pipeline started. Poll /status/{request_id} for updates."
}
```

---

### `GET /status/{request_id}`
Poll execution status for a given research request.

**Response**:
```json
{
  "request_id": "c7a8e9b1-4f32-4e89-a21b-8f3e9102c912",
  "status": "completed",
  "agent_results_count": 4,
  "conflicts_resolved": 1,
  "report_ready": true
}
```

---

### `GET /reports/{request_id}`
Retrieve the full compiled Markdown research report.

---

### `GET /replay/{event_id}`
Reconstruct the exact decision state and audit history for any given `event_id`.

**Response**:
```json
{
  "event_id": "evt-ooo-001",
  "original_event": {
    "agent_type": "discovery",
    "confidence": 0.95,
    "source": "nature.com",
    "timestamp": "2024-01-15T10:00:00"
  },
  "audit_trail": [...],
  "reconstructed_state": {
    "events_total": 4,
    "conflicts_at_this_point": [...]
  }
}
```

---

## 🧪 Edge Case Fixture Dataset Reference

Located in `fixtures/edge_cases.json`:

| ID | Edge Case | Primary Mechanism Tested |
|:---:|---|---|
| **EC-001** | Duplicate Event Submission | Verifies duplicate `event_id` is rejected without modifying state |
| **EC-002** | Out-of-Order Event Arrival | Verifies events arriving out of chronological order are sorted prior to replay |
| **EC-003** | Identical Confidence Conflict | Verifies trusted source bonus tiebreaker (+1.0) breaks equal confidence ties |
| **EC-004** | Late-Arriving Evidence | Verifies late high-confidence evidence updates the winning decision correctly |
| **EC-005** | Multi-Way Full Tie | Verifies 4-stage fallback ladder down to agent priority rank |

---

## 📄 License

This project is licensed under the **MIT License**. See the [LICENSE](LICENSE) file for details.

---

## 👨‍💻 Maintainer

Created & maintained by **[Lucky Garg](https://github.com/Lucky-Garg)**.
