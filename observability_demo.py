"""Session 3 demo — instrument a MAF agent with OpenTelemetry, view traces locally.

Microsoft Agent Framework (verified against installed `agent-framework` 1.9.0).

This is the runnable version of Demo 1 in
`030_session_content/session-03/03_demo_runbook.md`: we turn on OpenTelemetry with a
**console exporter** so every agent run prints `invoke_agent` / `chat` / `execute_tool`
spans to the terminal — no collector, no Docker needed. The same `configure_otel_providers()`
call, pointed at an OTLP endpoint, is what wires the Aspire dashboard / Azure Monitor.

Run:
    ENABLE_CONSOLE_EXPORTERS=true ENABLE_SENSITIVE_DATA=true python observability_demo.py

Key facts (learn.microsoft.com/agent-framework/.../observability, Python pivot):
- `from agent_framework.observability import configure_otel_providers` — call ONCE at startup,
  BEFORE creating clients/agents, or pass `enable_console_exporters=True`.
- Spans emitted automatically: `invoke_agent <name>`, `chat <model>`, `execute_tool <fn>`.
- `ENABLE_SENSITIVE_DATA=true` adds prompts/responses/tool args to spans (dev only).
"""

from __future__ import annotations

import asyncio
import os
from typing import Annotated

from dotenv import load_dotenv
from pydantic import Field

load_dotenv()  # MAF does NOT auto-load .env

# Turn console exporters on in-code too, so the demo works even if the env var is unset.
os.environ.setdefault("ENABLE_CONSOLE_EXPORTERS", "true")
os.environ.setdefault("ENABLE_SENSITIVE_DATA", "true")  # dev only — shows prompts in spans

# configure_otel_providers() must run before agents are built.
from agent_framework.observability import configure_otel_providers, get_tracer  # noqa: E402
from agent_framework import Agent  # noqa: E402
from opentelemetry.trace import SpanKind  # noqa: E402
from opentelemetry.trace.span import format_trace_id  # noqa: E402

from research_helper import get_chat_client  # Session-1 provider factory  # noqa: E402


def get_weather(
    city: Annotated[str, Field(description="City name to look up the weather for.")],
) -> str:
    """Return a short weather summary for a city."""
    table = {"paris": "sunny, 24C", "seattle": "rainy, 14C", "tokyo": "cloudy, 19C"}
    return table.get(city.lower(), f"no data for {city}")


async def main() -> None:
    configure_otel_providers()  # enables instrumentation + console span exporter

    agent = Agent(
        client=get_chat_client(),
        name="WeatherAgent",
        instructions="You are a concise weather assistant. Use the get_weather tool.",
        tools=[get_weather],
        id="weather-agent",
    )

    # Wrap the run in our own parent span so every child span shares one trace_id.
    with get_tracer().start_as_current_span("Scenario: Weather", kind=SpanKind.CLIENT) as span:
        print(f"Trace ID: {format_trace_id(span.get_span_context().trace_id)}\n")
        result = await agent.run("What's the weather in Paris, and is it warmer than Tokyo?")
        print("\n=== AGENT ANSWER ===")
        print(result.text)


if __name__ == "__main__":
    asyncio.run(main())
