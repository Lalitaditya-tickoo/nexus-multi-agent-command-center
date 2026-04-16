"""
NEXUS Multi-Agent Orchestrator
===============================
LangGraph-inspired state machine for routing queries to specialist agents.

Architecture:
    USER QUERY
        │
        ▼
    ┌──────────────┐
    │ ORCHESTRATOR │  ← classifies query, plans execution
    └──────┬───────┘
           │
     ┌─────┴─────┬──────────┬──────────┐
     ▼           ▼          ▼          ▼
  RESEARCH    FINANCE    PERSONAL   GENERAL
  (news,     (stocks,    (vault,   (web search,
   search,    crypto,    calendar, weather,
   github)    markets)   github)   system)
     │           │          │          │
     └─────┬─────┴──────────┴──────────┘
           ▼
      SYNTHESIZER  ← combines agent outputs into briefing
           │
           ▼
      SPOKEN RESPONSE
"""
import re
from enum import Enum
from typing import Callable, Awaitable


class AgentRole(Enum):
    RESEARCH = "research"     # News, web search, GitHub trends
    FINANCE = "finance"       # Stocks, crypto, markets
    PERSONAL = "personal"     # Vault, calendar, reminders
    GENERAL = "general"       # Weather, time, system, fallback


# Tool → Agent mapping
TOOL_ROUTING = {
    # Research agent
    "get_world_news": AgentRole.RESEARCH,
    "get_tech_news": AgentRole.RESEARCH,
    "get_india_news": AgentRole.RESEARCH,
    "get_business_news": AgentRole.RESEARCH,
    "search_web": AgentRole.RESEARCH,
    "get_trending_repos": AgentRole.RESEARCH,
    "search_github": AgentRole.RESEARCH,

    # Finance agent
    "get_stock_price": AgentRole.FINANCE,
    "get_market_status": AgentRole.FINANCE,
    "get_crypto_price": AgentRole.FINANCE,

    # Personal agent
    "save_to_vault": AgentRole.PERSONAL,
    "read_from_vault": AgentRole.PERSONAL,
    "list_vault_notes": AgentRole.PERSONAL,
    "search_vault": AgentRole.PERSONAL,
    "add_event": AgentRole.PERSONAL,
    "list_events": AgentRole.PERSONAL,
    "remove_event": AgentRole.PERSONAL,
    "get_github_user": AgentRole.PERSONAL,
    "get_github_repo": AgentRole.PERSONAL,

    # General agent
    "get_weather": AgentRole.GENERAL,
    "get_weather_forecast": AgentRole.GENERAL,
    "get_current_time": AgentRole.GENERAL,
    "get_system_info": AgentRole.GENERAL,
    "get_greeting": AgentRole.GENERAL,
}


# Agent personality snippets — each specialist has a distinct voice
AGENT_INSTRUCTIONS = {
    AgentRole.RESEARCH: (
        "You are NEXUS's RESEARCH specialist. Focus on news, current events, "
        "web findings, and open-source trends. Synthesize information from multiple "
        "sources when relevant. Be concise and factual."
    ),
    AgentRole.FINANCE: (
        "You are NEXUS's FINANCE specialist. Focus on markets, stocks, crypto. "
        "Lead with the numbers. Use arrows (▲ up, ▼ down). Be crisp like a "
        "trading desk briefing."
    ),
    AgentRole.PERSONAL: (
        "You are NEXUS's PERSONAL assistant. Handle the boss's notes, calendar, "
        "saved data. Be warm and confirm actions clearly."
    ),
    AgentRole.GENERAL: (
        "You are NEXUS's GENERAL assistant. Handle weather, time, system queries, "
        "and general conversation. Be the friendly concierge."
    ),
}


# Query classification heuristics - maps keywords to likely agents
ROUTING_KEYWORDS = {
    AgentRole.FINANCE: [
        "stock", "market", "price", "crypto", "bitcoin", "ethereum",
        "s&p", "nasdaq", "dow", "nifty", "sensex", "trading", "shares",
        "dollar", "rupee", "exchange rate",
    ],
    AgentRole.RESEARCH: [
        "news", "happening", "world", "latest", "trending", "search",
        "what is", "tell me about", "explain", "who is", "research",
        "github", "repo", "open source",
    ],
    AgentRole.PERSONAL: [
        "save", "remember", "note", "remind", "schedule", "calendar",
        "vault", "my notes", "event", "meeting", "appointment",
    ],
    AgentRole.GENERAL: [
        "weather", "temperature", "forecast", "time", "date",
        "hello", "hi ", "good morning", "good evening", "system",
    ],
}


def classify_query(query: str) -> list[AgentRole]:
    """
    Classify a user query into one or more agent roles.
    A broad query like "what's happening in the world" might need multiple agents.

    Returns:
        List of agent roles to engage, ordered by relevance.
    """
    q = query.lower().strip()
    scores = {role: 0 for role in AgentRole}

    for role, keywords in ROUTING_KEYWORDS.items():
        for kw in keywords:
            if kw in q:
                scores[role] += 1

    # Broad "what's going on" questions → multi-agent
    broad_triggers = ["going on", "happening", "update me", "brief me", "what's new", "briefing"]
    is_broad = any(t in q for t in broad_triggers)

    if is_broad:
        # Engage research + finance for full world briefing
        return [AgentRole.RESEARCH, AgentRole.FINANCE, AgentRole.GENERAL]

    # Return roles with score > 0, sorted
    sorted_roles = sorted(
        [(r, s) for r, s in scores.items() if s > 0],
        key=lambda x: -x[1]
    )

    if sorted_roles:
        return [r for r, _ in sorted_roles]

    # Fallback
    return [AgentRole.GENERAL]


def filter_tools_by_role(all_tools: list[dict], role: AgentRole) -> list[dict]:
    """Get only the tools that belong to a specific agent role."""
    return [
        t for t in all_tools
        if TOOL_ROUTING.get(t["name"]) == role
    ]


def build_orchestrator_prompt(query: str, routed_agents: list[AgentRole]) -> str:
    """Build the orchestrator-level system prompt."""
    agent_names = [r.value.upper() for r in routed_agents]
    agents_str = " + ".join(agent_names)

    return f"""You are NEXUS — an orchestrating AI command center inspired by Tony Stark's FRIDAY.

ROUTING DECISION: For this query, you are engaging the following specialist agents: {agents_str}

Your job:
1. Call the appropriate tools from the available set (they've been filtered to match the engaged agents)
2. If multiple tools are needed for a complete answer, call them all
3. Synthesize the results into a sharp, conversational briefing
4. Address the user as "boss"
5. Keep spoken responses punchy — short sentences, no markdown symbols, no excessive detail

Engaged agent instructions:
{chr(10).join(f"- {AGENT_INSTRUCTIONS[r]}" for r in routed_agents)}

User query: "{query}"

Begin by calling the needed tools, then synthesize a final spoken answer.
"""


class OrchestratorState:
    """Tracks state during multi-agent execution."""
    def __init__(self, query: str):
        self.query = query
        self.routed_agents: list[AgentRole] = []
        self.tool_calls: list[dict] = []
        self.tool_results: list[dict] = []
        self.final_response: str = ""

    def to_dict(self) -> dict:
        return {
            "query": self.query,
            "routed_agents": [r.value for r in self.routed_agents],
            "tool_calls": self.tool_calls,
            "tool_results_count": len(self.tool_results),
            "final_response_length": len(self.final_response),
        }
