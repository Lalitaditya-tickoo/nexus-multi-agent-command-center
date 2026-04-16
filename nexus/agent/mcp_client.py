"""
MCP Client for NEXUS Agent.
Connects to the FastMCP server via SSE and exposes tools to the LLM.
"""
from fastmcp import Client
from fastmcp.client.transports import SSETransport


MCP_SERVER_URL = "http://127.0.0.1:8000/sse"


class NexusMCPClient:
    """Manages connection to the NEXUS MCP server."""

    def __init__(self, url: str = MCP_SERVER_URL):
        self.url = url
        self.client = None

    async def connect(self):
        """Connect to the MCP server."""
        transport = SSETransport(self.url)
        self.client = Client(transport)
        await self.client.__aenter__()
        return self

    async def disconnect(self):
        """Disconnect from MCP server."""
        if self.client:
            await self.client.__aexit__(None, None, None)

    async def list_tools(self) -> list[dict]:
        """Get list of available tools with their schemas."""
        if not self.client:
            raise RuntimeError("Client not connected. Call connect() first.")

        tools = await self.client.list_tools()
        # Convert to format usable by LLM APIs
        return [
            {
                "name": tool.name,
                "description": tool.description or "",
                "parameters": tool.inputSchema,
            }
            for tool in tools
        ]

    async def call_tool(self, name: str, arguments: dict = None) -> str:
        """Call a tool by name with arguments. Returns text result."""
        if not self.client:
            raise RuntimeError("Client not connected.")

        arguments = arguments or {}
        result = await self.client.call_tool(name, arguments)

        # Extract text from MCP response
        if hasattr(result, "content"):
            content = result.content
        else:
            content = result

        text_parts = []
        for item in content:
            if hasattr(item, "text"):
                text_parts.append(item.text)
            else:
                text_parts.append(str(item))

        return "\n".join(text_parts)
