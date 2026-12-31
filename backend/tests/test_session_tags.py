"""Unit tests for SessionTagStore labeling and filtering."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import SessionTagStore


def test_session_tag_store_add_find_and_remove():
    store = SessionTagStore()
    assert store.add("s1", "Backend", "bugfix", "backend") == ["backend", "bugfix"]
    assert store.add("s2", "backend") == ["backend"]
    assert store.find_by_tag("BACKEND") == ["s1", "s2"]
    assert store.remove("s1", "bugfix") is True
    assert store.get("s1") == ["backend"]
    assert store.remove("s1", "missing") is False
