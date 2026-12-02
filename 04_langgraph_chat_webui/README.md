# LangGraph Conversational Chat Web UI (Viketh's Build)

> **Author:** Viketh (`071`)  
> **Project:** `04_langgraph_chat_webui` — Stateful Multi-Turn Chat Studio with `StateGraph` + `MemorySaver`

A stateful multi-turn **Conversational Chat Web UI** customized by **Viketh** and built with **LangGraph (`StateGraph` + `MemorySaver`)**, **LangChain Core**, **Streamlit**, and **FastAPI**. Supports isolated session threads (`thread_id`), automatic user memory extraction (`memory_notes`), live graph node execution tracing, and conditional utility tool routing (`calculator` & `quick_web_lookup`).

---

## Viketh's Customizations

- **Author Attribution & Metadata**:
  - Added Viketh (`071`) headers and `AUTHOR = "Viketh"` at the top of [`graph_chat.py`](./graph_chat.py), [`cli_chat.py`](./cli_chat.py), [`streamlit_app.py`](./streamlit_app.py), [`web_server.py`](./web_server.py), and [`test_langgraph_chat.py`](./test_langgraph_chat.py).
  - Included `"author": "Viketh"` in `chat_turn()`, `get_session_state()`, and FastAPI `/health`.
- **Custom Persona — `viketh_mentor`**:
  - Added `"viketh_mentor"` (**⚡ Viketh's AI Lab Partner**) to `PERSONAS` in [`graph_chat.py`](./graph_chat.py) and to the persona dropdown in [`web_server.py`](./web_server.py) and [`streamlit_app.py`](./streamlit_app.py).
- **Personalized Prompts & Tests**:
  - Updated starter prompts, CLI demo turns, and automated memory tests to run with Viketh's profile and verify the `viketh_mentor` persona end-to-end.

---

## Architecture

```text
User Message (Streamlit Chat UI / FastAPI HTML Web UI / CLI)
        │
        ▼  config={"configurable": {"thread_id": session_id}}
┌─────────────────────────────────────────────────────────────────┐
│               LangGraph StateGraph (graph_chat.py)              │
│               Checkpointer: MemorySaver()                       │
│                                                                 │
│   [START]                                                       │
│      │                                                          │
│      ▼                                                          │
│   ┌──────────────────────┐                                      │
│   │     router_node      │  • Extracts user facts -> memory_notes│
│   └──────────┬───────────┘  • Classifies intent (code/math/chat)│
│              │                                                  │
│              ▼                                                  │
│   ┌──────────────────────┐         tool_calls?                  │
│   │   chat_agent_node    │───────────────────────┐              │
│   └──────────┬───────────┘                       │ Yes          │
│              │ No                                ▼              │
│              ▼                        ┌──────────────────────┐  │
│            [END]                      │      tools_node      │  │
│                                       │ • calculator (AST)   │  │
│                                       │ • quick_web_lookup   │  │
│                                       └──────────┬───────────┘  │
│                                                  │              │
│                                                  └──────────────┘
│                                            (loops back to agent)│
└─────────────────────────────────────────────────────────────────┘
```

---

## Project Structure

```text
04_langgraph_chat_webui/
├── graph_chat.py            # LangGraph StateGraph, MemorySaver, nodes, 5 personas & tools
├── streamlit_app.py         # Streamlit Chat Web UI (threads, personas, state inspector)
├── web_server.py            # Standalone FastAPI + HTML/CSS/JS Browser Chat Web UI (:8004)
├── cli_chat.py              # Terminal chat CLI & multi-turn --demo runner
├── test_langgraph_chat.py   # Automated 4-stage test suite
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

### 2. Run Automated Tests
```bash
python test_langgraph_chat.py
```

### 3. Interfaces
- **Streamlit Chat Studio**: `streamlit run streamlit_app.py`
- **FastAPI Browser Web UI**: `python web_server.py` (open `http://127.0.0.1:8004`)
- **Terminal CLI Demo**: `python cli_chat.py --demo` (or `python cli_chat.py` for interactive chat)
