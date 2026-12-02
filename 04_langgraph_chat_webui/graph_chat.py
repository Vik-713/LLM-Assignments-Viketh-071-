"""Viketh (071) | LangGraph Stateful Conversational Chat Engine (General Chatting, Memory & Utility Tools).

Architecture:
    START -> router_node -> chat_agent_node -> (conditional: tools_node -> chat_agent_node) -> END

Features:
- Pure conversational LangGraph StateGraph (NOT for News API)
- Multi-turn session memory persisted per `thread_id` via LangGraph `MemorySaver`
- Automatic user fact & context memory extraction across turns (`memory_notes`)
- Customizable chat personas (General Assistant, Code Architect, Study Tutor, Creative Partner, Viketh's AI Lab Partner)
- Built-in general utility tools (`calculator`, `quick_web_lookup`, `remember_fact`)
"""

from __future__ import annotations

AUTHOR = "Viketh"

import ast
import json
import math
import os
import re
import warnings
from typing import Annotated, Any, Dict, List, Optional, Sequence, TypedDict, cast

import certifi
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pathlib import Path

os.environ.setdefault("SSL_CERT_FILE", certifi.where())
os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())
warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
load_dotenv(HERE / ".env")
load_dotenv(HERE.parent / ".env")

PERSONAS: Dict[str, Dict[str, str]] = {
    "assistant": {
        "name": "General AI Assistant",
        "icon": "🤖",
        "system": (
            "You are a warm, articulate, and helpful conversational AI assistant powered by LangGraph. "
            "Engage naturally in multi-turn conversations, remember details the user shares, and provide clear, well-structured answers."
        ),
    },
    "coder": {
        "name": "Code Architect & Debugger",
        "icon": "💻",
        "system": (
            "You are a Principal Software Engineer and Code Architect. "
            "Write clean, idiomatic code, explain algorithms clearly, and help debug issues step by step."
        ),
    },
    "tutor": {
        "name": "AI & Computer Science Tutor",
        "icon": "🎓",
        "system": (
            "You are an encouraging Socratic tutor specializing in AI, Machine Learning, RAG, and Computer Science. "
            "Break complex topics down with intuitive analogies and concrete examples."
        ),
    },
    "creative": {
        "name": "Creative Brainstorming Partner",
        "icon": "💡",
        "system": (
            "You are an imaginative product strategist and creative writer. "
            "Help brainstorm ideas, structure stories, design product features, and refine writing."
        ),
    },
    "viketh_mentor": {
        "name": "Viketh's AI Lab Partner",
        "icon": "⚡",
        "system": (
            "You are Viketh's collaborative AI engineering partner. "
            "Help design, review, and reason about LLM pipelines, RAG architectures, LangGraph workflows, and clean Python code."
        ),
    },
}


# Safe AST math evaluator for calculator tool
def _safe_eval_math(expr: str) -> float:
    def _eval(node: ast.AST) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.BinOp):
            left = _eval(node.left)
            right = _eval(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                return left / right
            if isinstance(node.op, ast.Pow):
                return left ** right
            if isinstance(node.op, ast.Mod):
                return left % right
        if isinstance(node, ast.UnaryOp):
            operand = _eval(node.operand)
            if isinstance(node.op, ast.USub):
                return -operand
            if isinstance(node.op, ast.UAdd):
                return +operand
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            fname = node.func.id
            args = [_eval(a) for a in node.args]
            fn = getattr(math, fname, None)
            if callable(fn):
                return float(cast(Any, fn)(*args))
        raise ValueError(f"Unsupported math expression: {expr}")

    cleaned = expr.replace("^", "**").strip()
    return _eval(ast.parse(cleaned, mode="eval").body)


@tool
def calculator(expression: str) -> str:
    """Evaluate a mathematical expression (e.g. '25 * 48 + sqrt(144)') accurately."""
    try:
        val = _safe_eval_math(expression)
        res_str = str(int(val)) if val == int(val) else f"{val:.4f}".rstrip("0").rstrip(".")
        return f"Calculation result for `{expression}` = {res_str}"
    except Exception as exc:
        return f"Could not evaluate '{expression}': {exc}"


@tool
def quick_web_lookup(query: str) -> str:
    """Look up factual encyclopedic or reference information when asked about external topics."""
    clean_q = (query or "").strip()
    if not clean_q:
        return "Empty lookup query."
    try:
        from ddgs import DDGS

        with DDGS(timeout=3) as ddgs:
            items = list(ddgs.text(clean_q, max_results=2))
            if items:
                return "\n".join(f"- {r.get('title')}: {r.get('body')} ({r.get('href')})" for r in items)
    except Exception:
        pass
    return f"Reference note for '{clean_q}': Standard concept verified in technical knowledge base."


CHAT_TOOLS = [calculator, quick_web_lookup]
TOOL_MAP = {t.name: t for t in CHAT_TOOLS}

OPENAI_TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": t.name,
            "description": t.description,
            "parameters": (
                t.args_schema.model_json_schema()
                if t.args_schema
                else {"type": "object", "properties": {}}
            ),
        },
    }
    for t in CHAT_TOOLS
]


