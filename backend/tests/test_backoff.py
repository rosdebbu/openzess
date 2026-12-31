"""Unit tests for exponential backoff helper."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import compute_backoff


def test_compute_backoff_exponential_and_cap():
    assert compute_backoff(1, base_seconds=0.5, factor=2.0, max_seconds=5.0) == 0.5
    assert compute_backoff(2, base_seconds=0.5, factor=2.0, max_seconds=5.0) == 1.0
    assert compute_backoff(3, base_seconds=0.5, factor=2.0, max_seconds=5.0) == 2.0
    assert compute_backoff(10, base_seconds=0.5, factor=2.0, max_seconds=3.0) == 3.0


def test_compute_backoff_with_jitter_stays_bounded():
    for _ in range(20):
        delay = compute_backoff(2, base_seconds=1.0, factor=2.0, max_seconds=10.0, jitter=0.25)
        assert 2.0 <= delay <= 2.5


def test_run_tool_retries_with_backoff():
    from app.harness import EventBus, HookRegistry, ToolRegistrar, run_tool

    reg = ToolRegistrar()
    state = {"calls": 0}

    @reg.register("flaky_backoff", "Fails once", {"properties": {}, "required": []})
    def flaky_backoff():
        state["calls"] += 1
        if state["calls"] == 1:
            raise RuntimeError("503 temporarily unavailable")
        return "ok"

    res = run_tool(
        "flaky_backoff",
        registry=reg,
        hooks=HookRegistry(),
        bus=EventBus(),
        max_retries=2,
        retry_base_seconds=0.01,
    )
    assert res.ok is True
    assert res.output == "ok"
    assert res.attempts == 2
