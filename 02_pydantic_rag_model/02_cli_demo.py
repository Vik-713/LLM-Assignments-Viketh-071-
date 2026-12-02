#!/usr/bin/env python3
"""Viketh (071) | 02 — Interactive CLI Demo for the Pydantic AI RAG Research Agent.

Run:
    python 02_cli_demo.py "What are the grading and late submission policies?"
    python 02_cli_demo.py  (interactive mode)
"""

from __future__ import annotations

AUTHOR = "Viketh"

import os
import sys
from pathlib import Path

import certifi

PROJECT_DIR = Path(__file__).resolve().parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

from core.agent import ResearchReport, run_research
from core.indexer import load_index
from core.tools import AgentDeps


def print_report(report: ResearchReport) -> None:
    print("\n" + "=" * 75)
    print(f"📊 PYDANTIC RAG RESEARCH REPORT: {report.topic}")
    print(f"Confidence: {report.confidence * 100:.1f}% | Author: {report.author}")
    print("=" * 75)

    print("\n📌 EXECUTIVE SUMMARY:")
    print(f"  {report.summary}\n")

    print("🔍 KEY FINDINGS:")
    for i, finding in enumerate(report.key_findings, 1):
        print(f"  {i}. {finding.claim}")
        print(f"     ↳ Citation: {finding.source}")

    if report.pdf_sources_used:
        print("\n📄 LOCAL RAG SOURCES USED:")
        for src in report.pdf_sources_used:
            print(f"  • {src}")

    if report.web_sources_used:
        print("\n🌐 WEB SOURCES USED:")
        for src in report.web_sources_used:
            print(f"  • {src}")

    if report.open_questions:
        print("\n❓ OPEN QUESTIONS:")
        for q in report.open_questions:
            print(f"  • {q}")
    print("=" * 75 + "\n")


def main() -> None:
    print("=" * 75)
    print(f"02 — PYDANTIC AI RAG AGENT CLI ({AUTHOR}) [Chroma DB + Qdrant + Live Web]")
    print("=" * 75)

    vectorstore = load_index()
    print(f"Chroma DB Ready with {vectorstore.count} indexed document chunks.\n")

    cli_query = " ".join(sys.argv[1:]).strip()
    if cli_query:
        deps = AgentDeps(vectorstore=vectorstore, max_pdf_results=4, max_web_results=4)
        print(f"Executing query: '{cli_query}'...")
        report = run_research(cli_query, deps=deps)
        print_report(report)
        return

    print("Entering interactive mode. Type your query (or 'exit' to quit):")
    print("Examples:")
    print("  1. What are the grading and late submission policies in the handbook?")
    print("  2. What is the cognitive framework for AGI discussed in sample.pdf?")
    print("-" * 75)

    while True:
        try:
            query = input("\nResearch Query > ").strip()
            if not query or query.lower() in ("exit", "quit", "q"):
                print("Goodbye!")
                break
            deps = AgentDeps(vectorstore=vectorstore, max_pdf_results=4, max_web_results=4)
            print(f"\n[Agent working on: '{query}'...]")
            report = run_research(query, deps=deps)
            print_report(report)
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye!")
            break


if __name__ == "__main__":
    main()

