"""Local open-source embedding model (no API key required)."""

from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

from config import EMBEDDING_MODEL

# Chroma DefaultEmbeddingFunction uses all-MiniLM-L6-v2 (ONNX, runs locally).
_cached_ef = None


def get_embedding_function():
    global _cached_ef
    if _cached_ef is None:
        _cached_ef = DefaultEmbeddingFunction()
    return _cached_ef


def embedding_model_name() -> str:
    return EMBEDDING_MODEL
