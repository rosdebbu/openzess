"""Unit tests for deterministic build_tool_manifest export."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import ToolRegistrar, build_tool_manifest


def test_build_tool_manifest_is_sorted_and_filtered():
    reg = ToolRegistrar()
    reg._current_source = "fs.py"

    @reg.register("zeta", "Last tool", {"properties": {}, "required": ["path"]})
    def zeta(path: str):
        return path

    @reg.register("alpha", "First tool", {"properties": {}, "required": []})
    def alpha():
        return "a"

    manifest = build_tool_manifest(reg)
    assert manifest["count"] == 2
    assert [t["name"] for t in manifest["tools"]] == ["alpha", "zeta"]
    assert manifest["tools"][1]["source"] == "fs.py"
    assert manifest["tools"][1]["required"] == ["path"]

    scoped = build_tool_manifest(reg, deny=["zeta"])
    assert [t["name"] for t in scoped["tools"]] == ["alpha"]
