"""
Retrieval-Augmented Generation service.

Embeddings come from IBM's Slate retrieval model via watsonx.ai;
vectors are indexed with FAISS for fast local similarity search.
Source documents live under /documents (RBI, NPCI, government PDFs,
etc.) and are chunked at ingest time by scripts/build_index.py.
"""

import json
import logging
import os

import numpy as np

logger = logging.getLogger(__name__)

_index = None
_metadata = None
_model = None


def _load_index(app_config):
    global _index, _metadata
    if _index is not None:
        return _index, _metadata

    index_path = app_config["FAISS_INDEX_PATH"]
    meta_path = app_config["FAISS_METADATA_PATH"]

    if not os.path.exists(index_path) or not os.path.exists(meta_path):
        logger.warning(
            "FAISS index not found at %s — run scripts/build_index.py first. "
            "Retrieval will return an empty context until then.",
            index_path,
        )
        return None, []

    try:
        import faiss

        _index = faiss.read_index(index_path)
        with open(meta_path, "r", encoding="utf-8") as fh:
            _metadata = json.load(fh)
        return _index, _metadata
    except Exception:
        logger.exception("Failed to load FAISS index/metadata — retrieval will return an empty context.")
        _index, _metadata = None, []
        return None, []


def _embed_query(query: str) -> np.ndarray:
    """
    Embed a query using the same SentenceTransformer model
    used while building the FAISS index.
    """
    from sentence_transformers import SentenceTransformer

    global _model

    if _model is None:
        logger.info("Loading embedding model (sentence-transformers/all-MiniLM-L6-v2)...")
        _model = SentenceTransformer(
            "sentence-transformers/all-MiniLM-L6-v2"
        )

    vector = _model.encode(
        query,
        convert_to_numpy=True,
        normalize_embeddings=True,
    )

    return np.array([vector], dtype="float32")

def retrieve(query: str, top_k: int = 4) -> list[dict]:
    """
    Return the top_k most relevant document chunks for `query`.

    Each result is a dict: {"text": ..., "source": ..., "score": ...}
    """
    from flask import current_app

    index, metadata = _load_index(current_app.config)
    if index is None:
        return []

    try:
        query_vector = _embed_query(query)
        distances, indices = index.search(query_vector, top_k)

        results = []
        for rank, idx in enumerate(indices[0]):
            if idx < 0 or idx >= len(metadata):
                continue
            chunk = metadata[idx]
            results.append(
                {
                    "text": chunk["text"],
                    "source": chunk.get("source", "unknown"),
                    "score": float(distances[0][rank]),
                }
            )
        return results
    except Exception:
        logger.exception("RAG retrieval failed for query %r — continuing without context.", query[:80])
        return []


def build_context_block(query: str, top_k: int = 4) -> str:
    """Format retrieved chunks into a context block for prompt injection."""
    chunks = retrieve(query, top_k)
    if not chunks:
        return "No supporting documents were retrieved for this query."

    lines = []
    for i, chunk in enumerate(chunks, start=1):
        lines.append(f"[Source {i}: {chunk['source']}]\n{chunk['text']}")
    return "\n\n".join(lines)
