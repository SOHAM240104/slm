#!/usr/bin/env bash
# Install visualization MCP dependencies for Cursor.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VENV="$ROOT/research-mcp/.venv"
PENROSE_DIR="$ROOT/viz-mcp/penrose-mcp"

echo "→ Python viz MCP packages (research venv)"
if [[ ! -d "$VENV" ]]; then
  python3 -m venv "$VENV"
fi
# shellcheck disable=SC1091
source "$VENV/bin/activate"
pip install -q -r "$ROOT/research-mcp/requirements.txt"
pip install -q mcp-graph-engine "git+https://github.com/isaacwasserman/mcp-vegalite-server.git"
mkdir -p "$ROOT/research-mcp/logs"

echo "→ Penrose MCP (Node)"
mkdir -p "$ROOT/viz-mcp"
if [[ ! -d "$PENROSE_DIR/.git" ]]; then
  git clone --depth 1 https://github.com/bmorphism/penrose-mcp.git "$PENROSE_DIR"
fi
(cd "$PENROSE_DIR" && npm install --silent)

echo "✓ Visualization MCPs ready"
echo "  Reload Cursor after updating .cursor/mcp.json"
