# LangChain Web Search Agent (Viketh's Build)

> **Author:** Viketh (`071`)  
> **Project:** `03_langchain_websearch` — Iterative Search → Read → Synthesize Agent with Inline Citations

An autonomous **LangChain Web Search Agent** customized by **Viketh**, built around LangChain `@tool` bindings, `ChatPromptTemplate`, `MessagesPlaceholder`, `AIMessage`, and `ToolMessage`. It queries **DuckDuckGo (`ddgs`)** and **Wikipedia**, extracts full page text via **HTTPX**, enforces strict call budgets via `SourceTracker`, and produces cited Markdown reports (`SynthesizedWebReport`).

---

## Viketh's Customizations

- **Author Attribution & Typed Signature**:
  - Added Viketh (`071`) headers and `AUTHOR = "Viketh"` at the top of [`agent.py`](./agent.py), [`tools.py`](./tools.py), [`cli.py`](./cli.py), [`api.py`](./api.py), [`streamlit_app.py`](./streamlit_app.py), and [`test_websearch.py`](./test_websearch.py).
  - Added `generated_by: str = Field(default="Viketh", ...)` to `SynthesizedWebReport` in [`agent.py`](./agent.py) and `author: str = AUTHOR` to `SourceTracker` in [`tools.py`](./tools.py).
- **Custom HTTP User-Agent**:
  - Updated Wikipedia and webpage reader requests in [`tools.py`](./tools.py) to identify with `Viketh-LangChain-WebSearch/1.0`.
- **CLI, UI, API & Test Verification**:
  - Surfaced `Author: Viketh` in [`cli.py`](./cli.py), [`streamlit_app.py`](./streamlit_app.py), and FastAPI `/health` in [`api.py`](./api.py), and verified `report.generated_by == "Viketh"` in [`test_websearch.py`](./test_websearch.py).

---

## Architecture

```text
User Query (CLI / Streamlit Web UI / FastAPI SSE)
        │
        ▼
┌──────────────────────────────────────────────────────────┐
│  LangChainWebSearchAgent (agent.py)                      │
│  • Prompt: ChatPromptTemplate + MessagesPlaceholder      │
│  • Scratchpad: AIMessage (tool_calls) + ToolMessage      │
│  • Guardrails: SourceTracker (max_search=3, max_read=2)  │
└───────┬──────────────────────┬───────────────────────┬───┘
        │                      │                       │
 @tool  │               @tool  │                @tool  │
        ▼                      ▼                       ▼
┌────────────────┐    ┌──────────────────┐    ┌──────────────────┐
│  web_search()  │    │wikipedia_search()│    │  read_webpage()  │
│  DuckDuckGo +  │    │  MediaWiki REST  │    │  HTTPX HTML ->   │
│  Wiki Fallback │    │  Encyclopedia    │    │  Clean Text      │
└───────┬────────┘    └────────┬─────────┘    └────────┬─────────┘
        └──────────────────────┼───────────────────────┘
                               ▼
              ┌─────────────────────────────────┐
              │ SourceTracker Registry          │
              │ • Deduplicates discovered URLs  │
              │ • Assigns [1], [2], [3] IDs     │
              │ • Emits live SSE stage events   │
              └────────────────┬────────────────┘
                               ▼
              ┌─────────────────────────────────┐
              │ Cited Synthesis Engine          │
              │ • Gemini LLM + Offline Fallback │
              │ • SynthesizedWebReport          │
              │   (generated_by="Viketh")       │
              └─────────────────────────────────┘
```

---

## Project Structure

```text
03_langchain_websearch/
├── tools.py             # LangChain @tool definitions & SourceTracker budget/citation manager
├── agent.py             # LangChainWebSearchAgent (Search -> Read -> Synthesize loop)
├── cli.py               # Interactive terminal CLI & --demo runner
├── streamlit_app.py     # Interactive Streamlit Web UI with live step trace & source cards
├── api.py               # FastAPI + Server-Sent Events (SSE) streaming backend
├── test_websearch.py    # Automated 3-stage test suite
├── requirements.txt     # Python dependencies
├── .env.example         # Environment variable template
└── README.md            # Custom documentation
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

### 2. Run Automated Tests
```bash
python test_websearch.py
```

### 3. Interfaces
- **CLI Demo**: `python cli.py --demo` (or interactive mode with `python cli.py`)
- **Streamlit UI**: `streamlit run streamlit_app.py`
- **FastAPI + SSE**: `uvicorn api:app --reload --port 8003` (`GET /health`, `POST /api/search`, `GET /api/search/stream?query=...`)
