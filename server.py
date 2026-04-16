"""
NEXUS MCP Server (v0.2)
=======================
The brain backend. Exposes 24 tools across 8 domains via MCP protocol.

Run with:
    uv run python server.py
"""
from fastmcp import FastMCP
from nexus.tools import register_all


mcp = FastMCP(
    name="NEXUS",
    instructions="""NEXUS is a multi-agent AI command center inspired by Tony Stark's FRIDAY.
It orchestrates 4 specialist agents (Research, Finance, Personal, General) across 24 tools
spanning news, markets, weather, web search, GitHub, calendar, and an Obsidian vault.
Always address the user as 'boss'. Be sharp, witty, and concise."""
)

register_all(mcp)


def main():
    print("=" * 64)
    print("  NEXUS MCP SERVER v0.2 — MULTI-AGENT ORCHESTRATOR")
    print("  Starting on http://127.0.0.1:8000/sse")
    print("=" * 64)
    print()
    print("Specialist Agents:")
    print("  [RESEARCH] news, web search, GitHub trends")
    print("  [FINANCE]  stocks, markets, crypto")
    print("  [PERSONAL] vault, calendar, GitHub profiles")
    print("  [GENERAL]  weather, time, system, greetings")
    print()
    print("Tools (24):")
    print("  NEWS    : world, tech, india, business")
    print("  WEATHER : current, forecast")
    print("  STOCKS  : price, market_status, crypto")
    print("  SEARCH  : web")
    print("  SYSTEM  : time, system_info, greeting")
    print("  VAULT   : save, read, list, search")
    print("  GITHUB  : user, repo, trending, search")
    print("  CALENDAR: add, list, remove")
    print()
    print("Press Ctrl+C to stop.")
    print("=" * 64)

    mcp.run(transport="sse", host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()
