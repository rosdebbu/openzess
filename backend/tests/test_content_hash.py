"""Unit tests for deterministic ContentHasher digests."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import hash_json, hash_text


def test_hash_text_and_hash_json_are_deterministic():
    assert len(hash_text("hello", length=12)) == 12
    assert hash_text("hello") == hash_text("hello")
    assert hash_json({"b": 2, "a": 1}) == hash_json({"a": 1, "b": 2})
