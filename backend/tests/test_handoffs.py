"""Unit tests for HandoffRouter agent delegation and scoped cleanup."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import EventBus, HandoffRouter


def test_handoff_routes_and_emits_telemetry():
    bus = EventBus()
    router = HandoffRouter(bus=bus)
    events = []
    bus.on("agent:handoff", lambda src, dst, payload: events.append((src, dst, payload)))

    router.register("coder", lambda task: f"coded:{task}", description="Writes code", scope="s1")
    targets = router.list_targets()
    assert targets == [{"name": "coder", "description": "Writes code"}]

    res = router.handoff("coder", "fix-bug", from_agent="planner")
    assert res.ok is True
    assert res.output == "coded:fix-bug"
    assert events == [("planner", "coder", "fix-bug")]


def test_handoff_unknown_error_and_scope_dispose():
    bus = EventBus()
    router = HandoffRouter(bus=bus)
    missing = router.handoff("ghost", "x")
    assert missing.ok is False
    assert "Unknown handoff target" in (missing.error or "")

    def boom(_payload):
        raise ValueError("nope")

    router.register("broken", boom, scope="temp")
    failed = router.handoff("broken", "x")
    assert failed.ok is False
    assert failed.error == "nope"

    assert router.dispose_scope("temp") == 1
    assert router.list_targets() == []
