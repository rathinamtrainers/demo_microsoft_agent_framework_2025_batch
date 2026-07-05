import os
from typing import Annotated
from pydantic import Field
from dotenv import load_dotenv

from agent_framework import Agent, AgentMiddleware, AgentContext
from agent_framework.openai import OpenAIChatClient   # same class for OpenAI AND Azure OpenAI

load_dotenv()  # MAF does NOT auto-load .env


def make_client():
    # NOTE: no AzureOpenAIChatClient class — Azure goes through OpenAIChatClient with azure_endpoint.
    return OpenAIChatClient(
        model=os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4.1-mini"),
        azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
        api_version=os.getenv("AZURE_OPENAI_API_VERSION", "preview"),  # MUST be 'preview'
        api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    )


def web_lookup(topic: Annotated[str, Field(description="The topic or entity to look up.")]) -> str:
    """Look up a short factual summary about a topic. Use for facts and 'what is' questions."""
    print(f"   [tool] web_lookup({topic!r})")
    facts = {
        "microsoft agent framework": (
            "Microsoft Agent Framework (MAF) is a 1.0 GA SDK for building AI agents and "
            "multi-agent workflows in Python and .NET; it succeeds Semantic Kernel and AutoGen."
        ),
    }
    return facts.get(topic.lower(), f"No cached summary for '{topic}'.")

def calculator(expression: Annotated[str, Field(description="A basic arithmetic expression, e.g. '12 * 7 + 3'.")]) -> str:
    """Evaluate a basic arithmetic expression and return the numeric result."""
    print(f"   [tool] calculator({expression!r})")
    return str(eval(expression, {"__builtins__": {}}, {}))


class LoggingMiddleware(AgentMiddleware):
    async def process(self, context: AgentContext, call_next):
        last = context.messages[-1].text if context.messages else ""
        print(f"\n[middleware] -> run starting · last message: {last!r}")
        await call_next()
        result_text = getattr(context.result, "text", None) or "<streaming>"
        print(f"[middleware] <- run complete · result: {result_text[:80]!r}")


agent = Agent(
    client=make_client(),
    name="research_helper",
    instructions=(
        "You are a concise research helper. Use web_lookup for facts and the calculator "
        "tool for arithmetic. Always call the calculator tool for arithmetic. Keep answers short."
    ),
    tools=[web_lookup, calculator],
    middleware=[LoggingMiddleware()],
)

if __name__ == "__main__":
    import asyncio

    async def _smoke():
        session = agent.create_session()
        print(await agent.run("Look up Microsoft Agent Framework.", session=session))
        print(await agent.run("Use your calculator tool to compute 12 * 7 + 3.", session=session))
        print(await agent.run("My name is Rajan. What did I just ask you to calculate?", session=session))

    asyncio.run(_smoke())
