# Pydantic AI Hybrid RAG Agent (Viketh's Build)

> **Author:** Viketh (`071`)  
> **Project:** `02_pydantic_rag_model` — Typed Hybrid RAG + Live Web Research Agent

An autonomous **Hybrid RAG + Live Web Research Agent** built with **Pydantic AI**, **ChromaDB**, **Qdrant**, and **SentenceTransformers (`all-MiniLM-L6-v2`)**, customized by **Viketh**. Every query runs through typed dependency injection (`RunContext[AgentDeps]`) and returns a schema-validated **`ResearchReport`** (`pydantic` v2).

---

## Viketh's Customizations

- **Author Attribution at Entry Points & Core Modules**:
  - Added Viketh (`071`) headers and `AUTHOR = "Viketh"` in [`core/models.py`](./core/models.py), [`core/agent.py`](./core/agent.py), [`01_build_index.py`](./01_build_index.py), [`02_cli_demo.py`](./02_cli_demo.py), [`03_streamlit_app.py`](./03_streamlit_app.py), and [`api.py`](./api.py).
- **Schema-Level Author Tracking**:
  - Added an `author` field (defaulting to `"Viketh"`, normalized in `deduplicate_sources`) to `ResearchReport` in [`core/models.py`](./core/models.py) and populated it in [`core/agent.py`](./core/agent.py).
- **UI & API Branding**:
  - Surfaced Viketh's attribution in the CLI report header ([`02_cli_demo.py`](./02_cli_demo.py)), Streamlit page title/caption ([`03_streamlit_app.py`](./03_streamlit_app.py)), and FastAPI `/health` endpoint ([`api.py`](./api.py)).

---

## Architecture

```text
User Query (CLI / Streamlit UI / FastAPI)
        │
        ▼
┌──────────────────────────────────────────────────────────┐
│  Pydantic AI Agent (core/agent.py)                       │
│  • Model: Google Gemini FallbackModel + RAG Fallback     │
│  • State: RunContext[AgentDeps] (no global state)        │
│  • Output Schema: output_type = ResearchReport           │
└───────────────┬──────────────────────────┬───────────────┘
                │                          │
   @agent.tool  │                          │  @agent.tool
   search_pdf() ▼                          ▼  search_web()
┌─────────────────────────────┐  ┌─────────────────────────────┐
│ Local RAG Vector Stores     │  │ Live Web Retrieval          │
│ • ChromaDB (Persistent)     │  │ • DuckDuckGo Search (ddgs)  │
│ • Qdrant (Cosine 384-d)     │  │ • Wikipedia API Fallback    │
│ • Embeddings: MiniLM-L6-v2  │  └──────────────┬──────────────┘
└──────────────┬──────────────┘                 │
               └───────────────┬────────────────┘
                               ▼
              ┌─────────────────────────────────┐
              │ Context Compaction & Budgeting  │
              │ • Deduplicates sentences        │
              │ • Enforces max_context_chars    │
              │ • Enforces max_searches budget  │
              └────────────────┬────────────────┘
                               ▼
              ┌─────────────────────────────────┐
              │ Validated Pydantic v2 Output    │
              │ ResearchReport + list[Finding]  │
              │ • author = "Viketh"             │
              │ • @field_validator (0.0–1.0)    │
              │ • @model_validator (dedup refs) │
              └─────────────────────────────────┘
```

---

## Project Structure

```text
02_pydantic_rag_model/
├── core/
│   ├── __init__.py          # Package exports
│   ├── models.py            # Pydantic v2 schemas (Finding, ResearchReport + validators + author)
│   ├── indexer.py           # PDF/MD/TXT chunker + ChromaDB & Qdrant vector stores
│   ├── tools.py             # AgentDeps, search_pdf, search_web & context compaction
│   └── agent.py             # Pydantic AI Agent, @agent.tool bindings & FallbackModel
├── data/
│   ├── sample.pdf           # Research paper: Measuring Progress Toward AGI
│   └── ai_engineering_handbook.md  # Course grading & submission policy handbook
├── 01_build_index.py        # Build & verify persistent ChromaDB vector index
├── 02_cli_demo.py           # Interactive & single-shot terminal CLI agent
├── 03_streamlit_app.py      # Interactive Streamlit Web UI (with PDF/MD/TXT uploader)
├── api.py                   # FastAPI REST server (/health, /index/build, /research)
├── test_suite.py            # Automated 5-stage verification suite
├── requirements.txt         # Python dependencies
├── .env.example             # Environment variable template
└── README.md                # Custom documentation
```

---

## Setup & Usage

### 1. Environment Setup
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Add your GEMINI_API_KEY inside .env
```

### 2. Build Index & Run Tests
```bash
python 01_build_index.py
python test_suite.py
```

### 3. Interfaces
- **CLI**: `python 02_cli_demo.py "What are the grading and late submission policies?"`
- **Streamlit UI**: `streamlit run 03_streamlit_app.py`
- **FastAPI Server**: `uvicorn api:app --reload --port 8002` (`GET /health`, `POST /index/build`, `POST /research`)
