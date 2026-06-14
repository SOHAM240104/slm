#!/usr/bin/env bash
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$ROOT/research-mcp/logs"
exec "$ROOT/research-mcp/.venv/bin/mcp_server_vegalite" --output_type png "$@"
