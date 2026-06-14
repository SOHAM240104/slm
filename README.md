# Research MCP PoC

Looppanel-inspired qualitative research repository with **MCP tools** and **agentic workflows**.

## Setup

```bash
cd research-mcp
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cd ..
python scripts/seed_research_data.py
```

## Run

```bash
# MCP server (port 8001)
cd research-mcp && MCP_API_KEY=dev-token python server.py
```

## Docs

- [research-mcp/README.md](research-mcp/README.md) — tools, MCP config, architecture
- [research-mcp/demo_prompts.md](research-mcp/demo_prompts.md) — test prompts for Cursor/Claude
- [VISUALIZATION.md](VISUALIZATION.md) — chart MCP setup (AntV, Vega-Lite, Penrose, Graph Engine)

## What's included

- **31 synthetic interviews** across Payments, Onboarding, Search, Checkout
- **101 annotated quotes** with timestamps and theme tags
- **18 MCP tools** + 3 agentic prompts
- **8 wow features** (personas, journey map, contradictions, PRD, etc.)
