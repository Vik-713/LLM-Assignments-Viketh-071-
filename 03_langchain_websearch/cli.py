#!/usr/bin/env python3
"""Viketh (071) | Interactive CLI & Demo for Project 03: LangChain Web Search Agent.

Usage:
    python cli.py "Latest advancements in Retrieval Augmented Generation"
    python cli.py --demo
    python cli.py
"""

from __future__ import annotations

AUTHOR = "Viketh"

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from agent import SynthesizedWebReport, run_websearch


def display_report(report: SynthesizedWebReport) -> None:
    print("\n" + "=" * 76)
    print(f"🌐 LANGCHAIN WEB SEARCH REPORT: {report.query}")
    print(
        f"Author: {report.generated_by} | Search Calls: {report.search_calls_used} "
        f"| Read Calls: {report.read_calls_used} | Sources: {len(report.citations)}"
    )
    print("=" * 76)

    print("\n📡 EXECUTION TRACE:")
    for ev in report.events:
        print(f"  • [{ev['stage'].upper():<10}] {ev['message']}")

    print("\n📝 SYNTHESIZED ANSWER:")
    print("-" * 76)
    print(report.answer)
    print("-" * 76)

    if report.citations:
        print("\n🔗 VERIFIED CITATIONS:")
        for c in report.citations:
            print(f"  [{c.id}] {c.title} ({c.engine})")
            print(f"      URL: {c.url}")
    print("=" * 76 + "\n")


def main() -> None:
    args = sys.argv[1:]
    if args:
        if args[0] in ("--demo", "-d"):
            q = "How do LangChain web search agents combine tool calling with source citations?"
        else:
            q = " ".join(args)
        report = run_websearch(q)
        display_report(report)
        return

    print("=" * 76)
    print(f"🌐 LANGCHAIN WEB SEARCH AGENT ({AUTHOR}) — INTERACTIVE CLI")
    print("=" * 76)
    print("Type any question to search the live web (or 'exit' to quit).\n")

    while True:
        try:
            q = input("Web Search Query > ").strip()
            if not q or q.lower() in ("exit", "quit", "q"):
                print("Goodbye!")
                break
            report = run_websearch(q)
            display_report(report)
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye!")
            break


if __name__ == "__main__":
    main()

