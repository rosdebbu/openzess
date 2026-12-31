"""Unit tests for unified_diff_preview helper."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import unified_diff_preview


def test_unified_diff_preview_shows_changes():
    diff = unified_diff_preview("line1\nold\n", "line1\nnew\n", filename="demo.txt")
    assert "--- a/demo.txt" in diff
    assert "+++ b/demo.txt" in diff
    assert "-old" in diff
    assert "+new" in diff
    assert unified_diff_preview("same\n", "same\n") == ""
