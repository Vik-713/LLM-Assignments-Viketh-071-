"""Viketh (071) | Standalone FastAPI + Modern HTML/CSS/JS Chat Web UI for Project 04: LangGraph Chat.

Run:
    python web_server.py
    (Then open http://localhost:8004 in your browser)
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from graph_chat import PERSONAS, chat_turn, get_session_state

app = FastAPI(
    title="LangGraph Chat Web UI Server — Viketh",
    description="Multi-turn conversational chat Web UI by Viketh powered by LangGraph StateGraph and MemorySaver.",
    version="1.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="User chat message.")
    session_id: str = Field(default="web-session-1", description="LangGraph thread_id.")
    persona_id: str = Field(default="assistant", description="Active persona ID.")


HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>LangGraph Chat Studio — Viketh</title>
  <style>
    :root {
      --bg: #0f172a;
      --panel: #1e293b;
      --accent: #6366f1;
      --text: #f8fafc;
      --muted: #94a3b8;
      --border: #334155;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      display: flex;
      height: 100vh;
      overflow: hidden;
    }
    .sidebar {
      width: 300px;
      background: var(--panel);
      border-right: 1px solid var(--border);
      padding: 20px;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }
    .brand {
      font-size: 1.25rem;
      font-weight: 800;
      background: linear-gradient(135deg, #818cf8, #f472b6, #34d399);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }
    label { font-size: 0.8rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; }
    select, input, button {
      width: 100%;
      padding: 10px 12px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: #0f172a;
      color: var(--text);
      font-size: 0.92rem;
    }
    button.primary {
      background: var(--accent);
      border: none;
      font-weight: 600;
      cursor: pointer;
    }
    .state-box {
      background: rgba(15, 23, 42, 0.7);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 12px;
      font-size: 0.82rem;
      line-height: 1.5;
      flex: 1;
      overflow-y: auto;
    }
    .main {
      flex: 1;
      display: flex;
      flex-direction: column;
      height: 100vh;
    }
    .chat-log {
      flex: 1;
      padding: 24px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }
    .msg {
      max-width: 78%;
      padding: 14px 16px;
      border-radius: 12px;
      line-height: 1.55;
      white-space: pre-wrap;
    }
    .msg.user {
      align-self: flex-end;
      background: var(--accent);
      color: white;
    }
    .msg.assistant {
      align-self: flex-start;
      background: var(--panel);
      border: 1px solid var(--border);
    }
    .trace {
      font-size: 0.75rem;
      color: var(--muted);
      margin-top: 6px;
      font-family: monospace;
    }
    .composer {
      padding: 16px 24px;
      background: var(--panel);
      border-top: 1px solid var(--border);
      display: flex;
      gap: 12px;
    }
    .composer input { flex: 1; }
    .composer button { width: 130px; }
  </style>
</head>
<body>
  <div class="sidebar">
    <div class="brand">💬 LangGraph Chat UI • Viketh</div>
    <div>
      <label>Session Thread ID</label>
      <input id="sessionId" value="web-session-1" />
    </div>
    <div>
      <label>Persona</label>
      <select id="personaId">
        <option value="assistant">🤖 General AI Assistant</option>
        <option value="coder">💻 Code Architect & Debugger</option>
        <option value="tutor">🎓 AI & CS Tutor</option>
        <option value="creative">💡 Creative Partner</option>
        <option value="viketh_mentor">⚡ Viketh's AI Lab Partner</option>
      </select>
    </div>
    <div class="state-box" id="stateBox">
      <strong>🧭 LangGraph State</strong><br/>
      <span id="traceInfo">START ➔ router_node ➔ chat_agent_node ➔ END</span>
      <hr style="border-color:#334155;margin:8px 0;"/>
      <strong>🧠 Memory Notes:</strong>
      <ul id="memoryList" style="padding-left:16px;margin-top:4px;"><li>None yet</li></ul>
    </div>
  </div>
  <div class="main">
    <div class="chat-log" id="chatLog">
      <div class="msg assistant">Hello! I am your stateful <strong>LangGraph Chat Assistant</strong>. I maintain conversation memory across turns using <code>MemorySaver</code>. What would you like to chat about today?</div>
    </div>
    <form class="composer" onsubmit="sendMessage(event)">
      <input id="userInput" placeholder="Type your message..." autocomplete="off" />
      <button type="submit" class="primary">Send ➔</button>
    </form>
  </div>
  <script>
    async function sendMessage(e) {
      e.preventDefault();
      const input = document.getElementById('userInput');
      const text = input.value.trim();
      if (!text) return;
      input.value = '';

      const chatLog = document.getElementById('chatLog');
      const userDiv = document.createElement('div');
      userDiv.className = 'msg user';
      userDiv.textContent = text;
      chatLog.appendChild(userDiv);
      chatLog.scrollTop = chatLog.scrollHeight;

      const session_id = document.getElementById('sessionId').value.trim() || 'web-session-1';
      const persona_id = document.getElementById('personaId').value;

      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({message: text, session_id, persona_id})
      });
      const data = await res.json();

      const botDiv = document.createElement('div');
      botDiv.className = 'msg assistant';
      botDiv.textContent = data.reply;

      const traceDiv = document.createElement('div');
      traceDiv.className = 'trace';
      traceDiv.textContent = 'Graph Path: ' + (data.node_trace || []).join(' ➔ ') + ' | Intent: ' + data.detected_intent;
      botDiv.appendChild(traceDiv);

      chatLog.appendChild(botDiv);
      chatLog.scrollTop = chatLog.scrollHeight;

      document.getElementById('traceInfo').textContent = (data.node_trace || []).join(' ➔ ');
      const memList = document.getElementById('memoryList');
      memList.innerHTML = '';
      if (data.memory_notes && data.memory_notes.length) {
        data.memory_notes.forEach(n => {
          const li = document.createElement('li');
          li.textContent = n;
          memList.appendChild(li);
        });
      } else {
        memList.innerHTML = '<li>None yet</li>';
      }
    }
  </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
async def index():
    return HTML_PAGE


@app.get("/health")
async def health():
    return {"status": "ok", "author": "Viketh", "service": "LangGraph Chat Web UI", "personas": list(PERSONAS.keys())}


@app.post("/api/chat")
async def api_chat(req: ChatRequest):
    return chat_turn(
        user_message=req.message,
        session_id=req.session_id,
        persona_id=req.persona_id,
    )


@app.get("/api/state/{session_id}")
async def api_state(session_id: str):
    return get_session_state(session_id)


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8004)

