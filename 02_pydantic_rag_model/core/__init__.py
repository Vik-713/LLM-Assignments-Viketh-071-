"""Core package for the Pydantic AI + ChromaDB/Qdrant RAG Research Agent."""

from .models import Finding, ResearchReport
from .indexer import (
    ChromaVectorStore,
    QdrantVectorStore,
    build_index,
    build_qdrant_index,
    load_index,
    load_qdrant_index,
    DEFAULT_CHROMA_DIR,
    DEFAULT_DATA_DIR,
)
from .tools import AgentDeps, compact_context, compact_text, search_pdf, search_web
from .agent import create_research_agent, research_agent, run_research, run_research_async

__all__ = [
    "AgentDeps",
    "ChromaVectorStore",
    "DEFAULT_CHROMA_DIR",
    "DEFAULT_DATA_DIR",
    "Finding",
    "QdrantVectorStore",
    "ResearchReport",
    "build_index",
    "build_qdrant_index",
    "compact_context",
    "compact_text",
    "create_research_agent",
    "load_index",
    "load_qdrant_index",
    "research_agent",
    "run_research",
    "run_research_async",
    "search_pdf",
    "search_web",
]

