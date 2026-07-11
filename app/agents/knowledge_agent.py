"""
Knowledge Retrieval Agent.

Pulls grounded context from the FAISS-indexed RBI / NPCI / government
documents before any answer is generated, so Granite explains concepts
using trusted source material rather than parametric memory alone.
"""

from flask import current_app

from app.services.rag_service import build_context_block


def retrieve_context(query: str) -> str:
    top_k = current_app.config.get("RAG_TOP_K", 4)
    return build_context_block(query, top_k=top_k)
