"""Unit tests for ToolDeprecationRegistry."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import ToolDeprecationRegistry


def test_tool_deprecation_notice():
    reg = ToolDeprecationRegistry()
    reg.mark_deprecated("old_read", replacement="read_file", reason="Use unified API.")
    notice = reg.get_notice("old_read")
    assert notice is not None
    assert "read_file" in notice
    assert "Use unified API." in notice
    assert reg.get_notice("read_file") is None
