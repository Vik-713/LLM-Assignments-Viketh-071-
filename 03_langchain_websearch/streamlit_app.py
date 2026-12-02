"""Viketh (071) | Streamlit Web UI for Project 03: LangChain Web Search Agent.

Run:
    streamlit run streamlit_app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import streamlit as st
from agent import LangChainWebSearchAgent, SynthesizedWebReport

st.set_page_config(
    page_title="Viketh | LangChain Web Search Studio",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .web-header {
        font-size: 2.2rem;
        font-weight: 800;
        background: linear-gradient(135deg, #0ea5e9 0%, #6366f1 50%, #10b981 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
    }
    .source-card {
        background: rgba(15, 23, 42, 0.65);
        border: 1px solid rgba(148, 163, 184, 0.2);
        border-left: 4px solid #0ea5e9;
        border-radius: 8px;
        padding: 12px;
        margin-bottom: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("⚙️ LangChain Tool Budgets")
    max_searches = st.slider("Max Search Tool Calls", min_value=1, max_value=5, value=3)
    max_reads = st.slider("Max Webpage Read Calls", min_value=0, max_value=4, value=2)

    st.markdown("---")
    st.markdown("### 🛠️ Bound LangChain Tools")
    st.markdown("- `web_search` (DuckDuckGo)\n- `wikipedia_search` (MediaWiki API)\n- `read_webpage` (HTTPX Scraper)")

    if "search_history" not in st.session_state:
        st.session_state.search_history = []

    if st.button("🧹 Clear Search History", use_container_width=True):
        st.session_state.search_history = []
        st.rerun()

st.markdown('<div class="web-header">🌐 LangChain Web Search Agent — Viketh</div>', unsafe_allow_html=True)
st.caption("Built by Viketh • Iterative Search ➔ Read ➔ Synthesize workflow powered by LangChain `@tool` bindings, DuckDuckGo, Wikipedia, and inline citations.")

SAMPLE_QUERIES = [
    "What are the key differences between LangChain and LangGraph for building AI agents?",
    "Latest developments in Retrieval-Augmented Generation (RAG) architectures",
    "How does Python asyncio event loop scheduling work under the hood?",
]

chosen = st.selectbox("Try an Example Query:", ["(Custom Query)"] + SAMPLE_QUERIES)
query_text = st.text_input(
    "Enter your web research query:",
    value="" if chosen == "(Custom Query)" else chosen,
    placeholder="Ask anything requiring live web search & citations...",
)

if st.button("🔍 Search & Synthesize", type="primary") and query_text.strip():
    agent = LangChainWebSearchAgent(max_search_calls=max_searches, max_read_calls=max_reads)
    status_box = st.status("Running LangChain Web Search Agent...", expanded=True)

    def _on_step(evt: dict):
        status_box.write(f"**[{evt['stage'].upper()}]** {evt['message']} *(search={evt['search_calls']}, read={evt['read_calls']})*")

    report: SynthesizedWebReport = agent.run(query_text.strip(), on_progress=_on_step)
    status_box.update(label="Web Search & Synthesis Complete!", state="complete", expanded=False)
    st.session_state.search_history.insert(0, report)

if st.session_state.search_history:
    latest: SynthesizedWebReport = st.session_state.search_history[0]

    m1, m2, m3 = st.columns(3)
    m1.metric("Search Calls Used", f"{latest.search_calls_used}/{max_searches}")
    m2.metric("Webpages Read", f"{latest.read_calls_used}/{max_reads}")
    m3.metric("Verified Citations", len(latest.citations))

    col_ans, col_src = st.columns([2, 1])
    with col_ans:
        st.subheader("📝 Synthesized Cited Answer")
        st.markdown(latest.answer)

    with col_src:
        st.subheader("🔗 Discovered Sources")
        for c in latest.citations:
            st.markdown(
                f"""
                <div class="source-card">
                    <strong>[{c.id}] {c.title}</strong> <small>({c.engine})</small><br>
                    <a href="{c.url}" target="_blank" style="font-size: 0.85rem;">{c.url[:55]}...</a>
                    <p style="font-size: 0.85rem; margin-top: 6px; opacity: 0.85;">{c.snippet[:160]}...</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

