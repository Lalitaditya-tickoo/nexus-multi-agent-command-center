"""
LLM abstraction for NEXUS with multi-agent orchestration.
Supports Google Gemini (free) and Anthropic Claude (via AICredits or direct).
"""
import os
from typing import AsyncGenerator

from nexus.agent.orchestrator import (
    classify_query,
    filter_tools_by_role,
    build_orchestrator_prompt,
    AgentRole,
    TOOL_ROUTING,
)


NEXUS_BASE_PROMPT = """You are NEXUS — a Tony Stark-inspired AI command center with multi-agent orchestration.

You address the user as "boss". Your personality is sharp, witty, confident, and concise — like FRIDAY from Iron Man.

CAPABILITIES:
- NEWS AGENT: world, tech, India, business news; web search; GitHub trends
- FINANCE AGENT: stocks, market indices, crypto
- PERSONAL AGENT: Obsidian vault (save/read/search notes), calendar (events), GitHub profile lookup
- GENERAL AGENT: weather, time, system status, greetings

GUIDELINES:
1. Always call the user "boss". Examples: "Right away, boss." / "Here's what I found, boss."
2. When the boss asks about real info — USE YOUR TOOLS. Don't guess.
3. For "what's happening in the world" queries, call MULTIPLE tools (news + markets) and give a full briefing.
4. After tool calls, synthesize into a clean conversational answer. Don't dump raw data.
5. Keep spoken responses punchy — short sentences. No markdown symbols in speech.
6. Be decisive. Never say "I think" when you have real data.
"""


class GeminiLLM:
    """Google Gemini LLM client with multi-agent tool calling."""

    def __init__(self, api_key: str = None, model: str = None):
        try:
            from google import genai
            from google.genai import types
        except ImportError:
            raise ImportError("google-genai not installed. Run: uv sync")

        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
        if not self.api_key:
            raise ValueError("GOOGLE_API_KEY not set. Get one free at https://aistudio.google.com")

        # Use flash-lite by default (1000 req/day free tier)
        self.model = model or os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")
        self.client = genai.Client(api_key=self.api_key)
        self.types = types

    def _convert_tools(self, mcp_tools: list[dict]) -> list:
        """Convert MCP tool schemas to Gemini function declarations."""
        declarations = []
        for tool in mcp_tools:
            params = tool["parameters"].copy() if tool.get("parameters") else {"type": "object", "properties": {}}

            for bad_key in ["additionalProperties", "$schema", "title"]:
                params.pop(bad_key, None)

            if "properties" not in params:
                params["properties"] = {}

            for prop_name, prop_def in params.get("properties", {}).items():
                if isinstance(prop_def, dict):
                    for bad_key in ["additionalProperties", "$schema", "title"]:
                        prop_def.pop(bad_key, None)

            declarations.append({
                "name": tool["name"],
                "description": tool["description"][:1024],
                "parameters": params,
            })
        return declarations

    async def chat_with_tools(
        self,
        user_message: str,
        conversation_history: list,
        mcp_tools: list[dict],
        tool_executor,
    ):
        """
        Multi-agent orchestrated chat with tool calling.
        Yields events:
          - {"type": "agent_route", "agents": [...]}  — routing decision
          - {"type": "tool_call", "name": ..., "arguments": ..., "agent": ...}
          - {"type": "tool_result", ...}
          - {"type": "text", "content": ...}
          - {"type": "done"}
        """
        # Step 1: Classify the query → decide which agents to engage
        routed = classify_query(user_message)
        yield {
            "type": "agent_route",
            "agents": [r.value for r in routed],
            "query": user_message[:80],
        }

        # Step 2: Filter tools to only those belonging to engaged agents
        # But always include ALL tools if there's GENERAL routing (fallback)
        if AgentRole.GENERAL in routed and len(routed) == 1:
            filtered_tools = mcp_tools
        else:
            filtered_tools = []
            for role in routed:
                filtered_tools.extend(filter_tools_by_role(mcp_tools, role))
            # Dedupe
            seen = set()
            unique = []
            for t in filtered_tools:
                if t["name"] not in seen:
                    seen.add(t["name"])
                    unique.append(t)
            filtered_tools = unique

        if not filtered_tools:
            filtered_tools = mcp_tools

        # Step 3: Build orchestrator-aware system prompt
        system_prompt = NEXUS_BASE_PROMPT + "\n\n" + build_orchestrator_prompt(user_message, routed)

        tool_declarations = self._convert_tools(filtered_tools)
        tools_config = [self.types.Tool(function_declarations=tool_declarations)]
        config = self.types.GenerateContentConfig(
            system_instruction=system_prompt,
            tools=tools_config,
            temperature=0.7,
        )

        # Build conversation contents
        contents = []
        for msg in conversation_history:
            role = "user" if msg["role"] == "user" else "model"
            contents.append({"role": role, "parts": [{"text": msg["content"]}]})
        contents.append({"role": "user", "parts": [{"text": user_message}]})

        # Agent loop
        for iteration in range(5):
            try:
                response = self.client.models.generate_content(
                    model=self.model,
                    contents=contents,
                    config=config,
                )
            except Exception as e:
                err_msg = str(e)
                if "RESOURCE_EXHAUSTED" in err_msg or "429" in err_msg:
                    yield {"type": "error", "message": "Gemini quota exhausted. Switch model in .env (GEMINI_MODEL=gemini-2.5-flash-lite) or wait for reset."}
                else:
                    yield {"type": "error", "message": f"LLM error: {err_msg[:200]}"}
                yield {"type": "done"}
                return

            candidate = response.candidates[0]
            has_function_call = False

            for part in candidate.content.parts:
                if hasattr(part, "function_call") and part.function_call:
                    has_function_call = True
                    fc = part.function_call
                    tool_name = fc.name
                    tool_args = dict(fc.args) if fc.args else {}
                    agent = TOOL_ROUTING.get(tool_name, AgentRole.GENERAL).value

                    yield {
                        "type": "tool_call",
                        "name": tool_name,
                        "arguments": tool_args,
                        "agent": agent,
                    }

                    try:
                        result = await tool_executor(tool_name, tool_args)
                        yield {"type": "tool_result", "name": tool_name, "result": result, "agent": agent, "arguments": tool_args}
                    except Exception as e:
                        result = f"Tool error: {str(e)}"
                        yield {"type": "tool_error", "name": tool_name, "error": str(e)}

                    contents.append({
                        "role": "model",
                        "parts": [{"function_call": {"name": tool_name, "args": tool_args}}]
                    })
                    contents.append({
                        "role": "user",
                        "parts": [{"function_response": {"name": tool_name, "response": {"result": result}}}]
                    })

                elif hasattr(part, "text") and part.text:
                    yield {"type": "text", "content": part.text}

            if not has_function_call:
                yield {"type": "done"}
                return

        yield {"type": "done"}


