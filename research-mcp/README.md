# Research MCP PoC

Looppanel-inspired qualitative research repository with MCP tools and agentic workflows.

## Architecture

```
research-mcp/     Python layer (DB, search, tools, agents, MCP server)
scripts/          Data seeding
web/assets/       Mock media and chart assets
```

**AI clients** (Cursor, Claude Desktop) connect to the MCP server over HTTP or stdio.

## Quick start

```bash
# 1. Create venv and install deps
cd research-mcp
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Seed synthetic data (30+ interviews, quotes, Chroma index)
cd ..
python scripts/seed_research_data.py

# 3. Start MCP server (port 8001)
cd research-mcp
cp .env.example .env   # add GOOGLE_API_KEY from aistudio.google.com
MCP_API_KEY=dev-token python server.py
```

## MCP tools

| Tool | Description |
|------|-------------|
| `search_projects` | Find projects by name |
| `search_interviews` | Filter transcripts by project/participant/keyword |
| `get_transcript` | Full transcript + segments + annotations |
| `search_quotes` | Keyword/tag quote search |
| `semantic_search` | Hybrid vector + FTS search |
| `compare_interviews` | Side-by-side transcript comparison |
| `generate_summary` | Grounded LLM summary |
| `create_report` | Markdown research report |
| `list_themes` | Theme tags with quote counts |
| `get_clip` | Video clip metadata + timestamps |
| `compare_projects` | Cross-project thematic diff |
| `generate_personas` | Evidence-backed personas |
| `build_journey_map` | Customer journey from transcripts |
| `find_contradictions` | Conflicting user statements |
| `recommend_improvements` | Ranked product recommendations |
| `generate_prd_section` | PRD section with citations |
| `prioritize_features` | Feature ranking by frequency/sentiment |
| `theme_timeline` | Theme frequency over time |

## Agentic MCP prompts

- `research_analyst` — full analysis pipeline with citations
- `pain_points_by_project` — theme + semantic + clip workflow
- `cross_project_comparison` — compare two projects

## Cursor MCP config

Add to `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "research": {
      "url": "http://localhost:8001/mcp",
      "headers": {
        "Authorization": "Bearer dev-token"
      }
    }
  }
}
```

## Claude Desktop config

```json
{
  "mcpServers": {
    "research": {
      "command": "python",
      "args": ["/absolute/path/to/research-mcp/server.py"],
      "env": {
        "MCP_TRANSPORT": "stdio",
        "GOOGLE_API_KEY": "your-key"
      }
    }
  }
}
```

## Demo prompts

See [`research-mcp/demo_prompts.md`](demo_prompts.md).

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `GOOGLE_API_KEY` | — | Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey) (free tier) |
| `LLM_MODEL` | `gemini-3-flash-preview` | Gemini 3 model for summaries/reports |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Local open-source embeddings (no API key) |
| `MCP_API_KEY` | — | Bearer token for MCP HTTP auth |
| `PORT` | `8001` | MCP server port |

## Data model

SQLite schema modeled on Looppanel tables: `workspaces`, `projects`, `transcripts`, `annotations`, `tags`, `insights`, `summaries`, plus `transcript_chunks` for vector search.

Synthetic seed: 4 projects (Payments, Onboarding, Search, Checkout), 30+ interviews, 200+ quotes, pre-indexed in Chroma.
