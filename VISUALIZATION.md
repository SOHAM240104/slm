# Visualization MCPs for Research PoC

Use multiple chart MCPs alongside the **research** MCP. Research provides data; visualization MCPs render it.

## One-time setup

```bash
# Research venv + viz packages + Penrose MCP
bash scripts/setup_viz_mcps.sh

# Make vegalite launcher executable
chmod +x scripts/run_vegalite_mcp.sh

# Copy MCP config (if needed)
cp .cursor/mcp.json.example .cursor/mcp.json
# Edit tokens: research Bearer, fileops if used

# Start research server
cd research-mcp && source .venv/bin/activate && python server.py
```

Reload Cursor (**Developer: Reload Window**) after editing `.cursor/mcp.json`.

## MCP servers

| Server | Install | Best for |
|--------|---------|----------|
| **research** | Already in repo | Interviews, quotes, themes, reports |
| **antv-chart** | `npx @antv/mcp-server-chart` | Bar, line, radar, heatmap, pie (25+ types) |
| **vegalite** | pip via `setup_viz_mcps.sh` | Vega-Lite specs, PNG in chat |
| **penrose** | git clone + npm via setup script | Math/concept/journey diagrams |
| **graph-engine** | pip `mcp-graph-engine` | Networks, contradictions, D3 at :8765 |

## Routing guide

```
Research data type          →  Visualization MCP
─────────────────────────────────────────────────
theme_timeline, KPIs        →  antv-chart or vegalite
compare_projects counts     →  antv-chart (bar) or vegalite
find_contradictions         →  graph-engine
build_journey_map           →  penrose (concept) or antv-chart (timeline)
list_themes quote counts    →  antv-chart (bar/radar)
```

Cursor rule **research-visualization** (`.cursor/rules/research-visualization.mdc`) teaches the agent this routing automatically.

## Test in Cursor (Agent chat)

### 1. Data only
```
Use research list_themes for project Onboarding.
```

### 2. AntV chart
```
Use research theme_timeline for Search, then antv-chart to plot theme counts over time.
```

### 3. Vega-Lite
```
Use research search_quotes for "password reset", save the tag counts, then vegalite visualize_data as a bar chart.
```

### 4. Graph network
```
Use research find_contradictions for Checkout, then graph-engine to build a graph of conflicting speakers. Open http://localhost:8765 to view.
```

### 5. Penrose diagram
```
Use research build_journey_map for Onboarding, then penrose to sketch a conceptual journey diagram from the stages.
```

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `research` red in MCP | Start `python server.py` in research-mcp; check Bearer token |
| `vegalite` fails | Run `bash scripts/setup_viz_mcps.sh`; ensure `research-mcp/logs/` exists |
| `penrose` fails | Run setup script; check `viz-mcp/penrose-mcp/build/index.js` exists |
| `graph-engine` fails | `pip install mcp-graph-engine` in research venv |
| Chart not visible in chat | Ask for PNG output (vegalite `--output_type png`); AntV may return image URLs |
| Port 8765 in use | Set `VIS_PORT` in graph-engine env in mcp.json |

## Files

- `.cursor/mcp.json` — Cursor MCP config (gitignored; copy from `.cursor/mcp.json.example`)
- `scripts/setup_viz_mcps.sh` — installs Python + Penrose viz deps
- `scripts/run_vegalite_mcp.sh` — vegalite launcher (creates logs dir)
- `.cursor/rules/research-visualization.mdc` — agent routing rule