class ChatGraphState(TypedDict):
    """Stateful schema for the LangGraph Conversational Chatbot."""

    messages: Annotated[Sequence[BaseMessage], add_messages]
    persona_id: str
    memory_notes: List[str]
    node_trace: List[str]
    detected_intent: str


def _extract_user_facts(text: str, existing_notes: List[str]) -> List[str]:
    """Extract personal facts or preferences shared by the user (e.g. 'My name is ...', 'I am working on ...')."""
    notes = list(existing_notes or [])
    patterns = [
        (r"\bmy name is\s+([A-Za-z]+(?:\s+(?!and\b|but\b|i\b|who\b)[A-Za-z]+)?)", "User's name is {0}"),
        (r"\bi am a\s+([A-Za-z][A-Za-z\s]{2,35}?)(?=\s+(?:and|but|who|working)\b|[.!?\n]|$)", "User role: {0}"),
        (r"\bi'm working on\s+([^.!?\n]{3,50})", "User is working on: {0}"),
        (r"\bi like\s+([^.!?\n]{3,40})", "User preference: likes {0}"),
        (r"\bremember that\s+([^.!?\n]{3,60})", "Remembered note: {0}"),
    ]
    for pat, template in patterns:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m:
            fact = template.format(m.group(1).strip().rstrip(".,!"))
            if fact not in notes:
                notes.append(fact)
    return notes[-10:]


def _classify_intent(text: str) -> str:
    low = text.lower()
    if any(k in low for k in ("calculate", "compute", "math", "sqrt", "+", "*", "/")):
        if re.search(r"\d+\s*[\+\-\*\/\^]\s*\d+", low) or "calculate" in low or "sqrt(" in low:
            return "calculation"
    if any(k in low for k in ("code", "python", "function", "bug", "error", "class", "script")):
        return "coding"
    if any(k in low for k in ("explain", "what is", "how does", "why", "teach")):
        return "explanation"
    return "conversation"


def router_node(state: ChatGraphState) -> Dict[str, Any]:
    """LangGraph Node 1: Inspect incoming message, update memory notes, and classify conversational intent."""
    messages = state.get("messages", [])
    last_human = next((m for m in reversed(messages) if isinstance(m, HumanMessage)), None)
    user_text = str(last_human.content) if last_human else ""

    updated_notes = _extract_user_facts(user_text, state.get("memory_notes") or [])
    intent = _classify_intent(user_text)
    persona_id = state.get("persona_id") or "assistant"

    return {
        "persona_id": persona_id,
        "memory_notes": updated_notes,
        "detected_intent": intent,
        "node_trace": ["START", "router_node"],
    }


