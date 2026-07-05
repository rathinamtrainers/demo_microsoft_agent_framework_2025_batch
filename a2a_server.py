"""Session 3 demo — SERVE a MAF agent over the A2A protocol.

Microsoft Agent Framework (verified against installed `agent-framework` 1.9.0,
`agent-framework-a2a` 1.0.0b260604, `a2a-sdk` 1.1.0).

Demo 3 in `030_session_content/session-03/03_demo_runbook.md`. We wrap a MAF agent in an
`A2AExecutor`, mount the A2A JSON-RPC + agent-card routes on a Starlette app, and serve it
on localhost. Any A2A-speaking client — a MAF `A2AAgent`, a LangGraph/ADK agent, or plain
curl — can then call this agent over HTTP/JSON-RPC. THIS is the cross-framework bridge.

The serving recipe (DefaultRequestHandler + create_jsonrpc_routes + create_agent_card_routes)
is taken verbatim from the `A2AExecutor` docstring shipped in agent-framework-a2a.

Run:  python a2a_server.py        # serves on http://localhost:9999/
Stop: Ctrl-C
"""

from __future__ import annotations

import uvicorn
from dotenv import load_dotenv
from starlette.applications import Starlette

load_dotenv()  # MAF does NOT auto-load .env

from a2a.server.request_handlers import DefaultRequestHandler  # noqa: E402
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes  # noqa: E402
from a2a.server.tasks import InMemoryTaskStore  # noqa: E402
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill  # noqa: E402
from agent_framework.a2a import A2AExecutor  # noqa: E402

from research_helper import get_chat_client  # Session-1 provider factory  # noqa: E402

URL = "http://localhost:9999/"

# The agent card is the A2A "business card" other frameworks discover at /.well-known/.
AGENT_CARD = AgentCard(
    name="MAF Research Agent",
    description="A MAF agent that answers short research questions, exposed over A2A.",
    version="1.0.0",
    default_input_modes=["text"],
    default_output_modes=["text"],
    capabilities=AgentCapabilities(streaming=True),
    supported_interfaces=[AgentInterface(url=URL, protocol_binding="JSONRPC")],
    skills=[
        AgentSkill(
            id="research",
            name="research",
            description="Answer a short factual/research question in one or two sentences.",
            tags=["research", "qa"],
        )
    ],
)


def build_app() -> Starlette:
    agent = get_chat_client().as_agent(
        name="MAF Research Agent",
        instructions="Answer the user's question in one or two concise sentences.",
    )
    handler = DefaultRequestHandler(
        agent_executor=A2AExecutor(agent, stream=True),
        task_store=InMemoryTaskStore(),
        agent_card=AGENT_CARD,
    )
    return Starlette(
        routes=[
            *create_agent_card_routes(AGENT_CARD),
            *create_jsonrpc_routes(handler, "/"),
        ],
    )


if __name__ == "__main__":
    uvicorn.run(build_app(), host="127.0.0.1", port=9999)
