"""Unit tests for ToolAliasMap resolution and cycle safety."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import ToolAliasMap


def test_tool_alias_map_resolves_chains_and_avoids_cycles():
    aliases = ToolAliasMap({"ls": "list_dir", "dir": "ls"})
    assert aliases.resolve("dir") == "list_dir"
    assert aliases.resolve("unknown") == "unknown"

    aliases.add("a", "b")
    aliases.add("b", "a")
    assert aliases.resolve("a") in ("a", "b")
    assert aliases.remove("dir") is True
    assert aliases.resolve("dir") == "dir"