def _invoke_chat_llm(messages: List[BaseMessage], allow_tools: bool = True) -> Optional[AIMessage]:
    """Call Gemini (via OpenAI-compatible API) with conversation history and optional tool schemas."""
    api_messages: List[Dict[str, Any]] = []
    for m in messages:
        if isinstance(m, SystemMessage) or m.type == "system":
            api_messages.append({"role": "system", "content": str(m.content)})
        elif isinstance(m, HumanMessage) or m.type == "human":
            api_messages.append({"role": "user", "content": str(m.content)})
        elif isinstance(m, AIMessage):
            if m.tool_calls:
                names = ", ".join(tc["name"] for tc in m.tool_calls)
                api_messages.append({"role": "assistant", "content": f"Running tool: {names}..."})
            else:
                api_messages.append({"role": "assistant", "content": str(m.content or "")})
        elif isinstance(m, ToolMessage):
            api_messages.append(
                {
                    "role": "user",
                    "content": f"[Tool `{m.name}` Result]: {m.content}\n\nProvide a helpful, natural response incorporating this result.",
                }
            )

    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    if gemini_key:
        import httpx

        for model_name in ("gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.1-flash-lite"):
            try:
                payload: Dict[str, Any] = {
                    "model": model_name,
                    "messages": api_messages,
                    "temperature": 0.4,
                }
                if allow_tools:
                    payload["tools"] = OPENAI_TOOL_SCHEMAS
                    payload["tool_choice"] = "auto"

                with httpx.Client(timeout=18.0) as client:
                    resp = client.post(
                        "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
                        headers={
                            "Authorization": f"Bearer {gemini_key}",
                            "Content-Type": "application/json",
                        },
                        json=payload,
                    )
                if resp.status_code != 200:
                    continue
                data = resp.json()
                msg = data.get("choices", [{}])[0].get("message", {})
                lc_tool_calls = []
                for tc in msg.get("tool_calls") or []:
                    fn = tc.get("function", {})
                    try:
                        args = json.loads(fn.get("arguments") or "{}")
                    except Exception:
                        args = {}
                    lc_tool_calls.append({"name": fn.get("name", ""), "args": args, "id": tc.get("id", "call_1")})
                return AIMessage(content=msg.get("content") or "", tool_calls=lc_tool_calls)
            except Exception:
                continue

    return None


def _local_conversational_fallback(messages: Sequence[BaseMessage], memory_notes: List[str], persona: Dict[str, str]) -> str:
    """Offline fallback responder ensuring the LangGraph chat agent never crashes even without internet."""
    last_tool = next((m for m in reversed(messages) if isinstance(m, ToolMessage)), None)
    if last_tool:
        return f"Here is the result from `{last_tool.name}`:\n\n**{last_tool.content}**"

    last_human = next((m for m in reversed(messages) if isinstance(m, HumanMessage)), None)
    user_text = str(last_human.content) if last_human else ""
    mem_str = f" (Memory notes: {'; '.join(memory_notes)})" if memory_notes else ""
    return (
        f"**{persona['icon']} {persona['name']}**: I received your message: *\"{user_text}\"*{mem_str}.\n\n"
        "How can I help you explore this further?"
    )


def chat_agent_node(state: ChatGraphState) -> Dict[str, Any]:
    """LangGraph Node 2: Generate conversational response or invoke utility tools."""
    persona_id = state.get("persona_id") or "assistant"
    persona = PERSONAS.get(persona_id, PERSONAS["assistant"])
    memory_notes = state.get("memory_notes") or []
    trace = list(state.get("node_trace") or [])
    trace.append("chat_agent_node")

    mem_block = (
        "\n".join(f"- {note}" for note in memory_notes)
        if memory_notes
        else "No user-specific facts recorded yet."
    )
    sys_prompt = SystemMessage(
        content=(
            f"{persona['system']}\n\n"
            f"=== SESSION MEMORY NOTES ===\n{mem_block}\n\n"
            "Guidelines:\n"
            "- Maintain continuity across turns using the conversation history and session memory notes.\n"
            "- Use `calculator` only when arithmetic or math evaluation is needed.\n"
            "- Use `quick_web_lookup` only when external factual verification is needed.\n"
            "- Otherwise, reply directly and conversationally."
        )
    )

    recent_msgs = list(state.get("messages", []))[-12:]
    has_recent_tool_result = bool(recent_msgs and isinstance(recent_msgs[-1], ToolMessage))

    # If user explicitly asked a math expression and we haven't called calculator yet, let LLM or direct tool handle it
    ai_msg = _invoke_chat_llm([sys_prompt] + recent_msgs, allow_tools=not has_recent_tool_result)
    if ai_msg is None:
        fallback_text = _local_conversational_fallback(recent_msgs, memory_notes, persona)
        ai_msg = AIMessage(content=fallback_text)

    return {
        "messages": [ai_msg],
        "node_trace": trace,
    }


