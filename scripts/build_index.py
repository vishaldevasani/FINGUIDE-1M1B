"""
Build the FAISS retrieval index from source documents.

Usage:
    python scripts/build_index.py

Reads every .pdf and .txt file under /documents (excluding the index/
subfolder itself), chunks it into overlapping windows, embeds each
chunk with IBM's Slate retrieval model, and writes:
    documents/index/faiss_index.bin
    documents/index/metadata.json

Run this once after dropping RBI / NPCI / government PDFs into
/documents, and again whenever that folder changes.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import faiss
import numpy as np
from dotenv import load_dotenv
from PyPDF2 import PdfReader

load_dotenv()

DOCUMENTS_DIR = os.path.join(os.path.dirname(__file__), "..", "documents")
INDEX_DIR = os.path.join(DOCUMENTS_DIR, "index")
CHUNK_SIZE = 800       # characters per chunk
CHUNK_OVERLAP = 150    # characters shared between consecutive chunks


def read_pdf(path: str) -> str:
    reader = PdfReader(path)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def read_txt(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="ignore") as fh:
        return fh.read()


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    text = " ".join(text.split())  # normalise whitespace
    chunks = []
    start = 0
    while start < len(text):
        end = start + size
        chunks.append(text[start:end])
        start = end - overlap
    return [c for c in chunks if len(c.strip()) > 40]


def load_documents() -> list[dict]:
    """Return a list of {"text": chunk, "source": filename} dicts."""
    records = []
    for filename in sorted(os.listdir(DOCUMENTS_DIR)):
        full_path = os.path.join(DOCUMENTS_DIR, filename)
        if not os.path.isfile(full_path):
            continue

        if filename.lower().endswith(".pdf"):
            raw_text = read_pdf(full_path)
        elif filename.lower().endswith(".txt"):
            raw_text = read_txt(full_path)
        else:
            continue

        for chunk in chunk_text(raw_text):
            records.append({"text": chunk, "source": filename})

    return records


def embed_chunks(records: list[dict]) -> np.ndarray:
    from sentence_transformers import SentenceTransformer

    print("Loading embedding model...")

    model = SentenceTransformer("all-MiniLM-L6-v2")

    texts = [r["text"] for r in records]

    vectors = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=True
    )

    return vectors.astype("float32")

def main():
    os.makedirs(INDEX_DIR, exist_ok=True)

    records = load_documents()
    if not records:
        print(
            f"No .pdf or .txt files found in {DOCUMENTS_DIR}. "
            "Add RBI / NPCI / government financial literacy documents there first."
        )
        return

    print(f"Loaded {len(records)} chunks from source documents. Embedding...")
    vectors = embed_chunks(records)

    dimension = vectors.shape[1]
    index = faiss.IndexFlatL2(dimension)
    index.add(vectors)

    faiss.write_index(index, os.path.join(INDEX_DIR, "faiss_index.bin"))
    with open(os.path.join(INDEX_DIR, "metadata.json"), "w", encoding="utf-8") as fh:
        json.dump(records, fh, ensure_ascii=False, indent=2)

    print(f"Index built: {len(records)} vectors of dimension {dimension}.")
    print(f"Saved to {INDEX_DIR}")


if __name__ == "__main__":
    main()
