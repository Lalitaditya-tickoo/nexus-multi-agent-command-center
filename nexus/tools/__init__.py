"""
NEXUS tools package.
Registers all 24 tools across 8 domains.
"""
from nexus.tools import news, weather, stocks, search, system, vault, github, calendar


def register_all(mcp):
    """Register all NEXUS tools with the MCP server."""
    news.register(mcp)
    weather.register(mcp)
    stocks.register(mcp)
    search.register(mcp)
    system.register(mcp)
    vault.register(mcp)
    github.register(mcp)
    calendar.register(mcp)
