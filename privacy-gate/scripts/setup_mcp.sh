#!/usr/bin/env bash
# Write .cursor/mcp.json from privacy-gate/.env (AgentOps MCP for Cursor)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
ENV="$ROOT/privacy-gate/.env"
OUT="$ROOT/.cursor/mcp.json"
KEY="$(grep -E '^AGENTOPS_API_KEY=' "$ENV" | cut -d= -f2- | tr -d '\r' || true)"

[[ -n "$KEY" ]] || { echo "Set AGENTOPS_API_KEY in privacy-gate/.env" >&2; exit 1; }

mkdir -p "$(dirname "$OUT")"
python3 -c "
import json, os
path = os.environ['OUT']
with open(path, 'w') as f:
    json.dump({'mcpServers': {'agentops': {
        'command': 'npx', 'args': ['-y', 'agentops-mcp'],
        'env': {'AGENTOPS_API_KEY': os.environ['KEY']},
    }}}, f, indent=2)
    f.write('\n')
print('Wrote', path)
" OUT="$OUT" KEY="$KEY"

echo "Restart Cursor to load AgentOps MCP."
