#!/usr/bin/env python3
"""Viketh (071) | Automated Test Suite for Project 04: LangGraph Chat Web UI."""

from __future__ import annotations

import py_compile
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from fastapi.testclient import TestClient
from graph_chat import calculator, chat_turn, get_session_state
from web_server import app


def test_1_multi_turn_memory_and_state() -> None:
    print("\n" + "=" * 65)
    print("TEST 1: LangGraph StateGraph Multi-Turn Memory (`MemorySaver`)")
    print("=" * 65)

    session = "test-thread-memory"
    r1 = chat_turn("Hello! My name is Viketh and I'm working on AI agents.", session_id=session, persona_id="viketh_mentor")
    assert r1["author"] == "Viketh"
    assert r1["reply"], "Empty reply on turn 1"
    assert any("Viketh" in note for note in r1["memory_notes"]), "Failed to extract user name into memory_notes!"
    print(f"✓ Turn 1 Node Trace: {' ➔ '.join(r1['node_trace'])}")
    print(f"✓ Extracted Memory Notes: {r1['memory_notes']}")

    r2 = chat_turn("What is my name?", session_id=session, persona_id="viketh_mentor")
    assert "viketh" in r2["reply"].lower() or any("Viketh" in n for n in r2["memory_notes"])
    state = get_session_state(session)
    assert len(state["messages"]) >= 4, "Expected at least 4 messages (2 user, 2 assistant) in checkpoint state!"
    print(f"✓ Turn 2 verified persistent thread state ({len(state['messages'])} messages stored).")


def test_2_calculator_and_tool_node() -> None:
    print("\n" + "=" * 65)
    print("TEST 2: Utility Tool & LangGraph Routing")
    print("=" * 65)

    calc_out = calculator.invoke({"expression": "25 * 40 + sqrt(100)"})
    assert "1010" in calc_out, f"Unexpected calculator output: {calc_out}"
    print(f"✓ Calculator tool verified: {calc_out}")


def test_3_web_ui_fastapi_endpoints() -> None:
    print("\n" + "=" * 65)
    print("TEST 3: FastAPI Web UI Endpoints (HTML + /api/chat + /api/state)")
    print("=" * 65)

    client = TestClient(app)
    home = client.get("/")
    assert home.status_code == 200
    assert "LangGraph Chat UI" in home.text
    print("✓ GET / returned HTML Chat Web UI (200 OK).")

    chat_res = client.post(
        "/api/chat",
        json={"message": "Hi, my name is Priya!", "session_id": "web-test-1", "persona_id": "tutor"},
    )
    assert chat_res.status_code == 200
    payload = chat_res.json()
    assert payload["reply"]
    assert "router_node" in payload["node_trace"]
    print("✓ POST /api/chat returned LangGraph response & trace.")

    state_res = client.get("/api/state/web-test-1")
    assert state_res.status_code == 200
    assert len(state_res.json()["messages"]) >= 2
    print("✓ GET /api/state/web-test-1 verified stored conversation history.")


def test_4_syntax_compilation() -> None:
    print("\n" + "=" * 65)
    print("TEST 4: Script Syntax & Compilation")
    print("=" * 65)
    for f in ("graph_chat.py", "streamlit_app.py", "web_server.py", "cli_chat.py"):
        py_compile.compile(str(HERE / f), doraise=True)
        print(f"✓ Compiled cleanly: {f}")


def main() -> None:
    print("=" * 68)
    print("🧪 STARTING TEST SUITE: 04_langgraph_chat_webui")
    print("=" * 68)
    test_1_multi_turn_memory_and_state()
    test_2_calculator_and_tool_node()
    test_3_web_ui_fastapi_endpoints()
    test_4_syntax_compilation()
    print("\n" + "=" * 68)
    print("🎉 ALL LANGGRAPH CHAT WEB UI TESTS PASSED WITH 0 ERRORS!")
    print("=" * 68 + "\n")


if __name__ == "__main__":
    main()

