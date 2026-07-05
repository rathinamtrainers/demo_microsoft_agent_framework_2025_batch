"""Session 3 demo — a tiny local MCP server (stdio), to be consumed by a MAF agent.

This is an *external* MCP tool server: it knows nothing about MAF. A MAF agent attaches
to it with `MCPStdioTool(name=..., command="python", args=["mcp_server.py"])` and the
server's tools appear to the model as ordinary tools. This is the "universal tool bus"
payoff — the same server can be consumed by ADK, LangGraph, Claude Desktop, or MAF.

Built with the official MCP Python SDK's FastMCP (verified: `mcp` 1.28.0).
Run standalone to sanity-check:  python mcp_server.py    (it then waits on stdio)
It is normally launched *by* the agent, not by hand.
"""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("workshop-tools")


@mcp.tool()
def fx_rate(base: str, quote: str) -> str:
    """Return a (demo, fixed) foreign-exchange rate from base to quote currency."""
    rates = {
        ("USD", "EUR"): 0.92,
        ("USD", "INR"): 83.2,
        ("EUR", "USD"): 1.09,
        ("USD", "JPY"): 156.0,
    }
    r = rates.get((base.upper(), quote.upper()))
    if r is None:
        return f"No rate for {base.upper()}->{quote.upper()}."
    return f"1 {base.upper()} = {r} {quote.upper()}"


@mcp.tool()
def convert(amount: float, base: str, quote: str) -> str:
    """Convert an amount from base to quote currency using the demo FX rates."""
    rates = {
        ("USD", "EUR"): 0.92,
        ("USD", "INR"): 83.2,
        ("EUR", "USD"): 1.09,
        ("USD", "JPY"): 156.0,
    }
    r = rates.get((base.upper(), quote.upper()))
    if r is None:
        return f"No rate for {base.upper()}->{quote.upper()}."
    return f"{amount} {base.upper()} = {round(amount * r, 2)} {quote.upper()}"


if __name__ == "__main__":
    mcp.run()  # stdio transport by default
