"""Unit tests for ephemeral KeyValueStore with TTL."""

import sys
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import KeyValueStore


def test_kv_store_set_get_ttl_and_delete():
    kv = KeyValueStore()
    kv.set("k", "v")
    assert kv.get("k") == "v"
    assert kv.delete("k") is True
    assert kv.get("k", "fallback") == "fallback"

    kv.set("tmp", 123, ttl_seconds=0.05)
    time.sleep(0.1)
    assert kv.get("tmp") is None
