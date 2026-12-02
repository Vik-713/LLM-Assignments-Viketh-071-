#!/usr/bin/env python3
"""Viketh (071) | 01 — Build Vector Index in Chroma DB from PDF & Document collection.

Run:
    python 01_build_index.py
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from core.indexer import DEFAULT_CHROMA_DIR, DEFAULT_DATA_DIR, build_index


def main() -> None:
    print("=" * 70)
    print("01 — BUILDING CHROMA DB VECTOR INDEX FOR PYDANTIC RAG AGENT")
    print("=" * 70)
    print(f"Data Directory  : {DEFAULT_DATA_DIR}")
    print(f"Chroma DB Path  : {DEFAULT_CHROMA_DIR}\n")

    vectorstore = build_index(DEFAULT_DATA_DIR, DEFAULT_CHROMA_DIR)

    print("\nChroma DB index construction completed!")
    print(f"Total documents/chunks in Chroma: {vectorstore.count}")

    sample_results = vectorstore.similarity_search("cognitive framework grading policy", k=2)
    if sample_results:
        print("\n--- Sample Chroma DB Retrieved Chunks ---")
        for idx, sample in enumerate(sample_results, 1):
            print(f"[{idx}] Source: {sample.metadata.get('source', 'unknown')} (Page: {sample.metadata.get('page', '?')})")
            print(f"    Snippet: {sample.page_content[:160].replace(chr(10), ' ')}...")

    print("\n" + "=" * 70)
    print("Next step: Run `python 02_cli_demo.py` or `streamlit run 03_streamlit_app.py`")
    print("=" * 70)


if __name__ == "__main__":
    main()

