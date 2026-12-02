#!/usr/bin/env python3
"""Viketh (071) | Automated Test Suite for Project 03: LangChain Web Search Agent."""

from __future__ import annotations

import py_compile
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from agent import SynthesizedWebReport, run_websearch
from tools import SourceTracker, read_webpage, set_active_tracker, web_search, wikipedia_search


def test_1_langchain_tools_and_tracker() -> None:
    print("\n" + "=" * 65)
    print("TEST 1: LangChain @tool Bindings & SourceTracker")
    print("=" * 65)

    tracker = SourceTracker(max_search_calls=2, max_read_calls=1)
    set_active_tracker(tracker)

    res_web = web_search.invoke({"query": "Python programming language"})
    assert len(res_web) > 20, "web_search returned empty result!"
    assert len(tracker.sources) > 0, "SourceTracker did not record web_search sources!"
    print(f"✓ LangChain `web_search` tool recorded {len(tracker.sources)} sources.")

    res_wiki = wikipedia_search.invoke({"query": "Artificial intelligence"})
    assert len(res_wiki) > 20, "wikipedia_search returned empty result!"
    print("✓ LangChain `wikipedia_search` tool executed successfully.")

    # Test budget enforcement (search_calls is now 2/2)
    res_budget = web_search.invoke({"query": "Extra query beyond budget"})
    assert "budget reached" in res_budget.lower()
    print("✓ Tool call budget enforcement verified (2/2 search calls).")
    set_active_tracker(None)


def test_2_end_to_end_agent_synthesis() -> None:
    print("\n" + "=" * 65)
    print("TEST 2: End-to-End LangChain Web Search Agent Synthesis")
    print("=" * 65)

    query = "What is Retrieval-Augmented Generation (RAG) in AI?"
    report = run_websearch(query)

    assert isinstance(report, SynthesizedWebReport)
    assert report.generated_by == "Viketh"
    assert len(report.answer.strip()) > 40
    assert len(report.citations) > 0
    assert report.search_calls_used >= 1

    print(f"✓ Query: {report.query}")
    print(f"✓ Search calls: {report.search_calls_used}, Read calls: {report.read_calls_used}")
    print(f"✓ Citations count: {len(report.citations)}")
    print(f"✓ Answer preview: {report.answer[:140].replace(chr(10), ' ')}...")


def test_3_syntax_verification() -> None:
    print("\n" + "=" * 65)
    print("TEST 3: Syntax & Compilation Verification")
    print("=" * 65)
    for fname in ("tools.py", "agent.py", "cli.py", "streamlit_app.py", "api.py"):
        py_compile.compile(str(HERE / fname), doraise=True)
        print(f"✓ Compiled cleanly: {fname}")


def main() -> None:
    print("=" * 68)
    print("🧪 STARTING TEST SUITE: 03_langchain_websearch")
    print("=" * 68)
    test_1_langchain_tools_and_tracker()
    test_2_end_to_end_agent_synthesis()
    test_3_syntax_verification()
    print("\n" + "=" * 68)
    print("🎉 ALL LANGCHAIN WEBSEARCH TESTS PASSED WITH 0 ERRORS!")
    print("=" * 68 + "\n")


if __name__ == "__main__":
    main()

