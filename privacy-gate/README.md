# Privacy Gate

Local Ollama SLM guardrail → redact/block → Gemini.

```
User → Ollama SLM → redact/block → Gemini → reply
```

## Run

```bash
cd privacy-gate
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

ollama serve
ollama pull qwen2.5-coder:3b

cp .env.example .env   # set GEMINI_API_KEY
uvicorn app.main:app --host 0.0.0.0 --port 8080
```

Open **http://localhost:8080/chat**

## API

| Endpoint | Description |
|----------|-------------|
| `GET /health` | Ollama + Gemini status |
| `POST /v1/intercept` | `{"text":"..."}` — guardrail only |
| `POST /v1/chat` | `{"messages":[{"role":"user","content":"..."}]}` |
| `GET /chat` | Chat UI |

Returns **503** if Ollama or Gemini is not configured.

## AgentOps (optional)

Set `AGENTOPS_API_KEY` in `.env`. Each `/v1/chat` and `/v1/intercept` creates a trace with `privacy_gate.redacted_text` and `privacy_gate.redacted_query`.

**Cursor MCP** — read traces from chat:

```bash
chmod +x privacy-gate/scripts/setup_mcp.sh
./privacy-gate/scripts/setup_mcp.sh   # writes ../.cursor/mcp.json
```

Restart Cursor. Tools: `get_complete_trace`, `get_trace`, `get_span` (need `trace_id` from [app.agentops.ai](https://app.agentops.ai)).

Template: `.cursor/mcp.json.example`
