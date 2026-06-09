"""File-ops MCP server. Remote streamable-http (local stdio commented below)."""

import os
import sys
from pathlib import Path

import uvicorn
from mcp.server.fastmcp import FastMCP
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse

# stateless_http=True required for remote / multi-client deploys
mcp = FastMCP(
    "fileops",
    instructions="File operations on your Mac. Use absolute paths.",
    stateless_http=True,
    host="0.0.0.0",
    port=int(os.getenv("PORT", "8000")),
)

# Simple Bearer token auth — set MCP_API_KEY when starting the server
API_KEY = os.getenv("MCP_API_KEY")


class BearerTokenMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        if API_KEY and request.url.path.startswith("/mcp"):
            if request.method == "OPTIONS":
                return await call_next(request)
            auth = request.headers.get("Authorization", "")
            if auth != f"Bearer {API_KEY}":
                return JSONResponse({"error": "unauthorized"}, status_code=401)
        return await call_next(request)


def resolve_path(path: str) -> Path:
    """Expand ~ and resolve to an absolute path anywhere on the system."""
    return Path(path).expanduser().resolve()


# ── Tools ──────────────────────────────────────────────────────────────


@mcp.tool()
def list_files(folder: str = ".") -> str:
    """List files and folders. Use absolute paths (e.g. /Users/soham/Desktop)."""
    target = resolve_path(folder)
    if not target.is_dir():
        return f"Error: '{folder}' is not a folder"
    lines = []
    for item in sorted(target.iterdir()):
        tag = "dir" if item.is_dir() else "file"
        lines.append(f"[{tag}] {item.name}")
    return "\n".join(lines) if lines else "(empty folder)"


@mcp.tool()
def read_file(path: str) -> str:
    """Read a text file. Use absolute paths (e.g. /Users/soham/Documents/notes.txt)."""
    target = resolve_path(path)
    if not target.is_file():
        return f"Error: '{path}' is not a file"
    return target.read_text(encoding="utf-8")


@mcp.tool()
def write_file(path: str, content: str) -> str:
    """Create or overwrite a text file. Use absolute paths."""
    target = resolve_path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"Saved: {path}"


@mcp.tool()
def delete_file(path: str) -> str:
    """Delete a file. Use absolute paths."""
    target = resolve_path(path)
    if not target.is_file():
        return f"Error: '{path}' is not a file"
    target.unlink()
    return f"Deleted: {path}"


# ── Resources (read-only context) ──────────────────────────────────────


@mcp.resource("fileops://about")
def about() -> str:
    """What this server can do."""
    return (
        "Fileops MCP server\n"
        "- Tools: list_files, read_file, write_file, delete_file\n"
        "- Resources: file://{path} to read a file as context\n"
        "- Prompts: summarize_path, audit_folder"
    )


@mcp.resource("file://{path}")
def file_resource(path: str) -> str:
    """Read a file as MCP context. Use absolute paths."""
    target = resolve_path(path)
    if not target.is_file():
        raise ValueError(f"Not a file: {path}")
    return target.read_text(encoding="utf-8", errors="replace")


# ── Prompts (reusable templates) ───────────────────────────────────────


@mcp.prompt(title="Summarize path")
def summarize_path(path: str) -> str:
    """Read and summarize a file or folder accurately."""
    target = resolve_path(path.strip())

    if target.is_file():
        return (
            f"Summarize this file accurately: {target}\n"
            "Use read_file (or appropriate tools). Include purpose, key points, and structure."
        )

    return (
        f"Summarize everything under: {target}\n"
        "Steps: 1) list_files recursively 2) read_file on each text file "
        "3) note binary/docx files you cannot read 4) produce an accurate summary."
    )


@mcp.prompt(title="Audit folder")
def audit_folder(path: str) -> str:
    """Find large, old, or duplicate files in a folder."""
    return (
        f"Audit the folder at {resolve_path(path)}. "
        "Use list_files and read_file tools to explore it. "
        "Report large files, clutter, and anything that looks safe to delete."
    )


if __name__ == "__main__":
    transport = os.getenv("MCP_TRANSPORT", "streamable-http")

    # ── LOCAL / Inspector STDIO ───────────────────────────────────────
    # MCP_TRANSPORT=stdio python server.py
    # Inspector: npx @modelcontextprotocol/inspector python server.py
    #   (set MCP_TRANSPORT=stdio in Inspector env, or use Streamable HTTP below)
    if transport == "stdio":
        mcp.run(transport="stdio")

    # ── REMOTE (default) ──────────────────────────────────────────────
    # Start: MCP_API_KEY=your-token python server.py
    # Inspector: Transport = Streamable HTTP → http://localhost:8000/mcp + Bearer header
    # Cursor .cursor/mcp.json sends: Authorization: Bearer <same token>
    if API_KEY:
        print("Auth: Bearer token required", file=sys.stderr, flush=True)
    else:
        print("Auth: disabled (set MCP_API_KEY to enable)", file=sys.stderr, flush=True)

    print(f"Remote MCP server: http://0.0.0.0:{mcp.settings.port}/mcp", file=sys.stderr, flush=True)

    app = mcp.streamable_http_app()
    app.add_middleware(BearerTokenMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    uvicorn.run(app, host=mcp.settings.host, port=mcp.settings.port)