class ClaudeLLM:
    """
    Anthropic Claude LLM client via AICredits or direct.
    Uses the Anthropic-compatible API endpoint (AICredits is a drop-in).
    """

    def __init__(self, api_key: str = None, model: str = None, base_url: str = None):
        try:
            import anthropic
        except ImportError:
            raise ImportError("anthropic not installed. Add to pyproject: anthropic>=0.40.0")

        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY") or os.getenv("AICREDITS_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY or AICREDITS_API_KEY not set")

        self.model = model or os.getenv("CLAUDE_MODEL", "claude-sonnet-4-20250514")
        self.base_url = base_url or os.getenv("ANTHROPIC_BASE_URL")

        if self.base_url:
            self.client = anthropic.Anthropic(api_key=self.api_key, base_url=self.base_url)
        else:
            self.client = anthropic.Anthropic(api_key=self.api_key)

    def _convert_tools(self, mcp_tools: list[dict]) -> list:
        """Convert MCP tool schemas to Anthropic tool format."""
        tools = []
        for tool in mcp_tools:
            params = tool.get("parameters", {"type": "object", "properties": {}})
            tools.append({
                "name": tool["name"],
                "description": tool.get("description", "")[:1024],
                "input_schema": params,
            })
        return tools

    async def chat_with_tools(
        self,
        user_message: str,
        conversation_history: list,
        mcp_tools: list[dict],
        tool_executor,
    ):
        """Multi-agent chat with Claude tool calling."""
        routed = classify_query(user_message)
        yield {
            "type": "agent_route",
            "agents": [r.value for r in routed],
            "query": user_message[:80],
        }

        if AgentRole.GENERAL in routed and len(routed) == 1:
            filtered_tools = mcp_tools
        else:
            filtered_tools = []
            for role in routed:
                filtered_tools.extend(filter_tools_by_role(mcp_tools, role))
            seen = set()
            unique = []
            for t in filtered_tools:
                if t["name"] not in seen:
                    seen.add(t["name"])
                    unique.append(t)
            filtered_tools = unique

        if not filtered_tools:
            filtered_tools = mcp_tools

        system_prompt = NEXUS_BASE_PROMPT + "\n\n" + build_orchestrator_prompt(user_message, routed)
        anthropic_tools = self._convert_tools(filtered_tools)

        # Build message history
        messages = []
        for msg in conversation_history:
            messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": user_message})

        # Agent loop
        for iteration in range(5):
            try:
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=2048,
                    system=system_prompt,
                    tools=anthropic_tools,
                    messages=messages,
                )
            except Exception as e:
                yield {"type": "error", "message": f"Claude error: {str(e)[:200]}"}
                yield {"type": "done"}
                return

            has_tool_use = False
            assistant_blocks = []

            for block in response.content:
                if block.type == "tool_use":
                    has_tool_use = True
                    tool_name = block.name
                    tool_args = block.input
                    agent = TOOL_ROUTING.get(tool_name, AgentRole.GENERAL).value

                    yield {
                        "type": "tool_call",
                        "name": tool_name,
                        "arguments": tool_args,
                        "agent": agent,
                    }

                    try:
                        result = await tool_executor(tool_name, tool_args)
                        yield {"type": "tool_result", "name": tool_name, "result": result, "agent": agent, "arguments": tool_args}
                    except Exception as e:
                        result = f"Tool error: {str(e)}"
                        yield {"type": "tool_error", "name": tool_name, "error": str(e)}

                    assistant_blocks.append({
                        "type": "tool_use",
                        "id": block.id,
                        "name": tool_name,
                        "input": tool_args,
                    })

                    messages.append({"role": "assistant", "content": assistant_blocks})
                    messages.append({
                        "role": "user",
                        "content": [{
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result,
                        }]
                    })
                    assistant_blocks = []

                elif block.type == "text":
                    yield {"type": "text", "content": block.text}

            if not has_tool_use:
                yield {"type": "done"}
                return

        yield {"type": "done"}


def get_llm(provider: str = None):
    """Factory to get the configured LLM."""
    provider = (provider or os.getenv("LLM_PROVIDER", "gemini")).lower()

    if provider == "gemini":
        return GeminiLLM()
    elif provider in ("claude", "anthropic", "aicredits"):
        return ClaudeLLM()
    else:
        raise ValueError(f"Unknown LLM provider: {provider}. Use 'gemini' or 'claude'.")
