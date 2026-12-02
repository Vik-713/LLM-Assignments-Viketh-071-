# LLM Assignments — Viketh (071)

> **Author:** Viketh (`071`)  
> **Repository:** [`LLM-Assignments-Viketh-071-`](https://github.com/Vik-713/LLM-Assignments-Viketh-071-.git)

A collection of four hands-on LLM engineering projects built and customized by **Viketh**, spanning offline prompt optimization, typed hybrid RAG, autonomous LangChain web search, and stateful multi-turn LangGraph conversational UIs.

---

## Projects Overview

| # | Folder | Focus | Core Stack | Docs |
| :--- | :--- | :--- | :--- | :--- |
| **01** | [`01_Prompt-Reducer`](./01_Prompt-Reducer) | Offline Chrome Extension for prompt compression & typo repair | Manifest V3, Vanilla JS, HTML/CSS | [README](./01_Prompt-Reducer/README.md) |
| **02** | [`02_pydantic_rag_model`](./02_pydantic_rag_model) | Typed Hybrid RAG + Web Research Agent | Pydantic AI, Pydantic v2, ChromaDB, Qdrant, FastAPI, Streamlit | [README](./02_pydantic_rag_model/README.md) |
| **03** | [`03_langchain_websearch`](./03_langchain_websearch) | Iterative Search → Read → Synthesize Agent with citations | LangChain `@tool`, DuckDuckGo, Wikipedia, FastAPI SSE, Streamlit | [README](./03_langchain_websearch/README.md) |
| **04** | [`04_langgraph_chat_webui`](./04_langgraph_chat_webui) | Stateful multi-turn chat Web UI with memory & tool routing | LangGraph `StateGraph`, `MemorySaver`, FastAPI HTML UI, Streamlit | [README](./04_langgraph_chat_webui/README.md) |

---

## Quick Verification Commands

```bash
# 01 — Prompt Reducer (Node sanity check)
node -e "const r = require('./01_Prompt-Reducer/reducer.js'); console.log(r.reduce('can u pls help me optmize my langchian propmt', 'concise'))"

# 02 — Pydantic RAG Model
python3 02_pydantic_rag_model/test_suite.py

# 03 — LangChain Web Search Agent
python3 03_langchain_websearch/test_websearch.py

# 04 — LangGraph Chat Web UI
python3 04_langgraph_chat_webui/test_langgraph_chat.py
```
