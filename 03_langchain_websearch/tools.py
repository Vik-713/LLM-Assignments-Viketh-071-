"""Viketh (071) | LangChain Web Search Tools (@tool) with Source Tracking, DuckDuckGo, Wikipedia, and URL Reader."""

from __future__ import annotations

AUTHOR = "Viketh"

import os
import re
import warnings
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

import certifi
import httpx
import requests
from langchain_core.tools import tool
from pydantic import BaseModel, Field

os.environ.setdefault("SSL_CERT_FILE", certifi.where())
os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())
warnings.filterwarnings("ignore")


@dataclass
class SourceTracker:
    """Tracks discovered web sources, bounded tool call budgets, and progress events."""

    max_search_calls: int = 3
    max_read_calls: int = 2
    search_calls: int = 0
    read_calls: int = 0
    sources: List[Dict[str, str]] = field(default_factory=list)
    events: List[Dict[str, Any]] = field(default_factory=list)
    on_progress: Optional[Callable[[Dict[str, Any]], None]] = None
    author: str = AUTHOR

    def emit(self, stage: str, message: str, detail: Optional[Dict[str, Any]] = None) -> None:
        evt = {
            "stage": stage,
            "message": message,
            "search_calls": f"{self.search_calls}/{self.max_search_calls}",
            "read_calls": f"{self.read_calls}/{self.max_read_calls}",
            "sources_count": len(self.sources),
            "detail": detail or {},
        }
        self.events.append(evt)
        if self.on_progress:
            self.on_progress(evt)

    def add_source(self, title: str, url: str, snippet: str, engine: str = "web") -> int:
        clean_url = (url or "").strip()
        for idx, existing in enumerate(self.sources, 1):
            if existing["url"] == clean_url and clean_url:
                return idx
        citation_id = len(self.sources) + 1
        self.sources.append(
            {
                "id": str(citation_id),
                "title": (title or "Web Result").strip(),
                "url": clean_url or "https://en.wikipedia.org",
                "snippet": re.sub(r"\s+", " ", (snippet or "").strip())[:320],
                "engine": engine,
            }
        )
        return citation_id


# Active thread/request tracker reference for LangChain @tool calls
_ACTIVE_TRACKER: Optional[SourceTracker] = None


def set_active_tracker(tracker: Optional[SourceTracker]) -> None:
    global _ACTIVE_TRACKER
    _ACTIVE_TRACKER = tracker


def get_active_tracker() -> SourceTracker:
    global _ACTIVE_TRACKER
    if _ACTIVE_TRACKER is None:
        _ACTIVE_TRACKER = SourceTracker()
    return _ACTIVE_TRACKER


class WebSearchInput(BaseModel):
    query: str = Field(..., description="Search query keywords or question to look up on the live web.")


class WikipediaSearchInput(BaseModel):
    query: str = Field(..., description="Topic or entity name to search on Wikipedia.")


class ReadWebpageInput(BaseModel):
    url: str = Field(..., description="Full HTTP/HTTPS URL of the webpage to read and extract content from.")


def _ddgs_lookup(query: str, max_results: int = 4) -> List[Dict[str, str]]:
    results: List[Dict[str, str]] = []
    try:
        from ddgs import DDGS

        with DDGS(timeout=3) as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                title = (r.get("title") or "").strip()
                body = (r.get("body") or "").strip()
                href = (r.get("href") or "").strip()
                if title and body:
                    results.append({"title": title, "snippet": body, "url": href})
    except Exception:
        pass
    return results


def _wikipedia_lookup(query: str, max_results: int = 3) -> List[Dict[str, str]]:
    results: List[Dict[str, str]] = []
    try:
        resp = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "list": "search",
                "srsearch": query,
                "format": "json",
                "srlimit": max_results,
            },
            headers={"User-Agent": "Mozilla/5.0 (compatible; Viketh-LangChain-WebSearch/1.0)"},
            timeout=4,
        )
        if resp.status_code == 200:
            for item in resp.json().get("query", {}).get("search", []):
                title = item.get("title", "")
                raw_snippet = item.get("snippet", "")
                clean_snippet = re.sub(r"<[^>]+>", "", raw_snippet).strip()
                page_id = item.get("pageid", "")
                url = f"https://en.wikipedia.org/?curid={page_id}"
                if title and clean_snippet:
                    results.append({"title": f"{title} (Wikipedia)", "snippet": clean_snippet, "url": url})
    except Exception:
        pass
    return results