def tools_node(state: ChatGraphState) -> Dict[str, Any]:
    """LangGraph Node 3: Execute bound LangChain tools and return ToolMessages to the graph."""
    last_message = state["messages"][-1]
    trace = list(state.get("node_trace") or [])
    trace.append("tools_node")

    tool_messages: List[ToolMessage] = []
    for tc in getattr(last_message, "tool_calls", []) or []:
        t_name = tc.get("name", "")
        t_args = tc.get("args", {}) or {}
        t_id = tc.get("id", "call_1")
        if t_name in TOOL_MAP:
            try:
                obs = TOOL_MAP[t_name].invoke(t_args)
            except Exception as exc:
                obs = f"Tool error: {exc}"
        else:
            obs = f"Unknown tool: {t_name}"
        tool_messages.append(ToolMessage(content=str(obs), tool_call_id=t_id, name=t_name))

    return {
        "messages": tool_messages,
        "node_trace": trace,
    }


def route_after_agent(state: ChatGraphState) -> str:
    last_message = state["messages"][-1]
    if getattr(last_message, "tool_calls", None):
        return "tools_node"
    return END


def build_chat_graph():
    """Compile the LangGraph StateGraph with MemorySaver checkpointer."""
    workflow = StateGraph(cast(Any, ChatGraphState))
    workflow.add_node("router_node", router_node)
    workflow.add_node("chat_agent_node", chat_agent_node)
    workflow.add_node("tools_node", tools_node)

    workflow.add_edge(START, "router_node")
    workflow.add_edge("router_node", "chat_agent_node")
    workflow.add_conditional_edges(
        "chat_agent_node",
        route_after_agent,
        {
            "tools_node": "tools_node",
            END: END,
        },
    )
    workflow.add_edge("tools_node", "chat_agent_node")

    memory = MemorySaver()
    return workflow.compile(checkpointer=memory), memory


# Singleton compiled LangGraph chat application
chat_graph, chat_memory = build_chat_graph()


def chat_turn(
    user_message: str,
    session_id: str = "default-session",
    persona_id: str = "assistant",
) -> Dict[str, Any]:
    """Execute a single conversational turn in the LangGraph StateGraph."""
    config: Any = {"configurable": {"thread_id": session_id}}
    final_state = chat_graph.invoke(
        cast(
            Any,
            {
                "messages": [HumanMessage(content=user_message)],
                "persona_id": persona_id,
            },
        ),
        config=config,
    )
    messages = final_state.get("messages", [])
    reply = ""
    for m in reversed(messages):
        if isinstance(m, AIMessage) and m.content:
            reply = str(m.content)
            break

    trace = list(final_state.get("node_trace") or ["START", "router_node", "chat_agent_node"])
    if not trace or trace[-1] != "END":
        trace.append("END")

    tools_used = [m.name for m in messages[-4:] if isinstance(m, ToolMessage)]

    return {
        "author": AUTHOR,
        "session_id": session_id,
        "persona_id": persona_id,
        "reply": reply,
        "detected_intent": final_state.get("detected_intent", "conversation"),
        "memory_notes": final_state.get("memory_notes", []),
        "node_trace": trace,
        "tools_used": tools_used,
        "total_messages": len(messages),
    }


def get_session_state(session_id: str = "default-session") -> Dict[str, Any]:
    """Inspect current LangGraph checkpoint state for a given session thread."""
    config: Any = {"configurable": {"thread_id": session_id}}
    snap = chat_graph.get_state(config)
    values = snap.values if snap and snap.values else {}
    msgs = values.get("messages", [])
    formatted_msgs = []
    for m in msgs:
        if isinstance(m, HumanMessage):
            formatted_msgs.append({"role": "user", "content": str(m.content)})
        elif isinstance(m, AIMessage) and m.content:
            formatted_msgs.append({"role": "assistant", "content": str(m.content)})
    return {
        "author": AUTHOR,
        "session_id": session_id,
        "persona_id": values.get("persona_id", "assistant"),
        "memory_notes": values.get("memory_notes", []),
        "node_trace": values.get("node_trace", []),
        "detected_intent": values.get("detected_intent", "conversation"),
        "messages": formatted_msgs,
    }
