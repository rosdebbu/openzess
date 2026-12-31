"""Unit tests for topological plugin dependency resolution."""

import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import DependencyCycleError, MissingDependencyError, resolve_load_order


def test_resolve_load_order_topological():
    deps = {
        "ui": ["agent", "tools"],
        "agent": ["llm"],
        "tools": ["llm"],
        "llm": [],
    }
    order = resolve_load_order(deps)
    assert order.index("llm") < order.index("agent")
    assert order.index("llm") < order.index("tools")
    assert order.index("agent") < order.index("ui")
    assert order.index("tools") < order.index("ui")


def test_resolve_load_order_detects_missing_and_cycles():
    with pytest.raises(MissingDependencyError):
        resolve_load_order({"plugin_a": ["nonexistent"]})

    assert resolve_load_order({"plugin_a": ["nonexistent"]}, strict=False) == ["plugin_a"]

    with pytest.raises(DependencyCycleError):
        resolve_load_order({"a": ["b"], "b": ["a"]})
