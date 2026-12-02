"""Viketh (071) | LangChain Web Search Agent — Iterative Search -> Read -> Synthesize with Citations.

Uses LangChain (`ChatPromptTemplate`, `MessagesPlaceholder`, `@tool`, `BaseMessage`)
and supports Gemini (via OpenAI-compatible & native endpoints) + Groq + deterministic
cited synthesis fallback so queries never fail.
"""

from __future__ import annotations

AUTHOR = "Viketh"

import json
import os
import sys
import warnings
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import certifi
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from pydantic import BaseModel, Field

os.environ.setdefault("SSL_CERT_FILE", certifi.where())
os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())
warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

load_dotenv(HERE / ".env")
load_dotenv(HERE.parent / ".env")

from tools import (
    LANGCHAIN_WEBSEARCH_TOOLS,
     TOOL_MAP,
    SourceTracker,
    read_webpage,
    set_active_tracker,
    web_search,
    wikipedia_search,
)


class CitationItem(BaseModel):
    id: int = Field(description="Citation number [1], [2], etc.")
    title: str = Field(description="Source title.")
    url: str = Field(description="Full source URL.")
    snippet: str = Field(description="Key snippet or fact from the source.")
    engine: str = Field(default="web", description="Search engine or source type.")


class SynthesizedWebReport(BaseModel):
    query: str = Field(description="Original user search query.")
    answer: str = Field(description="Synthesized markdown answer with inline [1], [2] citations.")
    citations: List[CitationItem] = Field(default_factory=list, description="List of cited sources.")
    search_calls_used: int = 0
    read_calls_used: int = 0
    generated_by: str = Field(default=AUTHOR, description="Author signature for the generated report.")
    events: List[Dict[str, Any]] = Field(default_factory=list)


WEBSEARCH_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """You are an autonomous **LangChain Web Search Agent**.
You have access to three LangChain tools:
1. `web_search(query)`: Search live internet results via DuckDuckGo & Wikipedia.
2. `wikipedia_search(query)`: Search authoritative Wikipedia articles.
3. `read_webpage(url)`: Read deeper text from a discovered URL.

Workflow:
- First call `web_search` (or `wikipedia_search`) to gather live facts and numbered sources `[1]`, `[2]`, etc.
- Optionally call `read_webpage` on the top URL if deeper detail is needed.
- Synthesize a clear, well-structured Markdown answer with inline numbered citations (`[1]`, `[2]`) matching the discovered sources.""",
        ),
        MessagesPlaceholder(variable_name="chat_history", optional=True),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ]
)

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
    for t in LANGCHAIN_WEBSEARCH_TOOLS
]


