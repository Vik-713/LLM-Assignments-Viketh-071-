"""Viketh (071) | Streamlit Web UI for Project 04: LangGraph Conversational Chat Studio.

Dedicated multi-turn chatting Web UI powered by LangGraph `StateGraph` + `MemorySaver`
(NOT for News API). Features multi-thread session management, persona switching,
live LangGraph node execution path inspection, and persistent session memory notes.

Run:
    streamlit run streamlit_app.py
"""

from __future__ import annotations

import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import streamlit as st
from graph_chat import PERSONAS, chat_turn, get_session_state

st.set_page_config(
    page_title="Viketh | LangGraph Chat Studio",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .chat-title {
        font-size: 2.2rem;
        font-weight: 800;
        background: linear-gradient(135deg, #6366f1 0%, #ec4899 50%, #10b981 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.1rem;
    }
    .trace-pill {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 999px;
        background: rgba(99, 102, 241, 0.16);
        border: 1px solid rgba(99, 102, 241, 0.4);
        font-family: monospace;
        font-size: 0.8rem;
        margin-right: 4px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if "threads" not in st.session_state:
    st.session_state.threads = ["session-main", "session-coding", "session-study"]
if "active_thread" not in st.session_state:
    st.session_state.active_thread = "session-main"
if "last_trace" not in st.session_state:
    st.session_state.last_trace = ["START", "router_node", "chat_agent_node", "END"]
if "last_intent" not in st.session_state:
    st.session_state.last_intent = "conversation"

with st.sidebar:
    st.header("💬 LangGraph Chat Threads")
    selected_thread = st.selectbox(
        "Active Thread (`thread_id`)",
        options=st.session_state.threads,
        index=st.session_state.threads.index(st.session_state.active_thread),
    )
    st.session_state.active_thread = selected_thread

    if st.button("➕ New Chat Thread", use_container_width=True):
        new_id = f"session-{uuid.uuid4().hex[:5]}"
        st.session_state.threads.append(new_id)
        st.session_state.active_thread = new_id
        st.rerun()

    st.markdown("---")
    st.subheader("🎭 Select Chat Persona")
    persona_labels = {f"{v['icon']} {v['name']}": k for k, v in PERSONAS.items()}
    chosen_persona_label = st.selectbox("Persona", options=list(persona_labels.keys()), index=0)
    active_persona_id = persona_labels[chosen_persona_label]
    active_persona = PERSONAS[active_persona_id]

    st.markdown("---")
    st.subheader("🧭 LangGraph State Inspector")
    state_snapshot = get_session_state(st.session_state.active_thread)
    st.caption(f"**Last Node Path:** `{' ➔ '.join(st.session_state.last_trace)}`")
    st.caption(f"**Detected Intent:** `{st.session_state.last_intent}`")

    st.markdown("**🧠 Extracted Session Memory Notes:**")
    if state_snapshot["memory_notes"]:
        for note in state_snapshot["memory_notes"]:
            st.markdown(f"- `{note}`")
    else:
        st.caption("*(Tell the chat your name, role, or what you're working on to see LangGraph state memory in action!)*")

st.markdown('<div class="chat-title">💬 LangGraph Conversational Chat Web UI — Viketh</div>', unsafe_allow_html=True)
st.caption(
    f"Built by Viketh • Stateful Multi-Turn Chatting powered by **LangGraph `StateGraph` + `MemorySaver`** • "
    f"Active Thread: `{st.session_state.active_thread}` • Persona: {active_persona['icon']} **{active_persona['name']}**"
)

# Quick starter prompt buttons
STARTERS = [
    "Hi! My name is Viketh and I'm building AI agents with LangGraph.",
    "Can you explain how LangGraph StateGraph and MemorySaver work together?",
    "Calculate (145 * 28) + sqrt(256) and explain the steps.",
    "What is my name and what project did I mention I'm working on?",
]
cols = st.columns(len(STARTERS))
clicked_starter = None
for idx, prompt_text in enumerate(STARTERS):
    with cols[idx]:
        short_label = prompt_text[:34] + ("..." if len(prompt_text) > 34 else "")
        if st.button(short_label, key=f"starter_{idx}", use_container_width=True):
            clicked_starter = prompt_text

# Render existing messages from LangGraph checkpointer state
current_state = get_session_state(st.session_state.active_thread)
for msg in current_state["messages"]:
    avatar = "👤" if msg["role"] == "user" else active_persona["icon"]
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])

user_input = st.chat_input(f"Message {active_persona['name']}...") or clicked_starter

if user_input:
    with st.chat_message("user", avatar="👤"):
        st.markdown(user_input)

    with st.chat_message("assistant", avatar=active_persona["icon"]):
        with st.spinner("LangGraph executing state nodes..."):
            res = chat_turn(
                user_message=user_input,
                session_id=st.session_state.active_thread,
                persona_id=active_persona_id,
            )
            st.session_state.last_trace = res["node_trace"]
            st.session_state.last_intent = res["detected_intent"]
            st.markdown(res["reply"])
            trace_str = " ➔ ".join(res["node_trace"])
            st.caption(f"🔗 **LangGraph Execution:** `{trace_str}` | Intent: `{res['detected_intent']}`")
    st.rerun()

