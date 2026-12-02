"""Viketh (071) | FastAPI Server for Project 02: Pydantic AI RAG Model.

Run:
    uvicorn api:app --reload --port 8002
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import certifi

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

os.environ.setdefault("SSL_CERT_FILE", certifi.where())
os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from core.agent import research_agent
from core.indexer import build_index, build_qdrant_index, load_index, load_qdrant_index
from core.models import ResearchReport
from core.tools import AgentDeps

app = FastAPI(
    title="Pydantic AI RAG Model API — Viketh",
    description="Typed Hybrid RAG Agent by Viketh using Pydantic AI, Chroma DB, Qdrant, Sentence Transformers, and Context Compaction.",
    version="1.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ResearchRequest(BaseModel):
    query: str = Field(..., min_length=2, description="Research topic or question.")
    backend: str = Field(default="chroma", description="Vector store backend: 'chroma' or 'qdrant'.")
    max_searches: int = Field(default=3, ge=1, le=6, description="Tool call budget.")
    max_pdf_results: int = Field(default=4, ge=1, le=10, description="Max chunks per PDF search.")
    max_web_results: int = Field(default=4, ge=1, le=10, description="Max snippets per web search.")
    max_context_chars: int = Field(default=1200, ge=200, le=5000, description="Context compaction character budget.")


class ResearchResponse(BaseModel):
    report: ResearchReport
    backend_used: str
    tool_calls_used: int
    tool_budget: int
    compacted_chars_saved: int


@app.get("/health")
async def health_check():
    chroma_store = load_index()
    qdrant_store = load_qdrant_index(qdrant_dir=None, use_sentence_transformer=False)
    return {
        "status": "ok",
        "author": "Viketh",
        "agent": "Pydantic AI RAG Research Agent",
        "chroma_chunks": chroma_store.count,
        "qdrant_chunks": qdrant_store.count,
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY")),
    }


@app.post("/index/build")
async def rebuild_indexes():
    chroma_store = build_index()
    qdrant_store = build_qdrant_index(qdrant_dir=None, use_sentence_transformer=False)
    return {
        "status": "indexed",
        "chroma_chunks": chroma_store.count,
        "qdrant_chunks": qdrant_store.count,
    }


@app.post("/research", response_model=ResearchResponse)
async def execute_research(req: ResearchRequest):
    try:
        if req.backend.lower() == "qdrant":
            store = load_qdrant_index(qdrant_dir=None, use_sentence_transformer=False)
            backend_name = "qdrant"
        else:
            store = load_index()
            backend_name = "chromadb"

        deps = AgentDeps(
            vectorstore=store,
            max_pdf_results=req.max_pdf_results,
            max_web_results=req.max_web_results,
            max_searches=req.max_searches,
            max_context_chars=req.max_context_chars,
        )
        result = await research_agent.run(f"Research topic: {req.query}", deps=deps)
        report: ResearchReport = getattr(result, "output", getattr(result, "data", None))
        report.topic = req.query

        return ResearchResponse(
            report=report,
            backend_used=backend_name,
            tool_calls_used=deps.search_count,
            tool_budget=deps.max_searches,
            compacted_chars_saved=deps.compacted_chars_saved,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

