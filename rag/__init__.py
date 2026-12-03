"""Local RAG pipeline helpers for the demo app."""

from rag.formatting import format_response
from rag.pipeline import build_query_engine

__all__ = ["build_query_engine", "format_response"]
