"""Session 1 demo — the `research_helper` agent.

Microsoft Agent Framework (verified against the installed `agent-framework` 1.9.0).

This is the runnable version of `030_session_content/session-01/03_demo_runbook.md`:
a single agent with two tools (`web_lookup` + `calculator`), a multi-turn session,
and a logging middleware. It is provider-agnostic via a small factory so the same
agent runs on Azure OpenAI, Azure AI Foundry, OpenAI, or local Ollama.

MAF does NOT auto-load .env — we call load_dotenv() explicitly (see below).
"""

from __future__ import annotations

import os
from typing import Annotated

from dotenv import load_dotenv
from pydantic import Field

from agent_framework import Agent, AgentContext, AgentMiddleware

load_dotenv()  # MAF does NOT auto-load .env — must be called explicitly.


# --------------------------------------------------------------------------- #
# Tools — plain typed callables. The docstring + Annotated/Field descriptions  #
# are the schema the model routes on; there is no separate registration step.  #
# `TOOL_CALLS` records real invocations so tests can assert tools fired         #
# (the tools genuinely run — this is observation, not mocking).                 #
# --------------------------------------------------------------------------- #
TOOL_CALLS: list[str] = []


def web_lookup(
    topic: Annotated[str, Field(description="The topic or entity to look up.")],
) -> str:
    """Look up a short factual summary about a topic. Use for facts, definitions,
    and 'what is / who is' questions."""
    TOOL_CALLS.append(f"web_lookup({topic!r})")
    facts = {
        "microsoft agent framework": (
            "Microsoft Agent Framework (MAF) is a 1.0 GA SDK for building AI agents "
            "and multi-agent workflows in Python and .NET; it succeeds Semantic Kernel "
            "and AutoGen."
        ),
        "langgraph": "LangGraph is a library for building stateful, graph-based agent applications.",
    }
    return facts.get(topic.lower(), f"No cached summary for '{topic}'.")


def calculator(
    expression: Annotated[str, Field(description="A basic arithmetic expression, e.g. '12 * 7 + 3'.")],
) -> str:
    """Evaluate a basic arithmetic expression and return the numeric result."""
    TOOL_CALLS.append(f"calculator({expression!r})")
    return str(eval(expression, {"__builtins__": {}}, {}))  # noqa: S307 — sandboxed, demo only


# --------------------------------------------------------------------------- #
# Middleware — before-work, await call_next(), after-work. Same shape as an    #
# ADK callback / a LangGraph wrapper.                                          #
# --------------------------------------------------------------------------- #
class LoggingMiddleware(AgentMiddleware):
    async def process(self, context: AgentContext, call_next):
        last = context.messages[-1].text if context.messages else ""
        print(f"\n[middleware] -> run starting · last message: {last!r}")
        await call_next()  # let the agent actually run
        # In STREAMING mode (e.g. DevUI) context.result is a ResponseStream with no .text —
        # guard with getattr so the middleware works in both streaming and non-streaming runs.
        result_text = getattr(context.result, "text", None) or "<streaming>"
        print(f"[middleware] <- run complete · result: {result_text[:80]!r}")


# --------------------------------------------------------------------------- #
# Provider factory — one env var (MAF_PROVIDER) selects the ChatClient.        #
# Default: azure_openai. The agent itself is identical across providers.       #
# --------------------------------------------------------------------------- #
def get_chat_client():
    provider = os.getenv("MAF_PROVIDER", "azure_openai").lower()

    if provider == "azure_openai":
        from agent_framework.openai import OpenAIChatClient

        endpoint = _require("AZURE_OPENAI_ENDPOINT")
        deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o-mini")
        api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-10-21")
        api_key = os.getenv("AZURE_OPENAI_API_KEY")
        if api_key:
            return OpenAIChatClient(
                model=deployment,
                azure_endpoint=endpoint,
                api_version=api_version,
                api_key=api_key,
            )
        # No key -> Azure AD (az login / managed identity).
        from azure.identity import AzureCliCredential, get_bearer_token_provider

        token_provider = get_bearer_token_provider(
            AzureCliCredential(), "https://cognitiveservices.azure.com/.default"
        )
        return OpenAIChatClient(
            model=deployment,
            azure_endpoint=endpoint,
            api_version=api_version,
            credential=token_provider,
        )

    if provider == "foundry":
        from agent_framework.foundry import FoundryChatClient
        from azure.identity import AzureCliCredential

        return FoundryChatClient(
            project_endpoint=_require("FOUNDRY_PROJECT_ENDPOINT"),
            model=os.getenv("FOUNDRY_MODEL", "gpt-4o-mini"),
            credential=AzureCliCredential(),
        )

    if provider == "openai":
        from agent_framework.openai import OpenAIChatClient

        return OpenAIChatClient(model=os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini"))

    if provider == "ollama":
        from agent_framework.ollama import OllamaChatClient

        return OllamaChatClient(
            host=os.getenv("OLLAMA_HOST", "http://localhost:11434"),
            model=os.getenv("OLLAMA_MODEL", "llama3.2"),
        )

    raise ValueError(f"Unknown MAF_PROVIDER={provider!r}. Use azure_openai|foundry|openai|ollama.")


def _require(name: str) -> str:
    val = os.getenv(name)
    if not val:
        raise RuntimeError(
            f"Missing required env var {name}. Set it in src/.env "
            f"(copy src/.env.example) for MAF_PROVIDER={os.getenv('MAF_PROVIDER', 'azure_openai')}."
        )
    return val


def build_agent() -> Agent:
    """Assemble the research_helper agent. Same primitive across every provider."""
    return Agent(
        client=get_chat_client(),
        name="research_helper",
        instructions=(
            "You are a concise research helper. Use web_lookup for facts and "
            "calculator for arithmetic. Keep answers short. When the user asks for "
            "arithmetic, you MUST call the calculator tool rather than computing it yourself."
        ),
        tools=[web_lookup, calculator],
        middleware=[LoggingMiddleware()],
    )