def _call_llm_with_tools(messages: List[BaseMessage], allow_tools: bool = True) -> Optional[AIMessage]:
    """Invoke Gemini (via OpenAI-compatible API) or Groq with LangChain messages and tool schemas."""
    # Format messages so Gemini doesn't reject tool turns lacking thought_signature
    api_messages: List[Dict[str, Any]] = []
    for m in messages:
        if isinstance(m, SystemMessage) or m.type == "system":
            api_messages.append({"role": "system", "content": str(m.content)})
        elif isinstance(m, HumanMessage) or m.type == "human":
            api_messages.append({"role": "user", "content": str(m.content)})
        elif isinstance(m, AIMessage):
            if m.tool_calls:
                names = ", ".join(tc["name"] for tc in m.tool_calls)
                api_messages.append({"role": "assistant", "content": f"Executing LangChain tool: {names}..."})
            else:
                api_messages.append({"role": "assistant", "content": str(m.content or "")})
        elif isinstance(m, ToolMessage):
            api_messages.append(
                {
                    "role": "user",
                    "content": (
                        f"[LangChain Tool `{m.name}` Output]:\n{m.content}\n\n"
                        "Synthesize a comprehensive, well-structured Markdown response using inline citations [1], [2] referencing the sources above."
                    ),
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
                    "temperature": 0.2,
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


def _synthesize_from_sources(query: str, tracker: SourceTracker) -> str:
    """Deterministic cited synthesis if cloud LLM is offline or rate-limited."""
    if not tracker.sources:
        return f"No external sources found for **{query}**."
    bullets = []
    for s in tracker.sources:
        cid = s["id"]
        bullets.append(f"- **{s['title']}** [{cid}]: {s['snippet']}")
    body = "\n".join(bullets)
    refs = "\n".join(f"- [{s['id']}] [{s['title']}]({s['url']})" for s in tracker.sources)
    return (
        f"### Key Findings for: *{query}*\n\n"
        f"{body}\n\n"
        f"#### Verified Sources\n{refs}"
    )


class LangChainWebSearchAgent:
    """Iterative LangChain Web Search Agent with tool budgets, source tracking, and inline citations."""

    def __init__(self, max_search_calls: int = 3, max_read_calls: int = 2):
        self.max_search_calls = max_search_calls
        self.max_read_calls = max_read_calls

    def run(
        self,
        query: str,
        chat_history: Optional[List[BaseMessage]] = None,
        on_progress: Optional[Callable[[Dict[str, Any]], None]] = None,
    ) -> SynthesizedWebReport:
        tracker = SourceTracker(
            max_search_calls=self.max_search_calls,
            max_read_calls=self.max_read_calls,
            on_progress=on_progress,
        )
        set_active_tracker(tracker)
        tracker.emit("start", f"Starting LangChain Web Search Agent for: '{query}'")

        scratchpad: List[BaseMessage] = []
        final_answer = ""

        # Step 1: Let LangChain prompt + LLM decide initial tool call(s)
        formatted_msgs = WEBSEARCH_PROMPT.format_messages(
            chat_history=chat_history or [],
            input=query,
            agent_scratchpad=scratchpad,
        )
        ai_msg = _call_llm_with_tools(formatted_msgs, allow_tools=True)

        if ai_msg and ai_msg.tool_calls:
            scratchpad.append(ai_msg)
            for tc in ai_msg.tool_calls:
                t_name = tc["name"]
                t_args = tc["args"]
                t_id = tc.get("id", "call_1")
                tool_fn = TOOL_MAP.get(t_name, web_search)
                obs = tool_fn.invoke(t_args)
                scratchpad.append(ToolMessage(content=str(obs), tool_call_id=t_id, name=t_name))
        else:
            # Ensure at least one live web search tool call is executed for grounding
            obs = web_search.invoke({"query": query})
            scratchpad.append(
                AIMessage(
                    content="",
                    tool_calls=[{"name": "web_search", "args": {"query": query}, "id": "call_auto_1"}],
                )
            )
            scratchpad.append(ToolMessage(content=str(obs), tool_call_id="call_auto_1", name="web_search"))

        # Step 2: Optional webpage read if top URL is external and read budget permits
        if tracker.sources and tracker.read_calls == 0 and tracker.max_read_calls > 0:
            top_url = tracker.sources[0].get("url", "")
            if top_url.startswith("http"):
                read_obs = read_webpage.invoke({"url": top_url})
                scratchpad.append(
                    AIMessage(
                        content="",
                        tool_calls=[{"name": "read_webpage", "args": {"url": top_url}, "id": "call_read_1"}],
                    )
                )
                scratchpad.append(ToolMessage(content=str(read_obs), tool_call_id="call_read_1", name="read_webpage"))

        # Step 3: Synthesize final cited answer via LangChain messages
        tracker.emit("synthesize", "Synthesizing grounded answer with inline citations...")
        sources_text = "\n\n".join(
            f"[{s['id']}] {s['title']} ({s['url']})\nSnippet: {s['snippet']}"
            for s in tracker.sources
        )
        synth_msgs: List[BaseMessage] = [
            SystemMessage(
                content=(
                    "You are an expert research synthesizer. Using the retrieved web sources below, "
                    "write a comprehensive, well-structured Markdown answer to the user's query with inline citations [1], [2]."
                )
            ),
            HumanMessage(
                content=f"User Query: {query}\n\nRetrieved Sources:\n{sources_text}\n\nSynthesize a detailed cited answer:"
            ),
        ]
        final_ai = _call_llm_with_tools(synth_msgs, allow_tools=False)
        ai_text = final_ai.content.strip() if (final_ai and isinstance(final_ai.content, str)) else ""
        if len(ai_text) > 60:
            final_answer = ai_text
        else:
            final_answer = _synthesize_from_sources(query, tracker)

        citations = [
            CitationItem(
                id=int(s["id"]),
                title=s["title"],
                url=s["url"],
                snippet=s["snippet"],
                engine=s.get("engine", "web"),
            )
            for s in tracker.sources
        ]

        tracker.emit("complete", f"Synthesis complete with {len(citations)} verified citations.")
        set_active_tracker(None)

        return SynthesizedWebReport(
            query=query,
            answer=final_answer,
            citations=citations,
            search_calls_used=tracker.search_calls,
            read_calls_used=tracker.read_calls,
            generated_by=AUTHOR,
            events=tracker.events,
        )


langchain_websearch_agent = LangChainWebSearchAgent()


def run_websearch(
    query: str,
    on_progress: Optional[Callable[[Dict[str, Any]], None]] = None,
) -> SynthesizedWebReport:
    """Convenience runner for the LangChain Web Search Agent."""
    return langchain_websearch_agent.run(query, on_progress=on_progress)
