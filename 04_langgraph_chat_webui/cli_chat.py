#!/usr/bin/env python3
"""Viketh (071) | Interactive Terminal CLI for Project 04: LangGraph Conversational Chat.

Usage:
    python cli_chat.py
    python cli_chat.py --demo
"""

from __future__ import annotations

AUTHOR = "Viketh"

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from graph_chat import PERSONAS, chat_turn


def run_demo() -> None:
    print("=" * 76)
    print(f"💬 LANGGRAPH CONVERSATIONAL CHAT ({AUTHOR}) — MULTI-TURN DEMO")
    print("=" * 76)
    session = "cli-demo-thread"
    turns = [
        "Hi! My name is Viketh and I am building a LangGraph conversational UI.",
        "Can you calculate 48 * 125 + sqrt(256) for me?",
        "What is my name and what am I building?",
    ]
    for i, msg in enumerate(turns, 1):
        print(f"\n[Turn {i}] User: {msg}")
        res = chat_turn(msg, session_id=session, persona_id="assistant")
        print(f"  ↳ Node Trace   : {' ➔ '.join(res['node_trace'])}")
        print(f"  ↳ Memory Notes : {res['memory_notes']}")
        print(f"  ↳ Tools Used   : {res['tools_used']}")
        print(f"  ↳ Assistant    : {res['reply']}")
    print("\n" + "=" * 76)


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] in ("--demo", "-d"):
        run_demo()
        return

    print("=" * 76)
    print(f"💬 LANGGRAPH MULTI-TURN CHAT CLI ({AUTHOR}) (Type 'quit' to exit)")
    print("=" * 76)
    session_id = "interactive-cli"
    persona_id = "assistant"

    while True:
        try:
            user_in = input("\nYou > ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye!")
            break
        if not user_in:
            continue
        if user_in.lower() in ("q", "quit", "exit"):
            print("Goodbye!")
            break
        res = chat_turn(user_in, session_id=session_id, persona_id=persona_id)
        print(f"\n{PERSONAS[persona_id]['icon']} Assistant [{' ➔ '.join(res['node_trace'])}] >\n{res['reply']}")


if __name__ == "__main__":
    main()

