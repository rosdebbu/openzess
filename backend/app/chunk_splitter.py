"""
Zero-dependency overlapping text chunk splitter for RAG indexing in Openzess.
"""

from typing import List


def split_chunks(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    """Split `text` into chunks of up to `chunk_size` chars with `overlap`."""
    content = text or ""
    if not content:
        return []
    size = max(1, chunk_size)
    ov = max(0, min(overlap, size - 1))
    step = size - ov
    chunks: List[str] = []
    start = 0
    while start < len(content):
        chunks.append(content[start : start + size])
        if start + size >= len(content):
            break
        start += step
    return chunks
