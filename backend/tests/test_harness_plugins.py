"""Tests for DeepSeek-Harness-inspired plugin lifecycle, scoping, and event bus."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.plugin_loader import ToolRegistrar
from app.event_bus import EventBus


def test_plugin_register_source_and_diagnostics():
    reg = ToolRegistrar()
    reg._current_source = "alpha.py"

    @reg.register("ping", "Returns pong", {"properties": {}, "required": []})
    def ping():
        return "pong"

    diag = reg.get_diagnostics()
    assert diag["tool_count"] == 1
    assert diag["tools"]["ping"] == "alpha.py"
    assert reg.funcs["ping"]() == "pong"


def test_plugin_dispose_source_runs_disposers_in_reverse():
    reg = ToolRegistrar()
    events = []
    reg._current_source = "beta.py"

    @reg.register("hello", "Says hi", {"properties": {}, "required": []})
    def hello():
        return "hi"

    reg.register_disposer(lambda: events.append("first"))
    reg.register_disposer(lambda: events.append("second"))

    removed = reg.dispose_source("beta.py")
    assert removed == 1
    assert "hello" not in reg.funcs
    assert reg.schemas == []
    assert events == ["second", "first"]


def test_tool_schema_and_func_filtering():
    reg = ToolRegistrar()

    for name in ("read_file", "run_shell", "search_web"):
        @reg.register(name, f"Tool {name}", {"properties": {}, "required": []})
        def _fn():
            return True

    assert [s["function"]["name"] for s in reg.get_schemas(allow=["read_file"])] == ["read_file"]
    assert sorted(reg.get_funcs(deny=["run_shell"]).keys()) == ["read_file", "search_web"]


def test_event_bus_on_emit_and_dispose():
    bus = EventBus()
    seen = []
    dispose = bus.on("tool:called", lambda name: seen.append(name), scope="session-1")

    assert bus.emit("tool:called", "ping") == 1
    assert seen == ["ping"]

    dispose()
    dispose()  # idempotent
    assert bus.emit("tool:called", "pong") == 0
    assert seen == ["ping"]


def test_event_bus_dispose_scope():
    bus = EventBus()
    seen = []
    bus.on("evt", lambda x: seen.append(("a", x)), scope="plugin_a")
    bus.on("evt", lambda x: seen.append(("b", x)), scope="plugin_b")

    assert bus.dispose_scope("plugin_a") == 1
    bus.emit("evt", 42)
    assert seen == [("b", 42)]
