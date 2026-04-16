# NEXUS — Multi-Agent AI Command Center

> *"Good evening, boss. NEXUS online and ready."*

A Tony Stark FRIDAY-inspired **multi-agent AI command center** that orchestrates 4 specialist agents across 24 tools to handle real-time world information, markets, research, personal notes, and scheduling — all through a voice-driven cinematic HUD.

Built with the **2026 agentic-AI stack**: Model Context Protocol (MCP), LangGraph-style orchestration, Gemini/Claude LLMs with tool calling, and a real-time WebSocket-streamed HUD dashboard.

![Status](https://img.shields.io/badge/status-operational-00ff88) ![MCP](https://img.shields.io/badge/MCP-v2026.04-5ddcff) ![Agents](https://img.shields.io/badge/agents-4%20specialist-ffb547) ![Tools](https://img.shields.io/badge/tools-24-ff4fc7)

---

## ✨ What makes this project different

Most "AI assistant" projects call one LLM + a single API. NEXUS is a **distributed multi-agent system** using the same protocols (MCP, A2A-style routing) that enterprises are standardizing on in 2026:

- **4 specialist agents** — Research, Finance, Personal, General — each with their own tool scope and personality
- **Orchestrator-router pattern** — queries are classified, routed to relevant agents, results are synthesized
- **Model Context Protocol (MCP)** — the same protocol Anthropic, OpenAI, Google, Microsoft are all building on
- **24 production tools** across 8 domains
- **Voice-first interface** with Web Speech API (STT + TTS)
- **Cinematic HUD** with live process log, reactive audio visualizer, agent-activity cards, typewriter responses, and a boot sequence

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    BROWSER (localhost:8001)                  │
│  ┌──────────────┐  ┌─────────────────┐  ┌───────────────┐  │
│  │ Process Log  │  │  Voice + Chat   │  │ Live Intel    │  │
│  │ (real-time)  │  │  + Audio Viz    │  │ Cards         │  │
│  └──────────────┘  └─────────────────┘  └───────────────┘  │
└───────────────────────────┬─────────────────────────────────┘
                            │ WebSocket (streaming events)
                            ▼
┌─────────────────────────────────────────────────────────────┐
│            AGENT SERVER (FastAPI, localhost:8001)            │
│  ┌─────────────────────────────────────────────────────┐   │
│  │         MULTI-AGENT ORCHESTRATOR                     │   │
│  │  ┌──────────────────────────────────────────────┐   │   │
│  │  │ 1. Classify query                             │   │   │
│  │  │ 2. Route to specialist agent(s)               │   │   │
│  │  │ 3. Filter tools by agent role                 │   │   │
│  │  │ 4. Execute with LLM + tools                   │   │   │
│  │  │ 5. Synthesize response                        │   │   │
│  │  └──────────────────────────────────────────────┘   │   │
│  │                                                      │   │
│  │  AGENTS:  [RESEARCH]  [FINANCE]  [PERSONAL]  [GENERAL]  │
│  └─────────────────────────────────────────────────────┘   │
│                                                              │
│  LLM: Gemini (free) or Claude (via AICredits)               │
└───────────────────────────┬─────────────────────────────────┘
                            │ MCP Protocol (SSE)
                            ▼
┌─────────────────────────────────────────────────────────────┐
│              MCP SERVER (FastMCP, localhost:8000)            │
│                                                              │
│  24 TOOLS across 8 domains:                                 │
│                                                              │
│  📰 NEWS     (4 tools)  world · tech · india · business     │
│  🌤  WEATHER  (2 tools)  current · forecast                  │
│  📈 STOCKS   (3 tools)  price · market_status · crypto      │
│  🔍 SEARCH   (1 tool)   web                                 │
│  ⚙  SYSTEM   (3 tools)  time · sysinfo · greeting           │
│  📝 VAULT    (4 tools)  save · read · list · search         │
│  💾 GITHUB   (4 tools)  user · repo · trending · search     │
│  📅 CALENDAR (3 tools)  add · list · remove                 │
└─────────────────────────────────────────────────────────────┘
```

### Agent routing in action

When you say *"What's happening in the world?"*:

```
Query → Classifier detects "what's going on" pattern → broad briefing
       │
       ├─→ [RESEARCH]  get_world_news()        ┐
       ├─→ [FINANCE]   get_market_status()     ├─→ Synthesizer
       └─→ [GENERAL]   (fallback if needed)    ┘    │
                                                    ▼
                              "Good evening boss. Markets closed mixed —
                               S&P up 0.8%, tech leading. In world news,
                               ceasefire talks continue in the Middle East,
                               China's economy grew faster than expected..."
```

---

## 🚀 Quick Start

### Prerequisites
- **Python 3.11+** — [python.org/downloads](https://www.python.org/downloads/)
- **uv** (fast package manager):
  - Windows: `powershell -c "irm https://astral.sh/uv/install.ps1 | iex"`
  - Mac/Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`
- **Gemini API key** (free) — [aistudio.google.com/apikey](https://aistudio.google.com/apikey)
- **Chrome** browser (best voice support)

### Setup (5 minutes)

```bash
# 1. Install dependencies
uv sync

# 2. Copy env and add your Gemini key
cp .env.example .env
# Edit .env → paste your GOOGLE_API_KEY

# 3. Run the MCP server (Terminal 1)
uv run python server.py

# 4. Run the agent server (Terminal 2)
uv run python agent_server.py

# 5. Open http://127.0.0.1:8001 in Chrome
```

### Optional: Premium mode with Claude

NEXUS supports Claude Sonnet 4 via the Anthropic API or UPI-friendly gateways like AICredits.in.

In your `.env`:
```
LLM_PROVIDER=claude
AICREDITS_API_KEY=your_key
ANTHROPIC_BASE_URL=https://api.aicredits.in/anthropic
```

---

## 🎤 Using NEXUS

### Voice
- **Hold SPACE** (or the voice button) → speak → release
- Or click to toggle

### Text
- Type into the input at the bottom, or press `/` to focus it

### Try these commands

| Command | What happens |
|---------|-------------|
| "What's happening in the world?" | Multi-agent briefing: news + markets + context |
| "How are Indian markets today?" | Finance agent → Nifty, Sensex, top movers |
| "Save a note called 'AI research ideas' with content: explore multi-agent frameworks" | Personal agent → Obsidian vault |
| "List my notes" | Personal agent → vault contents |
| "What's trending on GitHub in Python?" | Research agent → GitHub trending API |
| "Weather in Mumbai" | General agent → wttr.in |
| "Remind me about the ML project tomorrow 3pm" | Personal agent → calendar event |
| "Bitcoin price" | Finance agent → yfinance |
| "Search for latest on agentic AI" | Research agent → web search |

---

## 📁 Project Structure

```
nexus/
├── server.py                    # MCP server entry (port 8000)
├── agent_server.py              # FastAPI + WebSocket agent server (port 8001)
├── pyproject.toml
├── .env.example
│
├── nexus/                       # Main Python package
│   ├── agent/
│   │   ├── orchestrator.py      # Multi-agent router + classifier
│   │   ├── llm.py               # Gemini + Claude LLM clients
│   │   └── mcp_client.py        # Connects to MCP server
│   │
│   └── tools/                   # 24 MCP tools
│       ├── news.py              # World / tech / India / business
│       ├── weather.py           # Current + forecast (wttr.in)
│       ├── stocks.py            # Stocks / markets / crypto (yfinance)
│       ├── search.py            # Web search (DuckDuckGo)
│       ├── system.py            # Time / sysinfo / greeting
│       ├── vault.py             # Obsidian vault (local markdown)
│       ├── github.py            # GitHub API (public)
│       └── calendar.py          # Local event storage (JSON)
│
└── frontend/                    # Cinematic HUD
    ├── index.html               # 3-column command center layout
    ├── styles.css               # Tony Stark aesthetic (cyan/amber/magenta)
    └── app.js                   # Voice · WebSocket · audio viz · typewriter · boot
```

---

## 🔧 Tech Stack

| Layer | Tech | Why |
|-------|------|-----|
| MCP Protocol | FastMCP | Industry standard for LLM↔tool comms in 2026 |
| Backend | FastAPI + WebSockets | Async, streaming, production-grade |
| LLM (free) | Google Gemini 2.5 Flash-Lite | 1000 free requests/day |
| LLM (premium) | Anthropic Claude Sonnet 4 | Best-in-class reasoning |
| Orchestration | Custom LangGraph-style router | Classify → route → synthesize |
| Voice STT/TTS | Web Speech API (browser) | Zero API cost |
| Data sources | yfinance, RSS, wttr.in, DuckDuckGo, GitHub public API | Zero API cost |
| Frontend | Vanilla JS + Canvas + CSS | Zero-framework, fast |

---

## 🎓 Technical Highlights

- **Tool schema conversion** — MCP tool schemas are programmatically transformed to Gemini function declarations and Anthropic tool definitions
- **Agent-scoped tool filtering** — each specialist agent only sees tools relevant to its domain, reducing hallucination and token usage
- **Streaming event protocol** — WebSocket events (`agent_route`, `tool_call`, `tool_result`, `text`, `done`) enable real-time UI updates
- **Keyword + pattern classification** — lightweight heuristic router classifies queries into agents without a round-trip to the LLM
- **Graceful provider fallback** — swap between Gemini (free) and Claude (premium) via env variable
- **Local-first storage** — Obsidian vault and calendar stored as plain files on disk (privacy-respecting)

---

## 📝 License

MIT — build, fork, remix freely.

---

*Built with ❤️ for the boss.*
