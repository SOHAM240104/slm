"""Configuration for the research MCP server."""

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "research.db"
CHROMA_PATH = DATA_DIR / "chroma"
MEDIA_PATH = ROOT.parent / "web" / "assets" / "retention_trend.mp4"

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DB_PATH}")
CHROMA_DIR = os.getenv("CHROMA_PATH", str(CHROMA_PATH))

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gemini-3-flash-preview")
# Local open-source embeddings (all-MiniLM-L6-v2 via Chroma ONNX — no API key)
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
MCP_API_KEY = os.getenv("MCP_API_KEY", "")
PORT = int(os.getenv("PORT", "8001"))

MIN_EVIDENCE_COUNT = int(os.getenv("MIN_EVIDENCE_COUNT", "3"))
