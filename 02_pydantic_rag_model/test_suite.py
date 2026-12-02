#!/usr/bin/env python3
"""Comprehensive Automated Test Suite for Project 02: Pydantic RAG Model."""

from __future__ import annotations

import asyncio
import py_compile
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from core.agent import AgentDeps, research_agent
from core.indexer import (
    DEFAULT_CHROMA_DIR,
    DEFAULT_DATA_DIR,
    ChromaVectorStore,
    build_index,
    build_qdrant_index,
    load_index,
)
from core.models import Finding, ResearchReport
from core.tools import compact_context


def test_1_chroma_build_and_persistence() -> ChromaVectorStore:
    print("\n" + "=" * 65)
    print("TEST 1: Chroma DB Indexing & Persistence")
    print("=" * 65)

    store = build_index(DEFAULT_DATA_DIR, DEFAULT_CHROMA_DIR)
    print(f"✓ Built Chroma index. Total chunks in collection: {len(store)}")
    assert len(store) > 0, "Collection is empty after build_index!"

    reloaded = load_index(DEFAULT_CHROMA_DIR)
    print(f"✓ Reloaded Chroma index from disk. Total chunks: {len(reloaded)}")
    assert len(reloaded) == len(store), "Persisted count mismatch!"
    print("👉 TEST 1 PASSED: Chroma DB build and persistence work properly.")
    return reloaded


def test_2_chroma_similarity_search(store: ChromaVectorStore) -> None:
    print("\n" + "=" * 65)
    print("TEST 2: Chroma DB Semantic Similarity Search")
    print("=" * 65)

    query = "cognitive framework AGI grading policy"
    results = store.similarity_search(query, k=2)
    print(f"✓ Query '{query}' returned {len(results)} chunks:")
    assert len(results) > 0, "No chunks returned from similarity search!"

    for i, doc in enumerate(results, start=1):
        src = doc.metadata.get("source", "unknown")
        pg = doc.metadata.get("page", "?")
        snippet = doc.page_content[:90].replace("\n", " ")
        print(f"   [{i}] (Source: {src}, Page: {pg}) -> \"{snippet}...\"")
        assert len(doc.page_content.strip()) > 0
        assert "source" in doc.metadata

    print("👉 TEST 2 PASSED: Chroma DB vector retrieval functions correctly.")


async def test_3_pydantic_ai_agent_with_chroma(store: ChromaVectorStore) -> None:
    print("\n" + "=" * 65)
    print("TEST 3: PydanticAI Agent with Chroma DB Integration")
    print("=" * 65)

    deps = AgentDeps(vectorstore=store, max_searches=3)
    user_prompt = "What is the grading policy in the handbook and the cognitive framework in sample.pdf?"

    print(f"Querying agent: '{user_prompt}'...")
    result = await research_agent.run(user_prompt, deps=deps)
    report: ResearchReport = result.data

    print("✓ Agent produced structured ResearchReport:")
    print(f"   • Topic: {report.topic}")
    print(f"   • Confidence: {report.confidence * 100:.1f}%")
    print(f"   • Summary: {report.summary[:120]}...")
    print(f"   • Key Findings Count: {len(report.key_findings)}")
    print(f"   • PDF Sources Used: {report.pdf_sources_used}")

    assert isinstance(report, ResearchReport), "Result is not a ResearchReport instance!"
    assert len(report.key_findings) > 0, "No key findings generated!"
    assert len(report.pdf_sources_used) > 0, "Agent did not cite PDF sources!"
    assert deps.search_count > 0, "Agent did not invoke tools!"

    print("👉 TEST 3 PASSED: PydanticAI Agent queried Chroma DB & generated validated output.")


def test_4_script_syntax_and_imports() -> None:
    print("\n" + "=" * 65)
    print("TEST 4: Script Validation & Syntax Checks")
    print("=" * 65)

    scripts = [
        "01_build_index.py",
        "02_cli_demo.py",
        "03_streamlit_app.py",
        "api.py",
        "core/models.py",
        "core/indexer.py",
        "core/tools.py",
        "core/agent.py",
    ]
    for s in scripts:
        full_path = HERE / s
        py_compile.compile(str(full_path), doraise=True)
        print(f"✓ Syntax check passed: {s}")

    print("👉 TEST 4 PASSED: All scripts compiled with 0 syntax errors.")


def test_5_qdrant_compaction_and_validation() -> None:
    print("\n" + "=" * 65)
    print("TEST 5: Qdrant VectorStore, Context Compaction & Pydantic Validators")
    print("=" * 65)

    qstore = build_qdrant_index(qdrant_dir=None, use_sentence_transformer=False)
    assert len(qstore) > 0, "Qdrant index is empty!"
    hits = qstore.similarity_search("cognitive framework", k=2)
    assert len(hits) > 0, "Qdrant similarity search returned no results!"
    print(f"✓ Qdrant indexed {len(qstore)} chunks & retrieved {len(hits)} hits.")

    compacted = compact_context([{"text": "Hello world. " * 60, "page": 1}], text_key="text", max_total_chars=200)
    assert len(compacted[0]["text"]) <= 203, "Context compaction exceeded budget!"
    print(f"✓ Context compaction verified (compacted length: {len(compacted[0]['text'])} chars).")

    rep = ResearchReport(
        topic="Test",
        summary="Summary",
        key_findings=[Finding(claim="Fact 1", source="Page 1")],
        pdf_sources_used=["Page 1", "Page 1"],
        confidence=85.0,
    )
    assert rep.confidence == 0.85, "Confidence normalization failed!"
    assert rep.pdf_sources_used == ["Page 1"], "Source deduplication failed!"
    print("👉 TEST 5 PASSED: Qdrant, Context Compaction & Pydantic Validation verified.")


async def main() -> None:
    print("=" * 68)
    print("🧪 STARTING TEST SUITE: 02_pydantic_rag_model")
    print("=" * 68)

    store = test_1_chroma_build_and_persistence()
    test_2_chroma_similarity_search(store)
    await test_3_pydantic_ai_agent_with_chroma(store)
    test_4_script_syntax_and_imports()
    test_5_qdrant_compaction_and_validation()

    print("\n" + "=" * 68)
    print("🎉 ALL PYDANTIC RAG MODEL TESTS PASSED WITH 0 ERRORS!")
    print("=" * 68 + "\n")


if __name__ == "__main__":
    asyncio.run(main())

