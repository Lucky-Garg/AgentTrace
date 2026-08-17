# AgentTrace 🚀

**Real-Time Agentic Research Pipeline with Stateful Conflict Resolution and Audit Replay**

[![Build Status](https://img.shields.io/badge/build-passing-brightgreen.svg)](https://github.com/Lucky-Garg/AgentTrace)
[![Python Version](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111.0-009688.svg)](https://fastapi.tiangolo.com/)
[![LangChain](https://img.shields.io/badge/LangChain-LCEL-0055FF.svg)](https://www.langchain.com/)
[![C++ Engine](https://img.shields.io/badge/C%2B%2B-17%20Shared%20Lib-00599C.svg)](https://isocpp.org/)
[![Database](https://img.shields.io/badge/Firestore-Stateful%20Log-FFCA28.svg)](https://firebase.google.com/docs/firestore)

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
                               │      FastAPI Async Backend (:8080)      │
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
- 🆓 **Zero-Cost Free Execution Modes**: Out-of-the-box support for **Groq** (Free `llama-3.3-70b-versatile`), **Google Gemini** (Free `gemini-2.0-flash`), or zero-key **Smart Simulated Engine**.
- 🔁 **Audit & Deterministic Replay Engine**: `GET /replay/{event_id}` reconstructs full historical decision states, even when events arrive out of order.
- 🛡️ **Idempotency & Duplicate Guards**: Strict Firestore document uniqueness prevents duplicate `event_id`s from corrupting system state.
- 📄 **Production Markdown Generator**: Generates comprehensive research reports with inline confidence progress meters, scoring breakdown, and complete audit trail table.
- 📊 **Streamlit Real-Time Dashboard**: Interactive UI for query submission, real-time agent status polling, conflict decision visualization, and event replay.

---

## ⚙️ Conflict Resolution Engine Modes

AgentTrace supports two execution modes for conflict resolution:

1. **Native C++ Mode**
   - Uses the compiled `conflict_resolver.dll` (Windows) or `libconflict_resolver.so` (Linux/Mac).
   - High-performance, zero-allocation C++ memory scoring.
2. **Python Fallback Mode**
   - Automatically engaged if the C++ shared library is unavailable.
   - Mirrors C++ scoring logic in pure Python for 100% functional parity without requiring build toolchains.

### Conflict Resolution Scoring Math

The engine scores each agent result deterministically using a weighted multi-variable scoring model:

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
| **Agent Pipeline** | LangChain, LangChain-Core (LCEL), Free Groq/Gemini APIs or OpenAI |
| **Conflict Resolution Engine** | C++17 (compiled shared library via `ctypes`) / Python Fallback |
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
- **(Optional) LLM API Key**: Groq (Free), Google Gemini (Free), or OpenAI

---

### 2. Installation

Clone the repository and initialize the Python virtual environment:

#### Windows (PowerShell)
```powershell
# Clone repository
git clone https://github.com/Lucky-Garg/AgentTrace.git
cd AgentTrace

# Create and activate virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
```

#### Linux / MacOS
```bash
# Clone repository
git clone https://github.com/Lucky-Garg/AgentTrace.git
cd AgentTrace

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

---

### 3. Environment Configuration

Create a `.env` file in the root directory (you can copy `.env.example`):

```env
# Pick ONE LLM option below, or leave empty for 100% FREE Smart Mode!
# GROQ_API_KEY=gsk_your_groq_key_here
# GEMINI_API_KEY=your_gemini_key_here
# OPENAI_API_KEY=sk-your-openai-key-here

FIREBASE_CREDENTIALS=serviceAccountKey.json
API_URL=http://localhost:8080
```

> **Note on LLM Keys:**  
> - **100% Free Mode**: If no key is set, AgentTrace automatically uses its **Smart Simulated Research Engine** out-of-the-box.  
> - **Free Real LLM**: Get a free API key from [Groq Console](https://console.groq.com/keys) (`GROQ_API_KEY`) or [Google AI Studio](https://aistudio.google.com/) (`GEMINI_API_KEY`).  
> - Place your downloaded Firebase service account JSON key file in the root folder as **`serviceAccountKey.json`**.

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

*(If skipped, AgentTrace automatically engages its Python fallback resolver).*

---

## 🧪 Running Automated Tests

Run the complete test suite covering 21 edge-case scenarios (runs 100% offline without requiring Firebase or OpenAI):

```bash
python -m pytest tests/ -v
```

### Expected Automated Test Output

```
tests/test_conflict_resolution.py::test_trusted_source_wins_over_untrusted PASSED [  4%]
tests/test_conflict_resolution.py::test_trusted_source_mentioned_in_reason PASSED [  9%]
tests/test_conflict_resolution.py::test_scores_populated_for_all_events PASSED [ 14%]
tests/test_conflict_resolution.py::test_trusted_source_has_higher_score PASSED [ 19%]
tests/test_conflict_resolution.py::test_python_score_trusted_higher PASSED [ 23%]
tests/test_duplicate_events.py::test_duplicate_event_second_store_returns_false PASSED [ 28%]
tests/test_duplicate_events.py::test_duplicate_event_content_not_overwritten PASSED [ 33%]
tests/test_duplicate_events.py::test_duplicate_event_only_one_stored PASSED [ 38%]
tests/test_late_arriving.py::test_late_high_confidence_wins PASSED       [ 42%]
tests/test_late_arriving.py::test_late_event_reason_mentions_confidence PASSED [ 47%]
tests/test_late_arriving.py::test_late_event_has_highest_score PASSED    [ 52%]
tests/test_late_arriving.py::test_losing_event_in_losing_list PASSED     [ 57%]
tests/test_out_of_order_replay.py::test_replay_sorts_by_timestamp PASSED [ 61%]
tests/test_out_of_order_replay.py::test_replay_first_event_is_discovery PASSED [ 66%]
tests/test_out_of_order_replay.py::test_replay_order_matches_expected PASSED [ 71%]
tests/test_out_of_order_replay.py::test_replay_deduplication PASSED      [ 76%]
tests/test_tiebreaking.py::test_discovery_wins_on_agent_priority PASSED  [ 80%]
tests/test_tiebreaking.py::test_all_events_have_scores PASSED            [ 85%]
tests/test_tiebreaking.py::test_loser_count PASSED                       [ 90%]
tests/test_tiebreaking.py::test_agent_priority_ordering PASSED           [ 95%]
tests/test_tiebreaking.py::test_single_event_no_conflict PASSED          [100%]

====================== 21 passed in 0.82s ======================
```

---

## 🚀 Running the Platform

### Start the FastAPI Backend Server

```bash
python -m uvicorn backend.main:app --reload --port 8080
```

- **Interactive API Documentation (Swagger UI)**: [http://localhost:8080/docs](http://localhost:8080/docs)
- **System Health Check**: [http://localhost:8080/health](http://localhost:8080/health)

---

### Start the Streamlit Real-Time Dashboard

Open a separate terminal window:

```bash
streamlit run dashboard/app.py
```

- **Dashboard UI**: [http://localhost:8501](http://localhost:8501)

---

## 🧪 End-to-End Testing Workflow

After starting the backend server on port `8080`, open **[http://localhost:8080/docs](http://localhost:8080/docs)** and execute the following 5-step test sequence:

### Step 1 — Health Check
```http
GET /health
```
**Expected Response (HTTP 200)**:
```json
{
  "status": "ok",
  "service": "AgentTrace"
}
```

### Step 2 — Submit a Research Query
```http
POST /research
Content-Type: application/json

{
  "topic": "quantum computing breakthroughs 2024",
  "sources": ["nature.com", "arxiv.org"]
}
```
**Expected Response (HTTP 202 Accepted)**:
```json
{
  "request_id": "d0463919-7ec7-4a2f-ae05-5bb568df6aaa",
  "status": "processing",
  "message": "Research pipeline started. Poll /status/{request_id} for updates."
}
```
> *Copy the returned `request_id`.*

### Step 3 — Check Execution Status
```http
GET /status/{request_id}
```
**Expected Response (HTTP 200 OK)**:
```json
{
  "request_id": "d0463919-7ec7-4a2f-ae05-5bb568df6aaa",
  "status": "completed",
  "agent_results_count": 4,
  "conflicts_resolved": 1,
  "report_ready": true
}
```

### Step 4 — Fetch Markdown Research Report
```http
GET /reports/{request_id}
```
**Expected Output**: Full formatted Markdown report including:
- Executive Summary
- 4 Agent Results (Discovery, Extraction, Synthesis, Validation) with inline confidence bars
- Conflict Resolution decision breakdown & scores
- Full chronological Audit Trail table

### Step 5 — Replay an Event & Reconstruct State
Copy any `event_id` from the report or status check and call:
```http
GET /replay/{event_id}
```
**Expected Response**:
```json
{
  "event_id": "evt-001",
  "original_event": { ... },
  "audit_trail": [ ... ],
  "reconstructed_state": {
    "events_total": 4,
    "pipeline_events_in_order": [ ... ]
  }
}
```

---

## ✅ Expected System Verification Matrix

| Component | Target URL / Command | Expected Result |
|---|---|---|
| **FastAPI Backend** | `http://localhost:8080` | Server active on port 8080 |
| **Health Check** | `GET /health` | HTTP 200 `{"status": "ok"}` |
| **Submit Research** | `POST /research` | HTTP 202 `{"status": "processing"}` |
| **Status Polling** | `GET /status/{request_id}` | Status transitions to `completed` |
| **Agent Stage Count** | `GET /status/{request_id}` | `agent_results_count: 4` |
| **Conflict Engine** | `GET /status/{request_id}` | `conflicts_resolved: 1` |
| **Report Generation** | `GET /reports/{request_id}` | Formatted Markdown returned |
| **Audit Replay** | `GET /replay/{event_id}` | `original_event` + `reconstructed_state` |
| **Automated Tests** | `pytest tests/ -v` | **21 passed in < 1s** |

---

## 🔧 Troubleshooting

### 1. `[WinError 10013]` / Socket Permission Error
- **Cause**: Windows Hyper-V, WSL2, or firewall reserved port range 8000–8005.
- **Solution**: Use port **`8080`** as configured:
  ```powershell
  python -m uvicorn backend.main:app --reload --port 8080
  ```

### 2. OpenAI API `401 Unauthorized` / Invalid Key
- **Solution**: Switch to 100% Free Mode by leaving `OPENAI_API_KEY` blank, or use a free Groq key (`GROQ_API_KEY`) from [Groq Console](https://console.groq.com/keys).

### 3. Firebase Permission Errors / Missing Credentials
- **Solution**: Ensure your Firebase service account key is saved as `serviceAccountKey.json` in the root folder, and Firestore rules are set to **Test Mode** (`allow read, write: if true;`).

### 4. C++ DLL / SO Not Found
- **Behavior**: The application automatically displays `WARNING: C++ conflict resolver shared library not found. Falling back to pure-Python implementation.`
- **Solution**: This is normal if CMake was skipped. The Python fallback resolver executes the exact same deterministic math. To build C++ native DLL, follow Step 4 in the setup guide.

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

## 👨‍💻 Maintainer

Created & maintained by **[Lucky Garg](https://github.com/Lucky-Garg)**.
