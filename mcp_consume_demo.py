"""Session 3 demo — consume an external MCP server's tools from a MAF agent.

Microsoft Agent Framework (verified against installed `agent-framework` 1.9.0).

Demo 2 in `030_session_content/session-03/03_demo_runbook.md`. We stand up a MAF agent
that has NO tools of its own, then attach a local stdio MCP server (`mcp_server.py`) with
`MCPStdioTool`. The server's `fx_rate` / `convert` tools become callable by the model.

Run:  python mcp_consume_demo.py
Needs the MCP runtime:  pip install mcp   (already a dep of agent-framework on full installs)
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # MAF does NOT auto-load .env

# Resolve the server next to THIS file so the demo runs from any working directory.
SERVER_PATH = str(Path(__file__).resolve().parent / "mcp_server.py")

from agent_framework import Agent, MCPStdioTool  # noqa: E402

from research_helper import get_chat_client  # Session-1 provider factory  # noqa: E402


async def main() -> None:
    # The MCP server is launched as a subprocess over stdio. `command`/`args` are exactly
    # what you'd type to run it by hand. `async with` opens (and later closes) the session.
    async with MCPStdioTool(
        name="workshop_tools",
        command=sys.executable,          # this venv's python
        args=[SERVER_PATH],              # absolute path -> runs from any cwd
    ) as fx_tools:
        agent = Agent(
            client=get_chat_client(),
            name="fx_agent",
            instructions=(
                "You are a currency assistant. Use the available tools for any FX rate "
                "or conversion. Never guess a rate yourself."
            ),
            tools=fx_tools,              # the MCP server's tools, attached to the agent
        )

        result = await agent.run("Convert 250 USD to INR, then tell me the USD->EUR rate.")
        print("=== AGENT ANSWER ===")
        print(result.text)


if __name__ == "__main__":
    asyncio.run(main())
