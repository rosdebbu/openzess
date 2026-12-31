"""Unit tests for overlapping RAG ChunkSplitter."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import split_chunks


def test_split_chunks_with_overlap():
    assert split_chunks("") == []
    chunks = split_chunks("0123456789", chunk_size=4, overlap=2)
    assert chunks == ["0123", "2345", "4567", "6789"]
