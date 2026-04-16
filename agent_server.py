"""
NEXUS Agent Server
==================
FastAPI backend that bridges the frontend to the LLM and MCP tools.

Architecture:
    Browser (voice+UI)  <-- WebSocket -->  Agent Server  <-- MCP SSE -->  MCP Server

Run with:
    python agent_server.py
"""
import asyncio
import json
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from dotenv import load_dotenv

from nexus.agent.mcp_client import NexusMCPClient
from nexus.agent.llm import get_llm


# Load environment variables from .env
load_dotenv()


# Global state
mcp_client: NexusMCPClient = None
llm = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Connect to MCP server on startup, disconnect on shutdown."""
    global mcp_client, llm

    print("=" * 60)
    print("  NEXUS AGENT SERVER")
    print("=" * 60)

    # Connect to MCP server
    print("  Connecting to MCP server at http://127.0.0.1:8000/sse ...")
    try:
        mcp_client = NexusMCPClient()
        await mcp_client.connect()
        tools = await mcp_client.list_tools()
        print(f"  ✓ Connected. {len(tools)} tools available.")
    except Exception as e:
        print(f"  ✗ Failed to connect to MCP server: {e}")
        print(f"    Make sure to run 'python server.py' in another terminal first!")
        raise

    # Init LLM
    try:
        llm = get_llm()
        print(f"  ✓ LLM ready ({llm.model})")
    except Exception as e:
        print(f"  ✗ LLM init failed: {e}")
        raise

    print("  ✓ Agent server ready on http://127.0.0.1:8001")
    print("  ✓ Open http://127.0.0.1:8001 in your browser to start")
    print("=" * 60)

    yield

    # Shutdown
    if mcp_client:
        await mcp_client.disconnect()


app = FastAPI(title="NEXUS Agent Server", lifespan=lifespan)

# CORS for browser access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ========== API Endpoints ==========

@app.get("/api/health")
async def health():
    """Health check."""
    if mcp_client is None:
        return {"status": "not_ready"}
    tools = await mcp_client.list_tools()
    return {
        "status": "online",
        "llm": llm.model if llm else None,
        "tools_available": len(tools),
        "tool_names": [t["name"] for t in tools],
    }


# ========== WebSocket for real-time chat ==========

@app.websocket("/ws/chat")
async def chat_websocket(websocket: WebSocket):
    """
    WebSocket endpoint for bidirectional chat with the agent.

    Client sends: {"message": "...", "history": [...]}
    Server streams events: {"type": "text"|"tool_call"|"tool_result"|"done", ...}
    """
    await websocket.accept()
    print("  [WS] Client connected")

    try:
        while True:
            # Receive message from frontend
            raw = await websocket.receive_text()
            data = json.loads(raw)
            user_message = data.get("message", "")
            history = data.get("history", [])

            print(f"  [WS] Boss: {user_message[:80]}")

            # Get available tools
            tools = await mcp_client.list_tools()

            # Tool executor - called by LLM when it wants to use a tool
            async def tool_executor(name: str, args: dict) -> str:
                return await mcp_client.call_tool(name, args)

            # Stream LLM response with tool calls
            try:
                async for event in llm.chat_with_tools(
                    user_message=user_message,
                    conversation_history=history,
                    mcp_tools=tools,
                    tool_executor=tool_executor,
                ):
                    await websocket.send_text(json.dumps(event))

                    if event["type"] == "tool_call":
                        print(f"  [WS] Tool call: {event['name']}({event.get('arguments', {})})")
                    elif event["type"] == "text":
                        print(f"  [WS] NEXUS: {event['content'][:80]}")
            except Exception as e:
                print(f"  [WS] Error: {e}")
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": str(e),
                }))

    except WebSocketDisconnect:
        print("  [WS] Client disconnected")
    except Exception as e:
        print(f"  [WS] Fatal error: {e}")


# ========== Serve frontend ==========

# Path to frontend files
FRONTEND_DIR = Path(__file__).parent / "frontend"


@app.get("/")
async def serve_index():
    """Serve the main NEXUS dashboard."""
    index_path = FRONTEND_DIR / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return {"error": "Frontend not found. Make sure frontend/ directory exists."}


# Mount static files (CSS, JS)
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "agent_server:app",
        host="127.0.0.1",
        port=8001,
        reload=False,
        log_level="warning",
    )
