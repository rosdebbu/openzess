"""Unit tests for HarnessContext lifecycle fibers and scoped tool visibility."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.event_bus import EventBus
from app.harness_context import HarnessContext
from app.plugin_loader import ToolRegistrar


def test_context_manager_disposes_events_and_effects_lifo():
    bus = EventBus()
    reg = ToolRegistrar()
    order = []

    with HarnessContext("session-1", bus=bus, registry=reg) as ctx:
        ctx.effect(lambda: order.append("effect-1"))
        ctx.effect(lambda: order.append("effect-2"))
        ctx.on("ping", lambda: order.append("event"))
        assert ctx.emit("ping") == 1

    assert ctx.disposed is True
    assert bus.emit("ping") == 0
    assert order == ["event", "effect-2", "effect-1"]


def test_child_context_disposes_with_parent_and_inherits_deny():
    bus = EventBus()
    reg = ToolRegistrar()
    for name in ("read_file", "write_file", "delete_all"):
        @reg.register(name, f"desc {name}", {"properties": {}, "required": []})
        def _tool():
            return name

    events = []
    parent = HarnessContext("parent", bus=bus, registry=reg, deny_tools=["delete_all"])
    child = parent.child("worker", deny_tools=["write_file"])
    child.on("tick", lambda: events.append("child"))

    assert sorted(parent.get_tools().keys()) == ["read_file", "write_file"]
    assert list(child.get_tools().keys()) == ["read_file"]
    assert [s["function"]["name"] for s in child.get_schemas()] == ["read_file"]

    parent.dispose()
    assert child.disposed is True
    assert bus.emit("tick") == 0
    assert events == []
