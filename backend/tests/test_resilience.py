"""Unit tests for CircuitBreaker, retries, and timeouts in run_tool."""

import sys
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import CircuitBreaker, EventBus, HookRegistry, ToolRegistrar, run_tool


def test_circuit_breaker_opens_and_recovers():
    cb = CircuitBreaker(failure_threshold=2, recovery_seconds=0.05)
    assert cb.allow("api") is True
    assert cb.record_failure("api") == "closed"
    assert cb.record_failure("api") == "open"
    assert cb.allow("api") is False

    time.sleep(0.06)
    assert cb.allow("api") is True
    assert cb.get_state("api") == "half_open"
    cb.record_success("api")
    assert cb.get_state("api") == "closed"


def test_run_tool_retries_transient_failure():
    reg = ToolRegistrar()
    hooks = HookRegistry()
    bus = EventBus()
    state = {"calls": 0}

    @reg.register("flaky", "Succeeds on second try", {"properties": {}, "required": []})
    def flaky():
        state["calls"] += 1
        if state["calls"] == 1:
            raise ValueError("transient")
        return "recovered"

    res = run_tool("flaky", registry=reg, hooks=hooks, bus=bus, max_retries=2)
    assert res.ok is True
    assert res.output == "recovered"
    assert res.attempts == 2


def test_run_tool_timeout_and_breaker_block():
    reg = ToolRegistrar()
    hooks = HookRegistry()
    bus = EventBus()
    cb = CircuitBreaker(failure_threshold=1, recovery_seconds=60.0)

    @reg.register("slow", "Sleeps", {"properties": {}, "required": []})
    def slow():
        time.sleep(0.25)
        return "late"

    res = run_tool("slow", registry=reg, hooks=hooks, bus=bus, timeout_seconds=0.05, breaker=cb)
    assert res.ok is False
    assert "timed out" in (res.error or "").lower()
    assert cb.get_state("slow") == "open"

    blocked = run_tool("slow", registry=reg, hooks=hooks, bus=bus, breaker=cb)
    assert blocked.ok is False
    assert "circuit breaker is open" in (blocked.error or "").lower()