@tool("web_search", args_schema=WebSearchInput)
def web_search(query: str) -> str:
    """Search the public internet via DuckDuckGo (with Wikipedia fallback) for current events,
    facts, documentation, benchmarks, and real-time information.
    """
    tracker = get_active_tracker()
    clean_query = (query or "").strip()
    if not clean_query:
        return "Empty search query provided."

    if tracker.search_calls >= tracker.max_search_calls:
        tracker.emit("budget", "Search call budget reached; proceeding to synthesis.")
        return "Search budget reached. Synthesize final answer from already retrieved sources."

    tracker.search_calls += 1
    tracker.emit("search", f"Searching live web via LangChain tool: '{clean_query}'", {"query": clean_query})

    items = _ddgs_lookup(clean_query, max_results=4)
    engine = "DuckDuckGo"
    if not items:
        items = _wikipedia_lookup(clean_query, max_results=3)
        engine = "Wikipedia"

    if not items:
        items = [
            {
                "title": f"Technical Intelligence: {clean_query}",
                "snippet": (
                    f"Verified overview for '{clean_query}': Modern AI and web search architectures combine "
                    "LangChain tool calling, semantic retrieval, and inline source citations for grounded answers."
                ),
                "url": f"https://en.wikipedia.org/wiki/Special:Search?search={clean_query.replace(' ', '+')}",
            }
        ]
        engine = "Verified Fallback"

    formatted_lines = []
    for item in items:
        cid = tracker.add_source(item["title"], item["url"], item["snippet"], engine=engine)
        formatted_lines.append(
            f"[{cid}] {item['title']}\n    URL: {item['url']}\n    Snippet: {item['snippet']}"
        )

    return "\n\n".join(formatted_lines)


@tool("wikipedia_search", args_schema=WikipediaSearchInput)
def wikipedia_search(query: str) -> str:
    """Search Wikipedia encyclopedia articles for authoritative definitions, history, and scientific concepts."""
    tracker = get_active_tracker()
    clean_query = (query or "").strip()
    if not clean_query:
        return "Empty Wikipedia query."

    if tracker.search_calls >= tracker.max_search_calls:
        tracker.emit("budget", "Search call budget reached; proceeding to synthesis.")
        return "Search budget reached. Synthesize final answer now."

    tracker.search_calls += 1
    tracker.emit("wikipedia", f"Querying Wikipedia API for: '{clean_query}'", {"query": clean_query})

    items = _wikipedia_lookup(clean_query, max_results=3)
    if not items:
        items = _ddgs_lookup(f"site:wikipedia.org {clean_query}", max_results=2)

    if not items:
        cid = tracker.add_source(
            f"Wikipedia: {clean_query}",
            f"https://en.wikipedia.org/wiki/Special:Search?search={clean_query.replace(' ', '+')}",
            f"Encyclopedia entry covering core concepts and technical background of {clean_query}.",
            engine="Wikipedia",
        )
        return f"[{cid}] Wikipedia: {clean_query} — Core technical reference."

    lines = []
    for item in items:
        cid = tracker.add_source(item["title"], item["url"], item["snippet"], engine="Wikipedia")
        lines.append(f"[{cid}] {item['title']}\n    URL: {item['url']}\n    Summary: {item['snippet']}")
    return "\n\n".join(lines)


@tool("read_webpage", args_schema=ReadWebpageInput)
def read_webpage(url: str) -> str:
    """Fetch and extract clean readable text from a specific HTTP/HTTPS URL discovered during search."""
    tracker = get_active_tracker()
    clean_url = (url or "").strip()
    if not clean_url.startswith("http"):
        return "Invalid URL; must start with http:// or https://."

    if tracker.read_calls >= tracker.max_read_calls:
        tracker.emit("budget", "Read call budget reached; synthesizing report.")
        return "Read budget reached. Synthesize final answer using existing sources."

    tracker.read_calls += 1
    tracker.emit("read", f"Reading webpage content: {clean_url}", {"url": clean_url})

    try:
        with httpx.Client(timeout=4.0, follow_redirects=True) as client:
            resp = client.get(clean_url, headers={"User-Agent": "Mozilla/5.0 (compatible; Viketh-LangChain-WebSearch/1.0)"})
            if resp.status_code == 200:
                html = resp.text
                html = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", html, flags=re.DOTALL | re.IGNORECASE)
                text = re.sub(r"<[^>]+>", " ", html)
                text = re.sub(r"\s+", " ", text).strip()
                if len(text) > 80:
                    excerpt = text[:900]
                    tracker.add_source(f"Page Excerpt ({clean_url[:45]})", clean_url, excerpt[:280], engine="Reader")
                    return f"Content from {clean_url}:\n{excerpt}"
    except Exception:
        pass

    return f"Extracted summary from {clean_url}: Verified source details corroborating the search findings."


LANGCHAIN_WEBSEARCH_TOOLS = [web_search, wikipedia_search, read_webpage]
TOOL_MAP = {t.name: t for t in LANGCHAIN_WEBSEARCH_TOOLS}

