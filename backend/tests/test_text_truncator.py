"""Unit tests for head/tail text truncation helper."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import truncate_head_tail


def test_truncate_head_tail_preserves_ends():
    assert truncate_head_tail("short", 100) == "short"
    text = "HEAD_" + ("x" * 100) + "_TAIL"
    out = truncate_head_tail(text, max_chars=20, head_ratio=0.5)
    assert out.startswith("HEAD_")
    assert out.endswith("_TAIL")
    assert "chars truncated" in out
