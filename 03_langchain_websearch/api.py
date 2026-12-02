"""Viketh (071) | FastAPI + Server-Sent Events (SSE) Backend for Project 03: LangChain Web Search Agent.

Run:
    uvicorn api:app --reload --port 8003
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from agent import SynthesizedWebReport, run_websearch

app = FastAPI(
    title="LangChain Web Search Agent API — Viketh",
    description="Iterative Search -> Read -> Synthesize LangChain agent by Viketh with DuckDuckGo, Wikipedia, and SSE streaming.",
    version="1.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=2, description="Web search query.")


@app.get("/health")
async def health():
    return {"status": "ok", "author": "Viketh", "agent": "LangChain Web Search Agent"}


@app.post("/api/search", response_model=SynthesizedWebReport)
async def search_sync(req: SearchRequest) -> SynthesizedWebReport:
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, lambda: run_websearch(req.query))


@app.get("/api/search/stream")
async def stream_search(query: str = Query(..., min_length=2)):
    """Stream real-time progress events (`search` -> `read` -> `synthesize` -> `complete`) over SSE."""
    queue: asyncio.Queue[dict] = asyncio.Queue()
    loop = asyncio.get_event_loop()

    def on_progress(evt: dict) -> None:
        loop.call_soon_threadsafe(queue.put_nowait, {"event": "progress", "data": evt})

    async def worker():
        try:
            report = await loop.run_in_executor(None, lambda: run_websearch(query, on_progress=on_progress))
            await queue.put({"event": "result", "data": report.model_dump()})
        except Exception as exc:
            await queue.put({"event": "error", "data": {"message": str(exc)}})
        finally:
            await queue.put({"event": "done", "data": {}})

    async def event_generator():
        task = asyncio.create_task(worker())
        try:
            while True:
                item = await queue.get()
                ev_type = item["event"]
                payload = json.dumps(item["data"])
                yield f"event: {ev_type}\ndata: {payload}\n\n"
                if ev_type == "done":
                    break
        finally:
            if not task.done():
                task.cancel()

    return StreamingResponse(event_generator(), media_type="text/event-stream")

