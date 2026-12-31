"""Unit tests for HarnessMetrics per-tool latency and error aggregation."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import EventBus, HarnessMetrics, HookRegistry, ToolRegistrar, run_tool


def test_harness_metrics_aggregates_calls_errors_and_latencies():
    bus = EventBus()
    reg = ToolRegistrar()
    hooks = HookRegistry()
    metrics = HarnessMetrics()
    detach = metrics.attach(bus=bus, scope="m1")

    @reg.register("ok", "Always succeeds", {"properties": {}, "required": []})
    def ok():
        return 1

    @reg.register("bad", "Always fails", {"properties": {}, "required": []})
    def bad():
        raise RuntimeError("boom")

    run_tool("ok", registry=reg, hooks=hooks, bus=bus)
    run_tool("ok", registry=reg, hooks=hooks, bus=bus)
    run_tool("bad", registry=reg, hooks=hooks, bus=bus)

    snap = metrics.summary()
    assert snap["ok"]["calls"] == 2
    assert snap["ok"]["errors"] == 0
    assert snap["ok"]["success_rate"] == 1.0
    assert snap["ok"]["avg_ms"] >= 0.0
    assert snap["bad"]["errors"] == 1
    assert snap["bad"]["success_rate"] == 0.0

    detach()
    metrics.reset()
    assert metrics.summary() == {}
