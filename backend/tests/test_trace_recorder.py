"""Unit tests for TraceRecorder session event capture and JSONL export."""

import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import EventBus, HookRegistry, ToolRegistrar, TraceRecorder, run_tool


def test_trace_recorder_captures_run_tool_and_exports_jsonl():
    reg = ToolRegistrar()
    hooks = HookRegistry()
    bus = EventBus()
    recorder = TraceRecorder(max_entries=10)
    detach = recorder.attach(bus=bus, scope="trace-session")

    @reg.register("double", "Doubles a number", {"properties": {}, "required": ["x"]})
    def double(x: int) -> int:
        return x * 2

    res = run_tool("double", {"x": 21}, registry=reg, hooks=hooks, bus=bus)
    assert res.ok is True
    assert res.output == 42

    entries = recorder.get_entries()
    assert [e["event"] for e in entries] == ["tool:start", "tool:finish"]
    assert len(recorder.get_entries("tool:finish")) == 1

    lines = recorder.to_jsonl().splitlines()
    assert len(lines) == 2
    parsed = json.loads(lines[1])
    assert parsed["event"] == "tool:finish"
    assert parsed["args"][0] == "double"

    detach()
    run_tool("double", {"x": 3}, registry=reg, hooks=hooks, bus=bus)
    assert len(recorder.get_entries()) == 2


def test_trace_recorder_respects_max_entries():
    recorder = TraceRecorder(max_entries=2)
    recorder.record("e1")
    recorder.record("e2")
    recorder.record("e3")
    assert [e["event"] for e in recorder.get_entries()] == ["e2", "e3"]


def test_trace_recorder_redacts_secrets_in_jsonl():
    recorder = TraceRecorder(redact=True)
    recorder.record("tool:finish", ["env", {"key": "sk-1234567890abcdefghijklmnop"}])
    jsonl = recorder.to_jsonl()
    assert "sk-1234567890" not in jsonl
    assert "[REDACTED_API_KEY]" in jsonl


def test_replay_trace_rebuilds_events_on_bus():
    from app.trace_recorder import replay_trace

    src_rec = TraceRecorder()
    src_rec.record("tool:start", ["ping", {}])
    src_rec.record("tool:finish", ["ping", {}, "pong", 1.5])
    payload = src_rec.to_jsonl()

    target_bus = EventBus()
    seen = []
    target_bus.on("tool:start", lambda name, _args: seen.append(("start", name)))
    target_bus.on("tool:finish", lambda name, _args, out, _ms: seen.append(("finish", name, out)))

    count = replay_trace(payload, bus=target_bus)
    assert count == 2
    assert seen == [("start", "ping"), ("finish", "ping", "pong")]
