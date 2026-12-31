"""Unit tests for bounded concurrent run_tools_parallel dispatcher."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import EventBus, HookRegistry, ToolRegistrar, run_tools_parallel


def test_run_tools_parallel_preserves_order_and_isolates_errors():
    reg = ToolRegistrar()

    @reg.register("double", "Doubles int", {"properties": {}, "required": ["x"]})
    def double(x: int) -> int:
        return x * 2

    @reg.register("fail", "Always fails", {"properties": {}, "required": []})
    def fail():
        raise ValueError("oops")

    calls = [("double", {"x": 2}), ("fail", {}), ("double", {"x": 5})]
    results = run_tools_parallel(
        calls,
        max_workers=3,
        tool_kwargs={"registry": reg, "hooks": HookRegistry(), "bus": EventBus()},
    )
    assert len(results) == 3
    assert results[0].ok is True and results[0].output == 4
    assert results[1].ok is False and results[1].error == "oops"
    assert results[2].ok is True and results[2].output == 10
    assert run_tools_parallel([]) == []
