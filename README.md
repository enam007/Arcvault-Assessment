# ArcVault AI Triage Pipeline

AI-powered intake and triage pipeline for ArcVault (B2B SaaS). Classifies, enriches, routes, and escalates inbound support messages using LangGraph + LangChain.

Built for the Valsoft AI Engineer Technical Assessment.

---

## Quick Start

### 1. Install `uv`

```bash
# Windows
winget install astral-sh.uv

# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. Install dependencies

```bash
cd AspireAssesment
uv sync
```

### 3. Set your API key

```bash
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

Open `.env` and set your Groq API key (free at [console.groq.com](https://console.groq.com)):

```
LLM_PROVIDER=groq
LLM_MODEL=llama-3.3-70b-versatile
GROQ_API_KEY=gsk_your_key_here
```

### 4. Run

**Streamlit UI (recommended):**
```bash
uv run streamlit run streamlit_app.py
```
Opens at `http://localhost:8501` with three tabs:
- **Process Message** — submit any message, see the triage result instantly
- **Batch Run Samples** — process all 5 assessment inputs with a progress bar
- **Results Log** — browse, filter, and download all processed records

**CLI batch run:**
```bash
uv run python pipeline.py
```

**FastAPI webhook server:**
```bash
uv run uvicorn server:app --reload --port 8000
```

---

## Switching LLM Provider

The pipeline uses an `LLMFactory` — swap providers with a single env var, no code changes:

```bash
# Use OpenAI instead (set OPENAI_API_KEY in .env first)
LLM_PROVIDER=openai uv run python pipeline.py

# Override the model
LLM_MODEL=llama-3.1-8b-instant uv run python pipeline.py
```

Supported providers: `groq` (default), `openai`. To add more: implement a method in [src/utils/llm_client.py](src/utils/llm_client.py) and add one branch to `get_llm_model()`.

---

## API Endpoints (FastAPI)

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/ingest` | Process a message, returns triage record |
| `GET` | `/health` | Liveness check |
| `GET` | `/results` | All records from `outputs/triage_results.json` |

**Example:**
```bash
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "channel": "email",
    "sender": "user@example.com",
    "subject": "Login broken",
    "body": "Getting a 403 error every time I try to log in since your last update."
  }'
```

---

## Project Structure

```
AspireAssesment/
├── streamlit_app.py         # Streamlit UI — main demo interface
├── pipeline.py              # CLI: batch-runs 5 sample inputs
├── server.py                # FastAPI webhook server
├── pyproject.toml           # uv-managed dependencies
├── .env.example             # API key template
│
├── src/
│   ├── graph.py             # LangGraph StateGraph (wires all nodes)
│   ├── state.py             # PipelineState TypedDict
│   ├── models.py            # Pydantic models + enums
│   ├── prompts.py           # LLM system prompts + user prompt builders
│   ├── utils/
│   │   ├── config.py        # All constants (provider names, thresholds, API keys)
│   │   └── llm_client.py    # LLMFactory — ChatGroq / ChatOpenAI
│   └── nodes/
│       ├── ingest.py        # Assigns message_id + timestamp
│       ├── classify_enrich.py  # LLM call → ClassificationResult
│       ├── router.py        # Pure Python: category → queue mapping
│       ├── escalation.py    # Hybrid: rule-based + LLM escalation check
│       └── writer.py        # Atomic JSON append to triage_results.json
│
├── inputs/
│   └── sample_inputs.py     # 5 test messages from the assessment spec
│
└── outputs/
    └── triage_results.json  # Output records (created on first run)
```

---

## Pipeline Architecture

```
[Streamlit UI / FastAPI / CLI]
          │
          ▼
    ┌─────────────────────────────────┐
    │       LangGraph StateGraph       │
    │                                 │
    │  START                          │
    │    → ingest                     │  assigns message_id, timestamp
    │    → classify_enrich            │  LLM: category, priority, confidence,
    │                                 │       entities, summary (1 API call)
    │    → route                      │  Python: maps category → queue
    │    → escalation_check           │  Hybrid: rules + LLM
    │         ├── escalated           │
    │         │   → escalation_queue  │  writes to destination="escalation"
    │         └── standard            │
    │             → standard_queue    │  writes to destination="standard"
    │    → END                        │
    └─────────────────────────────────┘
          │
          ▼
    outputs/triage_results.json
```

**Design decisions:**

- **Single LLM call per message** — classification, enrichment, and summary in one request using `.with_structured_output(ClassificationResult)`. Avoids latency stacking and keeps error surface minimal.
- **Pydantic structured output** — LangChain enforces the response schema at the API level (function calling). No `json.loads`, no try/except JSON parsing.
- **Hybrid escalation** — Rule-based checks (confidence < 70%, billing > $500) handle clear cases fast. An LLM call catches nuanced signals ("entire team blocked", "SLA violation") that keywords miss.
- **Pure Python routing** — The `CATEGORY_TO_QUEUE` dict is auditable and testable with zero API calls.
- **Atomic file writes** — Output written via `os.replace()` on a `.tmp` file to prevent corrupt records on crash.

---

## Expected Output (5 Sample Inputs)

| # | Input | Category | Priority | Queue | Escalated |
|---|-------|----------|----------|-------|-----------|
| 1 | 403 login error | Bug Report | High | Engineering | No |
| 2 | Bulk audit log export | Feature Request | Low | Product | No |
| 3 | Invoice $1,240 vs $980 | Billing Issue | High | Escalation | **Yes** — billing $1,240 > $500 |
| 4 | SSO with Okta | Technical Question | Low | IT/Security | No |
| 5 | Dashboard down, multiple users | Incident/Outage | High | Escalation | **Yes** — LLM: multi-user impact |

---

## Routing Logic

| Category | Queue | Reasoning |
|----------|-------|-----------|
| Bug Report | Engineering | Code defects → dev team |
| Feature Request | Product | Roadmap decisions → product team |
| Billing Issue | Billing | Invoice/contract disputes → finance ops |
| Technical Question | IT/Security | SSO, SAML, auth config → IT |
| Incident/Outage | Engineering | Active incidents → on-call engineers |

**Escalation triggers (any one fires):**
1. Model confidence < 70% — routing may be wrong
2. Billing dollar amount > $500 — high-value dispute needs human sign-off
3. LLM assessment — multi-user impact, data loss risk, legal threat, or extreme distress

---

## Requirements

- Python 3.11+
- `uv` package manager
- Groq API key (free) **or** OpenAI API key

### Dependencies

```
langgraph          LangGraph workflow orchestration
langchain-core     LangChain base abstractions
langchain-groq     Groq LLM integration
langchain-openai   OpenAI LLM integration
fastapi            Webhook server
uvicorn            ASGI server
pydantic           Data validation + structured LLM output
python-dotenv      .env file loading
streamlit          Demo UI
```
