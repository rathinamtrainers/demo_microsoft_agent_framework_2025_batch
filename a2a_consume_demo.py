"""Session 3 demo — CONSUME a remote A2A agent as a local MAF agent.

Microsoft Agent Framework (verified against installed `agent-framework` 1.9.0).

The second half of Demo 3 in `030_session_content/session-03/03_demo_runbook.md`.
`a2a_server.py` must be running first (http://localhost:9999/). Here we wrap that remote
endpoint in `A2AAgent(url=...)` and call it like any local agent. The remote could just as
easily be a LangGraph or ADK agent serving A2A — from MAF's side the call is identical.

This file also doubles as the "external snippet" that proves cross-framework reach: a tiny
client that knows only the URL, not the framework behind it.

Run (with a2a_server.py already serving):  python a2a_consume_demo.py
"""

from __future__ import annotations

import asyncio

from dotenv import load_dotenv

load_dotenv()

from agent_framework.a2a import A2AAgent  # noqa: E402

REMOTE_URL = "http://localhost:9999/"


async def main() -> None:
    # We supply only the URL. A2AAgent fetches the agent card and speaks JSON-RPC for us.
    remote = A2AAgent(name="remote_research", url=REMOTE_URL)
    result = await remote.run("In one sentence: what is the Model Context Protocol?")
    print("=== REMOTE A2A AGENT ANSWER ===")
    print(result.text)


if __name__ == "__main__":
    asyncio.run(main())
