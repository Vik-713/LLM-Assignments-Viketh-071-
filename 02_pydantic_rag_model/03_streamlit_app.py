"""Viketh (071) | 03 — Interactive Streamlit App for the Pydantic AI RAG Model.

Run:
    streamlit run 03_streamlit_app.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import certifi

PROJECT_DIR = Path(__file__).resolve().parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

import streamlit as st
from core.agent import ResearchReport, run_research
from core.indexer import DEFAULT_CHROMA_DIR, DEFAULT_DATA_DIR, build_index, load_index
from core.tools import AgentDeps

st.set_page_config(
    page_title="Viketh | PydanticAI RAG Research Agent",
    page_icon="🔬",
    layout="wide",
)

st.markdown(
    """
    <style>
    .finding-box {
        background: rgba(30, 41, 59, 0.65);
        padding: 14px;
        border-radius: 8px;
        border-left: 4px solid #6366f1;
        margin-bottom: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🔬 Pydantic AI Hybrid RAG Model — Viketh")
st.caption("Built by Viketh • Typed Structured Outputs (`ResearchReport`, `Finding`) with Chroma DB Vector Store, Qdrant, and Live Web Search")

with st.sidebar:
    st.header("⚙️ RAG & Tool Settings")
    max_pdf = st.slider("Max PDF Chunks (Chroma DB)", min_value=1, max_value=8, value=4)
    max_web = st.slider("Max Web Results", min_value=1, max_value=8, value=4)
    max_chars = st.slider("Context Compaction Budget (chars)", min_value=400, max_value=3000, value=1200, step=200)

    st.markdown("---")
    st.subheader("📄 Upload Document to RAG Index")
    uploaded_file = st.file_uploader("Upload PDF / TXT / MD file", type=["pdf", "txt", "md"])
    if uploaded_file is not None:
        save_path = DEFAULT_DATA_DIR / uploaded_file.name
        save_path.write_bytes(uploaded_file.getbuffer())
        if st.button("Rebuild Chroma DB with Uploaded File", use_container_width=True):
            with st.spinner("Indexing uploaded document into Chroma DB..."):
                build_index(DEFAULT_DATA_DIR, DEFAULT_CHROMA_DIR)
                st.cache_resource.clear()
                st.success(f"Indexed {uploaded_file.name} into Chroma DB!")

    st.markdown("---")
    if st.button("🔄 Rebuild Default Chroma DB", use_container_width=True):
        with st.spinner("Rebuilding Chroma DB collection..."):
            build_index()
            st.cache_resource.clear()
            st.success("Chroma DB rebuilt!")


@st.cache_resource
def get_vectorstore():
    return load_index()


vectorstore = get_vectorstore()
st.sidebar.caption(f"📚 Active Chroma DB Chunks: **{vectorstore.count}**")

example_queries = [
    "What are the grading, attendance, and late submission policies in the handbook?",
    "What is the cognitive framework for defining and evaluating AGI in sample.pdf?",
    "How do hybrid RAG architectures combine vector search with Pydantic validation?",
]

selected_example = st.selectbox("Quick Examples:", [""] + example_queries)
user_query = st.text_input(
    "Enter your research topic or document question:",
    value=selected_example or example_queries[0],
)

if st.button("🚀 Run Pydantic RAG Agent", type="primary") and user_query.strip():
    deps = AgentDeps(
        vectorstore=vectorstore,
        max_pdf_results=max_pdf,
        max_web_results=max_web,
        max_context_chars=max_chars,
    )
    with st.spinner("Querying Chroma DB & Web and validating Pydantic ResearchReport..."):
        report: ResearchReport = run_research(user_query.strip(), deps=deps)

        st.markdown(f"### 📋 Research Report: {report.topic}")
        col1, col2, col3 = st.columns([3, 1, 1])
        with col1:
            st.info(f"**Executive Summary:**\n\n{report.summary}")
        with col2:
            st.metric("Confidence Score", f"{report.confidence * 100:.1f}%")
            st.metric("Key Findings", len(report.key_findings))
        with col3:
            st.metric("Tool Calls Used", f"{deps.search_count}/{deps.max_searches}")
            st.metric("Compacted Chars Saved", deps.compacted_chars_saved)

        st.markdown("#### 🔍 Substantiated Findings (`list[Finding]`)")
        for i, f in enumerate(report.key_findings, 1):
            st.markdown(
                f"""
                <div class="finding-box">
                    <strong>{i}. {f.claim}</strong><br>
                    <small style="opacity: 0.8;">↳ <em>Source Citation:</em> {f.source}</small>
                </div>
                """,
                unsafe_allow_html=True,
            )

        tab1, tab2, tab3, tab4 = st.tabs(
            ["📄 Local RAG Sources", "🌐 Web Sources", "❓ Open Questions", "📦 Raw Pydantic JSON"]
        )
        with tab1:
            if report.pdf_sources_used:
                for src in report.pdf_sources_used:
                    st.write(f"- `{src}`")
            else:
                st.write("No local PDF sources required.")
        with tab2:
            if report.web_sources_used:
                for src in report.web_sources_used:
                    st.write(f"- {src}")
            else:
                st.write("No external web sources required.")
        with tab3:
            if report.open_questions:
                for q in report.open_questions:
                    st.write(f"- {q}")
            else:
                st.write("All aspects of the query were addressed.")
        with tab4:
            st.json(report.model_dump())

